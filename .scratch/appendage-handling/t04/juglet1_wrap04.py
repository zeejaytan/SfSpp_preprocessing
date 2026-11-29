#!/usr/bin/env python3
"""Ticket 04 Part C: handle-centred Juglet_Piece_1 azimuthal-wrap ablation."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import t04_common as common  # noqa: E402

STEM = "Juglet_Piece_1"
SPANS = [360, 270, 180, 135, 90]


def span_mask(delta, span):
    """Boolean azimuth selection; 360 degrees keeps every point."""
    if span == 360:
        return np.ones(np.asarray(delta).shape, dtype=bool)
    return np.abs(delta) <= np.deg2rad(span / 2.0)


def arm_mask(keep, handle, arm):
    if arm == "FULL":
        return keep.copy()
    if arm == "NO_HANDLE":
        return keep & ~handle
    raise ValueError("unknown ablation arm: %s" % arm)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t03", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    a = ap.parse_args()
    dl = common.load_t03(a.t03)
    c0, c1 = common.wall_native(STEM)
    p0, p1 = common.positions_1x(c0, STEM), common.positions_1x(c1, STEM)
    d, _ = common.distances_s1_s0(c0, c1, STEM)
    handle = d > 4.0
    if int(handle.sum()) != 7658:
        raise RuntimeError("Ticket 17 handle identity changed: expected 7658, got %d" % int(handle.sum()))
    gt = common.tc.gt_axis(STEM)
    phi0_points = common.angular_offsets(p1[:, handle], gt)
    phi0 = float(np.arctan2(np.sin(phi0_points).mean(), np.cos(phi0_points).mean()))
    phi0_all = common.angular_offsets(np.hstack([p0, p1]), gt)
    delta = np.arctan2(np.sin(phi0_all - phi0), np.cos(phi0_all - phi0))
    mask0_all, mask1_all = delta[:p0.shape[1]], delta[p0.shape[1]:]
    rows, details = [], []
    for span in SPANS:
        keep0 = span_mask(mask0_all, span)
        keep1 = span_mask(mask1_all, span)
        for arm in ("FULL", "NO_HANDLE"):
            k0 = keep0.copy()
            k1 = arm_mask(keep1, handle, arm)
            cc0 = np.ascontiguousarray(c0[:, k0])
            cc1 = np.ascontiguousarray(c1[:, k1])
            if cc0.shape[1] < 3 or cc1.shape[1] < 3:
                raise RuntimeError("empty ablation wall span=%s arm=%s" % (span, arm))
            vt, costs = common.solve_axes(dl, cc0, cc1)
            rank0, best, dmm = common.score_juglet_axis(dl, vt, gt)
            actual_wrap = common.tc.wrap_deg(common.positions_1x(cc0, STEM).T, gt)
            hp = int((k1 & handle).sum())
            frac = hp / float(max(cc1.shape[1], 1))
            rows.append([span, arm, "%.6f" % actual_wrap, int(cc0.shape[1]), int(cc1.shape[1]),
                         hp, "%.6f" % frac, int(vt.shape[1]), "%.6f" % rank0,
                         "%.6f" % best, "%.6f" % dmm])
            details.append({"target_span_deg": span, "arm": arm, "actual_wrap_deg": actual_wrap,
                            "s0_pts": int(cc0.shape[1]), "s1_pts": int(cc1.shape[1]),
                            "handle_pts": hp, "k_axes": int(vt.shape[1]),
                            "gt_rank0_deg": rank0, "gt_best_deg": best, "d_gt_mm": dmm,
                            "costs": [float(x) for x in np.asarray(costs)[:6]]})
            print("[C] span=%3d %-9s wrap=%7.2f s0=%6d s1=%6d handle=%5d k=%2d rank0=%8.4f best=%8.4f d=%7.4f" %
                  (span, arm, actual_wrap, cc0.shape[1], cc1.shape[1], hp, vt.shape[1], rank0, best, dmm), flush=True)
    common.write_tsv(a.out, common.WRAP_HEADER, rows)
    by = {(r["target_span_deg"], r["arm"]): r for r in details}
    comparisons = []
    for span in SPANS:
        f, n = by[(span, "FULL")], by[(span, "NO_HANDLE")]
        comparisons.append({"span": span, "full_rank0": f["gt_rank0_deg"],
                            "nohandle_rank0": n["gt_rank0_deg"],
                            "rank0_delta": abs(f["gt_rank0_deg"] - n["gt_rank0_deg"]),
                            "full_best": f["gt_best_deg"], "nohandle_best": n["gt_best_deg"],
                            "full_fails_10": f["gt_rank0_deg"] > 10.0,
                            "breaks_vs_nohandle_10": abs(f["gt_rank0_deg"] - n["gt_rank0_deg"]) > 10.0})
    broken = [c for c in comparisons if c["breaks_vs_nohandle_10"]]
    summary = {"stem": STEM, "handle_rule": "d(S1,S0) > 4.0 mm in 1x frame",
               "handle_pts_full": int(handle.sum()), "phi0_rad": phi0,
               "spans": SPANS, "arms": details, "comparisons": comparisons,
               "first_span_descending_that_breaks_vs_nohandle": broken[0]["span"] if broken else None,
               "break_rule": "abs(FULL rank0 - NO_HANDLE rank0) > 10 degrees"}
    Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(a.summary).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"first_break_span": summary["first_span_descending_that_breaks_vs_nohandle"],
                      "comparisons": comparisons}, indent=2), flush=True)


if __name__ == "__main__":
    main()
