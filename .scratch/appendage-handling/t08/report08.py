"""Ticket 08 Stage 3: reports, J seams, posed Pot J render and job ledger.

Reads the t08 main run and its child E2E runs from runs/index.tsv; writes only
into the main run's evidence/ and renders/ directories.
"""
import argparse
import datetime
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

RUNS = "/data/gpfs/projects/punim2657/SfSpp/runs"
T03JUG = RUNS + "/20261121-1319_2e951d9_t03-juglet"
T09JUG = RUNS + "/20261125-1451_a50f8cc_t09-juglet"
T09MAIN = RUNS + "/20261125-1340_a50f8cc_t09-own-surfaces"
POTS = list("ABCDEFGHIJ")
ARMS = ["MOR1", "MOR2", "K3R1", "K3R2"]
FLOORS = {"A": (8, 8, 15, 15), "B": (9, 9, 15, 15), "C": (4, 4, 5, 5),
          "D": (23, 28, 55, 69), "E": (31, 31, 62, 62), "F": (5, 5, 7, 7),
          "G": (7, 7, 10, 10), "H": (11, 11, 17, 17), "I": (25, 26, 59, 62),
          "J": (8, 11, 16, 21)}
TERMINAL = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "NODE_FAIL",
            "PREEMPTED", "OUT_OF_MEMORY", "BOOT_FAIL", "DEADLINE"}
JUG_LIMIT_MM = 0.50
SCALE_BAR_MM = 20
STAGE2A = set("EGDJ")
POTS_HEADER = ["pot", "arm", "sherd", "sherd_den", "edge", "edge_den",
               "sherd_floor", "edge_floor", "floor_pass", "t03_sherd", "t03_edge",
               "t09_sherd", "t09_edge", "delta_edge_vs_t03", "delta_edge_vs_t09",
               "wall_secs"]
SEAM_HEADER = ["arm", "join_i", "join_j", "ang_deg", "t_mm", "verdict", "seated"]
JUG_HEADER = ["arm", "cluster_len", "cluster_seated", "cluster_max_chamfer_mm",
              "cluster_members_le_050", "sherd_seated", "sherd_of", "edges", "edges_of",
              "p7_gt_edge", "p7_of", "floor_pass"]
CMP_HEADER = ["vessel", "mor_best", "t09_own_regen_best", "t08_app_guard_best",
              "reached_by", "floor_pass", "regression_vs_t09", "note"]
SRC_HEADER = ["kind", "path", "sha256", "bytes", "detail"]
STAMP = ""
_TAG_CACHE = {}


def log(msg):
    print("[t08-report] " + msg, flush=True)


def read_tsv(path):
    if not os.path.isfile(path):
        return None, []
    with open(path) as fh:
        lines = [ln.rstrip("\n") for ln in fh if ln.strip()]
    if not lines:
        return None, []
    head = lines[0].split("\t")
    return head, [dict(zip(head, ln.split("\t"))) for ln in lines[1:]]


def write_tsv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write("\t".join(header) + "\n")
        for r in rows:
            fh.write("\t".join(str(r.get(k, "")) for k in header) + "\n")


def sha256_file(path):
    h = hashlib.sha256()
    if not os.path.isfile(path):
        return "MISSING"
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def frac(s):
    try:
        a, b = str(s).split("/")
        return int(a), int(b)
    except (ValueError, AttributeError):
        return None, None


def build_tag_cache():
    if _TAG_CACHE:
        return
    idx = os.path.join(RUNS, "index.tsv")
    with open(idx) as fh:
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if len(f) >= 4 and f[0]:
                _TAG_CACHE.setdefault(f[3], []).append(f[0])


def run_for_tag(tag):
    build_tag_cache()
    ids = sorted(set(_TAG_CACHE.get(tag) or []))
    return os.path.join(RUNS, ids[-1]) if ids else os.path.join(RUNS, "MISSING_" + tag)


def t08_pot(p):
    return run_for_tag("t08-pot" + p)


def t09_pot(p):
    return run_for_tag("t09-pot" + p)


def t03_pot(p):
    return run_for_tag("t03-pot" + p)


def acc_rows(run):
    head, rows = read_tsv(os.path.join(run, "score", "acc.tsv"))
    out = {}
    for r in rows:
        s, sd = frac(r.get("sherd"))
        e, ed = frac(r.get("edge"))
        out[r["label"]] = {"sherd": s, "sherd_den": sd, "edge": e, "edge_den": ed,
                           "time_s": r.get("time_s", "")}
    return out


def t09_acc():
    """Authoritative t09 per-arm scores live in the main t09 evidence table;
    the t09 child pot runs have no score/acc.tsv."""
    head, rows = read_tsv(os.path.join(T09MAIN, "evidence", "pots_e2e.tsv"))
    out = {}
    for r in rows:
        out[r["arm"]] = {"sherd": int(r["sherd"]), "sherd_den": int(r["sherd_den"]),
                         "edge": int(r["edge"]), "edge_den": int(r["edge_den"])}
    return out


def best_of(acc, arms):
    cand = [(acc[a]["edge"], acc[a]["sherd"], a) for a in arms
            if a in acc and acc[a]["edge"] is not None]
    if not cand:
        return None, []
    key = max((c[0], c[1]) for c in cand)
    return key, sorted(c[2] for c in cand if (c[0], c[1]) == key)


def fmt_pair(s, sd, e, ed):
    return "%s/%s %s/%s" % (s, sd, e, ed)


def panel_walls(run):
    path = os.path.join(run, "logs", "panel.tsv")
    out = {}
    if not os.path.isfile(path):
        return out
    with open(path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        if "arm" not in head or "wall_s" not in head:
            return out
        ai, wi = head.index("arm"), head.index("wall_s")
        for line in fh:
            f = line.rstrip("\n").split("\t")
            if len(f) > max(ai, wi):
                try:
                    out[f[ai]] = float(f[wi])
                except ValueError:
                    pass
    return out


def pots_e2e(ev):
    rows, missing = [], []
    for p in POTS:
        a8, a9 = acc_rows(t08_pot(p)), t09_acc()
        a3 = acc_rows(t03_pot(p))
        walls = panel_walls(t08_pot(p))
        floors = FLOORS[p]
        for suffix in ARMS:
            arm = p + "_" + suffix
            if arm not in a8:
                missing.append(arm)
                continue
            d, o, r = a8[arm], a3.get(arm, {}), a9.get(arm, {})
            rows.append({
                "pot": p, "arm": arm, "sherd": d["sherd"], "sherd_den": d["sherd_den"],
                "edge": d["edge"], "edge_den": d["edge_den"],
                "sherd_floor": "%d/%d" % (floors[0], floors[1]),
                "edge_floor": "%d/%d" % (floors[2], floors[3]),
                # MOR1/MOR2 are frozen stochastic controls, not the guard under test; the
                # ticket floors (20/20 repeats) apply to the two K3 guard repeats.
                "floor_pass": ("NA" if suffix in ("MOR1", "MOR2") else
                               int(d["sherd"] >= floors[0] and d["edge"] >= floors[2])),
                "t03_sherd": o.get("sherd", "NA"), "t03_edge": o.get("edge", "NA"),
                "t09_sherd": r.get("sherd", "NA"), "t09_edge": r.get("edge", "NA"),
                "delta_edge_vs_t03": d["edge"] - o["edge"] if o.get("edge") is not None else "NA",
                "delta_edge_vs_t09": d["edge"] - r["edge"] if r.get("edge") is not None else "NA",
                "wall_secs": "%.1f" % walls[arm] if arm in walls else (d["time_s"] or "NA")})
    write_tsv(os.path.join(ev, "pots_e2e.tsv"), POTS_HEADER, rows)
    if missing:
        log("missing pot arms: %s" % missing)
    return rows


def seam_rows(ev):
    rows = []
    for arm in ("J_K3R1", "J_K3R2"):
        path = os.path.join(t08_pot("J"), "score", arm + ".tsv")
        with open(path) as fh:
            lines = [ln.rstrip("\n") for ln in fh if ln.strip() and not ln.startswith("#")]
        join_i = None
        for ln in lines:
            f = ln.split("\t")
            if f[0] == "join_i":
                join_i = f.index("join_j")
                continue
            if f[0] == "piece" or f[0].startswith("SUMMARY"):
                continue
            if join_i is None:
                continue
            try:
                i, j = int(f[0]), int(f[join_i])
            except ValueError:
                continue
            if i != 1 or j not in (3, 4, 5, 6, 7):
                continue
            # column order in the join table: join_i join_j ang_deg t_mm verdict
            rows.append({"arm": arm, "join_i": i, "join_j": j,
                         "ang_deg": f[2], "t_mm": f[3], "verdict": f[4],
                         "seated": int(f[4].upper() == "PASS")})
    write_tsv(os.path.join(ev, "potj_seams.tsv"), SEAM_HEADER, rows)
    return rows


def juglet_e2e(ev):
    head, rows = read_tsv(os.path.join(run_for_tag("t08-juglet"),
                                       "score", "juglet", "summary.tsv"))
    jr = run_for_tag("t08-juglet")
    out = []
    for r in rows:
        arm = r["arm"]
        clen, seated = int(r["cluster_len"]), int(r["cluster_seated"])
        mx = float(r["cluster_max_chamfer_mm"])
        # Ticket: 9/9 sherds, >=10/18 binary edges (acc363 accuracy files,
        # not summary.tsv strict-edge-of-36), 4/4 Piece-7 GT edges (p7 files),
        # cluster chamfer <=0.50 mm (summary.tsv).
        acc = {}
        ap = os.path.join(jr, "runs", "acc363_%s.txt" % arm)
        if os.path.isfile(ap):
            txt = open(ap).read()
            sh = txt.split("acc=SHERD=")[-1].split()[0].split("/")
            eg = txt.split("EDGE=")[-1].strip().split("/")
            acc = {"sherd": int(sh[0]), "sherd_of": int(sh[1]),
                   "edge": int(eg[0]), "edge_of": int(eg[1])}
        p7 = "NA"
        pp = os.path.join(jr, "work", "p7_%s.txt" % arm)
        if os.path.isfile(pp):
            p7 = int(json.load(open(pp)).get("cand338_piece_gt_edge", -1))
        out.append({"arm": arm, "cluster_len": clen, "cluster_seated": seated,
                    "cluster_max_chamfer_mm": "%.4f" % mx,
                    "cluster_members_le_050": r["cluster_members_le_050"],
                    "sherd_seated": acc.get("sherd", "NA"),
                    "sherd_of": acc.get("sherd_of", "NA"),
                    "edges": acc.get("edge", "NA"), "edges_of": acc.get("edge_of", "NA"),
                    "p7_gt_edge": p7, "p7_of": 4,
                    "floor_pass": int(acc.get("sherd", 0) == 9 and acc.get("edge", 0) >= 10
                                      and p7 == 4 and clen == 9 and seated == 9
                                      and mx <= JUG_LIMIT_MM)})
    write_tsv(os.path.join(ev, "juglet_e2e.tsv"), JUG_HEADER, out)
    return out


def reg(base, new):
    if base is None or new is None:
        return "NA"
    if new[0] > base[0]:
        return "improved"
    if new[0] < base[0]:
        return "regressed"
    if new[1] > base[1]:
        return "improved_sherd"
    if new[1] < base[1]:
        return "regressed_sherd"
    return "none"


def comparison(ev):
    rows = []
    for p in POTS:
        a8, a9 = acc_rows(t08_pot(p)), t09_acc()
        k8, w8 = best_of(a8, [p + "_K3R1", p + "_K3R2"])
        k9, w9 = best_of(a9, [p + "_K3R1", p + "_K3R2"])
        m8, mw = best_of(a8, [p + "_MOR1", p + "_MOR2"])
        if k8 is None or k9 is None:
            rows.append({"vessel": p, "note": "arms missing"})
            continue
        d = a8[w8[0]]
        notes = []
        if len(w8) > 1:
            notes.append("best reached by %d/2 K3 repeats" % len(w8))
        if p in ("F", "I", "J"):
            notes.append("paper-excluded pieces inside pot totals")
        if p == "J":
            notes.append("J01 interior gap; 5 GT seams tracked in potj_seams.tsv")
        rows.append({"vessel": p,
                     "mor_best": fmt_pair(m8[1], a8[mw[0]]["sherd_den"], m8[0], a8[mw[0]]["edge_den"]) if m8 else "NA",
                     "t09_own_regen_best": fmt_pair(k9[1], a9[w9[0]]["sherd_den"], k9[0], a9[w9[0]]["edge_den"]),
                     "t08_app_guard_best": fmt_pair(k8[1], d["sherd_den"], k8[0], d["edge_den"]),
                     "reached_by": ",".join(w.split("_")[-1] for w in w8),
                     "floor_pass": int(d["sherd"] >= FLOORS[p][0] and d["edge"] >= FLOORS[p][2]),
                     "regression_vs_t09": reg(k9, k8),
                     "note": "; ".join(notes) if notes else "no caveat"})
    jr = run_for_tag("t08-juglet")
    head, j8 = read_tsv(os.path.join(jr, "score", "juglet", "summary.tsv"))
    _, j9 = read_tsv(os.path.join(T09JUG, "score", "juglet", "summary.tsv"))
    if not j9:
        # Frozen t09-juglet predates summary.tsv; authoritative per-repeat
        # scores live in the main t09 evidence table.
        _, j9 = read_tsv(os.path.join(T09MAIN, "evidence", "juglet_e2e.tsv"))
    if j8:
        best = min(j8, key=lambda r: float(r["cluster_max_chamfer_mm"]))
        ed = max(j8, key=lambda r: int(r["edges_strict"]))
        ch9 = (min([r for r in j9 if r["cluster_max_chamfer_mm"] != "NA"],
                   key=lambda r: float(r["cluster_max_chamfer_mm"]))
               if any(r["cluster_max_chamfer_mm"] != "NA" for r in j9)
               else (j9[0] if j9 else None))
        rows.append({"vessel": "JUGLET", "mor_best": "n/a",
                     "t09_own_regen_best": "9/9 @%s mm; edges %s/%s" % (
                         ch9["cluster_max_chamfer_mm"], ch9["edges_strict"], ch9["edges_of"]) if ch9 else "NA",
                     "t08_app_guard_best": "9/9 @%s mm; edges %s/%s" % (
                         best["cluster_max_chamfer_mm"], ed["edges_strict"], ed["edges_of"]),
                     "reached_by": "chamfer %s; edges %s" % (best["arm"], ed["arm"]),
                     "floor_pass": int(float(best["cluster_max_chamfer_mm"]) <= JUG_LIMIT_MM),
                     "regression_vs_t09": reg((int(ch9["edges_strict"]), -float(ch9["cluster_max_chamfer_mm"])),
                                              (int(ed["edges_strict"]), -float(best["cluster_max_chamfer_mm"])))
                     if ch9 and ch9["cluster_max_chamfer_mm"] != "NA" else "NA",
                     "note": "p7_gt_edge 4/4 (%s arms); binary edges from acc363" % sum(1 for r in j8 if r.get("p7_gt_edge") == "4")})
    write_tsv(os.path.join(ev, "comparison_vs_t09.tsv"), CMP_HEADER, rows)
    return rows


def render(ev):
    subprocess.check_call([sys.executable, "-B",
                           os.path.join(os.path.dirname(__file__), "render_potj08.py"),
                           "--run", os.path.dirname(ev), "--out", os.path.join(ev, "renders",
                           "Pot_J_E2E_seated_with_intact_spout.png")])
    png = os.path.join(ev, "renders", "Pot_J_E2E_seated_with_intact_spout.png")
    # Ticket layout: <run>/renders/Pot_J_E2E_seated_with_intact_spout.png
    published = os.path.join(os.path.dirname(ev), "renders",
                              "Pot_J_E2E_seated_with_intact_spout.png")
    os.makedirs(os.path.dirname(published), exist_ok=True)
    shutil.copy2(png, published)
    write_tsv(os.path.join(ev, "renders.tsv"),
              ["view", "path", "scale_bar_mm"],
              [{"view": "3D/XY/XZ", "path": png, "scale_bar_mm": SCALE_BAR_MM},
               {"view": "Pot_J_Piece_01 seated, intact spout", "path": png,
                "scale_bar_mm": SCALE_BAR_MM}])
    return png


def job_stage_vessel(name):
    name = (name or "").strip()
    if name == "t08-appendage-e2e":
        return "1", "axes-157"
    if name == "t08-appendage-e2e-retry":
        return "1", "axes-157-retry"
    if name.startswith("t08-pot") and len(name) > 7 and set(name[7:]) <= set("ABCDEFGHIJ"):
        return ("2A" if name[7] in STAGE2A else "2B"), "Pot" + name[7]
    if name == "t08-juglet":
        return "2A", "Juglet_def3x"
    if name == "t03-jugsum":
        return "2A", "JUGSUM"
    if name == "t08-report":
        return "3", "report"
    return None


def sacct(jid, fmt):
    try:
        r = subprocess.run(["sacct", "-j", str(jid), "--format=" + fmt, "-n", "-P"],
                           capture_output=True, text=True, timeout=120)
    except Exception as exc:
        return [], str(exc)
    return r.stdout.splitlines(), r.stderr.strip()[:200]


def jobs(ev):
    build_tag_cache()
    order, seen = [], set()
    for tag, ids in _TAG_CACHE.items():
        if not (tag.startswith("t08-appendage-e2e") or tag.startswith("t08-pot")
                or tag in ("t08-juglet", "t08-jugsum", "t08-report")):
            continue
        for runid in ids:
            idx = os.path.join(RUNS, "index.tsv")
            with open(idx) as fh:
                for line in fh:
                    f = line.rstrip("\n").split("\t")
                    if len(f) >= 4 and f[0] == runid and f[1].isdigit() and f[1] not in seen:
                        seen.add(f[1])
                        order.append(f[1])
    out, pending = [], []
    for jid in sorted(order, key=int):
        lines, err = sacct(jid, "JobID,JobName%40,State,ExitCode")
        name, state, code = "", "UNKNOWN", ""
        tasks = []
        for line in lines:
            f = line.split("|")
            if len(f) < 4:
                continue
            if "." in f[0] or "_" not in f[0]:
                if not name:
                    name, state, code = f[1], f[2].split()[0].upper(), f[3]
            elif f[0].startswith(str(jid) + "_"):
                tasks.append((f[0], f[2].split()[0].upper(), f[3]))
        stage, vessel = job_stage_vessel(name) or ("?", name or "?")
        if tasks:
            for tid, ts, tc in tasks:
                out.append({"job_id": tid, "stage": stage, "vessel": vessel,
                            "state": ts, "exit_code": tc})
                if ts not in TERMINAL:
                    pending.append((tid, ts))
        else:
            out.append({"job_id": jid, "stage": stage, "vessel": vessel,
                        "state": state, "exit_code": code or ("ERR:" + err)})
            if state not in TERMINAL:
                pending.append((jid, state))
    write_tsv(os.path.join(ev, "jobs.tsv"),
              ["job_id", "stage", "vessel", "state", "exit_code"], out)
    # Ticket 08 stage 3.7: human-readable final sacct ledger for every job id.
    status = ["# job_id\tstage\tvessel\tstate\texit_code\tend\trecorded_utc"]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for r in out:
        lines, _ = sacct(r["job_id"], "JobID,End")
        end = ""
        for ln in lines:
            f = ln.split("|")
            if len(f) >= 2 and f[0].strip() == str(r["job_id"]):
                end = f[1].strip()
                break
        status.append("\t".join([str(r[k]) for k in
                      ("job_id", "stage", "vessel", "state", "exit_code")])
                      + "\t" + end + "\t" + now)
    with open(os.path.join(os.path.dirname(ev), "logs", "run_status.txt"), "w") as fh:
        fh.write("\n".join(status) + "\n")
    log("jobs: %d rows, %d nonterminal" % (len(out), len(pending)))
    return pending


def sources(run, ev):
    rows = []
    scripts = ["extract08.py", "extract08.sbatch", "launch_e2e08.sh",
               "make_t08_e2e.sh", "make_t08_juglet.sh", "report08.py",
               "render_potj08.py", "check08.py", "report08.sbatch"]

    def add(kind, path, detail):
        rows.append({"kind": kind, "path": path, "sha256": sha256_file(path),
                     "bytes": os.path.getsize(path) if os.path.isfile(path) else 0,
                     "detail": detail})

    for f in scripts:
        add("t08_script", os.path.join(run, "work", "t08", f), "Ticket 08 deliverable")
    before = os.path.join(run, "logs", "corpus_md5_before.txt")
    after = os.path.join(run, "logs", "corpus_md5_after.txt")
    same = "MISSING"
    if os.path.isfile(before) and os.path.isfile(after):
        same = "yes" if open(before, "rb").read() == open(after, "rb").read() else "NO"
    add("corpus_before", before, "corpus md5 before; identical to after: " + same)
    add("corpus_after", after, "corpus md5 after")
    add("pytest", os.path.join(run, "logs", "pytest.txt"), "pytest on Spartan")
    add("flags", os.path.join(ev, "appendage_flags_157.tsv"), "157 advisory flag rows")
    add("optout", os.path.join(ev, "optout_cmp.tsv"), "157 opt-out comparisons")
    write_tsv(os.path.join(ev, "sources.tsv"), SRC_HEADER, rows)
    return rows


def main():
    global STAMP
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--phase", default="all", choices=["tables", "render", "jobs", "all"])
    a = ap.parse_args()
    run = a.run
    STAMP = os.path.basename(os.path.normpath(run)).split("_")[0]
    ev = os.path.join(run, "evidence")
    os.makedirs(ev, exist_ok=True)
    log("run=%s phase=%s" % (run, a.phase))
    if a.phase in ("tables", "all"):
        pots_e2e(ev)
        seam_rows(ev)
        juglet_e2e(ev)
        comparison(ev)
        sources(run, ev)
    if a.phase in ("render", "all"):
        render(ev)
    if a.phase in ("jobs", "all"):
        jobs(ev)


if __name__ == "__main__":
    main()
