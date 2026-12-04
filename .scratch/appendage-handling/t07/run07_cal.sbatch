#!/bin/bash
# Ticket 07 Stage A: pytest + 157+21 scale-free feature table and rule grid.
#SBATCH --job-name=t07_feat_cal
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
echo "$SLURM_JOB_ID" > logs/slurm_job_id_cal.txt
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3
T07=.scratch/appendage-handling/t07
export PYTHONPATH="$PWD/pylib:$PWD:$PWD/$T07:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1
export MPLBACKEND=Agg
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
mkdir -p evidence renders logs work
sha256sum "$T07"/*.py > logs/scripts_cal.sha256
$PY -B -m pytest tests -q > logs/pytest_cal.txt 2>&1
tail -3 logs/pytest_cal.txt
$PY "$T07/calibrate07.py" --jobs 8
awk -F "\t" "END{if (NR!=179) exit 1}" evidence/feature_178.tsv
test -s work/axes_178.npz
echo "TICKET07_FEATURE_GATE_OK job=$SLURM_JOB_ID"
