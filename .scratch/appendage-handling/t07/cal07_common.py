"""Ticket 07 shared dataset conventions (read-only inputs)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
T17 = os.path.join(os.path.dirname(HERE), "t17")
if T17 not in sys.path:
    sys.path.insert(0, T17)
import t17_common as tc  # noqa: E402

T02 = "/data/gpfs/projects/punim2657/SfSpp/runs/20261129-0401_e228045_t02-excluded-special-parts"
PRIMARY5 = ("Pot_C_Piece_05", "Pot_C_Piece_07", "Pot_D_Piece_30",
            "Pot_D_Piece_32", "Pot_E_Piece_32")
AMBIG3 = ("Pot_J_Piece_14", "Pot_J_Piece_15", "Pot_J_Piece_19")
DERIVED5 = ("Pot_F_Piece_07", "Pot_I_Piece_28", "Pot_I_Piece_29",
            "Pot_I_Piece_30", "Pot_J_Piece_12")

FEATURE_HEADER = [
    "dataset", "stem", "vessel", "label_group", "s0_pts", "s1_pts",
    "med_thick_mm", "l2_over_l1", "l3_over_l2", "thick_over_l2",
    "wrap_deg", "med_norm_res", "arm_spread_deg", "k_axes",
]
FLAG_HEADER = FEATURE_HEADER + ["flagged", "reasons"]
SUMMARY_HEADER = [
    "dataset", "total_pieces", "flagged_count", "fpr_pct",
    "primary_5_recalled", "ambig_3_flagged", "excl_body_13_flagged",
]


def pipeline_rows():
    """All 21 excluded pieces with their s0/s1 paths (strictly read-only)."""
    path = os.path.join(T02, "work", "pipeline.tsv")
    with open(path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        return [dict(zip(head, ln.rstrip("\n").split("\t")))
                for ln in fh if ln.strip()]


PIPELINE = pipeline_rows()
EXCLUDED = tuple(sorted(x["stem"] for x in PIPELINE))
EXCL_BODY13 = tuple(s for s in EXCLUDED if s not in PRIMARY5 + AMBIG3)
assert len(EXCLUDED) == 21 and len(EXCL_BODY13) == 13, (EXCLUDED, EXCL_BODY13)
assert set(DERIVED5).issubset(EXCLUDED), DERIVED5


def wall_paths(dataset, stem):
    if dataset == "corpus_t09":
        d = tc.geom_dir(stem)
        return os.path.join(d, stem + ".S0"), os.path.join(d, stem + ".S1")
    row = next(x for x in PIPELINE if x["stem"] == stem)
    return row["s0"], row["s1"]


def vessel(stem):
    return "JUG" if tc.is_jug(stem) else tc.pot_of(stem)


def label_group(dataset, stem):
    if dataset == "corpus_t09":
        return "corpus_157"
    if stem in PRIMARY5:
        return "primary_5"
    if stem in AMBIG3:
        return "ambig_3"
    return "excl_body_13"


def tasks():
    return ([("corpus_t09", s) for s in tc.stems()]
            + [("excluded_t02", s) for s in EXCLUDED])


def rows(path):
    with open(path) as fh:
        head = fh.readline().rstrip("\n").split("\t")
        return head, [dict(zip(head, ln.rstrip("\n").split("\t")))
                      for ln in fh if ln.strip()]


def cache_key(dataset, stem):
    return dataset + "__" + stem
