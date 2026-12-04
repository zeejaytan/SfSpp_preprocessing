"""Unit tests for sfs_axes.appendage (appendage-handling Ticket 06, SEAM 1).

Every length scale here comes from the synthetic piece itself: a 50/55 mm
cylinder whose wall is 5 mm thick, with a protruding spout or loop handle.
No test encodes a per-object constant -- the production module holds none.
"""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sfs_axes import appendage
from sfs_axes.appendage import TrimInfo, trim_outer_appendages
from sfs_axes.io_axes import direction_angle_deg
from sfs_axes.potsac import run_potsac_union

Z = np.array([0.0, 0.0, 1.0])
ARC = np.radians(135.0)


def wall(r, rng, n=600, half_h=40.0, arc=ARC):
    """One (6, N) cylindrical wall about +z, points + outward radial normals."""
    th = rng.uniform(-arc / 2.0, arc / 2.0, n)
    z = rng.uniform(-half_h, half_h, n)
    P = np.stack([r * np.cos(th), r * np.sin(th), z])
    N = np.stack([np.cos(th), np.sin(th), np.zeros(n)])
    return np.vstack([P, N])


def appendage_points(rng, n=400, r_lo=60.0, r_hi=100.0, half_z=8.0,
                     tube_normals=False):
    """A radial spout patch near theta=0 on the outer wall.

    A real spout is a tube: its normals are perpendicular to the protrusion,
    not radial like the pot wall.  That is what makes the untrimmed cloud
    vote for a different axis.
    """
    th = rng.uniform(-0.12, 0.12, n)
    z = rng.uniform(-half_z, half_z, n)
    rr = rng.uniform(r_lo, r_hi, n)
    P = np.stack([rr * np.cos(th), rr * np.sin(th), z])
    if tube_normals:
        ph = rng.uniform(0, 2 * np.pi, n)
        N = np.stack([-np.sin(th) * np.cos(ph), np.cos(th) * np.cos(ph),
                      np.sin(ph)])
    else:
        N = np.stack([np.cos(th), np.sin(th), np.zeros(n)])
    return np.vstack([P, N])


def collar_points(rng, n=1200):
    """A continuous radial strip: collar at 1.6-4.0x, tip beyond 4.0x."""
    rr = rng.uniform(58.0, 100.0, n)
    th = rng.uniform(-0.10, 0.10, n)
    z = rng.uniform(-15.0, 15.0, n)
    P = np.stack([rr * np.cos(th), rr * np.sin(th), z])
    ph = rng.uniform(0.0, 2.0 * np.pi, n)
    N = np.stack([-np.sin(th) * np.cos(ph), np.cos(th) * np.cos(ph),
                  np.sin(ph)])
    return np.vstack([P, N])


def spout_sherd(seed=1207):
    rng = np.random.default_rng(seed)
    C0 = wall(50.0, rng)
    S1 = np.hstack([wall(55.0, rng),
                    appendage_points(rng, tube_normals=True)])
    return C0, S1


def _keep_mask(C0, S1, mult):
    from scipy.spatial import cKDTree
    d = cKDTree(np.ascontiguousarray(C0[0:3].T)).query(
        np.ascontiguousarray(S1[0:3].T), k=1)[0]
    return d <= mult * np.median(d)


def _kept_indices(C1, out):
    """Positions of an ordered column subset inside the original array."""
    j, idx = 0, []
    for i in range(C1.shape[1]):
        if j < out.shape[1] and np.array_equal(C1[:, i], out[:, j]):
            idx.append(i)
            j += 1
    assert j == out.shape[1], (j, out.shape[1])
    return np.asarray(idx, dtype=int)


def test_default_multipliers_are_scale_free():
    assert appendage.APPENDAGE_MULT == 4.0
    assert appendage.APPENDAGE_LOW_MULT == 1.4
    code = ("import sfs_axes.appendage as a; "
            "print(a.APPENDAGE_MULT, a.APPENDAGE_LOW_MULT)")
    env = dict(os.environ,
               PYTHONPATH=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env.pop("SFS_AXES_APPENDAGE_MULT", None)
    env.pop("SFS_AXES_APPENDAGE_LOW_MULT", None)
    out = subprocess.check_output([sys.executable, "-c", code], env=env, text=True)
    assert out.strip() == "4.0 1.4", out


def test_cylinder_spout_trim_restores_axis_and_opt_out_tilts():
    C0, S1 = spout_sherd()
    out, info = trim_outer_appendages(C0, S1, max_thick_mult=3.0,
                                      low_thick_mult=3.0)
    assert info.applied and not info.floor_blocked
    assert info.n_in == S1.shape[1]
    assert info.n_dropped >= 300
    assert 4.0 < info.med_thick_units < 6.0
    assert info.max_ratio > 8.0
    assert S1.shape[1] == info.n_in  # caller arrays untouched

    from sfs_axes.pottmann import compute_pottmann_axis
    err_trim = direction_angle_deg(
        compute_pottmann_axis(np.hstack([C0, out]))[:3], Z)
    err_full = direction_angle_deg(
        compute_pottmann_axis(np.hstack([C0, S1]))[:3], Z)
    assert err_trim < 2.0, err_trim
    assert err_full > 10.0, err_full  # opt-out votes for the spout axis

    kw = dict(seeds=range(3), normalized=True, tri_select=True)
    vt_trim = run_potsac_union(C0, out, appendage_trim=False, **kw)
    assert direction_angle_deg(vt_trim[:3, 0], Z) < 2.0


def test_loop_handle_trim_drops_the_protrusion():
    rng = np.random.default_rng(31)
    C0 = wall(50.0, rng, n=1400)
    # A loop standing off the outer wall: a ring of radius 9-12 around a
    # point 70 mm out, all well beyond the 15 mm keep threshold.
    n = 600
    th = rng.uniform(0, 2 * np.pi, n)
    rho = rng.uniform(9.0, 12.0, n)
    cx = 90.0 + rho * np.cos(th)
    cz = 20.0 + rho * np.sin(th)
    P = np.stack([cx, np.full(n, 2.0), cz])
    N = np.stack([np.cos(th), np.zeros(n), np.sin(th)])
    S1 = np.hstack([wall(55.0, rng, n=1400), np.vstack([P, N])])
    out, info = trim_outer_appendages(C0, S1, max_thick_mult=3.0,
                                      low_thick_mult=3.0)
    assert info.applied and info.n_dropped >= 550
    assert info.frac_dropped > 0.20
    assert out.shape == (6, info.n_kept)
    np.testing.assert_array_equal(out, np.ascontiguousarray(S1[:, _keep_mask(C0, S1, 3.0)]))
    from sfs_axes.pottmann import compute_pottmann_axis
    err = direction_angle_deg(compute_pottmann_axis(np.hstack([C0, out]))[:3], Z)
    assert err < 2.0, err


def test_thick_rim_is_kept_whole():
    rng = np.random.default_rng(9)
    C0 = wall(50.0, rng, n=1400)
    # Outer wall 10 mm off the inner wall: exactly 2.0x the 5 mm median.
    S1 = np.hstack([wall(55.0, rng, n=1400), wall(60.0, rng, n=700)])
    out, info = trim_outer_appendages(C0, S1, max_thick_mult=3.0,
                                      low_thick_mult=3.0)
    assert info.applied is True  # every point under threshold, no drop
    assert info.n_dropped == 0
    assert info.frac_dropped == 0.0
    assert 1.8 < info.max_ratio < 2.2
    assert out is S1
    out2, info2 = trim_outer_appendages(C0, S1)
    assert info2.n_dropped == 0 and out2 is S1


def test_threefold_scaling_gives_identical_kept_indices():
    rng = np.random.default_rng(77)
    C0 = wall(50.0, rng)
    S1 = np.hstack([wall(55.0, rng), appendage_points(rng, n=500)])
    a, ia = trim_outer_appendages(C0, S1, max_thick_mult=3.0,
                                  low_thick_mult=3.0)
    b, ib = trim_outer_appendages(3.0 * C0, 3.0 * S1, max_thick_mult=3.0,
                                  low_thick_mult=3.0)
    assert ia.applied and ib.applied
    np.testing.assert_array_equal(np.flatnonzero(_keep_mask(C0, S1, 3.0)),
                                  np.flatnonzero(_keep_mask(3.0 * C0, 3.0 * S1, 3.0)))
    assert ia.frac_dropped == ib.frac_dropped
    assert ia.n_kept == ib.n_kept == a.shape[1] == b.shape[1]
    assert abs(3.0 * ia.med_thick_units - ib.med_thick_units) < 1e-9


def test_safety_floor_blocks_a_large_trim():
    # A median threshold with mult >= 1 always keeps at least half the cloud,
    # so the default 0.40 fraction floor is structurally unreachable: the
    # floor needs a stricter fraction (or the 200-point minimum) to be seen.
    C0, S1 = spout_sherd(seed=1207)
    out, info = trim_outer_appendages(C0, S1, max_thick_mult=3.0,
                                      low_thick_mult=3.0,
                                      min_keep_frac=0.95)
    assert info.floor_blocked is True
    assert info.applied is False
    assert info.n_dropped == 0
    assert out is S1


def test_opt_out_is_byte_identical_and_env_zero_disables():
    C0, S1 = spout_sherd()
    kw = dict(seeds=range(3), normalized=True, tri_select=True)
    explicit = run_potsac_union(C0, S1, appendage_trim=False, **kw)
    trimmed = run_potsac_union(C0, S1, appendage_trim=True, **kw)
    assert not np.array_equal(explicit, trimmed)

    saved = appendage.APPENDAGE_TRIM
    try:
        appendage.APPENDAGE_TRIM = False
        via_env = run_potsac_union(C0, S1, **kw)
        assert np.array_equal(via_env, explicit)
        assert via_env.tobytes() == explicit.tobytes()
    finally:
        appendage.APPENDAGE_TRIM = saved

    code = "import sfs_axes.appendage as a; print(int(a.APPENDAGE_TRIM))"
    env = dict(os.environ, SFS_AXES_APPENDAGE_TRIM="0",
               PYTHONPATH=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = subprocess.check_output([sys.executable, "-c", code], env=env, text=True)
    assert out.strip() == "0"


def test_guards_and_no_op_records():
    rng = np.random.default_rng(5)
    C0 = wall(50.0, rng, n=300)
    S1 = wall(55.0, rng, n=300)
    out, info = trim_outer_appendages(C0, None)
    assert out is None and info.n_in == 0 and info.n_dropped == 0
    out, info = trim_outer_appendages(None, S1)
    assert out is S1 and info.applied is False and info.floor_blocked is False
    small = S1[:, :100]
    out, info = trim_outer_appendages(C0, small)
    assert out is small and info.n_in == 100 and info.applied is False
    flat = C0.copy()
    out, info = trim_outer_appendages(C0, flat)
    assert info.med_thick_units < 1e-9 and info.applied is False
    assert isinstance(info, TrimInfo)


def test_connected_collar_and_tip_are_dropped_together():
    rng = np.random.default_rng(4242)
    C0 = wall(50.0, rng, n=3000)
    strip = collar_points(rng, n=400)
    S1 = np.hstack([wall(55.0, rng, n=1400), strip])
    out, info = trim_outer_appendages(C0, S1)
    assert info.applied and not info.floor_blocked
    assert info.n_dropped >= 200, info.n_dropped
    assert out.shape[1] == info.n_kept == 1400
    # The single-pass rule with low == high only removes the >4.0x tip.
    _, single = trim_outer_appendages(C0, S1, max_thick_mult=4.0,
                                      low_thick_mult=4.0)
    assert 0 < single.n_dropped < info.n_dropped
    from sfs_axes.pottmann import compute_pottmann_axis
    err = direction_angle_deg(compute_pottmann_axis(np.hstack([C0, out]))[:3], Z)
    err_full = direction_angle_deg(compute_pottmann_axis(np.hstack([C0, S1]))[:3], Z)
    assert err < 2.0, err
    assert err_full > 10.0, err_full


def test_disconnected_thick_rim_survives_spout_trigger():
    rng = np.random.default_rng(81)
    C0 = wall(50.0, rng)
    body = wall(55.0, rng, n=1400)
    # A 2.2x rim wholly inside the inner wall's angular coverage, but far in
    # angle from the spout trigger so its candidate component has no seed.
    ang = np.radians(55.0)
    th = rng.uniform(ang - 0.12, ang + 0.12, 100)
    z = rng.uniform(-40.0, 40.0, 100)
    rim = np.vstack([np.stack([60.0 * np.cos(th), 60.0 * np.sin(th), z]),
                     np.stack([np.cos(th), np.sin(th), np.zeros(100)])])
    tip = appendage_points(rng, n=400, r_lo=90.0, r_hi=110.0,
                           tube_normals=True)
    S1 = np.hstack([body, rim, tip])
    out, info = trim_outer_appendages(C0, S1)
    assert info.applied and 350 <= info.n_dropped <= 450, info.n_dropped
    np.testing.assert_array_equal(out, np.ascontiguousarray(np.hstack([body, rim])))


def test_hysteresis_is_invariant_under_uniform_scaling():
    rng = np.random.default_rng(1234)
    C0 = wall(50.0, rng)
    S1 = np.hstack([wall(55.0, rng, n=1400), collar_points(rng, n=400)])
    a, ia = trim_outer_appendages(C0, S1)
    b, ib = trim_outer_appendages(3.0 * C0, 3.0 * S1)
    np.testing.assert_array_equal(_kept_indices(S1, a), _kept_indices(3.0 * S1, b))
    assert ia.n_kept == ib.n_kept == a.shape[1] == b.shape[1]
    assert ia.frac_dropped == ib.frac_dropped
    assert ia.n_dropped == ib.n_dropped
    assert abs(3.0 * ia.med_thick_units - ib.med_thick_units) < 1e-9


if __name__ == "__main__":
    names = sorted(n for n, f in sorted(globals().items())
                   if n.startswith("test_") and callable(f))
    for n in names:
        globals()[n]()
        print("PASS", n)
