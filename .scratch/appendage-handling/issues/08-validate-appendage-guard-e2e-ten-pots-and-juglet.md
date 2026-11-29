# 08: Validate appendage guard E2E across all 10 pots and `def_3x` Juglet

**What to build:** Run the full end-to-end reassembly validation gate across all `10` paper pots (`Pot A..J`, `2` repeats each on canonical `t09` own surfaces and breaklines) plus `def_3x` Juglet (`4` repeats) using the landed `sfs_axes` appendage guard (`Tickets 06 + 07`), verify `--no-appendage-trim` reproduces `t09` axes `DIFFER 0`, inspect a posed 3D Pot J assembly render showing `Pot_J_Piece_01` seated with its intact spout, and prove `Pot J >= 8/11 sherds, >= 16/21 joins` with zero regressions elsewhere.

**Answers:** E3
**Blocked by:** 06, 07 (validates the combined landed Stage 4 implementation; promotes once `06` and `07` merge)
**Status:** needs-info
**Worker:** unassigned
**Budget:** large 8
**Hand-over:** DeepSeek (hidden acceptance check staged separately by lead)

---

## 1. Exact Spartan E2E Gate

1. **Axis extraction + opt-out parity:**
   - Extract axes on canonical `t09` own surfaces (`20261125-1340_a50f8cc_t09-own-surfaces`: `148` `Pot A..J` + `9` `Juglet_def3x`) with landed `sfs_axes` defaults (`SFS_AXES_APPENDAGE_TRIM` ON) and `--flag-out` enabled -> record `evidence/appendage_flags_157.tsv`.
   - Extract opt-out control (`--no-appendage-trim` / `SFS_AXES_APPENDAGE_TRIM=0`) -> assert `157/157` files `cmp -s` (`DIFFER 0`) against `t09`'s saved `axes09_own_regen` / `axes09_juglet_def3x_regen`.
2. **Full E2E assembly (`structure-from-sherds-pp`, frozen `t09` launch pattern):**
   - `Pot A..J`: `2` repeats each (`20` pot runs) alongside `MOR1/MOR2` controls. Pass bar: every pot meets/beats `t323` floors, and **`Pot J >= 8/11 sherds, >= 16/21 joins`** (`Pot_J_Piece_01` `5/5` seams seated without manual mesh or surface trimming).
   - `def_3x` Juglet (`4` repeats, native 3x frame): **`9/9` sherds, `>= 10/18` edges, cluster `<= 0.50 mm`**.
   - Strictly `CORPUS-UNCHANGED` across MD5 checks.
3. **Posed visual render (`>= 150 DPI`, `> 20 KB`, `20 mm` scale bar):**
   - `renders/Pot_J_E2E_seated_with_intact_spout.png`: render the best assembled `Pot J` pose showing all seated sherds and highlighting `Pot_J_Piece_01` in place with its `48.4 mm` spout intact on the exterior mesh (`20 mm` scale bar).
   - Fetch deliverables into `<worktree>/artifacts/appendage-handling-08/`, verify `sacct` `COMPLETED 0:0` (`logs/run_status.txt`), visually inspect render via `read_file`, run mandatory in-DSH `t08-auditor` audit, and commit/push `Status: ready-for-review`.

---

## Acceptance

- [ ] Opt-out `--no-appendage-trim` matches `t09` canonical axes `157/157` byte-for-byte (`DIFFER 0`).
- [ ] All `20/20` `Pot A..J` repeats pass floors (`Pot J >= 8/11, >= 16/21`, `5/5` `J01` seams, `CORPUS-UNCHANGED`); `def_3x` Juglet passes (`9/9 <= 0.50 mm`, `>= 10/18` edges).
- [ ] Advisory flag summary on canonical `157` pieces archived (`evidence/appendage_flags_157.tsv`) with `0` silent drops.
- [ ] `renders/Pot_J_E2E_seated_with_intact_spout.png` (`20 mm` scale bar) fetched and visually inspected showing `Pot_J_Piece_01` seated with spout intact.
- [ ] All Spartan jobs `COMPLETED 0:0` (`logs/run_status.txt`), mandatory in-DSH read-only `t08-auditor` passed, commit with `Worker:` trailer pushed to `origin HEAD`.
- [ ] Ticket & results ready for lead to update `intent/E3` (`Done when` #3) and close `E3`.
