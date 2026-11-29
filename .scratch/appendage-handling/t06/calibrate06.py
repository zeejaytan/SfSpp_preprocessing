"""Ticket 06: three-arm appendage-trim calibration over the 157 t09 pieces.

Runs the worktree sfs_axes on each canonical piece under baseline (no trim),
mult=3.0 and mult=2.5, records trim mechanics and GT axis accuracy, and
asserts the opt-out arm reproduces the saved axes09 files elementwise.
All corpus/run09 reads are strict; every write goes to the run directory.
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

from sfs_axes.appendage import trim_outer_appendages  # noqa: E402
from sfs_axes.io_axes import radial_axial_errors  # noqa: E402
from sfs_axes.potsac import run_potsac_union  # noqa: E402

CAL_HEADER = [
    "stem", "vessel", "arm", "s0_pts", "s1_in_pts", "s1_kept_pts",
    "s1_dropped_pts", "frac_dropped", "med_thick_mm", "max_ratio",
    "p95_ratio", "applied", "floor_blocked", "k_axes",
    "gt_rank0_deg", "gt_best_deg", "d_gt_mm",
]
SUM_HEADER = [
    "arm", "gt_141_k1", "gt_141_k3", "gt_141_med_r0_deg",
    "potj_01_rank0_deg", "potj_01_best_deg", "potg_k1_pass",
    "juglet_k1", "juglet_k3", "juglet_sign_guard",
    "sherds_trimmed_gt1pct", "baseline_exact_match",
]
ARMS = (("baseline", False, 3.0), ("mult_3p0", True, 3.0),
        ("mult_2p5", True, 2.5))
GT_TOL_DEG = 10.0


def wall_path(stem, which):
    return os.path.join(tc.geom_dir(stem), stem + ".S%d" % which)


def one_stem_arm(stem, arm, trim, mult):
    C0 = tc.read_wall(wall_path(stem, 0), with_normals=True)
    S1 = tc.read_wall(wall_path(stem, 1), with_normals=True)
    if C0.shape[0] < 6:
        C0 = np.vstack([C0, np.zeros_like(C0)])
    if S1.shape[0] < 6:
        S1 = np.vstack([S1, np.zeros_like(S1)])
    # Diagnostic record: the trim that WOULD apply at this multiplier.
    _, info = trim_outer_appendages(C0, S1, max_thick_mult=mult)
    vt = run_potsac_union(
        C0, S1, seeds=range(10), step=10, max_candidates=6,
        normalized=True, tri_select=True,
        appendage_trim=bool(trim), appendage_mult=float(mult))
    gt = tc.gt_axis(stem)
    rank0 = best = dmm = -1.0
    if gt is not None and vt.shape[1] > 0:
        rank0 = tc.line_angle_deg(vt[0:3, 0], gt[0:3])
        best = min(tc.line_angle_deg(vt[0:3, i], gt[0:3])
                   for i in range(min(3, vt.shape[1])))
        pos = vt[3:6, 0] / (tc.JUG_ROWS if tc.is_jug(stem) else 1.0)
        dmm = float(radial_axial_errors(gt[3:6], vt[0:3, 0], pos)[0])
    row = dict(stem=stem, vessel="JUG" if tc.is_jug(stem) else tc.pot_of(stem),
               arm=arm, s0_pts=C0.shape[1], s1_in_pts=info.n_in,
               s1_kept_pts=info.n_kept, s1_dropped_pts=info.n_dropped,
               frac_dropped=info.frac_dropped,
               med_thick_mm=info.med_thick_units, max_ratio=info.max_ratio,
               p95_ratio=info.p95_ratio, applied=int(bool(trim) and info.applied),
               floor_blocked=int(info.floor_blocked), k_axes=vt.shape[1],
               gt_rank0_deg=rank0, gt_best_deg=best, d_gt_mm=dmm)
    exact = 1
    if not trim:
        ax = tc.read_axis_lines(tc.axis09_path(stem))
        if ax.shape != vt.shape:
            exact = 0
        else:
            exact = int(float(np.max(np.abs(ax - vt))) < 1e-12)
    return row, exact, int(tc.is_jug(stem) and bool(trim) and vt.shape[1] > 0 and vt[2, 0] < 0)


def summarise(rows, exacts, signs):
    out = []
    for arm, trim, mult in ARMS:
        sub = [r for r in rows if r["arm"] == arm]
        gt = [r for r in sub if r["gt_rank0_deg"] >= 0.0]
        k1 = sum(1 for r in gt if r["gt_rank0_deg"] <= GT_TOL_DEG)
        k3 = sum(1 for r in gt if r["gt_best_deg"] <= GT_TOL_DEG)
        med = float(np.median([r["gt_rank0_deg"] for r in gt]))
        pj = next((r for r in sub if r["stem"] == "Pot_J_Piece_01"), None)
        pg = [r for r in gt if r["vessel"] == "G"]
        jug = [r for r in gt if r["vessel"] == "JUG"]
        sign_bad = sum(1 for a, bad in signs if a == arm and bad)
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
    tasks = [(s, arm, tr, m) for s in stems for arm, tr, m in ARMS]
    rows, exacts, signs, errors, mismatch = [], [], [], [], []
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        fut = {pool.submit(one_stem_arm, *t): t for t in tasks}
        for n, f in enumerate(as_completed(fut), 1):
            t = fut[f]
            try:
                row, exact, sb = f.result()
            except Exception as exc:  # keep the ticket honest
                errors.append("%s %s: %s" % (t[0], t[1], exc))
                continue
            rows.append(row)
            if not t[2] and not exact:
                mismatch.append(t[0])
            if not t[2]:
                exacts.append(exact)
            signs.append((t[1], sb))
            if n % 50 == 0:
                print("calibrated %d/%d" % (n, len(tasks)), flush=True)
    rows.sort(key=lambda r: ([x[0] for x in ARMS].index(r["arm"]),
                             stems.index(r["stem"])))
    tc.write_tsv(a.out, CAL_HEADER, [[r[k] for k in CAL_HEADER] for r in rows])
    summary = summarise(rows, exacts, signs)
    tc.write_tsv(a.summary, SUM_HEADER, [[r[k] for k in SUM_HEADER] for r in summary])
    with open(a.json, "w") as fh:
        json.dump(dict(stems=len(stems), rows=len(rows),
                       baseline_exact=sum(exacts), baseline_total=len(exacts),
                       errors=errors, mismatch=mismatch, summary=summary), fh, indent=1)
    for s in summary:
        print(json.dumps(s, sort_keys=True), flush=True)
    print("errors=%d exact=%d/%d" % (len(errors), sum(exacts), len(exacts)),
          flush=True)


if __name__ == "__main__":
    main()
