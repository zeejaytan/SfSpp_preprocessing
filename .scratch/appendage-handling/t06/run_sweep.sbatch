#!/bin/bash
# Ticket 06 Option A Step A: 4.0x hysteresis low-mult sweep on two pieces.
#SBATCH --job-name=t06_hyst_sweep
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
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1
export MPLBACKEND=Agg
export PYTHONHASHSEED=0
mkdir -p evidence renders logs
sha256sum "$T06"/*.py > logs/scripts.sha256
$PY "$T06/sweep06.py" --jobs 8
awk -F "\t" "END{if (NR!=11) exit 1}" evidence/hysteresis_sweep_2pieces.tsv
test -s renders/Pot_J_01_hysteresis_sweep.png
echo "TICKET06_SWEEP_OK job=$SLURM_JOB_ID"
