"""Ticket 06 Option A Step A: low-mult hysteresis sweep on two pieces."""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "t17"))
import t17_common as tc  # noqa: E402
from sfs_axes.appendage import trim_outer_appendages  # noqa: E402
from sfs_axes.potsac import run_potsac_union  # noqa: E402

DPI = 160
HIGH = 4.0
LOWS = (1.2, 1.4, 1.5, 1.6, 1.8)
STEMS = ("Pot_J_Piece_01", "Juglet_Piece_1")
DONOR = np.asarray([0.992676, 0.042854, 0.112950], dtype=float)
HEAD = ["arm", "stem", "high_mult", "low_mult", "s1_in_pts",
        "s1_dropped_pts", "frac_dropped", "med_thick_mm", "med_ref_mm",
        "k_axes", "gt_rank0_deg", "gt_best_deg",
        "donor_rank0_deg", "donor_best_deg"]
C_S0, C_KEEP, C_DROP = "#1f77b4", "#2a9d8f", "#e76f51"


def wall_path(stem, which):
    return os.path.join(tc.geom_dir(stem), stem + ".S%d" % which)


def keep_mask(C0, S1, low):
    out, _ = trim_outer_appendages(C0, S1, max_thick_mult=HIGH,
                                   low_thick_mult=low)
    mask = np.zeros(S1.shape[1], dtype=bool)
    j = 0
    for i in range(S1.shape[1]):
        if j < out.shape[1] and np.array_equal(S1[:, i], out[:, j]):
            mask[i] = True
            j += 1
    assert j == out.shape[1]
    return mask


def one(stem, low):
    C0 = tc.read_wall(wall_path(stem, 0), with_normals=True)
    S1 = tc.read_wall(wall_path(stem, 1), with_normals=True)
    if C0.shape[0] < 6:
        C0 = np.vstack([C0, np.zeros_like(C0)])
    if S1.shape[0] < 6:
        S1 = np.vstack([S1, np.zeros_like(S1)])
    d = cKDTree(np.ascontiguousarray(C0[0:3].T)).query(
        np.ascontiguousarray(S1[0:3].T), k=1)[0]
    med = float(np.median(d))
    seed = d > HIGH * med
    rest = d[~seed]
    med_ref = float(np.median(rest)) if rest.size else med
    out, info = trim_outer_appendages(C0, S1, max_thick_mult=HIGH,
                                      low_thick_mult=low)
    vt = run_potsac_union(C0, S1, seeds=range(10), step=10, max_candidates=6,
                          normalized=True, tri_select=True,
                          appendage_trim=True, appendage_mult=HIGH,
                          appendage_low_mult=low)
    gt = tc.gt_axis(stem)
    native = tc.JUG_ROWS if tc.is_jug(stem) else 1.0
    donor = -1.0 * np.ones(3) if tc.is_jug(stem) else DONOR
    rank0 = best = d_rank0 = d_best = -1.0
    if vt.shape[1] > 0:
        rank0 = tc.line_angle_deg(vt[0:3, 0], gt[0:3]) if gt is not None else -1.0
        best = min(tc.line_angle_deg(vt[0:3, i], gt[0:3])
                   for i in range(min(3, vt.shape[1]))) if gt is not None else -1.0
        if not tc.is_jug(stem):
            d_rank0 = tc.line_angle_deg(vt[0:3, 0], donor)
            d_best = min(tc.line_angle_deg(vt[0:3, i], donor)
                         for i in range(min(3, vt.shape[1])))
    arm = "hyst_%0.1f" % low
    row = dict(arm=arm, stem=stem, high_mult=HIGH, low_mult=low,
               s1_in_pts=info.n_in, s1_dropped_pts=info.n_dropped,
               frac_dropped=info.frac_dropped, med_thick_mm=med / native,
               med_ref_mm=med_ref / native, k_axes=vt.shape[1],
               gt_rank0_deg=rank0, gt_best_deg=best,
               donor_rank0_deg=d_rank0, donor_best_deg=d_best)
    return row


def render(outdir, data):
    fig, axes = plt.subplots(2, len(LOWS), figsize=(19.0, 7.0))
    for i, stem in enumerate(STEMS):
        native = tc.JUG_ROWS if tc.is_jug(stem) else 1.0
        C0_raw = tc.read_wall(wall_path(stem, 0), with_normals=False)[0:3]
        S1_raw = tc.read_wall(wall_path(stem, 1), with_normals=False)[0:3]
        C0, S1 = C0_raw / native, S1_raw / native
        for j, low in enumerate(LOWS):
            ax = axes[i, j]
            keep = keep_mask(C0_raw, S1_raw, low)
            for pts, col, s in ((C0[0:2].T, C_S0, 0.3),
                                (S1[0:2, keep].T, C_KEEP, 0.4),
                                (S1[0:2, ~keep].T, C_DROP, 0.9)):
                if len(pts):
                    ax.scatter(pts[:, 0], pts[:, 1], s=s, c=col,
                               linewidths=0, rasterized=True)
            ax.set_aspect("equal", adjustable="box")
            ax.set_xticks([])
            ax.set_yticks([])
            x0, x1 = ax.get_xlim()
            y0, y1 = ax.get_ylim()
            x, y = x0 + 0.05 * (x1 - x0), y0 + 0.06 * (y1 - y0)
            ax.plot([x, x + 20.0], [y, y], color="black", lw=2.0)
            ax.text(x + 10.0, y + 0.025 * (y1 - y0), "20 mm",
                    ha="center", fontsize=6)
            r = next(r for r in data if r["stem"] == stem
                     and abs(float(r["low_mult"]) - low) < 1e-9)
            label = "donor %.2f" % float(r["donor_best_deg"]) if not tc.is_jug(stem) else "no donor"
            ax.set_title("%s low=%.1f\nkept %d dropped %d (%.1f%%)\nGT best %.2f deg, %s" % (
                stem, low, r["s1_in_pts"] - r["s1_dropped_pts"],
                r["s1_dropped_pts"], 100.0 * float(r["frac_dropped"]),
                float(r["gt_best_deg"]), label), fontsize=7)
    fig.suptitle("Ticket 06 Option A: 4.0x hysteresis collar sweep (blue S0, teal kept, orange-red trimmed; 20 mm bar)", fontsize=12)
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, ms=6, label=t)
               for c, t in ((C_S0, "S0 body"), (C_KEEP, "kept S1"), (C_DROP, "trimmed S1"))]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=9, frameon=False)
    p = os.path.join(outdir, "Pot_J_01_hysteresis_sweep.png")
    fig.savefig(p, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="evidence/hysteresis_sweep_2pieces.tsv")
    ap.add_argument("--render", default="renders/Pot_J_01_hysteresis_sweep.png")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    tasks = [(s, low) for s in STEMS for low in LOWS]
    data = []
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        fut = {pool.submit(one, *t): t for t in tasks}
        for f in as_completed(fut):
            data.append(f.result())
    data.sort(key=lambda r: (r["stem"], float(r["low_mult"])))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\t".join(HEAD) + "\n")
        for r in data:
            fh.write("\t".join(str(r[k]) for k in HEAD) + "\n")
    outdir = os.path.dirname(a.render)
    os.makedirs(outdir, exist_ok=True)
    p = render(outdir, data)
    os.replace(p, a.render)
    print("sweep: %d rows, %s (%d bytes)" % (len(data), a.render,
                                             os.path.getsize(a.render)), flush=True)
    for r in data:
        print("%s low=%.1f dropped=%d gt_best=%.2f donor_best=%.2f" % (
            r["stem"], r["low_mult"], r["s1_dropped_pts"],
            r["gt_best_deg"], r["donor_best_deg"]), flush=True)


if __name__ == "__main__":
    main()
