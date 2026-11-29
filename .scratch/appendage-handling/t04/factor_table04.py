#!/usr/bin/env python3
"""Ticket 04 Part A: 157-piece thickness-relative protrusion versus wrap table."""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import t04_common as common  # noqa: E402
sys.path.insert(0, str(common.T17))
import census_appendages17 as c17  # noqa: E402


def gather(stem):
    row, raw = c17.gather(stem)
    c0, c1 = common.wall_native(stem)
    d, med = common.distances_s1_s0(c0, c1, stem)
    f4, f15, p95, pmax, _ = common.protrusion(d, med)
    wrap, axis_src = common.wrap_for_wall(c0, stem)
    n0, n1 = int(c0.shape[1]), int(c1.shape[1])
    out = [
        stem, row[1], axis_src, "%.6f" % wrap, "%.6f" % med,
        "%.6f" % f4, "%.6f" % f15, "%.6f" % p95, "%.6f" % pmax,
        n0, n1, "%.6f" % (n1 / float(max(n0, 1))),
        str(row[7]), str(row[14]), str(row[15]), str(row[16]), row[17],
    ]
    return out, raw


def auc_fail(score, fail):
    score = np.asarray(score, dtype=float)
    fail = np.asarray(fail, dtype=bool)
    n1, n0 = int(fail.sum()), int((~fail).sum())
    if not n1 or not n0:
        return None
    ranks = rankdata(score, method="average")
    return float((ranks[fail].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def best_threshold(score, fail):
    score = np.asarray(score, dtype=float)
    fail = np.asarray(fail, dtype=bool)
    vals = np.unique(score)
    if vals.size < 2:
        return None
    candidates = (vals[:-1] + vals[1:]) / 2.0
    best = None
    for t in candidates:
        pred = score >= t
        tp = int((pred & fail).sum())
        fn = int((~pred & fail).sum())
        tn = int((~pred & ~fail).sum())
        fp = int((pred & ~fail).sum())
        sens = tp / float(max(tp + fn, 1))
        spec = tn / float(max(tn + fp, 1))
        acc = (tp + tn) / float(max(len(fail), 1))
        key = ((sens + spec) / 2.0, acc, -abs(t - float(np.median(score))))
        if best is None or key > best[0]:
            best = (key, {"threshold": float(t), "tp": tp, "fn": fn, "tn": tn, "fp": fp,
                          "sensitivity": sens, "specificity": spec, "accuracy": acc,
                          "balanced_accuracy": (sens + spec) / 2.0})
    return best[1]


def describe(rows, metric, sign=1.0):
    scored = [r for r in rows if float(r["gt_best_deg"]) >= 0.0]
    fail = np.array([float(r["gt_best_deg"]) > 10.0 for r in scored], dtype=bool)
    score = sign * np.array([float(r[metric]) for r in scored], dtype=float)
    if not len(score):
        return {"n": 0}
    def stats(mask):
        x = score[mask]
        if not len(x):
            return {"n": 0}
        return {"n": int(len(x)), "median": float(np.median(x)),
                "p25": float(np.percentile(x, 25)), "p75": float(np.percentile(x, 75)),
                "min": float(np.min(x)), "max": float(np.max(x))}
    ans = {"metric": metric, "score_sign": sign, "n": int(len(score)),
           "n_fail": int(fail.sum()), "n_pass": int((~fail).sum()),
           "auc_fail": auc_fail(score, fail), "best_single_threshold": best_threshold(score, fail),
           "fail_score": stats(fail), "pass_score": stats(~fail)}
    if sign < 0:
        bt = ans["best_single_threshold"]
        if bt:
            bt["wrap_cut_deg"] = -bt["threshold"]
    return ans


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    stems = common.tc.stems()
    if len(stems) != 157:
        raise RuntimeError("expected 157 stems, got %d" % len(stems))
    rows, raws = [], []
    with Pool(a.jobs) as pool:
        for i, (row, raw) in enumerate(pool.imap(gather, stems, chunksize=1)):
            rows.append(row)
            raws.append(raw)
            print("[A %3d/157] %s wrap=%s frac4=%s gtbest=%s flags=%s" %
                  (i + 1, row[0], row[3], row[5], row[15], row[16]), flush=True)
    common.write_tsv(a.out, common.FACTOR_HEADER, rows)
    dicts = common.read_tsv(a.out)
    focal = [r for r in dicts if r["stem"] in common.FOCAL]
    lobes = [r for r in dicts if "s1_lobe" in r["flag_reason"].split(",")]
    summary = {
        "pieces": len(dicts), "pots": sum(not r["stem"].startswith("Juglet_") for r in dicts),
        "juglets": sum(r["stem"].startswith("Juglet_") for r in dicts),
        "wrap_axis_sources": {s: sum(r["wrap_axis_src"] == s for r in dicts) for s in ("gt", "est")},
        "failure_rule": "gt_best_deg > 10 degrees; GT-missing rows excluded from separation statistics",
        "wrap": describe(dicts, "wrap_deg", sign=-1.0),
        "protrusion_4mm": describe(dicts, "off_s0_frac_4mm", sign=1.0),
        "protrusion_1p5x": describe(dicts, "off_s0_frac_1p5x", sign=1.0),
        "s1_lobe_count": len(lobes),
        "s1_lobe": [{k: r[k] for k in ("stem", "wrap_deg", "off_s0_frac_4mm", "gt_best_deg", "flag_reason")} for r in lobes],
        "focal": [{k: r[k] for k in common.FACTOR_HEADER} for r in focal],
    }
    Path(a.summary).parent.mkdir(parents=True, exist_ok=True)
    Path(a.summary).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
