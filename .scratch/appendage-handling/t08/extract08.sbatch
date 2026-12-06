#!/bin/bash
#SBATCH --job-name=t08-appendage-e2e
#SBATCH --account=punim2657
#SBATCH --partition=sapphire
#SBATCH --time=01:30:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=logs/slurm-t08-extract-%j.out
#SBATCH --error=logs/slurm-t08-extract-%j.err
set -uo pipefail
cd "$SLURM_SUBMIT_DIR"
echo "$SLURM_JOB_ID" > logs/slurm_job_id.txt
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3
CORP=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp
mkdir -p evidence renders logs out
sha256sum .scratch/appendage-handling/t08/*.py .scratch/appendage-handling/t08/*.sbatch > logs/scripts.sha256
export PYTHONPATH="$PWD/pylib:$PWD"
export OMP_NUM_THREADS=1 MPLBACKEND=Agg PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1
$PY -B -m pytest tests -q > logs/pytest.txt 2>&1
RC=$?
tail -3 logs/pytest.txt
test "$RC" -eq 0 || { echo "pytest rc=$RC"; exit 2; }
find "$CORP" -maxdepth 3 -type f -exec md5sum {} + | sort -k2 > logs/corpus_md5_before.txt
echo "corpus md5 before: $(wc -l < logs/corpus_md5_before.txt) files"
$PY -B .scratch/appendage-handling/t08/extract08.py --run "$PWD" --jobs 8 > logs/extract08.log 2>&1
RC=$?
tail -20 logs/extract08.log
echo "[t08-extract] rc=$RC job=$SLURM_JOB_ID" | tee logs/run_status.txt
exit "$RC"
