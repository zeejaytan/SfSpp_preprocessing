"""Ticket 08 Stage 1: 157-piece appendage-guard extraction and opt-out gates."""
import argparse, json, os, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
T17 = os.path.join(os.path.dirname(HERE), "t17")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(T17))
import t17_common as tc
from sfs_axes import appendage
from sfs_axes.appendage import assess_standalone_appendage, trim_outer_appendages
from sfs_axes.io_axes import write_axes
from sfs_axes.normalized import is_base_fragment
from sfs_axes.potsac import run_potsac_union
MULT, LOW = 4.0, float(appendage.APPENDAGE_LOW_MULT)
DIR_TOL, POS_TOL = 1e-4, 5e-2
ARMS = (("active", True), ("optout_env", None), ("optout_flag", False))
FLAG_HEADER = ["stem", "flagged", "reasons", "l2_over_l1", "thick_over_l2", "wrap_deg", "med_norm_res", "arm_spread_deg"]
CMP_HEADER = ["stem", "env_vs_flag", "active_vs_env", "run09_shape", "max_dir_diff", "max_pos_diff", "verdict"]


def wall(stem, which):
    return os.path.join(tc.geom_dir(stem), "%s.S%d" % (stem, which))


def one(stem, arm):
    C0 = tc.read_wall(wall(stem, 0), with_normals=True)
    S1 = tc.read_wall(wall(stem, 1), with_normals=True)
    if C0.shape[0] < 6:
        C0 = np.vstack([C0, np.zeros_like(C0)])
    if S1.shape[0] < 6:
        S1 = np.vstack([S1, np.zeros_like(S1)])
    if arm == "optout_env":
        appendage.APPENDAGE_TRIM = False
        use_trim = None
    elif arm == "optout_flag":
        appendage.APPENDAGE_TRIM = True
        use_trim = False
    else:
        appendage.APPENDAGE_TRIM = True
        use_trim = True
    vt = run_potsac_union(C0, S1, seeds=range(10), step=10, max_candidates=6,
                          normalized=True, tri_select=True, appendage_trim=use_trim,
                          appendage_mult=MULT, appendage_low_mult=LOW)
    if vt.shape[1] == 0:
        raise RuntimeError("%s %s: empty axis set" % (stem, arm))
    info = None
    if arm == "active":
        _, info = trim_outer_appendages(C0, S1, max_thick_mult=MULT, low_thick_mult=LOW)
    return vt, info, C0, S1


def juglet_pairs():
    g = np.loadtxt(os.path.join(tc.JUG_GT, "Juglet_simple_graph.txt"), dtype=int)
    assert g.shape == (9, 9)
    pairs = [(i, j) for i in range(9) for j in range(i + 1, 9) if g[i, j] == 1]
    assert len(pairs) == 18
    return pairs


def juglet_rotations():
    out = []
    for k in range(1, 10):
        t = np.loadtxt(os.path.join(tc.JUG_GT, "Juglet_Piece_%d_T.txt" % k))
        out.append(np.asarray(t, dtype=float).reshape(4, 4)[:3, :3])
    return out


def sign_axis_guard(directions, pairs):
    return sum(1 for i, j in pairs if float(np.dot(directions[i], directions[j])) < 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    out, ev = os.path.join(a.run, "out"), os.path.join(a.run, "evidence")
    os.makedirs(ev, exist_ok=True)
    stems = tc.stems()
    assert len(stems) == 157
    results, errors = {}, []
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        fut = {pool.submit(one, s, arm): (s, arm) for s in stems for arm, _ in ARMS}
        for n, f in enumerate(as_completed(fut), 1):
            s, arm = fut[f]
            try:
                results[(s, arm)] = f.result()
            except Exception as exc:
                errors.append("%s %s: %s" % (s, arm, exc))
            if n % 100 == 0:
                print("extracted %d/%d" % (n, len(fut)), flush=True)
    if errors:
        print("ERRORS: %s" % errors[:5], flush=True)
        raise SystemExit(1)
    outdirs = {"active": ("axes08_app_own", "axes08_app_juglet_def3x"),
               "optout_env": ("axes08_optout_own", "axes08_optout_juglet_def3x"),
               "optout_flag": ("axes08_optout_flag_own", "axes08_optout_flag_juglet_def3x")}
    for pd, jd in outdirs.values():
        os.makedirs(os.path.join(out, pd), exist_ok=True)
        os.makedirs(os.path.join(out, jd), exist_ok=True)

    def axpath(stem, arm):
        pd, jd = outdirs[arm]
        return os.path.join(out, jd if tc.is_jug(stem) else pd, stem + "_Axis.xyz")

    flag_rows, cmp_rows = [], []
    for stem in stems:
        for arm in outdirs:
            write_axes(axpath(stem, arm), results[(stem, arm)][0])
        vt, info, C0, S1 = results[(stem, "active")]
        f = assess_standalone_appendage(C0, S1, vt, trim_info=info)
        flag_rows.append({"stem": stem, "flagged": int(bool(f.flagged)),
                          "reasons": ",".join(f.reasons) or "none",
                          "l2_over_l1": "%.6f" % f.l2_over_l1,
                          "thick_over_l2": "%.6f" % f.thick_over_l2,
                          "wrap_deg": "%.6f" % f.wrap_deg,
                          "med_norm_res": "%.6f" % f.med_norm_res,
                          "arm_spread_deg": "%.6f" % f.arm_spread_deg})
        raw = {arm: open(axpath(stem, arm), "rb").read() for arm in outdirs}
        ef = "IDENT" if raw["optout_env"] == raw["optout_flag"] else "DIFFER"
        ae = "IDENT" if raw["active"] == raw["optout_env"] else "DIFFER"
        ref, got = tc.read_axis_lines(tc.axis09_path(stem)), tc.read_axis_lines(axpath(stem, "optout_env"))
        shape = "equal" if got.shape == ref.shape else "DIFFER"
        dd = float(np.max(np.abs(got[0:3] - ref[0:3]))) if shape == "equal" and got.size else -1.0
        dp = float(np.max(np.abs(got[3:6] - ref[3:6]))) if shape == "equal" and got.size else -1.0
        ok = shape == "equal" and dd < DIR_TOL and dp < POS_TOL
        cmp_rows.append({"stem": stem, "env_vs_flag": ef, "active_vs_env": ae,
                         "run09_shape": shape, "max_dir_diff": "%.10g" % dd,
                         "max_pos_diff": "%.10g" % dp,
                         "verdict": "PASS" if ef == "IDENT" and ok else "FAIL"})
    with open(os.path.join(ev, "appendage_flags_157.tsv"), "w") as fh:
        fh.write("\t".join(FLAG_HEADER) + "\n")
        for r in flag_rows:
            fh.write("\t".join(str(r[k]) for k in FLAG_HEADER) + "\n")
    with open(os.path.join(ev, "optout_cmp.tsv"), "w") as fh:
        fh.write("\t".join(CMP_HEADER) + "\n")
        for r in cmp_rows:
            fh.write("\t".join(str(r[k]) for k in CMP_HEADER) + "\n")
    problems, bases, p1pos, p7dz = [], [], 0.0, 0.0
    rots = juglet_rotations()
    for stem in stems:
        if not tc.is_jug(stem):
            continue
        line = np.loadtxt(axpath(stem, "active"), ndmin=2)[0]
        pos, direction = line[0:3], line[3:6]
        vt, _, C0, S1 = results[(stem, "active")]
        X = np.concatenate([C0[0:3], S1[0:3]], axis=1)
        N = np.concatenate([C0[3:6], S1[3:6]], axis=1)
        if is_base_fragment(np.vstack([X, N]), vt[:, 0]):
            bases.append(stem)
        if stem == "Juglet_Piece_1":
            p1pos = float(np.linalg.norm(pos))
            if p1pos <= 300.0:
                problems.append("Piece_1 |pos|=%.3f not >300" % p1pos)
        if stem == "Juglet_Piece_7":
            p7dz = float(direction[2])
            if not p7dz < 0.0:
                problems.append("Piece_7 dir_z=%.6f not negative" % p7dz)
    if bases != ["Juglet_Piece_7"]:
        problems.append("is_base pieces %r" % bases)
    dirs = []
    for k in range(1, 10):
        line = np.loadtxt(axpath("Juglet_Piece_%d" % k, "active"), ndmin=2)[0]
        d = line[3:6] / np.linalg.norm(line[3:6])
        dirs.append(rots[k - 1] @ d)
    bad = sign_axis_guard(dirs, juglet_pairs())
    if bad:
        problems.append("SignAxisGuard %d/18" % bad)
    summary = dict(stems=len(stems), flag_rows=len(flag_rows), cmp_rows=len(cmp_rows),
                   env_vs_flag_ident=sum(r["env_vs_flag"] == "IDENT" for r in cmp_rows),
                   active_vs_env_ident=sum(r["active_vs_env"] == "IDENT" for r in cmp_rows),
                   run09_physical_pass=sum(r["verdict"] == "PASS" for r in cmp_rows),
                   juglet_piece1_abs_pos=p1pos, juglet_piece7_dir_z=p7dz,
                   juglet_bases=bases, sign_axis_guard_bad=bad, problems=problems,
                   low_mult=LOW)
    with open(os.path.join(a.run, "logs", "extract08_summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    print(json.dumps(summary, sort_keys=True), flush=True)
    if (problems or summary["env_vs_flag_ident"] != 157 or summary["run09_physical_pass"] != 157
            or len(flag_rows) != 157):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
