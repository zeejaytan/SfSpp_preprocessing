"""Ticket 04 shared readers and measurements.

All corpus and frozen-run inputs are read-only.  Pot geometry is 1x mm; Juglet
walls and native selector inputs stay in 3x tree units.  Only distance/scoring
positions are divided by JUG_ROWS = 3.0.
"""
from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
T17 = HERE.parent / "t17"
sys.path.insert(0, str(T17))
import t17_common as tc  # noqa: E402

FOCAL = ["Pot_J_Piece_01", "Pot_J_Piece_02", "Pot_J_Piece_03", "Juglet_Piece_1"]
POT_ARMS = ["baseline_t09", "theta_2p5", "theta_2p0", "merge_dot_887", "merge_dot_95"]
JUG_ARMS = ["baseline_t09", "theta_2p5", "theta_2p0", "merge_dot_off", "merge_dot_95"]
FACTOR_HEADER = [
    "stem", "vessel", "wrap_axis_src", "wrap_deg", "med_thick_mm",
    "off_s0_frac_4mm", "off_s0_frac_1p5x", "off_s0_p95_mm", "off_s0_max_mm",
    "s0_pts", "s1_pts", "s1_over_s0", "c3_frac", "s1_off_author_5mm_pct",
    "gt_rank0_deg", "gt_best_deg", "flag_reason",
]
SWEEP_HEADER = [
    "stem", "arm", "env_override", "r2_n_clusters", "r2_c1_pts", "r2_c2_pts",
    "r2_c3_pts", "merge_fired_count", "r3_s0_pts", "r3_s1_pts",
    "s1_protrusion_pts", "bridged_stage",
]
WRAP_HEADER = [
    "target_span_deg", "arm", "actual_wrap_deg", "s0_pts", "s1_pts",
    "handle_pts", "handle_frac_s1", "k_axes", "gt_rank0_deg", "gt_best_deg", "d_gt_mm",
]


def read_tsv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write_tsv(path, header, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        for row in rows:
            w.writerow(row)


def wall_native(stem):
    d = tc.geom_dir(stem)
    c0 = np.ascontiguousarray(tc.read_wall(os.path.join(d, stem + ".S0"), with_normals=True), dtype=float)
    c1 = np.ascontiguousarray(tc.read_wall(os.path.join(d, stem + ".S1"), with_normals=True), dtype=float)
    if c0.shape[0] < 6 or c1.shape[0] < 6:
        raise RuntimeError("walls must carry normals: %s C0=%s C1=%s" % (stem, c0.shape, c1.shape))
    return c0, c1


def positions_1x(c, stem):
    p = np.asarray(c[0:3], dtype=float)
    return p / tc.JUG_ROWS if tc.is_jug(stem) else p


def distances_s1_s0(c0, c1, stem):
    p0 = positions_1x(c0, stem)
    p1 = positions_1x(c1, stem)
    if p0.shape[1] == 0 or p1.shape[1] == 0:
        return np.zeros(p1.shape[1]), float("nan")
    d = cKDTree(p0.T).query(p1.T, k=1)[0]
    return np.asarray(d, dtype=float), float(np.median(d))


def protrusion(d, med):
    delta = np.maximum(np.asarray(d, dtype=float) - med, 0.0)
    if delta.size == 0:
        return 0.0, 0.0, 0.0, 0.0, np.zeros(0, dtype=bool)
    return (float(np.mean(delta > 4.0)),
            float(np.mean((np.asarray(d) > 1.5 * med) & (np.asarray(d) > 2.0))),
            float(np.percentile(delta, 95)), float(np.max(delta)), delta > 4.0)


def wrap_axis(stem):
    gt = tc.gt_axis(stem)
    if gt is not None:
        return gt, "gt"
    v = tc.read_axis_lines(tc.axis09_path(stem))
    if v.shape[1] == 0:
        raise RuntimeError("no GT or estimated axis for %s" % stem)
    axis = v[:, 0].copy()
    if tc.is_jug(stem):
        axis[3:6] /= tc.JUG_ROWS
    return axis, "est"


def wrap_for_wall(c0, stem):
    axis, src = wrap_axis(stem)
    return tc.wrap_deg(positions_1x(c0, stem).T, axis), src


def angular_offsets(points_1x, axis):
    """Signed wrapped offsets in [-pi, pi] around [dir; pos]."""
    d, e1, e2 = tc.project_basis(axis[0:3])
    rel = np.asarray(points_1x, dtype=float).T - np.asarray(axis[3:6], dtype=float)[None, :]
    return np.arctan2(rel @ e2, rel @ e1)


def read_dump_ply(path):
    """Return xyz, normals, cluster_id, reason from a Ticket 25 ASCII dump."""
    with open(path, "r", errors="replace") as fh:
        if fh.readline().strip() != "ply":
            raise ValueError("not a PLY: %s" % path)
        fmt, nverts, props, element = None, 0, [], None
        while True:
            line = fh.readline()
            if not line:
                raise ValueError("unterminated PLY header: %s" % path)
            s = line.strip()
            if s.startswith("format "):
                fmt = s.split()[1]
            elif s.startswith("element "):
                p = s.split()
                element = p[1]
                if element == "vertex":
                    nverts = int(p[2])
            elif s.startswith("property ") and element == "vertex":
                p = s.split()
                if p[1] == "list":
                    raise ValueError("list property on vertex: %s" % path)
                props.append(p[-1])
            elif s == "end_header":
                break
        if fmt != "ascii":
            raise ValueError("expected ASCII PLY: %s" % path)
        names = ["x", "y", "z", "nx", "ny", "nz", "cluster_id", "reason"]
        missing = [n for n in names if n not in props]
        if missing:
            raise ValueError("missing properties %s in %s" % (missing, path))
        cols = [props.index(n) for n in names]
        if nverts == 0:
            return np.zeros((3, 0)), np.zeros((3, 0)), np.zeros(0, dtype=int), np.zeros(0, dtype=int)
        data = np.loadtxt(fh, max_rows=nverts, usecols=tuple(cols), ndmin=2)
    a = np.asarray(data, dtype=float)
    return (np.ascontiguousarray(a[:, 0:3].T), np.ascontiguousarray(a[:, 3:6].T),
            a[:, 6].astype(int), a[:, 7].astype(int))


def dump_dir(run, arm, stem):
    return Path(run) / "work" / "dump25" / arm / stem / stem


def stage_dir(run, arm, stem):
    return Path(run) / "work" / "stages" / arm / stem


def pot_name(stem):
    return "Juglet_large" if tc.is_jug(stem) else "Pot_J"


def surface_path(run, arm, stem, which):
    cell = Path(run) / "logs" / "part_b" / arm / stem
    p = cell / (stem + ".S%d" % which)
    if p.is_file():
        return p
    pot = pot_name(stem)
    d = stage_dir(run, arm, stem) / "Temp" / "Data" / pot
    for ext in ("ply", "xyz"):
        q = d / ("%s_Surface_%d.%s" % (stem, which, ext))
        if q.is_file():
            return q
    return None


def load_surface(run, arm, stem, which):
    p = surface_path(run, arm, stem, which)
    if p is None:
        return np.zeros((6, 0))
    c = np.ascontiguousarray(tc.read_wall(str(p), with_normals=True), dtype=float)
    if c.shape[0] < 6:
        c = np.vstack([c, np.zeros_like(c)])
    return c


def load_t03(path):
    sys.path.insert(0, str(path))
    import t03_lib as dl
    return dl


def solve_axes(dl, c0, c1):
    c = np.hstack([c0, c1]) if c1.shape[1] else c0.copy()
    out = dl.draw_pool(c, seeds=10, step=10)
    reps, sizes, vt = out[0], out[1], out[2]
    if vt.shape[1] == 0:
        raise RuntimeError("draw_pool drew no candidate axes")
    su = getattr(dl, "select_union_lines", None)
    if su is None:
        from sfs_axes.select import select_union_lines as su
    selected, costs = su(reps, sizes, c0, c1, c, 6, tri_select=None)
    return selected, costs


def score_juglet_axis(dl, vt, gt):
    rank0 = tc.line_angle_deg(vt[0:3, 0], gt[0:3])
    best = min(tc.line_angle_deg(vt[0:3, i], gt[0:3]) for i in range(min(3, vt.shape[1])))
    dmm = dl.radial_axial_errors(gt[3:6], vt[0:3, 0], vt[3:6, 0] / tc.JUG_ROWS)[0]
    return float(rank0), float(best), float(dmm)
