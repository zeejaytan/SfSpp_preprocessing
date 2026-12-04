"""Ticket 06 (Option A): hysteresis collar trim calibration over 157 pieces.

Arms: baseline (opt-out), single_3p0 (high=low=3.0), hyst_4p0 (high=4.0,
low calibrated from APPENDAGE_LOW_MULT). Writes all geometry reads strictly and
only writes into the run directory.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
T17 = os.path.join(os.path.dirname(HERE), "t17")
sys.path.insert(0, HERE)
sys.path.insert(0, T17)
import t17_common as tc  # noqa: E402
from sfs_axes import appendage  # noqa: E402
from sfs_axes.appendage import trim_outer_appendages  # noqa: E402
from sfs_axes.io_axes import radial_axial_errors  # noqa: E402
from sfs_axes.potsac import run_potsac_union  # noqa: E402

CAL_HEADER = [
    "stem", "vessel", "arm", "s0_pts", "s1_in_pts", "s1_kept_pts",
    "s1_dropped_pts", "frac_dropped", "med_thick_mm", "max_ratio",
    "p95_ratio", "applied", "floor_blocked", "k_axes",
    "gt_rank0_deg", "gt_best_deg", "d_gt_mm",
    "donor_rank0_deg", "donor_best_deg",
]
SUM_HEADER = [
    "arm", "gt_141_k1", "gt_141_k3", "gt_141_med_r0_deg",
    "potj_01_rank0_deg", "potj_01_best_deg", "potg_k1_pass",
    "juglet_k1", "juglet_k3", "juglet_sign_guard",
    "sherds_trimmed_gt1pct", "baseline_exact_match",
    "potj_01_donor_r0_deg", "potj_01_donor_best_deg",
]
LOW = float(appendage.APPENDAGE_LOW_MULT)
ARMS = (("baseline", False, 4.0, LOW),
        ("single_3p0", True, 3.0, 3.0),
        ("hyst_4p0", True, 4.0, LOW))
GT_TOL_DEG = 10.0
# The saved RUN09 axes predate the tri-invariant selector: with the trim
# opt-out this code reproduces them to ~3e-11 units, but two stems drift up to
# 0.0023 mm. Shape plus 50 um / 1e-4 direction bounds still rule out any
# methodological change while tolerating numerical drift.
BASELINE_DIR_TOL = 1e-4
BASELINE_POS_TOL = 5e-2
DONOR_DIR = np.asarray([0.992676, 0.042854, 0.112950], dtype=float)
JUG_GT = "/data/gpfs/projects/punim2657/Dataset/Juglet_GT"


def juglet_pairs(directory=JUG_GT):
    """18 undirected pairs from the 9x9 Juglet adjacency matrix."""
    g = np.loadtxt(os.path.join(directory, "Juglet_simple_graph.txt"), dtype=int)
    assert g.shape == (9, 9), g.shape
    pairs = [(i, j) for i in range(9) for j in range(i + 1, 9) if g[i, j] == 1]
    assert len(pairs) == 18, (len(pairs), pairs)
    return pairs


def juglet_rotations(directory=JUG_GT):
    """R_k = T_k[:3,:3] from the nine row-major 4x4 keys."""
    out = []
    for k in range(1, 10):
        t = np.loadtxt(os.path.join(directory, "Juglet_Piece_%d_T.txt" % k))
        out.append(np.asarray(t, dtype=float).reshape(4, 4)[:3, :3])
    return out


def sign_axis_guard(directions, pairs):
    """Count adjacent Juglet pairs whose rank-0 axes oppose each other."""
    assert len(directions) == 9, len(directions)
    return sum(1 for i, j in pairs if float(np.dot(directions[i], directions[j])) < 0.0)


def wall_path(stem, which):
    return os.path.join(tc.geom_dir(stem), stem + ".S%d" % which)


def one_stem_arm(stem, arm, trim, mult, low):
    C0 = tc.read_wall(wall_path(stem, 0), with_normals=True)
    S1 = tc.read_wall(wall_path(stem, 1), with_normals=True)
    if C0.shape[0] < 6:
        C0 = np.vstack([C0, np.zeros_like(C0)])
    if S1.shape[0] < 6:
        S1 = np.vstack([S1, np.zeros_like(S1)])
    # Diagnostic record: the trim that WOULD apply at this arm's thresholds.
    _, info = trim_outer_appendages(C0, S1, max_thick_mult=mult,
                                    low_thick_mult=low)
    vt = run_potsac_union(
        C0, S1, seeds=range(10), step=10, max_candidates=6,
        normalized=True, tri_select=True,
        appendage_trim=bool(trim), appendage_mult=float(mult),
        appendage_low_mult=float(low))
    gt = tc.gt_axis(stem)
    rank0 = best = dmm = -1.0
    if gt is not None and vt.shape[1] > 0:
        rank0 = tc.line_angle_deg(vt[0:3, 0], gt[0:3])
        best = min(tc.line_angle_deg(vt[0:3, i], gt[0:3])
                   for i in range(min(3, vt.shape[1])))
        pos = vt[3:6, 0] / (tc.JUG_ROWS if tc.is_jug(stem) else 1.0)
        dmm = float(radial_axial_errors(gt[3:6], vt[0:3, 0], pos)[0])
    donor_rank0 = donor_best = -1.0
    if stem == "Pot_J_Piece_01" and vt.shape[1] > 0:
        donor_rank0 = tc.line_angle_deg(vt[0:3, 0], DONOR_DIR)
        donor_best = min(tc.line_angle_deg(vt[0:3, i], DONOR_DIR)
                         for i in range(min(3, vt.shape[1])))
    if trim:
        kept, dropped = info.n_kept, info.n_dropped
        frac = info.frac_dropped
        applied, floor_blocked = int(info.applied), int(info.floor_blocked)
    else:  # baseline reports the untouched S1 and zero trim
        kept, dropped = info.n_in, 0
        frac = 0.0
        applied, floor_blocked = 0, 0
    med_mm = info.med_thick_units / (tc.JUG_ROWS if tc.is_jug(stem) else 1.0)
    row = dict(stem=stem, vessel="JUG" if tc.is_jug(stem) else tc.pot_of(stem),
               arm=arm, s0_pts=C0.shape[1], s1_in_pts=info.n_in,
               s1_kept_pts=kept, s1_dropped_pts=dropped,
               frac_dropped=frac,
               med_thick_mm=med_mm, max_ratio=info.max_ratio,
               p95_ratio=info.p95_ratio, applied=applied,
               floor_blocked=floor_blocked, k_axes=vt.shape[1],
               gt_rank0_deg=rank0, gt_best_deg=best, d_gt_mm=dmm,
               donor_rank0_deg=donor_rank0, donor_best_deg=donor_best)
    exact = 1
    if not trim:
        ax = tc.read_axis_lines(tc.axis09_path(stem))
        if ax.shape != vt.shape:
            exact = 0
        else:
            exact = int(float(np.max(np.abs(ax[0:3] - vt[0:3]))) < BASELINE_DIR_TOL
                        and float(np.max(np.abs(ax[3:6] - vt[3:6]))) < BASELINE_POS_TOL)
    w = np.zeros(3)
    if vt.shape[1] > 0:
        n = float(np.linalg.norm(vt[0:3, 0]))
        if n > 1e-12:
            w = vt[0:3, 0] / n
    return row, exact, (tc.is_jug(stem), w)


def summarise(rows, exacts, signs):
    out = []
    for arm, trim, _, _ in ARMS:
        sub = [r for r in rows if r["arm"] == arm]
        gt = [r for r in sub if r["gt_rank0_deg"] >= 0.0 and r["vessel"] != "JUG"]
        k1 = sum(1 for r in gt if r["gt_rank0_deg"] <= GT_TOL_DEG)
        k3 = sum(1 for r in gt if r["gt_best_deg"] <= GT_TOL_DEG)
        med = float(np.median([r["gt_rank0_deg"] for r in gt]))
        pj = next((r for r in sub if r["stem"] == "Pot_J_Piece_01"), None)
        pg = [r for r in gt if r["vessel"] == "G"]
        jug = [r for r in sub if r["vessel"] == "JUG"]
        sign_bad = next((bad for a, bad in signs if a == arm), 0)
        out.append(dict(
            arm=arm, gt_141_k1=k1, gt_141_k3=k3, gt_141_med_r0_deg=med,
            potj_01_rank0_deg=pj["gt_rank0_deg"] if pj else -1.0,
            potj_01_best_deg=pj["gt_best_deg"] if pj else -1.0,
            potg_k1_pass=sum(1 for r in pg if r["gt_rank0_deg"] <= GT_TOL_DEG),
            juglet_k1=sum(1 for r in jug if r["gt_rank0_deg"] <= GT_TOL_DEG),
            juglet_k3=sum(1 for r in jug if r["gt_best_deg"] <= GT_TOL_DEG),
            juglet_sign_guard=sign_bad,
            sherds_trimmed_gt1pct=sum(1 for r in sub if r["frac_dropped"] > 0.01),
            baseline_exact_match=min(exacts) if not trim else -1,
            potj_01_donor_r0_deg=pj["donor_rank0_deg"] if pj else -1.0,
            potj_01_donor_best_deg=pj["donor_best_deg"] if pj else -1.0,
        ))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="evidence/trim_cal_157.tsv")
    ap.add_argument("--summary", default="evidence/arm_summary.tsv")
    ap.add_argument("--json", default="logs/t06_calibration.json")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    stems = tc.stems()
    tasks = [(s, arm, tr, m, lo) for s in stems for arm, tr, m, lo in ARMS]
    rows, exacts, jug_vectors, errors, mismatch = [], [], [], [], []
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        fut = {pool.submit(one_stem_arm, *t): t for t in tasks}
        for n, f in enumerate(as_completed(fut), 1):
            t = fut[f]
            try:
                row, exact, jug = f.result()
            except Exception as exc:  # keep the ticket honest
                errors.append("%s %s: %s" % (t[0], t[1], exc))
                continue
            rows.append(row)
            if not t[2] and not exact:
                mismatch.append(t[0])
            if not t[2]:
                exacts.append(exact)
            jug_vectors.append((t[1], t[0], jug[0], jug[1]))
            if n % 50 == 0:
                print("calibrated %d/%d" % (n, len(tasks)), flush=True)
    rows.sort(key=lambda r: (r["arm"], r["stem"]))
    pairs, rotations = juglet_pairs(), juglet_rotations()
    sign_bad = {}
    for arm, _, _, _ in ARMS:
        ws = []
        for stem in stems:
            if not tc.is_jug(stem):
                continue
            hit = next((v for a, s, is_jug, v in jug_vectors
                        if a == arm and s == stem and is_jug), None)
            if hit is not None:
                ws.append(rotations[tc.piece_no(stem) - 1] @ hit)
        assert len(ws) == 9, (arm, len(ws))
        sign_bad[arm] = sign_axis_guard(ws, pairs)
    signs = [(arm, sign_bad[arm]) for arm, _, _, _ in ARMS]
    tc.write_tsv(a.out, CAL_HEADER, [[r[k] for k in CAL_HEADER] for r in rows])
    summary = summarise(rows, exacts, signs)
    tc.write_tsv(a.summary, SUM_HEADER, [[r[k] for k in SUM_HEADER] for r in summary])
    with open(a.json, "w") as fh:
        json.dump(dict(stems=len(stems), rows=len(rows), arms=[a[0] for a in ARMS],
                       low_mult=float(LOW), baseline_exact=sum(exacts),
                       baseline_total=len(exacts), errors=errors,
                       mismatch=mismatch, summary=summary), fh, indent=1)
    for s in summary:
        print(json.dumps(s, sort_keys=True), flush=True)
    print("errors=%d exact=%d/%d" % (len(errors), sum(exacts), len(exacts)), flush=True)
    if errors or mismatch:
        print("FAIL: errors=%d mismatch=%s" % (len(errors), mismatch), flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
