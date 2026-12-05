# 08: Validate appendage guard E2E across all 10 pots and `def_3x` Juglet

**What to build:** Run the full end-to-end reassembly validation gate across all `10` paper pots (`Pot A..J`, `2` repeats each on canonical `t09` own surfaces and breaklines) plus `def_3x` Juglet (`4` repeats) using the landed `sfs_axes` appendage guard (`Tickets 06 + 07`), verify `--no-appendage-trim` reproduces `t09` axes `157/157` (`DIFFER 0`), inspect a posed 3D/orthogonal Pot J assembly render showing `Pot_J_Piece_01` seated with its `48.4 mm` spout intact, and prove `Pot J >= 8/11 sherds, >= 16/21 joins` (`5/5` `J01` seams) with zero regressions elsewhere.

**Answers:** E3
**Blocked by:** None (Tickets `06` and `07` merged; [Spec §3 Seam 3](../spec.md))
**Status:** in-progress
**Working in:** chat on Thinkbook16 (2026-12-05)
**Branch:** 08-validate-appendage-guard-e2e-ten-pots-and-juglet, in /c/PR/worktrees/sfs/08
**Worker:** dsh-appendage-08
**Budget:** large 8
**Hand-over:** DeepSeek (hidden acceptance check staged separately by lead)

---

## 1. Exact Read-Only Inputs, Templates & Layout (Spartan)

All scripts live under `.scratch/appendage-handling/t08/` in this worktree (`0` edits to `sfs_axes/`, C++ sources, or corpus/frozen runs).

- **Read-only upstream paths:**
  - `RUN09=/data/gpfs/projects/punim2657/SfSpp/runs/20261125-1340_a50f8cc_t09-own-surfaces` (canonical own surfaces & breaklines + saved `axes09_own_regen` & `axes09_juglet_def3x_regen`)
  - `CORP=/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp` (`CORPUS-UNCHANGED`: record MD5 tree before and after)
  - `JUG_GT=/data/gpfs/projects/punim2657/Dataset/Juglet_GT` (`Juglet_simple_graph.txt`, `Juglet_Piece_{1..9}_T.txt`)
  - Frozen Pot E2E templates: `/data/gpfs/projects/punim2657/SfSpp/runs/20261109-1426_ecd5bb8_t319-pot{A..J}`
  - Frozen Juglet E2E templates: `/data/gpfs/projects/punim2657/SfSpp/runs/20261120-1106_9e0fe6a_t05-juglet` and `/data/gpfs/projects/punim2657/SfSpp/runs/20261121-1319_2e951d9_t03-ship/work/submit_t03_jugsum.sbatch` (reusing `.scratch/surface-parity/t09/launch_e2e09.sh` launch pattern)
  - `PY=/data/gpfs/projects/punim2657/TORA/envs/tora/bin/python3`

> **Environment note (from Tickets 06 & 07):** The shared TORA Python has no `pytest`; at run staging copy `/data/gpfs/projects/punim2657/SfSpp/runs/20261205-0317_d5cff2b_t06-hysteresis-cal-1p4/pylib` into `<RUNDIR>/pylib` and export `PYTHONPATH="$PWD/pylib:$PWD"` in `extract08_app.sbatch`. When polling from Git Bash on the laptop, set `SPARTAN_SSH=C:/Windows/System32/OpenSSH/ssh.exe` for `scripts/slurm_poll.sh`.
- **Spartan run directories:**
  - Main validation run: `/data/gpfs/projects/punim2657/SfSpp/runs/<YYYYMMDD-HHMM>_<git7>_t08-appendage-e2e`
  - Child E2E runs: `*_t08-pot{A..J}` and `*_t08-juglet`, appended to `/data/gpfs/projects/punim2657/SfSpp/runs/index.tsv` with blank `verdict` and `human_note` columns.

---

## 2. Three-Stage Execution Plan

### Stage 1 — Axis Extraction & Byte-Identical Opt-Out Gate (`extract08_app.sbatch`, `sapphire`, `8` CPUs, `32G`, `01:30:00`)
1. Record `logs/corpus_md5_before.txt` over `CORP`.
2. Run `python -m pytest tests -q` on Spartan (`0` failures).
3. Extract axes across all `157` canonical `t09` pieces (`148` `Pot A..J` -> `out/axes08_app_own/`, `9` `Juglet_def3x` -> `out/axes08_app_juglet_def3x/`) using the landed `sfs_axes` defaults (`SFS_AXES_APPENDAGE_TRIM` ON, `seeds=range(10), step=10, max_candidates=6, normalized=True, tri_select=True`) with `--flag-out` / `SFS_AXES_APPENDAGE_FLAG_OUT` writing `evidence/appendage_flags_157.tsv` (`158` lines = header + `157` rows, `0` silent drops).
   - **Juglet frame & sign guards:** `Juglet_def3x` `.xyz` files stay in native `3x` tree units (NO `/ 3.0` on written files, NO `canonicalize()`); assert `Juglet_Piece_1 |pos| > 300`, `Juglet_Piece_7 dir_z < 0`, `is_base_fragment == ["Juglet_Piece_7"]`, and 18-pair `SignAxisGuard == 0/18` (`Juglet_simple_graph.txt` + `Juglet_Piece_{1..9}_T.txt`).
4. Extract the opt-out controls (`SFS_AXES_APPENDAGE_TRIM=0` into `out/axes08_optout_own/` & `out/axes08_optout_juglet_def3x/`, plus `--no-appendage-trim` CLI / `appendage_trim=False` into `out/axes08_optout_flag_own/` & `out/axes08_optout_flag_juglet_def3x/`), verify `cmp -s` bit-for-bit equality (`157/157 IDENT, DIFFER 0`) between `SFS_AXES_APPENDAGE_TRIM=0` and `appendage_trim=False`, verify `155/157` of `axes08_app_*` are bit-for-bit identical to `axes08_optout_*` (only `Pot_J_Piece_01` and `Juglet_Piece_1` exceed `4.0×`), and against `RUN09/out/axes09_*_regen` (which predates the tri-invariant refactor at `t03-ship` `2e951d9`, drifting up to `0.0023 mm` on two stems per Ticket `06`) verify Ticket `06`'s physical bound (`shape equal`, `max_dir_diff < 1e-4`, `max_pos_diff < 5e-2 mm`, `157/157 PASS`) in `evidence/optout_cmp.tsv` (`158` lines = header + `157` rows).

### Stage 2 — Full 10-Pot + `def_3x` Juglet E2E Assembly (`launch_e2e08.sh`)
Follow the `.scratch/surface-parity/t09/launch_e2e09.sh` pattern, re-aiming ONLY `AX_318` -> `out/axes08_app_own` (pots) and `OWN` -> `out/axes08_app_juglet_def3x` (Juglet), launched in two waves (`2A`: `Pot E G D J + def_3x Juglet + jugsum`; `2B`: `Pot A B C F H I`):
- `Pot A..J`: `4` arms per pot (`<P>_MOR1`, `<P>_MOR2`, `<P>_K3R1`, `<P>_K3R2` = `40` pot arms; `K3R1`/`K3R2` are the two repeats using `out/axes08_app_own`, `MOR1`/`MOR2` are the frozen MOR controls).
- `def_3x` Juglet: `4` repeats (`juglet_own_xy_r1..r4`) + `jugsum`.
- **Pass bars (report best-of-N with how many repeats reached it AND every individual repeat):**

| Vessel | Sherd floor | Join / edge floor | Extra gate |
|---|---:|---:|---|
| `Pot A` | `8/8` | `15/15` | Zero regression vs `t09` |
| `Pot B` | `9/9` | `15/15` | Zero regression vs `t09` |
| `Pot C` | `4/4` | `5/5` | Zero regression vs `t09` |
| `Pot D` | `23/28` | `55/69` | Zero regression vs `t09` |
| `Pot E` | `31/31` | `62/62` | Zero regression vs `t09` |
| `Pot F` | `5/5` | `7/7` | Zero regression vs `t09` |
| `Pot G` | `7/7` | `10/10` | Zero regression vs `t09` (`K=1` on all `7`) |
| `Pot H` | `11/11` | `17/17` | Zero regression vs `t09` |
| `Pot I` | `25/26` | `59/62` | Zero regression vs `t09` |
| **`Pot J`** | **`>= 8/11`** | **`>= 16/21`** | **`Pot_J_Piece_01` `5/5` GT seams seated without manual trimming** |
| **`def_3x` Juglet** | **`9/9`** | **`>= 10/18`** | **`4/4` `Juglet_Piece_7` edges, cluster max chamfer `<= 0.50 mm`** |

### Stage 3 — Reporting, Posed Visual Render & Gate (`report08.py`, `render_potj08.py`, `check08.py`)
Poll every submitted job ID (including child `t08-pot*`, `t08-juglet`, `jugsum`) to terminal `sacct` `COMPLETED 0:0`, verify `CORPUS-UNCHANGED` (`logs/corpus_md5_after.txt`), and fetch all deliverables into `<worktree>/artifacts/appendage-handling-08/`:
1. `evidence/pots_e2e.tsv` (`41` lines = header + `40` pot arms; `wall_secs` verified against each child run's `logs/panel.tsv`).
2. `evidence/potj_seams.tsv`: per-seam breakdown for `Pot_J_Piece_01`'s `5` GT edges across both `J_K3R1` and `J_K3R2` (edge pair, seated status, rotation error `deg`, translation error `mm`).
3. `evidence/juglet_e2e.tsv` (`5` lines = header + `4` repeats).
4. `evidence/comparison_vs_t09.tsv` (`12` lines = header + `Pot A..J` + `JUGLET`, showing `t09` best vs `t08` best, `reached_by`, and `floor_pass`).
5. `evidence/appendage_flags_157.tsv` (`158` lines, `0` silent drops).
6. `evidence/optout_cmp.tsv` (`158` lines, `157/157 IDENT, DIFFER 0` for `SFS_AXES_APPENDAGE_TRIM=0` vs `appendage_trim=False`, `155/157` untouched by active trim, and `157/157` within `max_dir_diff < 1e-4` & `max_pos_diff < 5e-2 mm` against `RUN09`).
7. `evidence/jobs.tsv` (every job ID, state `COMPLETED`, exit `0:0`) + `logs/run_status.txt` + `logs/corpus_md5_{before,after}.txt`.
8. `renders/Pot_J_E2E_seated_with_intact_spout.png` (`>= 180 DPI`, `> 50 KB`, `20 mm` scale bars on every panel) + `evidence/renders.tsv` (`2` lines, `scale_bar_mm = 20`):
   - `3D`, `XY`, and `XZ` `(0, 2)` views of the best assembled `Pot J` pose built from unmodified OBJ meshes (`CORP/Mesh/Pot_J_Piece_*_Mesh*.obj`) transformed by the assembler's output `*_T.txt`.
   - Highlight `Pot_J_Piece_01` seated in place with its `48.4 mm` exterior spout visibly intact, and annotate `X/11` sherds, `Y/21` joins, and `5/5` `J01` seams.
9. Run `check08.py` asserting all file shapes, `157/157` opt-out `DIFFER 0`, all `11` vessel floors, `5/5` `J01` seams, `CORPUS-UNCHANGED`, `COMPLETED 0:0` on every job, and PNG `> 50 KB`; visually inspect `Pot_J_E2E_seated_with_intact_spout.png` via `read_file`.

---

## 3. Acceptance Checklist & Mandatory Audit

- [ ] Opt-out `SFS_AXES_APPENDAGE_TRIM=0` vs `--no-appendage-trim` / `appendage_trim=False` matches `157/157` byte-for-byte (`DIFFER 0`), `155/157` match `axes08_app_*` byte-for-byte, and `157/157` match `RUN09` within Ticket `06` physical bounds (`evidence/optout_cmp.tsv`).
- [ ] All `20/20` `Pot A..J` repeats pass floors (`Pot J >= 8/11` sherds, `>= 16/21` joins, `5/5` `J01` seams, zero regressions vs `t09`, `CORPUS-UNCHANGED`); `def_3x` Juglet passes (`9/9 <= 0.50 mm`, `>= 10/18` edges, `4/4` Piece 7 edges, `0/18` `SignAxisGuard`).
- [ ] Advisory flag summary on canonical `157` pieces archived (`evidence/appendage_flags_157.tsv`, `158` lines) with `0` silent drops.
- [ ] `renders/Pot_J_E2E_seated_with_intact_spout.png` (`>= 180 DPI`, `> 50 KB`, `20 mm` scale bars across `3D / XY / XZ`) fetched and visually inspected via `read_file` showing `Pot_J_Piece_01` seated with spout intact.
- [ ] Every Spartan job `COMPLETED 0:0` (`logs/run_status.txt` & `evidence/jobs.tsv`), `check08.py` passes, mandatory in-DSH read-only `t08-auditor` passed, defects fixed, zero `__pycache__`/`.pyc` under `.scratch/appendage-handling/t08/`, commit with `Worker:` trailer pushed to `origin HEAD` (`Status: ready-for-review`, `End state: ready`).
- [ ] Ticket merged into `main`, worktree removed, `intent/E3` (`Done when` #3) updated and closed by lead.
