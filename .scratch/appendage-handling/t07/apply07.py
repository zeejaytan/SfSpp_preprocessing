"""Ticket 07 Stage B: apply the frozen shipped rule to the cached 178 axes."""
import argparse
import os

import numpy as np

from cal07_common import (FLAG_HEADER, SUMMARY_HEADER,
                          cache_key, rows, wall_paths)
from sfs_axes.appendage import assess_standalone_appendage

import t17_common as tc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--features", default="evidence/feature_178.tsv")
    ap.add_argument("--cache", default="work/axes_178.npz")
    ap.add_argument("--out", default="evidence/flag_cal_178.tsv")
    ap.add_argument("--summary", default="evidence/flag_summary.tsv")
    a = ap.parse_args()
    head, frows = rows(a.features)
    assert head[0] == "dataset" and len(frows) == 178, (head, len(frows))
    cache = np.load(a.cache)
    assert len(cache.files) == 178, len(cache.files)
    out = []
    for r in frows:
        s0, s1 = wall_paths(r["dataset"], r["stem"])
        C0 = tc.read_wall(s0, with_normals=True)
        C1 = tc.read_wall(s1, with_normals=True)
        if C0.shape[0] < 6:
            C0 = np.vstack([C0, np.zeros_like(C0)])
        if C1.shape[0] < 6:
            C1 = np.vstack([C1, np.zeros_like(C1)])
        vt = np.asarray(cache[cache_key(r["dataset"], r["stem"])], dtype=float)
        info = assess_standalone_appendage(C0, C1, vt)
        for key, got in (("l2_over_l1", info.l2_over_l1),
                         ("thick_over_l2", info.thick_over_l2),
                         ("wrap_deg", info.wrap_deg),
                         ("med_norm_res", info.med_norm_res),
                         ("arm_spread_deg", info.arm_spread_deg)):
            assert abs(float(r[key]) - got) < 1e-6, (r["stem"], key, r[key], got)
        d = dict(r)
        d["flagged"] = int(info.flagged)
        d["reasons"] = ",".join(info.reasons) or "none"
        out.append(d)
    assert len(out) == 178
    with open(a.out, "w") as fh:
        fh.write("\t".join(FLAG_HEADER) + "\n")
        for r in out:
            fh.write("\t".join(str(r[k]) for k in FLAG_HEADER) + "\n")
    summary = []
    for dataset in ("corpus_t09", "excluded_t02"):
        sub = [r for r in out if r["dataset"] == dataset]
        cf = sum(int(r["flagged"]) for r in sub)
        summary.append(dict(
            dataset=dataset, total_pieces=len(sub), flagged_count=cf,
            fpr_pct="%.4f" % (100.0 * cf / len(sub)),
            primary_5_recalled=sum(int(r["flagged"]) for r in sub
                                   if r["label_group"] == "primary_5"),
            ambig_3_flagged=sum(int(r["flagged"]) for r in sub
                                if r["label_group"] == "ambig_3"),
            excl_body_13_flagged=sum(int(r["flagged"]) for r in sub
                                     if r["label_group"] == "excl_body_13")))
    with open(a.summary, "w") as fh:
        fh.write("\t".join(SUMMARY_HEADER) + "\n")
        for r in summary:
            fh.write("\t".join(str(r[k]) for k in SUMMARY_HEADER) + "\n")
    for r in summary:
        print(r, flush=True)
    print("flagged corpus=%s" % [r["stem"] for r in out
                                 if r["dataset"] == "corpus_t09" and r["flagged"]],
          flush=True)
    print("flagged excluded=%s" % [r["stem"] for r in out
                                   if r["dataset"] == "excluded_t02" and r["flagged"]],
          flush=True)
    c = summary[0]
    if int(c["flagged_count"]) > 8 or int(summary[1]["primary_5_recalled"]) < 3:
        print("STOP CONDITION: no rule meets FPR<=8/157 and recall>=3/5",
              flush=True)
        raise SystemExit(1)
    print("FLAG178_OK", flush=True)


if __name__ == "__main__":
    main()
