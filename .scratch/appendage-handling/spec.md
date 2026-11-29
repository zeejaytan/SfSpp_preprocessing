# Spec: Appendage Guard & Standalone-Part Flag in `sfs_axes` (Option C)

**Answers:** E3
**Prior work searched:** GitHub `"Structure-from-Sherds"`, `"SfSpp_preprocessing"`, `"PotSAC"`, `"archaeological pottery fragment handle spout segmentation"`; project page https://sj-yoo.info/sfs/; arXiv 2502.13986 (`C:/PR/papers/text/sfspp-2502.13986v1.md`). Found: https://github.com/DominicoRyu/SfSpp_preprocessing (upstream region-growing + Appendix-A merge preprocessor), https://github.com/SeongJong-Yoo/structure-from-sherds-pp (SfS++ assembler; manually excludes `20` special-part fragments in the benchmark input), https://github.com/hjsg1010/pottery (DGCNN shard part classification), and https://github.com/lrncrd/PyPottery (2D pottery profile suite); no off-the-shelf scale-free outer-wall protrusion trimmer or standalone-handle flagger for SfS++ point clouds found.
**Decision source:** [Decide appendage guard location and scope](issues/05-decide-appendage-guard-location-and-scope.md) (Option C chosen by the conservator on 2026-11-30).

---

## 1. Evidence Base (Locked Facts — Do Not Re-Derive)

1. **`Pot_J_Piece_01`'s assembly collapse (`17/21 -> 6/21`) is caused by an intact exterior spout, not a scan hole (`E2` Tickets `14`/`16`, `E3` Tickets `01`/`04`):**
   - `Pot C 01` and `Pot J 01` carry interior-only (`Surface_0`) non-watertight scan gaps that corrupt `Bl0` edgeline scores (`SfSpp_preprocessing/AGENTS.md`), yet both sherds seat `4/4` or `5/5` seams when given upright turning axes.
   - On `Pot_J_Piece_01`, `MeshPreprocessingHeadless` (`growth_r2` at shipped `theta = 3.4°`, `0` merges in `r3`) bridged across the spout collar on the **exterior** wall (`Surface_1`), absorbing `15,837–17,795` spout points protruding up to **`48.4–48.5 mm`** from a **`5.9 mm`** body wall (`37.8%` protrusion by Ticket `04` median-thickness rule; `42.2%` off-author). That spout pulled `sfs_axes` `70°–89°` off true, broke `5/5` of `J01`'s seams (`> 25°` pair gate), and caused `6` downstream domino losses (`6/21`). Deleting only the spout points from `Surface_1` with unchanged mesh and unchanged `Breakline_0` recovered **`17/21` (`5/5` `J01` seams)** in `2/2` repeats (`Ticket 16`), beating the authors' `16/21` control.
2. **Scale-free thickness ratio separates attached appendages cleanly across all `157` corpus sherds (`Ticket 04` `factor_table_157.tsv`):**
   - Computing **`max_x = max(d(S1, S0)) / median(d(S1, S0))`** and **`p95_x = p95(d(S1, S0)) / median(d(S1, S0))`** in each sherd's own native units ranks the two attached appendages `#1` and `#2` out of `157`:
     - `#1 Pot_J_Piece_01` (spout, `med = 5.9 mm`): **`max_x = 9.20×`**, **`p95_x = 6.78×`** (`70.0°` GT error).
     - `#2 Juglet_Piece_1` (loop handle, `med = 2.0 mm`): **`max_x = 7.14×`**, **`p95_x = 4.13×`** (`1.25°` GT error, saved by `359°` neck symmetry).
     - `#3..5 Pot_G_Piece_01..03` (`med = 2.6–3.3 mm`): `max_x = 3.09×–3.85×`, `p95_x = 2.30×–2.43×` (thin-wall lip overhang; all `3` pass at `0.5°–2.1°`).
     - `#6..157` (remaining `152` sherds including thick rims/bases such as `Pot_I_Piece_13`, `Pot_E_Piece_07`, `Pot_D_Piece_03`): **`max_x <= 2.82×`**, `p95_x <= 2.67×`.
3. **Why we do NOT modify C++ `MeshPreprocessingHeadless` (`Ticket 04`):**
   - Dropping global `SFS_PAPER_THETA` to `2.5°` cleaned `Pot_J_Piece_01` (`0` protrusion pts), **but** flipped `Pot_J_Piece_03`'s `S0`/`S1` surface assignment and moved `8,358` flat-base points onto `S1`, whereas trimming `Surface_1` only inside `sfs_axes` leaves every breakline, mesh, and surface file untouched.
4. **All `21` non-released standalone fragments currently pass silently through preprocessing (`Ticket 02`):**
   - `21/21` non-released meshes (`16` fresh + `5` `t09_derived`, including `90 mm` curved strap handles `Pot_C_Piece_05` and `Pot_C_Piece_07`) finish CloudCompare and segmentation with `outcome=walls_and_axes` (`8/20` with author axes miss by `> 30°`, up to `89.1°` on `Pot_D_Piece_32`). Because standalone strap handles have `~1×` wall thickness everywhere (`S1` faces `S0` directly across the handle cross-section), Track 1 trimming alone cannot detect them — hence Track 2 adds a non-destructive advisory flag.

---

## 2. Design & Exact Code Architecture (Option C)

### Guardrails
- **Zero C++ edits:** `mesh_processing_headless.cpp`, `edgeline_extraction.cpp`, and all generated `.S0/.S1/.Bl0/.Bl1` files on disk stay untouched (appendages remain physically present on the segmented sherd for downstream visualization/assembly).
- **Zero per-pot, per-piece, or millimetre magic constants:** All length checks normalize against each piece's own `median(d(S1, S0))` or bounding extent.
- **Reversibility:** Both Track 1 and Track 2 are opt-out/configurable behind environment variables and CLI flags so disabling Track 1 reproduces pre-change `sfs_axes` output bit-for-bit.

### Track 1 — Scale-Free Outer-Wall Appendage Trim (`sfs_axes/appendage.py`)
Add new module `sfs_axes/appendage.py` providing:

- `trim_outer_appendages(C0, C1, max_thick_mult=3.0, min_keep_frac=0.40, min_keep_pts=200)`:
  1. Guards: if `C0` or `C1` has fewer than `min_keep_pts` columns, return `C1` unchanged (`applied=False`).
  2. Compute nearest Euclidean distance `d` from every `C1[0:3]` point to `C0[0:3]` using `scipy.spatial.cKDTree(C0[0:3].T)` (invariant to `1x mm` vs `3x` Juglet frame scaling).
  3. Let `med_thick = float(np.median(d))`. If `not np.isfinite(med_thick) or med_thick <= 1e-9`, return unchanged (`applied=False`).
  4. Keep mask `keep = d <= max_thick_mult * med_thick`.
  5. Safety floor against hollow/thin-collapse over-trimming: if `int(keep.sum()) < max(min_keep_pts, int(np.ceil(min_keep_frac * C1.shape[1])))`, return `C1` unchanged with `floor_blocked=True` (never starve a normal wall).
  6. Otherwise return `C1[:, keep]` and a `TrimInfo` dataclass (`n_in`, `n_kept`, `n_dropped`, `frac_dropped`, `med_thick_units`, `max_ratio`, `p95_ratio`, `applied`, `floor_blocked`).
- **Exact integration point (`sfs_axes/potsac.py` + `sfs_axes/cli.py`):**
  - Config toggle in `sfs_axes/appendage.py` / `potsac.py`: `APPENDAGE_TRIM = os.environ.get("SFS_AXES_APPENDAGE_TRIM", "1") not in ("", "0")` and multiplier override `SFS_AXES_APPENDAGE_MULT` (default `"3.0"`, calibrated against `2.5` in Ticket `06`).
  - CLI flags in `sfs_axes/cli.py`: `--no-appendage-trim` (passes `appendage_trim=False`) and `--flag-out PATH` (optional TSV path for Track 2 advisory flags).
  - Inside `run_potsac_union(...)` right after normalizing `C0`, `S1` (before building `C = np.concatenate([C0, S1], axis=1)` and before drawing `Cd`), if `normalized` and `appendage_trim`: replace `S1` with `S1_trimmed`. Wait — both `draw_pool` (`Cd`) and `select_union_lines` / `joint.py` (`C0, S1, C`) then automatically operate on `(C0, S1_trimmed)` consistently! `run_potsac` (paper-faithful MATLAB mirror) is untouched.

### Track 2 — Non-Destructive Standalone Special-Part Advisory Flag (`sfs_axes/appendage.py`)
Add `assess_standalone_appendage(C0, C1, vt, trim_info=None) -> FlagInfo`:
- **Never modifies axes or deletes any fragment.** Emits a structured `FlagInfo(flagged: bool, reasons: list[str], metrics: dict)` per piece:
  - Logged as `[APPENDAGE-FLAG] stem=... flagged=... reasons=...` when enabled.
  - Appended/written to `SFS_AXES_APPENDAGE_FLAG_OUT` / `--flag-out` as tab-separated `appendage_flags.tsv`.
- **Candidate scale-free geometric features to calibrate in Ticket `07`** across the `157` corpus sherds (`<= 5%` false-positive target) vs the `21` Ticket-`02` excluded fragments (`5` curved/compact appendage candidates `Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_30`, `Pot_D_Piece_32`, `Pot_E_Piece_32` + `3` ambiguous compact `J14, J15, J19`):
  - **Cross-sectional strap / handle geometry:** PCA eigenvalues `lambda1 >= lambda2 >= lambda3` of `C0 union C1` (`L2 / L1` elongation + thickness-to-width ratio `med_thick / L2`), separating thick narrow handles (`Pot_D_Piece_32` `37.6x11.7x10.4 mm`, `Pot_C_Piece_05`/`07` curved straps) from flatter/wider body walls.
  - **Weak rotational wall support / axis agreement:** azimuthal wrap angle `wrap_deg` of `C0` around rank-0 `vt`, normal-alignment residual spread across `C0` vs `C1`, and large pairwise disagreement between `normal` and `thickness` arms when `k > 1`.
  - Exact rule coefficients and threshold gates are pinned empirically on the `157 + 21` dataset inside Ticket `07` before enabling default flagging.

---

## 3. Testing Seams (For Conservator Sign-Off Before `/to-tickets`)

| Seam | What gets tested & where | Pass bar |
|---|---|---|
| **Seam 1: Unit & Scale Invariance** *(local `pytest`)* | New `tests/test_appendage.py` + existing `91` tests (`sfs_axes/`) | (a) Synthetic cylinder + protruding spout trimmed back to cylinder wall & recovers axis `<= 2°`; (b) synthetic thick rim (`2.0×`) loses `0%` points; (c) uniform `3×` coordinate scaling produces exact identical boolean mask; (d) `floor_blocked` prevents over-trim collapse; (e) `SFS_AXES_APPENDAGE_TRIM=0` matches pre-change `run_potsac_union` byte-for-byte. All tests pass (`>= 97 passed`). |
| **Seam 2: Visual & Offline `157 + 21` Calibration** *(Spartan compute node)* | `2.5×` vs `3.0×` sweep on all `157` `t09` pieces (`141` GT + `9` `def_3x` Juglet) + Track 2 sweep over `157 + 21` pieces | (a) **Render every piece where `> 1%` of `S1` is trimmed** (`Pot_J_Piece_01`, `Juglet_Piece_1`, `Pot_G_Piece_01..03`, any others) in 3D with `20 mm` scale bars showing kept (teal) vs trimmed (orange-red) points — visually zero healthy vessel wall removed; (b) `Pot_J_Piece_01` axis `<= 10°` GT; (c) `141` GT `K1/K3` >= baseline (`116/127`), `Pot G 7/7` at `K=1`, `def_3x` Juglet `SignAxisGuard = 0/18`; (d) Track 2 advisory flag false-positive rate `<= 5%` on `157` body sherds while surfacing `Pot_C_Piece_05/07` / strap candidates, verified on a rendered contact sheet. |
| **Seam 3: Full End-to-End Reassembly Gate** *(Spartan compute node)* | All `10` paper pots × `2` repeats + `def_3x` Juglet × `4` repeats on canonical `t09` own surfaces | **`Pot J >= 8/11` sherds, `>= 16/21` joins** without manual trimming (`5/5` `J01` seams); **zero regressions** on `Pot A..I` floors; `def_3x` Juglet `9/9 <= 0.50 mm`; plus posed 3D Pot J render showing `Pot_J_Piece_01` seated in place with its spout intact. |

---

## 4. Preview of Stage 4 Implementation Tickets (Created on `/to-tickets` After Seam Sign-Off)

1. **Ticket `06`:** Implement Track 1 (`sfs_axes/appendage.py`, `potsac.py`, `cli.py`, `tests/test_appendage.py`), calibrate `max_thick_mult` (`2.5×` vs `3.0×`) across all `157` `t09` pieces (`141` GT + `9` `def_3x` Juglet), verify Seam 1 & Seam 2a–c visually (`20 mm` scale-bar renders of all trimmed sherds).
2. **Ticket `07`:** Calibrate & add Track 2 standalone-appendage advisory flag across `157` corpus + `21` Ticket-`02` pieces (`<= 5%` body FPR), add `--flag-out` + unit tests, and verify rendered contact sheet of flagged pieces (Seam 2d).
3. **Ticket `08`:** Run the full `10`-pot (`2` repeats) + `def_3x` Juglet (`4` repeats) E2E validation gate on canonical `t09` own surfaces, inspect posed Pot J render with intact spout seated, confirm opt-out byte-identity, and close `E3` (`Pot J >= 16/21`, zero regressions).

---

## 5. Out of Scope & Stop Conditions

- Out of scope: C++ segmentation or breakline changes (`mesh_processing_headless.cpp`, `edgeline_extraction.cpp`), per-pot/per-piece exclusion tables, manual mesh trimming, CSC hollow-shell handle modelling.
- Stop and re-examine before merging if Track 1 trimming drops any of `Pot A..I` or `def_3x` Juglet below floor (`Pot G` thin-wall lip overhang in particular must hold `7/7 K=1` and `10/10` E2E), or if Track 2 cannot keep body-sherd false positives `<= 5%` without per-pot rules.
