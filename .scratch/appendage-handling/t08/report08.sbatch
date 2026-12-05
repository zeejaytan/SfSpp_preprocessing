#!/bin/bash
#SBATCH --job-name=t08-report
#SBATCH --account=punim2657
#SBATCH --partition=sapphire
#SBATCH --time=01:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --output=logs/slurm-report-%j.out
#SBATCH --error=logs/slurm-report-%j.err
set -uo pipefail
cd "${SLURM_SUBMIT_DIR}"
RUN=${RUN:-$SLURM_SUBMIT_DIR}
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3
CORP=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp
T=$RUN/work/t08
export T08_RUN="$PWD"
export PYTHONPATH="$PWD/pylib:$PWD"
export MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
find "$CORP" -maxdepth 3 -type f -exec md5sum {} + | sort -k2 > logs/corpus_md5_after.txt
sha256sum $T/*.py $T/*.sh > logs/t08_scripts.sha256
$PY -B $T/report08.py --run "$PWD" --phase tables > logs/report08_tables.log 2>&1 || { tail -30 logs/report08_tables.log; exit 2; }
$PY -B $T/report08.py --run "$PWD" --phase render > logs/report08_render.log 2>&1 || { tail -30 logs/report08_render.log; exit 3; }
$PY -B $T/report08.py --run "$PWD" --phase jobs > logs/report08_jobs.log 2>&1 || { tail -30 logs/report08_jobs.log; exit 4; }
$PY -B $T/check08.py --run "$PWD" > logs/check08.txt 2>&1
RC=$?
tail -40 logs/check08.txt
echo "[t08-report] CHECK_RC=$RC"
exit "$RC"
