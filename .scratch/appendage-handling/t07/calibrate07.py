"""Ticket 07 Stage A: 157+21 feature table, axes cache, simple-rule grid.

Reads RUN09/T02 walls strictly read-only; writes only into the Slurm run dir.
The shipped appendage.py code computes every feature; this script never edits
geometry or axes and never uses a per-pot or mm threshold.
"""
import argparse
import itertools
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from cal07_common import (FEATURE_HEADER, PRIMARY5, AMBIG3,
                          cache_key, label_group, tasks, vessel, wall_paths)
from sfs_axes import appendage
from sfs_axes.appendage import compute_standalone_features, trim_outer_appendages
from sfs_axes.potsac import run_potsac_union

import t17_common as tc

L2_LIST = (0.20, 0.30, 0.40, 0.50, 0.60, 0.70)
L3_LIST = (0.10, 0.20, 0.30, 0.40, 0.50)
THICK_LIST = (0.08, 0.12, 0.16, 0.20, 0.24, 0.28, 0.35)
WRAP_LIST = (10.0, 20.0, 30.0, 45.0, 60.0, 90.0)
RES_LIST = (0.01, 0.02, 0.04, 0.06, 0.08, 0.12)
SPREAD_LIST = (3.0, 5.0, 8.0, 12.0, 16.0, 25.0)
PERMISSIVE = dict(l2=0.70, l3=0.10, thick=0.08, wrap=90.0,
                  res=0.01, spread=25.0)
TH_KEYS = ("l2", "l3", "thick", "wrap", "res", "spread")
GRID_HEADER = ["l2_l1_max", "l3_l2_min", "thick_l2_min", "wrap_max_deg",
               "res_min", "spread_min_deg", "active_features",
               "corpus_flagged", "corpus_fpr_pct", "primary_recalled",
               "ambig_flagged", "excl_body_flagged", "meets_target"]


def one_stem(task):
    dataset, stem = task
    s0, s1 = wall_paths(dataset, stem)
    C0 = tc.read_wall(s0, with_normals=True)
    C1 = tc.read_wall(s1, with_normals=True)
    if C0.shape[0] < 6:
        C0 = np.vstack([C0, np.zeros_like(C0)])
    if C1.shape[0] < 6:
        C1 = np.vstack([C1, np.zeros_like(C1)])
    vt = run_potsac_union(
        C0, C1, seeds=range(10), step=10, max_candidates=6,
        normalized=True, tri_select=True, appendage_trim=True,
        appendage_mult=float(appendage.APPENDAGE_MULT),
        appendage_low_mult=float(appendage.APPENDAGE_LOW_MULT))
    f = compute_standalone_features(C0, C1, vt)
    _, info = trim_outer_appendages(C0, C1)
    native = tc.JUG_ROWS if tc.is_jug(stem) else 1.0
    med_mm = float(info.med_thick_units) / native
    row = dict(dataset=dataset, stem=stem, vessel=vessel(stem),
               label_group=label_group(dataset, stem),
               s0_pts=C0.shape[1], s1_pts=C1.shape[1],
               med_thick_mm=med_mm,
               l2_over_l1=f["l2_over_l1"], l3_over_l2=f["l3_over_l2"],
               thick_over_l2=f["thick_over_l2"], wrap_deg=f["wrap_deg"],
               med_norm_res=f["med_norm_res"],
               arm_spread_deg=f["arm_spread_deg"], k_axes=vt.shape[1])
    return row, vt, med_mm


def decide(row, th):
    """Exactly the shipped compact/weak/disagreement rule, with grid values."""
    l2, l3 = float(row["l2_over_l1"]), float(row["l3_over_l2"])
    thick, wrap = float(row["thick_over_l2"]), float(row["wrap_deg"])
    res, spread = float(row["med_norm_res"]), float(row["arm_spread_deg"])
    reasons = []
    if thick >= th["thick"]:
        narrow = 0.0 <= l2 <= th["l2"]
        blocky = l3 >= th["l3"]
        weak = 0.0 <= wrap <= th["wrap"]
        if narrow and (blocky or weak):
            reasons.append("compact_cross_section")
        if weak:
            reasons.append("weak_wall_support")
    if (spread >= th["spread"] and res >= th["res"]
            and 0.0 <= wrap <= th["wrap"]):
        reasons.append("axis_disagreement")
    return bool(reasons), tuple(reasons)


def evaluate(rows, th):
    corpus = [r for r in rows if r["dataset"] == "corpus_t09"]
    excl = [r for r in rows if r["dataset"] == "excluded_t02"]
    cf = sum(decide(r, th)[0] for r in corpus)
    prim = sum(decide(r, th)[0] for r in excl
               if r["label_group"] == "primary_5")
    amb = sum(decide(r, th)[0] for r in excl
              if r["label_group"] == "ambig_3")
    body = sum(decide(r, th)[0] for r in excl
               if r["label_group"] == "excl_body_13")
    return dict(corpus_flagged=cf, corpus_fpr_pct=100.0 * cf / len(corpus),
                primary_recalled=prim, ambig_flagged=amb,
                excl_body_flagged=body,
                meets_target=int(prim >= 3 and cf <= 8))


def auc(pos, neg, higher=True):
    """Rank AUC of one feature for primary_5 vs corpus body sherds."""
    if not pos or not neg:
        return -1.0
    wins = 0.0
    for a in pos:
        for b in neg:
            wins += float(a > b) if higher else float(a < b)
            wins += 0.5 * float(a == b)
    return wins / (len(pos) * len(neg))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="evidence/feature_178.tsv")
    ap.add_argument("--grid", default="evidence/rule_grid.tsv")
    ap.add_argument("--auc", default="evidence/feature_auc.tsv")
    ap.add_argument("--cache", default="work/axes_178.npz")
    ap.add_argument("--json", default="logs/calibration07.json")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    ts = tasks()
    assert len(ts) == 178, len(ts)
    rows, cache, errors = [], {}, []
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        fut = {pool.submit(one_stem, t): t for t in ts}
        for n, f in enumerate(as_completed(fut), 1):
            t = fut[f]
            try:
                row, vt, med_mm = f.result()
            except Exception as exc:
                errors.append("%s %s: %s" % (t[0], t[1], exc))
                continue
            rows.append(row)
            cache[cache_key(*t)] = np.asarray(vt, dtype=float)
            if n % 40 == 0:
                print("features %d/%d" % (n, len(ts)), flush=True)
    if errors:
        print("FAIL errors=%s" % errors, flush=True)
        raise SystemExit(1)
    assert len(rows) == 178 and len(cache) == 178, (len(rows), len(cache))
    rows.sort(key=lambda r: (r["dataset"], r["stem"]))
    tc.write_tsv(a.out, FEATURE_HEADER,
                 [[r[k] for k in FEATURE_HEADER] for r in rows])
    np.savez(a.cache, **cache)

    aucs = {}
    for key in ("l2_over_l1", "l3_over_l2", "thick_over_l2", "wrap_deg",
                "med_norm_res", "arm_spread_deg"):
        pos = [float(r[key]) for r in rows if r["stem"] in PRIMARY5]
        neg = [float(r[key]) for r in rows if r["dataset"] == "corpus_t09"]
        aucs[key] = auc(pos, neg, key not in ("l2_over_l1", "wrap_deg"))
    tc.write_tsv(a.auc, ["feature", "auc_primary5_vs_corpus"],
                 [[k, "%.6f" % v] for k, v in aucs.items()])

    grid = []
    for combo in itertools.product(L2_LIST, L3_LIST, THICK_LIST, WRAP_LIST,
                                   RES_LIST, SPREAD_LIST):
        th = dict(zip(TH_KEYS, combo))
        m = evaluate(rows, th)
        active = sum(1 for k in TH_KEYS if th[k] != PERMISSIVE[k])
        grid.append((th, m, active))
    grid.sort(key=lambda x: (-x[1]["primary_recalled"],
                             x[1]["corpus_fpr_pct"], x[2],
                             -x[1]["ambig_flagged"]))
    tc.write_tsv(a.grid, GRID_HEADER,
                 [[("%.4f" % th["l2"]), ("%.4f" % th["l3"]),
                   ("%.4f" % th["thick"]), ("%.2f" % th["wrap"]),
                   ("%.4f" % th["res"]), ("%.2f" % th["spread"]),
                   active, m["corpus_flagged"],
                   ("%.4f" % m["corpus_fpr_pct"]), m["primary_recalled"],
                   m["ambig_flagged"], m["excl_body_flagged"],
                   m["meets_target"]] for th, m, active in grid[:200]])
    winners = [(th, m, active) for th, m, active in grid if m["meets_target"]]
    chosen = winners[0] if winners else None
    shipped_th = dict(l2=appendage.FLAG_L2_L1_MAX,
                      l3=appendage.FLAG_L3_L2_MIN,
                      thick=appendage.FLAG_THICK_L2_MIN,
                      wrap=appendage.FLAG_WRAP_MAX,
                      res=appendage.FLAG_MED_NORM_MIN,
                      spread=appendage.FLAG_ARM_SPREAD_MIN)
    payload = dict(rows=len(rows), corpus=sum(1 for r in rows if r["dataset"] == "corpus_t09"),
                   excluded=sum(1 for r in rows if r["dataset"] == "excluded_t02"),
                   errors=errors, aucs=aucs, shipped=shipped_th,
                   shipped_metrics=evaluate(rows, shipped_th),
                   grid_size=len(grid), winners=len(winners),
                   chosen=None if chosen is None else dict(
                       thresholds=chosen[0], metrics=chosen[1],
                       active=chosen[2]),
                   top=[dict(thresholds=t, metrics=m, active=c)
                        for t, m, c in grid[:10]])
    with open(a.json, "w") as fh:
        json.dump(payload, fh, indent=1)
    print(json.dumps(dict(rows=payload["rows"], aucs=aucs,
                          shipped=payload["shipped_metrics"],
                          winners=len(winners),
                          chosen=payload["chosen"]), sort_keys=True), flush=True)
    print("FEATURE178_OK", flush=True)


if __name__ == "__main__":
    main()
