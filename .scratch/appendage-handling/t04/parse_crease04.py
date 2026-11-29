#!/usr/bin/env python3
"""Parse Ticket 04 Part B's twenty frozen-binary r2/r3 runs."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import t04_common as common  # noqa: E402

MERGE = re.compile(r"\[PAPER-234\] pass \d+: merge (\d+) into (\d+)")
RETRY = re.compile(r"\[RETRY-23\] piece=\S+ retry=(\d+)")
def query_nearest(tree, points):
    """Return (indices, distances); scipy.query itself returns (distances, indices)."""
    distances, indices = tree.query(points, k=1)
    return np.asarray(indices, dtype=int), np.asarray(distances, dtype=float)


OVERRIDES = {
    "baseline_t09": "none",
    "theta_2p5": "SFS_PAPER_THETA=2.5 SFS_SMOOTHNESS_DEG=2.5",
    "theta_2p0": "SFS_PAPER_THETA=2.0 SFS_SMOOTHNESS_DEG=2.0",
    "merge_dot_887": "SFS_MERGE_CLUSTER_DOT=0.887",
    "merge_dot_off": "SFS_MERGE_CLUSTER_DOT=0.0",
    "merge_dot_95": "SFS_MERGE_CLUSTER_DOT=0.95",
}


def expected_theta(arm):
    return {"theta_2p5": 2.5, "theta_2p0": 2.0}.get(arm, 3.4)


def env_override(stem, arm):
    value = OVERRIDES[arm]
    if common.tc.is_jug(stem) and arm not in ("theta_2p5", "theta_2p0"):
        return "SFS_PAPER_THETA=3.4" + ((" " + value) if value != "none" else "")
    return value


def cluster_sizes(ids):
    return Counter(int(x) for x in ids if int(x) >= 0)


def json_cluster_count(payload):
    """Frozen dumps store the ordered cluster-size array, not a scalar count."""
    value = payload["clusters"]
    return len(value) if isinstance(value, list) else int(value)


def check_dump_conservation(payload, sizes, npoints, rung):
    expected = sorted((int(x) for x in payload["clusters"]), reverse=True)
    observed = sorted(sizes.values(), reverse=True)
    if expected != observed:
        raise RuntimeError("%s cluster-size mismatch JSON=%s PLY=%s" % (rung, expected, observed))
    if "npts" in payload and int(payload["npts"]) != int(npoints):
        raise RuntimeError("%s JSON/PLY point mismatch JSON=%d PLY=%d" %
                           (rung, int(payload["npts"]), int(npoints)))
    if sum(observed) + int(payload["points_in_no_cluster"]) != int(npoints):
        raise RuntimeError("%s point-total mismatch clusters=%d no_cluster=%d ply=%d" %
                           (rung, sum(observed), int(payload["points_in_no_cluster"]), int(npoints)))


def classify_band(r2ids, r3ids, sizes2, sizes3, merges, band_count, mapped_count, r2n, tags3):
    """Deterministic geometry-ownership rule documented in README.md.

    A protrusion band must map to the exact rung clouds (0.1 mm tolerance).
    >=95% in r2's two largest clusters is growth_r2.  Otherwise >=95% of
    the band outside r2's top two must enter r3's top two through recorded
    multi-source merge lineage.  Unrelated merges do not count.  A band
    outside the body clusters is split_clean; uncertain mappings are
    shattered rather than guessed.
    """
    if band_count == 0:
        return "split_clean", {"mapped_frac": 1.0, "band_in_r2_top2_frac": 0.0,
                               "band_in_r3_top2_frac": 0.0}
    frac = mapped_count / float(band_count)
    top2 = [k for k, _ in sizes2.most_common(2)]
    top3 = [k for k, _ in sizes3.most_common(2)]
    f2 = float(np.mean(np.isin(r2ids, top2))) if mapped_count else 0.0
    f3 = float(np.mean(np.isin(r3ids, top3))) if mapped_count else 0.0
    outside = ~np.isin(r2ids, top2)
    lineage = np.zeros(r2ids.shape, dtype=bool)
    merged = np.zeros(r2ids.shape, dtype=bool)
    if tags3 is not None:
        for j, (source, dest) in enumerate(zip(r2ids, r3ids)):
            if 0 <= int(dest) < len(tags3):
                tagset = tags3[int(dest)]
                lineage[j] = int(source) in tagset
                merged[j] = len(tagset) > 1
    merged_frac = (float(np.mean(lineage[outside] & merged[outside] &
                                 np.isin(r3ids[outside], top3)))
                   if outside.any() else 0.0)
    detail = {"mapped_frac": frac, "band_in_r2_top2_frac": f2,
              "band_in_r3_top2_frac": f3,
              "band_outside_r2_merged_into_r3_top2_frac": merged_frac}
    if r2n < 2 or frac < 0.95:
        return "shattered", detail
    if f2 >= 0.95:
        return "growth_r2", detail
    if merges > 0 and merged_frac >= 0.95:
        return "merge_r3", detail
    return "split_clean", detail


def mapped_band_ids(ids2, ids3, mapped2, mapped3):
    """Select band points mapped to both rungs, including the empty-band case."""
    good = np.asarray(mapped2, dtype=bool) & np.asarray(mapped3, dtype=bool)
    return ids2[good], ids3[good], good


def parse_arm(run, stem, arm, baseline_med):
    cell = Path(run) / "logs" / "part_b" / arm / stem
    dd = common.dump_dir(run, arm, stem)
    r2j = json.loads((dd / "r2_clusters_premerge.json").read_text())
    theta = float(r2j["theta"])
    wanted_theta = expected_theta(arm)
    if abs(theta - wanted_theta) > 1e-9:
        raise RuntimeError("theta mismatch %s %s: JSON=%s expected=%s" %
                           (stem, arm, theta, wanted_theta))
    r3j = json.loads((dd / "r3_after_merge.json").read_text())
    xyz2, _, ids2, _ = common.read_dump_ply(str(dd / "r2_clusters_premerge.ply"))
    xyz3, _, ids3, _ = common.read_dump_ply(str(dd / "r3_after_merge.ply"))
    sizes2, sizes3 = cluster_sizes(ids2), cluster_sizes(ids3)
    r2n, r3n = json_cluster_count(r2j), json_cluster_count(r3j)
    check_dump_conservation(r2j, sizes2, xyz2.shape[1], "r2")
    check_dump_conservation(r3j, sizes3, xyz3.shape[1], "r3")
    log = (cell / "mesh.log").read_text(errors="replace")
    attempts = re.split(r"(?=\[PAPER-234\] paper grow:)", log)
    final_attempt = attempts[-1]
    accepted = MERGE.findall(final_attempt)
    retry_ids = RETRY.findall(final_attempt)
    if retry_ids and int(retry_ids[-1]) != int(r3j["retry"]):
        raise RuntimeError("retry mismatch %s %s: JSON=%s log=%s" %
                           (stem, arm, r3j["retry"], retry_ids[-1]))
    merges = len(r3j.get("merges", []))
    if merges != len(accepted):
        raise RuntimeError("merge count mismatch %s %s: JSON=%d final-attempt log=%d" %
                           (stem, arm, merges, len(accepted)))
    tags3 = r3j.get("cluster_pre_merge_tags")
    if not isinstance(tags3, list) or len(tags3) != r3n:
        raise RuntimeError("r3 lineage mismatch %s %s: clusters=%d tags=%s" %
                           (stem, arm, r3n, tags3))
    s0 = common.load_surface(run, arm, stem, 0)
    s1 = common.load_surface(run, arm, stem, 1)
    p0, p1 = common.positions_1x(s0, stem), common.positions_1x(s1, stem)
    if p0.shape[1] == 0:
        raise RuntimeError("missing mandatory S0 wall: %s %s" % (stem, arm))
    if p1.shape[1] == 0 and r2n != 1:
        raise RuntimeError("missing S1 wall for multi-cluster arm: %s %s" % (stem, arm))
    if p0.shape[1] and p1.shape[1]:
        d = cKDTree(p0.T).query(p1.T, k=1)[0]
        band = (d - baseline_med) > 4.0
    else:
        d, band = np.zeros(p1.shape[1]), np.zeros(p1.shape[1], dtype=bool)
    q = p1[:, band]
    mapped2 = mapped3 = np.zeros(0, dtype=bool)
    r2ids = r3ids = np.zeros(0, dtype=int)
    dist = {"r2_p50_mm": None, "r2_p95_mm": None, "r3_p50_mm": None, "r3_p95_mm": None}
    if q.shape[1]:
        r2q, d2 = query_nearest(cKDTree(xyz2.T / (common.tc.JUG_ROWS if common.tc.is_jug(stem) else 1.0)), q.T)
        r3q, d3 = query_nearest(cKDTree(xyz3.T / (common.tc.JUG_ROWS if common.tc.is_jug(stem) else 1.0)), q.T)
        mapped2, mapped3 = d2 <= 0.1, d3 <= 0.1
        # Frozen scipy returned object/float index scalars in the first run;
        # normalize explicitly before NumPy advanced indexing.
        r2ids = ids2[np.asarray(r2q, dtype=int)]
        r3ids = ids3[np.asarray(r3q, dtype=int)]
        dist = {"r2_p50_mm": float(np.median(d2)), "r2_p95_mm": float(np.percentile(d2, 95)),
                "r3_p50_mm": float(np.median(d3)), "r3_p95_mm": float(np.percentile(d3, 95))}
    band_ids2, band_ids3, good = mapped_band_ids(r2ids, r3ids, mapped2, mapped3)
    stage, band_detail = classify_band(band_ids2, band_ids3, sizes2, sizes3, merges,
                                       int(band.sum()), int(good.sum()), r2n, tags3)
    override = env_override(stem, arm)
    row = [stem, arm, override, r2n,
           sizes2.most_common(1)[0][1] if sizes2 else 0,
           sizes2.most_common(2)[1][1] if len(sizes2) > 1 else 0,
           sizes2.most_common(3)[2][1] if len(sizes2) > 2 else 0,
           merges, int(s0.shape[1]), int(s1.shape[1]), int(band.sum()), stage]
    detail = {"stem": stem, "arm": arm, "env_override": override,
              "r2_json": r2j, "r3_json": r3j,
              "r2_ply_clusters": len(sizes2), "r2_ply_points": int(xyz2.shape[1]),
              "r3_ply_clusters": len(sizes3), "r3_ply_points": int(xyz3.shape[1]),
               "r2_json_cluster_count": r2n, "r3_json_cluster_count": r3n,
               "r2_point_conservation": True, "r3_point_conservation": True,
              "accepted_merge_log_count": len(accepted),
               "accepted_merge_log_retry": int(retry_ids[-1]) if retry_ids else None,
               "baseline_med_thick_mm": baseline_med,
              "s1_protrusion_pts": int(band.sum()), "mapping_distance": dist,
              "band_detail": band_detail, "bridged_stage": stage}
    return row, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--details", required=True)
    a = ap.parse_args()
    rows, details = [], []
    for stem in common.FOCAL:
        s0 = common.load_surface(a.run, "baseline_t09", stem, 0)
        s1 = common.load_surface(a.run, "baseline_t09", stem, 1)
        _, med = common.distances_s1_s0(s0, s1, stem)
        arms = common.JUG_ARMS if common.tc.is_jug(stem) else common.POT_ARMS
        for arm in arms:
            row, detail = parse_arm(a.run, stem, arm, med)
            rows.append(row)
            details.append(detail)
            print("[B] %-15s %-14s r2=%2d c1=%7d c2=%7d c3=%7d merges=%d s1=%7d protr=%7d %s" %
                  (stem, arm, row[3], row[4], row[5], row[6], row[7], row[9], row[10], row[11]), flush=True)
    if len(rows) != 20:
        raise RuntimeError("expected 20 Part B rows, got %d" % len(rows))
    common.write_tsv(a.out, common.SWEEP_HEADER, rows)
    Path(a.details).parent.mkdir(parents=True, exist_ok=True)
    Path(a.details).write_text(json.dumps(details, indent=2) + "\n")


if __name__ == "__main__":
    main()
