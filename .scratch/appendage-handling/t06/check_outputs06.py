"""Mechanical gate on the Ticket 06 Option A evidence and renders."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "t17"))
import t17_common as tc  # noqa: E402


def rows(path):
    with open(path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        return head, [dict(zip(head, ln.rstrip("\n").split("\t")))
                      for ln in fh if ln.strip()]


def main():
    h, r = rows("evidence/trim_cal_157.tsv")
    assert len(r) == 471, (len(r), "expected 471 trim rows")
    assert h == ["stem", "vessel", "arm", "s0_pts", "s1_in_pts",
                 "s1_kept_pts", "s1_dropped_pts", "frac_dropped",
                 "med_thick_mm", "max_ratio", "p95_ratio", "applied",
                 "floor_blocked", "k_axes", "gt_rank0_deg", "gt_best_deg",
                 "d_gt_mm", "donor_rank0_deg", "donor_best_deg"], h
    arms = ("baseline", "hyst_4p0", "single_3p0")
    keys = [(x["arm"], x["stem"]) for x in r]
    assert keys == sorted(keys), "lexicographic (arm, stem) sort"
    counts = {a: sum(1 for x in r if x["arm"] == a) for a in arms}
    assert counts == {a: 157 for a in arms}, counts
    for x in r:
        for k in ("frac_dropped", "med_thick_mm", "max_ratio", "p95_ratio",
                  "gt_rank0_deg", "gt_best_deg", "d_gt_mm",
                  "donor_rank0_deg", "donor_best_deg"):
            v = float(x[k])
            assert math.isfinite(v), (x["stem"], x["arm"], k, v)
            assert v >= -1.0, (x["stem"], x["arm"], k, v)
        assert int(x["s1_in_pts"]) == int(x["s1_kept_pts"]) + int(x["s1_dropped_pts"]), x
    sh, sr = rows("evidence/arm_summary.tsv")
    assert len(sr) == 3, len(sr)
    assert sh == ["arm", "gt_141_k1", "gt_141_k3", "gt_141_med_r0_deg",
                  "potj_01_rank0_deg", "potj_01_best_deg", "potg_k1_pass",
                  "juglet_k1", "juglet_k3", "juglet_sign_guard",
                  "sherds_trimmed_gt1pct", "baseline_exact_match",
                  "potj_01_donor_r0_deg", "potj_01_donor_best_deg"], sh
    assert [x["arm"] for x in sr] == ["baseline", "single_3p0", "hyst_4p0"], sr
    base = next(x for x in sr if x["arm"] == "baseline")
    assert base["sherds_trimmed_gt1pct"] == "0", base
    assert base["baseline_exact_match"] == "1", base
    hyst = next(x for x in sr if x["arm"] == "hyst_4p0")
    single = next(x for x in sr if x["arm"] == "single_3p0")
    assert hyst["sherds_trimmed_gt1pct"] == "2", hyst
    for key in ("gt_141_k1", "gt_141_k3", "potg_k1_pass",
                "juglet_k1", "juglet_k3", "juglet_sign_guard"):
        assert hyst[key] == base[key] == single[key], (key, base, single, hyst)
    with open("evidence/renders.tsv") as fh:
        lines = [ln.rstrip("\n").split("\t") for ln in fh if ln.strip()]
    assert len(lines) == 4, len(lines)
    for _, path, _ in lines[1:]:
        n = os.path.getsize(path)
        assert n > 20 * 1024, (path, n)
    print("gate: 471 rows, 3 arms, 3 renders, 2/157 hysteresis trims, zero GT regressions, baseline exact")


if __name__ == "__main__":
    main()
