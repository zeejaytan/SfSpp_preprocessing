"""Mechanical gate on Ticket 07 evidence (run from the Slurm run dir)."""
import math
import os

from cal07_common import FLAG_HEADER, SUMMARY_HEADER, rows

CAL = "evidence/flag_cal_178.tsv"
SUM = "evidence/flag_summary.tsv"


def main():
    h, r = rows(CAL)
    assert h == FLAG_HEADER, h
    assert len(r) == 178, len(r)
    keys = [(x["dataset"], x["stem"]) for x in r]
    assert keys == sorted(keys), "lexicographic (dataset, stem) sort"
    counts = {d: sum(1 for x in r if x["dataset"] == d)
              for d in ("corpus_t09", "excluded_t02")}
    assert counts == {"corpus_t09": 157, "excluded_t02": 21}, counts
    for x in r:
        for k in ("med_thick_mm", "l2_over_l1", "l3_over_l2",
                  "thick_over_l2", "wrap_deg", "med_norm_res",
                  "arm_spread_deg"):
            v = float(x[k])
            assert math.isfinite(v), (x["stem"], k, v)
        assert 0.0 < float(x["med_thick_mm"]) < 100.0, x  # 1x mm frame
        assert int(x["k_axes"]) >= 1, x
        assert x["flagged"] in ("0", "1"), x
    sh, sr = rows(SUM)
    assert sh == SUMMARY_HEADER, sh
    assert len(sr) == 2 and [x["dataset"] for x in sr] == [
        "corpus_t09", "excluded_t02"], sr
    corpus, excl = sr
    assert int(corpus["flagged_count"]) <= 8, corpus
    recalled = int(excl["primary_5_recalled"])
    assert recalled >= 3, excl
    assert int(excl["flagged_count"]) == sum(
        1 for x in r if x["dataset"] == "excluded_t02" and x["flagged"] == "1")
    assert int(corpus["flagged_count"]) == sum(
        1 for x in r if x["dataset"] == "corpus_t09" and x["flagged"] == "1")
    with open("evidence/renders.tsv") as fh:
        lines = [ln.rstrip("\n").split("\t") for ln in fh if ln.strip()]
    assert len(lines) == 2, lines
    assert os.path.getsize(lines[1][1]) > 20 * 1024, lines[1]
    print("gate: 178 rows, 157/21 split, FPR=%s%% (%s/157), recall=%s/5, PNG=%s bytes"
          % (corpus["fpr_pct"], corpus["flagged_count"], recalled,
             os.path.getsize(lines[1][1])), flush=True)


if __name__ == "__main__":
    main()
