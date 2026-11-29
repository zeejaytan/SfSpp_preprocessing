#!/usr/bin/env python3
"""Mechanical Ticket 04 output gate; visual inspection remains separate."""
from __future__ import annotations
import argparse, csv, json, math, re, sys
from collections import Counter
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import t04_common as common
FACTOR = ["stem","vessel","wrap_axis_src","wrap_deg","med_thick_mm","off_s0_frac_4mm","off_s0_frac_1p5x","off_s0_p95_mm","off_s0_max_mm","s0_pts","s1_pts","s1_over_s0","c3_frac","s1_off_author_5mm_pct","gt_rank0_deg","gt_best_deg","flag_reason"]
WRAP = ["target_span_deg","arm","actual_wrap_deg","s0_pts","s1_pts","handle_pts","handle_frac_s1","k_axes","gt_rank0_deg","gt_best_deg","d_gt_mm"]
SWEEP = ["stem","arm","env_override","r2_n_clusters","r2_c1_pts","r2_c2_pts","r2_c3_pts","merge_fired_count","r3_s0_pts","r3_s1_pts","s1_protrusion_pts","bridged_stage"]
RENDERS = ["name","path","description"]
PNGS = ["Focal_10_protrusion_and_wrap_gallery.png","Factor_separation_and_juglet_wrap_ablation.png","Crease_bridging_rung2_vs_rung3_4pieces.png"]

def expected_theta(arm):
    return {"theta_2p5": 2.5, "theta_2p0": 2.0}.get(arm, 3.4)


def expected_override(stem, arm):
    value = {"baseline_t09": "none", "theta_2p5": "SFS_PAPER_THETA=2.5 SFS_SMOOTHNESS_DEG=2.5",
             "theta_2p0": "SFS_PAPER_THETA=2.0 SFS_SMOOTHNESS_DEG=2.0",
             "merge_dot_887": "SFS_MERGE_CLUSTER_DOT=0.887",
             "merge_dot_off": "SFS_MERGE_CLUSTER_DOT=0.0",
             "merge_dot_95": "SFS_MERGE_CLUSTER_DOT=0.95"}[arm]
    if stem == "Juglet_Piece_1" and arm not in ("theta_2p5", "theta_2p0"):
        return "SFS_PAPER_THETA=3.4" + ((" " + value) if value != "none" else "")
    return value


def read_table(path, header, count):
    with path.open(newline="") as fh:
        reader = csv.DictReader(fh, delimiter="\t")
        assert reader.fieldnames == header, (path, reader.fieldnames)
        rows = list(reader)
    assert len(rows) == count, (path, len(rows), count)
    assert all(None not in r and all(v is not None for v in r.values()) for r in rows), path
    return rows

def finite(row, keys):
    for k in keys:
        assert math.isfinite(float(row[k])), (row.get("stem"), k, row[k])

def check_mapping(path):
    details = json.loads(Path(path).read_text())
    assert len(details) == 20, (path, len(details))
    for d in details:
        theta = float(d["r2_json"]["theta"])
        assert abs(theta - expected_theta(d["arm"])) <= 1e-9, (d["stem"], d["arm"], theta)
        band = int(d["s1_protrusion_pts"])
        dist = d["mapping_distance"]
        bd = d["band_detail"]
        if band:
            assert float(bd["mapped_frac"]) >= 0.95, (d["stem"], d["arm"], bd)
            assert float(dist["r2_p95_mm"]) <= 0.1 + 1e-9, (d["stem"], d["arm"], dist)
            assert float(dist["r3_p95_mm"]) <= 0.1 + 1e-9, (d["stem"], d["arm"], dist)
        else:
            assert all(dist[k] is None for k in ("r2_p50_mm", "r2_p95_mm", "r3_p50_mm", "r3_p95_mm"))
            assert float(bd["mapped_frac"]) == 1.0
        stage = d["bridged_stage"]
        if stage == "growth_r2":
            assert float(bd["band_in_r2_top2_frac"]) >= 0.95
        elif stage == "merge_r3":
            assert float(bd["band_outside_r2_merged_into_r3_top2_frac"]) >= 0.95
        elif stage == "shattered":
            assert int(d["r2_json_cluster_count"]) < 2 or float(bd["mapped_frac"]) < 0.95
    print("PASS: 20 mapping diagnostics; effective theta exact; nonempty bands map within 0.1 mm")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--renders", required=True)
    ap.add_argument("--run-status")
    ap.add_argument("--details")
    a = ap.parse_args()
    ev, rd = Path(a.evidence), Path(a.renders)
    factor = read_table(ev / "factor_table_157.tsv", FACTOR, 157)
    assert len({r["stem"] for r in factor}) == 157
    assert sum(not r["stem"].startswith("Juglet_") for r in factor) == 148
    assert sum(r["stem"].startswith("Juglet_") for r in factor) == 9
    for r in factor:
        finite(r, FACTOR[3:16])
        assert 0 <= float(r["wrap_deg"]) <= 360
        assert 0 <= float(r["off_s0_frac_4mm"]) <= 1
        assert 0 <= float(r["off_s0_frac_1p5x"]) <= 1
        assert float(r["med_thick_mm"]) > 0
        assert int(r["s0_pts"]) > 0 and int(r["s1_pts"]) > 0
    wrap = read_table(ev / "juglet1_wrap_ablation.tsv", WRAP, 10)
    expected_wrap = {(s, a) for s in (360,270,180,135,90) for a in ("FULL","NO_HANDLE")}
    assert Counter((int(r["target_span_deg"]), r["arm"]) for r in wrap) == Counter({x:1 for x in expected_wrap})
    for r in wrap:
        finite(r, WRAP[2:])
        assert int(r["s0_pts"]) > 0 and int(r["s1_pts"]) > 0
        assert 0 <= float(r["actual_wrap_deg"]) <= 360
        assert 0 <= float(r["handle_frac_s1"]) <= 1
        if r["arm"] == "NO_HANDLE": assert int(r["handle_pts"]) == 0
    full360 = next(r for r in wrap if r["target_span_deg"] == "360" and r["arm"] == "FULL")
    assert int(full360["handle_pts"]) == 7658
    for span in (360, 270, 180, 135, 90):
        full = next(r for r in wrap if int(r["target_span_deg"]) == span and r["arm"] == "FULL")
        nohandle = next(r for r in wrap if int(r["target_span_deg"]) == span and r["arm"] == "NO_HANDLE")
        assert int(nohandle["s1_pts"]) == int(full["s1_pts"]) - int(full["handle_pts"])
    sweep = read_table(ev / "crease_sweep_4pieces.tsv", SWEEP, 20)
    expected = {(stem, arm) for stem in common.FOCAL for arm in (common.JUG_ARMS if stem == "Juglet_Piece_1" else common.POT_ARMS)}
    assert Counter((r["stem"], r["arm"]) for r in sweep) == Counter({x:1 for x in expected})
    for r in sweep:
        assert r["env_override"] == expected_override(r["stem"], r["arm"]), r
        finite(r, SWEEP[3:11])
        assert int(r["r2_n_clusters"]) >= 0 and int(r["merge_fired_count"]) >= 0
        assert r["bridged_stage"] in {"growth_r2","merge_r3","split_clean","shattered"}
        assert int(r["r3_s0_pts"]) > 0
        assert int(r["r3_s1_pts"]) > 0 or int(r["r2_n_clusters"]) == 1
    if a.details:
        check_mapping(a.details)
    renders = read_table(ev / "renders.tsv", RENDERS, 3)
    assert [r["name"] for r in renders] == PNGS
    for r in renders:
        assert r["path"] == "renders/" + r["name"]
        p = rd / r["name"]
        assert p.stat().st_size > 20 * 1024, p
        with Image.open(p) as im: im.verify()
        with Image.open(p) as im: dpi = im.info.get("dpi", (0,0))
        assert min(float(x) for x in dpi) >= 150, (p, dpi)
        print("PNG", p.name, p.stat().st_size, "bytes", dpi, "DPI")
    if a.run_status:
        text = Path(a.run_status).read_text()
        assert re.search(r"COMPLETED\s+0:0", text), text
    print("PASS: factor=157x17 wrap=10x11 sweep=20x12 renders=3" + (" sacct=COMPLETED/0:0" if a.run_status else ""))

if __name__ == "__main__":
    main()
