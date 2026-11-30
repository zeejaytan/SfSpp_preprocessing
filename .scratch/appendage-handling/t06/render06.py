"""Ticket 06 renders: every >1% trimmed sherd, plus the two decisive pieces."""
import math
import os
import sys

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
C_S0, C_KEEP, C_DROP = "#1f77b4", "#2a9d8f", "#e76f51"
GALLERY = "Trimmed_sherds_3p0_vs_2p5_gallery.png"
DETAIL = "Pot_J_Piece_01_and_Juglet_1_trim_detail.png"


def rows(path):
    with open(path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        return [dict(zip(head, ln.rstrip("\n").split("\t"))) for ln in fh if ln.strip()]


def wall(stem, which):
    return os.path.join(tc.geom_dir(stem), "%s.S%d" % (stem, which))


def masks(C0, S1, mult):
    d = cKDTree(np.ascontiguousarray(C0[0:3].T)).query(
        np.ascontiguousarray(S1[0:3].T), k=1)[0]
    keep = d <= mult * float(np.median(d))
    floor = max(200, int(math.ceil(0.40 * S1.shape[1])))
    if keep.sum() < floor:
        keep = np.ones(S1.shape[1], dtype=bool)
    return keep


def scale_bar(ax):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    L = 20.0
    x, y = x0 + 0.04 * (x1 - x0), y0 + 0.06 * (y1 - y0)
    ax.plot([x, x + L], [y, y], color="black", lw=2.2)
    ax.text(x + L / 2, y + 0.025 * (y1 - y0), "20 mm", ha="center", fontsize=7)


def gallery(outdir, cal_rows):
    by = {(r["stem"], r["arm"]): r for r in cal_rows}
    stems = sorted({r["stem"] for r in cal_rows
                    if r["arm"] in ("mult_3p0", "mult_2p5")
                    and float(r["frac_dropped"]) > 0.01})
    assert stems, "no sherd exceeded the 1% trim floor"
    ncol, cols = 3, 6
    nrows = int(math.ceil(float(len(stems)) / ncol))
    fig = plt.figure(figsize=(17.0, max(6.0, 2.35 * nrows)))
    for i, stem in enumerate(stems):
        native = tc.JUG_ROWS if tc.is_jug(stem) else 1.0
        C0 = tc.read_wall(wall(stem, 0), with_normals=False)[0:3]
        S1 = tc.read_wall(wall(stem, 1), with_normals=False)[0:3]
        for j, arm in enumerate(("mult_3p0", "mult_2p5")):
            mult = 3.0 if j == 0 else 2.5
            ax = fig.add_subplot(nrows, cols, 6 * (i // ncol) + 2 * (i % ncol) + j + 1)
            keep = masks(C0, S1, mult)
            s0 = C0[0:2].T / native
            kept = S1[0:2, keep].T / native
            dropped = S1[0:2, ~keep].T / native
            for pts, col, s in ((s0, C_S0, 0.35), (kept, C_KEEP, 0.45), (dropped, C_DROP, 0.9)):
                if len(pts):
                    ax.scatter(pts[:, 0], pts[:, 1], s=s, c=col, linewidths=0, rasterized=True)
            Q = np.vstack([s0, kept, dropped]) if len(dropped) else np.vstack([s0, kept])
            ax.set_xlim(Q[:, 0].min(), Q[:, 0].max())
            ax.set_ylim(Q[:, 1].min(), Q[:, 1].max())
            ax.set_aspect("equal", adjustable="box")
            scale_bar(ax)
            r = by[(stem, arm)]
            ax.set_title("%s | %s\nkept %s dropped %s (%.1f%%) | GT r0 %.2f deg" % (
                stem, arm, r["s1_kept_pts"], r["s1_dropped_pts"],
                float(r["frac_dropped"]) * 100.0, float(r["gt_rank0_deg"])), fontsize=7)
            ax.set_xticks([])
            ax.set_yticks([])
    fig.suptitle("Ticket 06: every sherd trimmed >1%% at 3.0x or 2.5x median wall thickness (%d sherds; blue S0, teal kept, orange-red trimmed; 20 mm bar)" % len(stems), fontsize=12)
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, ms=6, label=t)
               for c, t in ((C_S0, "S0 body"), (C_KEEP, "kept S1"), (C_DROP, "trimmed S1"))]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=9, frameon=False)
    p = os.path.join(outdir, GALLERY)
    fig.savefig(p, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return p


def detail(outdir):
    stems = ["Pot_J_Piece_01", "Juglet_Piece_1"]
    fig = plt.figure(figsize=(15.0, 9.0))
    for i, stem in enumerate(stems):
        native = tc.JUG_ROWS if tc.is_jug(stem) else 1.0
        C0 = tc.read_wall(wall(stem, 0), with_normals=True)
        S1 = tc.read_wall(wall(stem, 1), with_normals=True)
        keep = masks(C0, S1, 3.0)
        data = [(C0[0:3].T / native, C_S0, 0.5),
                (S1[0:3, keep].T / native, C_KEEP, 0.6),
                (S1[0:3, ~keep].T / native, C_DROP, 1.3)]
        gt = tc.gt_axis(stem)
        ang, axes = {}, {}
        for label, tr in (("before", False), ("after", True)):
            vt = run_potsac_union(C0, S1, seeds=range(10), step=10,
                                  max_candidates=6, normalized=True, tri_select=True,
                                  appendage_trim=tr, appendage_mult=3.0)
            ang[label] = tc.line_angle_deg(vt[0:3, 0], gt[0:3])
            axes[label] = vt[:, 0].copy()

        def segment(vt):
            v = np.asarray(vt, dtype=float).reshape(-1)
            w = v[0:3] / np.linalg.norm(v[0:3])
            p0 = v[3:6] / native
            ts = [np.dot(p[:, :3] - p0, w) for p, _, _ in data if len(p)]
            assert ts, "no points to span the rank-0 line"
            lo = min(float(np.min(t)) for t in ts)
            hi = max(float(np.max(t)) for t in ts)
            return p0 + lo * w, p0 + hi * w

        seg = {label: segment(vt) for label, vt in axes.items()}
        for j, view in enumerate(("3D", "XY", "XZ")):
            if view == "3D":
                ax = fig.add_subplot(2, 3, 3 * i + j + 1, projection="3d")
                for pts, col, s in data:
                    ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], s=s, c=col,
                               linewidths=0, alpha=0.7)
                ax.set_title("%s 3D | rank0 %.2f -> %.2f deg" % (stem, ang["before"], ang["after"]), fontsize=9)
                x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); z0, z1 = ax.get_zlim()
                bx = x0 + 0.05 * (x1 - x0); by = y0 + 0.05 * (y1 - y0); bz = z0 + 0.05 * (z1 - z0)
                ax.plot([bx, bx + 20.0], [by, by], [bz, bz], color="black", lw=2.2)
                ax.text(bx + 10.0, by, bz + 0.03 * (z1 - z0), "20 mm", fontsize=7)
                for label, col, ls in (("before", "#9467bd", "--"),
                                       ("after", "#8c564b", "-.")):
                    a, b = seg[label]
                    ax.plot([a[0], b[0]], [a[1], b[1]], [a[2], b[2]],
                            color=col, ls=ls, lw=2.2)
            else:
                ax = fig.add_subplot(2, 3, 3 * i + j + 1)
                cols = (0, 1) if view == "XY" else (0, 2)
                for pts, col, s in data:
                    ax.scatter(pts[:, cols[0]], pts[:, cols[1]], s=s, c=col, linewidths=0, rasterized=True)
                Q = np.vstack([p[0][:, cols] for p in data])
                for label, col, ls in (("before", "#9467bd", "--"),
                                       ("after", "#8c564b", "-.")):
                    a, b = seg[label]
                    ax.plot([a[cols[0]], b[cols[0]]], [a[cols[1]], b[cols[1]]],
                            color=col, ls=ls, lw=2.2)
                ax.set_xlim(Q[:, 0].min(), Q[:, 0].max())
                ax.set_ylim(Q[:, 1].min(), Q[:, 1].max())
                ax.set_aspect("equal", adjustable="box")
                scale_bar(ax)
                ax.set_title("%s %s | rank0 %.2f -> %.2f deg" % (
                    stem, view, ang["before"], ang["after"]), fontsize=9)
    fig.suptitle("Ticket 06: kept vs trimmed outer wall at 3.0x; before/after rank-0 angle to the geometric-truth axis; 20 mm bar; blue S0, teal kept, orange-red trimmed", fontsize=12)
    handles = [plt.Line2D([], [], color="#9467bd", ls="--", lw=2.2, label="before rank0"),
               plt.Line2D([], [], color="#8c564b", ls="-.", lw=2.2, label="after rank0")]
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=9, frameon=False)
    p = os.path.join(outdir, DETAIL)
    fig.savefig(p, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return p


def main():
    outdir = "renders"
    os.makedirs(outdir, exist_ok=True)
    cal = rows("evidence/trim_cal_157.tsv")
    p1 = gallery(outdir, cal)
    p2 = detail(outdir)
    n = len({r["stem"] for r in cal
             if r["arm"] in ("mult_3p0", "mult_2p5")
             and float(r["frac_dropped"]) > 0.01})
    with open("evidence/renders.tsv", "w") as fh:
        fh.write("view\tpath\tnote\n")
        fh.write("gallery\t%s\t%d sherds trimmed >1%%, 3.0x vs 2.5x\n" % (p1, n))
        fh.write("detail\t%s\tPot_J_Piece_01 + Juglet_Piece_1, 3D/XY/XZ\n" % p2)
    for p in (p1, p2):
        print("%s %d bytes" % (p, os.path.getsize(p)), flush=True)


if __name__ == "__main__":
    main()
