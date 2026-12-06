#!/usr/bin/env bash
# Ticket 08 Stage 2: end-to-end runs on axes08_app_* (active appendage guard).
# usage: T08_RUN=<run> launch_e2e08.sh 2A|2B [DEP_JOBID]
# 2A = Pot E G D J + def_3x Juglet + jugsum; 2B = Pot A B C F H I.
set -euo pipefail
STAGE=${1:?usage: launch_e2e08.sh 2A|2B [DEP_JOBID]}
DEP=${2:-}
RUN=${T08_RUN:?set T08_RUN}
RUNS=/data/gpfs/projects/punim2657/SfSpp/runs
SHIP=$RUNS/20261121-1319_2e951d9_t03-ship
GIT7=431fcda
STAMP=$(date -u +%Y%m%d-%H%M)
AXPOT=$RUN/out/axes08_app_own
AXJUG=$RUN/out/axes08_app_juglet_def3x
W=$RUN/work/t08
mkdir -p "$W"
test -d "$AXPOT" || { echo "missing $AXPOT" >&2; exit 1; }
test -d "$AXJUG" || { echo "missing $AXJUG" >&2; exit 1; }
cp -f "$SHIP/work/submit_t03_jugsum.sbatch" "$W/submit_t08_jugsum.sbatch"
export T08_RUN=$RUN
echo "[launch08] stage=$STAGE dep=${DEP:-none} stamp=$STAMP"
case "$STAGE" in
  2A)
    bash "$W/make_t08_e2e.sh" "$STAMP" "E G D J" "$DEP"
    bash "$W/make_t08_juglet.sh" "$STAMP" "$DEP" ;;
  2B) bash "$W/make_t08_e2e.sh" "$STAMP" "A B C F H I" "$DEP" ;;
  *) echo "unknown stage" >&2; exit 2 ;;
esac
echo "[launch08] stage $STAGE submitted; poll every job id (including jugsum)"
