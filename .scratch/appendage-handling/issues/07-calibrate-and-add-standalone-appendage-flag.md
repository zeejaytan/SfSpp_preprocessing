# 07: Calibrate and add standalone-appendage advisory flag

**What to build:** Calibrate a scale-free standalone special-part advisory classifier across the `157` canonical `t09` sherds vs the `21` Ticket-`02` non-released fragments (`5` curved/compact appendage candidates `Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_30`, `Pot_D_Piece_32`, `Pot_E_Piece_32` + `3` compact ambiguous `Pot_J_Piece_14`, `Pot_J_Piece_15`, `Pot_J_Piece_19`), add `assess_standalone_appendage(...)` in `sfs_axes/appendage.py` plus non-destructive `--flag-out PATH` / `SFS_AXES_APPENDAGE_FLAG_OUT` output in `sfs_axes/cli.py`, verify `<= 5%` body-sherd false-positive rate with `0` altered axes or deleted sherds, and inspect the rendered contact sheet.

**Answers:** E3
**Blocked by:** 06 (both touch `sfs_axes/appendage.py` and `sfs_axes/cli.py`; promotes to `ready-for-agent` after Ticket `06` merges)
**Status:** needs-info
**Worker:** unassigned
**Budget:** medium 5
**Hand-over:** DeepSeek (hidden acceptance check staged separately by lead)

---

## 1. Exact Scope & Non-Destructive Contract

- **Advisory only:** `assess_standalone_appendage(C0, C1, vt, trim_info=None) -> FlagInfo` NEVER deletes a fragment, skips writing `*_Axis.xyz`, or alters estimated axes/positions. When `SFS_AXES_APPENDAGE_FLAG_OUT` or `--flag-out` is set, `sfs_axes/cli.py` writes tab-separated advisory rows (`stem, flagged, reasons, l2_over_l1, thick_over_l2, wrap_deg, med_norm_res, arm_spread_deg`) and logs `[APPENDAGE-FLAG] ...`.
- **Calibrate empirically on Spartan (`157 + 21 = 178` pieces, read-only on `RUN09` and `t02` run `20261129-0401_e228045_t02-excluded-special-parts`):**
  - Measure PCA aspect ratios (`L2/L1`, `med_thick/L2`), `S0` angular wrap around rank-0 `vt`, normal-alignment spread, and inter-arm disagreement on all `178` pieces.
  - Select and freeze simple, scale-free thresholds (no per-pot or mm constants) targeting **high recall on clear strap handles** (`Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_32`) while keeping **body-sherd false-positive rate `<= 5%` (`<= 8/157`)** on the canonical corpus.
- **Visual & unit gates:**
  - Add unit tests in `tests/test_appendage.py` verifying strap-handle flagging, healthy curved wall non-flagging, `3×` scale invariance, and `--flag-out` TSV creation (`*_Axis.xyz` bit-for-bit identical whether `--flag-out` is set or not).
  - Render `renders/Standalone_flagged_contact_sheet.png` (`>= 150 DPI`, `> 20 KB`, `20 mm` scale bars) showing every flagged piece among the `21` Ticket-`02` fragments and every flagged false-positive among the `157` corpus sherds.
  - Mandatory in-DSH `t07-auditor` read-only review before push.

---

## Acceptance

- [ ] `assess_standalone_appendage` and `--flag-out` / `SFS_AXES_APPENDAGE_FLAG_OUT` implemented cleanly (`0` axis/file mutations; `0` per-pot or mm constants).
- [ ] Unit tests pass locally and on Spartan (`pytest` `0` failures), proving `--flag-out` leaves every `*_Axis.xyz` byte-identical.
- [ ] Spartan calibration job `COMPLETED 0:0` covers all `157 + 21` pieces (`evidence/flag_cal_178.tsv`), achieves `<= 5%` (`<= 8/157`) false positives on body sherds, and flags clear standalone strap handles.
- [ ] `renders/Standalone_flagged_contact_sheet.png` (`20 mm` scale bars) fetched and visually inspected via `read_file`.
- [ ] Mandatory in-DSH read-only `t07-auditor` passed, defects fixed, commit with `Worker:` trailer pushed to `origin HEAD`.
- [ ] Code ticket merged into `main` and pushed, no job still running from it, worktree removed, branch deleted locally and on GitHub.
