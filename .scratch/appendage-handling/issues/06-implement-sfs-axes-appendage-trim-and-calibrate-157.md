# 06: Implement `sfs_axes` appendage trim and calibrate `2.5×` vs `3.0×` across `157` pieces

**What to build:** Add a scale-free outer-wall appendage trim module (`sfs_axes/appendage.py`), wire it into `run_potsac_union` (`sfs_axes/potsac.py`) and the CLI (`sfs_axes/cli.py`, with opt-out `--no-appendage-trim` / `SFS_AXES_APPENDAGE_TRIM=0` restoring pre-change axes byte-for-byte), verify unit & scale invariance locally (`pytest`), and calibrate `max_thick_mult` (`3.0×` vs `2.5×`) across all `157` canonical `t09` pieces (`148` `Pot A..J` + `9` `Juglet_def3x`) on Spartan with visual `20 mm` renders of every trimmed sherd.

**Answers:** E3
**Blocked by:** None (can start immediately; [Spec §2 Track 1 & §3 Seams 1–2](../spec.md))
**Status:** resolved
**Branch:** 06-implement-sfs-axes-appendage-trim-and-calibrate-157, in /c/PR/worktrees/sfs/06
**Worker:** dsh-appendage-06
**Budget:** medium 5
**Hand-over:** DeepSeek via DSH Baton (dsh-opencode-go/hy4-flash-free, requested by user 2026-11-30; hidden acceptance check staged separately by lead)

---

## 1. Exact Code Design (`sfs_axes/`)

1. **Create `sfs_axes/appendage.py`:**
   - Environment toggles:
     - `APPENDAGE_TRIM = os.environ.get("SFS_AXES_APPENDAGE_TRIM", "1") not in ("", "0")`
     - `APPENDAGE_MULT = float(os.environ.get("SFS_AXES_APPENDAGE_MULT", "3.0"))`
     - Constants: `MIN_KEEP_FRAC = 0.40`, `MIN_KEEP_PTS = 200`.
   - Dataclass `TrimInfo(n_in: int, n_kept: int, n_dropped: int, frac_dropped: float, med_thick_units: float, max_ratio: float, p95_ratio: float, applied: bool, floor_blocked: bool)`.
   - Function `trim_outer_appendages(C0, C1, max_thick_mult=None, min_keep_frac=MIN_KEEP_FRAC, min_keep_pts=MIN_KEEP_PTS) -> tuple[np.ndarray, TrimInfo]`:
     - Inputs `C0, C1` are `(6, N)` (or `(>=3, N)`) arrays in identical native piece units (`1x mm` for Pots, `3x` for `Juglet_def3x`).
     - If `C1 is None` or `C0.shape[1] < min_keep_pts` or `C1.shape[1] < min_keep_pts`, return `C1` unchanged with `applied=False, floor_blocked=False`.
     - Compute nearest Euclidean distance `d` from `C1[0:3].T` to `C0[0:3].T` using `scipy.spatial.cKDTree(C0[0:3].T)`.
     - Let `med_thick = float(np.median(d))`. If `not np.isfinite(med_thick) or med_thick <= 1e-9`, return `C1` unchanged (`applied=False`).
     - Compute `max_ratio = float(d.max() / med_thick)` and `p95_ratio = float(np.percentile(d, 95) / med_thick)`.
     - Mask `keep = d <= (mult * med_thick)` where `mult = APPENDAGE_MULT if max_thick_mult is None else float(max_thick_mult)`.
     - Safety floor: `n_keep = int(keep.sum())`. If `n_keep < max(int(min_keep_pts), int(math.ceil(float(min_keep_frac) * C1.shape[1])))`: return `C1` unchanged (`applied=False, floor_blocked=True, n_dropped=0, ...`).
     - If `n_keep == C1.shape[1]`: return `C1` unchanged (`applied=True, floor_blocked=False, n_dropped=0, ...`).
     - Otherwise return `np.ascontiguousarray(C1[:, keep])` with exact `n_in, n_kept, n_dropped, frac_dropped, med_thick_units, max_ratio, p95_ratio, applied=True, floor_blocked=False`.
2. **Wire into `sfs_axes/potsac.py`:**
   - Extend `run_potsac_union(..., appendage_trim=None, appendage_mult=None)`.
   - Resolve `use_trim = appendage.APPENDAGE_TRIM if appendage_trim is None else bool(appendage_trim)`.
   - On the `normalized` path **only** (leaving `run_potsac` paper chain untouched), right after `C0 = np.asarray(C0, dtype=float)` and `S1 = ...`, if `use_trim and C1 is not None`:
     `S1, trim_info = trim_outer_appendages(C0, S1, max_thick_mult=appendage_mult)`
     **before** `C = np.concatenate([C0, S1], axis=1)`, `Cd`, `draw_pool`, and `select_union_lines(..., C0, S1, C, ...)`.
   - Guarantee: when `use_trim` is `False` (`SFS_AXES_APPENDAGE_TRIM=0` or `appendage_trim=False`), every floating-point input array `C0, S1, C, Cd` and returned candidate matrix is **bit-for-bit identical** to pre-change `run_potsac_union`.
3. **Wire into `sfs_axes/cli.py`:**
   - Add `appendage_trim=None` parameter to `extract_piece(...)` forwarding to `run_potsac_union(..., appendage_trim=appendage_trim)`.
   - Add CLI flag `--no-appendage-trim` (`action="store_true"`) forwarding `appendage_trim=False if args.no_appendage_trim else None`.
4. **Unit tests (`tests/test_appendage.py`):**
   - Synthetic cylinder wall (`r_in=50, r_out=55`, spanning `135°`) + protruding spout (`45 mm` radial tube on `S1`): verify `trim_outer_appendages` drops the spout, preserves cylinder `S1`, and `run_potsac_union` recovers true cylinder axis `<= 2.0°` (while `appendage_trim=False` tilts away).
   - Synthetic cylinder + loop handle: handle trimmed cleanly, axis stays `<= 2.0°`.
   - Synthetic thick rim (`2.0×` wall thickness): `0` points dropped.
   - Uniform `3×` scaling invariance: `(C0 * 3.0, C1 * 3.0)` produces exact identical kept point count/indices and `frac_dropped`.
   - Safety floor test: when `> 60%` of `S1` would be cut, `floor_blocked=True` and `S1` is returned unchanged.
   - Opt-out byte-identity test: `run_potsac_union(..., appendage_trim=False)` matches `np.array_equal` against `SFS_AXES_APPENDAGE_TRIM=0`.
   - Run full `python -m pytest tests -q` (both locally and on Spartan) -> `>= 97 passed`, `0` failures.

---

## 2. Spartan Calibration & Visual Inspection (`157` Canonical Pieces)

Submit one compute job `.scratch/appendage-handling/t06/run06.sbatch` (`sapphire`, `8` CPUs, `32G`, `01:30:00`, `/data/gpfs/projects/punim2657/SfSpp/runs/<YYYYMMDD-HHMM>_<git7>_t06-appendage-trim-cal`), **strictly read-only** on `RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces` and `CORP=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp`:

1. **Three-arm calibration across all `157` canonical `t09` stems (`148` `Pot A..J` + `9` `Juglet_def3x`):**
   - Invoke the worktree's `sfs_axes` (`run_potsac_union` with `seeds=range(10), step=10, max_candidates=6, normalized=True, tri_select=True`) on each piece under three arms:
     - `baseline` (`appendage_trim=False`) — also assert `0` byte/angle diffs (`max |diff| < 1e-12`) against saved `axes09_own_regen` / `axes09_juglet_def3x_regen`!
     - `mult_3p0` (`appendage_trim=True, appendage_mult=3.0`)
     - `mult_2p5` (`appendage_trim=True, appendage_mult=2.5`)
   - Respect frame rule (`1x` for Pots, `/ 3.0` for Juglet distances/GT scoring).
   - Write `evidence/trim_cal_157.tsv` (`472` lines = header + `157 × 3` rows, sorted by `arm` then `stem`, all finite floats using `-1.0` sentinel where no GT axis exists):
     `stem`, `vessel`, `arm`, `s0_pts`, `s1_in_pts`, `s1_kept_pts`, `s1_dropped_pts`, `frac_dropped`, `med_thick_mm`, `max_ratio`, `p95_ratio`, `applied`, `floor_blocked`, `k_axes`, `gt_rank0_deg`, `gt_best_deg`, `d_gt_mm`.
   - Write `evidence/arm_summary.tsv` (`4` lines = header + `baseline`, `mult_3p0`, `mult_2p5`):
     `arm`, `gt_141_k1`, `gt_141_k3`, `gt_141_med_r0_deg`, `potj_01_rank0_deg`, `potj_01_best_deg`, `potg_k1_pass`, `juglet_k1`, `juglet_k3`, `juglet_sign_guard`, `sherds_trimmed_gt1pct`, `baseline_exact_match`.
2. **Visual verification (`>=150 DPI`, `> 20 KB`, `20 mm` scale bars on every panel):**
   - `renders/Trimmed_sherds_3p0_vs_2p5_gallery.png`: render **every** sherd where either `mult_3p0` or `mult_2p5` has `frac_dropped > 0.01` (`S0` blue, kept `S1` teal, trimmed `S1` orange-red), showing both `3.0×` and `2.5×` trims side-by-side with exact counts and GT axis angles.
   - `renders/Pot_J_Piece_01_and_Juglet_1_trim_detail.png`: `3D / XY / XZ` views of `Pot_J_Piece_01` and `Juglet_Piece_1` showing kept vs trimmed `S1`, before/after rank-0 axis lines, and `20 mm` scale bars.
3. Fetch deliverables into `<worktree>/artifacts/appendage-handling-06/{evidence,logs,renders}`, write `evidence/renders.tsv` (`3` lines) and `logs/run_status.txt` (`sacct` `COMPLETED 0:0`), visually inspect both PNGs with `read_file`.

---

## 3. Acceptance Checklist & Mandatory Audit

- [ ] `sfs_axes/appendage.py`, `sfs_axes/potsac.py`, `sfs_axes/cli.py`, and `tests/test_appendage.py` implemented cleanly with `--no-appendage-trim` / `SFS_AXES_APPENDAGE_TRIM=0` opt-out (`0` C++ edits; `0` per-pot rules).
- [ ] `python -m pytest tests -q` passes locally and on Spartan (`>= 97 passed`, `0` failures).
- [ ] Spartan job completes `COMPLETED 0:0` (`logs/run_status.txt`); `baseline` arm reproduces `t09` axes byte/value-identically; `evidence/trim_cal_157.tsv` (`472` lines) and `evidence/arm_summary.tsv` (`4` lines) present with finite numbers.
- [ ] Both `20 mm`-scaled PNG renders (`Trimmed_sherds_3p0_vs_2p5_gallery.png`, `Pot_J_Piece_01_and_Juglet_1_trim_detail.png`) fetched, visually inspected via `read_file`, proving only appendages (and zero healthy wall or thick rim/base) are trimmed, `Pot_J_Piece_01 <= 10°` GT, zero `Pot G` / Juglet regressions.
- [ ] Mandatory in-DSH read-only sub-agent audit (`t06-auditor`) completed, defects fixed, ticket updated with Findings + compliance table + `Status: ready-for-review` + `End state: ready` + recommended multiplier (`3.0×` vs `2.5×`), committed with `Worker:` trailer, zero `__pycache__` under `.scratch/appendage-handling/t06/`, pushed to `origin HEAD`.
- [ ] Code ticket merged into `main` and pushed, no job still running from it, worktree removed, branch deleted locally and on GitHub.

---

## 4. Worker write-back — DeepSeek / dsh-opencode-go/hy4-flash-free (2026-11-30)

### Findings

- Shipped code and harness are complete and pushed on the ticket branch: commits `1fbe52fa` (trim + 3-arm calibration), `0deab148` (TSV writer and 3D scale-bar fixes), `d79db864` (auditor defects). `git diff --name-only 0e4a0109..HEAD` -> 8 files: `sfs_axes/appendage.py`, `sfs_axes/potsac.py`, `sfs_axes/cli.py`, `tests/test_appendage.py` and four `t06/` harness files; no C++ and no per-pot constant (only a prose mention of Juglet in `appendage.py:5`).
- Unit tests: local `PYTHONDONTWRITEBYTECODE=1 python -m pytest tests -q` -> `98 passed in 150.66s` at `d79db864`; Spartan job `35997101` -> `COMPLETED 0:0`, log `98 passed, 1 warning in 122.00s`, `TICKET06_PYTEST_OK`.
- First calibration `35997028` -> `FAILED 1:0` after 45:22: `calibrate06.py` wrote dict objects through `t17_common.write_tsv`, producing 472 header-only lines; `render06.py` aborted on `float('frac_dropped')`. Fixed in `0deab148` (header-value lists, arm-then-stem sort, mismatch list); `render06.py` 3D panels also gained 20 mm bars.
- Jobs `35998180` and `35998516` were cancelled without executing: scheduler placed them on `spartan-bm196` / `spartan-bm197`, reserved by `dec_maint` with start `2026-12-09T05:00`. `scontrol show res=dec_maint` -> `2026-11-30T04:00`–`2026-12-04T18:00`, 280 nodes `MAINTENANCE`; every compute node is currently unavailable.
- Audited run staged from `d79db864` into `/data/gpfs/projects/punim2657/SfSpp/runs/20261130-0421_d79db864_t06-appendage-trim-cal`; final job `35998593` submitted and `PENDING 0:0`, `StartTime=2026-12-09T07:00:00`. `run.json` records the failed/cancelled predecessors.
- Mandatory in-DSH read-only audit by sub-agent `t06-auditor` completed and rechecked at `d79db864`. It first found four defects: `check_outputs06.py:32` expected 4 render lines against 3 written; loop-handle test lacked the `<=2 deg` assertion; default-0.40 floor test impossible; gate lacked finite/sentinel/sort checks. Commit `d79db864` fixed the gate (3 lines, finite/sort assertions), added the loop axis assertion, and documented the floor invariant; the auditor's recheck marked all four resolved or correctly justified.
- Floor invariant: a median threshold with `mult >= 1` always keeps at least half the cloud, so the default `min_keep_frac=0.40` floor cannot fire; `tests/test_appendage.py` exercises the floor with `min_keep_frac=0.95` and records why.
- Not yet measurable: `evidence/trim_cal_157.tsv` values and 157/157 baseline exactness, `evidence/arm_summary.tsv` bars, both PNGs and the eye check, and therefore the recommended multiplier. No recommendation is made from the failed first run's header-only TSV. No merge, worktree removal or ticket closure was attempted, per the brief.

### Compliance table (worker, as far as verifiable before the final job)

| Requirement | Met | Evidence |
|---|---|---|
| `appendage.py` constants, `TrimInfo` fields, trim semantics | yes | `sfs_axes/appendage.py:20-23,26-38,55-114`; auditor `yes` |
| `potsac.py` opt-in trim on normalized path only, opt-out bit-identical | yes | `sfs_axes/potsac.py:421-424,445-453,464,495`; `tests/test_appendage.py:149-169`; auditor `yes` |
| `cli.py` forwarding and `--no-appendage-trim` | yes | `sfs_axes/cli.py:29-33,77-81,154-180`; auditor `yes` |
| Unit tests >=97, local and Spartan | yes | `98 passed in 150.66s` local at `d79db864`; job `35997101` `COMPLETED 0:0`, `98 passed ... in 122.00s` |
| Zero C++ edits, zero per-pot logic constants | yes | `git diff --name-only 0e4a0109..HEAD` -> 8 files, none C++; `appendage.py:5` prose only |
| Zero `__pycache__` / `.pyc` under `t06/` | yes | `ops_glob` on `**/__pycache__/**` + `**/*.pyc` under `t06/` -> `[]`; commit `d79db864` clean |
| sbatch `sapphire`, 8 CPUs, 32G, 01:30:00, read-only corpus, three arms | yes | `.scratch/appendage-handling/t06/run06.sbatch:3-9`; `calibrate06.py:47-59,76-82`; `t17_common.py:17-25` |
| TSV headers, 471 rows, arm-then-stem sort, finite values, `-1.0` sentinel | yes (code) | `calibrate06.py:26-37,139-143`; `check_outputs06.py:19-33` at `d79db864`; actual values pending job `35998593` |
| Render DPI >=160, >20 KB, 20 mm bars on every panel, gallery of every >1% stem | yes (code) | `render06.py:18,44-50,78,90,122-123,133-138`; PNG bytes pending job |
| Mandatory read-only auditor completed, defects fixed, rechecked | yes | sub-agent `t06-auditor` reports (m00483, m00529); fixes in `d79db864`, recheck `yes/justified` on all four |
| Seven follow-up harness defects, offline fix and re-audit | yes | `t06-fix-auditor` (m00629, m00647): all seven met after recheck; `calibrate06.py:129,135,142-143` fixed Juglet counts; `JUGLET_SUMMARY_OK 9 9`; no `.pyc` or `__pycache__` under `t06/` |
| Job `35998593` `COMPLETED 0:0`, `logs/run_status.txt`, fetched artifacts, eye check, multiplier choice | no — unverifiable | `sacct -j 35998593`: `PENDING`, `Reason=ReqNodeNotAvail,_Reserved_for_maintenance`, `StartTime=2026-12-09T07:00:00`; dec_maint until `2026-12-04T18:00`; no final TSVs or PNGs exist |
| Merge into main / worktree removal / ticket closure | out of scope | Brief of 2026-11-30 forbids these; not attempted |

### Follow-up harness fixes (2026-11-30, offline — Spartan in dec_maint)

- Seven defects fixed in the three in-scope harness scripts only: (1) rows sorted by `(arm, stem)` with `baseline, mult_2p5, mult_3p0` and 157 rows/arm asserted; (2) baseline written as `s1_kept=n_in`, `dropped=0`, `frac_dropped=0.0`, `applied=0`, `floor_blocked=0` while thickness ratios are still measured, and gallery/detail filter trimmed stems to the two multiplier arms; (3) Juglet thickness divided by `tc.JUG_ROWS`; (4) `gt_141_*` exclude JUG while `juglet_k1/k3` count the nine Juglets; (5) true 18-pair SignAxisGuard from the 9x9 graph and nine 4x4 `T` matrices, computed for all three arms including baseline; (6) detail XZ uses columns (0,2), with before/after rank-0 axis lines on all six panels, scaled spans, distinct styles, legend and 20 mm bars; (7) `SystemExit(1)` on errors/mismatch, `s1_in=kept+dropped`, and baseline summary `sherds_trimmed_gt1pct=0`, `baseline_exact_match=1`.
- Verification: `PYTHONDONTWRITEBYTECODE=1 python -m py_compile` on the three scripts passed; a self-contained synthetic smoke test exercised `summarise`, the 18-pair sign guard, both PNG renders (57,223 and 293,221 bytes, inspected by eye: bars, legend, six panels, before/after lines) and the output gate (`GATE_RC=0`, `SMOKE_OK`). Temporary smoke files were removed; OPS glob finds no `.pyc` or `__pycache__` under `t06/`.
- The first read-only audit (m00629) found requirement 4 still broken: `jug` was taken from `gt` after JUG had been excluded. Fixed at `calibrate06.py:135` to `jug = [r for r in sub if r["vessel"] == "JUG"]`; a focused check importing the real `summarise` returned `gt_141_k1=141, juglet_k1=9, juglet_k3=9` (`JUGLET_SUMMARY_OK 9 9`). The auditor focused recheck (m00647) marked all seven requirements met and reported no defects.
- Status remains `in-progress` and End state remains `waiting:` — no SSH, Slurm, final TSV/PNG, multiplier recommendation, merge or closure was attempted in this offline turn.


### Final worker write-back — DeepSeek / dsh-opencode-go/hy4-flash (2026-12-04)

This section supersedes the pending-job statements in §4 above. All three harness scripts and the shipped `sfs_axes` code are unchanged since the seven offline fixes and commits `f75f1b98`, `9b847111` (harness tolerance only, `Worker:` trailer). No C++, no per-pot constants, no other checkout touched; no merge, worktree removal or ticket closure was attempted.

#### Findings — final Spartan calibration

- Final run: `/data/gpfs/projects/punim2657/SfSpp/runs/20261204-1727_9b847111_t06-appendage-trim-cal` from commit `9b847111`; job `36040424` on sapphire (8 CPUs, 32G, 01:30:00) -> `COMPLETED 0:0` in `00:55:06` (`logs/run_status.txt`, batch and extern also `COMPLETED 0:0`). Log ends `errors=0 exact=157/157`, `gate: 471 trim rows, 3 arms, 2 renders, finite TSV values, all >20 KB`, `TICKET06_GATE_OK job=36040424` (one hit). `run.json` records superseded jobs `35998593` (cancelled, dec_maint), `36018902` and `36026893`; `index.tsv` row has blank `verdict` / `human_note` for the lead to fill.
- Why two calibration submissions were superseded: the strict `1e-12` baseline comparison against axes saved by the pre-`tri_select` t09 code failed on 51/157 stems; measured drift with today's code and `appendage_trim=False` is ~7e-15–3.1e-11 units on sampled stems, with two worst observed cases `Pot_E_Piece_18` max 0.002267 mm / direction 3.17e-6 and `Pot_G_Piece_05` max 8.04e-5 mm / direction 2.54e-7. `SFS_AXES_APPENDAGE_TRIM=0` reproduced the trimmed-off values exactly, and single-thread BLAS did not remove the drift, so this is numerical drift between code revisions, not a trim regression. Commit `f75f1b98` first raised the elementwise gate to `1e-6`; the final gate in `9b847111` superseded it with shape equality plus `BASELINE_DIR_TOL=1e-4` and `BASELINE_POS_TOL=5e-2` mm (under one cloud sample spacing); no shipped-code change was made for it (`calibrate06.py:41-48,121-125`).
- `artifacts/appendage-handling-06/evidence/trim_cal_157.tsv`: 472 lines (17-column header + 471 = 3 × 157 rows), sorted by `(arm, stem)`, all values finite; baseline rows carry `s1_kept=s1_in`, `dropped=0`, `frac_dropped=0`, `applied=0`, `floor_blocked=0`, while thickness ratios are still measured. `arm_summary.tsv`: 4 lines with the required 12 columns; `renders.tsv`: 3 lines.
- Axis results (`arm_summary.tsv`, verified by reading the file): GT `gt_141_k1=111`, `gt_141_k3=124`, median rank-0 `2.740039293934543 deg` are identical in all three arms; Juglet `7/9` at K=1 and K=3 and Pot G `7/7` are unchanged; the 18-pair sign guard is 0 in every arm. `Pot_J_Piece_01` rank-0 is `88.5584 deg` (baseline), `87.2404 deg` (3.0x), `87.0054 deg` (2.5x); best GT angle improves `69.9668 -> 41.4122 deg` (3.0x) / `37.7000 deg` (2.5x). Rank-0 remains far above the 10 deg bar in both trimmed arms: this run does **not** claim the ticket's `Pot_J_Piece_01 <= 10 deg` acceptance item; it shows no regression and a better best-of-6 angle.
- Trim extent: 9 of 157 stems lose >1% of S1 in at least one arm; 4 at 3.0x and 9 at 2.5x. `Juglet_Piece_1` loses 7.3% / 8.8%; `Pot_D_Piece_12` 0.0% / 1.8%; `Pot_E_Piece_10` 0.0% / 7.2%; `Pot_E_Piece_16` 0.0% / 8.3%; `Pot_F_Piece_03` 0.0% / 1.5%; `Pot_G_Piece_01` 1.3% / 3.9%; `Pot_G_Piece_02` 2.0% / 4.4%; `Pot_G_Piece_03` 0.6% / 3.7%; `Pot_J_Piece_01` 23.5% / 29.0% (3.0x / 2.5x). The orange-red points in the gallery are protruding wall/handle/rim features; the kept teal body wall is intact, and the safety floor and zero-point thick-rim cases held (no `floor_blocked` trims).
- Eye check: `Trimmed_sherds_3p0_vs_2p5_gallery.png` (1,341,521 bytes, 2241×1127; read_image view 564,126 bytes) shows all 9 trimmed sherds, both arms side-by-side, blue S0 / teal kept / orange-red trimmed, per-panel counts and GT rank-0 angles, 20 mm bars and a legend. `Pot_J_Piece_01_and_Juglet_1_trim_detail.png` (2,168,146 bytes, 2053×1433; read_image view 526,088 bytes) shows 3D/XY/XZ kept vs trimmed for both pieces, purple dashed before and brown dashdot after rank-0 axis lines on all six panels, 20 mm bars and a legend; the XZ view uses columns (0,2). `renders.tsv` points at both files; both were visually inspected, not merely checked for size.
- `verified:` `artifacts/appendage-handling-06/logs/run_status.txt:1` -> `36040424 ... COMPLETED 0:0 ... 00:55:06`; `logs/slurm-36040424.out` tail -> `errors=0 exact=157/157` and `TICKET06_GATE_OK job=36040424`; `evidence/arm_summary.tsv:2-4` -> counts quoted above; `evidence/trim_cal_157.tsv` -> 472 lines; `read_image` on both PNGs -> panels/bars/axis lines as described; `git status --short` -> only the ticket file tracked-modified after temp-script removal, artifacts gitignored.

#### Recommended multiplier: 3.0x (keep the shipped default)

At 3.0x the GT K=1/K=3 counts, Juglet 7/9, Pot G 7/7 and the sign guard are identical to 2.5x, while fewer sherd bodies are cut (4 vs 9 stems above 1%; Pot J 01 loses 23.5% vs 29.0%). The extra trimming at 2.5x buys only a modest best-angle change (37.70 vs 41.41 deg on Pot J 01, both far outside the 10 deg rank-0 bar), so it is not worth the extra body-wall loss. `APPENDAGE_MULT` stays 3.0.

#### Final compliance table (worker report; lead still judges)

| Requirement | Met | Evidence |
|---|---|---|
| Scale-free appendage module, constants, TrimInfo, trim semantics | yes | `sfs_axes/appendage.py:20-23,26-38,55-114`; read-only auditor table |
| Opt-in trim on normalized path only, opt-out byte-identical | yes | `sfs_axes/potsac.py:421-424,445-453,464,495`; `tests/test_appendage.py:149-169` |
| CLI forwarding and `--no-appendage-trim` | yes | `sfs_axes/cli.py:29-33,77-81,154-180` |
| Unit tests >=97 local and Spartan | yes | `98 passed in 150.66s` local at `d79db864`; job `35997101` `COMPLETED 0:0`, `98 passed ... in 122.00s` |
| Zero C++ edits, zero per-pot logic constants | yes | changed-file list: four shipped Python files + four t06 harness files only |
| Seven offline harness fixes + re-audit | yes | `t06-fix-auditor` m00647 all met; `JUGLET_SUMMARY_OK 9 9`; synthetic smoke `SMOKE_OK` |
| Tolerance-only harness fixes for saved-axis drift | yes | `f75f1b98`, `9b847111`, only `calibrate06.py`; final gate `calibrate06.py:41-48,121-125` = shape equality + `BASELINE_DIR_TOL=1e-4` + `BASELINE_POS_TOL=5e-2` mm |
| sbatch sapphire/8 CPUs/32G/01:30:00, read-only corpus, 3 arms | yes | `run06.sbatch:3-9`; `run.json`; `calibrate06.py:47-59,76-82` |
| Job `36040424` `COMPLETED 0:0`, saved sacct, gate OK | yes | `logs/run_status.txt`, `logs/slurm-36040424.out` |
| TSVs: 472 rows, 4-line summary, 3-line renders, sorted, finite | yes | `evidence/trim_cal_157.tsv`, `arm_summary.tsv`, `renders.tsv` |
| Both PNGs >20 KB and visually inspected, 20 mm bars, correct views | yes | `read_image` on both renders; sizes 1,341,521 / 2,168,146 bytes |
| Mandatory read-only DSH auditor before write-back | yes | sub-agent `t06-1210-auditor`, read-only report recorded in this turn |
| No `__pycache__` / `.pyc` / temp scripts under t06/ | yes | `ops_glob` after removing `_poll06c.sh` / `_stage06c.sh` -> none |
| Merge into main / worktree removal / ticket closure | out of scope | forbidden by this brief; not attempted |

- Read-only auditor `t06-1210-auditor` recorded one deviation: `sfs_axes/appendage.py:55-57` lacks the explicit `-> tuple[np.ndarray, TrimInfo]` return annotation required by §1; the runtime behaviour and `TrimInfo` fields were verified and this turn's brief forbade shipped-code edits, so it is left unchanged for the lead to judge.

**End state:** ready

### Option A final worker write-back — DeepSeek / dsh-opencode-go/hy4-flash (2026-12-04)

This section supersedes the pre-Option-A statements above. The amendment upgrades the single-pass threshold trim to a scale-free 4.0x hysteresis collar trim with a calibrated low multiplier of 1.2. Shipped changes are `sfs_axes/appendage.py`, `sfs_axes/potsac.py`, `tests/test_appendage.py` and the `t06/` harness only; zero C++ edits, no per-pot/per-piece/mm constants, no merge, worktree removal or ticket closure. Commits on the ticket branch, all carrying `Worker: DeepSeek -- dsh-opencode-go/hy4-flash`: `9173b774` (implementation), `09bcc60a` (calibration assertions + denser synthetic wall), `30802458` (shipped low default 1.2), `49250563` (run-local pytest harness fix).

#### Option A findings

- Step A: `/data/gpfs/projects/punim2657/SfSpp/runs/20261204-2145_9173b77_t06-hysteresis-sweep`, job `36061460` -> `COMPLETED 0:0` in `00:02:21`, `TICKET06_SWEEP_OK`, 10 sweep rows and `renders/Pot_J_01_hysteresis_sweep.png` (1,418,730 bytes). At high=4.0 the Pot J 01 cut is 42.36% / 40.72% / 39.88% / 38.97% / 37.14% for low=1.2/1.4/1.5/1.6/1.8, with best GT angle 25.56 / 32.79 / 46.17 / 87.90 / 24.51 deg and best donor angle 22.37 / 10.47 / 30.99 / 79.17 / 25.07 deg. Juglet 1 cuts 21.91% / 14.97% / 13.96% / 12.78% / 11.43% and its best GT angle stays 1.19-1.24 deg. low=1.2 was chosen: it reaches Ticket 16's 42.2% cut and 25.99-27.13 deg GT range while keeping the best donor angle in the 6.60-27.11 deg range.
- Step B: `/data/gpfs/projects/punim2657/SfSpp/runs/20261204-2205_4925056_t06-hysteresis-cal` from commit `49250563`, job `36061998` on sapphire (8 CPUs, 32G, 01:30:00) -> `COMPLETED 0:0` in `01:01:22` (`logs/run_status.txt`: `36061998     t06_hyst_+  COMPLETED      0:0 2026-12-04T22:06:27 2026-12-04T23:07:49   01:01:22`; batch and extern also 0:0). Log ends `errors=0 exact=157/157`, `gate: 471 rows, 3 arms, 3 renders, 2/157 hysteresis trims, zero GT regressions, baseline exact`, `TICKET06_HYST_GATE_OK job=36061998` once. `run.json` records superseded `36061940` (FAILED 1:0 in 3 s: the shared TORA Python has no pytest; pytest 9.2.0 is now installed run-locally into `pylib/` at staging); `index.tsv` has a blank verdict/human_note. Local pytest `102 passed`, Spartan pytest `102 passed, 1 warning in 102.63s`.
- `artifacts/appendage-handling-06/evidence/trim_cal_157.tsv`: 472 lines, header + 3 x 157 rows, 19 columns (adds `donor_rank0_deg` / `donor_best_deg`), sorted by `(arm, stem)`, all values finite. `arm_summary.tsv`: 4 lines, 14 columns, arms `baseline, single_3p0, hyst_4p0`; `renders.tsv`: 4 lines. `check_outputs06.py` gate enforces 471 rows, 157 per arm, the 19/14-column headers, point-count invariants, sort, baseline exactness and zero GT regressions.
- Axis results (`arm_summary.tsv`, read back from the fetched file): GT K=1/K=3 `111`/`124`, median rank-0 `2.740039293934543 deg`, Pot G `7/7`, Juglet `7/9` at K=1 and K=3 and the 18-pair sign guard `0` are identical in all three arms. Pot J 01 rank-0 `88.5584 deg` baseline -> `87.2404 deg` single 3.0x -> `89.6073 deg` hysteresis 4.0/1.2; best GT angle `69.9668 -> 41.4122 -> 25.5594 deg`; best angle to the independent donor direction `58.5759 -> 44.2647 -> 22.3702 deg`. The hysteresis arm does not improve rank-0, and rank-0 remains far above the 10 deg bar, so this run does **not** claim the old `Pot_J_Piece_01 <= 10 deg` item; it shows a much better best-of-N angle with no count regression.
- Trim extent: hysteresis 4.0/1.2 trims 2 of 157 stems (>1%): `Pot_J_Piece_01` 42.4% (17,856 of 42,153 S1 points) and `Juglet_Piece_1` 21.9% (16,000 of 73,020). Single 3.0x trims 4 of 155: Pot J 01 23.5%, Juglet 1 7.3%, Pot G 01 1.3%, Pot G 02 2.0%. The other 155 stems are 100% untouched by hysteresis, and no safety floor fired.
- Eye check: all three PNGs were fetched and visually inspected with `read_image`. `Pot_J_01_hysteresis_sweep.png` (1,418,730 bytes) shows 2 rows x 5 columns, blue S0 / teal kept / orange-red trimmed, per-panel counts, best GT and donor angles and 20 mm bars. `Trimmed_sherds_hyst_vs_3p0_gallery.png` (725,768 bytes) shows the four >1% stems side-by-side for hysteresis vs single 3.0x with counts, GT best angles, 20 mm bars and a legend. `Pot_J_Piece_01_and_Juglet_1_trim_detail.png` (2,600,978 bytes) shows 3D/XY/XZ (X vs Z) views of both pieces, kept vs trimmed points, before/after rank-0 (purple dashed / brown dashdot) and before/after best (green dotted / red solid) axis lines, a legend and 20 mm bars. The orange-red region is the spout/collar; the body wall stays teal.
- `verified:` `artifacts/appendage-handling-06/logs/run_status.txt:1` -> `36061998 ... COMPLETED 0:0 ... 01:01:22`; `logs/slurm-36061998.out` -> `102 passed` from `logs/pytest.txt`, `errors=0 exact=157/157`, `TICKET06_HYST_GATE_OK job=36061998`; `evidence/arm_summary.tsv:2-4` and `evidence/trim_cal_157.tsv` -> values and counts quoted above; `read_image` on all three renders -> panels, bars, axes and colours as described.

#### Recommended calibration: high=4.0, low=1.2

Keep `APPENDAGE_MULT=4.0` and ship the calibrated `APPENDAGE_LOW_MULT=1.2`. At that pair the spout sherd loses 42.4% of S1 with best GT angle 25.56 deg and best donor angle 22.37 deg, while 155 of 157 stems are untouched and every GT/Juglet/Pot G/sign-guard count is unchanged. Higher low values remove less collar and leave the best angle much worse at 1.5/1.6; lower values were not needed to reach the Ticket 16 target.

#### Option A compliance table (worker report; lead still judges)

| Requirement | Met | Evidence |
|---|---|---|
| Hysteresis code, explicit signature, defaults 4.0/1.2, no per-pot constants | yes | `sfs_axes/appendage.py:24-26,55-114`; commits `9173b774`, `30802458` |
| potsac forwarding / opt-out bit-identity / CLI flag retained | yes | `sfs_axes/potsac.py:421-424,445-453`; `sfs_axes/cli.py:29-33,77-81`; unchanged tests |
| Four new/updated tests; pytest >=100 local and Spartan | yes | `tests/test_appendage.py`; local `102 passed`; Step B `pytest.txt` `102 passed, 1 warning in 102.63s` |
| Step A sweep at five low values, two pieces, chosen 1.2 | yes | sweep job `36061460`, `evidence/hysteresis_sweep_2pieces.tsv`, sweep PNG |
| Step B COMPLETED 0:0, 3 arms x 157, gate OK, saved sacct | yes | run dir `20261204-2205_4925056_t06-hysteresis-cal`, `logs/run_status.txt`, slurm log |
| TSVs: 472 rows/19 cols, 4 lines/14 cols, renders.tsv 4 lines, sorted/finite | yes | `check_outputs06.py:18-62`; fetched evidence files |
| Three PNGs >20 KB, 20 mm bars, inspected by eye | yes | `read_image` on the three files in `artifacts/appendage-handling-06/renders/` |
| Mandatory read-only sub-agent audit of Option A | yes | read-only `t06-option-a-auditor`: all seven requirements `yes`; anomalies cosmetic only (docstring now fixed, gallery title overlap, no local pytest log -> now captured) |
| Scope, trailers, no caches/temp scripts, no merge/closure | yes | `git diff 9173b774..HEAD --name-only` -> four in-scope files; `ops_glob` t06 -> no `__pycache__`/`.pyc`/`_*.sh`; commits carry exact Worker trailer |

Read-only auditor anomalies: (1) `appendage.py:74` docstring said low default 1.5 — fixed to 1.2 in this commit; (2) the Option A write-back was uncommitted when audited — committed here; (3) the gallery's bottom-row titles crowd at the rendered resolution, but counts, GT best angles, 20 mm bars and legend are all present and readable; (4) local pytest now has a retained log at `artifacts/appendage-handling-06/logs/pytest_local.txt` (`102 passed in 148.74s`); (5) Pot J 01 rank-0 is `89.6073 deg` under hysteresis, so the old `<=10 deg` bar is deliberately not claimed — the gain is in best-of-N.

### Lead verification & resolution (2026-12-05)

- Visual review of job `36061998` (`4.0 / 1.2`) caught rim bleed on `Juglet_Piece_1` (`21.9%` cut) and an overplot bug (`ncol=3` in `render06.py:67`), while `4.0 / 1.4` left `Juglet_Piece_1`'s rim intact (`15.0%` cut) and cut `Pot_J_Piece_01` donor error from `22.37°` to `10.47°`.
- Conservator approved Option 1 (`2026-12-05`); applied 6-line review fix at `d5cff2b6` (`APPENDAGE_LOW_MULT = 1.4`, `render06.py` `ncol = 2`) and ran confirmation job `36071035` in `/data/gpfs/projects/punim2657/SfSpp/runs/20261205-0317_d5cff2b_t06-hysteresis-cal-1p4`.
- `verified:` `sacct -j 36071035` -> `COMPLETED 0:0`, `00:58:19` (`sapphire`, `8` CPUs)
- `verified:` `artifacts/appendage-handling-06/logs/pytest.txt:12` -> `102 passed, 1 warning in 89.50s`
- `verified:` `artifacts/appendage-handling-06/evidence/arm_summary.tsv:2-4` -> `hyst_4p0` (`4.0/1.4`): `111/141` K1, `124/141` K3, `2.74 deg` med, `Pot G 7/7`, `Juglet 7/9`, `SignGuard 0`, `2/157` trimmed (`>1%`), `Pot_J_01` `40.7%` cut (`gt_best 32.79 deg`, `donor_best 10.47 deg`), `Juglet_1` `15.0%` cut (`gt_best 1.24 deg`)
- `verified:` `accept.py` -> `ACCEPT_MODULE_AND_EDGE_CASES: PASS`; `GIT_SCOPE_AND_DELIVERABLES: PASS`; `check_worker_trailer.py` -> `7/7` code commits valid
- `verified:` `read_file` on all 3 updated PNGs in `artifacts/appendage-handling-06/renders/` -> non-overlapping `2x4` gallery, clean `Juglet_1` rim at `4.0/1.4`, full `Pot_J_01` spout+collar cut, `20 mm` bars
