# Appendage handling in SfS++ surface and axis extraction

**Answers:** E3
**Prior work searched:** GitHub "Structure-from-Sherds", "SfSpp_preprocessing", "PotSAC", "archaeological pottery fragment handle spout segmentation"; project page https://sj-yoo.info/sfs/; arXiv 2502.13986. Found: https://github.com/DominicoRyu/SfSpp_preprocessing (upstream preprocessing using curvature/normal region growing), https://github.com/SeongJong-Yoo/structure-from-sherds-pp (SfS++ assembler; paper manually excludes 20 special-part sherds), https://github.com/hjsg1010/pottery (DGCNN shard part classification), and https://github.com/lrncrd/PyPottery (2D pottery profile suite); no off-the-shelf geometric body-vs-appendage crease cutter for SfS++ point clouds found.

## Destination

Explain why `Pot_J_Piece_01` failed surface and axis extraction while `Juglet_Piece_1` and `Pot A..I` survived (covering both **attached appendages** and the `20` author-excluded **standalone special parts**), decide whether a general geometric guard is warranted, and if built validate it across all `10` pots + `def_3x` Juglet (`Pot J >= 16/21` on canonical own surfaces without manual trimming, zero regressions elsewhere).

## Notes

- Domain terms live in [CONTEXT.md](../../CONTEXT.md) (**appendage**, **Surface_0**, **Surface_1**); benchmark caveats live in [AGENTS.md](../../AGENTS.md).
- Every geometric claim must be witnessed in 3D/orthogonal renders with a `20 mm` scale bar before acceptance.
- Zero per-pot, per-piece, or manual-trimming rules; any candidate guard must use general geometry.
- Heavy compute runs only on Spartan compute nodes (`sbatch`); execution tickets run via DeepSeek through DSH Baton with a private hidden acceptance check.

## Decisions so far

<!-- One line per resolved ticket: - [Ticket Title](issues/NN-slug.md): one-line gist of the answer -->
- [Census attached appendages in t09 and Juglet](issues/01-census-attached-appendages-in-t09-and-juglet.md): Across `157` processed pieces (`148` `Pot A..J` + `9` `Juglet`), `Juglet_Piece_1` *did* absorb its loop handle into `Surface_1` (`7,658` pts, `10.5%`) yet shifted the axis only `0.023°` (`0.17 mm`) thanks to `359.0°` rim support (vs `Pot_J_Piece_01` `135.0°` wrap + `36.8%–42.2%` spout, `69.97°` best GT error); meanwhile `Pot_J_Piece_03`'s `11,511`-pt 3rd cluster is a sharp flat-base crease cut (`1.87°` best GT), not a handle (`89/157` pieces carry substantial 3rd clusters).
- [Probe the 20 author-excluded special-part meshes](issues/02-probe-the-20-author-excluded-special-part-meshes.md): All `21` non-released corpus meshes (`16` fresh + `5` `t09_derived`, including curved handles `Pot_C_Piece_05`/`07` and partial captures `Pot_J_Piece_14` `46.2%`, `Pot_E_Piece_32` `54.5%`) finish `cc_mesh_to_pcd.sh -> MeshPreprocessingHeadless -> sfs_axes` (`walls_and_axes`, job `35964363`), with `8/20` author-axis pieces missing by `> 30°` (max `89.14°` on `Pot_D_Piece_32`).
- [Separate crease bridging from body support on surviving sherds](issues/04-separate-crease-bridging-from-body-support-on-surviving-sherds.md): Across `150` GT pieces (`19` fail / `131` pass), `S0` angular wrap (`AUC 0.794`, cut `<63.5°`, balanced acc `76.84%`) separates failures while `S1` protrusion fraction alone is weak (`AUC 0.436`); `Pot_J_Piece_01` (`15,837` pts) and `Juglet_Piece_1` (`4,844` pts) both bridge in pre-merge `growth_r2` at `theta=3.4°`, tightening `theta <= 2.5°` splits `Pot_J_Piece_01` cleanly (`0` protrusion pts), and `Juglet_Piece_1` stays `<1.78°` (`0.101°` FULL vs `NO_HANDLE`) even cropped to `90°` / `30.2%` handle share.
- [Decide appendage guard location and scope](issues/05-decide-appendage-guard-location-and-scope.md): Conservator selected **Option C** (`2026-11-30`) — scale-free outer-wall thickness trim inside Python `sfs_axes` (`Surface_1` points beyond `k × median_wall_thickness` ignored during axis fitting only; zero C++ changes) plus a non-destructive advisory flagger for standalone broken-off handles/parts; graduated into [Stage 3 Implementation Spec](spec.md).
- [Implement `sfs_axes` appendage trim and calibrate across `157` pieces](issues/06-implement-sfs-axes-appendage-trim-and-calibrate-157.md): Shipped scale-free `4.0× / 1.4×` hysteresis outer-wall appendage trim in `sfs_axes/appendage.py` (commit `d5cff2b6`, job `36071035`, `102/102` pytest); leaves `155/157` sherds untouched with zero regressions, cuts `Pot_J_Piece_01` spout+collar (`40.7%`, best donor axis `10.47°` vs `58.58°` baseline, `32.79°` GT), and cleanly removes `Juglet_Piece_1`'s loop handle (`15.0%`, `1.24°` GT, rim intact).
- [Calibrate and add standalone-appendage advisory flag](issues/07-calibrate-and-add-standalone-appendage-flag.md): Shipped strictly non-destructive standalone-appendage advisory flagger in `sfs_axes/appendage.py` and `--flag-out` / `SFS_AXES_APPENDAGE_FLAG_OUT` in `sfs_axes/cli.py` (`med_norm_res >= 0.052`, AUC `0.9363`, job `36073502`, `107/107` pytest); achieves `0/157` (`0.0%`) body-sherd FPR and `3/5` `primary_5` recall (`Pot_C_Piece_05`, `Pot_C_Piece_07`, `Pot_D_Piece_30`) + `1/3` `ambig_3` (`Pot_J_Piece_14`) with bit-for-bit unchanged axis files.

## Not yet specified

- Tickets `06` (`4.0× / 1.4×` hysteresis trim) and `07` (`med_norm_res >= 0.052` standalone advisory flag) are both calibrated and landed; only Ticket `08`'s `10`-pot + `def_3x` Juglet E2E validation gate remains.

## Out of scope

- Axisymmetric vessel features (rims, bases, horizontal cordons/flanges).
- CSC hollow-shell handle modelling tests (handled under CSC intents).
- Hard-coded piece exclusion lists or manual mesh trimming.
