#!/bin/bash
#SBATCH --job-name=t04_resume
#SBATCH --partition=sapphire
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=logs/slurm-%j.out
#SBATCH --error=logs/slurm-%j.err

# Downstream-only resume after correcting frozen-dump parsing and audited
# ablation/merge/render semantics. Reuses Part A and all twenty Part B runs; no mesh reruns.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:?SLURM_SUBMIT_DIR not set}"
PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3
T04=.scratch/appendage-handling/t04
T03=/data/gpfs/projects/punim2657/SfSpp/runs/20261121-1319_2e951d9_t03-ship/work
export SFS_IMPL="$T03/impl_t03"
export OMP_NUM_THREADS=1
export MPLBACKEND=Agg
export PYTHONHASHSEED=0
printf "%s\n" "${SLURM_JOB_ID}" > logs/resume_slurm_job_id.txt

test -s evidence/factor_table_157.tsv
test "$(awk 'END{print NR-1}' evidence/factor_table_157.tsv)" -eq 157
test "$(awk 'END{print NR-1}' logs/part_b_status.tsv)" -eq 20
awk -F'\t' 'NR>1 && $3!="ok"{bad++} END{print "reuse_part_b_rows=" NR-1, "bad=" bad+0; exit bad?1:0}' logs/part_b_status.tsv
sha256sum -c logs/part_b_inputs.sha256
sha256sum "$T04"/*.py "$T04"/*.sh "$T04"/*.sbatch > logs/resume_t04_scripts.sha256

echo "== ticket 04 downstream resume =="
echo "host:    $(hostname)"
echo "jobid:   ${SLURM_JOB_ID}"
echo "run dir: $PWD"
"$PY" -c 'import sys,numpy,scipy,matplotlib,PIL; print("py",sys.version.split()[0],"numpy",numpy.__version__,"scipy",scipy.__version__,"mpl",matplotlib.__version__,"PIL",PIL.__version__)'

echo "== focused semantic regression tests =="
"$PY" "$T04/test04.py"

echo "== parse existing twenty r2/r3 runs =="
"$PY" "$T04/parse_crease04.py" --run "$PWD" --out evidence/crease_sweep_4pieces.tsv --details logs/crease_details.json

echo "== Part C: ten frozen-selector wrap ablations =="
"$PY" "$T04/juglet1_wrap04.py" --t03 "$T03" --out evidence/juglet1_wrap_ablation.tsv --summary logs/juglet1_wrap_summary.json

echo "== Part D: three evidence renders =="
"$PY" "$T04/render04.py" --run "$PWD" --evidence evidence --renders renders

echo "== output gate =="
"$PY" "$T04/check_outputs04.py" --evidence evidence --renders renders --details logs/crease_details.json
sha256sum -c logs/part_b_inputs.sha256
sha256sum -c logs/resume_t04_scripts.sha256
echo "== ticket 04 resumed outputs complete; await final Slurm sacct =="
