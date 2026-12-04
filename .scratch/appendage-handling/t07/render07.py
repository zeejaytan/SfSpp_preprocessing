"""Ticket 07 contact sheet: flagged/missed pieces, 3D + XZ, 20 mm bars."""
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cal07_common import PRIMARY5, rows, wall_paths

import t17_common as tc

DPI = 160
S0, S1, AXIS = "#1f77b4", "#e76f51", "#6a3d9a"
OUT = "renders/Standalone_flagged_contact_sheet.png"


def scale_bar(ax):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x, y = x0 + 0.04 * (x1 - x0), y0 + 0.06 * (y1 - y0)
    ax.plot([x, x + 20.0], [y, y], color="black", lw=2.4)
    ax.text(x + 10.0, y + 0.03 * (y1 - y0), "20 mm", ha="center", fontsize=7)


def axis_segment(vt, pts, native):
    w = np.asarray(vt[0:3, 0], dtype=float)
    n = float(np.linalg.norm(w))
    if n < 1e-12:
        return None
    w = w / n
    p0 = np.asarray(vt[3:6, 0], dtype=float) / native
    t = np.asarray([np.dot(p - p0, w) for p in pts], dtype=float)
    return p0 + float(t.min()) * w, p0 + float(t.max()) * w


def draw(ax, r, view, vt):
    native = tc.JUG_ROWS if r["vessel"] == "JUG" else 1.0
    s0, s1 = wall_paths(r["dataset"], r["stem"])
    C0 = tc.read_wall(s0, with_normals=False)[0:3].T / native
    C1 = tc.read_wall(s1, with_normals=False)[0:3].T / native
    seg = axis_segment(vt, np.vstack([C0, C1]), native)
    if view == "3D":
        for pts, col, sz in ((C0, S0, 0.35), (C1, S1, 0.55)):
            ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], s=sz, c=col,
                       linewidths=0, rasterized=True)
        if seg is not None:
            ax.plot([seg[0][0], seg[1][0]], [seg[0][1], seg[1][1]],
                    [seg[0][2], seg[1][2]], c=AXIS, lw=2.0)
        Q = np.vstack([C0, C1])
        ax.set_xlim(Q[:, 0].min(), Q[:, 0].max())
        ax.set_ylim(Q[:, 1].min(), Q[:, 1].max())
        ax.set_zlim(Q[:, 2].min(), Q[:, 2].max())
        x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim(); z0, _ = ax.get_zlim()
        x, y = x0 + 0.04 * (x1 - x0), y0 + 0.04 * (y1 - y0)
        ax.plot([x, x + 20.0], [y, y], [z0, z0], color="black", lw=2.4)
        ax.text(x + 10.0, y, z0, "20 mm", color="black", fontsize=7)
        ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)"); ax.set_zlabel("z (mm)")
    else:
        for pts, col, sz in ((C0, S0, 0.35), (C1, S1, 0.55)):
            ax.scatter(pts[:, 0], pts[:, 2], s=sz, c=col,
                       linewidths=0, rasterized=True)
        if seg is not None:
            ax.plot([seg[0][0], seg[1][0]], [seg[0][2], seg[1][2]],
                    c=AXIS, lw=2.0)
        Q = np.vstack([C0, C1])
        ax.set_xlim(Q[:, 0].min(), Q[:, 0].max())
        ax.set_ylim(Q[:, 2].min(), Q[:, 2].max())
        ax.set_aspect("equal", adjustable="box")
        scale_bar(ax)
        ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)")
    ax.set_title("%s | %s | %s\nl2/l1=%.3f thick/l2=%.3f wrap=%.1f deg\nflagged=%s reasons=%s"
                 % (r["stem"], r["dataset"], r["label_group"],
                    float(r["l2_over_l1"]), float(r["thick_over_l2"]),
                    float(r["wrap_deg"]), r["flagged"], r["reasons"]), fontsize=8)


def main():
    _, allrows = rows("evidence/flag_cal_178.tsv")
    selected = [r for r in allrows
                if (r["dataset"] == "excluded_t02" and int(r["flagged"]))
                or (r["dataset"] == "corpus_t09" and int(r["flagged"]))
                or (r["stem"] in PRIMARY5 and not int(r["flagged"]))]
    if not selected:
        selected = [r for r in allrows if r["stem"] in PRIMARY5]
    assert selected, "no pieces selected for contact sheet"
    cache = np.load("work/axes_178.npz")
    n = len(selected)
    fig = plt.figure(figsize=(15.0, max(7.0, 4.6 * n)))
    for i, r in enumerate(selected):
        vt = np.asarray(cache[r["dataset"] + "__" + r["stem"]], dtype=float)
        ax3 = fig.add_subplot(n, 2, 2 * i + 1, projection="3d")
        ax2 = fig.add_subplot(n, 2, 2 * i + 2)
        draw(ax3, r, "3D", vt)
        draw(ax2, r, "XZ", vt)
    fig.suptitle("Ticket 07 standalone appendage advisory: blue S0, orange S1, purple rank-0 axis, 20 mm bars (%d pieces)" % n,
                 fontsize=11)
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.97))
    fig.savefig(OUT, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    nbytes = os.path.getsize(OUT)
    assert nbytes > 20 * 1024, (OUT, nbytes)
    with open("evidence/renders.tsv", "w") as fh:
        fh.write("name\tpath\tbytes\n")
        fh.write("standalone_flagged_contact_sheet\t%s\t%d\n" % (OUT, nbytes))
    print("rendered %d pieces -> %s (%d bytes)" % (n, OUT, nbytes), flush=True)


if __name__ == "__main__":
    main()
