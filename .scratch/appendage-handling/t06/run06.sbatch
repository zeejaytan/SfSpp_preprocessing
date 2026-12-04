#!/bin/bash
# Ticket 06 Option A Step B: pytest + hysteresis sweep + 157-piece 3-arm calibration.
#SBATCH --job-name=t06_hyst_cal
#SBATCH --account=punim2657
#SBATCH --partition=sapphire
#SBATCH --time=01:30:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=8
#SBATCH --mem=32G
#SBATCH --output=logs/slurm-%j.out
#SBATCH --error=logs/slurm-%j.err
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
echo "$SLURM_JOB_ID" > logs/slurm_job_id.txt
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3
T06=.scratch/appendage-handling/t06
# pytest is installed run-locally in pylib/ at staging (the shared TORA env has no pytest).
export PYTHONPATH="$PWD/pylib:$PWD:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1
export MPLBACKEND=Agg
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
mkdir -p evidence renders logs
sha256sum "$T06"/*.py > logs/scripts.sha256
$PY -B -m pytest tests -q > logs/pytest.txt 2>&1
tail -3 logs/pytest.txt
$PY "$T06/sweep06.py" --jobs 8
$PY "$T06/calibrate06.py" --jobs 8
$PY "$T06/render06.py"
$PY "$T06/check_outputs06.py"
awk -F "\t" "END{if (NR!=472) exit 1}" evidence/trim_cal_157.tsv
awk -F "\t" "END{if (NR!=4) exit 1}" evidence/arm_summary.tsv
test -s renders/Trimmed_sherds_hyst_vs_3p0_gallery.png
test -s renders/Pot_J_Piece_01_and_Juglet_1_trim_detail.png
test -s renders/Pot_J_01_hysteresis_sweep.png
echo "TICKET06_HYST_GATE_OK job=$SLURM_JOB_ID"
