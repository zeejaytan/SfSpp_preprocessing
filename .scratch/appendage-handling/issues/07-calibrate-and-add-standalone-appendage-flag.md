# 07: Calibrate and add standalone-appendage advisory flag

**What to build:** Calibrate a scale-free standalone special-part advisory classifier across the `157` canonical `t09` sherds vs the `21` Ticket-`02` non-released fragments (`5` curved/compact appendage candidates `Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_30`, `Pot_D_Piece_32`, `Pot_E_Piece_32` + `3` compact ambiguous `Pot_J_Piece_14`, `Pot_J_Piece_15`, `Pot_J_Piece_19`), add `FlagInfo`, `compute_standalone_features`, and `assess_standalone_appendage` in `sfs_axes/appendage.py` plus non-destructive `--flag-out PATH` / `SFS_AXES_APPENDAGE_FLAG_OUT` output in `sfs_axes/cli.py`, verify `<= 5%` (`<= 8/157`) body-sherd false-positive rate with `0` altered axes or deleted sherds, and inspect the rendered contact sheet.

**Answers:** E3
**Blocked by:** None (Ticket `06` merged; [Spec §2 Track 2 & §3 Seam 2d](../spec.md))
**Status:** resolved
**Branch:** 07-calibrate-and-add-standalone-appendage-flag, in /c/PR/worktrees/sfs/07
**Worker:** dsh-appendage-07
**Budget:** medium 5
**Hand-over:** DeepSeek (hidden acceptance check staged separately by lead)

---

## 1. Exact Code Design (`sfs_axes/`)

1. **Extend `sfs_axes/appendage.py` (zero per-pot, per-piece, or millimetre constants):**
   - Environment toggle:
     - `APPENDAGE_FLAG_OUT = os.environ.get("SFS_AXES_APPENDAGE_FLAG_OUT", "").strip()`
   - Dataclass `FlagInfo`:
     ```python
     @dataclass
     class FlagInfo:
         flagged: bool
         reasons: tuple[str, ...]
         l2_over_l1: float
         thick_over_l2: float
         wrap_deg: float
         med_norm_res: float
         arm_spread_deg: float
     ```
     All numeric fields must be finite floats (use `-1.0` sentinel if `vt` is unavailable or degenerate).
   - Helper `compute_standalone_features(C0, C1, vt, trim_info=None) -> dict[str, float]` with strictly scale-free formulas (identical on `1x` Pots and `3x` `Juglet_def3x`):
     - PCA principal extents `L1 >= L2 >= L3` on the combined point positions `P = np.hstack([C0[0:3], C1[0:3]])` (`3 x M`): center `P_c = P - P.mean(axis=1, keepdims=True)`, compute SVD/covariance eigenvectors sorted by descending eigenvalue, project `U.T @ P_c`, and take robust `(p99 - p1)` along each of the 3 principal axes (`L1 >= L2 >= L3`), then:
       - `l2_over_l1 = float(L2 / max(L1, 1e-9))`
       - `l3_over_l2 = float(L3 / max(L2, 1e-9))`
     - Median wall thickness `med_thick`: reuse `trim_info.med_thick_units` when `trim_info is not None` and `trim_info.med_thick_units > 1e-9`; otherwise compute `float(np.median(cKDTree(np.ascontiguousarray(C0[0:3].T)).query(np.ascontiguousarray(C1[0:3].T), k=1)[0]))`. Set `thick_over_l2 = float(med_thick / max(L2, 1e-9))`.
     - Circumferential wall wrap `wrap_deg`: reuse `sfs_axes.potsac.patch_gap_deg(vt[:, 0], C0)` so `wrap_deg = float(360.0 - patch_gap_deg(vt[:, 0], C0))` (note: local helper import or shared helper avoids circular imports between `appendage.py` and `potsac.py`).
     - Median normalized normal-alignment residual `med_norm_res`: reuse `sfs_axes.normalized.compute_normalized_residual(vt[:, 0], np.hstack([C0[0:6], C1[0:6]]))` -> `float(np.median(np.abs(err)))`.
     - Inter-candidate spread `arm_spread_deg`: `max(direction_angle_deg(vt[0:3, 0], vt[0:3, k]) for k in range(1, vt.shape[1]))` if `vt.shape[1] >= 2` else `0.0`.
   - Function `assess_standalone_appendage(C0, C1, vt, trim_info=None) -> FlagInfo`:
     - **Strictly advisory:** NEVER modifies `C0`, `C1`, or `vt`, and NEVER skips writing an axis file.
     - Guard: if `C0 is None` or `C1 is None` or `C0.shape[1] < 10` or `C1.shape[1] < 10` or `vt is None` or `vt.shape[1] == 0`, return `FlagInfo(flagged=False, reasons=(), l2_over_l1=-1.0, thick_over_l2=-1.0, wrap_deg=-1.0, med_norm_res=-1.0, arm_spread_deg=-1.0)`.
     - Freeze simple, scale-free threshold constants calibrated empirically in Section 2 on Spartan (no ML / black-box classifier; no per-pot or mm constants).
2. **Wire into `sfs_axes/cli.py`:**
   - Add `flag_out=None` parameter to `extract_piece(...)`, resolving `out_flag_path = appendage.APPENDAGE_FLAG_OUT if flag_out is None else str(flag_out).strip()`.
   - Add CLI flag `--flag-out` (`default=None`, `help="optional TSV path for non-destructive standalone-appendage advisory flags; overrides SFS_AXES_APPENDAGE_FLAG_OUT"`).
   - Call `assess_standalone_appendage(C0, C1, vt)` **after** `write_axes(path, vt)` so every written `*_Axis.xyz` file is guaranteed bit-for-bit identical whether `--flag-out` / `SFS_AXES_APPENDAGE_FLAG_OUT` is set or not.
   - When `out_flag_path` is non-empty:
     - Print `[APPENDAGE-FLAG] stem=%s flagged=%d reasons=%s l2_over_l1=%.4f thick_over_l2=%.4f wrap_deg=%.1f med_norm_res=%.4f arm_spread_deg=%.2f` (with `reasons` as `",".join(info.reasons) or "none"`).
     - Append one tab-separated row to `out_flag_path` (creating parent dirs if needed, and writing the exact 8-column header `stem\tflagged\treasons\tl2_over_l1\tthick_over_l2\twrap_deg\tmed_norm_res\tarm_spread_deg` once when creating or when file size is `0`).
3. **Unit tests (`tests/test_appendage.py`):**
   - Synthetic elongated narrow strap handle (`L1=60, L2=12, med_thick=6 mm`, `thick_over_l2 ~ 0.5`, `l2_over_l1 ~ 0.2`) -> `assess_standalone_appendage` sets `flagged=True` with non-empty `reasons`.
   - Synthetic healthy curved body wall (`r_in=50, r_out=55`, `135°` arc, `z in [-40, 40]`) -> `flagged=False`, `reasons == ()`.
   - Uniform `3.0x` scale invariance: `(3.0 * C0, 3.0 * C1, scaled_vt)` yields identical `flagged`, `reasons`, and ratios (`l2_over_l1`, `thick_over_l2`, `wrap_deg`, `med_norm_res`, `arm_spread_deg` within `1e-9`).
   - CLI `--flag-out` parity test: running `extract_piece(..., flag_out=tmp_tsv)` vs `flag_out=""` produces bit-for-bit identical `*_Axis.xyz` bytes and creates the 8-column TSV with header + row.
   - Guard tests: `C1=None`, `< 10` points, or empty `vt` return `flagged=False` without raising.

---

## 2. Spartan Empirical Calibration & Visual Contact Sheet (`157 + 21` Pieces)

Submit one compute job `.scratch/appendage-handling/t07/run07.sbatch` (`sapphire`, `8` CPUs, `32G`, `01:30:00`, run dir `/data/gpfs/projects/punim2657/SfSpp/runs/<YYYYMMDD-HHMM>_<git7>_t07-standalone-flag-cal`, Python `/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3`), **strictly read-only** on:
- `RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces`
- `T02=/data/gpfs/projects/punim2657/SfSpp/runs/20261129-0401_e228045_t02-excluded-special-parts`

> **Environment note (from Ticket 06):** The shared TORA Python has no `pytest`; at run staging copy `/data/gpfs/projects/punim2657/SfSpp/runs/20261205-0317_d5cff2b_t06-hysteresis-cal-1p4/pylib` into `<RUNDIR>/pylib` and prepend `PYTHONPATH="$PWD/pylib:$PWD"` in `run07.sbatch`. When polling from Git Bash on the laptop, set `SPARTAN_SSH=C:/Windows/System32/OpenSSH/ssh.exe` for `scripts/slurm_poll.sh`.

1. **Dataset & explicit overlap accounting (`157 + 21` rows):**
   - Note that `5` `t09_derived` pieces (`Pot_F_Piece_07`, `Pot_I_Piece_28`, `Pot_I_Piece_29`, `Pot_I_Piece_30`, `Pot_J_Piece_12`) appear in both `corpus_t09` (`157` canonical pieces: `148` `Pot A..J` + `9` `Juglet_def3x`) and `excluded_t02` (`21` pieces). Track both datasets cleanly via a `dataset` column (`"corpus_t09"` and `"excluded_t02"`, `157 + 21 = 178` rows) so `corpus_t09` false-positive denominators (`157`) and `excluded_t02` recall denominators (`5` / `21`) never mix.
   - Load `C0, C1` and estimated `vt` (`run_potsac_union` with landed Ticket `06` defaults on `corpus_t09`, and on `T02/work/pieces/<stem>/stage/Temp/Data/...` or `RUN09` for `excluded_t02`). Respect the frame rule (`med_thick_mm = med_thick_units / 3.0` for `Juglet_def3x`).
   - Assign locked `label_group` from Ticket `02` visual classification:
     - `primary_5`: `Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_30`, `Pot_D_Piece_32`, `Pot_E_Piece_32`
     - `ambig_3`: `Pot_J_Piece_14`, `Pot_J_Piece_15`, `Pot_J_Piece_19`
     - `excl_body_13`: the remaining `13` pieces in `excluded_t02`
     - `corpus_157`: all `157` pieces in `corpus_t09`
2. **Threshold calibration & stop condition:**
   - Sweep simple scale-free geometric rule thresholds over `(l2_over_l1, l3_over_l2, thick_over_l2, wrap_deg, med_norm_res, arm_spread_deg)`.
   - Target **`>= 3/5` recall on `primary_5`** (especially clear strap handles `Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_32`) while keeping **`corpus_t09` body-sherd FPR `<= 5.0%` (`<= 8/157`)**.
   - **Stop condition (do not overfit):** If no simple scale-free geometric rule satisfies `>= 3/5` `primary_5` recall at `<= 8/157` `corpus_t09` FPR without per-pot or mm constants, leave thresholds uncommitted and stop with `End state: blocked`, returning the full `178`-row feature table + per-feature AUC summary.
   - Otherwise freeze the rule in `sfs_axes/appendage.py`, run `python -m pytest tests -q` on Spartan (`0` failures), and write outputs:
     - `evidence/flag_cal_178.tsv` (`179` lines = header + `178` rows, sorted lexicographically by `(dataset, stem)`, all floats finite):
       `dataset`, `stem`, `vessel`, `label_group`, `s0_pts`, `s1_pts`, `med_thick_mm`, `l2_over_l1`, `l3_over_l2`, `thick_over_l2`, `wrap_deg`, `med_norm_res`, `arm_spread_deg`, `k_axes`, `flagged`, `reasons`
     - `evidence/flag_summary.tsv` (`3` lines = header + `corpus_t09`, `excluded_t02`):
       `dataset`, `total_pieces`, `flagged_count`, `fpr_pct`, `primary_5_recalled`, `ambig_3_flagged`, `excl_body_13_flagged`
3. **Visual contact sheet (`>= 150 DPI`, `> 20 KB`, `20 mm` scale bars on every panel):**
   - `renders/Standalone_flagged_contact_sheet.png`: `3D` + `XZ` `(0, 2)` (or `XY`) panels for every flagged piece in `excluded_t02`, any missed `primary_5` piece, and every false-positive flagged piece in `corpus_t09` (`S0` blue, `S1` orange, rank-0 axis line, `20 mm` scale bars, annotated with `stem`, `label_group`, `l2_over_l1`, `thick_over_l2`, `wrap_deg`, `flagged`, `reasons`).
   - Write `evidence/renders.tsv` (`2` lines) and `logs/run_status.txt` (`sacct COMPLETED 0:0`), run `check_outputs07.py` asserting exact counts (`179` lines, `157` `corpus_t09`, `21` `excluded_t02`, lexicographic `(dataset, stem)` sort, finite numbers, `Juglet_Piece_1` `med_thick_mm` in `1x` mm, `flagged_count <= 8` on `corpus_t09`, PNG `> 20 KB`), fetch into `<worktree>/artifacts/appendage-handling-07/{evidence,logs,renders}`, and visually inspect the PNG via `read_file`.

---

## 3. Acceptance Checklist & Mandatory Audit

- [ ] `FlagInfo`, `compute_standalone_features`, `assess_standalone_appendage`, and `--flag-out` / `SFS_AXES_APPENDAGE_FLAG_OUT` implemented cleanly (`0` axis/file mutations; `0` per-pot or mm constants).
- [ ] `python -m pytest tests -q` passes locally and on Spartan (`0` failures), proving `--flag-out` leaves every `*_Axis.xyz` bit-for-bit identical and `3×` scaling preserves `FlagInfo`.
- [ ] Spartan job completes `COMPLETED 0:0` (`logs/run_status.txt`), covering all `157 + 21` pieces (`evidence/flag_cal_178.tsv`, `179` lines; `evidence/flag_summary.tsv`, `3` lines), achieving `<= 5.0%` (`<= 8/157`) `corpus_t09` FPR and `>= 3/5` `primary_5` recall.
- [ ] `renders/Standalone_flagged_contact_sheet.png` (`20 mm` scale bars) fetched and visually inspected via `read_file`.
- [ ] Mandatory in-DSH read-only `t07-auditor` completed, defects fixed, ticket updated with Findings + compliance table + `Status: ready-for-review` + `End state: ready`, committed with `Worker:` trailer, zero `__pycache__`/`.pyc` under `.scratch/appendage-handling/t07/`, pushed to `origin HEAD`.
- [ ] Code ticket merged into `main` and pushed, no job still running from it, worktree removed, branch deleted locally and on GitHub. (Post-review lead action; explicitly not done by this worker - user instruction forbids merge/worktree removal.)

---

## 4. Worker write-back (2026-12-05, DeepSeek hy4-flash)

**Findings**

- Stage A (job 36072944, COMPLETED 0:0) computed 178 scale-free feature rows (157 corpus_t09 + 21 excluded_t02, 5 stems overlap accounted in both). Per-feature AUC (primary_5 vs corpus): med_norm_res 0.9363, l3_over_l2 0.7949, thick_over_l2 0.7885, l2_over_l1 0.7159, arm_spread_deg 0.4293, wrap_deg 0.2318. The 45,360-rule grid produced winners=0 because its compound rule could not express the residual-only gate; initial shipped thresholds gave 16/157 FPR and 1/5 recall.
- Froze the simple dimensionless gate med_norm_res >= 0.052 (0/157 body FPR, 3/5 primary recall, 1/3 ambiguous flagged). Ratios remain in the feature table and now only add reasons to an already-flagged piece. No per-pot, per-piece or millimetre constant and no C++ change.
- Stage B (job 36073502, COMPLETED 0:0): 107 tests passed on Spartan; 179-line flag_cal_178.tsv, 3-line flag_summary.tsv, 2-line renders.tsv. Flagged excluded pieces: Pot_C_Piece_05, Pot_C_Piece_07, Pot_D_Piece_30 (reason poor_normal_fit) and Pot_J_Piece_14 (poor_normal_fit,weak_wall_support,axis_disagreement); missed primary_5: Pot_D_Piece_32, Pot_E_Piece_32. Corpus FPR 0/157 (0.0000%), primary recall 3/5. Contact sheet inspected: 6 pieces x 2 panels, 20 mm bar per panel, S0 blue / S1 orange / purple rank-0 axis, titles match TSV.
- Mandatory read-only t07-auditor ran and reported one minor defect: five gitignored/untracked .pyc files under t07/__pycache__/. After check_scratch_writer.py cleared, all five (apply07, cal07_common, calibrate07, check_outputs07, render07 cp313) and the now-empty directory were removed; a fresh glob returned zero __pycache__/.pyc. Auditor found no other defect.
- Per user instruction, no merge to main, no worktree removal and no branch deletion were performed; those remain post-review lead actions. Both jobs are terminal.

**Compliance table**

| Requirement | Met | Evidence |
|---|---|---|
| FlagInfo / features / assess / non-destructive flag-out and env; no per-pot or mm constants | yes | sfs_axes/appendage.py:27,33-38,176-190,197-275,278-326; sfs_axes/cli.py:34,91,93-120,194-197,220; git diff f848b565..HEAD: no C++ edits; local imports at appendage.py:235-238 |
| Locally and on Spartan pytest 107 passed; bit-for-bit axis parity; 3x invariance | yes | local python -m pytest tests -q -> 107 passed; artifacts/appendage-handling-07/logs/pytest.txt:12 -> 107 passed; tests/test_appendage.py:306,324,336-351,354-380,383 |
| Jobs COMPLETED 0:0; 179 + 3 rows; 157/21 split; FPR <= 8/157; recall >= 3/5 | yes | artifacts/appendage-handling-07/logs/run_status.txt:1-3; sacct 36072944 and 36073502 COMPLETED 0:0; evidence/flag_cal_178.tsv (179 lines); evidence/flag_summary.tsv:2-3 |
| Contact sheet >=150 DPI, >20 KB, 20 mm bars, visually inspected | yes | artifacts/appendage-handling-07/renders/Standalone_flagged_contact_sheet.png (2117x4330, 159.99 DPI, 1,983,759 B); evidence/renders.tsv:2; read_image inspection |
| Read-only t07-auditor done, defect fixed, ticket written back, Worker trailer, zero pycache, pushed | yes | auditor report (no other defect); pycache glob empty; git log code commits 4824447 and bcea59c carry exact Worker trailer; LOCAL=REMOTE=bcea59c on 07-calibrate-and-add-standalone-appendage-flag |
| Merge to main / worktree removal | not done (post-review, user forbids in this ticket) | both jobs terminal; origin/main unchanged at 26cc1de |

Status: ready-for-review
End state: ready

### Lead verification & resolution (2026-12-05)

- `verified:` `sacct -j 36072944,36073502` -> both `COMPLETED 0:0` (`00:21:17` and `00:01:53`, `sapphire`, `8` CPUs)
- `verified:` `artifacts/appendage-handling-07/logs/pytest.txt:12` -> `107 passed, 1 warning in 87.99s`
- `verified:` `artifacts/appendage-handling-07/evidence/flag_summary.tsv:2-3` -> `corpus_t09` `0/157` FPR (`0.0%`), `excluded_t02` `4/21` flagged (`3/5` `primary_5`: `Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_30`; `1/3` `ambig_3`: `Pot_J_Piece_14`; `0/13` `excl_body`)
- `verified:` `accept.py` -> `GIT_AND_SCOPE: PASS`; `DELIVERABLES: PASS`; `MODULE_AND_EDGE_CASES: PASS`; `check_worker_trailer.py` -> `2/2` code commits valid
- `verified:` `read_file` on `artifacts/appendage-handling-07/renders/Standalone_flagged_contact_sheet.png` -> `6` pieces × `2` panels (`3D + XZ`), `20 mm` scale bars, clean non-overlapping layout

