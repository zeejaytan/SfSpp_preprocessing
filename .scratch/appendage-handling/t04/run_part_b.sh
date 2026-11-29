#!/usr/bin/env bash
# Ticket 04 Part B: twenty unmodified frozen-binary runs with Ticket 25 dumps.
set -euo pipefail
RUN=${SLURM_SUBMIT_DIR:?SLURM_SUBMIT_DIR not set}
RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces
CORP=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp
T331=/data/gpfs/projects/punim2657/SfSpp/runs/20261112-0218_b1e1580_t331-large
LG=/data/gpfs/projects/punim2657/Dataset/Juglet_large
SIF=/data/gpfs/projects/punim2657/sfs_preprocessing/pcl_191_nurbs.sif
APT=/apps/easybuild-2022/easybuild/software/Compiler/GCCcore/11.3.0/Apptainer/1.3.3/bin/apptainer
MESH_BIN=$RUN09/bin-MeshPreprocessingHeadless
STAGE_POT=$RUN09/work/stage305.sh
STAGE_JUG=$RUN09/work/stage_synth_t73.sh
SHIPPED=(SFS_PAPER_CHAIN=1 SFS_PAPER_THETA=3.4 SFS_PAPER_KAPPA=1.0 SFS_PAPER_NB=10 SFS_SMOOTHNESS_DEG=3.4 SFS_CURVATURE_THRESH=1.0)
ENV3=(SFS_NORMAL_MODE=radius SFS_NORMAL_RADIUS_MM=1.0 SFS_MERGE_CLUSTER_DOT=0.887 SFS_GROW_BASE_MM=1.5 SFS_GROW_BASE_THETA_DEG=25 SFS_TREE_UNITS_PER_MM=3.0)
STEMS=(Pot_J_Piece_01 Pot_J_Piece_02 Pot_J_Piece_03 Juglet_Piece_1)
ARMS=(baseline_t09 theta_2p5 theta_2p0 merge_dot_887 merge_dot_95)
STATUS=$RUN/logs/part_b_status.tsv
if [ "${T04_JUGLET_THETA34_RERUN:-0}" = 1 ]; then
  STEMS=(Juglet_Piece_1)
  ARMS=(baseline_t09 merge_dot_887 merge_dot_95)
  STATUS=$RUN/logs/part_b_theta34_rerun_status.tsv
fi

for v in $(compgen -e | grep -E '^(SFS_|POT_NAME$)'); do unset "$v"; done
unset SFS_DEDUPE SFS_WALL_PAIR_FILTER 2>/dev/null || true
mkdir -p "$RUN/logs/part_b" "$RUN/work/stages" "$RUN/work/dump25"
printf 'piece\tarm\tstatus\tmesh_rc\tnote\n' > "$STATUS"
sha256sum "$MESH_BIN" "$STAGE_POT" "$STAGE_JUG" > "$RUN/logs/part_b_inputs.sha256"

for stem in "${STEMS[@]}"; do
  if [ "$stem" = Juglet_Piece_1 ]; then
    pot=Juglet_large
    base=("${ENV3[@]}" SFS_PAPER_THETA=3.4)
    worness=(SFS_WORNESS=0.7)
    cloud=$T331/cloud_mesh/${stem}_Point.pcd
    axis=$LG/${stem}_Axis.xyz
  else
    pot=Pot_J
    base=("${SHIPPED[@]}")
    worness=()
    cloud=$CORP/Point/Pot_J/${stem}_Point.pcd
    axis=$CORP/Axes/${stem}_Axis.xyz
  fi
  for requested_arm in "${ARMS[@]}"; do
    arm=$requested_arm
    extra=()
    case "$requested_arm" in
      theta_2p5) extra=(SFS_PAPER_THETA=2.5 SFS_SMOOTHNESS_DEG=2.5) ;;
      theta_2p0) extra=(SFS_PAPER_THETA=2.0 SFS_SMOOTHNESS_DEG=2.0) ;;
      merge_dot_887)
        if [ "$stem" = Juglet_Piece_1 ]; then
          arm=merge_dot_off
          extra=(SFS_MERGE_CLUSTER_DOT=0.0)
        else
          extra=(SFS_MERGE_CLUSTER_DOT=0.887)
        fi
        ;;
      merge_dot_95) extra=(SFS_MERGE_CLUSTER_DOT=0.95) ;;
    esac
    cell=$RUN/logs/part_b/$arm/$stem
    stage=$RUN/work/stages/$arm/$stem
    dump=$RUN/work/dump25/$arm/$stem
    case "$stage" in "$RUN"/work/stages/*) ;; *) echo "unsafe stage path $stage"; exit 3;; esac
    mkdir -p "$cell"
    if [ "$stem" = Juglet_Piece_1 ]; then
      env MESH_ROOT="$T331/mesh_large" bash "$STAGE_JUG" "$stage" "$pot" "$stem" "$axis" "$cloud" REAL-RELEASED-CLOUD > "$cell/stage.log" 2>&1
    else
      bash "$STAGE_POT" "$stage" "$pot" "$stem" "$axis" "$cloud" REAL-RELEASED-CLOUD > "$cell/stage.log" 2>&1
    fi
    cp -f "$stage/inputs.md5" "$cell/inputs.md5"
    {
      printf 'stem=%s\narm=%s\npot=%s\n' "$stem" "$arm" "$pot"
      printf 'base=%s\n' "${base[*]}"
      printf 'override=%s\n' "${extra[*]:-none}"
      printf 'worness=%s\n' "${worness[*]:-unset}"
      printf 'SFS_DEDUPE=unset\nSFS_WALL_PAIR_FILTER=unset\n'
    } > "$cell/env.txt"
    set +e
    ( cd "$stage" && "$APT" exec --bind /data:/data "$SIF" env POT_NAME="$pot" \
        SFS_AXIS_FILE="$stage/Dataset/Axes/${stem}_Axis.xyz" \
        SFS_STATUS_FILE="$cell/status_raw.tsv" \
        SFS_DUMP_STAGE="$dump" SFS_DUMP_PIECES="$stem" \
        "${worness[@]}" "${base[@]}" "${extra[@]}" "$MESH_BIN" ) > "$cell/mesh.log" 2>&1
    rc=$?
    set -e
    if [ "$rc" -ne 0 ]; then
      printf '%s\t%s\tFAILED\t%s\tmesh rc=%s\n' "$stem" "$arm" "$rc" "$rc" >> "$STATUS"
      tail -40 "$cell/mesh.log"
      exit "$rc"
    fi
    grep -aq 'PAPER-234] classify: face0' "$cell/mesh.log" || { echo "missing classify line: $cell/mesh.log"; exit 4; }
    test -s "$dump/$stem/r2_clusters_premerge.json" || { echo "missing r2 JSON: $stem $arm"; exit 5; }
    test -s "$dump/$stem/r3_after_merge.json" || { echo "missing r3 JSON: $stem $arm"; exit 6; }
    for k in 0 1; do
      src=""
      for ext in ply xyz; do
        f=$stage/Temp/Data/$pot/${stem}_Surface_$k.$ext
        if [ -f "$f" ]; then src=$f; break; fi
      done
      if [ -n "$src" ]; then cp -f "$src" "$cell/${stem}.S$k"; fi
    done
    test -s "$cell/${stem}.S0" || { echo "missing mandatory S0 wall: $stem $arm"; exit 7; }
    wall_note="classify+dumps+walls"
    if [ ! -s "$cell/${stem}.S1" ]; then wall_note="classify+dumps+S1-absent"; fi
    printf '%s\t%s\tok\t%s\t%s\n' "$stem" "$arm" "$rc" "$wall_note" >> "$STATUS"
    echo "[PART-B] $stem $arm rc=$rc"
  done
done
test "$(awk 'NR>1{n++} END{print n+0}' "$STATUS")" -eq $(( ${#STEMS[@]} * ${#ARMS[@]} ))
echo "[PART-B] complete: ${#STEMS[@]}*${#ARMS[@]} runs"
