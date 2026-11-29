#!/usr/bin/env python3
"""Ticket 04 Part D: three specified 190-DPI evidence figures."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import t04_common as common  # noqa: E402

DPI = 190
GALLERY = ["Pot_C_Piece_03", "Pot_D_Piece_27", "Pot_D_Piece_28", "Pot_I_Piece_25",
           "Pot_J_Piece_01", "Pot_J_Piece_08", "Pot_J_Piece_09", "Juglet_Piece_1",
           "Pot_J_Piece_02", "Pot_J_Piece_03"]


def sample(p, n, seed=4):
    p = np.asarray(p)
    if p.shape[1] <= n:
        return p
    ix = np.random.default_rng(seed).choice(p.shape[1], n, replace=False)
    return p[:, ix]


def scale_bar(ax, xyz, mm=20.0):
    lo, hi = xyz.min(axis=1), xyz.max(axis=1)
    span = np.maximum(hi - lo, mm * 1.1)
    origin = lo + np.array([0.06 * span[0], 0.04 * span[1], 0.03 * span[2]])
    end = origin + np.array([mm, 0.0, 0.0])
    ax.plot([origin[0], end[0]], [origin[1], end[1]], [origin[2], end[2]],
            color="black", linewidth=2.4, solid_capstyle="round")
    ax.text((origin[0] + end[0]) / 2.0, origin[1], origin[2] + 0.04 * span[2],
            "20 mm", color="black", fontsize=8, ha="center")
    return origin, end


def setup_3d(ax, xyz, bar=None):
    points = xyz.T if bar is None else np.vstack([xyz.T, bar[0][None, :], bar[1][None, :]])
    lo, hi = points.min(axis=0), points.max(axis=0)
    span = np.maximum(hi - lo, 1.0)
    mid = (lo + hi) / 2.0
    ax.set_xlim(mid[0] - span[0] * 0.58, mid[0] + span[0] * 0.58)
    ax.set_ylim(mid[1] - span[1] * 0.58, mid[1] + span[1] * 0.58)
    ax.set_zlim(mid[2] - span[2] * 0.58, mid[2] + span[2] * 0.58)
    ax.set_box_aspect(tuple(span))
    ax.view_init(elev=22, azim=-58)
    ax.set_axis_off()


def wall_metrics(c0, c1, stem):
    p0, p1 = common.positions_1x(c0, stem), common.positions_1x(c1, stem)
    d, med = common.distances_s1_s0(c0, c1, stem)
    band = (d - med) > 4.0
    wrap, _ = common.wrap_for_wall(c0, stem)
    gt = common.tc.gt_axis(stem)
    best = -1.0
    if gt is not None:
        v = common.tc.read_axis_lines(common.tc.axis09_path(stem))
        best = min(common.tc.line_angle_deg(v[0:3, i], gt[0:3]) for i in range(min(3, v.shape[1])))
    return p0, p1, band, wrap, float(band.mean()), med, best


def gallery(out, factor):
    rows = {r["stem"]: r for r in common.read_tsv(factor)}
    fig = plt.figure(figsize=(20, 14))
    for i, stem in enumerate(GALLERY):
        ax = fig.add_subplot(2, 5, i + 1, projection="3d")
        c0, c1 = common.wall_native(stem)
        p0, p1, band, wrap, frac, med, best = wall_metrics(c0, c1, stem)
        ax.scatter(*sample(p0, 16000, 10 + i), s=1.0, c="#2468c9", alpha=0.24, linewidths=0, rasterized=True)
        ax.scatter(*sample(p1[:, ~band], 9000, 20 + i), s=1.2, c="#16a6a0", alpha=0.32, linewidths=0, rasterized=True)
        if band.any():
            ax.scatter(*sample(p1[:, band], 22000, 30 + i), s=2.0, c="#f04424", alpha=0.92, linewidths=0, rasterized=True)
        allp = np.hstack([sample(p0, 10000), sample(p1, 10000)])
        bar = scale_bar(ax, allp)
        setup_3d(ax, allp, bar)
        short = stem.replace("Pot_", "").replace("Juglet_", "Juglet ")
        best_label = "n/a" if best < 0 else "%.2f°" % best
        ax.set_title("%s\nwrap %.1f° · protr %.1f%% · best %s" %
                     (short, wrap, 100.0 * frac, best_label), fontsize=10, pad=2)
    fig.suptitle("Ticket 04 — focal protrusion and angular wrap\n"
                 "S0 blue · S1 body teal · thickness-relative protrusion >4 mm orange-red", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.955))
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def summary_figure(out, factor, wrap):
    rows = [r for r in common.read_tsv(factor) if float(r["gt_best_deg"]) >= 0.0]
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.5))
    ax = axes[0]
    for label, mask, color in [("pass ≤10°", [float(r["gt_best_deg"]) <= 10 for r in rows], "#138a83"),
                                ("fail >10°", [float(r["gt_best_deg"]) > 10 for r in rows], "#d94732")]:
        rr = [r for r, m in zip(rows, mask) if m]
        ax.scatter([float(r["wrap_deg"]) for r in rr], [100 * float(r["off_s0_frac_4mm"]) for r in rr],
                   s=24, alpha=0.68, c=color, edgecolors="white", linewidths=0.25, label=label)
    offsets = {"Pot_J_Piece_01": (6, 7), "Pot_J_Piece_02": (6, -12),
               "Pot_J_Piece_03": (6, 7), "Juglet_Piece_1": (-54, 8)}
    by = {r["stem"]: r for r in rows}
    for stem, off in offsets.items():
        r = by[stem]
        ax.annotate(stem.replace("Pot_", "").replace("Juglet_", "Juglet "),
                    (float(r["wrap_deg"]), 100 * float(r["off_s0_frac_4mm"])),
                    xytext=off, textcoords="offset points", fontsize=9,
                    arrowprops={"arrowstyle": "-", "color": "0.35", "lw": 0.7})
    ax.set_xlabel("S0 angular wrap around GT axis (degrees)")
    ax.set_ylabel("S1 protrusion fraction, (d − median thickness) > 4 mm (%)")
    ax.set_title("All GT-scored pieces: wrap versus protrusion")
    ax.grid(alpha=0.2)
    ax.legend(frameon=False)
    ax = axes[1]
    wr = common.read_tsv(wrap)
    spans = [360, 270, 180, 135, 90]
    styles = {"FULL": ("o", "-"), "NO_HANDLE": ("s", "--")}
    for arm in ("FULL", "NO_HANDLE"):
        rr = sorted([r for r in wr if r["arm"] == arm], key=lambda r: -int(r["target_span_deg"]))
        x = [int(r["target_span_deg"]) for r in rr]
        marker, ls = styles[arm]
        ax.plot(x, [float(r["gt_rank0_deg"]) for r in rr], marker=marker, ls=ls, lw=2,
                label="%s rank-0" % arm, color="#c83f2d" if arm == "FULL" else "#176b9b")
        ax.plot(x, [float(r["gt_best_deg"]) for r in rr], marker=marker, ls=ls, lw=1.4, alpha=0.68,
                label="%s best-of-3" % arm, color="#ee8b3a" if arm == "FULL" else "#54a8c7")
    ax.axhline(10, color="black", ls=":", lw=1.4, label="10° failure threshold")
    ax.invert_xaxis()
    ax.set_xlabel("Handle-centred collar span (degrees; cropped 360 → 90)")
    ax.set_ylabel("GT axis error (degrees)")
    ax.set_title("Juglet_Piece_1: absorbed-handle wrap ablation")
    ax.grid(alpha=0.2)
    ax.legend(frameon=False, fontsize=8, ncol=2)
    fig.suptitle("Ticket 04 — factor separation and controlled azimuthal wrap", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def bridging(out, run, sweep):
    rows = {(r["stem"], r["arm"]): r for r in common.read_tsv(sweep)}
    fig, axes = plt.subplots(4, 2, figsize=(16, 16), subplot_kw={"projection": "3d"})
    for i, stem in enumerate(common.FOCAL):
        ax = axes[i, 0]
        dd = common.dump_dir(run, "baseline_t09", stem)
        xyz, _, ids, _ = common.read_dump_ply(str(dd / "r2_clusters_premerge.ply"))
        p = xyz / (common.tc.JUG_ROWS if common.tc.is_jug(stem) else 1.0)
        counts = Counter(int(x) for x in ids if int(x) >= 0)
        top = [k for k, _ in counts.most_common(2)]
        c3plus = sum(n for k, n in counts.items() if k not in top)
        colors = {"c1": "#2468c9", "c2": "#16a6a0", "c3+": "#f04424"}
        for label, mask, color in [
            ("c1", ids == top[0], colors["c1"]),
            ("c2", ids == top[1] if len(top) > 1 else np.zeros(ids.shape, dtype=bool), colors["c2"]),
            ("c3+", (ids >= 0) & ~np.isin(ids, top), colors["c3+"])]:
            if mask.any():
                ax.scatter(*sample(p[:, mask], 18000, 100 + i), s=1.2, c=color, alpha=0.42,
                           linewidths=0, rasterized=True, label=label)
        bar = scale_bar(ax, p)
        setup_3d(ax, sample(p, 18000, 200 + i), bar)
        r = rows[(stem, "baseline_t09")]
        ax.set_title("%s — pre-merge r2\n%d clusters · c1/c2/c3+ = %s / %s / %s" %
                     (stem, int(r["r2_n_clusters"]), r["r2_c1_pts"], r["r2_c2_pts"], c3plus), fontsize=10)
        ax.legend(frameon=False, fontsize=8, loc="upper right")
        ax = axes[i, 1]
        s0 = common.load_surface(run, "baseline_t09", stem, 0)
        s1 = common.load_surface(run, "baseline_t09", stem, 1)
        p0, p1, band, _, _, _, _ = wall_metrics(s0, s1, stem)
        ax.scatter(*sample(p0, 16000, 300 + i), s=1.0, c="#2468c9", alpha=0.25, linewidths=0, rasterized=True, label="S0")
        ax.scatter(*sample(p1[:, ~band], 10000, 400 + i), s=1.1, c="#16a6a0", alpha=0.36, linewidths=0, rasterized=True, label="S1 body")
        if band.any():
            ax.scatter(*sample(p1[:, band], 18000, 500 + i), s=1.8, c="#f04424", alpha=0.9,
                       linewidths=0, rasterized=True, label="protrusion")
        allp = np.hstack([sample(p0, 10000), sample(p1, 10000)])
        bar = scale_bar(ax, allp)
        setup_3d(ax, allp, bar)
        ax.set_title("%s — post-merge baseline\n%d accepted merges · %s · %s protrusion pts" %
                     (stem, int(r["merge_fired_count"]), r["bridged_stage"], r["s1_protrusion_pts"]), fontsize=10)
        ax.legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle("Ticket 04 — pre-merge r2 versus post-merge r3 on four focal pieces\n"
                 "Baseline arms only; protrusion uses each piece's baseline median thickness", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--renders", required=True)
    a = ap.parse_args()
    evidence, renders = Path(a.evidence), Path(a.renders)
    renders.mkdir(parents=True, exist_ok=True)
    paths = [renders / "Focal_10_protrusion_and_wrap_gallery.png",
             renders / "Factor_separation_and_juglet_wrap_ablation.png",
             renders / "Crease_bridging_rung2_vs_rung3_4pieces.png"]
    gallery(paths[0], evidence / "factor_table_157.tsv")
    summary_figure(paths[1], evidence / "factor_table_157.tsv", evidence / "juglet1_wrap_ablation.tsv")
    bridging(paths[2], a.run, evidence / "crease_sweep_4pieces.tsv")
    descriptions = ["2x5 focal S0/S1/protrusion gallery with wrap, fraction, GT error and 20 mm bars",
                    "two-panel corpus factor scatter and Juglet handle-centred wrap ablation",
                    "4x2 baseline pre-merge r2 versus post-merge r3 cluster/surface comparison"]
    rows, meta = [], []
    for p, desc in zip(paths, descriptions):
        with Image.open(p) as im:
            width, height = im.size
        size = p.stat().st_size
        if size <= 20 * 1024:
            raise RuntimeError("render too small: %s %d" % (p, size))
        rows.append([p.name, "renders/" + p.name, desc])
        meta.append({"name": p.name, "bytes": size, "dpi": DPI, "width": width, "height": height,
                     "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "description": desc})
        print("[D] %s %dx%d %d bytes" % (p.name, width, height, size), flush=True)
    common.write_tsv(evidence / "renders.tsv", ["name", "path", "description"], rows)
    (evidence / "render_metadata.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
