# 05 — Decide appendage guard location and scope

**Answers:** E3
**Type:** grilling
**Blocked by:** 17, 02, 04
**Status:** resolved
**Worker:** conservator + Antigravity (HITL grilling decision)

## Question

Based on the visual census ([Census attached appendages in t09 and Juglet](17-census-attached-appendages-in-t09-and-juglet.md)), the `21`-piece stress probe ([Probe the 20 author-excluded special-part meshes](02-probe-the-20-author-excluded-special-part-meshes.md)), and the geometric failure mechanism ([Separate crease bridging from body support on surviving sherds](04-separate-crease-bridging-from-body-support-on-surviving-sherds.md)):
1. Is a general algorithmic guard warranted, or are appendage losses rare/scope-bounded?
2. If warranted, should the guard live in C++ segmentation (`MeshPreprocessingHeadless`), Python axis estimation (`sfs_axes`), standalone-part detection, or a combination?
3. Graduate the chosen design out of the map's **Not yet specified** section into Stage 3 (`/to-spec`).

## Decision (2026-11-30 — Option C selected by conservator)

- **Warranted:** Yes — `Pot_J_Piece_01`'s `48.4 mm` spout (`9.20×` wall thickness) is an intact exterior spout (not a mesh defect) whose `70°` axis tilt drops Pot J `17/21 -> 6/21`, and all `21` standalone non-released pieces (including curved handles `Pot_C_Piece_05`/`07`) pass straight through unmodified preprocessing into axis estimation.
- **Track 1 (Attached appendages — Python `sfs_axes` axis-only trim):** Keep C++ `MeshPreprocessingHeadless` untouched (avoiding global `theta=2.5°` side effects seen on `Pot_J_Piece_03`); add a scale-free thickness-relative outer-wall trim (`sfs_axes/appendage.py`, wired into `run_potsac_union` with opt-out `SFS_AXES_APPENDAGE_TRIM=0` / `--no-appendage-trim`) ignoring `Surface_1` points beyond `k × median_wall_thickness` from `Surface_0` during axis fitting only (`Pot_J_Piece_01` reaches `9.20×`, `Juglet_Piece_1` `7.14×`, `152/157` normal sherds `<= 2.82×`).
- **Track 2 (Standalone special parts — non-destructive advisory flag):** Calibrate and emit an advisory warning flag (`appendage_flags.tsv` + `[APPENDAGE-FLAG]` log; never silently deletes or alters `*_Axis.xyz`) to flag standalone broken-off handles (`Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_32`) and tiny ambiguous fragments for conservator review.
- **Graduated to Stage 3:** [Appendage Guard Implementation Spec](../spec.md).
