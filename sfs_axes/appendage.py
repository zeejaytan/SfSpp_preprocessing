"""Scale-free outer-wall appendage trim for sfs_axes (appendage-handling Ticket 06).

The only length scale is each piece's own median nearest-neighbour wall
thickness med_thick = median(d(S1, S0)), so the same rule applies to 1x mm
large vessels and 3x small-vessel clouds without per-object constants. A high
threshold seeds a protruding appendage; a flood-fill over adjacent candidate
points extends the drop down to a lower calibrated multiplier so a whole
spout collar goes with its tip. Nothing here edits geometry files: the trim is
an in-memory filter applied only on run_potsac_union's normalized path.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

# Environment toggles and constants (spec section 1 / ticket :20-22).
APPENDAGE_TRIM = os.environ.get("SFS_AXES_APPENDAGE_TRIM", "1") not in ("", "0")
APPENDAGE_MULT = float(os.environ.get("SFS_AXES_APPENDAGE_MULT", "4.0"))
APPENDAGE_LOW_MULT = float(os.environ.get("SFS_AXES_APPENDAGE_LOW_MULT", "1.2"))
# Ticket 07 Track 2: non-destructive standalone-appendage advisory output.
APPENDAGE_FLAG_OUT = os.environ.get("SFS_AXES_APPENDAGE_FLAG_OUT", "").strip()
# Scale-free decision thresholds, frozen from the 2026-12-05 178-piece T07
# sweep (no per-pot, per-piece or millimetre constants live in this module).
# The dimensionless median normalized-normal residual is the flag gate: at
# 0.052 it recalls 3/5 primary handles at 0/157 body-sherd false positives.
# The remaining ratios only add reasons to an already-flagged piece.
FLAG_L2_L1_MAX = 0.55
FLAG_L3_L2_MIN = 0.30
FLAG_THICK_L2_MIN = 0.22
FLAG_WRAP_MAX = 45.0
FLAG_MED_NORM_MIN = 0.052
FLAG_ARM_SPREAD_MIN = 12.0
# Calibrated by Stage B Pot J E2E (2026-12-06): 1.2x seats Pot_J_Piece_01 5/5 seams (17/21 in 2/2 repeats) while leaving 155/157 sherds untouched.
MIN_KEEP_FRAC = 0.40
MIN_KEEP_PTS = 200


@dataclass
class TrimInfo:
    """Mechanical record of one trim attempt (ticket :23)."""

    n_in: int
    n_kept: int
    n_dropped: int
    frac_dropped: float
    med_thick_units: float
    max_ratio: float
    p95_ratio: float
    applied: bool
    floor_blocked: bool


def _no_op(n_in, med=0.0, mx=0.0, p95=0.0, floor_blocked=False, applied=False):
    return TrimInfo(
        n_in=int(n_in),
        n_kept=int(n_in),
        n_dropped=0,
        frac_dropped=0.0,
        med_thick_units=float(med),
        max_ratio=float(mx),
        p95_ratio=float(p95),
        applied=bool(applied),
        floor_blocked=bool(floor_blocked),
    )


def trim_outer_appendages(C0, C1, max_thick_mult=None, low_thick_mult=None,
                          min_keep_frac=MIN_KEEP_FRAC,
                          min_keep_pts=MIN_KEEP_PTS) -> tuple[np.ndarray, TrimInfo]:
    """Hysteresis trim of protruding outer-wall points.

    Parameters
    ----------
    C0, C1 : (6, N) or (>=3, N) arrays in identical native piece units.
        Inputs are never mutated in place.
    max_thick_mult : float or None
        High threshold; None uses APPENDAGE_MULT (env-configured, default 4.0).
        Only points farther than this times the median wall thickness seed a
        drop.  Setting low_thick_mult equal to it recovers the single-pass rule.
    low_thick_mult : float or None
        Flood-fill threshold; None uses APPENDAGE_LOW_MULT (calibrated default 1.2).
        Candidate points connected to a seed are dropped even when their own
        distance is below the high threshold.
    min_keep_frac, min_keep_pts : safety floor on the retained point count.

    Returns
    -------
    (C1_out, TrimInfo).  C1_out is the original C1 object whenever no trim is
    applied, so the no-op path is bit-for-bit identical to the input.
    """
    if C1 is None:
        return C1, _no_op(0)
    C1 = np.asarray(C1, dtype=float)
    n_in = int(C1.shape[1])
    if C0 is None:
        return C1, _no_op(n_in)
    C0 = np.asarray(C0, dtype=float)
    if n_in < int(min_keep_pts) or C0.shape[1] < int(min_keep_pts):
        return C1, _no_op(n_in)

    d = cKDTree(np.ascontiguousarray(C0[0:3].T)).query(
        np.ascontiguousarray(C1[0:3].T), k=1)[0]
    med_thick = float(np.median(d))
    if not np.isfinite(med_thick) or med_thick <= 1e-9:
        return C1, _no_op(n_in)

    max_ratio = float(d.max() / med_thick)
    p95_ratio = float(np.percentile(d, 95) / med_thick)
    high_mult = APPENDAGE_MULT if max_thick_mult is None else float(max_thick_mult)
    low_mult = APPENDAGE_LOW_MULT if low_thick_mult is None else float(low_thick_mult)
    seed = d > (high_mult * med_thick)
    if not bool(seed.any()):
        return C1, _no_op(n_in, med_thick, max_ratio, p95_ratio, applied=True)

    if low_mult >= high_mult or low_mult <= 0.0:
        drop = seed
    else:
        rest = d[~seed]
        med_ref = float(np.median(rest)) if rest.size else med_thick
        cand_mask = seed | (d > low_mult * med_ref)
        cand_idx = np.flatnonzero(cand_mask)
        if cand_idx.size == 1:
            drop = seed
        else:
            P_cand = np.ascontiguousarray(C1[0:3, cand_idx].T)
            tree = cKDTree(P_cand)
            nn = tree.query(P_cand, k=2)[0][:, 1]
            r_link = max(float(np.median(nn)) * 4.0, 0.5 * med_ref)
            k = min(12, cand_idx.size)
            dists, idxs = tree.query(P_cand, k=k, distance_upper_bound=r_link)
            src, dst = [], []
            for i in range(cand_idx.size):
                for dist, j in zip(dists[i], idxs[i]):
                    if np.isfinite(dist) and int(j) < cand_idx.size and j != i:
                        src.append(i)
                        dst.append(int(j))
            n_cand = int(cand_idx.size)
            adj = csr_matrix((np.ones(len(src)), (src, dst)),
                             shape=(n_cand, n_cand))
            adj = adj + adj.T
            _, comp = connected_components(adj, directed=False)
            seed_components = set(int(c) for c in comp[seed[cand_idx]])
            drop = np.zeros(n_in, dtype=bool)
            drop[cand_idx] = np.array([int(c) in seed_components for c in comp])

    n_keep = int((~drop).sum())
    floor = max(int(min_keep_pts),
                int(math.ceil(float(min_keep_frac) * n_in)))
    if n_keep < floor:
        return C1, _no_op(n_in, med_thick, max_ratio, p95_ratio,
                          floor_blocked=True)
    if n_keep == n_in:
        return C1, _no_op(n_in, med_thick, max_ratio, p95_ratio, applied=True)

    out = np.ascontiguousarray(C1[:, ~drop])
    n_dropped = n_in - n_keep
    return out, TrimInfo(
        n_in=n_in,
        n_kept=n_keep,
        n_dropped=n_dropped,
        frac_dropped=n_dropped / n_in,
        med_thick_units=med_thick,
        max_ratio=max_ratio,
        p95_ratio=p95_ratio,
        applied=True,
        floor_blocked=False,
    )


@dataclass
class FlagInfo:
    """Advisory standalone-appendage report (appendage-handling Ticket 07).

    Only reports: it never edits C0/C1/vt and never suppresses an axis file.
    Numeric fields are finite floats; -1.0 means the input was unusable.
    """

    flagged: bool
    reasons: tuple[str, ...]
    l2_over_l1: float
    thick_over_l2: float
    wrap_deg: float
    med_norm_res: float
    arm_spread_deg: float


_UNUSABLE = dict(l2_over_l1=-1.0, l3_over_l2=-1.0, thick_over_l2=-1.0,
                 wrap_deg=-1.0, med_norm_res=-1.0, arm_spread_deg=-1.0)


def compute_standalone_features(C0, C1, vt, trim_info=None) -> dict[str, float]:
    """Scale-free shape/axis diagnostics for one sherd, in native units.

    Every length is normalised by a length from the same piece: PCA extents of
    the union cloud, and the median S1->S0 nearest-neighbour wall thickness.
    Angles come from the rank-0 line and are unit-free.  No per-object or mm
    constants are used, so 1x-mm and 3x-Juglet frames give identical numbers.
    """
    if C0 is None or C1 is None or vt is None:
        return dict(_UNUSABLE)
    C0 = np.asarray(C0, dtype=float)
    C1 = np.asarray(C1, dtype=float)
    vt = np.asarray(vt, dtype=float)
    if (C0.ndim != 2 or C1.ndim != 2 or vt.ndim != 2
            or C0.shape[0] < 3 or C1.shape[0] < 3
            or vt.shape[0] < 6 or vt.shape[1] == 0):
        return dict(_UNUSABLE)
    P = np.hstack([C0[0:3], C1[0:3]])
    if P.shape[1] < 3:
        return dict(_UNUSABLE)
    P_c = P - P.mean(axis=1, keepdims=True)
    U, _, _ = np.linalg.svd(P_c, full_matrices=False)
    proj = U.T @ P_c
    ext = np.percentile(proj, 99, axis=1) - np.percentile(proj, 1, axis=1)
    L1, L2, L3 = (float(v) for v in sorted((float(x) for x in ext), reverse=True))

    med_thick = -1.0
    if trim_info is not None:
        candidate = float(getattr(trim_info, "med_thick_units", -1.0))
        if np.isfinite(candidate) and candidate > 1e-9:
            med_thick = candidate
    if med_thick < 0.0:
        d = cKDTree(np.ascontiguousarray(C0[0:3].T)).query(
            np.ascontiguousarray(C1[0:3].T), k=1)[0]
        med_thick = float(np.median(d))
    if not np.isfinite(med_thick) or med_thick <= 0.0:
        return dict(_UNUSABLE)

    # Local imports: sfs_axes.potsac imports this module at module scope.
    from .io_axes import direction_angle_deg
    from .normalized import compute_normalized_residual
    from .potsac import patch_gap_deg

    gap = float(patch_gap_deg(vt[:, 0], C0))
    wrap_deg = float(360.0 - gap) if np.isfinite(gap) else -1.0

    X = np.zeros((6, P.shape[1]), dtype=float)
    X[0:3, :C0.shape[1]] = C0[0:3]
    X[3:6, :C0.shape[1]] = (C0[3:6] if C0.shape[0] >= 6
                            else np.zeros((3, C0.shape[1])))
    X[0:3, C0.shape[1]:] = C1[0:3]
    X[3:6, C0.shape[1]:] = (C1[3:6] if C1.shape[0] >= 6
                            else np.zeros((3, C1.shape[1])))
    # Unit normals: scaling a whole wall array (positions AND normals) must
    # not change the dimensionless residual.
    nn = np.linalg.norm(X[3:6], axis=0)
    good = nn > 1e-12
    X[3:6, good] /= nn[good]
    X[3:6, ~good] = 0.0
    err = compute_normalized_residual(vt[:, 0], X)
    med_norm_res = float(np.median(np.abs(err))) if err.size else -1.0

    if vt.shape[1] >= 2:
        arm_spread_deg = max(float(direction_angle_deg(vt[0:3, 0], vt[0:3, k]))
                             for k in range(1, vt.shape[1]))
    else:
        arm_spread_deg = 0.0

    out = dict(
        l2_over_l1=float(L2 / max(L1, 1e-9)),
        l3_over_l2=float(L3 / max(L2, 1e-9)),
        thick_over_l2=float(med_thick / max(L2, 1e-9)),
        wrap_deg=wrap_deg,
        med_norm_res=med_norm_res,
        arm_spread_deg=float(arm_spread_deg),
    )
    if not all(np.isfinite(v) for v in out.values()):
        return dict(_UNUSABLE)
    return out


def assess_standalone_appendage(C0, C1, vt, trim_info=None) -> FlagInfo:
    """Non-destructive advisory flag for a standalone handle/spout/ornament.

    Thresholds are dimensionless (ratios and degrees) so the same rule applies
    to 1x-mm vessels and 3x-Juglet clouds.  A flag is a prompt for human review,
    not a reason to drop the sherd or change the written axis.
    """
    unusable = FlagInfo(False, (), -1.0, -1.0, -1.0, -1.0, -1.0)
    if C0 is None or C1 is None or vt is None:
        return unusable
    C0 = np.asarray(C0, dtype=float)
    C1 = np.asarray(C1, dtype=float)
    vt = np.asarray(vt, dtype=float)
    if (C0.ndim != 2 or C1.ndim != 2 or vt.ndim != 2
            or C0.shape[1] < 10 or C1.shape[1] < 10
            or vt.shape[0] < 6 or vt.shape[1] == 0):
        return unusable

    f = compute_standalone_features(C0, C1, vt, trim_info=trim_info)
    l2, l3 = f["l2_over_l1"], f["l3_over_l2"]
    thick, wrap = f["thick_over_l2"], f["wrap_deg"]
    res, spread = f["med_norm_res"], f["arm_spread_deg"]
    if l2 < 0.0 or thick < 0.0:
        return unusable

    reasons = []
    if res >= FLAG_MED_NORM_MIN:
        reasons.append("poor_normal_fit")
        if thick >= FLAG_THICK_L2_MIN:
            narrow = 0.0 <= l2 <= FLAG_L2_L1_MAX
            blocky = l3 >= FLAG_L3_L2_MIN
            weak = 0.0 <= wrap <= FLAG_WRAP_MAX
            if narrow and (blocky or weak):
                reasons.append("compact_cross_section")
            if weak:
                reasons.append("weak_wall_support")
        if (spread >= FLAG_ARM_SPREAD_MIN
                and 0.0 <= wrap <= FLAG_WRAP_MAX):
            reasons.append("axis_disagreement")

    return FlagInfo(
        flagged=bool(reasons),
        reasons=tuple(reasons),
        l2_over_l1=float(l2),
        thick_over_l2=float(thick),
        wrap_deg=float(wrap),
        med_norm_res=float(res),
        arm_spread_deg=float(spread),
    )
