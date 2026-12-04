#!/bin/bash
# Ticket 07 Stage B: frozen shipped rule, final evidence, render, gate.
#SBATCH --job-name=t07_flag_final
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
T07=.scratch/appendage-handling/t07
export PYTHONPATH="$PWD/pylib:$PWD:$PWD/$T07:${PYTHONPATH:-}"
export OMP_NUM_THREADS=1
export MPLBACKEND=Agg
export PYTHONHASHSEED=0
export PYTHONDONTWRITEBYTECODE=1
mkdir -p evidence renders logs work
sha256sum "$T07"/*.py sfs_axes/appendage.py > logs/scripts_final.sha256
$PY -B -m pytest tests -q > logs/pytest.txt 2>&1
tail -3 logs/pytest.txt
$PY "$T07/apply07.py"
$PY "$T07/render07.py"
$PY "$T07/check_outputs07.py"
awk -F "\t" "END{if (NR!=179) exit 1}" evidence/flag_cal_178.tsv
awk -F "\t" "END{if (NR!=3) exit 1}" evidence/flag_summary.tsv
test -s renders/Standalone_flagged_contact_sheet.png
echo "TICKET07_FLAG_GATE_OK job=$SLURM_JOB_ID"
