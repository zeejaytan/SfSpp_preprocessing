# 06: Implement `sfs_axes` appendage trim and calibrate `2.5×` vs `3.0×` across `157` pieces

**What to build:** Add a scale-free outer-wall appendage trim module (`sfs_axes/appendage.py`), wire it into `run_potsac_union` (`sfs_axes/potsac.py`) and the CLI (`sfs_axes/cli.py`, with opt-out `--no-appendage-trim` / `SFS_AXES_APPENDAGE_TRIM=0` restoring pre-change axes byte-for-byte), verify unit & scale invariance locally (`pytest`), and calibrate `max_thick_mult` (`3.0×` vs `2.5×`) across all `157` canonical `t09` pieces (`148` `Pot A..J` + `9` `Juglet_def3x`) on Spartan with visual `20 mm` renders of every trimmed sherd.

**Answers:** E3
**Blocked by:** None (can start immediately; [Spec §2 Track 1 & §3 Seams 1–2](../spec.md))
**Status:** in-progress
**Working in:** DSH Baton worktrees (dsh-opencode-go/hy4-flash-free) (2026-11-30)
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
