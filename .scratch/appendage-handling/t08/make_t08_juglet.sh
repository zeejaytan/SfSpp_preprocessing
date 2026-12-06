#!/bin/bash
# Ticket 08 Stage 2 (Juglet): 4 def_3x repeats from the t05-juglet rig; only the axes change.
# usage: T08_RUN=<run> make_t08_juglet.sh <STAMP> [DEP]
set -euo pipefail
STAMP=$1
DEP="${2:-}"
RUNS=/data/gpfs/projects/punim2657/SfSpp/runs
GIT7=431fcda
SRC=$RUNS/20261120-1106_9e0fe6a_t05-juglet
RUN=$RUNS/${STAMP}_${GIT7}_t08-juglet
AX=${T08_RUN:?set T08_RUN}/out/axes08_app_juglet_def3x
STAGE=$(cd "$(dirname "$0")" && pwd)
test -d "$AX" || { echo "missing $AX" >&2; exit 1; }
N=$(ls "$AX" | grep -c 'Juglet_Piece_.*_Axis.xyz$' || true)
echo "axes08_app_juglet_def3x: $N piece axes"
test "$N" -ge 9 || { echo "too few juglet axes" >&2; exit 1; }
head -1 "$AX/Juglet_Piece_1_Axis.xyz"
mkdir -p "$RUN"/{logs,out,work,score,tools,runs}
cp -f "$SRC"/src362.tar.gz "$RUN"/
cp -a "$SRC"/tools/. "$RUN"/tools/
cp -f "$SRC"/work/checkacc333.py "$SRC"/work/sum_t05_juglet.py "$RUN"/work/
sed -i 's#^OWN=\$RUN/out/axes05_juglet_def3x#OWN=\$RUN/out/axes08_app_juglet_def3x#' "$RUN"/tools/stage363.sh
grep -q 'axes08_app_juglet_def3x' "$RUN"/tools/stage363.sh || { echo "stage363 OWN not rewritten" >&2; exit 1; }
for R in 1 2 3 4; do
  printf 'juglet_own_xy_r%s\tjuglet_own\tfull\t1\t1\t10\tinc_jug\t-DJUGLET_ORIG\ton\n' "$R" >> "$RUN"/work/arm363_map.tsv
done
sed -e 's#--job-name=t05-juglet#--job-name=t08-juglet#' \
    -e 's#SOURCE_COMMIT=4beb57f#SOURCE_COMMIT=431fcda#' \
    -e 's|^# submit363.sbatch -- ticket 363 Part B.*|# submit363 clone -- ticket 08 Stage 2: four def_3x juglet repeats on axes08_app_juglet_def3x (active appendage guard).|' \
    -e 's#RUN/out/axes05_juglet_def3x#RUN/out/axes08_app_juglet_def3x#g' \
    -e 's#t05-juglet#t08-juglet#g' \
    "$SRC"/submit_t05_juglet.sbatch > "$RUN"/submit_t08_juglet.sbatch
grep -q 'axes08_app_juglet_def3x' "$RUN"/submit_t08_juglet.sbatch || { echo "juglet submit AXREF not rewritten" >&2; exit 1; }
cp -r "$AX" "$RUN"/out/axes08_app_juglet_def3x
cat > "$RUN/run.json" <<EOF
{"runid": "$(basename "$RUN")", "ticket": 8, "tag": "t08-juglet", "commit": "$GIT7", "axes": "$AX", "arms": ["juglet_own_xy_r1", "juglet_own_xy_r2", "juglet_own_xy_r3", "juglet_own_xy_r4"], "template": "$SRC", "depends_on": "$DEP"}
EOF
if [ -n "$DEP" ]; then
  JID=$(cd "$RUN" && sbatch --parsable --export=ALL,RUN_DIR="$RUN",SOURCE_COMMIT="$GIT7" --dependency=afterok:$DEP submit_t08_juglet.sbatch)
else
  JID=$(cd "$RUN" && sbatch --parsable --export=ALL,RUN_DIR="$RUN",SOURCE_COMMIT="$GIT7" submit_t08_juglet.sbatch)
fi
printf "%s\t%s\t%s\t%s\t\t\n" "$(basename "$RUN")" "$JID" "$GIT7" "t08-juglet" >> "$RUNS/index.tsv"
echo "juglet $(basename "$RUN") $JID"
sed -e "s#^RUN=.*#RUN=$RUN#" "$STAGE"/submit_t08_jugsum.sbatch > "$RUN"/submit_t08_jugsum.sbatch
JID2=$(cd "$RUN" && sbatch --parsable --dependency=afterok:$JID submit_t08_jugsum.sbatch)
printf "%s\t%s\t%s\t%s\t\t\n" "$(basename "$RUN")" "$JID2" "$GIT7" "t08-jugsum" >> "$RUNS/index.tsv"
echo "jugsum $JID2 (afterok:$JID)"
