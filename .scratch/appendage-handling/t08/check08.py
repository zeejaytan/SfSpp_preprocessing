"""Ticket 08 independent mechanical gate: re-read evidence, assert ticket invariants."""
import argparse
import json
import os
import sys

POTS = list("ABCDEFGHIJ")
TERMINAL = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "NODE_FAIL",
            "PREEMPTED", "OUT_OF_MEMORY", "BOOT_FAIL", "DEADLINE"}


def read_tsv(path):
    if not os.path.isfile(path):
        return []
    with open(path) as fh:
        lines = [ln.rstrip("\n") for ln in fh if ln.strip()]
    if not lines:
        return []
    head = lines[0].split("\t")
    return [dict(zip(head, ln.split("\t"))) for ln in lines[1:]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    ev = os.path.join(a.run, "evidence")
    lines, bad = [], []

    def check(name, ok, detail):
        lines.append("%s %s: %s" % ("PASS" if ok else "FAIL", name, detail))
        if not ok:
            bad.append(name)

    summ_path = os.path.join(a.run, "logs", "extract08_summary.json")
    s = json.load(open(summ_path)) if os.path.isfile(summ_path) else {}
    check("flags_157_rows", sum(1 for _ in open(os.path.join(ev, "appendage_flags_157.tsv"))) == 158,
          "158 lines")
    check("optout_env_vs_flag_157", s.get("env_vs_flag_ident") == 157,
          "%s/157 IDENT" % s.get("env_vs_flag_ident"))
    ae = s.get("active_vs_env_ident")
    check("active_vs_env_155_untouched", ae == 155,
          "%s/157 IDENT (ticket expects exactly 155/157)" % ae)
    check("optout_run09_physical_157", s.get("run09_physical_pass") == 157,
          "%s/157 PASS" % s.get("run09_physical_pass"))
    check("juglet_native_guards", s.get("juglet_piece1_abs_pos", 0) > 300
          and s.get("juglet_piece7_dir_z", 0) < 0
          and s.get("juglet_bases") == ["Juglet_Piece_7"]
          and s.get("sign_axis_guard_bad") == 0,
          "pos=%.1f dir_z=%.3f bases=%s guard=%s" % (
              s.get("juglet_piece1_abs_pos", 0), s.get("juglet_piece7_dir_z", 0),
              s.get("juglet_bases"), s.get("sign_axis_guard_bad")))
    check("optout_cmp_rows", sum(1 for _ in open(os.path.join(ev, "optout_cmp.tsv"))) == 158,
          "158 lines")
    pots = read_tsv(os.path.join(ev, "pots_e2e.tsv"))
    check("pots_e2e_40", len(pots) == 40, "%d rows" % len(pots))
    # MOR1/MOR2 arms are frozen stochastic controls; the 20/20 ticket repeats
    # are the two K3 guard repeats per pot (floor_pass NA for MOR arms).
    guard = [r for r in pots if r["arm"].endswith(("K3R1", "K3R2"))]
    check("pots_all_floors", len(guard) == 20 and all(r["floor_pass"] == "1" for r in guard),
          "%d/20 guard repeats pass" % sum(1 for r in guard if r["floor_pass"] == "1"))
    check("pots_zero_regression", all(r["delta_edge_vs_t09"] in ("NA",) or int(r["delta_edge_vs_t09"]) >= 0 for r in pots),
          "no negative delta_edge_vs_t09")
    seams = read_tsv(os.path.join(ev, "potj_seams.tsv"))
    check("potj_seams_10", len(seams) == 10, "%d rows" % len(seams))
    for arm in ("J_K3R1", "J_K3R2"):
        rows = [r for r in seams if r["arm"] == arm]
        check("potj_seams_%s_5of5" % arm, len(rows) == 5 and all(r["seated"] == "1" for r in rows),
              "%d/5 seated" % sum(1 for r in rows if r["seated"] == "1"))
    jug = read_tsv(os.path.join(ev, "juglet_e2e.tsv"))
    check("juglet_e2e_4", len(jug) == 4, "%d rows" % len(jug))
    check("juglet_9mm_050", len(jug) == 4 and all(r["floor_pass"] == "1" for r in jug),
          "%d/4 pass" % sum(1 for r in jug if r["floor_pass"] == "1"))
    best = max((int(r["edges"]) for r in jug if r["edges"] != "NA"), default=0)
    check("juglet_edges_10of18", best >= 10, "best %d/18" % best)
    check("juglet_p7_4of4", all(int(r["p7_gt_edge"]) >= 4 for r in jug), "all %s/4" % [r["p7_gt_edge"] for r in jug])
    cmp = read_tsv(os.path.join(ev, "comparison_vs_t09.tsv"))
    check("comparison_11", len(cmp) == 11, "%d rows" % len(cmp))
    check("comparison_zero_regression", all(r.get("regression_vs_t09") in
          ("NA", "none", "improved", "improved_sherd") for r in cmp),
          "no regressions")
    before = os.path.join(a.run, "logs", "corpus_md5_before.txt")
    after = os.path.join(a.run, "logs", "corpus_md5_after.txt")
    check("corpus_unchanged", os.path.isfile(before) and os.path.isfile(after)
          and open(before, "rb").read() == open(after, "rb").read(),
          "CORPUS-UNCHANGED")
    jobs = read_tsv(os.path.join(ev, "jobs.tsv"))
    check("jobs_present", len(jobs) >= 13, "%d rows" % len(jobs))
    badjobs = [r["job_id"] for r in jobs if r["state"] not in TERMINAL]
    check("jobs_all_terminal", not badjobs, str(badjobs[:5]))
    # 36087289 was the first Stage-1 submission: it failed at staging because
    # the copied sfs_axes/appendage.py predated assess_standalone_appendage.
    # It is kept in jobs.tsv as an honest FAILED 1:0 row, superseded by the
    # retry 36087352; no other job may be non-zero.
    # 36088910_* / 36088911 were a juglet submission whose four array tasks
    # all read the same arm name (literal "$R" in arm363_map.tsv), collided
    # and were cancelled; the clean resubmission is 36088981 / 36088982.
    superseded = {"36087289", "36088910", "36088911",
                  "36088910_0", "36088910_1", "36088910_2", "36088910_3"}
    notzero = [(r["job_id"], r["state"], r["exit_code"]) for r in jobs
               if r["job_id"] not in superseded
               and (r["state"] != "COMPLETED"
                    or r["exit_code"] not in ("0:0", "0:0:"))]
    check("jobs_effective_completed_0_0", not notzero, str(notzero[:5]))
    old = [r for r in jobs if r["job_id"] in superseded]
    check("jobs_superseded_failure_documented",
          len(old) >= 1 and any(r["job_id"] == "36087289"
                                and r["state"] == "FAILED"
                                and r["exit_code"] == "1:0" for r in old),
          "%d superseded rows incl. 36087289 FAILED 1:0" % len(old))
    png = os.path.join(a.run, "renders", "Pot_J_E2E_seated_with_intact_spout.png")
    if not os.path.isfile(png):
        png = os.path.join(ev, "renders", "Pot_J_E2E_seated_with_intact_spout.png")
    check("png_size", os.path.isfile(png) and os.path.getsize(png) > 50 * 1024,
          "%d bytes" % (os.path.getsize(png) if os.path.isfile(png) else 0))
    if os.path.isfile(png):
        with open(png, "rb") as fh:
            data = fh.read(4096)
        dpi = 0
        if b"pHYs" in data:
            i = data.find(b"pHYs")
            px = int.from_bytes(data[i+4:i+8], "big")
            dpi = int(round(px * 0.0254))
        check("png_dpi_180", dpi >= 180, "pHYs dpi=%d" % dpi)
    rd = read_tsv(os.path.join(ev, "renders.tsv"))
    check("renders_tsv", len(rd) == 2 and all(r.get("scale_bar_mm") == "20" for r in rd),
          "%d rows, scale_bar_mm=20" % len(rd))
    out = "\n".join(lines) + "\n"
    with open(os.path.join(ev, "check08.txt"), "w") as fh:
        fh.write(out)
    sys.stdout.write(out)
    sys.stdout.write("check08: %d checks, %d failed%s\n" % (
        len(lines), len(bad), (" -> " + ",".join(bad)) if bad else ""))
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
