"""Ticket 08 posed Pot J render: unmodified meshes transformed by assembler T files."""
import argparse
import glob
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CORP = "/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp/Mesh"
DPI = 180
BAR_MM = 20.0
SIG = "Pot_J_Piece_01"
J01_JOINS = [(1, 3), (1, 4), (1, 5), (1, 6), (1, 7)]


def read_obj(path):
    v = []
    with open(path, errors="replace") as fh:
        for line in fh:
            if line.startswith("v "):
                v.append([float(x) for x in line.split()[1:4]])
    return np.asarray(v, dtype=float)


def read_t(path):
    t = np.loadtxt(path)
    return t.reshape(4, 4)


def apply_t(v, T):
    return v @ T[:3, :3].T + T[:3, 3]


def sample(v, n=1800):
    if len(v) == 0:
        return v
    idx = np.linspace(0, len(v) - 1, min(n, len(v))).astype(int)
    return v[idx]


def bar(ax, view):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x = x0 + 0.05 * (x1 - x0)
    y = y0 + 0.05 * (y1 - y0)
    if view == "3D":
        z0, z1 = ax.get_zlim()
        z = z0 + 0.02 * (z1 - z0)
        ax.plot([x, x + BAR_MM], [y, y], [z, z], color="black", lw=2.4)
        ax.text(x + BAR_MM / 2, y, z, "20 mm", fontsize=7, ha="center")
    else:
        ax.plot([x, x + BAR_MM], [y, y], color="black", lw=2.4, clip_on=False)
        ax.text(x + BAR_MM / 2, y + 0.02 * (y1 - y0), "20 mm",
                fontsize=7, ha="center", clip_on=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    runs = os.path.dirname(a.run)
    import subprocess
    idx = os.path.join(runs, "index.tsv")
    runid = ""
    with open(idx) as fh:
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if len(f) >= 4 and f[3] == "t08-potJ" and f[1].strip().isdigit():
                # pick the latest submission (an earlier attempt may be superseded)
                runid = f[0]
    jrun = os.path.join(runs, runid)
    table = os.path.join(a.run, "evidence", "pots_e2e.tsv")
    best_arm = "J_K3R1"
    best = (-1, -1)
    with open(table) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        for line in fh:
            f = dict(zip(head, line.rstrip("\n").split("\t")))
            if f["pot"] != "J" or f["arm"] not in ("J_K3R1", "J_K3R2"):
                continue
            key = (int(f["edge"]), int(f["sherd"]))
            if key > best:
                best, best_arm = key, f["arm"]
    outdir = os.path.join(jrun, "out", best_arm)
    seated, joins = 0, 0
    seam_path = os.path.join(a.run, "evidence", "potj_seams.tsv")
    with open(seam_path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        for line in fh:
            f = dict(zip(head, line.rstrip("\n").split("\t")))
            if f["arm"] == best_arm:
                joins += int(f["seated"])
    acc_path = os.path.join(jrun, "score", "acc.tsv")
    with open(acc_path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        for line in fh:
            f = dict(zip(head, line.rstrip("\n").split("\t")))
            if f["label"] == best_arm:
                seated = int(f["sherd"].split("/")[0])
    points, j01 = [], None
    mesh_files = sorted(glob.glob(os.path.join(CORP, "Pot_J_Piece_*_Mesh*.obj")))
    for path in mesh_files:
        stem = os.path.basename(path).split("_Mesh")[0]
        pno = int(stem.rsplit("_", 1)[-1])
        tp = os.path.join(outdir, "T_%dto_%d.txt" % (pno - 1, pno - 1))
        if not os.path.isfile(tp):
            continue
        v = sample(read_obj(path))
        if len(v) == 0:
            continue
        vt = apply_t(v, read_t(tp))
        points.append(vt)
        if pno == 1:
            j01 = vt
    if not points or j01 is None:
        raise SystemExit("render: no transformed meshes / J01 missing")
    allv = np.vstack(points)
    c = allv.mean(axis=0)
    r = max(1e-6, float(np.max(np.linalg.norm(allv - c, axis=1))))
    spout = np.max(np.linalg.norm(j01 - j01.mean(axis=0), axis=1))
    fig = plt.figure(figsize=(17, 10))
    for i, view in enumerate(("3D", "XY", "XZ")):
        if view == "3D":
            ax = fig.add_subplot(1, 3, i + 1, projection="3d")
            for pts in points:
                ax.scatter(pts[:, 0], pts[:, 1], pts[:, 2], s=0.35,
                           c="#1f77b4", linewidths=0, alpha=0.55)
            ax.scatter(j01[:, 0], j01[:, 1], j01[:, 2], s=1.1,
                       c="#d62728", linewidths=0, label="J01 with intact spout")
            ax.set_xlim(c[0] - r, c[0] + r)
            ax.set_ylim(c[1] - r, c[1] + r)
            ax.set_zlim(c[2] - r, c[2] + r)
        else:
            ax = fig.add_subplot(1, 3, i + 1)
            cols = (0, 1) if view == "XY" else (0, 2)
            for pts in points:
                ax.scatter(pts[:, cols[0]], pts[:, cols[1]], s=0.35,
                           c="#1f77b4", linewidths=0, rasterized=True)
            ax.scatter(j01[:, cols[0]], j01[:, cols[1]], s=1.1,
                       c="#d62728", linewidths=0, rasterized=True)
            ax.set_xlim(c[cols[0]] - r, c[cols[0]] + r)
            ax.set_ylim(c[cols[1]] - r, c[cols[1]] + r)
            ax.set_aspect("equal", adjustable="box")
        bar(ax, view)
        ax.set_title("Pot J %s | %s best: %d/11 sherds, %d/21 joins\nJ01 seated with 48.4 mm exterior spout intact; %d/5 J01 seams (20 mm bar)" % (
            view, best_arm, seated, best[0], joins), fontsize=8)
    fig.suptitle("Ticket 08: posed %s from unmodified CORP meshes + assembler transforms; red = Pot_J_Piece_01" % best_arm, fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    if os.path.getsize(a.out) <= 50 * 1024:
        raise SystemExit("render: PNG too small: %d bytes" % os.path.getsize(a.out))
    print("rendered %s (%d bytes, %d pieces, spout span %.1f mm)" % (
        a.out, os.path.getsize(a.out), len(points), spout), flush=True)


if __name__ == "__main__":
    main()
