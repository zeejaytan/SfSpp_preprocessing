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
APPENDAGE_LOW_MULT = float(os.environ.get("SFS_AXES_APPENDAGE_LOW_MULT", "1.4"))
# Calibrated by the 2026-12-04 two-piece 4.0x sweep (40.7% cut on Pot_J_Piece_01, 10.47 deg to donor; clean rim on Juglet_Piece_1).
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
        Flood-fill threshold; None uses APPENDAGE_LOW_MULT (calibrated default 1.4).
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
