#!/bin/bash
#SBATCH --job-name=t04_juglet_theta34
#SBATCH --partition=sapphire
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=00:30:00
#SBATCH --output=logs/slurm-%j.out
#SBATCH --error=logs/slurm-%j.err

# Correct only the three Juglet arms whose inherited SFS_WORNESS theta violated
# Ticket 04's explicit theta=3.4 baseline. Preserve every invalid output first.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?SLURM_SUBMIT_DIR not set}"
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3
RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces
T04=.scratch/appendage-handling/t04
STATUS=$PWD/logs/part_b_status.tsv
SUBSTATUS=$PWD/logs/part_b_theta34_rerun_status.tsv
ARCHIVE=$PWD/work/superseded_worness/$SLURM_JOB_ID
STEM=Juglet_Piece_1
ARMS=(baseline_t09 merge_dot_off merge_dot_95)

export OMP_NUM_THREADS=1
export MPLBACKEND=Agg
export PYTHONHASHSEED=0
mkdir -p "$ARCHIVE/logs" "$ARCHIVE/work"
cp -f "$STATUS" "$ARCHIVE/part_b_status.before.tsv"
for f in evidence/crease_sweep_4pieces.tsv logs/crease_details.json; do
  if [ -f "$f" ]; then
    mkdir -p "$ARCHIVE/$(dirname "$f")"
    cp -f "$f" "$ARCHIVE/$f"
  fi
done
for arm in "${ARMS[@]}"; do
  for rel in "logs/part_b/$arm/$STEM" "work/dump25/$arm/$STEM" "work/stages/$arm/$STEM"; do
    src=$PWD/$rel
    dst=$ARCHIVE/$rel
    if [ -e "$src" ]; then
      mkdir -p "$(dirname "$dst")"
      mv "$src" "$dst"
    fi
  done
done

sha256sum "$RUN09/bin-MeshPreprocessingHeadless" "$RUN09/work/stage305.sh" "$RUN09/work/stage_synth_t73.sh" > logs/theta34_frozen_inputs.before.sha256
T04_JUGLET_THETA34_RERUN=1 bash "$T04/run_part_b.sh"
test "$(awk 'NR>1{n++} END{print n+0}' "$SUBSTATUS")" -eq 3
awk -F'	' 'NR>1 && $3!="ok"{bad++} END{print "theta34_rerun_rows=" NR-1, "bad=" bad+0; exit bad?1:0}' "$SUBSTATUS"

"$PY" - <<'PY'
import json
from pathlib import Path
stem = "Juglet_Piece_1"
for arm in ("baseline_t09", "merge_dot_off", "merge_dot_95"):
    path = Path("work/dump25") / arm / stem / stem / "r2_clusters_premerge.json"
    theta = float(json.loads(path.read_text())["theta"])
    assert abs(theta - 3.4) <= 1e-9, (arm, theta)
    print("theta34", arm, theta)
PY

# Retain the two valid Juglet theta arms and replace only the three invalid rows.
awk -F'	' 'NR==1 || $1!="Juglet_Piece_1" || ($1=="Juglet_Piece_1" && ($2=="theta_2p5" || $2=="theta_2p0"))' "$STATUS" > "$STATUS.new"
tail -n +2 "$SUBSTATUS" >> "$STATUS.new"
mv "$STATUS.new" "$STATUS"
test "$(awk 'NR>1{n++} END{print n+0}' "$STATUS")" -eq 20
awk -F'	' 'NR>1 && $3!="ok"{bad++} END{print "final_part_b_rows=" NR-1, "bad=" bad+0; exit bad?1:0}' "$STATUS"

sha256sum "$RUN09/bin-MeshPreprocessingHeadless" "$RUN09/work/stage305.sh" "$RUN09/work/stage_synth_t73.sh" > logs/theta34_frozen_inputs.after.sha256
cmp logs/theta34_frozen_inputs.before.sha256 logs/theta34_frozen_inputs.after.sha256
{
  printf 'rerun_slurm_job_id=%s
' "$SLURM_JOB_ID"
  printf 'stem=%s
' "$STEM"
  printf 'arms=baseline_t09 merge_dot_off merge_dot_95
'
  printf 'explicit_theta=3.4
'
  printf 'superseded_archive=%s
' "$ARCHIVE"
  printf 'final_contract_rows=20
'
} > logs/theta34_rerun_status.txt
echo "== Ticket 04 Juglet theta=3.4 correction complete; await sacct =="
