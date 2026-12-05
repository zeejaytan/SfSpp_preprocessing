#!/bin/bash
# Ticket 08 Stage 2 (pots): ten-pot end-to-end jobs on axes08_app_own (431fcda).
# Derived from frozen make_t03_e2e.sh: ONLY AX_318 -> $AX08, job-name, ticket
# number and tags change; arms and two repeats are untouched.
# usage: T08_RUN=<run> make_t08_e2e.sh <STAMP> "A B C" [DEP]
set -euo pipefail
STAMP=$1
ONLY="${2:-A B C D E F G H I J}"
DEP="${3:-}"
RUNS=/data/gpfs/projects/punim2657/SfSpp/runs
GIT7=431fcda
AX08=${T08_RUN:?set T08_RUN}/out/axes08_app_own
test -d "$AX08" || { echo "missing $AX08" >&2; exit 1; }
N=$(ls "$AX08" | grep -c '_Axis.xyz$' || true)
echo "axes08_app_own: $N files (148 pot pieces)"
GT=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp/"Ground Truth Axes"
MISS=0
for f in "$GT"/Pot_*_Axis.xyz; do
  S=$(basename "$f" _Axis.xyz)
  test -f "$AX08/${S}_Axis.xyz" || { echo "missing axis for GT stem $S" >&2; MISS=$((MISS+1)); }
done
test "$MISS" -eq 0 || { echo "$MISS GT stems missing" >&2; exit 1; }
echo "all 141 GT pot stems present"
for P in $ONLY; do
  SRC=$RUNS/20261109-1426_ecd5bb8_t319-pot$P
  RUN=$RUNS/${STAMP}_${GIT7}_t08-pot$P
  mkdir -p "$RUN"/{logs,out,score,trees,work/axes_k3}
  ( cd "$SRC/work" && cp -r *.py arm67.sh shim inc_src "$RUN/work/" )
  SED="s#^AX_318=.*#AX_318=$AX08#; s#--job-name=t319-pot$P#--job-name=t08-pot$P#; s|^# Ticket 319:.*|# Ticket 08: pot end-to-end, MO control + axes08_app_own with active appendage guard at 431fcda, two repeats, derived from $SRC.|"
  case $P in
    D) SED="$SED; s|^#SBATCH --cpus-per-task=.*|#SBATCH --cpus-per-task=32|; s|^#SBATCH --mem=.*|#SBATCH --mem=64G|" ;;
    G|J) SED="$SED; s|^#SBATCH --cpus-per-task=.*|#SBATCH --cpus-per-task=16|; s|^#SBATCH --mem=.*|#SBATCH --mem=32G|" ;;
    E|I) SED="$SED; s|^#SBATCH --cpus-per-task=.*|#SBATCH --cpus-per-task=32|; s|^#SBATCH --mem=.*|#SBATCH --mem=64G|" ;;
  esac
  sed -e "$SED" "$SRC/submit.sbatch" > "$RUN/submit.sbatch"
  grep -q "^AX_318=$AX08" "$RUN/submit.sbatch"
  grep -q '_MOR1' "$RUN/submit.sbatch"
  cat > "$RUN/run.json" <<EOF
{"runid": "$(basename "$RUN")", "ticket": 8, "pot": "$P", "tag": "t08-pot$P", "commit": "$GIT7", "axes": "$AX08", "arms": ["${P}_MOR1", "${P}_MOR2", "${P}_K3R1", "${P}_K3R2"], "template": "$SRC", "depends_on": "$DEP"}
EOF
  if [ -n "$DEP" ]; then
    JID=$(cd "$RUN" && sbatch --parsable --dependency=afterok:$DEP submit.sbatch)
  else
    JID=$(cd "$RUN" && sbatch --parsable submit.sbatch)
  fi
  printf "%s\t%s\t%s\t%s\t\t\n" "$(basename "$RUN")" "$JID" "$GIT7" "t08-pot$P" >> "$RUNS/index.tsv"
  echo "$P $(basename "$RUN") $JID"
done
