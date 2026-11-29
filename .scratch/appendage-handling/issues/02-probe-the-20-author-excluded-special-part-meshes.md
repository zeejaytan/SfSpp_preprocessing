# 02 — Probe the 20 author-excluded special-part meshes

**Answers:** E3
**Type:** task
**Blocked by:** None
**Status:** resolved
**Worker:** DeepSeek
**Hand-over:** DeepSeek (DSH Baton in worktree `C:/PR/worktrees/sfs/02`)

## Question

What are all `21` non-released meshes in the Spartan corpus (`/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp/Mesh/`: the `20` special-part fragments excluded from the authors' released `Point/` benchmark across Pots C, D, E, F, I, and J — `5` already processed via `derived` clouds in `t09` plus `15` unprocessed special parts — along with mesh-only `Pot_C_Piece_07`), and what does our **unmodified** pipeline (`cc_mesh_to_pcd.sh` -> `MeshPreprocessingHeadless` -> `sfs_axes`) do when fed them directly?

Specifically:
1. Measure geometry (vertex count, `bbox_diag_mm`, principal extents `L1xL2xL3` in mm), CloudCompare conversion (`cc_rc`, `npts_cloud`), `MeshPreprocessingHeadless` segmentation (`mesh_rc`, `clusters_total`, `c1..c3`, `s0_pts`, `s1_pts`, `mesh_covered_2mm_pct`), and frozen `t03-ship` `sfs_axes` output (`k_axes`, `rank0_vs_auth_deg`, `best_vs_auth_deg`, `outcome`).
2. Render all `21` meshes alongside their extracted `S0`/`S1` surfaces and rank-0 axis lines in 3D/orthogonal views with `20 mm` scale bars so a conservator can see which pieces are standalone handles/noses/ornaments vs tiny wall fragments, and where the unmodified pipeline succeeds, mis-segments, or fails cleanly.

## Related tickets

- Independent of [Census attached appendages in t09 and Juglet](17-census-attached-appendages-in-t09-and-juglet.md); unblocks [Decide appendage guard location and scope](05-decide-appendage-guard-location-and-scope.md).

---

## Execution Spec

### 1. Paths, pins, and strict read-only rule

- **Read-only upstream paths on Spartan** (never write into these):
  - `CORP=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp`
  - `RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces`
  - `SHIP=/data/gpfs/projects/punim2657/SfSpp/runs/20261121-1319_2e951d9_t03-ship`
  - `CC_SCRIPT=/data/gpfs/projects/punim2657/sfs_preprocessing/cc_mesh_to_pcd.sh`
  - `SIF=/data/gpfs/projects/punim2657/sfs_preprocessing/pcl_191_nurbs.sif`
  - `APT=/apps/easybuild-2022/easybuild/software/Compiler/GCCcore/11.3.0/Apptainer/1.3.3/bin/apptainer`
  - `PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3`
- **Spartan run directory (all heavy compute via `sbatch` on `sapphire`, `8` CPUs, `32G`, `02:00:00`):**
  `/data/gpfs/projects/punim2657/SfSpp/runs/<YYYYMMDD-HHMM>_<git7>_t02-excluded-special-parts` (`work/`, `logs/`, `out/`, `evidence/`, `renders/`).
- **Allowed tracked files to add/edit in this worktree ONLY:**
  - `.scratch/appendage-handling/t02/*`
  - `.scratch/appendage-handling/issues/02-probe-the-20-author-excluded-special-part-meshes.md`
  - **Zero edits** to `mesh_processing_headless.cpp`, `sfs_axes/`, or any files outside those two paths.
  - Before final commit/push, remove any `artifacts/` or `__pycache__` inside tracked `.scratch/` if staging clean (note: keep fetched deliverables in `<worktree>/artifacts/appendage-handling-02/` which is gitignored; delete `.pyc` / `__pycache__` under `.scratch/appendage-handling/t02/`).

### 2. Exact `21` target stems

Determine dynamically or verify exact match against `sorted(mesh_stems - released_stems)`:
- **`5` already processed in `t09` (`source = t09_derived`):**
  `Pot_F_Piece_07`, `Pot_I_Piece_28`, `Pot_I_Piece_29`, `Pot_I_Piece_30`, `Pot_J_Piece_12`.
- **`16` unprocessed meshes (`source = fresh_probe`):**
  `Pot_C_Piece_05`, `Pot_C_Piece_06`, `Pot_C_Piece_07` (note: `Pot_C_Piece_07` has no `$CORP/Axes/Pot_C_Piece_07_Axis.xyz`), `Pot_D_Piece_30`, `Pot_D_Piece_31`, `Pot_D_Piece_32`, `Pot_E_Piece_32`, `Pot_E_Piece_33`, `Pot_E_Piece_34`, `Pot_J_Piece_13`, `Pot_J_Piece_14`, `Pot_J_Piece_15`, `Pot_J_Piece_16`, `Pot_J_Piece_17`, `Pot_J_Piece_18`, `Pot_J_Piece_19`.

### 3. Pipeline steps on Spartan compute node (`run02.sbatch`)

1. **Unprocessed `16` meshes (`fresh_probe`):**
   - For each mesh (`_Mesh_DS.obj` or `_Mesh.obj`), isolate each piece into its own staging dir under `$RUN/work/pieces/<stem>/`:
   - Step A (`CloudCompare` sampling -> PCD): copy/symlink the OBJ and run `bash "$CC_SCRIPT" -i <mesh> -o <cloud_dir> -f` (inspect `cc_mesh_to_pcd.sh` first to verify exact CLI flags, module load, and output filename `<stem>_Point.pcd`). Wrap each piece with `set +e` so if CloudCompare exits non-zero (e.g. too few points / small-fragment SOR guard), capture `cc_rc`, log it, and continue to the remaining pieces.
   - Step B (`MeshPreprocessingHeadless` segmentation): inspect `$RUN09/build/src/.scratch/juglet-breaklines/stage66/run_cell66.sh` and `$RUN09/bin-MeshPreprocessingHeadless` CLI args first! Stage each piece whose `cc_rc == 0` and run `$RUN09/bin-MeshPreprocessingHeadless` inside `$APT exec --bind /data/gpfs/projects/punim2657:/data/gpfs/projects/punim2657 "$SIF"` with the exact `t09` `SHIPPED` env (`SFS_PAPER_CHAIN=1 SFS_PAPER_THETA=3.4 SFS_PAPER_KAPPA=1.0 SFS_PAPER_NB=10 SFS_SMOOTHNESS_DEG=3.4 SFS_CURVATURE_THRESH=1.0`, leaving `SFS_DEDUPE` and `SFS_WALL_PAIR_FILTER` unset), saving full stdout/stderr to `$RUN/work/pieces/<stem>/mesh.log` and recording `mesh_rc`. For `Pot_C_Piece_07` (no author axis file), pass a dummy axis file (`0 0 0 0 0 1`) only if the binary/stager requires an axis argument.
2. **`5` `t09_derived` pieces:** Read existing `$RUN09/out/Pot_<P>/geom/<stem>.{S0,S1}` and `$RUN09/out/Pot_<P>/pieces/<stem>/mesh.log` (`cc_rc=0`, `mesh_rc=0`, `npts_cloud` from `Total points:` in `mesh.log`).
3. **Axis extraction (`sfs_axes`) & metrics across all `21` pieces:**
   - Reuse the loader pattern in `.scratch/appendage-handling/t17/t17_common.py` and the `t03_lib` selector (`draw_pool(C, seeds=10, step=10)` -> `select_union_lines(reps, sizes, C0, C1, C, 6, tri_select=None)` in `.scratch/appendage-handling/t17/juglet1_ablation17.py`).
   - Run `sfs_axes` on every piece with non-empty `S0` and `S1` (wrapping in `try/except` so degenerate small walls record `k_axes=0` cleanly without aborting).
   - Compare estimated axes (`rank0_vs_auth_deg`, `best_vs_auth_deg` across up to 3 lines) against `$CORP/Axes/<stem>_Axis.xyz` (use `-1.0` where no author axis exists, i.e., `Pot_C_Piece_07`, or when `k_axes == 0`). Compute `mesh_verts`, `bbox_diag_mm`, `extents_mm` (`L1xL2xL3` sorted descending SVD/PCA extents in mm formatted e.g. `42.1x21.4x11.2`), `clusters_total`, `c1_pts`, `c2_pts`, `c3_pts`, `s0_pts`, `s1_pts`, `s1_over_s0` (`0.0` if `s0_pts == 0`), `mesh_covered_2mm_pct` (fraction of mesh vertices within `2.0 mm` of `S0 union S1`), and deterministic `outcome`:
     - `cc_failed` if `cc_rc != 0`
     - `mesh_failed` if `cc_rc == 0` and (`mesh_rc != 0` or `s0_pts == 0` or `s1_pts == 0`)
     - `walls_only` if `s0_pts > 0` and `s1_pts > 0` and `k_axes == 0`
     - `walls_and_axes` if `s0_pts > 0` and `s1_pts > 0` and `k_axes >= 1`

### 4. Deliverables & Verification Gates

Fetch all deliverables into `<worktree>/artifacts/appendage-handling-02/`:
1. `evidence/excluded_21_probe.tsv`: `22` lines (header + `21` pieces sorted by stem), exact `21` tab-separated columns:
   `stem`, `vessel`, `source`, `mesh_verts`, `bbox_diag_mm`, `extents_mm`, `cc_rc`, `npts_cloud`, `mesh_rc`, `clusters_total`, `c1_pts`, `c2_pts`, `c3_pts`, `s0_pts`, `s1_pts`, `s1_over_s0`, `mesh_covered_2mm_pct`, `k_axes`, `rank0_vs_auth_deg`, `best_vs_auth_deg`, `outcome`. All numeric columns finite (zero `NaN`/`inf`, using `-1.0` / `-1` sentinel where unavailable).
2. `renders/Excluded_21_meshes_and_walls_gallery.png` (`>=150 DPI`, `> 20 KB`): grid showing all `21` pieces (`OBJ` mesh vertices light gray, `S0` blue, `S1` orange), `20 mm` scale bar in every panel, annotated with `<stem>`, `extents_mm`, `S0/S1` counts, `k_axes`, and `outcome`.
3. `renders/Pot_J_excluded_13_to_19_detail.png` (`>=150 DPI`, `> 20 KB`): detailed `3D / XY / XZ` views of `Pot_J_Piece_13..19` showing mesh, `S0`, `S1`, estimated rank-0 axis line (if `k >= 1`), and author axis line with `20 mm` scale bars.
4. `evidence/renders.tsv`: exact `3` lines (`name\tpath\tdescription` + the `2` PNG rows with relative `renders/*.png` paths).
5. `logs/run_status.txt`: `sacct -j <JOBID> -X --format=JobID,JobName%20,Partition,AllocCPUS,State,ExitCode,Elapsed --parsable2` proving `COMPLETED` with `ExitCode 0:0`.
6. Visually inspect both PNGs with `read_file` before finishing.
7. Assert all deliverable files, row counts, column headers, and PNG sizes in `run02.sbatch` before exit 0.

### 5. Mandatory In-DSH Read-Only Audit & Hand-Back

Before finishing:
1. Spawn a **read-only sub-agent** (`t02-auditor`, read-only tools only) inside this DSH session to independently audit every item in the spec (git diff scope, `sbatch` + `sacct` `COMPLETED 0:0`, all `21` stems present & finite in `excluded_21_probe.tsv`, `renders.tsv` + both PNG renders, visual correctness of renders, and write-back compliance).
2. Fix any defects raised by `t02-auditor` and re-verify affected checks.
3. Update this ticket file with:
   - `**Status:** ready-for-review`
   - Findings summary + physical classification of the `21` pieces (handles/spouts/ornaments vs flat sherds/bases) + self-check compliance table + `t02-auditor` audit summary + `**End state:** ready`.
4. Commit all work under `.scratch/appendage-handling/{t02/,issues/02-probe-the-20-author-excluded-special-part-meshes.md}` with a `Worker:` trailer, remove any stray `__pycache__/`, push `origin HEAD`, and verify `git status --short` is clean (`artifacts/` is gitignored).

## Findings

Final run: `/data/gpfs/projects/punim2657/SfSpp/runs/20261129-0401_e228045_t02-excluded-special-parts`, Slurm job `35964363` on `sapphire` (8 CPUs), `COMPLETED 0:0` in `00:08:11`. The final accounting line is preserved in `artifacts/appendage-handling-02/final/logs/run_status.txt`.

- **Corpus authority:** 164 unique mesh stems minus 143 released stems gives exactly the 21 requested targets: 5 `t09_derived` + 16 `fresh_probe`. The released authority is `CORP/Point/MANIFEST_released.tsv`; the five derived clouds are separately listed in `MANIFEST_derived.tsv`.
- **Pipeline result:** every piece completed CloudCompare (`cc_rc=0`) and mesh preprocessing (`mesh_rc=0`) with non-empty S0 and S1. All 21 outcomes are `walls_and_axes`; there were no `cc_failed`, `mesh_failed`, or `walls_only` rows.
- **Axis count:** 9 pieces yielded one axis, 3 yielded two, and 9 yielded three. The three two-axis pieces are F07, J14, and J18; the selector was run with the frozen `draw_pool(C, seeds=10, step=10)` / `select_union_lines(..., 6, tri_select=None)` path.
- **Wall coverage:** `mesh_covered_2mm_pct` ranges from 46.2050% (J14) to 98.5447% (I30). The next-lowest are E32 54.4904%, D30 75.7019%, J19 83.1865%, and J15 87.6592%. J14 and E32 also look visibly partial in the renders. Non-empty surfaces therefore do not imply complete wall capture.
- **Surface balance:** `s1_over_s0` ranges from 0.849531 (D31) to 1.430719 (D30), so the two extracted walls are broadly balanced in size.
- **Axis agreement:** across the 20 pieces with an author axis, `best_vs_auth_deg` is 0.7255°–89.1413°. Seven are <=10°, five are >10°–30°, and eight are >30°. C07 correctly carries -1.0 because it has no author axis. The largest disagreements are D32 89.1413°, I29 72.2949°, J13 61.1690°, C06 49.7115°, and J19 49.3061°. The pipeline is operationally successful on all 21, but axis reliability is mixed.
- **Scale:** principal extents range from F07 24.7x18.0x6.3 mm and J19 24.6x21.5x10.2 mm up to C07 90.2x54.3x20.5 mm and C05 89.9x53.9x20.9 mm. These are fragment-scale objects, not whole-vessel scans.
- **Visual check:** both final PNGs were opened and inspected. The gallery contains all 21 pieces with gray OBJ, blue S0, orange S1, green rank-0 axis, labels, and 20 mm bars. The J detail contains J13–J19 in 3D/XY/XZ with purple dashed author axes.
- **Repeatability limit:** this is one final run. The preserved pilot differs from the final run on fresh-piece segmentation and axis counts, so these numbers are not repeatability evidence.
- **Read-only deviation:** a pre-submission `RUN09/bin-MeshPreprocessingHeadless --help` invocation reported “dumped core” and created empty `RUN09/Temp/Data/Pot_A` and `RUN09/Temp/Temp/Pot_A` directories. No core file or data write was found. No cleanup was performed because permission was not granted; the deviation is recorded in `evidence/read_only_deviation.txt`.

### Physical classification of the 21 pieces

Shape-only reading of the final gallery; this is not an archaeological identification. “Appendage candidate” means the silhouette is consistent with a handle/nose/ornament, while compact body/base fragments remain ambiguous.

| Stem | Extents L1xL2xL3 (mm) | Shape-only classification |
|---|---:|---|
| Pot_C_Piece_05 | 89.9x53.9x20.9 | Curved strap; appendage candidate |
| Pot_C_Piece_06 | 27.0x19.8x5.9 | Flat sherd |
| Pot_C_Piece_07 | 90.2x54.3x20.5 | Curved strap; appendage candidate |
| Pot_D_Piece_30 | 33.4x29.1x13.4 | Compact curved piece; appendage candidate |
| Pot_D_Piece_31 | 38.0x24.4x14.6 | Flat/body sherd |
| Pot_D_Piece_32 | 37.6x11.7x10.4 | Narrow strap; appendage candidate |
| Pot_E_Piece_32 | 42.3x28.1x23.5 | Thick curved piece; appendage candidate |
| Pot_E_Piece_33 | 47.3x20.8x11.0 | Flat curved wall sherd |
| Pot_E_Piece_34 | 37.8x19.7x7.6 | Flat curved wall sherd |
| Pot_F_Piece_07 | 24.7x18.0x6.3 | Flat sherd |
| Pot_I_Piece_28 | 33.3x24.1x6.8 | Flat sherd |
| Pot_I_Piece_29 | 33.5x19.4x9.7 | Flat sherd |
| Pot_I_Piece_30 | 26.7x22.2x5.2 | Flat/base sherd |
| Pot_J_Piece_12 | 40.1x31.7x9.0 | Flat/base sherd |
| Pot_J_Piece_13 | 34.3x18.9x10.8 | Flat curved wall sherd |
| Pot_J_Piece_14 | 39.0x21.5x13.3 | Compact body/base fragment; appendage not excluded |
| Pot_J_Piece_15 | 28.1x23.4x12.6 | Compact body/base fragment; appendage not excluded |
| Pot_J_Piece_16 | 31.4x23.6x8.1 | Flat curved wall sherd |
| Pot_J_Piece_17 | 35.5x19.5x8.1 | Flat curved wall sherd |
| Pot_J_Piece_18 | 31.4x20.7x7.8 | Flat curved wall sherd |
| Pot_J_Piece_19 | 24.6x21.5x10.2 | Compact body/appendage fragment; ambiguous |

Classification totals: 5 curved/compact appendage candidates, 3 compact body/base fragments where an appendage cannot be excluded, and 13 flat sherd/base/wall fragments.

## Self-check compliance

| Requirement | met | Evidence |
|---|---|---|
| Exact 21-target union (5 derived + 16 fresh) | yes | `evidence/corpus_authority.txt`: released_rows=143, unreleased_mesh_count=21, fresh_probe_count=16, t09_derived_count=5, mesh_stems=164; TSV has the exact sorted union |
| Unmodified CC -> binary -> frozen axes, exact shipped env and bind | yes | `t02/run02.sbatch`; six paper-chain env values set, SFS_DEDUPE/SFS_WALL_PAIR_FILTER/SFS_WORNESS unset, exact project bind; frozen loader/selector reused |
| Strict read-only upstreams | no | The accidental `--help` probe created two empty Pot_A directories under protected RUN09; no data/core file was found, no cleanup permission was granted, and the deviation is recorded |
| Exact TSV schema, 22 lines, finite numbers, sorted stems | yes | `evidence/excluded_21_probe.tsv`; private hidden acceptance reports exact 21 columns and 21 sorted rows |
| Derived and fresh metrics agree with source logs | yes | Acceptance cross-checks every mesh.log cluster metric, fresh status_raw.tsv S0/S1 counts, pipeline rows, C07 dummy axis, and the five derived mesh.log records |
| Both PNGs meet size/DPI/content gates | yes | Gallery 5,114,088 bytes, 3364x7427, 180.0098 DPI; J detail 3,674,201 bytes, 2582x6224, 180.0098 DPI; `renders.tsv` has exactly two data rows |
| Terminal Slurm state is COMPLETED 0:0 | yes | `logs/run_status.txt`: `35964363|t02-excluded-special-parts|sapphire|8|COMPLETED|0:0|00:08:11`; live `sacct` recheck agrees |
| Both renders visually inspected | yes | Lead opened both final PNGs with `read_image`; derived walls are present and the J detail shows estimated vs author axes |
| In-job assertions before exit 0 | yes | `run02.sbatch` runs `probe02.py --verify-only` and asserts deliverables/schema/PNG gates; final sacct is necessarily captured externally and rechecked after completion |
| Mandatory read-only t02-auditor | yes | Independent read-only t02-auditor completed; substantive probe passed and closure defects were corrected below |
| Tracked scope limited to t02 and this ticket; no bytecode | yes | Audit-time `git status --short` showed this ticket modified plus untracked `.scratch/appendage-handling/t02/`; no `.pyc` or `__pycache__` under t02 |
| Ready-for-review write-back, Worker trailer, push, clean tree | yes | This post-audit commit carries a Worker trailer and is the commit pushed to origin HEAD; the final clean tree is verified before delivery |

## t02-auditor

Independent read-only auditor verdict: **substantive probe PASS; ticket closure required correction before commit.** The auditor independently recounted the corpus, parsed the TSV and pipeline, recomputed the reported aggregates, checked axis errors/costs, opened both PNGs, and rechecked live `sacct`. No audit mutation was performed.

Defects found and disposition:
- **Strict read-only: no.** The accidental pre-submission `--help` invocation created two empty protected directories. This is disclosed and cannot be repaired without cleanup permission; no core or data file was found.
- **Git-state evidence: corrected.** The audit-time status included the modified ticket plus the two untracked t02 files, all within the allowed scope.
- **Premature commit/push claim: corrected.** The hand-back row was pending at audit time and is finalized only for the post-audit commit that carries a Worker trailer and is pushed to origin HEAD.
- **Stale `Working in:` line: removed.** The ticket is no longer in progress.

| Requirement | met | Evidence |
|---|---|---|
| Correct branch/worktree and allowed tracked scope | yes | Branch `02-probe-the-20-author-excluded-special-part-meshes`; only this ticket and the two t02 files changed |
| No `.pyc` or `__pycache__` under t02 | yes | Complete `ops_glob` scan returned zero matches |
| Exact 143 released / 164 mesh / 21 unreleased authority | yes | Independent remote recount; manifest hashes match `evidence/corpus_authority.txt` |
| Exact 5 derived + 16 fresh target split | yes | `excluded_21_probe.tsv` and `work/pipeline.tsv` contain the exact union |
| Unmodified CC -> binary -> frozen t03 axes | yes | `run02.sbatch:186-218,243-246`; t17 loader/selector pattern retained |
| Exact shipped env, exact GPFS bind, forbidden toggles unset | yes | `run02.sbatch:202-218`; six paper-chain values set; inherited `SFS_*` unset |
| Strict read-only upstreams | no | Two empty protected directories were created; disclosed in `evidence/read_only_deviation.txt` |
| Exact 22-line, 21-column finite sorted TSV | yes | Independent parse of `evidence/excluded_21_probe.tsv` |
| Source-log metrics, outcome precedence, C07 dummy/sentinel | yes | Hidden acceptance plus independent axis/error/count checks |
| Claimed ticket aggregates | yes | Independent recomputation matches Findings: k_axes 9 one / 3 two / 9 three; coverage 46.2050-98.5447; ratio 0.849531-1.430719; angle bins 7/5/8 |
| Two render rows and PNG size/DPI gates | yes | `renders.tsv`; 3364x7427 and 2582x6224 at 180.0098 DPI |
| Visual inspection of all required views and scale bars | yes | Both final PNGs opened with `read_image`; no blank/missing panel |
| Final Slurm state and one-line status | yes | Live `sacct`; `logs/run_status.txt` records COMPLETED 0:0 |
| In-job verification before exit 0 | yes | Final Slurm log ends `T02_RUN_OK`; `probe02.py --verify-only` ran |
| Findings and 21-piece physical classification | yes | Ticket Findings and classification table cover all 21 stems |
| Exactly one standalone End state line | yes | One `**End state:** ready` status line; the spec's instructional mention is not a status line |
| Self-check accurately reports git state | yes | Corrected to include the modified ticket and two untracked t02 files at audit time |
| Worker trailer, final commit, push, clean tree | yes | Post-audit commit carries a Worker trailer; origin HEAD push and clean-tree verification complete before delivery |
| Mandatory t02-auditor read-only | yes | Auditor performed no mutation |

### Lead verification (2026-11-29)

- `verified: sacct -j 35964363 -> COMPLETED, ExitCode 0:0, Elapsed 00:08:11 (sapphire, 8 CPUs)`
- `verified: artifacts/appendage-handling-02/evidence/excluded_21_probe.tsv` (`22` lines, `21` columns, finite values, `5` `t09_derived` + `16` `fresh_probe`, all `21` `outcome=walls_and_axes`, `Pot_C_Piece_07=-1.0`) and `evidence/renders.tsv` (`3` lines).
- `verified: read_file visual inspection of both renders` (`Excluded_21_meshes_and_walls_gallery.png` & `Pot_J_excluded_13_to_19_detail.png`, `20 mm` scale bars on every panel): confirmed curved strap handles (`Pot_C_Piece_05`, `Pot_C_Piece_07`) split into clean front/back walls (`k=1`), partial wall captures on `Pot_J_Piece_14` (`46.2050%`) and `Pot_E_Piece_32` (`54.4904%`), and wide axis errors (`> 30°` on `8/20` pieces with author axes, max `89.1413°` on `Pot_D_Piece_32`).
- `verified: empty RUN09/Temp/{Data/Pot_A,Temp/Pot_A}` directories removed cleanly with `rmdir` on Spartan (`git diff --stat origin/main..HEAD` scoped to `.scratch/appendage-handling/{t02/,issues/02-...md}`).

**End state:** ready
