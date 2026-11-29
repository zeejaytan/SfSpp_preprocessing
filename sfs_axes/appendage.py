"""Scale-free outer-wall appendage trim for sfs_axes (appendage-handling Ticket 06).

The only length scale is each piece's own median nearest-neighbour wall
thickness med_thick = median(d(S1, S0)), so the same rule applies to 1x mm
Pots and 3x Juglet_def3x clouds without per-pot constants.  A point of the
outer wall is kept whenever its distance from the inner wall is at most
APPENDAGE_MULT * med_thick.  Nothing here edits geometry files: the trim is
an in-memory filter applied only on run_potsac_union's normalized path.
"""
from __future__ import annotations

import math
import os
from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

# Environment toggles and constants (spec section 1 / ticket :20-22).
APPENDAGE_TRIM = os.environ.get("SFS_AXES_APPENDAGE_TRIM", "1") not in ("", "0")
APPENDAGE_MULT = float(os.environ.get("SFS_AXES_APPENDAGE_MULT", "3.0"))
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


def trim_outer_appendages(C0, C1, max_thick_mult=None,
                          min_keep_frac=MIN_KEEP_FRAC,
                          min_keep_pts=MIN_KEEP_PTS):
    """Drop C1 points farther than max_thick_mult * median(d(C1, C0)).

    Parameters
    ----------
    C0, C1 : (6, N) or (>=3, N) arrays in identical native piece units.
        Inputs are never mutated in place.
    max_thick_mult : float or None
        None uses the module-level APPENDAGE_MULT (env-configured).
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
    mult = APPENDAGE_MULT if max_thick_mult is None else float(max_thick_mult)
    keep = d <= (mult * med_thick)
    n_keep = int(keep.sum())
    floor = max(int(min_keep_pts),
                int(math.ceil(float(min_keep_frac) * n_in)))
    if n_keep < floor:
        return C1, _no_op(n_in, med_thick, max_ratio, p95_ratio,
                          floor_blocked=True)
    if n_keep == n_in:
        return C1, _no_op(n_in, med_thick, max_ratio, p95_ratio, applied=True)

    n_dropped = n_in - n_keep
    out = np.ascontiguousarray(C1[:, keep])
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
