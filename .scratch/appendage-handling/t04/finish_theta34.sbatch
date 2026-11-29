#!/bin/bash
#SBATCH --job-name=t04_theta34_finish
#SBATCH --partition=sapphire
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=00:10:00
#SBATCH --output=logs/slurm-%j.out
#SBATCH --error=logs/slurm-%j.err

# Recover the canonical 20-row status after the successful three-arm geometry rerun.
# Slurm 35967277 failed only because its replacement dropped the two valid theta arms.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?SLURM_SUBMIT_DIR not set}"
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3
RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces
ARCHIVE=$PWD/work/superseded_worness/35967277
STATUS=$PWD/logs/part_b_status.tsv
SUBSTATUS=$PWD/logs/part_b_theta34_rerun_status.tsv
STEM=Juglet_Piece_1

test -d "$ARCHIVE"
test -s "$ARCHIVE/part_b_status.before.tsv"
test -s "$SUBSTATUS"
awk -F'\t' 'NR==1 || $1!="Juglet_Piece_1" || ($1=="Juglet_Piece_1" && ($2=="theta_2p5" || $2=="theta_2p0"))' "$ARCHIVE/part_b_status.before.tsv" > "$STATUS.new"
tail -n +2 "$SUBSTATUS" >> "$STATUS.new"
mv "$STATUS.new" "$STATUS"

test "$(awk 'END{print NR-1}' "$STATUS")" -eq 20
awk -F'\t' 'NR>1 && $3!="ok"{bad++} END{print "recovered_part_b_rows=" NR-1, "bad=" bad+0; exit bad?1:0}' "$STATUS"

"$PY" - <<'PY'
from pathlib import Path
status = [line.split("\t") for line in Path("logs/part_b_status.tsv").read_text().splitlines()[1:]]
pairs = {(row[0], row[1]) for row in status}
arms = ["baseline_t09", "theta_2p5", "theta_2p0", "merge_dot_887", "merge_dot_95"]
jug_arms = ["baseline_t09", "theta_2p5", "theta_2p0", "merge_dot_off", "merge_dot_95"]
expected = {(stem, arm) for stem in ["Pot_J_Piece_01", "Pot_J_Piece_02", "Pot_J_Piece_03"] for arm in arms}
expected |= {("Juglet_Piece_1", arm) for arm in jug_arms}
assert len(status) == 20 and pairs == expected, (len(status), pairs ^ expected)
import json
theta = {"baseline_t09": 3.4, "theta_2p5": 2.5, "theta_2p0": 2.0, "merge_dot_off": 3.4, "merge_dot_95": 3.4}
for arm, want in theta.items():
    path = Path("work/dump25") / arm / "Juglet_Piece_1" / "Juglet_Piece_1" / "r2_clusters_premerge.json"
    got = float(json.loads(path.read_text())["theta"])
    assert abs(got - want) <= 1e-9, (arm, got, want)
    print("theta34_recovered", arm, got)
PY

sha256sum "$RUN09/bin-MeshPreprocessingHeadless" "$RUN09/work/stage305.sh" "$RUN09/work/stage_synth_t73.sh" > logs/theta34_frozen_inputs.after.sha256
cmp logs/theta34_frozen_inputs.before.sha256 logs/theta34_frozen_inputs.after.sha256
{
  printf 'rerun_slurm_job_id=35967277\n'
  printf 'finish_slurm_job_id=%s\n' "$SLURM_JOB_ID"
  printf 'stem=Juglet_Piece_1\n'
  printf 'arms=baseline_t09 theta_2p5 theta_2p0 merge_dot_off merge_dot_95\n'
  printf 'corrected_arms=baseline_t09 merge_dot_off merge_dot_95\n'
  printf 'explicit_theta_corrected=3.4\n'
  printf 'superseded_archive=%s\n' "$ARCHIVE"
  printf 'final_contract_rows=20\n'
} > logs/theta34_rerun_status.txt
echo "== Ticket 04 Juglet theta=3.4 status recovery complete; await sacct =="
