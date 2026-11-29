#!/usr/bin/env bash
#SBATCH --job-name=t02-excluded-special-parts
#SBATCH --account=punim2657
#SBATCH --partition=sapphire
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --export=ALL
#SBATCH --output=logs/slurm-%j.out
#SBATCH --error=logs/slurm-%j.err
# Submit from the run root so SLURM_SUBMIT_DIR is stable.

set -Eeuo pipefail
ulimit -c 0
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export PYTHONUNBUFFERED=1

RUN="${SLURM_SUBMIT_DIR:-$(pwd)}"
CORP=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp
RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces
SHIP=/data/gpfs/projects/punim2657/SfSpp/runs/20261121-1319_2e951d9_t03-ship
CC_SCRIPT=/data/gpfs/projects/punim2657/sfs_preprocessing/cc_mesh_to_pcd.sh
SIF=/data/gpfs/projects/punim2657/sfs_preprocessing/pcl_191_nurbs.sif
APT=/apps/easybuild-2022/easybuild/software/Compiler/GCCcore/11.3.0/Apptainer/1.3.3/bin/apptainer
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3

[[ "$(basename "$RUN")" =~ ^[0-9]{8}-[0-9]{4}_[0-9a-f]{7}_t02-excluded-special-parts$ ]]
[[ -x "$PY" ]]
[[ -f "$CC_SCRIPT" ]]
[[ -f "$SIF" ]]
[[ -x "$APT" ]]
[[ -x "$RUN09/bin-MeshPreprocessingHeadless" ]]

mkdir -p "$RUN"/{logs,out,evidence,renders,work/pieces,work/clouds,work/tmp,work/apptainer-cache,work/apptainer-tmp,work/matplotlib}
export TMPDIR="$RUN/work/tmp"
export APPTAINER_CACHEDIR="$RUN/work/apptainer-cache"
export APPTAINER_TMPDIR="$RUN/work/apptainer-tmp"
export MPLCONFIGDIR="$RUN/work/matplotlib"
export XDG_CACHE_HOME="$RUN/work/cache"
mkdir -p "$XDG_CACHE_HOME"

# Re-establish the 21-piece union from the released manifest, not from every PCD.
"$PY" -B - "$RUN" <<'PY'
import csv
import hashlib
import sys
from pathlib import Path

run = Path(sys.argv[1])
corp = Path("/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp")
expected = [
    "Pot_C_Piece_05", "Pot_C_Piece_06", "Pot_C_Piece_07",
    "Pot_D_Piece_30", "Pot_D_Piece_31", "Pot_D_Piece_32",
    "Pot_E_Piece_32", "Pot_E_Piece_33", "Pot_E_Piece_34",
    "Pot_F_Piece_07",
    "Pot_I_Piece_28", "Pot_I_Piece_29", "Pot_I_Piece_30",
    "Pot_J_Piece_12", "Pot_J_Piece_13", "Pot_J_Piece_14",
    "Pot_J_Piece_15", "Pot_J_Piece_16", "Pot_J_Piece_17",
    "Pot_J_Piece_18", "Pot_J_Piece_19",
]
derived_expected = [
    "Pot_F_Piece_07", "Pot_I_Piece_28", "Pot_I_Piece_29",
    "Pot_I_Piece_30", "Pot_J_Piece_12",
]
released_path = corp / "Point/MANIFEST_released.tsv"
derived_path = corp / "Point/MANIFEST_derived.tsv"
with released_path.open(newline="") as f:
    released = list(csv.DictReader(f, delimiter="\t"))
with derived_path.open(newline="") as f:
    derived = list(csv.DictReader(f, delimiter="\t"))
released_stems = sorted(r["piece"] for r in released)
derived_stems = sorted(r["piece"] for r in derived)
mesh_stems = set()
mesh_paths = {}
for p in (corp / "Mesh").iterdir():
    if p.name.endswith("_Mesh_DS.obj"):
        stem = p.name[:-len("_Mesh_DS.obj")]
    elif p.name.endswith("_Mesh.obj"):
        stem = p.name[:-len("_Mesh.obj")]
    else:
        continue
    mesh_stems.add(stem)
    if stem not in mesh_paths or p.name.endswith("_Mesh_DS.obj"):
        mesh_paths[stem] = str(p)
unreleased = sorted(mesh_stems - set(released_stems))
fresh = sorted(set(unreleased) - set(derived_stems))
assert len(released) == 143, len(released)
assert derived_stems == derived_expected, derived_stems
assert unreleased == expected, (unreleased, expected)
assert len(fresh) == 16, len(fresh)
assert sorted(fresh + derived_stems) == expected
assert all(stem in mesh_paths for stem in expected)
(run / "work/targets.txt").write_text("\n".join(expected) + "\n")
(run / "work/derived.txt").write_text("\n".join(derived_stems) + "\n")
(run / "work/fresh.txt").write_text("\n".join(fresh) + "\n")
(run / "work/mesh_paths.tsv").write_text(
    "stem\tmesh\n" + "".join(f"{s}\t{mesh_paths[s]}\n" for s in expected)
)
def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()
text = [
    "corpus_authority=CORP/Point/MANIFEST_released.tsv",
    f"released_rows={len(released)}",
    "released_header=pot\tpiece\tpoints\tbytes\tmd5\theader_ok",
    f"released_sha256={sha256(released_path)}",
    "derived_authority=CORP/Point/MANIFEST_derived.tsv",
    f"derived_rows={len(derived)}",
    f"derived_sha256={sha256(derived_path)}",
    f"mesh_stems={len(mesh_stems)}",
    f"unreleased_mesh_count={len(unreleased)}",
    f"fresh_probe_count={len(fresh)}",
    f"t09_derived_count={len(derived_stems)}",
    "union_check=fresh_probe(16)+t09_derived(5)=unreleased_meshes(21)",
    "unreleased_stems=" + ",".join(unreleased),
    "fresh_probe_stems=" + ",".join(fresh),
    "t09_derived_stems=" + ",".join(derived_stems),
]
(run / "evidence/corpus_authority.txt").write_text("\n".join(text) + "\n")
print("CORPUS_AUTHORITY_OK released=143 unreleased=21 fresh=16 derived=5")
PY

PIPELINE="$RUN/work/pipeline.tsv"
printf 'stem\tsource\tcc_rc\tmesh_rc\tmesh\tpcd\tlog\ts0\ts1\tauthor_axis\taxis_source\n' > "$PIPELINE"

copy_author_axis() {
    local stem=$1 dest=$2 src="$CORP/Axes/$1_Axis.xyz" source=author
    if [[ -f "$src" ]]; then
        cp -- "$src" "$dest"
    else
        [[ "$stem" == "Pot_C_Piece_07" ]]
        printf '0 0 0 0 0 1\n' > "$dest"
        source=dummy_C07
    fi
    printf '%s' "$source"
}

# Five derived clouds: reuse the frozen t09 outputs read-only, copy only small logs/surfaces.
while IFS= read -r stem; do
    [[ -n "$stem" ]]
    pot=$(printf '%s' "$stem" | cut -d_ -f1,2)
    piece="$RUN/work/pieces/$stem"
    mkdir -p "$piece" "$RUN/out/$pot/geom"
    src_log="$RUN09/out/$pot/pieces/$stem/mesh.log"
    src_s0="$RUN09/out/$pot/geom/$stem.S0"
    src_s1="$RUN09/out/$pot/geom/$stem.S1"
    [[ -s "$src_log" && -s "$src_s0" && -s "$src_s1" ]]
    cp -- "$src_log" "$piece/mesh.log"
    cp -- "$src_s0" "$RUN/out/$pot/geom/$stem.S0"
    cp -- "$src_s1" "$RUN/out/$pot/geom/$stem.S1"
    axis_source=$(copy_author_axis "$stem" "$piece/author_axis.xyz")
    mesh=$(awk -F '\t' -v s="$stem" '$1==s {print $2}' "$RUN/work/mesh_paths.tsv")
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
        "$stem" t09_derived 0 0 "$mesh" - "$piece/mesh.log" \
        "$RUN/out/$pot/geom/$stem.S0" "$RUN/out/$pot/geom/$stem.S1" \
        "$piece/author_axis.xyz" "$axis_source" >> "$PIPELINE"
    echo "DERIVED_OK $stem"
done < "$RUN/work/derived.txt"

# Sixteen fresh probes. Every binary invocation is confined to its private stage.
while IFS= read -r stem; do
    [[ -n "$stem" ]]
    pot=$(printf '%s' "$stem" | cut -d_ -f1,2)
    piece="$RUN/work/pieces/$stem"
    cloud_dir="$RUN/work/clouds/$stem"
    stage="$piece/stage"
    mkdir -p "$piece" "$cloud_dir" \
        "$stage/Dataset/Point/$pot" "$stage/Dataset/Mesh/$pot" \
        "$stage/Dataset/Axes" "$stage/Dataset/Breaklines/$pot" \
        "$stage/Dataset/Surfaces/$pot" "$stage/Temp/Data/$pot" \
        "$stage/Temp/Temp_edge/$pot" "$stage/Temp/Temp/$pot" \
        "$RUN/out/$pot/geom"
    mesh=$(awk -F '\t' -v s="$stem" '$1==s {print $2}' "$RUN/work/mesh_paths.tsv")
    [[ -s "$mesh" ]]
    axis_source=$(copy_author_axis "$stem" "$piece/author_axis.xyz")

    set +e
    bash "$CC_SCRIPT" -i "$mesh" -o "$cloud_dir" -f > "$piece/cc.log" 2>&1
    cc_rc=$?
    set -e
    pcd=-
    mesh_rc=-1
    s0=-
    s1=-
    if [[ "$cc_rc" -eq 0 ]]; then
        candidate_count=$(find "$cloud_dir" -maxdepth 1 -type f -name "$stem*_Point.pcd" | wc -l)
        [[ "$candidate_count" -eq 1 ]]
        pcd=$(find "$cloud_dir" -maxdepth 1 -type f -name "$stem*_Point.pcd" -print -quit)
        ln -s -- "$mesh" "$stage/Dataset/Mesh/$pot/${stem}_Mesh.obj"
        ln -s -- "$pcd" "$stage/Dataset/Point/$pot/${stem}_Point.pcd"
        cp -- "$piece/author_axis.xyz" "$stage/Dataset/Axes/${stem}_Axis.xyz"

        # Remove every inherited SFS/POT setting so the frozen paper-chain defaults apply.
        for var in $(compgen -v SFS_); do unset "$var"; done
        unset POT_NAME || true
        set +e
        (
            cd "$stage"
            "$APT" exec --bind /data/gpfs/projects/punim2657:/data/gpfs/projects/punim2657 "$SIF" env \
                POT_NAME="$pot" \
                SFS_AXIS_FILE="$stage/Dataset/Axes/${stem}_Axis.xyz" \
                SFS_STATUS_FILE="$piece/status_raw.tsv" \
                SFS_PAPER_CHAIN=1 \
                SFS_PAPER_THETA=3.4 \
                SFS_PAPER_KAPPA=1.0 \
                SFS_PAPER_NB=10 \
                SFS_SMOOTHNESS_DEG=3.4 \
                SFS_CURVATURE_THRESH=1.0 \
                "$RUN09/bin-MeshPreprocessingHeadless"
        ) > "$piece/mesh.log" 2>&1
        mesh_rc=$?
        set -e

        for ext in ply xyz; do
            src0="$stage/Temp/Data/$pot/${stem}_Surface_0.$ext"
            src1="$stage/Temp/Data/$pot/${stem}_Surface_1.$ext"
            if [[ -s "$src0" ]]; then
                cp -- "$src0" "$RUN/out/$pot/geom/$stem.S0"
                s0="$RUN/out/$pot/geom/$stem.S0"
            fi
            if [[ -s "$src1" ]]; then
                cp -- "$src1" "$RUN/out/$pot/geom/$stem.S1"
                s1="$RUN/out/$pot/geom/$stem.S1"
            fi
        done
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
        "$stem" fresh_probe "$cc_rc" "$mesh_rc" "$mesh" "$pcd" \
        "$piece/mesh.log" "$s0" "$s1" "$piece/author_axis.xyz" "$axis_source" >> "$PIPELINE"
    echo "FRESH_DONE $stem cc_rc=$cc_rc mesh_rc=$mesh_rc"
done < "$RUN/work/fresh.txt"

[[ "$(wc -l < "$PIPELINE")" -eq 22 ]]
export SFS_IMPL="$SHIP/work/impl_t03"
export PYTHONPATH="$SHIP/work:$SFS_IMPL:$SFS_IMPL/scripts"
"$PY" -B "$RUN/work/probe02.py" --run "$RUN" --jobs "$SLURM_CPUS_PER_TASK"
"$PY" -B "$RUN/work/probe02.py" --run "$RUN" --verify-only | tee "$RUN/logs/verification.txt"

# run_status.txt is captured externally only after Slurm has written the final
# COMPLETED/0:0 accounting row; a running job cannot truthfully assert that state.
echo "T02_RUN_OK job=$SLURM_JOB_ID run=$RUN"
