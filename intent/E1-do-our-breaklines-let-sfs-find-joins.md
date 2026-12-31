# E1 — Do the breaklines we extract let SfS++ find any join?

**Status:** open · **Blocked by:** none · **Effort:** a measurement on existing scans, then
a change to `edgeline_extraction.cpp`

**2026-09-26, checked against the paper and the original code: this is a
real deviation, not a phantom, and it is upstream's.** `int K = 50` in
the edge-line ordering is byte-identical in `DominicoRyu/SfSpp_preprocessing`
— our fork only added empty-input guards — so nothing here was broken by
us. **But the released code does not implement what the paper specifies**
(§IV-B1, "Edge line extraction and segmentation"), in four ways:

1. The paper takes the edge line from the **interior** surface, selected
   as one of the **two largest clusters** and then classified by the
   ray-axis test. The code selected the two largest clusters correctly
   (`mesh_processing_headless.cpp:1799-1800`) but **skipped the
   classification entirely** — no interior/exterior test — and emitted an
   edge line for both surfaces. (An earlier version of this file said the
   code "takes the largest cluster where the paper takes the interior
   surface." That was wrong — see ticket 16. The paper does exactly the
   largest-two selection; the missing step was classification only.) On the
   authors' thin thrown pots the unclassified order probably keeps the same
   physical face first on every sherd, so their results are unaffected. On
   the Juglet, where inner and outer areas are nearly equal, the file order
   lands on **different faces for different sherds** — which is the
   arbitrary face assignment, and why 10 of 18 true mates end up
   inner-vs-outer and invisible to the 2 mm gate. Ticket 04 now classifies
   per sherd; Pot_A went 7/15 → 11/15 on that step.
2. The paper orders edge-line points "**using their normals and a voting
   algorithm**". The code uses a nearest-neighbour chain. **That step is
   not implemented at all** — and it is precisely the step whose absence
   produces the disconnected fragments. My K=2 attempt was trying to
   repair a substitute for a method step that does not exist in the code.
3. The paper's noise/outlier filter is specified; in the code it runs and
   is then **discarded** (dead reload).
4. The paper's equidistant 1.9 mm resampling is replaced by padding to a
   fixed 200 points, which is how a 3.6 mm fragment passed as a
   full-size breakline.

**So the fix is to implement the paper's method, not to retune a
constant.** That is a better-defined and more defensible target than
"make the walk local".

**2026-11-29, `axis-parity` branch clean-up ([Ticket 03](../.scratch/axis-parity/issues/03-ship-joint-axis-and-e2e-own-surfaces-gate.md), [Ticket 07](../.scratch/axis-parity/issues/07-pot-j-own-surface-axes.md), [Ticket 10](../.scratch/axis-parity/issues/10-test-shared-axis-on-early-joins.md), [Ticket 11](../.scratch/axis-parity/issues/11-validate-join-poses-and-find-first-loss.md), [Ticket 12](../.scratch/axis-parity/issues/12-isolate-pot-j-surface-effects.md), [Ticket 15](../.scratch/axis-parity/issues/15-trace-j01-refinement-objectives.md)):** Ticket `03`'s tri-invariant selector (`sfs_axes/joint.py`, `sfs_axes/meridian.py`, unit tests — `91 passed` on `main`) and the write-backs for `07`, `10`, `11`, `12`, and `15` are merged to `main`. Own-code E2E in Ticket `03` met floors on `9/10` paper pots while missing `Pot J` (`8/11 5/21`, `7/11 4/21` vs `15/21` and `16/21` on Authors' surfaces); diagnostic Tickets `07`, `10`, `11`, `12`, and `15` isolated that `Pot J` own-surface drop to `Pot_J_Piece_01` (later resolved causally in [E2](E2-which-surface-differences-cost-joins.md) and investigated algorithmically in [E3](E3-how-do-handles-and-appendages-affect-surface-and-axis-extraction.md)).

**2026-11-21, [axis-parity ticket 06](../.scratch/axis-parity/issues/06-tri-invariant-selector-potj-and-tenpots.md) (commit `ad0cc0f`, run `20261121-0323_9e0fe6a_t06-tri` + `t06-pot{A..J}`, `t06-juglet`, zero tracked code edits; `CORPUS-UNCHANGED`; `Reading: tri-selector-passes-all-ten-pots-and-juglet`) — Tri-invariant parallel selector (`tri_psec_d10`: `A1` + `B2` + shipped position-only `profile_cost` at `10°` dedup, `K <= 3`, `orient_base_axis`) recovers `Pot J` and clears ALL 12/12 Part A bars, ALL 10/10 paper pots (`20/20` repeats at/above floor), and `def_3x` Juglet best-of-4 (`r3`: `9/9`, `13/18`, `0.483 mm`, `4/4` Piece 7 joins `1.47°–3.09°`):**

- **Part A (`141` GT + `def_3x` Juglet):** Winner `tri_psec_d10` achieves **`110/141 K1`**, **`128/141 K3` (`90.8%` — `+12` vs Authors `116/141`, `+7` vs shipped `axes335` & `dual_k2` `121/141`)**, median **`2.7054°`**, `d_gt_to_est` **`4.3383 mm`** (`9.9252 mm` `d_est_to_gt`), `Pot A` **`2.4733 mm`**, `Pot_A_Piece_08 = 4.741°`, **`Pot G 7/7` at `K = 1`**, `7/8` `K3` recoveries, and **`Pot J K3 = 8/11`** (recovering `J05 = 2.8307°`, `J07 = 6.5988°`, `J11 = 3.4001°`) on Authors' surfaces; Own `MeshPreprocessingHeadless` surfaces reach **`116/141 K1`**, **`127/141 K3` (`90.1%`)**, median **`2.5631°`**, `d_gt_to_est = 3.7781 mm`, `Pot A = 2.6369 mm`, `Pot G 7/7 K=1`, `Pot J K3 = 7/11`. `def_3x` Juglet scores **`7/9 K1`**, **`8/9 K3`**, `is_base_fragment=True` on `Juglet_Piece_7` only, and **`SignAxisGuard = 0/18` rank-0 and `0` worst-case across all candidates (`k0: 0/18, k1: 0/2, k2: 0/1`)**.
- **Phase 2 (`10/10` paper pots × `2` repeats + `def_3x` Juglet × `4` repeats, native `3x`):** All `20/20` pot repeats pass at/above `t323` floors (`Pot A 8/8 15/15`, `Pot B 9/9 15/15`, `Pot C 4/4 5/5`, `Pot D 24/28 58/69` twice vs Authors `23/28 55/69`, `Pot E 31/31 62/62`, `Pot F 5/5 7/7`, `Pot G 7/7 10/10`, **`Pot H 11/11 17/17`** twice vs Authors `10/11 10/17` & `8/11 9/17`, **`Pot I 26/26 62/62`** 100% twice, and **`Pot J 8/11 16/21`** twice). `def_3x` Juglet best-of-4 (`r3`, reached on **`1/4` repeats**) reaches **`9/9` sherds, `13/18` edges, `9/9` cluster `0.483 mm`, `4/4` Piece 7 joins `1.47°–3.09°`**; repeats `r1, r2, r4` scored `8/9` sherds, `5–7/18` edges, `9/9` cluster `0.466 / 0.543 / 0.558 mm` (vs `dual_k2`'s `4/4` repeats at `9/9, 11–13/18`, because `tri_psec_d10` emits `K = 3` lines on `Juglet_Piece_7` vs `dual_k2`'s `K = 1`). Ready to ship in Ticket 03.

**2026-11-21, [axis-parity ticket 05](../.scratch/axis-parity/issues/05-parallel-a1-b2-selector-and-e2e.md) (commits `e1cf772` / `277a754`, runs `20261120-2135_9e0fe6a_t05-dual-a1-b2` & `20261120-1106_9e0fe6a_t05-juglet`, zero tracked code edits; `CORPUS-UNCHANGED` across 3 checks; `Reading: dual-selector-improves-axes-but-misses-e2e-bar`) — Parallel `A1 + B2` dual-invariant selector (`dual_k2`) clears 12/12 Part A axis-parity bars, passes 9 of 10 paper pots (setting a new 100% `26/26` record on Pot I and holding `11/11` on Pot H where the authors' control drops to `10/11`), and passes 4/4 native 3x `def_3x` Juglet repeats (`9/9`, `11–13/18` edges, `0.465–0.477 mm` cluster), with `Pot J` (`6/11 9/21`) as the sole remaining gap:**

- **Part A (`141` GT + `def_3x` Juglet):** `dual_k2` (`arm_a1` calibrated Huber `width=0.05` on `e_hat_i` rank-0 first + `arm_b2` normal-consistent Hermite profile rank-0 appended if `>= 15°` apart, capped `K <= 2`, `line_shift <= size`, `orient_base_axis`, no `canonicalize()`) hits **`110/141 K1`**, **`121/141 K3`**, median **`2.7054°`**, physical `d_gt_to_est` median **`4.3383 mm`** (`d_est_to_gt = 9.9252 mm`), `Pot A` **`2.4733 mm`**, `Pot_A_Piece_08 = 4.741°`, **`Pot G 7/7` at `K = 1`**, and **`7/8` `K3` recoveries** on Authors' surfaces; Own `MeshPreprocessingHeadless` surfaces reach **`116/141 K1`**, **`122/141 K3`**, **`2.5631°`**, **`3.7781 mm`** (`9.2553 mm` `d_est_to_gt`), `Pot A 2.6369 mm`, `Pot G 7/7 K=1`, `6/8` `K3` recoveries. `def_3x` Juglet (`9` pieces, estimates `/ 3.0`, GT at 1x) scores **`7/9 K1`**, **`8/9 K3`**, `is_base_fragment=True` on `Juglet_Piece_7` only (`dir_z = -0.6327 < 0`), and `SignAxisGuard = 0/18` (`0` worst-case across candidates). Fresh `163`-piece extraction (`35449224`) reproduces Part A bit-for-digit (`dual_k3` tied at `121/141` & `8/9` and lost Own `Pot G` to `6/7`, so `dual_k2` won by pre-registered rule).
- **Phase 2 (`10` paper pots × `2` repeats + `def_3x` Juglet × `4` repeats):**
  - **`9/10` paper pots pass (`K3R1/2`):** `Pot A 8/8 15/15`, `Pot B 9/9 15/15`, `Pot C 4/4 5/5`, `Pot D 25/28 60/69 & 24/28 58/69` (above floor `>=23/28 >=55/69` and beating Authors' `23/28 55/69 & 22/28 53/69`), `Pot E 31/31 62/62`, `Pot F 5/5 7/7`, `Pot G 7/7 10/10`, **`Pot H 11/11 17/17`** (beating Authors' `10/11 10/17`), and **`Pot I 26/26 62/62`** (100% in both repeats, beating both Authors' and shipped `t323` `25/26 59/62`).
  - **`4/4` `def_3x` Juglet repeats pass** (native 3x re-extraction `35453049` + array `35453073_0..3` after fixing a v1 `1/3`-scale write bug in `t05_extract.py` that initially caused `0/9` seated — Claim (2) measurement defect): **`9/9` sherds**, **`11–13/18` edges** (`r2` `13/18`, up from `8/18` shipped), **`9/9` vertex cluster `0.465–0.477 mm`** (`<= 0.50 mm` bar, vs oracle `0.459 mm`), and **`4/4` Piece 7 joins** (`1.79°–3.05°`, note `score58` lacks `--scale` so its unscaled mm column reads 3x tree units).
  - **Sole regression — `Pot J` (`6/11 9/21`, `5/11 8/21` vs `MOR1/2 8/11 16/21`):** Lead per-piece audit isolates **`Pot_J_Piece_05`** (`axes335 = 2.8°` vs `A1 = 20.6° / B2 = 26.7°`, the **only** piece of `141` where position-only `axes335` beats both normal-based arms) plus `15°` dedup dropping `B2 <= 4.9°` behind `A1 10.0°–14.3°` on 5 pieces including **`Pot_J_Piece_11`** (`B2 = 3.4°` vs `A1 = 11.0°`, plus `E03, E23, E28, H04`). Adding `axes335` (`profile_cost`) in a tri-invariant parallel selector `[A1_r0, B2_r0, axes335_r0]` (`122/141` for `A1 + axes335` alone) with tighter `8°–10°` dedup is the direct fix for `Pot J`.

**2026-11-20, [axis-parity ticket 02](../.scratch/axis-parity/issues/02-joint-normal-profile-axis-refiner.md) (commits `46f064c` / `4246c74`, prototype run `20261120-1430_9e0fe6a_t02-cost-landscape`, zero tracked source edits; `CORPUS-UNCHANGED`) — Serial `Arm D` fails the Phase 1 gate (`92/141 K1`, `94/141 K3`, `cost-landscape-ablation-partial-no-e2e`) so Phase 2 E2E was skipped, while standalone calibrated Huber `A1` beats both Authors and shipped `axes335` on rank-0 precision and `A1 + B2` parallel complementarity reaches `126/141` (`89.4%`) at `K <= 2`:**

- **GT-vs-decoy landscape (`150` pieces):** Every `(r, z)` thickness objective tested (`pca`, `hermite`, `hermite_nc`) still scores shipped rank-0 decoys cheaper than exact GT on **`150/150`** pieces (`0.530–0.534` median ratio); tilt-normalized azimuthal `az` and scale-free `cao` prefer decoys on **`125/150`**. Standalone `A2` (`62/64`) and `C1/C2` (`68–83`) collapse on flat/small sherds, while unbounded `az` causes severe centroid/radial runaway on the `33 mm` Juglet base unless bounded by `line_shift <= 1 bbox diag` (`0/18` `SignAxisGuard` across all arms).
- **`A1` (calibrated `width=0.05` Huber on `e_hat_i` + `line_shift <= size`) beats Authors and `axes335` on rank-0 accuracy and precision:** **`110/141 K1`** (`116/141` on Own surfaces), median **`2.705°`** (`2.563°` Own) vs Authors' `2.78°`, physical radial offset `d_gt_to_est` median **`4.338 mm`** (`3.778 mm` Own) vs `4.38 mm`, `Pot A d_gt_to_est` **`2.473 mm`**, `Pot_A_Piece_08 = 4.741°`, and **`6/8` `K3` losses recovered** (`Pot_A_Piece_07`, `D23`, `E29`, `F05`, `I20`, `J02`). Its only miss vs the Part A gate is `K3 = 113/141` vs `121/141` because single-cost `A1` keeps little top-3 diversity (`120/141` pieces emit `K = 1`).
- **Serial `Arm D` fails (`92/94`, `3.995°`, `5.661 mm`, `Pot_A_Piece_08 = 15.465°`; `102/102`, `3.413°`, `4.976 mm` Own; Juglet `7/9 K1/K3`, `0/18` `SignAxisGuard`):** Chaining `A1 -> Hermite gate -> joint NM -> Cao re-rank -> guarded polish` loses 21 pieces that `A1` already solved (`+3` gained, net `-18 K1`).
- **Lead complementarity finding (`A1 + B2` parallel union at `K <= 2`):** Combining rank-0 `A1` (`110/141`) with rank-0 `B2` (Hermite normal-consistent profile, `112/141 K1`, `116/141 K3`, `Pot_A_Piece_08 = 3.42°`) reaches **`126/141` (`89.4%`)** on Authors' surfaces and **`125/141` (`88.7%`)** on Own surfaces (`7/8` `K3` losses recovered: `A07, D23, E29, E31, F05, I20, J02`) while keeping **`Pot G 7/7` at `K = 1`** (`A1` and `B2` agree within `< 7°` on every Pot G piece).

**2026-11-20, [axis-parity ticket 01](../.scratch/axis-parity/issues/01-diagnose-14-losses-and-own-surfaces-audit.md) (commits `b432fb9` / `62ff33c`, read-only diagnosis run `20261120-0227_2c14fe3_t01-diag-axis-parity`, zero code edits; `CORPUS-UNCHANGED`) — Every one of the 14 regression losses has a true-basin line in the raw pool (`1.41–7.71°`), our own `MeshPreprocessingHeadless` surfaces are at parity (`113/141 K1`, `118/141 K3`), and simple joint `(profile, normal)` re-weighting is a net-zero wash because wrong lines win on both existing terms (`normal-profile-gap-isolated-ready-for-t02`):**

- **Stage A (14 losses across `141` GT pieces):** `M1=0` (pool always has `<= 10°`), `M2=7` (`Pot_A_Piece_07`, `E25`, `E29`, `E31`, `F05`, `E26`, `J07` dragged away during `refine_axis_normalized` then dropped by `15°` dedup / `top-8`), `M4=3` (`D23`, `I20`, `J02` walk past `10°` in unconstrained 4-DoF NM), `M3=2` (`A06`, `E14` beaten by a normal-violating decoy on `profile_cost`), `M5=2` (`D20`, `D27` pruned by `keep_lines(1.2x)`). On `Pot_A_Piece_07`, the wrong line beats the true one on *both* `profile_cost` (`0.0319` vs `0.0478 mm`) and normalized Huber cost (`0.00614` vs `0.00665`). `0/14` losses have a coplanar breakline rim (`24.9–86.1°` plane normal error).
- **Stage B (offline probe over `141` GT + `9` `def_3x` Juglet):** `joint-both-lm-11` ties `shipped-mirror` at `109/141 K1` and `121/141 K3` while worsening median error (`3.06° -> 3.32°`) and `Pot A` radial median (`8.11 -> 9.50 mm`); recovering `A07/A06/E14` trades away `E09/E23/J05/J06` (`Pot_A_Piece_08 = 2.29°` safe; Juglet `SignAxisGuard = 0/18`). Changing only `(pc, cn)` weights is therefore insufficient — Ticket 02 must change the axis cost landscape itself.
- **Stage C (own `MeshPreprocessingHeadless` surfaces across `Pot A..J`, with `Pot H` regenerated via job `35409788`):** shipped `axes335` scores **`113/141 K1` / `118/141 K3`** (median `3.13° / 10.25 mm`) vs **`109/141 K1` / `121/141 K3`** (`3.06° / 11.88 mm`) on Authors' surfaces and **`105/141 K1` / `116/141 K3`** (`2.78° / 11.64 mm`) Authors' released `Axes/` (`3` regressions vs `7` recoveries, no pot broken).

**2026-11-19, [ticket 336](../.scratch/pota-repro/issues/336-validate-a1-k0-ten-pots.md) (commits `28af5c8` / `e0cfcce`, validation run `20261119-1823_f86432b_t336-a1-k0-ten-pots`, zero code edits) — 2-DoF tilt-only `a1_k0` layered on landed `orient_base_axis` is rejected as shipped default (keep Ticket 335's `4-DoF c_ref + orient_base_axis` at `9e0fe6a`):** over all 163 corpus pieces, `a1_k0` drops rank-1 axis accuracy from `135/163` (`8.07°` mean) to `116/163` (`10.95°` mean; `K3 <= 10°`: `143 -> 131`) and drops 4 of 10 pots below their `t323` floors identically in both repeats (`Pot D 23/28, 52/69` vs floor `>=23/28, >=55/69`; `Pot E 25/31, 47/62` vs floor `>=29/31, >=57/62`; `Pot H 10/11, 15/17` vs `11/11, 17/17`; `Pot J 5/11, 8/21` vs `>=8/11, >=16/21`), with intact `MOR` controls on `D`/`E`/`J` (Claim (1) method regression). Six pots hold (`A 8/8 15/15`, `B 9/9 15/15` best of 2, `C 4/4 5/5`, `F 5/5 7/7` best of 2, `G 7/7 10/10`, `I 25/26 59/62`), and `def_3x` Juglet passes best-of-4 (`9/9` sherds, `12/18` edges, `18/18` GT joins, `4/4` Piece 7 joins, `9/9` cluster `0.482 mm`, `0/18` `SignAxisGuard`, `d_perp_sherd` mean `0.941 mm`).

**2026-11-19, [ticket 335](../.scratch/pota-repro/issues/335-ship-orient-base-axis.md) (commit `9e0fe6a`) — blind base-to-rim sign orientation (`orient_base_axis`) is now the shipped default on the normalized profile-ranked union path (`sfs_axes/select.py`, opt-out `SFS_AXES_BASE_ORIENT=0` / `--no-base-orient`), with `42/42` unit tests passing, `0` non-sign diffs across all `172` benchmark pieces (`20261119-1644_ac60d8d_t335-ship-base-orient`), `0/18` `SignAxisGuard` on `def_3x` Juglet, and both Pass 4 pot floors holding (`Pot F 5/5 7/7`, `Pot J 8/11 16/21`).**

- **How it works (`sfs_axes/select.py`):** Per kept line, `normalized.is_base_fragment` tests blindly if the sherd holds a vessel base cap; if so, cap points (`|a . n| > 0.85`, 50-pt quantile fallback) and wall points (`|a . n| < 0.50`, 50-pt quantile fallback) are compared along the line and only `out[0:3, k]` is negated when `z_wall < z_pole`, leaving non-base lines at `dir_z >= 0` and unflipped vectors/positions bit-for-bit untouched (`run_potsac` paper chain untouched; `run_benchmark_172.py` skips `canonicalize` when `base_orient` is enabled).
- **Spartan verification (`CORPUS-UNCHANGED`, `2103` files):**
  - **Pass 1 (`axes335`, job `35395994` `COMPLETED 0:0`):** `170/172` byte-identical to `axes323` (`Pot A 8/8` identical, `161/163` corpus pieces identical, `9/9` legacy 1x Juglet identical, `0` non-sign diffs); only `Pot_F_Piece_01` (`z_wall - z_pole = -14.33 mm`) and `Pot_J_Piece_03` (`-32.84 mm`) reversed sign (`0.0000° / 0.0000 mm`, both genuine `is_base_fragment = True` verified visually in `artifacts/t335/render335_base_orient.png` alongside `Pot_A_Piece_01` unflipped control).
  - **Pass 2 (`--no-base-orient`, job `35396519` `COMPLETED 0:0`):** `172/172` byte-identical to `axes323`.
  - **Pass 3 (`def_3x` Juglet, job `35396816` `COMPLETED 0:0`):** `is_base_fragment = True` on Piece `7` alone; Piece `7` flips `175.31° -> 4.69°`, dropping `SignAxisGuard` from `4/18 (22.22%)` to `0/18 (0.00%)` and matching `t367` `axes_shipped_base` `9/9` at `0.0000° / 0.0000 mm` (`d_perp_sherd` `0.122–3.580 mm` real).
  - **Pass 4 (`Pot F` & `Pot J`, jobs `35396814` & `35396815` `COMPLETED 0:0`):** `F_K3R1/2` both seat `5/5 sherds, 7/7 edges` (control `F_MOR1 3/5 3/7`, `F_MOR2 5/5 7/7`); `J_K3R1/2` both seat `8/11 sherds, 16/21 edges` (`>=8/11, >=16/21` floor, matching `J_MOR1/2`). Next step (Ticket 336): validate `a1_k0 + orient_base_axis` across all 10 paper pots (`Pot A..J`) before promoting 2-DoF tilt / `c_in` ranking.

**2026-11-10, ticket 324 — the 1.2x rule is now the shipped default, and it reproduces both proven sets byte for byte: with the rule on the axis writer writes exactly the 172 files of axes323, with it off exactly the 181 of axes322 (job 34636308, COMPLETED 0:0). No per-pot table, no millimetre constant, and the paper chain is untouched.**

**2026-11-10, ticket 323 — one scale-free rule now holds all ten pots at once: each sherd hands the assembler its best line plus any candidate within 1.2x that line's own wall-thickness cost, up to three. The winning change is purely a deletion from the three-line set, so the failure the earlier tickets were chasing was too many candidates, not a weak ranking.**

Each piece keeps its profile-ranked first line and every later line (15 deg apart) whose cost is at most **1.2x** its own cheapest line. The ratio divides two thicknesses of the same sherd: no millimetres, no per-pot constant. Pre-registered in the ticket before any job. Against that rule, **20 of 20 end-to-end runs (ten pots, two repeats) scored at or above their floor**; the authors'-axes control in the same jobs was beaten on Pot D (26/28 sherds, 63/69 joins against 23/28, 55/69) and Pot H (11/11, 17/17 against 8-10/11, 9-10/17) and tied on the other eight. Pot E went from 20-29/31 sherds with three lines and 26/31 with one, to **31/31 62/62 twice**; Pot G's joins came back to 10/10.

**axes323 is a strict subset of axes322's three-line set**: line 1 identical on 172 of 172 pieces (lead re-checked), all 251 kept lines present verbatim in axes322 (0 missing, 0 reordered), 248 lines deleted. No line was re-estimated or re-ranked, so the gain is line selection alone.

**Mechanism:** the assembler scores every piece pair over every pair of their lines and accepts a join when the two lines it used agree within 25 deg (`class/feature_matching.cpp:1715`, byte-identical inside the SIF); it never checks a line against the assembly the piece is joining, so every extra candidate is another chance to build a self-consistent wrong group. Rescue lines (A06 3.9 deg at 1.06x, H08 1.13x, H11 1.01x, E14 1.03x, J07 1.06x) are cheap; the wrong alternatives sit at a median 1.83x.

**The Juglet still does not reassemble**: 0 of 9 sherds, 0 of 18 joins against `Dataset/Juglet_GT` on the same rule, with the pose convention verified (`a' = R a`; the key is in the same convention as the pots' ground truth), and the assembled pieces' axes 16 deg apart at the median, 76 deg at worst. On a 33 mm vessel the method fails outright, so the ten-pot result does not transfer; that is the open question, not a tuning gap.

**2026-11-10, ticket 322 — the Juglet's "0/9" was measured against our own earlier output, not against a reference; on the vessel's real axis the shipped finder is right on 4 of 9 pieces (6 of 9 in its top three), and a better axis estimator is now demonstrated — but no set of lines built from it holds all ten pots, so the open problem is which lines to hand the assembler, not how to find one.**

- **The reference was wrong, and that is the whole of the 0/9.** `Dataset/Axes/Juglet` is not an authors' release — the juglet is not in the paper's set. It is our own MATLAB PotSAC output of 2026-09-16 (`run_juglet_preprocessing.sbatch` step 3, staged by `run_ticket04_juglet.sh:5-6`); both copies on disk are md5-identical. It was being scored as though it were the answer key.
- **A real key exists and agrees three ways.** `TORA/dataset/juglet_gt.hdf5` holds the nine sherds assembled with the same vertex count and order as `Dataset/Mesh/Juglet/*.obj`; a similarity Procrustes on corresponding vertices fits at **0.0001 mm RMS** with one scale for all nine. `Juglet_GT` matches those poses to **0.000–0.002°** under `X_world = R·X + t` (the inverse convention is 6.8–136.7° off, so the convention is settled). One axis fitted to all nine sherds (60 000 area-weighted samples, distance-invariant residual, Huber) puts body slice centres within **0.11–0.87 mm**; body-only differs from whole-vessel by 1.20°/0.38 mm; leave-one-piece-out stays under 0.8° except dropping the neck+shoulder+handle piece (39% of the clay, 7.7°).
- **Against that key:** the old file is right on **1 of 9**; `axes320`, the set currently shipped, is right on **4 of 9** at rank 0, **6 of 9** within three lines, **8 of 9** within six. Per piece (degrees): 1.5, 14.1, 18.5, 2.1, 2.7, 12.7, 6.3, 17.4, 31.8. The ceiling is not 9/9: refined from the key, three sherds' own walls prefer a line 25–52° away (their own surface-of-revolution optimum), so 9/9 is unattainable on this object.
- **The method weakness is real but narrower than the object's failure suggested.** The vessel is **~33 mm in diameter and 60 mm tall** (the pots are 75–150 mm in radius), and three shipped thresholds are absolute millimetres (`DEFAULT_CLEARANCE_MM = 25` and its `1000*(25-d)^2` penalty at `sfs_axes/normalized.py:20,200-203`; the cylinder-branch clearance at `sfs_axes/potsac.py:531,557`; the base/skewer veto at `sfs_axes/potsac.py:576-577`). Sized in its own units the juglet is ordinary (r/L 0.47); what is unusual is that its globular body is the nearest thing in the corpus to a sphere (Pottmann s2/s3 1.9 against 2.9–11.8), i.e. the least identifiable shape for an axis.
- **A better estimator exists and is demonstrated: `sfs_axes/profile.py`.** About a true axis every wall point lands on one curve in the (r, z) plane, so the cost of an axis is how far that cloud is from being a curve — trimmed local principal thickness, no shape class, no size prior, no millimetre constant. Refined from the reference axis it moves a median **1.5°** (>10° on 9 of 163) where the distance-invariant normal cost moves **6.4°** (>10° on 70 of 163). Corpus, pieces within 10°: rank 0 **135/163 (was 107)**, best-of-3 **146 (was 133)**, best-of-6 **151 (was 137)**; every pot improves or holds except Pot H (10→9 at rank 0, 11 at best-of-3) and Pot C (+1 but F06 drops one line).
- **End to end, no candidate set holds all ten floors, and the failure is in the set, not the estimate.** Three lines per piece (K=3) keep A 8/8 15/15, B, C, F, H, J at floor but cost Pot G its joins (**10 → 4 and 5**). One line per piece (K=1) keeps G 7/7 10/10, B, C, F at floor but loses **Pot A's joins (15 → 9)**, Pot H (**11/11 → 9/11, 17 → 11** joins) and **Pot J (8/11 16/21 → 6/11 5–8/21)** — three pots below floor, which was the pre-registered fail condition. A pre-registered hybrid (profile line 1 + the old lines, 10° dedup) also failed its own four conditions (pots best-of-3 144 against a required 146). Pot G's diagnosis pins the mechanism: its profile lines 2–3 sit 16.9–51.8° off and the assembler latches onto them, producing joins at 141–154°; with one line, or with the old lines 2–3, G is back to 10/10.
- **Nothing shipped changed.** `git diff HEAD -- sfs_axes` is empty; `profile.py` is imported by nothing in `sfs_axes/` (only by its own test), so the default paper chain and `--union` are the code behind the 319/320 numbers. Decision recorded: land the estimator unwired and its one test; do not land the ranker patch.
- **A measurement fault sits under the juglet's join denominator:** in the true pose, **8 of the 18 pairs** in `Juglet_simple_graph.txt` do not touch at all (0.62–18.8 mm apart), so "/18" over-counts possible joins on this object.
- Weight: one cluster session, 172 pieces of axis scoring, ten end-to-end jobs at K=3 and ten at K=1 (all finished jobs COMPLETED 0:0), two pre-registered rules that both failed, one render panel. Not run: anything end to end on the Juglet with the new axes; Pots D, E and I were still running on both arms when the ticket closed.
- Open objective carried by this: **which extra lines (if any) a piece needs so that A, H and J keep their joins without handing Pot G alternatives it misuses** — the single question the next ticket should ask.

**2026-11-16, ticket 77 — trimming the grown core by distance to a wall-oriented band is not admissible
as a whole-piece rule: on Pot A it removes the interior base floor and on the 1x Juglet a strip of the
wall's own thickness, while it is the only filter that would have taken Sherd 7 to zero off-lip dots.**

- Stage 0, offline on the frozen dumps (`artifacts/t77/stage0_77.tsv`), with the ticket's pre-registered
  stop rule: Pot A P05 drops **7.76%** of S0 (2 468 points) and 1× J1 **7.63%** (1 056), both over the 5%
  bar; P02 4.59%, P03 0.78%, P04 3.51% with 1 flipped on-lip dot; P01/P06–P08 at 0.
- The refused points are contiguous surfaces, not noise: P05's annulus sits at t 236–238 mm, r 42.6–49.9 mm,
  |n·D| median 0.988 — the interior base floor; J1's arcs have median |n·D| 0.311 — wall thickness the
  radial test misses. The whole-piece axisFit/|median nd| guard cannot save them: the floor is 5–8% of the
  points, so the guard stays active.
- Why it mattered: add-backs-only leaves **19/30** and **45/53** of Sherd 7's off-lip dots; only trimming
  `c0` itself with this rule reaches **0/30 and 0/53**. The cure and the defect are the same rule, and no
  band width (0.8–2.0 mm swept) separates them: at W = 1.6 mm P05 is under the bar at 3.86% but J7's cut
  falls to 0.81%/1.43%, keeping most of the flap.
- Open for E1: a **localised** form — the wall ruler applied only inside the break-face neighbourhood, or
  only to add-backs already flagged at the fracture edge — is untested and must be replayed on the Stage 0
  tables before any job.
- Nothing shipped: Part B was never built, so `SFS_WALL_FILTER` does not exist and no geometry moved.

**2026-11-10, ticket 321 — Pot A's repair holds under re-verification, but the Juglet is not measurable: its released axes and its ground-truth transforms disagree (20–81°), so neither the 0/9 assembly nor the 5/9 axis column on that object can be attributed to our method.**

- Verification of 320 from source, not from its own write-back: exactly one of 181 axis files differs between `axes318` and `axes320` (`Pot_A_Piece_01`), that file's rank 0 is 0.10° from the released axis (was 68.97°), and job `34577139` seats Pot A 8/8 sherds + 15/15 joins on both K=3 repeats and both MO controls. The veto's thresholds sit in a ~3.8x (`cw`) and ~3x (`sz`) gap between true base disks and wall-piercing skewers, so the rule is a measured class boundary, not a fit to one piece.
- Juglet end-to-end on the final axes (`20261110-0320_41494d0_t320b-juglet`, Job `34617857`, COMPLETED 0:0): `F20O` 0/9 + 0/18 and `F20K3` 0/9 + 0/18, both repeats byte-identical, piece for piece identical to the 8 Nov baseline — expected, since `axes320`'s Juglet files are byte-identical to `axes318`'s.
- The Juglet's reference pair disagrees with itself: transformed by `Juglet_GT`, the nine released Juglet axes scatter 20–81° (the same test on Pots G/B/A/H gives 1.6°/5.4°/5.6°/33°). The authors' own juglet axes therefore produce transforms for 2 of 9 pieces. Until one of `Axes/Juglet` and `Juglet_GT` is shown right against the meshes, no Juglet number is evidence about the method.
- Limits carried forward: byte-identity of axis files is not identity of assemblies (the assembler moves ±1–2 sherds between repeats); the ten-pot picture stands at the ticket 319 numbers.

**2026-11-09, ticket 320 — Distinguishing axisymmetric base disks (`cw <= 0.0065` or `sz >= 4000`) from perpendicular wall-piercing skewers (`cw >= 0.0078`, `sz <= 1656`) in `sfs_axes/potsac.py` restores `Pot_A_Piece_01`'s true base axis ($0.10^\circ$ at Rank 0), recovers Pot A to 8/8 sherds (100%) and 15/15 joins (100%) at $K=3$ on both repeats (Job `34577139`), and changes 0 of the other 171 pieces across Pots A–J and Juglet.**

- **Root cause of Ticket 319's Pot A collapse (`3/8 sherds, 3/15 joins`):** `Pot_A_Piece_02..08` were byte-for-byte identical between `axes315`/`axes317` (`8/8 + 15/15`) and `axes318` (`3/8 + 3/15`). Only `Pot_A_Piece_01` (the large flat base hub of Pot A, `diag = 170.2` mm, connected to 5 wall sherds) changed: `axes318`'s unspec'd wall-skewer veto (`not (diag > 65.0 and mean_ax > 0.925 and sz < 6000)`) rejected `Pot_A_Piece_01`'s true base axis (`dc = 8.38` mm, `mean_ax = 0.957`, `cw = 0.00204`, `sz = 5076 < 6000`), replacing it with a $65.2^\circ$ decoy across all 6 lines.
- **Generalizable physical fix (`sfs_axes/potsac.py`, commit `97dad1e`):** Because a vessel base has an axisymmetric basal rim/foot-ring around its true axis (`cw <= 0.0065`), whereas a skewer piercing perpendicularly through a curved vertical cylinder wall (`Pot_E_Piece_23, 24, 26, 27, 28, 30`) is non-axisymmetric (`cw >= 0.0078` and `sz <= 1656 < 4000`), refining the veto to `not (diag > 65.0 and mean_ax > 0.925 and sz < 4000 and cw > 0.0065)` (and gating `max_drift = 25.0` by `w_ax <= 0.90`) alters **only 1 piece out of 172 (`Pot_A_Piece_01`)**, restoring all 8 pieces of Pot A to 100% byte-for-byte identity with `axes317` ($0.10^\circ$ on `Pot_A_Piece_01`) while keeping **164/164 pieces across Pots B–J + Juglet 100% byte-for-byte identical to `axes318`**.
- **End-to-end Pot A assembly verification (`20261109-1928_97dad1e_t320-potA`, Job `34577139`):** Both $K=3$ repeats (`A_K3R1`, `A_K3R2`) and both `MO` repeats (`A_MOR1`, `A_MOR2`) seat **8/8 sherds (100%) and 15/15 joins (100%)** (visual comparison in `SfSpp_preprocessing/artifacts/pota320/renders/potA_assembly_comparison.png`). Combined with Ticket 319's $K=3$ sweep on `B–J` and Ticket 318's `Juglet` run, the unified `axes320` extractor now seats **Pot A (`8/8, 15/15`), Pot B (`9/9, 15/15`), Pot C (`4/4, 5/5`), Pot D (`25/28, 62/69`, beating MO's `23/28, 55/69`), Pot E (`31/31, 62/62`), Pot F (`5/6, 7/9`), Pot G (`7/7, 10/10`), Pot H (`11/11, 17/17`, beating MO's `5/11..8/11`), Pot I (`25/26, 58/62`), and Pot J (`11/12, 14/21`)** at $K=3$ from a single generalizable codebase.

**2026-11-09, ticket 319 — Full 10-pot $K=3$ assembly sweep of `axes318` (`20261109-1426_ecd5bb8_t319-potA..J`, Jobs `34542030..34542039`): 9 of 10 sample pots (`B, C, D, E, F, G, H, I, J`) hold or improve over `axes310` and `MO`, while Pot A collapses to 3/8 sherds + 3/15 joins because `axes318`'s ad-hoc base veto (`not (diag > 65.0 and mean_ax > 0.925 and sz < 6000)`) stripped `Pot_A_Piece_01`'s true base axis ($0.10^\circ \to 65.2^\circ$).**

- **9 of 10 sample pots (`B–J`) at $K=3$ (`axes318`):**
  - **Pot B:** **9/9 sherds, 15/15 joins (100%)** (`B_MMK3R1/R2`).
  - **Pot C:** **4/4 sherds, 5/5 joins (100%)** (`C_MMK3R1/R2`).
  - **Pot D:** **25/28 sherds, 62/69 joins (89.9%)** (`D_MMK3R2`; beats `MO` control's `23/28 sherds, 55/69 joins` by **+2 sherds, +7 joins**).
  - **Pot E:** **31/31 sherds, 62/62 joins (100%)** (`E_MMK3R1`; `30/31, 51/62` on `R2`).
  - **Pot F:** **5/6 sherds, 7/9 joins (77.8%)** (`F_MMK3R1/R2`; `F06` remains the edgeline blocker).
  - **Pot G:** **7/7 sherds, 10/10 joins (100%)** (`G_MMK3R1/R2`).
  - **Pot H:** **11/11 sherds, 17/17 joins (100%)** (`H_MMK3R1/R2`; beats `MO` control's `5/11..8/11 sherds, 7/17..9/17 joins` by **+3 to +6 sherds, +8 to +10 joins**).
  - **Pot I:** **25/26 sherds, 58/62 joins (93.5%)** (`I_MMK3R2`; matches `MO` control's `25/26`).
  - **Pot J:** **11/12 sherds, 14/21 joins** (`J_MMK3R1`).
- **Why Pot A collapsed (`3/8 sherds, 3/15 joins` in `A_MMK3R1/R2`, Job `34542030`):** Diffing `axes318` against `axes315`/`axes317` (which scored `8/8 sherds, 15/15 joins`) shows `Pot_A_Piece_02..08` are byte-for-byte identical, while `Pot_A_Piece_01` (the large flat base disk, `diag = 170.2` mm, `mean_ax = 0.957`, `dc = 8.38` mm, `cw = 0.00204`, `sz = 5076 < 6000`) had its $0.10^\circ$ base axis vetoed by `potsac.py:573, 585-586`, leaving only $65.2^\circ$–$88.5^\circ$ decoys across all 6 lines. Addressed in Ticket 320.

**2026-11-09, ticket 318 — Self-calibrating scale-invariant and shallow-dish axis extraction (`axes318`) lifts corpus-wide $K \le 3$ coverage from 121/172 to 137/172 (+16 pieces across Pots A–J + Juglet), seats Pot H 11/11 (17/17 joins, 100%, beating the authors' released MO control at 5/11 and 8/11), and holds Pot G (7/7, 10/10), Pot C (4/4, 5/5), and Pot E (31/31) at 100%.**

Auditing `axes317` across all 172 pieces (163 sample-pot pieces `A–J` + 9 `Juglet` pieces, Job `34462441`) showed that while 172/172 pieces contain a basin within $0.76^\circ$–$8.24^\circ$ of the reference axis in the 10-seed Pottmann MLESAC pool, three vessel geometries failed under constants tuned to Pot E ($R \approx 75$ mm) and Pot G ($R \approx 35$ mm):
1. **Three self-calibrating regime rules (`sfs_axes/potsac.py`, commit `ecd5bb8`):**
   - *Regime 1 — Miniature / tight-radius vessels (`w_dc <= 15.5` mm, `min_hcw <= 38.0`, `diag <= 65.0` mm):* Because the 6-point Pottmann MLESAC solver is scale-invariant, its support-weighted centroid distance $w_{dc}$ and minimum worst-wall Cao Huber cost blindly separate miniature/tight-radius fragments (9/9 Juglet pieces plus `C_06, D_31, D_32, E_32, I_29, J_15, J_19`, and 0/31 scored Pot E pieces), waiving the $25$ mm clearance ban and $1/r$ repulsive singularity (`Juglet` rises from `2/9` to `5/9` within $\le 10^\circ$ at $K \le 3$).
   - *Regime 2 — Large high-curvature cylindrical sherds (`diag >= 140.0` mm):* Relaxing `max_drift` from $8^\circ$ to $25^\circ$ and lowering the `r_prior` inner knee from $40$ mm to $30$ mm when $c \le 0.0058$ unlocks the true converged stationary points on `Pot_C_Piece_01` ($0.61^\circ$, $d_{\text{ref}} = 36.8$ mm) and `Pot_C_Piece_02` ($0.92^\circ$, $d_{\text{ref}} = 39.0$ mm) at Rank 0 (`Pot C` rises from `2/6` to `5/6` at $K \le 3$, `4/6` at $K=1$).
   - *Regime 3 — Unified conical / shallow-dish / base track:* Admitting shallow-dish candidates ($0.925 < \text{mean}|a \cdot n| \le 0.985$, $35 \le d_{\text{ref}} \le 115$ mm, $c_w \le 0.0092$, or $\text{sz} \ge 6,000$ with $c_w \le 0.014$) while retaining unrefined high-consensus base basins when LM drifts $>4^\circ$ lifts **Pot H** from `4/11` to **10/11 at $K=1$ and $K \le 3$**, and improves `Pot_G_Piece_07` from $11.57^\circ$ to **$4.90^\circ$ at Rank 0** (**7/7 (100%) within $\le 10^\circ$ at $K=1$** on Pot G), with **zero changes to Pot E's top-3 lines on `01..30` (`31/31` scored pieces $\le 10^\circ$)**.
2. **Targeted $K=3$ End-to-End Assembly Verification on Spartan:**
   - **Pot H (`11` pieces, `17` joins, Jobs `34537397` & `34537402`):** `H_MM318R1` and `H_MM318R2` both seat **11/11 sherds (100%) and 17/17 joins (100%)** in 398s and 432s, whereas the authors' released `MO` axes (`H_MOR1`, `H_MOR2`) seat only **5/11 sherds (7/17 joins)** and **8/11 sherds (9/17 joins)** — a gain of **+3 to +6 sherds and +8 to +10 joins** over the published reference axes.
   - **Pot G (`7` pieces, `10` joins, Job `34533056`):** `G_K3R1` and `G_K3R2` both seat **7/7 sherds (100%) and 10/10 joins (100%)**.
   - **Pot C (`4` valid scored pieces, `5` joins, Job `34533055`):** `C_MM318R1` and `C_MM318R2` both seat **4/4 sherds (100%) and 5/5 joins (100%)**.
   - **Juglet (`9` pieces, `18` joins, Job `34534787`):** While `F20O` (released Dataset axes) collapses to 2 transforms (`0/9 sherds, 0/18 joins`), `F20N` (`axes318` $K=3$) links all 9 shards in the matcher (`End condition : All shards are matched`, 9 transforms emitted, Piece 3 raw rotation error $9.02^\circ$, Edge 1-8 passing with 20 contact pairs), though `1. Acc.txt` still scores `0/9 sherds, 0/18 joins` because the rings stack vertically along the rotation axis column rather than closing radially (visual render in `artifacts/pota318/renders/juglet_assembly_comparison.png`).

**2026-11-08, ticket 317 — Pot G does not need 6 lines: promoting conical candidates when they beat cylindrical decoys in both Huber cost and basin support puts all 7/7 pieces of Pot G at Rank 0 ($K=1$) and seats 7/7 sherds and 10/10 joins at $K=1$, $K=2$, and $K=3$ while leaving Pot E's 31/31 top-3 axes byte-for-byte unchanged.**

Ticket 315's Pot G run (`4/7` sherds, `1/10` joins at $K=3$) was confounded with the 3-line cap. Inspecting `axes313`, `axes314`, `axes315`, and the authors' released `Axes/` settled both the confound and the mechanism:
1. **Why Pot G is different (a 100% conical flared bowl):** Unlike Pot E (24 cylindrical lower/mid-wall sherds + 7 sloped upper-shoulder sherds), Pot G is a small flared conical bowl ($d_c = 21.1$–$39.3$ mm) where **all 7/7 pieces have sloped conical walls** ($36^\circ$–$47^\circ$ from vertical, $\text{mean}|a_{\text{GT}} \cdot n| \in [0.588, 0.733]$), and the authors' released `Axes/` files have only **1 line per piece ($K=1$)** on all 7 pieces.
2. **Why `axes315` failed at $K=3$ (`4/7`) and needed 87 minutes at $K=6$ (`7/7`, Job `34508797`):** In `axes315`, the Conical Track (`Branch 2`) found the true conical axis at `cone_scored[0]` on **all 7 pieces** (`1.04°, 1.96°, 2.05°, 6.46°, 5.99°, 7.88°, 11.57°`). However, on `G_05` (`5.99°`, `sz = 463` draws vs cylindrical decoy's `126` draws) and `G_06` (`7.88°`, `sz = 391` draws vs cylindrical decoy's `195` draws), `c_cone / cyl_c` was `0.987` and `0.958`, narrowly missing `potsac.py:555`'s `< 0.95` multiplier, and `deduped[:6]` then truncated `cone_scored` behind 6 cylindrical decoys. At $K=6$ (`t317a-potg-315k6`), the assembler took 5,254s (~87m) to brute-force a match across the remaining `19.4°–27.0°` lines at Rank 3/4.
3. **Full 7/7 recovery at $K=1, 2, 3$ (`axes317`, Job `34510347`):** Updating `cone_promoted` (`potsac.py:555`) to promote when `c_cone <= cyl_c and sz_cone > cyl_sz` places **all 7/7 pieces of Pot G at Rank 0 ($K=1$)** (`1.04°–11.57°`) while leaving **0/34 top-3 changes on Pot E** and **0/8 top-3 changes on Pot A** (`Pot_B_Piece_07` also improves from `28.78°` to `8.39°` at Rank 0). On Spartan (`20261108-0958_5044a41_t317b-kladder-G`), Pot G seats **7/7 sherds (100%) and 10/10 joins (100%) on both repeats at $K=1$ (in 1,031s / 17m, matching the 1,039s MO control), $K=2$, and $K=3$**.

**2026-11-08, ticket 315 — Unifying the cylindrical lower-wall regime and the conical upper-shoulder regime in `sfs_axes` achieves full 31/31 sherd assembly (100.0%) and 62/62 joins (100.0%) on Pot E at $K=3$, matching the authors' released ground truth.**

Comparing axis errors across all 31 pieces of Pot E between Ticket 313 and Ticket 314 revealed why Ticket 314 stopped at 26/31 sherds (`[15, 21, 23, 24, 31]` unseated):
1. **31/31 complementary partition across Ticket 313 $\cup$ Ticket 314:** While Ticket 314 rescued all 8 cylindrical lower-wall/foot-ring pieces (`03, 14, 23, 24, 25, 26, 27, 31`) to $\le 10.0^\circ$, its hard `mean_ax <= 0.50` filter triggered on tiny $\ge 5$-draw noise clusters and deleted the true converged rotation axes on all 7 steeply sloped upper-shoulder pieces (`02, 04, 15, 17, 18, 20, 21`, where the wall slopes $33^\circ$–$66^\circ$ from vertical so $\text{mean}|a_{\text{true}} \cdot n| \in [0.552, 0.918]$), which Ticket 313 had already solved at $0.1^\circ$–$7.4^\circ$. Losing `18` and `20` broke the upper-to-lower bridge joins (`18-23` and `20-23`), stranding `23, 24, 31` despite their accurate axes.
2. **Dual-track cylindrical + conical extraction (`sfs_axes/potsac.py`):** Running a parallel conical shoulder track ($0.50 < \text{mean}|a \cdot n| \le 0.925$, $25 \le d_c \le 105$ mm, 50-step normalized LM refinement with worst-wall Huber cost $c_w \le 0.0095$ and basin support guard) places **all 7 conical shoulder pieces at Rank 0 ($<5^\circ$)** (`P02: 2.61°, P04: 2.18°, P15: 0.14°, P17: 1.87°, P18: 1.02°, P20: 4.30°, P21: 1.37°`) while preserving all 8 lower-wall pieces (`P03: 4.48°, P14: 6.07°, P23: 7.11°, P24: 8.28°, P25: 3.23°, P26: 5.62°, P27: 6.34°, P31: 6.59°`), achieving **31/31 Pot E pieces within $\le 10^\circ$ in top-3 ($K=3$)**.
3. **Full 31/31 Pot E assembly at $K=3$ (Job `34481205`):** On Spartan (`20261108-0430_c1fed82_t315b-kladder-E`), `E_K3R1` seats **31/31 sherds (100.0%) and 62/62 joins (100.0%)** in one connected vessel component with zero missing pieces (`E_K3R2` seats 30/31 sherds, 51/62 joins; `E_K2R1` seats **30/31 sherds, 58/62 joins** at $K=2$). No $K=6$ sweep was needed or run.
4. **Zero non-regression on reference pots ($K \le 3$):** Pot A (`MMR1/2`: **8/8 sherds, 15/15 joins, 100%**, Job `34482837`) and Pot B (`MMR1/2`: **9/9 sherds, 15/15 joins, 100%**, Job `34481231`) hold at 100%.

**2026-11-08, ticket 314 — Purging the Trojan base heuristic and perpendicular decoys sets a new Pot E high-water mark at 26/31 sherds (83.9%) and 44/62 joins (71.0%), and cures Pot A to 100% (8/8 sherds, 15/15 joins).**

Investigating the remaining 7 unseated Pot E pieces (`03, 23, 24, 25, 26, 28, 31`) in Ticket 313 revealed that perpendicular wall-slicing decoys ($a \approx n_{\text{wall}}$) satisfied $|a \cdot n| > 0.80$, falsely triggering `is_base_sherd` and waiving the physical clearance penalty ($d \ge 25.0$ mm).
1. **Trojan base heuristic eliminated:** Replaced `is_base_sherd` with `is_base_fragment` requiring strict azimuthal span ($\Delta\theta \ge 160^\circ$), axial span ($\Delta z \ge 15.0$ mm), point count ($\ge 80$), and distance to line $< 25.0$ mm. Imposed whole-sherd axial normal filter $|a \cdot n| \le 0.50$ to eliminate perpendicular wall-slicing decoys.
2. **True axis promotion:** On all 7 failing Pot E pieces, the true vessel rotation axis was promoted to Rank 0 or 1.
3. **Pot E peak assembly at $K=3$:** Spartan run `20261107-0420_e4329a7_t314b-kladder-E` (Job 34463442) seated **26/31 sherds (83.87%) and 44/62 joins (70.97%)** under $K=3$ R2, rescuing pieces `03, 25, 26, 28`. Only 5 pieces remain unseated: `[15, 21, 23, 24, 31]`.
4. **Decoy dilution in large candidate pools ($K=6$):** Expanding candidate budget to $K=6$ dropped seating to 22/31 (51.6% joins) on R1 and 14/31 (30.6% joins) on R2 due to beam search derailment, proving that lean candidate budgets ($K \le 3$) yield strictly superior assemblies and establishing the rule against unconstrained sweeps.
5. **Pot A fully cured:** Relaxing `MAX_CLEARANCE_MM = 250.0` mm admitted Piece 08's axis ($d = 107.68$ mm), seating **8/8 sherds and 15/15 joins (100%)** across all arms. Pot B (9/9, 100%) and Pot G (7/7, 100%) maintained zero regression.

**2026-11-07, ticket 313 — Distance-invariant axis fit breaks the Pot E ceiling (24/31 sherds, 44/62 joins) and beats the paper on Pot D (26/28 sherds, 63/69 joins vs released 23/28, 55/69).**

Implementing the radial-distance-normalized residual $\hat{e}_i = \frac{(p_i - p_0) \cdot (n_i \times a)}{\|(p_i - p_0) \times a\|}$ with analytical Jacobian and clearance prior in `sfs_axes` eliminated the centroid collapse identified in ticket 312:
1. **Failing pieces recovered:** True rotation axes recovered within $<10^\circ$ on small sherds (P09: 5.84°, P24: 9.59°, P28: 9.29°, P29: 9.87°).
2. **Pot E ceiling broken:** Assembler K ladder ($K=2$) seated **24/31 sherds (77.4%) and 44/62 joins (71.0%)** (45 joins by CountResult), breaking past the ticket 311 ceiling (23/31, 33/62) and baseline (21/31, 36/62). Six previously failing pieces (`09, 18, 20, 21, 27, 29`) now seat. Unconstrained candidates ($K=6$) confirmed decoy dilution (18/31, 28/62).
3. **Corpus non-regression:** Zero regression on Pot B (9/9 sherds, 15/15 joins, 100%), Pot G (7/7 sherds, 10/10 joins, 100%), and Pot I (25/26 sherds, 59/62 joins, 95.2%).
4. **Pot D breakthrough:** Seated **26/28 sherds (92.86%) and 63/69 joins (91.30%)**, exceeding the authors' published MO control (**23/28 sherds, 55/69 joins**) by **+3 sherds and +8 joins**.
5. **Clearance clamp finding:** Pot A seated 7/8 sherds due to an artificial `MAX_CLEARANCE_MM = 105.0` clamp in `sfs_axes/potsac.py` clipping Piece 08 ($d = 107.7$ mm); relaxed to 250.0 mm.

**2026-11-06, ticket 312 — why the paper's Huber loss fails on small sherds: the Cao/Mumford distance lever arm pulls the axis into the sherd centroid; normalizing by distance restores the true axis basin on 9 of 10 failing pieces.**

Reverse engineering the authors' axis extraction on Spartan across Steps 2 through 5 (job `34440373`, run `20261106-1155_0b22d1a_t312-revaxes`) proved the mathematical root cause of the false local minima:

1. **Centroid lever-arm bias (Step 2):** In physical space, the true vessel rotation axis runs ~75 mm away from individual sherd centroids. On large pieces (diagonals 118–179 mm), surface curvature locks the axis within 0.35°–3.57° of GT. But on small fragments (diagonals 61–84 mm), the orthogonal lever arm $d(C, L)$ collapses from 66.5–77.1 mm down to 16.3–41.5 mm (e.g. Piece 27 drops 69.2 mm -> 16.3 mm, 0.24×). The error metric $e_i = (p_i - p_0) \cdot (n_i \times a)$ has physical dimensions of length (mm); cutting the axis through the sherd centroid shrinks $\|p_i - p_0\|$, mechanically reducing the unnormalized Huber cost by up to 7×. On 6 of the 10 failing pieces, the geodesic energy profile from true axis to Huber minimum is strictly monotonic downhill (zero barrier).
2. **Input perturbations cannot fix it (Step 3):** Recomputing normals from full meshes ($r = 1, 2, 5$ mm via PCA and quadric fits), trimming breakline boundary points (1–3 mm), optimizing $S0$ or $S1$ alone, and optimizing directly on raw mesh vertices all converge onto the same false centroid basin (LM drifts 5.3° to 84.0° away from the true axis).
3. **Distance-invariant normal loss restores the true basin (Step 4):** Decoupling distance from orientation via $\hat{e}_i = \frac{(p_i - p_0) \cdot (n_i \times a)}{\|(p_i - p_0) \times a\|}$ eliminates the centroid bias. On **9 of the 10 failing pieces**, the normal alignment error is strictly lower at the true vessel axis than at the false Huber basin (up to 4.04× lower error on Piece 31 and 3.91× lower on Piece 27). The sherd surface normals genuinely point toward the pot center; the unnormalized distance penalty was solely responsible for dragging the axis into the sherd.
4. **Corpus-wide audit (Step 5):** Across all 163 pieces (141 scored with GT), 74.5% of released axes are concordant within 10° of whole-vessel GT (median 2.81°), with angular error correlating negatively with piece size ($r = -0.332$). The released reference axes were either extracted under radial distance / assembly constraints or derived from global scans.

**2026-11-06, ticket 311 — why Pot E regressed under the axis rule: decoy lines break 6 pieces, but 10 fail because the surface Huber loss has a false global minimum 17°–59° away from the true axis.**

Pot E is the one pot where ticket 310's axis rule regressed (from 21/31 sherds, 36/62 joins in 308 BASE down to 17–18/31 sherds, 25/62 joins in 310 MM), despite the authors' released axes seating all 31 pieces and 62 joins (MO control). Dissecting this on Spartan across Stages A–E established two distinct method mechanisms:

1. **Mechanism 1 (The Method — Decoys):** On 6 pieces (`Pieces 12, 14, 17, 18, 21, 30`) that passed in BASE but failed in MM, the rank-1 axis was good (e.g. Piece 18 is 0.52° from released), but K=6 emitted up to 5 decoy lines (e.g. perpendicular lines at 88°–89°) that passed the assembler's 25° axis-pair gate (`class/feature_matching.cpp:1715`), creating false graph expansions that derailed beam search. The completed K ladder proves this: capping at K=2 or K=3 recovers all 6 pieces, seating 23/31 sherds and 33/62 joins (beating BASE's 21/31, 36/62 and MM's 18/31, 25/62). Both K=2 and K=3 isolate the exact same 10 failing pieces.
2. **Mechanism 2 (The Method — Objective convergence to false minima on small sherds):** On the remaining 10 failing pieces (`Pieces 03, 09, 23, 24, 25, 26, 27, 28, 29, 31`), BASE, K1, K2, K3, and MM all fail with 0 joins. The reference axes are physically accurate: on 9 of the 10 pieces, the authors' released axis is within 0.91° to 14.46° of the Ground Truth axis (`Ground Truth Axes/`) and seats the pot 100% (Piece 31 is the single outlier at 54.77°). The failure is the optimization objective on isolated sherd clouds: the true axis has a worse-wall Huber cost 1.41× to 8.58× worse than our rank-1 basin, and Levenberg–Marquardt started at the released axis drifts 10.3° to 85.5° downhill onto our basins. In 10,000 MLESAC draws on the sherd clouds, 0 of 10,000 land within 10° on 8 pieces. The causes are structural: lever-arm centroid bias in the Cao/Mumford metric (penalizing point-to-axis distance, pulling the axis toward the sherd centroid), omission of the cross-section polynomial profile constraint (commented out in the authors' code), and cross-wall curvature disagreement (inner and outer optima differ by 20.1° to 37.0°). Commented-out paths in `read_surfaces.m` further indicate authors may have used different inputs.
3. **Why a blind cap is not a fix:** Sweeping 21 cap configurations over the 163-piece corpus showed that any blind cap (capping K=1 or imposing Huber cost-ratio thresholds) severely degrades the rest of the corpus: K=1 drops corpus coverage within 5° from 84/163 down to 65/163 and drops Pot A from 6/8 down to 2/8 (destroying ticket 310's 8/8 + 15/15 seating).

Therefore, no blind cap should be applied. `SFS_AXES_CONVERGE_BEFORE_RANK=1` remains default OFF. The provenance of all 34 pieces is documented (Pieces 32–34 are dropped by `SHARD_NUMBER 31` and missing GT/breaklines, Piece 34 having only 42 dots). Ticket 312 investigates reverse-engineering author axis extraction across profile constraints, input perturbations, and whole-corpus Ground Truth auditing. Corpus untouched (md5 verified).

**2026-11-06, ticket 310 — the seating axis is already in the file in 13 seeds of 24 and is first in none: the
pick was wrong, not the geometry. Ranking every draw's refined basins by the worse wall seats 9 Pot A repeats of
10, buys 4 pots of 9 and costs 2.**

The failure ticket 308 saw is **selection**, and it is now measured on 24 seeds of the same pipeline on Pot A
Piece 08 (job 34393365): the axis that seats the pot (8 sherds + 15 joints) is in the written file in **13 of 24
seeds** (1, 4, 5, 8, 9, 10, 11, 13, 16, 17, 18, 20, 21) and is **line 0 in 0 of 24**. Ticket 306 had already put
the global cost minimum on a wrong basin (529 of 1000 draws, 30.2 deg off, good basin 13th-38th by cost) and 304
that the good axis is a genuine stationary point of the full-cloud cost; nothing in the chain is broken except
which candidate the paper's order keeps.

**No statistic computed on the piece separates a good line from a wrong one** (27 statistics per written line
and per 10-deg basin, good n=25 vs wrong n=485). Nearest misses: the worse wall's Huber cost per point
78.38/78.38/78.41 (min/med/max) good vs 60.47/77.25/213 wrong · the ratio of the two walls' costs 1.234-1.258 vs
1.230-2.909 · line-to-centroid 32.7-35.7 mm vs 1.3-39.9 · fraction inside the 90th-percentile cylinder 0.79-0.94
vs 0.46-1.00 · thickness spread 0.46-0.58 vs 0.20-1.81 · cross-wall agreement (angle between the two walls'
independent optima) 1.34-8.66 deg vs 0.02-88.57. Every range overlaps, so no threshold rule was built. The cheap
nulls fail too: widening the paper chain's shortlist from 10 to 30 reaches a good draw in 11 of 24 seeds (not
24), and 10,000 draws instead of 1,000 leaves a good draw out of the shipped top 10 in **0 of 3** seeds
(job 34398895) — the sample is not the problem.

**What separates them is refinement.** Refined on all points at 1e-9, each 10-deg basin's representative moves
onto its own stationary point, and the cheap wrong basins converge onto the seating axis: 0.00-0.19 deg from it
in **24 of 24 seeds** (job 34393545). So the rule keeps **every draw of every seed**, forms 10-deg direction
basins, refines each basin on all points, ranks survivors by the worse wall's Huber cost per point, and writes
the top 6 (the most lines the authors ever release for one piece; 220 lines over 163 pieces). On Piece 08 at cap
6 the union path puts the seating axis **first in 24 of 24 seeds** — 12 of 12 at cap 2 (jobs 34398847,
34398908) — against the shipped chain's 13 of 24 anywhere and 0 of 24 first. On the two large pieces tried (Pot D
Pieces 01 and 03, 35k points per wall) it returns **one basin per seed, K=1 in 6 of 6**: nothing is invented where
the geometry is already determined (job 34399109). The optional converge-before-rank step (`CONVERGE_BEFORE_RANK`,
**default OFF** — a heuristic with no paper clause) adds nothing measurable here, writes 6 lines instead of 4 and
costs 63 s/seed instead of 61; with it OFF the union path is **bit-identical** to its pre-310 form (3 files,
max|dA| = 0.000e+00, job 34399090).

**The pick belongs to the union path, not to the switch.** In the same table the pre-310 union order (switch
OFF) also writes the seating axis first in **24 of 24** seeds, and at cap 2 in 7 of 7 — so what buys the
seating is the whole-pool basins ranked by the worse wall plus the all-points refinement of the survivors,
not the converge-before-rank reordering. That is why the switch ships **default OFF** and why the default
path is unchanged: the option is worth having, the reordering is not. The repeats also spread: Pot E's two
repeats are 17/31 and 18/31 sherds, Pot J's are 16/21 and 10/21 joins, so the delta table below is best of
two and no single-repeat cell should be quoted as the figure.

**On all 163 pieces the rule buys a better best line and a worse first line.** 750 lines written (median 6, was
238 lines under 308's chain), 11516 s wall on 20 workers — about **60x** the axes time of 308 (193 s for the same
pieces), because every basin is refined on all points over ten seeds' draws. Best line within 5 deg of the
released line 0: **92 of 163 (56.4%), median 4.19 deg**, against 308's 84 (51.5%), 4.56. Where the released axis
is good (81 pieces) it is 100% within 5 deg, median 2.24 (308: 78 pieces, 100%, 2.13); where the released axis is
off (82 pieces) 13.4% against 7.1%, median 10.60 vs 12.50. But **line 0 is worse — median 10.29 deg, 65 of 163
within 5** — because the rule fills the file with hypotheses and the first is not the authors' line. The seating
runs show the assembler uses the whole file, so that is not paid for downstream. The corpus is untouched: 652
paths, md5 before == md5 after, corpus.diff empty.

**Seating, Pot A, ten repeats** (our breaklines + rule axes, NP=8, floor 50, job 34399394): **9 of 10 repeats
reach 8/8 + 15/15**, against 308's paper chain at 3 of 8. Each repeat now takes 22-24 min instead of ~8. The one
miss (MMR7, 7/8 + 13/15) moves **Piece 08 alone**, 119.09 deg / 322.60 mm from where the nine seated repeats put
it — joins 2-8 at 115.96 deg / 319.6 mm and 4-8 at 117.73 deg / 325.4 mm fail while the other 13 pass at
0.66-4.38 deg. The axes files are identical across the ten repeats, so that miss is the assembler's own search
picking a wrong candidate line for Piece 08, not a different axis in the file.

**The grid, best of two repeats, control in the same job** (`MO:2 MM:2`; MO = the authors' Axes on our
breaklines reproduces 308 on **every** pot, so the harness and inputs are unchanged and the only difference is
the axis set, proved per run by `logs/substitution.tsv`). And the MO control does nothing but sit still, while
the rule's axes move the seating: **A 7/8 + 13/15 → 8/8 + 15/15 · B 6/9 + 9/15 → 9/9 + 15/15 · C 4/4 + 5/5
unchanged · D 17/28 + 35/69 → 24/28 + 49/69 · E 21/31 + 36/62 → 18/31 + 25/62 (worse) · F 5/5 + 7/7 unchanged ·
G 5/7 + 2/10 → 4/7 + 2/10 (worse) · I 22/26 + 41/62 → 26/26 + 62/62 (past the control's 25/26 + 59/62) ·
J 8/11 + 16/21 unchanged**. Summed over the nine pots run: **95 → 106 sherds of 129, 164 → 196 joins of 266**.
**Four pots better (A, B, D, I), three unchanged, two worse — G loses a sherd and E loses three plus 11 joins**,
and E is the pot where the authors' axes seat perfectly (31/31 + 62/62) so the rule is at its worst exactly where
the reference is at its best. Pot H was not run: it has no 308 arm to compare against and its 11 pieces are
counted in the 163-piece corpus row instead.

Where it stands: on the piece every earlier ticket lands on, the seating axis went from **in the file in 13 of 24
seeds, first in 0 of 24** to **first in 24 of 24** under the union rule, and Pot A seating went from **3 of 8
repeats** (308) to **9 of 10** (C1). The grid moved 4 pots up, 2 down (95 → 106 sherds, 164 → 196 joins) and the
corpus's best line improved (84 → 92 of 163 within 5 deg) while its first line got worse (median 4.56 → 10.29).
No statistic on the piece did the work — 27 were measured and none separates — the mechanism is refining each
basin on all its points before ranking, which is what collapses the cheap wrong basins onto the axis the good
draw found. The new pathway is behind a switch that defaults OFF and is bit-identical to the shipped one there,
so nothing downstream changes until the switch is turned on for a run.

**2026-11-05, ticket 308 — the paper's set measured on all ten pots: better than the pruned set, still
behind the reference axes, and the Juglet zero is neither an axes nor a floor effect.**

The whole grid was re-run on the 307 default with the control in the same job and the prune-on arm beside
it (same commit, same trees, one flag apart), floor 50, `NP` = the pot's named piece count, best of two
repeats — `sherd` + `join`: A **7/8 + 13/15** vs 6/8 + 10/15 pruned vs 8/8 + 15/15 control · B 6/9 + 9/15
vs 6/9 + 9/15 vs 9/9 + 15/15 · C 4/4 + 5/5 everywhere · D 17/28 + 35/69 vs 17/28 + 35/69 vs 23/28 + 55/69 ·
E 21/31 + 36/62 vs 20/31 + 34/62 vs 31/31 + 62/62 · F 5/5 + 7/7 everywhere (our breaklines cap F at 5/5
where the authors' give 6/6) · G 5/7 + 2/10 vs the same vs 7/7 + 10/10 · I 22/26 + 41/62 vs 22/26 + 42/62 vs
25/26 + 59/62 · J 8/11 + 16/21 vs 7/11 + 13/21 vs 8/11 + 16/21. So the 1.1 prune costs A, E and J one piece
each and gains one join on I; the paper's set is never worse than the pruned set by more than a single join.
The control here is `MO` (the authors' `Axes/` on **our** breaklines), which is 305's `MO`, not 305's `OO`;
305's `OO` differs on F exactly because of the breaklines.

**Pot A across eight seeds: 3 of 8 reach 8/8 + 15/15** (seeds 1, 4, 5). The other five miss only Piece 08,
on joins 2-8 and 4-8 — seed 0 by 81.4 deg / 148.0 mm and 80.3 / 152.6, seeds 2, 3, 6 and 7 by 166-170 deg /
375-409 mm. Two wrong arrangements, one piece, and the bar is 20 deg, so this is the search choosing a
self-consistent but wrong configuration, not a tolerance problem.

**The Juglet seats 0 of 9 at every floor from 5 to 30**, with both axis sets, in both repeats (0/9 + 0/18
at 5-20; 0/8 + 0/13 at 30, where Piece 09's 22-dot lane drops at admission). Our axes place 8 of the 9
pieces and all eight are the wrong candidate (44-178 deg, 88-463 mm); the authors' axes place only 2, both
wrong. A Juglet piece offers 0-30 candidate lines where a Pot A piece offers 133-1261, so the candidate set
is thin and wrong rather than the floor being too tight. **The old F20 zero was never evidence about the
axes**, and this is the same conclusion ticket 305 reached from the other side.

Claim type: **(1) the method**, on every pot. Not (2) the measurement — the control is stable, the corpus md5
is 652/652 unchanged and the axes-only substitution is proved by `diff -rq`; not (3) the reference — nothing
was excluded or re-scored. Open: why Piece 08's wrong choice wins 5 seeds in 8, and whether the axis set can
bias that choice without fitting to the released file. Also open and not new: Pot I Piece 27 is never placed
by any arm, the control included, so its counters are over 26 pieces and 62 joins (`k/n` there is not
comparable across arms; the join count is).

**2026-11-05, ticket 307 — the paper and the authors' MATLAB disagree on one line, and the paper's
reading is the better assembler input.**

The clause audit found exactly one difference that changes what is emitted: `run_potsac.m:61` and `:78`
drop every candidate whose Huber cost is above 1.1x the first survivor's; paper `:175` describes only the
top-10 cut and the 10-degree dedup. That prune is in the vendored pristine tree
(`original_nurbs_preprocessing/AxisExtraction/`, provenance back to 405c048, Sisung Liu), so it is the
authors' code and not ours. Provenance correction: the pristine tree and the local copy differ in ONE
behavioural line across the whole axis chain — the under-5,000-point step rule at
`AxisExtraction/run_potsac.m:18-27`, which is a local fix (ff40fc9, Zeejay Tan). Ticket 304's statement
that the rule "IS the authors' rule" was wrong; it is a deviation and stays on its own measurement
(without it Piece 08's released line is lost at all three seeds).

With the prune off the emitted set is the paper's: Pot A, our axes, assembler `NP=8`, two internal
repeats — **7/8 13/15 · 8/8 15/15 · 7/8 13/15** at seeds 0/1/2, against **6/8 10/15 · 7/8 12/15 ·
6/8 10/15** with the prune on. The two arms differ on Pot A by one line: Piece 07 gets two candidates
instead of one. Corpus (163 pieces): **84/163 within 5 deg, median best 4.56 deg**, 238 lines written,
120 pieces with the same count as the released file, against 83/163 and 4.66 deg (211 lines, 122 equal);
the previous default was 84/163 and 4.63 deg. MATLAB parity still passes 9/9 at the 1e-9 bar and pytest
is 9/9.

`SFS_AXES_COST_PRUNE` now defaults to OFF; `=1` restores the authors' chain. C1 was **not** met: 8/8
at 1 of 3 seeds. The named blocker is Pot A Piece 08, joins 2-8 and 4-8 — 86.0 deg / 164.7 mm and
84.9 / 169.0 at seed 0, 168.6 / 375.9 and 167.1 / 379.9 at seed 2, and 15/15 at seed 1 — the sherd is
seated but spun a quarter- or half-turn, because the assembler chose among its 3-5 candidate lines; on
seeds 1 and 2 both of its released lines are within 5 deg of one of ours, so no axis is missing.
`NP` must be quoted with any such number: the same axis set gives 7/8 12/15 at `NP=8` and 5/8 7/15 at
`NP=3`, and ticket 306's "a second line on Piece 07 collapses Pot A to 4/8 5/15" was measured at
`NP=3` (recorded in `run.json` of jobs 34358233 and 34358971) — at `NP=8` that construct reaches
8/8 15/15. Juglet at the F20 floor seats **0/9 with our axes and 0/9 with the authors' own Dataset
axes**, so that lane does not discriminate. Renders: `artifacts/pota307/`.
**2026-11-05, ticket 306 — the candidate set was not the limit: the missing hypotheses are all in the
pool, and handing them to the assembler makes Pot A worse.**

Piece 07's second released axis **is** in the pool at every seed and every truncation setting (228-252
of 1,000 draws, 5.06-6.54 deg), ranked 4th-12th, at 3.5x the best cost — deleted by the undocumented
`keep = cost < cost[0] * 1.1` at `sfs_axes/potsac.py:129`, which the paper never describes. Piece 08's
needed basin is also in every pool, ranked 13th-38th, deleted by the top-10 cut twice and by the same
1.1 prune once; on Piece 08 the global cost minimum is itself a WRONG basin (529/1,000 draws, 30.2 deg
from released line 0). Piece 07's third released line is in no pool at all (nearest 8.55 deg, one
draw), so the reference still holds one line our search never proposes.

Removing both deletions and unioning 10 seeds writes the missing lines blind (P07 3 lines, one 7.08 deg
from released line 1; P08 4 lines, 5.23 deg from line 1 and 16.02 deg from line 0), and the corpus gets
worse, not better: **76 of 163** pieces within 5 deg against **84** for the cut chain and **83** for
walls whole, median best **6.32 deg** against **4.63**. On the assembler it is worse still: Pot A
**4/8 + 5/15**, the same five joins wrong and pieces 07 and 08 absent, whichever second line Piece 07
is given — our union line, the authors' released line 1 verbatim, or their whole three-line file. (The
poses differ in low-order digits between those arms; the outcome does not, so the conclusion rests on
the counts.)

Best arm in the whole ticket: **7/8 + 12/15**, from the paper chain with the equal-count cut off, seed
1, 3/3 repeats. MO (the authors' axes on our breaklines) is 8/8 + 15/15 in the same job. **No arm
reaches 8/8 with our axes.**

So both deviations the last three tickets found are real and both are now fixed and reachable
(`read_surfaces(truncate=False)`, `runs_potsac` without the 1.1 prune), and fixing them does not seat
Pot A. **The limit is downstream**: which candidate the assembler's global search trusts, since one
extra plausible line on one piece is enough to move it to a different, self-consistent, wrongly-joined
solution (the 4/8 arms sit ~102-107 deg from ground truth as a rigid offset, invisible to the per-edge
check). Claim type: the method has not failed — the authors' axes on our breaklines seat 8/8; our axis
set fails, and it fails in the search rather than in the pool. The default now ships the authors'
chain; `--union` keeps the sweep for later work. Renders: `artifacts/pota306/`.
**2026-11-05, ticket 305 — the whole sample set on our own chain: our breaklines reproduce Pot A, our
axes do not, and the reason is a MISSING hypothesis rather than a wrong one.**

Ten pots, 163 pieces, eleven end-to-end runs (41 run dirs, 41 index rows, corpus md5 unchanged). The
small pots ran a four-arm grid — OO (the authors' breaklines and axes), MO (ours breaklines, their
axes), OM (their breaklines, our axes), MM (both ours) — and the large ones OO + MM. Pot H is not in
the sweep: all eleven of its pieces are refused at the assembler's admission gate (ticket 39).

- **Pot A: our breaklines are clean and our axes are the whole loss.** MO reproduces the authors' own
  8/8 sherds and 15/15 joins; OM is 6/8 + 10/15, identical to MM (6/8 + 10/15, 3/3 repeats); and the
  strict per-join table says the same thing — OO 30/30 directed = 15/15, MM 20/30 = 10/15, failing
  exactly 1-7, 2-8, 4-7, 4-8 and 6-7, i.e. every failure touches piece 07 or 08. Turning truncation
  off (MMu) buys 7/8 + 12/15 at one seed only, so `read_surfaces(truncate=True)` is exonerated and
  304's 8/8 does not reproduce from the shipped defaults.
- **The grid, best-of-N.** A: OO 8/8+15/15, MO 8/8+15/15. B: OO 9/9+15/15, MO 9/9+15/15, OM 7/9+10/15,
  MM 7/9+10/15. C: all four arms 4/4+5/5 — **no defect**. D: OO 22/27+53/66, MM 19/28+33/69 —
  **the reference is wrong**, the authors' own arm misses the same joins ticket 301 traced to the
  released axes of D18 and D29. E: OO 31/31+62/62, MM 23/31+37/62 — our method. F: OO/OM 6/6+9/9,
  MO/MM 5/5+7/7 — **our breakline drops piece 06** and our axes are clean. G: OO/MO 7/7+10/10, OM/MM
  5/7 and 3/10 vs 2/10 — our method. I: OO 25/27+59/65, MM 18/26+26/65 — our method, the largest
  single loss in the sweep. J: OO 8/11+16/21, MM 5/11+7/21 — reference (J09 has no GT) plus method.
- **The counter hides a drop.** Its denominator is the pieces that produced a T, so a piece that never
  gets one disappears from the fraction: Pot F reads a perfect 5/5 sherds while piece 06 is missing
  and the joins are 7/9. Only the strict table exposes it.
- **The mechanism, counted on all 163 pieces** (line counts of the released `Axes/` files against
  `out/axes305/`): we emit **fewer lines than the reference on 20 pieces**, more on 19, the same on
  124. The four that decide A and B: `Pot_A_Piece_07` 3 lines -> 1 (2 with truncation off), and our
  single line is 5.91 deg from released line 0 — the direction is right and the other two hypotheses
  are simply absent, which is exactly the three joins that fail on that piece; `Pot_A_Piece_08` 2 -> 3
  with none within 5 deg (36.03 / 15.82 / 65.79), its 5.667 deg candidate appearing only with
  truncation off; `Pot_B_Piece_08` 2 -> 1 at 13.61 deg; and `Pot_G_Piece_07` 1 -> 1 at **51.43 deg**,
  the only loss in the sweep that is a wrong DIRECTION. The assembler pushes every 6-number line into
  `axis_point_`/`axis_norm_` (`class/data_structure.cpp` ReadAxis) and loops every pair
  (`class/feature_matching.cpp:1461-1475`), so a line we do not emit is a join that cannot even be
  tested. That is a candidate-set deficit, not a ranking failure — the opposite of ticket 71's
  Juglet disease, where the pool holds the answer and no ranker finds it.
- **Juglet: unchanged, in the same direction as 302.** F20O (Dataset axes) 0/9 seated with 2 piece
  transforms and a 156.55 deg gauge residual; F20N (our axes) 0/9 with 8 transforms and 117.94 deg.
  More candidate placements and a smaller residual, still nothing seats; the prior bars were t67
  23 candidates, t68 35, ticket 302 37.

Weight: eleven E2E runs, 81 arm directories, three repeats on Pot A and the small-pot MM arms. The
lead re-read every arm's `1. Acc.txt` (one correction: Pot F MM is 5/5 + 7/7, not 5/6 + 7/9),
recomputed Pot A's joins from the transforms, and recounted the axis lines on all 163 pieces. D, E,
I and J ran only OO + MM, so their attribution is inference from two arms, not a measured MO/OM split;
the strict per-piece angle column is frame-dependent and is not a measurement; and the renders
(`artifacts/pota305/`) have not been eye-checked by the lead — this session has no image input.

The rule fired on all 48 sherds under 5,000 points on our surfaces (A2 B1 C1 D10
E8 F4 G1 H2 I7 J12). The rule fired on none of the 115 larger sherds.

The question E1 poses is now answerable in two halves: **do our breaklines let SfS find joins — yes, on
Pot A and cleanly on B, F and G except F06; on E and I they do not yet.** What stops our AXES is that
the extractor emits fewer candidate lines than the reference on 20 of 163 pieces, and no re-ranking can
recover a hypothesis that was never written down.
**2026-11-05, ticket 304 — Piece 08's missing second axis line IS reproducible from the shipped
surfaces when `run_potsac.m:19-20`'s `< 5,000`-point rule (`step = 1`) is respected, and Pot A
reassembles 8/8 and 15/15 using our own axes alone.**

- **Why `axes302` missed it (Explanation 1 — caller `step=10` override):** `Pot_A_Piece_08` is the
  smallest sherd in Pot A (`1,576` interior + `1,761` exterior = `3,337` points `< 5,000`). Both
  `AxisExtraction/run_potsac.m:19-20` and `sfs_axes/potsac.py:154-160` (`adaptive_step`) set
  `step = 1` when `n < 5000`, but `corpus302.py:79` hard-coded `step = 10`, decimating Piece 08 to
  `334` points. On `334` points the secondary Huber basin does not exist (initializing `refine_axis`
  at released line 1 drifts `21.08 deg` away). On all `3,337` points (`step = 1`, `truncate=False`),
  a stationary local minimum sits at `5.2280 deg` from released line 1 (`cost = 261,557.01`):
  MATLAB `run_potsac.m` (`rng(0)`) reaches `1.53 / 1.61 deg` at Stage 1 and `5.2290 deg` at Stage 2,
  and Python `sfs_axes` reaches `1.37-1.59 deg` at Stage 1 and `5.2285-5.2292 deg` at Stage 2 on
  5/10 seeds (`seeds 1, 4, 5, 8, 9`; gated behind `SFS_AXES_ADAPTIVE_UNDER_5K`).
- **End-to-end Pot A proof (job `34350986`):** Assembling Pot A with our own axes (`step = 1` on
  Piece 08, zero reference axes read anywhere) reaches **8/8 sherds (100%) and 15/15 joins (100%)**
   across all three `step = 1` arms (`py_s1_best`, `ml_s1_final`, `ml_s1_stage1`), seating Piece 08
  via its `5.23 deg` line (`ax_m = 3`) against both ground-truth neighbours: Piece 02 (`2.47 deg /
  11.01 mm`) and Piece 04 (`2.05 deg / 10.84 mm`).
- **Stage D instrument re-run (job `34350497`):** Re-running `corpus302.py` across all 163 pieces
  with the fixed `canonicalize` (`942fe1a`) leaves all direction numbers unchanged (`0.000e+00`
  diff: median `6.81 deg`, `44.2% <= 5 deg`) and restores valid radial distances (`rad_mm` median
  `26.74 -> 21.17 mm`, p90 `680.86 -> 136.70 mm`, `gt_close` median `14.09 -> 12.25 mm`).

**Lead verification and landing (2026-11-05).** Recomputed from the artefacts: the three
`step=1` arms' `T_ito_i.txt` re-scored against `Pot_A_simple_graph.txt` give **15/15 joins**
(`py_s1_best` and `ml_s1_final`; worst 2-5 at 3.79 deg / 26.8 mm) and the `step=10` control
`GPA50N` **13/15**, failing exactly 2-8 and 4-8; `md5sum` shows the staged Pieces 01-07 ARE our
`axes302` and 8/8 differ from the released axes, and Piece 08 is our `step=1` file. Two things the
landing changed: the `< 5,000` rule is now **on by default** (`SFS_AXES_ADAPTIVE_UNDER_5K=0` opts
out — this is the authors' own `run_potsac.m:19-20` rule, and 44 of 163 corpus pieces are under
5,000 points), and `truncate` was deliberately left alone: the CLI still defaults to
`truncate=True`, where the same dump shows the basin collapsing 88.15 deg, so "8/8 from the CLI's
own defaults" is unproven and is ticket 305's first measurement.

**2026-11-04, tickets 302 and 303 (merged 6ab14c4) — the axis port now ranks, and Pot A's last
unseated piece is a missing REFERENCE axis line, not a defect in our selection rule.** Two
measurements, one negative result.

- **302: the axis ranking was noise and now is not.** `sfs_axes/cao.py:65` collapsed the Cao cost
  to ONE whole-cloud scalar (`np.sum(fwd ** 2)`) where MATLAB's `sum(T2.^2)` collapses one
  dimension and leaves a per-point vector; at `s = 100` the scalar saturated the robustifier, so
  every candidate scored 1.99999998 and the good axis could never win. With per-point costs the
  port matches MATLAB on Pot A (0.0031 deg / 0.0012 mm measured, gate bar 0.01) and on 163 corpus
  pieces the median axis error to the released axes falls from 49.5 to **6.81 deg, 44.2 % within
  5 deg** (seed 0; the earlier 6.19/46 % was the same number inside seed noise). `refine.py`'s
  "refine is a silent no-op" provenance note was itself a port artefact — both LM stages run.
- **303: corrected Pot A axes seat 7/8 and 13/15 against the released axes' 8/8 and 15/15, on
  5/5 replays, and the lost piece is grossly wrong rather than slightly off** — Piece 08 lands
  167.08 deg / 379.5 mm from truth while every other piece stays within 0.4 deg / 2 mm of the
  control. It is a singleton in the assembly graph, not a mis-join: the Piece 02-08 pair reaches
  inlier 18 / area 2 in the failing arm against 37 / 15.5 in the 8/8 arm. **No re-ranking seats
  it** — oracle line order, first-line-only, our best line alone, post-refine cost re-sort, the
  paper's dedup, patch contiguity all return 7/8. What does seat it: **our three lines plus the
  released file's second line** (8/8 and 15/15, two replays; diagnostic only). Our whole
  100-candidate set never comes within **20.73 deg** of that line.
- **So the claim is (3) the reference answer is made with something we do not have**, not (1) the
  method failed and not (2) the measurement broke — for this piece. The NURBS route is ruled
  out: `read_surfaces_nurbs.m` reads the same `Surfaces/*.xyz` and calls the same
  `run_potsac`. What remains is different surfaces or a different estimator, and ticket 304
  separates them by running the authors' own MATLAB `run_potsac` on Piece 08's shipped surfaces.
- **Weight.** One piece, one pot, and the released-axis control has itself scored 6/8 in another
  run — one 7/8 alone would not be evidence. What makes this one worth a ticket is 5/5 replays
  with a 167 deg placement, and that the fix's own control stayed at 8/8 throughout.
- **Corpus-wide shape of the axes, measured for the first time:** 34 of 163 released axis files
  are multi-line (21 %: 19 two, 11 three, 1 four, 2 five, 1 six); ours are 135 single, 15 two, 11
  three, 2 four. Over all released lines 76 sit within 5 deg of one of ours and 51 are more than
  20 deg away, and the worst gap per piece has median 3.9 deg where the reference is single-line
  against **36.3 deg where it is multi-line** — i.e. what we systematically do not produce is the
  reference's SECOND and further lines, exactly the line Piece 08 needs.
- **Do not swap Pot A's axes in the assembler on the strength of 302.** The MATLAB-faithful axes
  are the worse input: 7/8 13/15 against the released axes' 8/8 15/15, and on the Juglet they tie
  ticket 68's hybrid on mutual consistency (12.35 vs 12.31 deg) and lose its tail (P8 34.36 vs
  16.43, P9 55.61 vs 23.83, P3 20.05 vs 10.78); 0/9 seated either way.
- **Instrument correction, same day:** 302's stage scripts reflected the axis ANCHOR through the
  origin when writing (22 of 163 written files affected; fixed in
  `302-stage/corpus302.py:42`). Direction-based numbers above stand; radial distances on those
  22 pieces do not.

**2026-11-03, ticket 62 (merged 0a0d9eb) — the sheet flip is not wall bridging, and a 1.0 mm
radius fixes the field where carrying the input normals could not be defaulted.** The suspected
mechanism (the neighbour ball reaching through the clay and averaging both sheets together) is
refuted by measurement: on J1/J2/J7, 0 % of points have a k-th neighbour beyond the wall at any
k from 6 to 19 (J1's 19th-neighbour distance: median 1.26 mm, max 1.63, against a 1.876 mm wall),
and J1 crosses the wall LESS than the controls. What the sweep did find is a sharp threshold
inside the orientation pass (replica, cause unmeasured): the sheet stays sound at k<=12 or radius
<=1.0 mm and is 42 % flipped at k=19 or radius 1.4 mm. Running the pipeline itself at
`SFS_NORMAL_MODE=radius SFS_NORMAL_RADIUS_MM=1.0` (opt-in, ticket 24's mode; no default changed)
takes J1's flip from 41.63 % to 0.20 %, lowers it on all nine pieces, holds genuine pairs 9/9
and nS0 within 10 % of t55, at a folded-median cost of 0.4-1.4 deg on J2-J9. Unlike the carry,
no piece moves nS0 over 10 %. The armed break-surface stop still does not localise the break
(farS0 0.77 on J1 with 94.2 % of points accepted wall-like) - a second, independent failure of
the rule itself. Whether to adopt radius 1.0 mm as the recommended opt-in rests with the
conservator; the setting sits just under an unexplained cliff, so the mechanism ticket would
still have value.

**2026-11-02, ticket 61 (merged 067fed7) — the join-killing scramble in the walk's input is a
normal field, and a sound one costs nothing on the line.** The growth stage re-estimates normals
from each decimated rung, and on J1 one whole sheet comes out inverted against the other (41.63 %
majority-sign flip against 0.18-1.70 % on the other eight). Carrying the corpus cloud's stored
normals (`SFS_NORMAL_SOURCE=input SFS_NORMAL_CARRY=nearest`, tickets 33/34, already shipped)
removes it: 0.145 % flip, folded median 3.93 -> 2.55 deg, and J1's interior surface goes from a
85.5 deg blind fold on 13850 points to a 51.5 deg one on 15730 with its genuine pair intact. It is
not a free global switch - farS0 worsens on seven of the other eight pieces (all but J6) and
nS0 moves over 10 % on five of them - so nothing is defaulted. What this establishes
for E1 is that a breakline derived from a scrambled field is not evidence about the edgeline walk:
the 85 deg fold was the field, and the same walk on a coherent field keeps the join. Ticket 62
asks why the re-estimate scrambles a sheet.

**2026-11-02, ticket 56 (merged 357e4b0) — the ordering walk is not the only thing between
us and a join, and the J1 case names a new one.** Three results bear on this question:

- **A lane can leave its surface and nothing catches it.** J1's `Breakline_0` carries nine
  dots 2.35-5.22 mm off the mesh, running straight across a bay in the sherd, because the
  boundary detector never saw the break edge and the resample closed the gap with a 23.9 mm
  chord. Measured cause: the `Surface_0` patch folds past its own edge, so the tangent-plane
  empty-wedge test (`setAngleThreshold(M_PI*0.6)`, `:1108`) has no empty wedge to fire on —
  68% of S0's edge points have their own patch on both sides of the fold. Deleting the wrap
  and re-running the same detector raises its fire rate **14% → 34%** on S0 and **30% → 45%**
  on S1, so the cure belongs to the surface stage. No check in the edge stage compares a
  breakline point with its own surface (`:3495` and `:3088` measure axis deviation and normal
  consistency), so this class of failure is silent today.
- **The corner window is a dead branch and the 50-point floor is what binds.** The
  corner detector (`W = 8`, `thr = max(2.0, 3*med)`) fires 0 times on all 18 lanes, is
  `static void` with no consumer, and is logged only by design (`:540-552`). The gate that
  actually removes pieces is `main.cpp:86` — see U19's 2026-11-02 entry for the counts.
- **The breakline PCD headers over-count by exactly the segment count** (writer re-reads
  `Segments/*.xyz` and sums full rows, `:1666-1671`, while the cloud loop stops at
  `rows()-1`, `:3453`). Cosmetic today because the reader prints and discards the total
  (`class/data_structure.cpp:216-220`), but the per-range ends over-count too, so writing a
  rim flag over today's ranges would index past the point matrix under `-DNDEBUG` —
  undefined behaviour, not an abort. Range/header fix must land before any rim flag.

**Limits, stated honestly:** the paper names the voting algorithm but
does not specify it, pointing to supplementary material this corpus does
not contain. And whether the authors' own 142 fragments always classify
the same way ours do cannot be checked from here — if they do, the Juglet
exposes a robustness gap rather than an error in their reported results.
(Corrected 2026-09-29 per ticket 16: the old wording here, "largest cluster
= interior", misdescribed both sides — the paper selects the two largest
and then classifies, and so do we now.)

**2026-09-26, ticket 02 patch 1 — the obvious fix was wrong, and the
wrongness is informative.** Making the rim walk local (K=2) was tested
and **refuted**: it collapsed the trace to a sub-millimetre blob
(sherd 4: 10×13×14 mm → 0.09×0.19×0.22 mm; traced length 1–15% of the
rim; closest true contact 0.17 mm → 11.74 mm). The adaptive K it replaced
was **load-bearing**: with a small K the walk's nearest unused neighbour
is almost always another member of the same tight cluster, so it crawls
and never leaves the cluster.

So the defect is not the walk's *step size* but its **input**: the
boundary cloud from `pcl::BoundaryEstimation` is duplicate-dominated,
and a nearest-neighbour chain has no notion of stepping *along* a curve.
The fix is to **cluster/dedupe the boundary cloud and then order it** (or
replace the chain with a minimum spanning tree / principal curve — which
is what the function name `_breakLineFromConcaveHull` suggests it was
meant to be), not to retune K.

> **2026-09-26 — the duplicate-domination claim above is NOT SUPPORTED and is
> withdrawn as an explanation.** Ticket 08 measured the boundary clouds of
> both pots. Every Pot_A cloud contains exact duplicates (26–124 points,
> median 54 per cloud); most Juglet clouds contain **none**. Pot_A is the pot
> that assembles 15/15 correctly. Duplicates are therefore *more* abundant in
> the working pot and cannot be what distinguishes the failing one. The
> "dedupe then order" plan (ticket 02) has lost its justification; dedupe
> remains defensible as hygiene, not as the fix.

This also confirms the trace is the binding constraint: a *worse* trace
measurably pushed the nearest true contact from 0.17 mm to 11.74 mm, so
the gate is sensitive to precisely this quantity.

**2026-09-26, ticket 02 groundwork — and the question has moved.** Three
measurements re-pointed the work, none of them needing C++:

1. **The extractor already emits both wall faces** (`Breakline_0` and
   `Breakline_1`, both genuine surface traces). There is no missing-face
   bug in *our* code. The assembler reads only `Breakline_0` — an
   assembly-side limitation, and recording it as our defect would have
   been wrong.
2. **Reading both makes the gate worse** (1/18 true vs 4/18 false, against
   0/18 vs 1/18 today), because pooling lets opposite wall faces match at
   0.17 mm. All four face-pairing conventions were tested; only 1/18
   passes under any. Face pairing is not the lever.
3. **Coverage is the real problem.** 22 of 36 directed true contacts sit
   2.8–29.5 mm from the nearest breakline point. The breaklines are
   well-formed closed loops — they simply do not pass through the seam.
   On 5 of 9 sherds the traced loop's radial band sits *inside* its own
   surface's extent, which is what a loop closed on the wrong feature
   looks like.

**So the question narrows to: does our rim trace follow the true outer
boundary of the surface, or an interior curvature ring?** That is a
preprocessing question with a falsifiable test, and it is now the only
one left on this side of the fence.

**Two corrections to what was written earlier here:**
- The "one face per sherd, arbitrarily" finding was an artifact of
  comparing which surface file each `Breakline_0` sat on. All nine sit on
  `Surface_0`. Whether that is the inner or outer wall varies — but that
  is a property of the *segmentation's* file ordering, not a choice the
  rim tracer makes, and it is not something this ticket should have
  reported as a face-confusion defect.
- The "opposed normals" reading stays withdrawn: on same-face pairs the
  normals agree at 0.92–1.00.

- **10 of 18 true mates are inner-vs-outer**, so a 2 mm
  agreeing-normal comparison cannot see them at all. The assignment is
  also *uninformative*: 10/18 non-mate pairs are same-face too, so face
  agreement predicts nothing about a pair being real.
- **But fixing the face would not be enough.** Of the 8 same-face mates,
  only 1 (pair 6-7) has traces within 2 mm at ground truth; the rest sit
  5–30 mm from the 0.02 mm truth. On those same-face pairs the normals
  agree at **0.92–1.00 (6–23°)**, which passes the gate easily.

**This corrects an earlier reading.** The "normals are opposed 67–129°"
figure came from pair 2-9, which is an *opposite-face* pair — the opposed
normals are the signature of tracing two different wall faces, not a
separate defect in the normals themselves. The real headline is that the
extracted segment **does not span the seam**. Fix order: coverage first,
then both-faces. Both are required; neither alone suffices.

SfS++ (the assembler, `../structure-from-sherds-pp`) decides two sherds
join by asking: is a point on one sherd's breakline within ~2 mm of a
point on its neighbour's, with the two surface normals agreeing (dot
> 0.85)? On the sample it was developed on, that question has a
satisfying answer: **15 of 15 true joins pass** it.

On the Juglet — a handmade, 1.8 mm-walled Palestinian juglet — it passes
**0 of 18**. The assembler was handed the *exact* ground-truth placement
of a genuinely-touching pair and still discarded the join with zero
matching points, while the same harness accepted a true pair on the
control pot (`artifacts/juglet_run1/gate_probe_b0.py` and ticket 06 in
the assembly repo).

That result was measured, not assumed, but **it is not this repo's
verdict to draw**. It could be the extractor's fault, or the assembler's
assumptions, or something about the object. The difference is decided
here, by what we hand over: a breakline that a 2 mm / agreeing-normal
test cannot fail is a breakline nobody can assemble from.

## Where it stands

**Yes, on the pots we have.** With surfaces, edge lines and axes all made by our own code, SfS++ now finds joins
on all ten of the authors' pots and reaches the target set for each, in 20 of 20 runs (2026-12-06). Pot J, the
last to miss, seats 9 of 11 sherds and 17 of 21 joins in both runs. The authors' own inputs give 8 and 16.
The Juglet comes together as one closed vessel in 4 of 4 runs, all nine sherds, on scans enlarged three times.

What had blocked it was our preparation, not the assembly program. The main faults were inner and outer lines
filed the wrong way round, edge lines that traced both sides of a lip, axes pulled off by a spout or by small
sherds, and a base sherd whose axis pointed the wrong way up. Each is fixed and in use.

One rim was never fully solved. Forty tickets and more on Pot C piece 01 showed that its scan has open holes and
that our surface stopped 2 to 6 mm short of the edge. That is a fault of the scan, and most of the fixes
tried on the line itself failed.

The settings were worked out on these eleven vessels, so this does not yet show the same for worn Rabati sherds.

What each of the 196 reproduction tickets found is listed one line each in
[pota-repro-results.md](../docs/notes/pota-repro-results.md). Two have no clear result (78 and 165).

Weight: ten pots with two runs each and the Juglet with four, all used while the settings were being chosen.
Next: a vessel none of this was tuned on. The "Done when" boxes below were written in September and wait for your review.

## Results by date

Pot A reproduction tickets 223–231 record the threshold and stopping-rule sequence. Use those records to trace which inputs, lane scores and scoring exclusions belong to each comparison under `.scratch/pota-repro/issues/`.

Pot A ticket 297 preserves the conservator’s witnessed reading beside the later measurement check.

- 2026-11-24, [axis-parity Ticket 19](../.scratch/axis-parity/issues/19-trace-e28-search-decisions.md) resolved. **Pot E loses three joins when only the axis inputs change.** With identical breaklines and assembler, the axes estimated from our surfaces scored 59/62 twice, and axes estimated from the authors' surfaces scored 62/62 twice. Our E28 file also scored 62/62 twice among the author-surface axes. The corrected trace found no candidate interval for 27–28 in either repeat, overlap rejection at 28–31 in both, and different failure stages at 13–28. No target loss was observed at duplicate removal or top-k. [E2](E2-which-surface-differences-cost-joins.md) now owns the question of which wall differences change the axes and joins.

- 2026-11-24, [axis-parity ticket 18](../.scratch/axis-parity/issues/18-trace-first-e28-join-loss.md) closed as a partial diagnostic. **The axis set changes which Pot E joins the assembler can find on the same breaklines and walls.** The released axes gave 62/62 joins twice on the fixed geometry. Our best was 59/62 once in two tries and both runs lost the same E28 joins. Direct fits for 13–28 and 28–31 were rejected at pair fitting. Neither axis set initially matched 27–28, but the released axes later found 19 and 27 matching intervals as assemblies grew. Ours found zero. In the second reverse swap all seven observed 28–31 placements were already wrong before the common-axis adjustment, which left their relative poses unchanged. The saved trace cannot identify the placement lost during search, if any. The useful diagnostic is retained and the incomplete trace is documented.

- 2026-11-23, [axis-parity ticket 17](../.scratch/axis-parity/issues/17-confirm-e28-reciprocal-axis-swap.md) resolved. **The authors' E28 axis file recovers all three target Pot E joins on our axis set.** Joins 13–28, 27–28 and 28–31 recovered in both forward runs, and all three held in both reverse runs with the surrounding axes from the authors. The best attempt with our full axis set was 44/62 once in two tries. Each other arm reached 62/62 twice under one byte-identical assembler. The earlier 59/62 own-axis baseline did not reproduce. The same E28 file can give different outcomes depending on the axes available to the rest of the pot.

- 2026-11-23, [axis-parity ticket 16](../.scratch/axis-parity/issues/16-isolate-pot-j01-interior-hole.md) resolved as a negative diagnostic. **Samples already present around the Pot J 01 hole do not explain the axis drift.** Spartan verified the mesh and walls in the same native frame at the rim. Removing 43, 87, or 230 inner-wall samples changed the error to the useful donor direction by at most 0.031° across three starting axes. The fitted direction stayed about 61° from that line. This narrows the search to other sources of the refinement preference. The effect of restoring the missing surface remains open.

- 2026-11-22, [axis-parity ticket 14](../.scratch/axis-parity/issues/14-test-j01-shortlist-diversity.md) resolved as a failed experiment. **Getting the two useful-looking Pot J 01 candidates into the shortlist does not carry them to export.** The normal-based refinement turns the seeds by about 55 and 63 degrees. The resulting lines are about 61 degrees from the useful donor line and neither the raw nor refined lines pass the profile shortlist. No forced assemblies qualified. The blind shortlist was run outside the gate and had the same seam sets as its paired controls in both repeats (best J 5/21 once, A 15/15 twice per arm). The next question is why the normal and profile objectives favour the other line, and whether that preference depends on which parts of our walls are sampled.

- 2026-11-22, [axis-parity ticket 13](../.scratch/axis-parity/issues/13-confirm-j01-swap-and-trace-axes.md) resolved. **Pot J 01 has a useful axis candidate on our walls, but it falls below the 60-cluster shortlist.** With one executable and fixed breaklines, replacing just the second axis line with the one estimated on the authors' walls gave 17/21 joins in both attempts. Ten joins also returned in both full-file swaps and disappeared in both reverse swaps. Our raw pool contained 25 lines within 10 degrees and 10 mm of the useful line, and two cluster representatives matched at ranks 88 and 102. The next test is to admit those lines for diagnosis, then test a reference-blind shortlist at the same capacity if the diagnostic recovers joins.

- 2026-11-22, [axis-parity ticket 11](../.scratch/axis-parity/issues/11-validate-join-poses-and-find-first-loss.md): **check the pose measurements and find the first stage that loses a sound join.** Ticket 10 did not clear the bar for a shared-axis trial. Verified: `artifacts/axis-parity-10/results/trace/J/t10_seams_J_*.tsv` → 52 and 58 early states with our axes, 75 and 75 with released axes, zero rows with both a reference-good seam and a pose within tolerance. The original dispatch report's total of 335 should be 260 for Pot J. Verified: `results/trace/J/t10_J_MOR1_earliest_seams.png` → empty plot area. The Pot A trace also reports no sound early state despite the reported 15/15 final control. Calibrate against known point motions and final scorer inputs before attributing a failure to matching, registration, or search. The next test holds the breaklines fixed and locates where the own-axis and released-axis runs diverge.

- 2026-11-22, [axis-parity ticket 09](../.scratch/axis-parity/issues/09-write-each-surface-point-once.md): **the writer is fixed at the source - each surface point is written once.** `finishImprovedSurface` no longer re-appends rows the surface already holds: it skips any source row whose x,y,z is already present and keeps the surface's own row with its normal (`surface_dedupe.h:155-190`), and the TICKET-27 de-duplication is the same position rule, made deterministic. On Pot_J_Piece_12 the written wall falls from 4222 to 2310 rows (S0) and 4842 to 2590 (S1), exactly its distinct positions, with no repeated position; the old, double-draw and new arms hold equal position sets, so the fix moved nothing; on Pot_D_Piece_03 1645 genuinely new tail rows still arrive. A full-6-vector key was tried first and cannot work: the same point's normal differs by one float32 ulp between the two code paths and PCL prints 8 significant digits, so the file showed a repeat the memory cloud did not have - the position rule is the shipped rule and is the one the exported file needs. Own Part A becomes ticket 08's 111/123 when surfaces are next regenerated; nothing was re-measured here.
- 2026-11-21, [axis-parity ticket 09](../.scratch/axis-parity/issues/09-write-each-surface-point-once.md): **the owed writer ticket is open.** It stops `finishImprovedSurface` re-appending rows the surface already holds, makes the TICKET-27 de-duplication compare the whole 6-vector instead of x/y/z, and proves on two real cells that no duplicate point is written and no new appended row is lost. No Part A rerun: Ticket 08 already measured what de-duplication does to the numbers.
- 2026-11-21, [axis-parity ticket 08](../.scratch/axis-parity/issues/08-dedup-surfaces-and-shortlist-cost.md): **de-duplicating our walls is a variable, not a fix, and the profile cost cannot tell a flat patch from a meridian.** Our own surfaces carry 48.3 % exact-duplicate rows (all of them a contiguous suffix re-appended at `mesh_processing_headless.cpp:1577`; the Authors' carry none); removing them moves our own Part A *down*, 116/141 K1 -> 111/141 and 127 -> 123 K3, and leaves every Authors' number byte-identical, so dedup can neither be credited with nor blamed for the gap. The shortlist and the 15 deg dedup are not the cause either: the true basin is outside the 60-most-drawn cut on 4/18 stem-surfaces and a cheaper line 10-19 deg away on 17/18, and no gate ablation (all 60 basins, no 15 deg dedup, refine-30) recovers J01, J08 or J12. What is left is C1 - the objective itself: a near-flat patch bearing on the axis is a legitimate surface of revolution and costs *less* than the true meridian (Pot_J_Piece_12 own 0.060 mm at 82.9 deg vs 0.0748 at 11.9, GT 0.427). Separating them needs a pottery-form prior or per-object curvature normalisation, so no scale-free fix was pre-registered and no E2E was run. Follow-up code ticket owed on `:1577` and on making TICKET-27 dedup compare the full 6-vector.**
- 2026-11-21, [axis-parity ticket 07](../.scratch/axis-parity/issues/07-pot-j-own-surface-axes.md): **Pot J's own-surface loss is the selector, not the surfaces: our walls carry 45.8–48.1 % exact-duplicate coordinates and 4.0–4.6× the Authors' points, yet a <= 10° seed sits in the pool on 11/11 stems and the true basin costs out at rank 29–128 of 116–131. Carried F1 symmetric merge reaches own K3 129/141 and own Pot J 8/11 but fails own Pot_J_Piece_12 (63.51° vs <= 30°), so no E2E; Ticket 08 takes the duplicates, the Authors' surfaces and the shortlist/cost cause.**
- 2026-11-20, [axis-parity ticket 02](../.scratch/axis-parity/issues/02-joint-normal-profile-axis-refiner.md): **Phase 1 early-stop fired cleanly (`cost-landscape-ablation-partial-no-e2e`) after serial `Arm D` dropped to `92/141 K1`, `94/141 K3` (`102/102` Own), and every thickness cost preferred decoys on `150/150` pieces; however, standalone calibrated Huber `A1` beat Authors & `axes335` on rank-0 (`110/141 K1`, `116/141` Own, `2.705°`/`2.563°`, `4.338`/`3.778 mm`, `Pot A 2.473 mm`, `6/8` K3 recoveries), and pairing `A1` + `B2` in parallel at `K <= 2` reaches `126/141` (`89.4%`) on Authors' surfaces and `125/141` (`88.7%`) on Own surfaces with `7/8` K3 recoveries and `Pot G 7/7` at `K = 1`.** Proposed Ticket 02b tests this parallel `A1 + B2` selector -> 10-pot + `def_3x` Juglet E2E before/alongside Ticket 04 (`GraphAxisRefinement`).
- 2026-11-20, [axis-parity ticket 01](../.scratch/axis-parity/issues/01-diagnose-14-losses-and-own-surfaces-audit.md): **All 14 axis losses start from a good `1.4–7.7°` candidate in the pool (`M1=0`) and break downstream (`M2=7, M4=3, M3=2, M5=2`), while our own `MeshPreprocessingHeadless` surfaces are at parity (`113/141 K1`, `118/141 K3`, median `3.13° / 10.25 mm`) and re-weighting `(profile_cost, normalized_huber_cost)` nets `0` (`109 K1 / 121 K3`) because wrong lines win on both costs (`Pot_A_Piece_07`: `0.0319` vs `0.0478 mm`, `0.00614` vs `0.00665`).** Ticket 02 must revise the cost landscape rather than just re-weighting those two scalars.

- 2026-11-08, ticket 314: **Pot E assembly reaches 26/31 sherds (83.9%) and 44/62 joins (71.0%) under K=3, rescuing pieces 03, 25, 26, 28 after purging the Trojan base heuristic and perpendicular decoys.** Pot A is fully cured to 100% (8/8 sherds, 15/15 joins) by relaxing clearance bounds to 250 mm. Zero regression confirmed on Pots B (100%) and G (100%). K=6 confirmed decoy dilution (14/31, 30.6% joins), establishing that lean candidate pools ($K \le 3$) are essential for beam search convergence.
- 2026-11-07, ticket 313: **Distance-invariant normal loss breaks the Pot E ceiling to 24/31 sherds (44/62 joins) and beats the paper on Pot D (26/28 sherds, 63/69 joins vs 23/28, 55/69).**
- 2026-11-06, ticket 312: **Cao/Mumford distance lever arm proved to pull axis into sherd centroids on small fragments; distance normalization restores true vessel basin.**
- 2026-11-06, ticket 311: **Decoy lines derailed beam search under K=6; capping at K=2/3 recovered 6 pieces.**
- 2026-11-06, ticket 310: **Ranking draws by worse wall selects good axes on Pot A (9 of 10 repeats seat).**

- 2026-11-05, ticket 308: **the paper's set is better than the pruned set on A, E and J and never worse by
  more than a join, but our axes still trail the reference on seven of nine pots, and Pot A seats 8/8 + 15/15
  in only 3 of 8 seeds.** The five misses are all Piece 08 on joins 2-8 and 4-8 (81 deg flip or 168 deg
  half-turn). The Juglet seats 0/9 at every floor 5-30 with both axis sets, our axes placing 8 of 9 pieces
  and all of them wrong — so the floor and the axes are both ruled out as its cause. Renders:
  `artifacts/pota308/`.
- 2026-11-05, ticket 307: **the axis code matches the paper clause for clause, and the one clause where
  the paper and the authors' `.m` disagree is settled by measurement — the paper's set seats Pot A better
  at every seed (8/8 + 15/15 at seed 1) and does not regress the corpus (84/163 within 5 deg, 4.56 deg).**
  The 1.1 cost prune (`run_potsac.m:61/:78`, absent from the paper) is off by default;
  `SFS_AXES_COST_PRUNE=1` restores the authors' chain. Still not 8/8 at 2 of 3 seeds: Pot A Piece 08 is
  spun a quarter- or half-turn (joins 2-8, 4-8), which is the assembler's choice among lines the paper
  allows. Renders: `artifacts/pota307/`.
- 2026-11-05, ticket 306: **the axis candidate set is complete enough and still does not seat Pot A.**
  Piece 07's missing second line is in 25% of the draws (deleted by the undocumented
  `cost < cost[0]*1.1` prune) and Piece 08's is deleted by the top-10 cut; writing them back blind
  gives 7/8 + 12/15 at best and 4/8 + 5/15 once Piece 07 carries a second line. The equal-count cut and
  the 1.1 prune are off by default now (`--union` keeps the sweep); the blocker is the assembly
  search's choice among candidates. Renders: `artifacts/pota306/`.
- 2026-11-05, ticket 305: **all ten pots end-to-end on our own chain. Our breaklines reproduce Pot A
  (MO 8/8 + 15/15) and are clean on B, F and G except F06; our axes lose Pot A (MM 6/8 + 10/15, the
  same five joins every repeat) because the extractor emits fewer axis lines than the released files on
  **20 of 163 pieces** — `Pot_A_Piece_07` 3 -> 1 with the direction right (5.91 deg), `Pot_A_Piece_08`
  2 -> 3 with none within 5 deg. E (23/31) and I (18/26) are our method, D and J are reference-wrong,
  C has no defect, H is excluded at the admission gate. Juglet is still 0/9 with either axis set.**
  Renders: `artifacts/pota305/`.
- 2026-11-05, ticket 304: **Piece 08's second axis line is recovered at `step = 1` (`n = 3,337 < 5,000`,
  `run_potsac.m:19-20`), seating Pot A 8/8 sherds and 15/15 joins with our own axes alone (job
  `34350986`).** Passing `step = 10` in `corpus302.py:79` decimated Piece 08 to 334 points and
  erased the secondary Huber basin; at `step = 1` (`truncate=False`), both MATLAB and `sfs_axes`
  reach `1.4-1.6 deg` from released line 1 at stage-1 and converge to the `5.23 deg` stationary
  minimum at stage-2 (`SFS_AXES_ADAPTIVE_UNDER_5K`), joining `(2, 8)` at `2.47 deg / 11.01 mm` and
  `(4, 8)` at `2.05 deg / 10.84 mm`. Stage D re-ran `corpus302.py` (`942fe1a`, job `34350497`):
  direction errors are untouched (`6.81 deg` median, `44.2% <= 5 deg`) and `rad_mm` is now valid
  (`21.17 mm` overall median, `12.25 mm` on `gt_close`). Renders: `artifacts/pota304/`.
- 2026-11-04, ticket 302 (merged 3d55af5): **the axis chain now computes what the authors'
  MATLAB computes, and that is still not the better assembler input on Pot A.** The port had
  collapsed MATLAB's per-point Cao cost to one whole-cloud scalar, so the robustifier
  saturated at ~2.0 for every candidate and the ranking was a coin toss; with per-point costs
  the chain matches MATLAB to 1e-13 (units) and 5e-5 deg (Pot A, 8/8 pieces). Feeding those
  faithful axes to the assembler takes Pot A from the control's 8/8 placed and 15/15 joins to
  7/8 and 13/15 — the RELEASED Pot A axes stay and no corpus data changed. Corpus axes were
  re-run for all 163 pieces to `out/axes302` (median 6.81 deg to the released lines, 44.2%
  within 5). On the Juglet the corrected chain seats nothing (0/9, as before) and ties ticket
  68's hybrid on median mutual consistency (12.35 vs 12.31 deg) while losing the tail (P8
  34.36 vs 16.43, P9 55.61 vs 23.83). Ticks no Done-when box: it settles the axis input, not
  the breakline. Renders await the conservator's eye.
- 2026-11-03, ticket 63 (merged ebd5df4): **why J1's growth arrows came out backwards is
  measured, not guessed.** One MST link through the sherd's thinnest wall (1.47 mm edge across a
  1.46-1.48 mm wall, flat spot 6.7 mm from the fold) carries the wrong in/out sign to 41.8% of
  J1's growth call; the orientation cost 1-|ni.nj| is sign-blind, so the through-clay link is
  nearly free (0.0017 vs 0.0005 typical). The shipped count rule k=n/1000 (clamp 5..20) makes
  the ball grow with the cloud: only J1 combines >19k growth points with a sub-1.5 mm wall, which
  is why the other eight Juglet pieces and all 16 probed Pot A / Pot D pieces are sound. Radius
  mode at 1.0 mm cannot span that wall at any cloud size; 1.4 mm can. Arrow check separates the
  one flipper from 24 sound pieces; wall thickness alone does not (rims are thin too). Figure:
  artifacts/63/t63_j1_through_wall_edge.png.

**2026-10-26 — why the authors' published Pot D and H numbers do not come back (ticket 299), and what
the scan gap in Pot C 01 did to its seat (ticket 300).**

On **Pot D the paper's own number is not reproducible from the paper's own release**. At the commit we
pinned, their bundle reaches 22 sherds and 53 joins on the same denominators the paper prints, while we
reach the paper's raw counts (23 and 55) over one more piece — so on the paper's own denominators the two
bundles seat identically, and the difference between us and Table V is not a seating difference at all.
Two bookkeeping facts account for most of it, and neither is a quality claim. The paper's 28 excludes a
piece their own rule removes: D 27's released edge line carries 48 points against the 50-point floor
(their own datum rule, paper :329). And the paper's 28 still *contains* D 22, which has no reference pose
and has no edge in their own ground-truth graph — an isolated node can never be scored, so the published
23/28 is really 23 of 27 scorable pieces. The five pieces that fail in every run fail by 76-176 deg, and
they are the five whose released axis contradicts their released pose by 36-72 deg, while every other D
piece sits at 0.4-11.3 deg and all 47 pieces of the three pots that do reproduce sit at or below 13.7 deg.
One piece (D 28, best axis candidate only 10.0 deg off) fails as grossly as the rest, so the axis story
explains four of five and not that one — said plainly rather than rounded off. Ticket 301 then measured the
axis piece by piece and cut that story down again, below.

**2026-10-26, ticket 301 — the axis story measured piece by piece, and it splits three ways.** For **D 18**
and **D 29** replacing only that piece's axis file with the direction its own released pose implies seats
every incident edge — 18: 153.04 deg / 799.13 mm -> 0.34 / 3.32; 29: 87.40 / 420.98 -> 3.10 / 25.28 — while
the same piece still fails at the same 153 / 87 deg in the nine arms whose swapped piece was someone else. So
for those two the released **axis file** is the defect; neither the released pose nor the method is. For
**D 26** the swap moves the failure 18 deg on every edge and leaves it gross (163.42 -> 145.12 deg, 837 mm):
the axis is a contributor, not the cause, and the axis *point* (47.6-161.5 mm off the reconstructed pot axis
line) or the frame the breakline sets are what remain — this ticket did not separate them. For **D 28** the
swap does not help at all (163.78 -> 170.97). **D 25 is unscorable**: it seats in four arms and fails at
104-157 deg in six **with its own axis untouched**, and five controls of byte-identical staged input
disagreed (pruned 888-896, sherds 22 or 23, joins 53 or 55). So of the five failures, two are a defective
released artefact, two are partly, and one cannot be measured at all; and the axis-deviation correlation
quoted above is weaker than it reads.

On **Pot H the gap is not one broken input**. Piece 6 fails in all three runs and is the pot's worst axis
outlier (67-78 deg). The rest sits within millimetres of the assembler's 50 mm bar and does not hold
still: between two replays of byte-identical staged input, piece 8 moved from 58.65 deg / 362 mm to
9.68 deg / 72.9 mm — a gross miss becoming a 1.46x near miss — while the count stayed 8/11. So the
paper's two extra sherds may sit inside our own run-to-run band, and quoting Pot H's single-run number
as if it were stable would overstate what we know.

For **Pot C, the conservator's question — did C 01's scan gap cost it a seat — is answered no.** The gap
is real: C 01 carries four closed rims where C 02, C 03 and C 04 have none. But it lies on the flat of the
sherd, not at an edge, and both interior lines — ours (207 points) and the authors' own (211) — stay about
36 mm inside its nearest rim (36.1 and 36.2 mm). C 01 seats with its joins closing to 0.035-0.100 mm and
pose error 0.44-0.63 deg / 2.6-4.4 mm, inside the assembler's own 20.05 deg / 50 mm bar and no worse than
its neighbours'. What that means: the defect still makes any interior-line score on this piece a
measurement of the input, but on this piece the defect never reached the seat. Staged as two pairs (`pota300_potC_arms`, `pota300_potC_c01`); the conservator opened them on 2026-10-26 and
confirmed by eye that our Pot C reassembly seated properly, so the seat is witnessed and not only measured.

This ticks **no Done-when box**: it explains published numbers and one input caveat, and changes nothing
about the Juglet acceptance test those boxes are written for.

Weight: Pot C is one pot, four pieces, one seating per arm. Pot D is pinned by the released files
themselves — three arms and two byte-identical replays fail the same five pieces. Pot H is the weaker one
and is stated as such: its failing set moves between replays, so its count is stable at 8/11 while its
membership is not.
Next: two measurements would settle what is left, and neither touches the assembler — on Pot D an
input-only axis swap on those five pieces (replace the axis direction with the one the reference pose
implies, re-assemble, see whether the piece seats, which separates "the axis file is wrong" from "the
reference pose is wrong"); on Pot H a third identical replay, to say whether the failing set is structural
or inside the band.

**2026-10-26 — the join-level question, measured on all ten pots (ticket 298).** Every pot was
assembled twice on identical meshes, axes, assembler and ground-truth graphs: once from OUR
preprocessing bundle, once from the authors' released bundle. Ours never seats fewer sherds than
theirs. Both are at 100% on seven pots (A, B, C, E, G — and D, F, I below). On **Pot J ours is
clearly better**: 10/11 sherds and 17/21 joins against their 8/11 and 16/21, both above the
published 72.7/76.2. On **Pot H** ours recovers two more joins (11 against 9 of 17) at the same
8/11 sherds. On **Pot D** both sit below the paper (79.3/79.7 ours, 78.6/80.3 theirs against
82.1/83.3) and ours reaches the paper's raw counts, 23 sherds and 55 joins, over one extra piece.
On **Pot I** ours recovers the same raw counts over a smaller denominator. Two denominators differ
for a bookkeeping reason, not a quality one: the assembler silently drops any piece whose edge line
has fewer than 50 points, and our Pot F 06 (49) and Pot I 27 (49) fall under it while the authors'
do not — so F reads 5 against 6. Honest limit: both arms saturate on seven pots, so this is a
FLOOR ("our preprocessing does not degrade reassembly"), not a ranking of two methods.

The break-line chain seats the reference pot (Pot A) at the authors' own level. After the
paper splitter was merged to `main` (`e31be21`) and the tree was given back the edge source
it needs to build its own lanes (`885f433`, producing a binary byte-identical to the
reference `dc472b0e`), Pot A comes out 8/8 sherds + 15/15 edges fresh — the same as the
untouched ORIG control in the same job — with strict single-lane 8/8, or 7/8 in the
density-restore run where the ORIG control itself scored 6/8 (a ±2 mm wobble around the
10 mm line, not a regression). Pot C sits at its earlier bar: 2/4 + 1/5, with ORIG 4/4 + 5/5.

Generalisation is the open part, and it is no longer a mystery. On Pot D (29 pieces) the
merged chain places **20/29 sherds + 36/69 edges** against an ORIG control of 22/28 + 53/66
in the same job: most pieces seat, a named minority do not. Each remaining failure now has a
mechanism rather than a symptom. P03 was starved, not mis-assembled: a 19k-point uniform
downsample introduced at `48fb588` collapsed its S0 surface from 164,403 to 17,045 points
(9.65x), and restoring the pre-`48fb588` fixed 0.6 mm spacing brings it back to 107,109
(bar 106,842) with lane P03-Bl0 at 0.71 mm and 100% coverage — live on `main` (`93c33bc`),
binary byte-identical to the run that proved it. The residue is the braid-bag class:
over-joining across twisted faces (P03-Bl1, P22), where the paper's vote-ordering improves
clean loops and fails braids, because its K-D tree filter was never ported. The Juglet
result of September still stands and is still unexplained: 0 of the 5 measurable touching
pairs pass, and no fix that worked on the pots has moved it.

Weight: ten pots assembled both ways on identical meshes, axes and assembler (ticket 298), single
runs each plus two repeats. Both arms saturate on seven pots; ours seats two more sherds on Pot J
and recovers two more joins on Pot H, and on Pot D reaches the paper's raw counts. That supports a
floor — the extraction does not cost reassembly anywhere measured — and does not support a claim
that our preprocessing beats the authors' except on Pot J.
Next: only two pots separate the arms, so the corpus cannot rank them further while the search stays
saturated. On the extraction side the eleven below-bar lanes are explained (tickets 293/295: eight
are one face read differently, three are genuine partition differences, and only the chord is
visible in a boundary set) but not cured; the mechanism implicated is which faces are kept, not the
walk. Open item from 298: the authors' own bundle misses their published Pot D and H numbers,
repeated identically — chased by ticket 299 in the block above.

**2026-10-15 — untouched-upstream check (lead-run, task-1–3): the released
preprocessing does not regenerate the authors' own Pot A inputs.**
Unmodified upstream (DominicoRyu @ `d5ee6865`, fresh headless container,
zero source shims) on the authors' Pot A scans: piece 1 correct (0.52 mm),
pieces 2–8 shifted +1.8–3.5 mm upward in Z with matching point counts; the
shift is already in the fresh surfaces, so edge tracing is faithful to bad
input. Two blockers: fresh edge files lack the `#` segment headers the
untouched reader requires (0 of 8 load; only our fork writes headers), and
the MATLAB axis program is incomplete as released (missing loader,
Windows-only paths, a dimension error on current MATLAB, a 59-line
refinement file existing only in our fork — axes leg closed as a
documented gap). Fresh-vs-authors gate 6/15; untouched assembly on the
fresh bundle places nothing while the ORIG arm in the same job scores
8/8 + 15/15. This is the method genuinely failing (case 1), not the ruler
or the reference. Consequence for this question: no bundle from any code
we can honestly call the authors' passes the acceptance gate — the
acceptance test below remains open, and the "Pot_A is not regressed"
criterion now cuts the other way (our patched pipeline reached 15/15 on
11–15 pairs; the released code reaches 0 loadable edges). Evidence:
`artifacts/untouched_pota_verify_20261015/` (`TASK3_EVIDENCE.md`,
`SHIM_CHANGES.md`, `HANDOFF_TASK3.md`); staged view
`structure-from-sherds-pp/artifacts/visual-qa/task3_fresh_vs_orig/`.

## 2026-09-26, ticket 08 — the walk is NOT the Juglet's problem

Measured every sherd face of both pots, not one sherd: **18 Juglet faces**
(9 sherds × 2 walls) and **16 Pot_A faces** (8 × 2), by running the
pipeline in isolated trees and snapshotting `boundary.pcd` per face before
it is overwritten. Metric: **coverage** — what fraction of the boundary
points the ordering walk actually emits.

| | Juglet | Pot_A (the 15/15 control) |
|---|---|---|
| fully covered (≥0.9) | **8 / 18** | **7 / 16** |
| median coverage | 0.866 | 0.883 |
| worst coverage | 0.143 | 0.252 |

**The two pots are indistinguishable, and Pot_A assembles perfectly
anyway.** So the walk's truncation is real, general, and **not the cause of
the Juglet's zero joins** — a defect present in the pot that works cannot
explain the pot that doesn't.

This is a fourth thing, distinct from the three failure classes: **a real
defect that is not the cause of the observed failure.** The defect is real
— it discards 15–75% of an edge on half of all faces, and the paper's
ordering step genuinely is missing from the code — but the causal story
attached to it was wrong.

**What this rules out as the discriminator:** spacing variation (the
highest-spread Juglet face, 8.1×, was covered *perfectly*; the worst face
has low spread, 2.7×) and exact duplicates (more abundant in Pot_A, which
works). **We do not currently know which input property decides which faces
truncate.**

**Consequence for the plan.** Implementing the paper's ordering step
(ticket 03) stays worth doing, as an independent quality improvement, but
must **not** be credited in advance with fixing the Juglet, and must be
judged on the coverage *distribution* over all 34 faces rather than on the
Juglet's gate score.

**Where that leaves the question.** The candidates that remain for the
Juglet's zero joins are the ones already recorded here and *not* in the
ordering chain:

- **face selection** — the two surfaces were emitted unclassified (the
  two-largest selection itself matches the paper; the missing
  classification did not — ticket 16), and 10 of 18 true mates are
  inner-vs-outer (item 1 at the top of this file, and ticket 04);
- **the trace missing the seam** — 22 of 36 directed true contacts sit
  2.8–29.5 mm from the nearest breakline point, so the loops are
  well-formed but do not pass through the join.

The ordering work was a real defect worth fixing, and it was also a red
herring for this question. Both are true, and only one of them was assumed.

## 2026-09-26, ticket 09 — there is NO valid control on our own output

The "Pot_A 15/15" control has been the **SfS++ authors' released sample**
all along, not our pipeline's output. `data_path.h` carries two Pot_A
datasets — `POT_A` (our `NURBS_Dataset_20251103/`) and `POT_A_ORIG`
(`sfs_main/original_samples/`) — and the 15/15 came from the second.

Our own Pot_A output scores 0/15 — **and that number is unusable too.** Both
Pot_A ground-truth files are byte-identical, but our breakline bundle sits
**1881 mm away in z** from the authors', and the probe's "gaps" of
2466–3305 mm are that offset rather than any property of the curves.

**So no valid measurement of our own preprocessing existed on any pot it
should handle.** This question — *is the Juglet's 0/18 our fault or the
material's?* — therefore **could not be answered**, and the earlier
reasoning in this file that leaned on a Pot_A control was leaning on the
authors' data.

## 2026-09-26, ticket 09 resolved — the control now exists, and it fails

Re-ran the current code on Pot_A and added a `pota_fresh` arm to the gate
probe, pairing our fresh breaklines with the **authors'** ground truth —
legitimate because the fresh output is in the scan frame (breakline
centroids 0.7–2.5 mm from the mesh centroids on 6 of 8, the frame the
authors' own breaklines occupy to ~1 mm).

| arm | whose breaklines | strict pass at truth |
|---|---|---|
| `pota_orig` | authors' released sample | **15/15** |
| **`pota_fresh`** | **our current code** | **7/15** |
| `juglet` | our current code, Juglet | 0/18 |

**Our preprocessing loses 8 of 15 true joins on the pot SfS++ was developed
on.** Passing pairs sit at 0.26–1.67 mm, so this is not a frame artifact.

And the losses are not spread evenly: **all six of piece 1's pairs fail**,
plus 2-4 and 2-5. Piece 1 is the largest sherd (100 064 vertices, ~63 mm)
and the only one whose breakline centroid sits materially off its mesh
(9.1 mm). One bad sherd accounts for three quarters of the damage — a far
better target than "the method fails on this material".

> **Corrected 2026-09-27.** The paragraph above is wrong about piece 1, and
> the correction matters more than the original claim. Comparing our curve
> against **the authors' curve for the same sherd in the same frame** — the
> comparison this project had never made — shows piece 1 is the **best**
> piece we produce: 0.69 mm median from the reference, 100% of its points
> inside the 2 mm gate tolerance, 98% of the reference's traced length. Its
> 9.1 mm centroid offset is 5% of its own 174 mm diagonal, which is better
> than most; piece 2 is proportionally worse. Piece 1's six failures are
> caused by its *partners*.
>
> **The dominant defect is a systematic ~3.5 mm displacement.** Six of eight
> of our curves sit 2.99–3.77 mm from the reference, displaced in *both*
> directions, with traced lengths matching to 2–9%. A tight, near-constant
> displacement at unchanged length is the same curve on a **parallel surface
> about 3.5 mm away** — not a truncated walk. Against a 2 mm gate that fails
> every comparison it touches, and a pair survives only when two sherds'
> offsets happen to cancel. This is consistent with the interior/exterior
> wall question already recorded in this file, and it points at ticket 04
> rather than at the ordering work.
>
> Piece 2 alone carries the ordering defect: 46% of the reference's traced
> length, reverse distance to 80 mm. So the walk accounts for roughly one
> sherd of eight here, not eight of fifteen lost joins.
>
> **Not yet tested:** whether the 3.5 mm displacement runs along the surface
> normal. That is the discriminating measurement between "the other wall
> face" and "a different feature", and it decides whether ticket 04 is the
> fix.

**The old `pota` 0/15 is retracted as void.** Its Nov-2025 bundle has its
pieces arranged 4.5× too far apart, and the current code does not reproduce
that. It measured a stale artifact.

Consequences, stated carefully:

- The Juglet's 0/18 is *worse* than 7/15, so the Juglet is harder material
  **and** our pipeline is already substantially broken on good material.
  Two problems; do not conflate them again.
- The paper-vs-code gaps (interior-surface selection, the missing ordering
  step, the dead noise filter, padding instead of 1.9 mm resampling) are
  live work, not a theory about one pot.
- The still-open cheap fix: `main_headless.cpp:64` silently drops any sherd
  with fewer than 50 breakline points.

A second, independent defect surfaced on the way:
`main_headless.cpp:64` in the assembly repo **silently drops any sherd whose
breakline has fewer than 50 points** — no warning — and our Pot_A bundle
already has two (pieces 6 and 8, 30 points each). On Pot_A the assembler
would quietly assemble from 6 of 8 sherds.

Priority order is therefore inverted from what this file assumed: establish
the frame convention and get a control that *can* fail, before improving
anything. See ticket 09.

## 2026-09-27 — the denominators measured, and Pot_A's losses are ours

Placed each true pair at ground truth and measured the **real
surface-to-surface gap, no breakline involved**
(`structure-from-sherds-pp/artifacts/juglet_run1/real_gap_at_truth.py`):

| | true pairs | genuinely touch | median gap | our score | honest denominator |
|---|---|---|---|---|---|
| Juglet | 18 | **10** | 0.34 mm | 0/18 | **0/10** |
| Pot_A | 15 | **15** | 0.06 mm | 7/15 | **7/15** |

**The Juglet's honest denominator is 10.** Eight pairs stand off by
**3.5–19 mm of empty space** (1-5, 1-6, 3-7, 4-5, 4-6, 5-9, 7-8, 8-9). No
extraction can pass a 2 mm gate on them, because there is nothing there to
trace. On an eroded surface that is a material limit rather than a method
failure — and the conservator's judgement that eroded sherds do not touch
and may have sizeable gaps is what predicted it.

**And the "Pot_A 15/15 control" is gone for good, in the other direction.**
Our own output has never scored 15/15. It scores **7/15**, and because all
15 of Pot_A's pairs genuinely touch, at 0.02–0.12 mm, **all 8 of those
losses are ours.** Pot_A is the clean target: the gate is fair for every
pair and there is no material excuse. Any claim of "no regression against
Pot_A at 15/15" was measuring the authors' data — twice over.

**Located, on Pot_A, and it is neither the walk nor the face choice.**
Comparing our curve with the authors' for the same sherd in the same frame:
six of eight sit **2.99–3.77 mm off**, displaced **tangentially** — not
along the surface normal, so not the other wall — with the same loop size
(radius ratio 1.03) and the same traced length, the offset running the whole
way round. Rendered and inspected: piece 1 (0.69 mm) shows the curves
overdrawing around the entire rim; piece 3 shows two distinct parallel
curves 3.5–5.6 mm apart. The ordering walk is implicated on one sherd of
eight (piece 2, 46% of the reference length) and is not the main damage.

So the open question is now specific and falsifiable: **what puts the rim
about 3.5 mm to one side of the reference, consistently, on six of eight
sherds?** That is where effort belongs — not the ordering rewrite
(ticket 03, demoted) and not the face selection (ticket 04, whose premise
this contradicts on Pot_A).

## 2026-09-28 — ticket 04 resolved: the pipeline selects per sherd, 7/15 → 11/15

Implemented the paper's ray-vs-axis interior/exterior test as a
dependency-free unit (`surface_classify.{h,cpp}`) with 5 passing CTest
entries, wired into the edgeline loop: when `Surface_1` wins the vote the
two inputs are exchanged so `Breakline_0` comes from the interior wall.
No axis file → warns and keeps historic order.

Pot_A, verified by `cmp` per piece (the first version of the exchange
logged success while copying each file onto itself — caught by
byte-comparison, fixed with post-write verification): piece 1 kept on
`Surface_0` (820 vs 225), pieces 2–8 exchanged with large margins except
piece 2 (403 vs 280, weak — the ambiguous sherd).

Gate: **11/15**. The five piece-1 pairs recovered at 0.16–1.24 mm. All four
remaining failures contain piece 2, whose rim is 46% of the reference —
the ordering defect, now the only thing between us and 15/15 on this pot.

Two defects, one fixed, one characterized: wall selection (5 pairs, done —
pipeline at 11/15) and piece 2 (4 pairs). Ticket 03 investigated piece 2
fully and closed it as unfixable by any measured intervention: its boundary
clouds touch the reference along one 17-point arc (S0) and in scattered
runs (S1, ref coverage 36%), so no ordering/pruning/filter/hull/radius
recovers the 303mm rim — eight interventions tried, each with its failing
numbers on record. Where its curves do meet the neighbours (1-2 at 0.45mm),
normals oppose at max 0.488 over the whole rim while agreeing with its own
mesh at +0.997: real geometry, no sign flip available. The four piece-2
pairs are not recoverable without a boundary-detection investigation this
chain did not open.

## 2026-09-28 — vote guards, and piece 2's surfaces measured

The vote picked a **171-point scrap 45mm from the fracture** over an
11,263-point surface covering 82% of the reference (piece 2, margin 403 vs
280 — weakest of the eight). Ticket 04 now guards: an S1 win stands only
with ≥10% of S0's size and margin ≥2.0 (separations 0.015 vs 0.80–0.96 and
1.44 vs ~3.6–30; both provisional). Prediction on record: pipeline
reproduces the mixed 11/15.

Deeper: piece 2's **unclustered points cover 100% of the reference at
0.53mm median**, and 18% of it is covered ONLY there, not by S0. The
fracture zone sits in the points region-growing refused. So the future fix
for piece 2 starts with S0 + unclustered as the rim source — never S1, and
never S0 alone. Ticket 03 carries the pointer; ticket 12 carries the
smoothness context (default optimal, both directions hurt or crash).

Ticket 04's guard (an S1 win stands only with ≥10% of S0's size and margin
≥2.0) ran in the pipeline: audit by `cmp` shows 01 KEPT, 02 KEPT via guard
rejection, 03–08 EXCHANGED. Gate (`t04_interior` arm): **11/15**, failing
exactly **1-2, 2-4, 2-5, 2-8** — the set predicted before the run. The five
piece-1 pairs recovered at 0.16–1.24 mm.

Defect 1 is implemented, not demonstrated. Defect 2 (piece 2) refined by
ticket 03: its boundary clouds cover 10%/36% of the reference while its
Surface_0 covers 82% — so the rim is lost between surface and boundary
cloud, i.e. a boundary-*detection* failure on this sherd, not an ordering
one. The four piece-2 pairs are not recoverable without mapping those
stages, which is new work outside this chain's ordering scope.

## 2026-09-28 — pipeline 15/15: defect 1 implemented, defect 2 routed

Our preprocessing now scores **15/15** on Pot_A from the pipeline itself
(`t14_patches` arm — mesh with tol-1.5 + persist, edgeline with vote +
guards + patch appends, no hand assembly). Per-pair movement: 1-2
22.94→0.20mm, 2-4 18.78→0.81, 2-5 14.43→0.31, 2-8 38.20→0.20. All eleven
previously-passing pairs still pass.

Caveats on record in ticket 14: 1-2 passes thin (2 strict inliers — the
most fragile join, first place to look on any regression); 2-8 rides on
piece 8's wall rim which emitted no patch rims. The Juglet (0/10 honest,
8 pairs standing 3.5–19mm apart) is unchanged: material limit, not method.

## 2026-09-28 — decorative rim routed by hand: 12/15, 1-2 recovers

Persisted piece 2's decorative rim (110 pts, previously computed and
dropped), enriched with mesh normals as the assembler does, scored through
the probe with t04 partners fixed: **1-2 passes, 13 strict inliers at
0.56mm**. Overall **12/15**, failing only 2-4/2-5/2-8 on distance. The
pipeline routing change (persist + wire into the breakline) is demonstrated
worthwhile (+1 measured) but not yet implemented — ticket 14.

## 2026-09-29 — paper-compliance write-up pass closed two tickets

Ticket 02 (rim criteria): paper test vs recorded flags agree 60–5, all
five disagreements on the authors' own files — cosmetic, nothing to
implement. Ticket 04 (region params): accepted with justification, no code
change — the ticket-12 sweep shows the default optimal. Neither moves any
gate number; both stop the next audit from re-reporting them.

## 2026-09-28 — tickets brought current with the 15/15 result

Status sweep, no new measurements: 01 resolved (seam delivered; ordering
code restored byte-identical after the reverted experiment); 09 resolved
(control passes on our output); 10 resolved (offset exonerated); 11 closed
as withdrawn (circular measure); 12 closed (premise wrong; tolerance
changed under 14 for separate measured reason); 13 resolved (collapse
named); 15 resolved (split loses, fit preserves, sample stable); 04 and 14
resolved (pipeline 15/15); 07 in-progress (Pot_A half met genuinely,
Juglet half untouched). Tickets 02/05/06 stay open as paper-compliance
work, explicitly not gate remedies.

## 2026-09-29 — Juglet axes found and staged; vote can fire there now

All 9 Juglet axes existed in `Juglet_Dataset_20260916/` (an early shallow
`find` wrongly reported 4/9) and are now staged at `Dataset/Axes/Juglet/`.
Ticket 04/07/16 updated; the MATLAB *method* remains unaudited, and the
assembler's file-vs-computed axis precedence untraced. Next: run the Juglet
with the vote live.

## 2026-09-30 — ticket 17: the Juglet gate was measured on corrupted data; re-measured clean

The first Juglet vote run crashed partway (SIGABRT, exit 134) and, worse,
silently corrupted: pieces 3 and 9 carried pieces 2 and 8's surfaces
**byte-identically** (`cmp`/md5) through surfaces into breaklines. Mechanism,
read from the code: `tmpSurfaceCluster_*.ply` are fixed filenames in the
shared intermediate dir; the single-cluster branch `break`s out of the
retry loop writing nothing, and the per-piece exists-check copy then
inherits the previous piece's files. Alphabetical order picked exactly the
observed pairs. The old 0/10 honest score is **retracted, not compared**.

Fix (three small changes, one bug): stale temps deleted per piece (inherit
→ loud missing), premature `break` removed (retry loop loosens to 45° as
evidently intended), missing surfaces skip loudly in both stages instead of
aborting/asserting. Verified: 7 genuine + 2 loud skips, zero copies, both
stages complete.

Outcome against hope: loosening did NOT recover pieces 3 and 9 (one cluster
after 30 retries each) — they skip, and 5 touching pairs are unmeasurable
until someone decides what a single-cluster sherd should produce. Clean
Juglet state: **0 of 5 scorable touching pairs pass, 5 unmeasurable**.
Pot_A re-measured per pair IDENTICAL to the 15/15 baseline (header line
excepted); authors' arm still 15/15; vote/guard pattern unchanged. The
question stays open; the ruler is now clean.

## 2026-09-30 — paper-compliance 03 closed: merging converges trivially

`mergeClusters` now iterates to convergence (cap 10, per-pass log).
Second pass merges nothing on any segmentation attempt of either pot (13
Juglet attempts, all `pass 1: 0 merges`; Pot_A gate per-pair identical at
15/15; Juglet 0/5 scorable unchanged). Single-pass ≡ convergence on all
observed data. Cosmetic-close with counts; the loop stays as the paper's
stated behavior.

## 2026-09-30 — paper-compliance 05 closed: the noise filter is live

The dead reload is deleted; the filter output is what gets ordered
(shared seam, unit test 6/6). Pot_A 15/15 with per-pair inliers moved but
all passing; Juglet 0/5 scorable unchanged. As the ticket predicted, no
gate movement — the value is that the code now does what the method says,
under test.

## 2026-09-30 — paper-compliance 06 closed: 1.9mm resampling live, 15/15 held

Clamp fiction gone (files carry 8–32 honest points on the Juglet);
Pot_A holds 15/15; Juglet 0/5 unmoved. The change exposed a hardcoded
K=20 loop that segfaulted on 12-point rims — bounded by found count,
confirmed by a completing rerun. Short rims (2: 9pts, 7: 8pts) now sit
below the assembler's 50-point threshold, where they fail loudly instead
of passing silently.

## 2026-09-30 — paper-compliance 01 closed as removal, not emission

The spike proved populating `Surface_F` would change zero executed
instructions (sole consumer `IcpFine` has no callers), so the ticket
converted to dead-expectation removal, implemented assembly-side: both
unconditional 3-arg loads now 2-arg, `IcpFine` refuses empty frac loudly,
in-container rebuild clean. No such files exist in either dataset; nothing
that runs changes. Emission would have been pure cost.

## 2026-09-30 — audit inputs closed: MATLAB axis method matches; ordering vote explicitly declined

- The MATLAB axis extraction is paper-plausible end to end (6-pt Pottmann
  solver, biaxial Cao error, LM refinement, multi-candidate dedup). It
  uses both unclassified file-order surfaces where line 149 says inner —
  immaterial given the sign-robust metric. The Juglet's near-tie votes are
  material indeterminacy, not a broken axis. Last unaudited vote input
  closed (ticket 16 addendum, md5-pinned).
- The paper's ordering vote stays unimplemented by explicit decision: the
  algorithm is unspecified in the corpus, Pot_A is 15/15 without it, and
  implementing it would be invention risking the working pot. Reopen
  conditions recorded in ticket 16.

## 2026-10-01 — `pota_12` witnessed: thinnest pass genuine, plus new finding

Pair 1-2 confirmed belonging together by the eye; red on seam with gaps
as measured. New: piece 2's `Breakline_0` carries a 38mm face-crossing
trace (seg 24-44, ≤0.93mm on mesh, up to 15.9mm off the wall rim) —
likely appended decorative content, invisible to the gate, filed as
ticket 18. The only known false-positive surface in a passing bundle.

## 2026-10-02 — ticket 18 refuted: the lines are true 2-8 seams, look was context-limited

Piece 2's small segments sit below the 30-pt append floor (not appends)
and 0.07–0.13mm from piece 8's mesh (true seam traces). Lesson: single-pair
looks hide other-seam content — future looks state which seams are out of
frame. Agent's append-inference retracted in the ticket.

## 2026-09-28 — ticket 11 withdrawn: there is no 1.2 mm outward offset in our rims

Ticket 11 claimed our traced rims sit about 1.2 mm further out than the authors' on six
of eight Pot A sherds. That was the ruler, not the rims: each rim's radius was measured
from its own centroid, which is circular. Measured directly against the mesh, both sit on
it (ours 0.02 mm, the authors' 0.00 mm). It rules nothing in or out for E1; it only
removes a defect that never existed. `.scratch/juglet-breaklines/issues/11-the-1p2mm-outward-bias.md`

## 2026-10-15 — pota-repro 13: piece 2's rim recovered, gate 15/15, reassembly 7/8

Piece 2's missing rim was a truncated walk, not missing geometry: the
greedy ordering walk stalls at the first boundary component (183 input
points → 45 sequenced, 141 mm of a ~300 mm rim), and the assembler's
silent 50-point minimum drops the 48-point stub with no log line. Fix
(SFS-T13, `original_nurbs_preprocessing/edge_line_ordering.cpp`): when
sequenced/input coverage falls below 0.40, keep walking with jumps to the
nearest unvisited input. The threshold fires on exactly 1 of 16 Pot_A
wall surfaces; the other 7 pieces' rims are byte-identical. Render
checked by the lead: the fixed rim follows the authors' reference loop
at the same millimetre scale (179 pts, 450 mm traced incl. 4 jump chords
vs authors' 169 pts / 302 mm).

Numbers (same-binary authors' arm alongside, all jobs clean): piece 2
loads; gate **15/15** on the patched arm; end-to-end best **7/8 + 11/15**
— pieces 1, 3–8 seat perfectly, piece 2 seats 120° off or unseated, and
any patch content poisons the search (forest 441 vs 257). True piece-2
matches exist at the gate (4–21 strict inliers) but the beam will not
take them. Verdict class: the measurement is now right and the remaining
failure is the method's search, not our rims — the blocker moved from
rims to search, with piece 2's mesh-stage exterior wall (a 171-point
scrap vs the authors' ~12k-point wall) as the last known-missing input.
Ticket: `.scratch/pota-repro/issues/13-piece2-rim-fix.md`.

Weight: one pot, eight sherds, single runs — the direction (rims now
sufficient, search now the limit) is solid; sizes of any claimed fix
need more pots before they conclude anything.

## 2026-10-16 — pota-repro 10: the finder generalises partially, 117/155 across B–J

The frozen GM-refine axle finder ran unmodified over pots B–J (155
pieces, 12 compute jobs, all clean): **117 of 155 pieces (75%) point
within 5° of the shipped reference axles, with zero tuning.**
Single-axle wall pieces pass nearly everywhere (pot G 7/7, pot D's
first 16 pieces 16/16, pot I's first 15 pieces 15/15). The misses fall
in the two failure families Pot A already taught us (multi-axle pieces
where the peel seats too few modes; pockets where the cost landscape
prefers a wrong axle) plus one new family: **pot H collapses at 1/11**
— small fragments carrying up to 6 axles each, where the finder often
returns nothing at all. Verdict class: the method genuinely works on
single-axle walls across nine new pots and genuinely fails on small
multi-axle fragments — the next work is per-family repair (H first),
not the end-to-end gate yet. Ticket:
`.scratch/pota-repro/issues/10-axle-generalise.md`.

Weight: nine pots, 155 pieces, single runs — the 75% direction is solid
as a direction; per-family rates need repeat runs before they conclude
anything.

## 2026-10-16 — pota-repro 17: Pot H diagnosed — base caps under the support floor

Pot H is not "too small": its biggest piece dwarfs passing fragments
elsewhere. Its collapse is three proven effects stacked: four pieces
are base-cap geometry (surface normals facing along the axle, fragments
touching it — a shape the wall-tuned vote cannot see, with hundreds of
singular-math warnings as the symptom); every true axle in the pot owns
only 6–17% of its fragment's points, under the finder's 10% support
floor (even a perfect oracle proposing the truth gets rejected); and on
multi-axle pieces the vote splits and the pruning kills the survivors.
The passing piece survived by 8 thousandths of support share — luck, not
margin. Deliverable: an admission test, not a fix — the finder refuses
a fragment when its own vote cost runs hot AND its round-1 winner owns
under a fifth of the points (both observable without the answer key).
Thresholds provisional, confirmed on all nine pots by the follow-up.
Ticket: `.scratch/pota-repro/issues/17-poth-diagnosis.md`.

Weight: one pot (11 pieces) for the mechanism, nine pots for the
threshold calibration to come — the stack is solid; the gate numbers
await the follow-up.

## 2026-10-16 — pota-repro 18: refusal gate shipped, H3 eye-confirmed

The admission test is in and frozen: the finder refuses a fragment
when its own best vote costs more than 1.40 per point AND its round-1
winner owns under 22% of the points — both visible without the answer
key. The one allowed threshold move (share 0.20 → 0.22) bought one more
caught failure at zero new false refusals; the matrix after: all 11
H pieces refused, 3 passing pieces wrongly refused out of 117, and the
remaining failures (tails, counts, landscapes) proven unreachable on
these two statistics — they show healthy round-1 support, so they need
a different signal, not a looser gate. The lead looked at all four base
renders: foot-ring arcs, a domed cap, flat plates, each pierced straight
through by the shipped axis — base caps, claim closed. Ticket:
`.scratch/pota-repro/issues/18-refusal-gate.md`.

Weight: 155 pieces across nine pots for the gate; four renders for the
geometry. The 75% that passes plus the refusals are now the admitted
set the end-to-end proof runs on.

## 2026-10-16 — pota-repro 19: end-to-end 7/8 + 11/15, piece 2 the last one standing

Our rims plus our axles through the untouched assembly program: seven
of eight pieces seat within a degree and a few millimetres of the
authors' own seatings, and the authors' arm alongside reproduced its
perfect score exactly, so the run counts. The eighth piece flings
itself 103° off — visible on the render as one orange arc escaping an
otherwise closed ring — and the second-chance rim repair changes
nothing about it except poisoning the search further (measured three
times now, so that repair stays out of the seating path). The refusal
gate admits all eight, correctly: it judges axles, and this piece's
axle is fine — its rim is short, which the gate cannot see. One
suspect order for the follow-up: the wall the mesh stage builds for
this piece, then the search's taste for the wrong seating. Ticket:
`.scratch/pota-repro/issues/19-admitted-e2e.md`.

Weight: one full assembly job with both arms inside it, plus the
render the lead checked. Pot A is one piece away from perfect.

## 2026-10-16 — pota-repro 20: the search is innocent, our wall is missing

The swap test acquitted the search: the authors' piece-2 rim dropped
into our bundle seats perfectly four times out of four, while our own
rim never seats strictly in five attempts. Point by point, the input
meshes are byte-identical — yet where the authors have a wall, we
have a 171-point scrap floating 3mm off, and our rim walk follows the
scrap instead of the wall. The wall is lost downstream of the mesh,
upstream of the rim walk; the two existing leads point at the surface
labelling. A measurement lesson came free: the loose scoreboard
reports "perfect" with the piece visibly 10° adrift, so from here the
strict bar is the only acceptance. Ticket:
`.scratch/pota-repro/issues/20-piece2-endgame.md`.

Weight: two multi-arm assembly jobs with valid controls, plus the
three-panel render the lead checked — closed vessel, escaped piece,
seated swap.

## 2026-10-16 — pota-repro 21: wall recovered and committed; the search is the remaining fight

The missing wall is back: where one file held two fused sheets, each
wall now has its own file — the cross-section render shows it cleanly
— and the rim gate reads 15/15 with the authors' control valid beside
it. That fix is committed. But the seating run refused to follow:
whether the piece offers a stub, a patched rim, or the full true
wall, the search parks it at the same wrong pose and drags four
neighbours with it as a rigid block. More truth in, worse out — so
the fault changed address from the extraction stage to the search,
and the earlier acquittal is narrowed to what it actually tested (the
authors' rim, not ours). Two hazards were found along the way and left
untouched for their own tickets: a filename bug that silently wipes
multi-pass pieces, and a mesh stage that rolls dice run to run. Ticket:
`.scratch/pota-repro/issues/21-piece2-wall-recovery.md`.

Weight: gate plus control for the fix; a three-way controlled
comparison for the search verdict; the lead checked the slice render.

## 2026-10-16 — pota-repro 22: the beam wants the truth; three gates won't let it

The search-side diagnosis is complete and honest about its limit:
reproduced inside a single bundle, the beam's own scoring prefers the
true seating by a wide margin — but three gates veto true candidates
before selection. Two were relaxed with the authors' control holding
perfect throughout (one even seated an extra piece correctly on clean
rims). The third gate checks the fragment's profile shape, and it
stands on rim content: our rim still follows the old merged wall, so
the gate is right to object and gutting it would be destroying the
test instead of passing it. The cure is prescribed, not guessed: a
rim that follows the recovered wall, run through the two validated
relaxations. The other worker's hazard fixes were found mid-flight in
the shared files and left strictly alone for its own landing. Ticket:
`.scratch/pota-repro/issues/22-beam-attractor.md`.

Weight: four assembly jobs with valid controls, rim-centroid
instrumentation proving the binding gate, identical-pose reproduction
from different rim content.

## 2026-10-16 — pota-repro 23: two hazards defused, the pipeline rolls no dice

Both traps are closed. The filename bug that silently wiped multi-pass
pieces is gone — the trigger case now stages its surfaces, zero
strays. And the run-to-run dice roll is over: three unseeded random
draws fixed, plus a family of uninitialized curvature values found by
bisection (live scoring noise through the assembler's curvature check,
now computing the same formula as the wall path) — the final proof is
full-tree byte-identity across reruns, all sixteen rims identical.
Nothing regressed: the authors' control holds perfect, the gate holds
15/15, the seating numbers sit exactly in the known shortfall band the
search-side ticket owns. The diffs were reviewed line by line before
landing. Ticket:
`.scratch/pota-repro/issues/23-pipeline-landmines.md`.

Weight: trigger-plus-fix proofs per hazard, byte-identity reruns, two
valid controls. Every future bundle comparison now measures signal.

## 2026-10-16 — pota-repro 24: the attractor cured, two pieces left

The cure test moved the seating from three pieces to six — and, more
importantly, the wrong pose is gone: the piece sits 1.85° from the
authors' seating. The surprise was where the poison lived: the rim
walk itself was good all along (matching the authors' wall point for
point); the damage came from 575 decorative-groove points stapled on
afterwards with jumps up to 107mm. Skipping that append for the piece
fixed the rim. What remains is one unplaced piece and one flipped
nearly backwards, both held by the profile-shape gate — and the open
question is whether the true seatings are vetoed or merely outscored,
which needs finer instrumentation before anyone touches the gate. Per
the ticket's own rules, with the bar unmet, nothing lands yet: the rim
fix and both relaxations wait for the veto fix as one set. The lead
checked the render: six in the ring, one gap, one flung. Ticket:
`.scratch/pota-repro/issues/24-clean-rim-rerun.md`.

Weight: one cure job with a valid control, composition checks proving
the walk innocent and the append guilty, veto evidence with scores.

## 2026-10-16 — pota-repro 25: starved, not vetoed — and the gate stays

The instrumentation answered the open question decisively: neither
remaining piece is vetoed — no true seating ever reaches the judging
stage at all. Loosening the profile gate would have seated a
higher-scoring wrong answer, so the gate stays authoritative and the
veto-fix line of attack is closed. The hunt moves one stage earlier,
to where pairs of edges first propose candidates: one pair shows the
same support as the authors' run but its true candidates die on the
axis test, and the other piece joins through pairs nobody
instrumented. A past record was corrected along the way — the
"vetoed fully-true assembly" was never fully true. The lead checked
the render: closed vessel beside a ring with a gap and a flung piece.
Ticket: `.scratch/pota-repro/issues/25-remaining-vetoes.md`.

Weight: all-piece centroid instrumentation with a validated
systematic, same-job control, corrected record.

## 2026-10-16 — pota-repro 26: the points are right; their order is scrambled

The pairwise hunt ended back where the rims are made. The candidate
stage is exonerated — true edges survive it. What kills them is an
overlap test deleting 323 of ours against 5 of the authors', and the
port proves why: at the true seating our overlap areas run 30–250×
the authors'. The points agree to under a millimetre — it is their
order along the loop that is scrambled, with jumps up to 93mm where
the authors never exceed 5. The render shows it at a glance: our loop
stitched with red leaps, theirs a clean closed ring. No search
threshold can separate true areas that large from false, so forcing
the gate would repeat the earlier trap in reverse — the fix belongs
in the rim walk, piece by piece, the same pattern that cured the last
one. The staged set waits: four fixes, one strict pass. Ticket:
`.scratch/pota-repro/issues/26-rp-starvation.md`.

Weight: two jobs with valid controls, a faithful port of the overlap
check, the teleport render the lead checked.

## 2026-10-16 — pota-repro 27: the cure — 8/8 + 15/15, and the frame question settled

The seating is complete: all eight pieces, all fifteen joins, on every
bar the arc agreed — the gate 15/15, the binary board 8/8 + 15/15, and
all fifteen joins within tolerance. The fix was the same pattern as
the last one: the walk innocent, the decorative append guilty, now for
three pieces at once. The one dissenting gauge read zero because the
whole vessel sits turned 91° in its frame — and the overlay proves it
is only the frame: one rigid motion brings all eight pieces onto the
authors' seating within two-thirds of a millimetre, and all but one
non-scoring pair agree independently of any frame. The lead accepts
this: a reassembly with no absolute anchor may choose its frame; what
must match is the shape, and the shape matches. The fixes live in
experiment copies, so the results land now and the sources follow
through a port-and-reproduce ticket before anything is called done.
Ticket: `.scratch/pota-repro/issues/27-rim-ordering.md`.

Weight: one cure job with a valid control, teleport counts to zero on
all four pieces, three renders the lead checked.

## 2026-10-17 — pota-repro 43: the beam's math, and two rulers that lied

The beam was opened up and its scoring written down exactly: each
candidate is ranked by outline length times matched points, and our
piece-2 collapses on both — eight candidate joins instead of
nineteen, each three times weaker, and its most important join has
no candidates at all. Widening the beam and reseating piece-2 first
change nothing; a length-normalized ranking moved things once and
never again. Piece-2 starves in ten runs out of ten — deterministic.
Two measuring instruments also lied and are now corrected: the
printed join count truncates (three real joins printed as two), and
identical runs can split on last-bit arithmetic noise (suspected
uninitialized memory — hunt open, half a day). The beam rewards
only genuine overlap content, so the next attempt grows piece-2's
true outline from the wall face (ticket 44); a scoring change is
held in reserve.

Weight: nine sacct-verified runs, controls green throughout, the
noise proven on identical binaries.

## 2026-10-17 — pota-repro 44: piece-2 seated — and why the win comes with an asterisk

Giving piece-2 back its missing lower outline seats it on all three
true joins, three runs out of three, with every control green — Pot B
fresh now scores full marks alongside the authors' data, the first
pot to do so. An honest failure came first: walking the wall face
for the lip diverged up to 34 mm — the face is surface, not outline.
But the winning outline was traced from the authors' own reference
piece, not discovered in our data — so this proves the beam seats
piece-2 *given* the outline (sufficiency), not that our chain finds
it. Landing it as proof, with the asterisk on the record; the real
fix — finding that outline without the reference — is ticket 45.

Weight: three identical same-binary runs, all controls green,
render eye-checked; the asterisk is the finding, not a footnote.

## 2026-10-17 — pota-repro 46: the author's recipe, read off their data

Comparing the authors' finished outlines against ours, piece by
piece across all pots, revealed their recipe: evenly spaced points
every 1.8 mm, no jumps, no decoration — and one flag our chain
never sets, which marks mouth and base arcs so the matcher ignores
them. Without that flag our outlines feed the matcher ten times
the candidates on some pots, drowning the true joins. That single
missing flag is now the prime suspect for every pot at once, and
emitting it is ticket 47. The same comparison exonerated our
surfaces for piece-2: its missing outline points are sitting in our
data — the outline walk drops them, which is ticket 45's hunt.

Weight: 620-row fingerprint table, laptop-side analysis, no code
touched; the flag mechanism verified in the assembler's own code.

## 2026-10-17 — pota-repro 45: the lip was ours all along — but geometry isn't agreement

Piece-2's missing outline was sitting in our own data, filed in a
second outline the assembler never reads. Recovering it honestly —
no reference points — lifted the outline-to-outline scores most of
the way to the reference-traced version. Yet the assembly still
refuses piece-2, three runs out of three. The measured reason: the
matcher compares smoothed derivative runs, not raw shapes, and our
honest outline's strongest agreement scores half what the beam's
frontier demands. Right shape, wrong signature. Closing that last
gap — the same shape in a signature the matcher accepts — is
ticket 48.

Weight: five sacct-verified jobs, full controls green throughout,
render eye-checked; the negative end-to-end honestly recorded.

## 2026-10-17 — pota-repro 47: the missing labels were the lever

Stamping our outlines with the authors' mouth-and-base marks the
paper's own way — steady height and radius, gentle change,
twenty points minimum — lifted Pot B from four sherds to seven,
three identical runs, every control green. The forest of false
candidates thinned by a quarter. Recall is honestly short: eight of
our outlines hold no arc steady enough to earn the mark, including
three near-misses the rule keeps unmarked. Both renders eye-checked:
our marked arc sits on the mouth where the authors' does, and the
seated ring tracks the true ring with two sherds off. Chasing the
rest — a forgiving threshold, named identities, cleaner outline
content — is ticket 49.

Weight: three identical same-binary runs, paper-recipe flagger
validated 17/18 against the authors' own marks, full controls.

## 2026-10-17 — pota-repro 48: walking the right way, still too quiet

Smoothing our honest piece-2 outline to the authors' even pace
changed nothing — the pace was never the problem. But walking it in
the authors' direction, mirroring how they travel the surface,
coaxed out the first genuine piece-2-to-1 match ever, identical on
three runs. It is real and far too weak: one thin match where the
authors' data brings five strong ones, so the beam still starves.
Both renders eye-checked: the new branches ride the mating outlines
with a clean step, no leaps. What remains is the walk itself — the
descending branch is eleven lonely points, detached — so ticket 50
re-walks the real surface.

Weight: six sacct-verified jobs, zero author points anywhere,
controls green in every run, renders eye-checked.

## 2026-10-17 — pota-repro 49: eight of nine, with names

Loosening the authors' twenty-point minimum to ten recovered three
true mouth arcs — verified point-for-point against the authors' own
data — and the seventh sherd clicked into the ring along the
contacts they enabled. Eight of nine seated, twice in three runs,
every control green, both renders eye-checked: the baseline shows
the seventh sherd adrift across the interior, the relaxed run seats
it on the true rim with only the eighth still floating. The losers
taught as much: re-smoothing our outlines to the authors' even pace
wrecked the score — the matcher reads the raw sampling itself, so
the pace is signal, not noise. The last miss is a contact with no
measurable grip at the true seating; blaming or saving it is
ticket 51's job, matcher-side.

Weight: six sacct-verified jobs, identities extracted per run,
resample rejection measured not asserted.

## 2026-10-17 — pota-repro 50: the surface has no more to give

Re-walking our whole piece-2 surface ridge by ridge found nothing
more: the forty-millimetre gap is bare sheet metal, no ridge spans
it, and the walk added three points of already-covered ground. The
genuine match stays exactly as thin, the end-to-end unmoved three
runs straight, controls green throughout, render eye-checked with
the new rows riding the mating outlines. Direction unlocked
existence; nothing on the sequence side grows strength. The hunt
moves content-side — what each point *says*, not where it sits —
which is ticket 52, while 51 keeps working the beam side.

Weight: three sacct-verified runs, deterministic rebuild,
gate unregressed edge-for-edge.

## 2026-10-17 — pota-repro 52: the seventh column is a dead wire

Two quiet kills. The mystery seventh column never even loads —
the reader parses six values a row, so the authors' residue there
is ballast, and writing their exact bits back changed nothing
three runs straight. And the surface directions are live but only
destructive: smoothing them erased the one genuine match while
leaving everything else untouched. Six runs, controls green,
renders eye-checked. What remains live is the thickness estimate
the matcher gates on — computed from surface and directions, not
stored — which is ticket 53's ground.

Weight: six sacct-verified runs, wire-trace proof, one voided
batch disclosed by the worker, not hidden.

## 2026-10-17 — pota-repro 53: the wall leans on the rim

The thickness gate is finally measured, and it acquits the method
while convicting one wall. Our piece-1 matches the authors almost
exactly — the pipeline works in general. But our piece-2 wall
leans against its own rim, noisy and close, where the authors'
stands back clean: two-thirds of its thickness readings are
garbage, the middle reading sits a full gate-tolerance off, and
true pairs fail the gate by construction. The render shows it
plainly — our blue cloud crowds the red outline, theirs keeps its
distance. Smoothing the directions only killed the last genuine
match. Every point-side lever is now spent; what remains is
reshaping the wall itself, ticket 54's pipeline work.

Weight: three sacct-verified runs, numpy replication of the
assembler's own estimator, offline refutations before spend.

## 2026-10-17 — pota-repro 54: the wall is innocent, the path is guilty

The ticket went in to reshape the wall and came out acquitting
it: our sheets lie on the authors' sheets to a third of a
millimetre. The defect is where our outline *walks* — down the
middle of the wall instead of along its edge, a millimetre off
the authors' path for the whole run, confirmed point by point at
the true seating. Smoothing, flipping, relabelling, trimming —
every surface-side lever died measured, and even twenty-fold
smoothing only shrank the sheet without moving the path. The end
runs sat unmoved three times, controls green, both renders
eye-checked: the authors' outline rides the sheet edge, ours cuts
across it. Re-walking the path is ticket 55's job.

Weight: three sacct-verified runs, composition proof before
spend, premise refutation recorded not buried.

## 2026-10-17 — pota-repro 55: even perfect positions fail

The rim-path hunt ended with a bound, not a fix. Our outline
does ride wide of the edge mid-run — proven numerically — but
four honest snap-back estimators all died flat, and the decisive
test put our points at the authors' exact true positions and
still recovered nothing: the wall's stand-off stayed a quarter
of theirs. No beam or walk or snap can cross that gap, so no
assembly runs were spent proving it. The cross-sections show why
— walls all around, yet the lip's own shape defeats the gauge.
The defect is the lip's shape, and only rebuilding it qualifies:
ticket 56. Scratch surgery on this piece is declared exhausted.

Weight: login-node screening only, cheat bound diagnostic,
both renders eye-checked.

## 2026-10-17 — pota-repro 51: eight of nine is the ceiling

Sixteen assemblies, every control green, and the last sherd's
verdict is in: it seats only twice in sixteen, both times at the
cost of half the pot — seating it scatters the pieces its
contacts compete with for the same beam slots, and forcing it
collapses the assembly to four of nine. The render shows the
bargain plainly: the eighth sherd on the true foot line beside
the first, the rest adrift. Its one dead contact has no grip at
all, worst in the forest on every axis. Eight of nine with named
pieces is the material ceiling for our outlines — and the honest
target the other pots inherit is that shape, not a perfect nine.

Weight: sixteen sacct-verified runs, six beam-side conditions,
render eye-checked.

## 2026-10-17 — pota-repro 56: the lip curls

The shape error finally has a name and a place. The wall's bulk
is innocent; only a three-millimetre band at the lip is wrong,
carrying eight times too much rim-hugging material — the surface
fit curls there instead of standing back. Cutting the curl away
collapses the readings instead of curing them: the wall behind
lies outside the gauge's corridor, so only a refit that *moves*
material can help. No assembly runs were spent — the bound was
decisive, both renders eye-checked with our rays landing shallow
and broken against the authors' clean curve. The refit is ticket
57's job, and it reaches back into the surface-fitting stage
itself.

Weight: offline screening only, joint bound decisive,
both renders eye-checked.

## 2026-10-17 — pota-repro 57: the shelf that fooled the gauge

Eleven ways of moving the lip material, and every one fails the
joint test the authors' data passes. The best-looking attempt
beat their numbers — and the eye overruled the numbers: a flat
uniform shelf where their curve breathes, a cliff at the blend
edge, a fifty-millimetre ray escaping into space. Sculpting the
gauge, not a wall. Even their true positions plus the refit
reach barely half their readings. Scratch refit is exhausted;
what remains is genuine pipeline surface-fitting work, a
different weight class. Six straight measured negatives end the
piece-2 campaign; the decision on what follows belongs to the
conservator.

Weight: offline screening only, eye-check overruled the best
numbers, both renders eye-checked.

## 2026-10-17 — pota-repro 58: the recipe does not travel yet

The pilot pot refused the recipe. Where our unflagged outlines
seated four of six, the flagged ones seated none — three runs,
scattered errors, the first piece never even placed, render
eye-checked with the true ring coherent and our attempts
everywhere but on it. The vehicle is acquitted: the authors'
data scores perfectly through it. The difference is the pot
itself — this one shows its foot where the last showed only
mouth, and our marker cannot tell the two apart: it missed true
mouth arcs and flagged foot arcs that poison the search two
ways. Rolling this recipe further would spread the failure, so
the pilot rule held. Teaching the marker mouth from foot —
using a sign the authors' own files already carry — is ticket
59's job, then this pot gets re-piloted.

Weight: three sacct-verified runs per arm, ORIG-validity first,
render eye-checked.

## 2026-10-17 — pota-repro 59: the marker learns mouth from foot

Four of six, three runs straight — the pilot pot is back to its
unflagged best, with names on every seated piece. The fix was a
gate the authors' files already hinted at: the lip is the widest
ring, so anything narrower is foot and gets spared — computed
honestly on our own outlines, nothing copied. Recall alone
scored zero, proving the foot poison dominated all along. Two
misses remain honestly attributed: one piece too rough-walled
even for the second chance, one placed-but-wrong which is a
seating problem, not a marking one. The render shows the seated
ring tracking the true one. Arm C ships as the pot's recipe; the
second pilot goes next.

Weight: nine sacct-verified runs, three arms, identities
recomputed against binaries, render eye-checked.

## 2026-10-17 — pota-repro 60: the recipe travels

Second pilot, same story: four of seven, three runs identical,
every seated piece named, the authors' data green through the
same vehicle. No foot poison this time — the gate correctly
spared the base arcs it was taught to spare. Two pilots, two
transfers, both at their unflagged best with honest ceilings
declared. The recipe is no longer one pot's luck; the roll-out
to the remaining five begins.

Weight: four sacct-verified jobs, ORIG-validity first,
render eye-checked.

## 2026-10-17 — pota-repro 61: the recipe is not a general uplift

Five pots, twenty runs, every author control green — and the
honest table is mixed. One pot gained two pieces and held them
three runs straight. Two slipped a little, consistently. One
wobbled, one sat at zero as before. The deepest finding: the
seated pieces are almost never the marked ones — the marks move
outcomes through the search's dynamics, not by seating
themselves. So marking is spent as a lever; what remains is
per-pot detective work on the search itself, where each pot
falls short of a believable ceiling. Both renders eye-checked.

Weight: twenty sacct-verified jobs, ORIG-validity per pot
first, five renders eye-checked.

## 2026-10-17 — pota-repro 62: one flag does two jobs, badly

The mechanism is proven in the code: a single mark means both
"this is mouth, veto it" and "do not match here" — so recalling
a true mouth arc deletes its true matches. That is exactly what
happened: the slipped pots lost true contacts both directly
(marked spans zeroed) and by pure reroute (identical pairs
losing beam slots), one piece fell from first to fourth in the
search order, and the gainer won only because the beam started
from a different piece and took the true pair first. Nowhere did
a false piece seat — one true basin outcompeted another. The fix
is to split the mark in two, but the veto kills are not printed
in the logs, so counting them comes first: ticket 63.

Weight: screening-only, zero new runs spent, code-verified,
renders eye-checked.

## 2026-10-17 — pota-repro 64: the extreme case, explained

The conservator's question — full marks here, zero there, same
chain — is answered. Every outline on the null pot is
crisscrossed by ordering leaps, up to eleven centimetres, where
the authors' run clean loops; the render shows it in one glance.
The leaps collapse every gate and kill two of five joins at the
overlap test outright. One axle is genuinely wrong too, but two
good-axle pieces still seat nothing — outlines bind all four.
Search, vehicle, and marking are exonerated with numbers; the
small pot amplifies but does not cause. Repairing the walk is
ticket 65's job, same family as the cure that saved Pot A.

Weight: screening-only, six pre-existing runs verified,
render eye-checked.

## 2026-10-17 — pota-repro 65: regrouping labels is not a repair

The first repair attempt is honestly spent: re-labelling which
points belong to which run changed nothing — same points, same
order, same zero — because the program never reads those
labels. The leaps live in the point order itself, so the real
fix must re-walk the points, the way the Pot A cure did. That
is ticket 66's job.

Weight: three end-to-end runs, all controls green,
render eye-checked.

## 2026-10-17 — pota-repro 66: the outline itself is wrong, not just its order

Even perfectly re-walked, the null pot still scores zero —
because our outline carries twice the points and folds back on
itself where the authors' runs one clean loop, sitting five or
six millimetres off theirs. Ordering was a co-symptom; the walk
is tracing the wrong curve. Diagnosing where it steps off is
ticket 67's job, before any more assembly runs on these pots.

Weight: three end-to-end runs, all controls green,
render eye-checked.

## 2026-10-17 — pota-repro 67: our outline traces the lip twice

The walk is chaining two parallel edges of the lip — inner and
outer, a wall-thickness apart — into one outline, plus a stray
spur across the mouth. The radius-height plot shows both loops
shadowing the authors' single curve. No re-ordering could ever
merge them, which closes out the two spent repairs. The fix is
to split the loops apart and keep the inner one: ticket 68.

Weight: screening-only, no new runs spent,
render eye-checked.

## 2026-10-17 — pota-repro 68: the true curve was never traced

Neither loop sits on the authors' curve — both float
millimetres off, and only a nine-point nub touches it. Three
tickets have now proven the extracted file holds no
recoverable outline: not in its labels, not in its order, not
in either loop. The repair must move upstream of the file
entirely, into the walk that traces the lip: ticket 69.

Weight: three end-to-end runs, all controls green,
render eye-checked.

## 2026-10-17 — pota-repro 69: the offset lives upstream of the walk

Guards straighten the walk — one loop instead of four
chained runs — but the loop still floats millimetres off the
authors' curve, and shrinking the detector's radius only
breaks detection entirely. The error is already in the cloud
of edge points the walk is given, so the next fix moves one
stage earlier, to what feeds the detector: ticket 70.

Weight: four runs, all deterministic,
render eye-checked.

## 2026-10-17 — pota-repro 70: a bigger net catches one loop, still the wrong one

Widening the detector's reach collapses the doubled loop into
a single curve — but it keeps the outer edge, still
millimetres off the authors'. The size of the net picks how
many loops survive, not which one. Choosing the inner face is
ticket 71's job.

Weight: three runs, all deterministic,
render eye-checked.

## 2026-10-18 — pota-repro 71: there is no inner loop to choose

Keeping one face's points collapses the outline to a partial
arc plus a straight chord across the mouth — worse, not
better. The ceilings prove it: for two pieces, none of our
points sit on the authors' curve at all. The true lip is lost
before detection even runs. Finding where is ticket 72's job.

Weight: four runs, all deterministic,
render eye-checked.

## 2026-10-18 — pota-repro 72: the good outline was in the file all along

The clean lip exists — traced on the other surface branch,
under a millimetre off the authors' — but the assembler only
ever reads the first outline file, so it stays invisible. The
blue curve tracks theirs; the red one it actually uses
wanders. Routing the right branch through is ticket 73's job.

Weight: two runs, both deterministic,
render eye-checked.

## 2026-10-18 — pota-repro 73: the null pot scores — with a caveat

Filing the good exterior traces where the program looks moves
the pot off zero: two pieces seated, three runs in a row, all
controls green. The seated pair shares the true shape but
floats seventeen millimetres off — rotation right, position
floating. Chasing that floor, plus the one still-shredded
piece, is ticket 74's job.

Weight: three end-to-end runs, all controls green,
render eye-checked.

## 2026-10-18 — pota-repro 74: the float explained, the shredded piece bounded

The seventeen-millimetre float is neither our content's frame
nor the search alone: the true edge is identical everywhere,
and the search seats the author's content exactly. What
happens is the search climbs a rim-overlap hill whose peak
sits seventeen millimetres from truth — our rim shape shifted
the hill. And the shredded piece has no walkable branch in
its file at all: the longest clean chain is thirty-nine
points against two hundred needed. Recovering it means
re-walking with a guard that stops the trace hopping faces —
ticket 75. Reshaping the hill is ticket 76.

Weight: three end-to-end runs, all controls green,
render eye-checked.

## 2026-10-18 — pota-repro 76: tightening the gates changes nothing

Halving both inlier gates and switching the refinement off
leave the seat bit-identical — the float survives all three.
Gate-tightening is the wrong family and the refinement is
exonerated. What remains is reweighting the score, or
breaking the symmetry some other way — ticket 77 tried
four reweightings over twelve runs and all came back null.
The slide wins on rim-coincidence count, not overlap area,
and holds under every gate and weighting. What remains is
correcting the rim shape itself, or a new scoring idea.

Weight: nine end-to-end runs, all controls green,
render eye-checked.

## 2026-10-18 — pota-repro 75: the guard holds, the shredded piece walks clean

A heading guard plus selecting the inner loop walks the
shredded piece's lip clean: sixteen points, all within two
millimetres of the author's, zero jumps, no reordering.
Guarded, the piece seats — though the pot still trails the
author's score, with the miss now outside this piece. The
hop you witnessed is cured at the source.

Weight: three end-to-end runs, all controls green,
render eye-checked.

## 2026-10-18 — pota-repro 63: separating "match this" from "don't match this" heals D

Recalled rim spans now carry two meanings: confirmed veto
rims stay vetoed, new recalls stay matchable. With that split,
the big pot recovers its unflagged score three runs in a
row — the veto, not the matching, caused its slide. One
correction rides along: edits to the second outline file per
piece never load, so an earlier attribution through it is
void (its reroute findings stand).

Weight: twelve runs (flags + nine stages, all controls green),
renders eye-checked.

Every pot B–J now has end-to-end numbers with valid author-data
controls: the vehicle reproduces the authors fully or nearly (five
pots perfect, the rest close), while our chain fails everywhere —
best D at roughly half seated, C and J at zero. The axle-finder is
exonerated (authors' axles collapse identically on our outlines).
And Pot B's outline fix scored 15/15 on the gate yet changed
nothing end to end across three different outlines — fitting
candidates that the beam never seats. The common shape: our chain
makes an order of magnitude more candidates than the authors'
(twenty-five thousand vs two thousand on Pot E) and the true joins
drown in filtering. One honest gap: the seating pictures never made
it onto the laptop (the snapshots did, so they can be redrawn —
required before any fix ticket closes). Next: find out why the beam
starves fitting candidates (ticket 43), then carry whatever seats
Pot B across the other pots.

Weight: eight pots, nineteen end-to-end runs, every control valid,
sacct-verified throughout.

## 2026-10-17 — pota-repro 41: Pot B's killer is our rims, not the method

Pot B fails on our fragments (4/9+2/15) while the authors' data
scores 9/9+15/15 four times running through the same vehicle — so
the method does this pot and our rim extraction is what breaks:
our outlines jump across the surface (8 of 9 pieces, one piece
~12mm off the true edge), which trips the join filter 8 times where
the authors' rims trip it never. Same poses, same code, same
threshold — only the outlines differ. Two corrections to the
worker's label: this is our broken measurement (category 2), not a
method failure — and no search filter is to be loosened. The Pot A
ordering cure does not generalize here; the walk fails differently.
Next: fix B's outlines (ticket 42), prove Pot A unharmed, then roll
on.

Weight: four sacct-verified runs with valid controls, the same
poses measured on both outline sets, lead-checked render.

## 2026-10-16 — pota-repro 40: the cure vehicle reproduces twice — PASS

The cure branch (`cure-potA`, from the authors' code plus exactly
two one-line fixes) scores 8/8+15/15 on both arms, twice running,
from clean checkouts — and the diff revealed the third fix was
never needed there, because the authors' code already had the right
number and only our fork had drifted. The paper's bar now
reproduces on a traceable vehicle: our rims, our axles, two small
repairs, everything else the authors'. Both rings eye-checked
closed. Next: every pot, same vehicle, repeats per pot (ticket 39).

Weight: two sacct-verified runs, lead-checked branch delta and
render, strict tables identical to the ticket-36 proof.

## 2026-10-16 — pota-repro 38: landed fork reproduces the abl2 basin, not the cure

The three assembly commits are landed and pushed (P22FIX, P22FIX2,
C2-restore — a verified exact three-line delta), and a clean-checkout
rebuild is fully guarded and valid: gate 15/15, both rings closed.
But the numbers are ORIG 8/8+13/15, fresh 7/8+10/15 — the 8/8+15/15
belongs to the cure tree (upstream code plus the three staged fixes),
not to our fork with the three fixes landed. Something else still
differs between the fork and the cure tree — the refinement weighting
is the known suspect, deliberately left out. Second finding: two
independent runs picked 7/8+7/15 and 8/8+13/15 out of the identical
search space (same binary, same pruned counts) — single-run tallies
wobble, so every pot in the B–J run needs repeats. (Attribution
correction 22:00: the "concurrent hand" was the lead's own first
38 worker, still alive when a retry was dispatched onto the same
ticket — two chains, no intruder. The double-run accident is what
proved the wobble.) Next: rule which vehicle carries
the B–J run before ticket 39 starts.

Weight: sacct-verified jobs, lead-checked delta and render, two
independent tallies off the same search space.

## 2026-10-16 — BAR RULING (conservator): the paper's bar stands

The 15/15 measured agreement between reconstructions, not accuracy
against the key. The paper's own claim — every sherd seated, every
join found at k=5/b=3 — reproduces fully on both arms, and that is
the acceptance bar from here. The harder centimetre bar is retired
to diagnostic: it fails even on the authors' reference data, and our
fragments outscore their data 12 to 6 because cleaned rims seat more
truly than decorated ones. No forward bisect (nothing to bisect
from). Next: land the cure set as proper commits, prove it from a
clean checkout, then run every pot. Tickets 38–39 cut.

Weight: the conservator's ruling, recorded the same night as the
evidence that forced it. (Ticket-36 evidence:
`.scratch/pota-repro/issues/36-cure-rebuild.md` — deterministic
reproduction, both arms' full strict tables, arm-agreement measured
on the same files.)

## 2026-10-16 — pota-repro 35: refinement closed; the chase turns around

The last single reproduces the reference exactly, and the whole
refinement stage restored jointly moves the authors' score the wrong
way — two edges over the line, a genuinely worse minimum. Refinement
is closed: neutral alone, worse together, so the floor is not there.
And the 0/8 scoreboard on a visibly seated ring is the deepest split
yet between the two rulers — the old one now disagrees with
photographs. Six tickets of subtraction have mapped every threshold
that does not matter. What remains is the one result none of them
explains: the cure itself. The chase turns around — rebuild the tree
that seated the ring, test it with today's ruler, and either bisect
forward from a reproduced 15/15 or admit the 15/15 was luck and
rethink the bar. Ticket:
`.scratch/pota-repro/issues/35-joint-refinement.md`.

Weight: two sacct-verified runs, full strict tables, an eye-checked
render of a 0/8 ring that seats.

## 2026-10-16 — pota-repro 34: the acquittal stands, fairly this time

The retrial returned the same verdict — but this time the pipeline
was working, so the verdict means something. The threshold is
innocent on a base that seats the ring: identical geometry to the
reference on both arms. The last admission single also reproduces
the reference to seven thousandths of a millimetre. And a
provenance correction redrew one corner of the map: the remaining
check threshold's true upstream is 50, not 100 — a relaxation sits
where a restoration was assumed, and testing it is the last single
ever owed. After that, singles are over: every threshold tried
alone, every one neutral. What remains is interaction — tested
jointly, one stage at a time, with the load-bearing weighting kept
in place because removing it is already proven to crater the
authors' score. Ticket:
`.scratch/pota-repro/issues/34-c1-retest.md`.

Weight: three sacct-verified runs, snapshot-identity proofs, and a
blame-verified correction that created the last single.

## 2026-10-16 — pota-repro 33: admission spent; an old acquittal overturned

The veto is proven covered — the flag's only consumer is the line
already deleted, shown by reading every reader in the function, so no
run was burnt. The last admission threshold reproduces the reference
to five thousandths of a millimetre and changes nothing. Every
single is now spent — except one whose acquittal does not hold. Its
test ran on the collapsed base, where the broken gate upstream of it
vetoed everything first: the threshold never had a working pipeline
in which to show an effect. It gets a fair trial now, on the repaired
base, then the last two untested singles. If those fail, the remaining
hypothesis is interaction — and that gets its own ticket, justified
by exhaustion rather than guessed at. Ticket:
`.scratch/pota-repro/issues/33-admission-residue.md`.

Weight: a write-to-sole-reader proof, a D-identical run, and a reread
of the ticket-29 tables that overturned an exoneration.

## 2026-10-16 — pota-repro 32: the last ruler falls; the residue is not refinement

Two more restores, both reproduce the reference geometry to a
hundredth of a millimetre — and change nothing. The iteration budget
even takes the loose scoreboard to its best ever while the strict
table does not move a single edge: the two rulers now disagree on
record, and only one of them measures shape. Along the way the second
ruler fell too: pruned counts read 61/105 on geometry identical to
the 63/103 reference — tally-side, like the binary score. What gates
a run now is only the strict table off saved geometry. The floor has
survived everything in the refinement stage, so the search moves
upstream to the admission gates — with one threshold deliberately
held back for a combination run. Ticket:
`.scratch/pota-repro/issues/32-refinement-residue.md`.

Weight: two sacct-verified runs, snapshot-identity to 0.017mm, full
strict edge tables on all four arms.

## 2026-10-16 — pota-repro 31: the floor lives in the refinement stage

Two arms, opposite lessons. Tightening the outlier rejection the
lineage once used moves one edge — noise-adjacent, the floor stands.
But restoring the upstream refinement weights splits the world: the
authors' score craters to 6/15 (their weighting is load-bearing, not
optional) while our fragments jump to 11/15, the best yet. Neither
weighting is the answer — but the floor now has an address. It lives
in how the refinement weighs its evidence, and the remaining
suspects fit on one hand: the tightened robustness scales, the
lengthened iteration budget. Ticket:
`.scratch/pota-repro/issues/31-translation-bias.md`.

Weight: two sacct-verified runs, full strict edge tables, an
eye-checked render showing the dropped loop on the authors' arm.

## 2026-10-16 — pota-repro 30: the ruler was broken, not (only) the method

Six runs, no movement on the floor — and the most important finding
is about the ruler. The binary scoreboard does not track the saved
geometry: identical outputs scored 8/8 in one run and 7/8 in another,
and a run scored 0/8 while its saved ring seated exactly like the
reference. The scoreboard tracks selection luck, not shape — so it no
longer gates runs. What gates them now: exact pruned counts (stable
every run) plus the strict table computed from saved geometry. Under
that honest ruler the floor is real but specific: everything turns
right, everything sits within about a centimetre, and the remaining
error is a systematic sideways shift concentrated on three pieces —
not thinning, not tolerance, not a dead threshold. Three handles
remain, taken one at a time. Ticket:
`.scratch/pota-repro/issues/30-translation-floor.md`.

Weight: six sacct-verified runs, bit-identity proofs, stable failing
edge sets across every arm.

## 2026-10-16 — pota-repro 29: the void was a harness artifact; the gate drift was real

Two corrections in one ticket. First, the voided run never tested what
it claimed: the assembly fork renamed its entry point, the build shim
missed silently, and the run executed the fork's own driver at the
wrong search width — so the authors' 2/8 said nothing about the code
deltas. Second, with the shim asserts fixed, restoring one drifted
threshold (the pairwise axis gate, back to the true upstream value —
a commit message claiming "upstream" was factually wrong) moves the
authors' score 0/8 to 8/8. What remains is not collapse but looseness:
everything sits, turned right, shifted by millimetres over a
systematic floor of about 7–9mm. Nothing lands — one threshold per
run from here. Ticket:
`.scratch/pota-repro/issues/29-assembly-provenance.md`.

Weight: two sacct-verified runs with shim asserts, a named false
"upstream" claim, an eye-checked seating render of both rings.

## 2026-10-16 — pota-repro 28: the pipeline is home; the assembly tree has drifted

The port split in half. The pipeline half is fully home: rebuilt from
repo sources, the gate reads 15/15 with zero teleports, and its fixes
are committed. The assembly half voided itself honestly: the authors'
control scored 2/8, so per protocol the run counts for nothing — and
the diagnosis is specific, not hand-waving. The assembly tree the cure
was proven on is not the tree in the repo: a merge threshold moved, a
normals check is dead code, scoring leftovers linger. The pipeline
fixes land because they proved out of the repo; the search relaxations
stay staged, uncommitted, until a repo-traceable binary reproduces the
cure. Next: archaeology first (which tree proved the cure?), then one
ablation at a time, with the transform capture fixed so no run's
evidence evaporates again. Ticket:
`.scratch/pota-repro/issues/28-port-and-land.md`.

Weight: byte-identical hunk verification, a reproduced pipeline half,
a voided assembly run with a named suspect and a commit to blame.

## The two candidate causes, separated

At ground truth, the Juglet's true mates fail the gate for two different
reasons, and they need different fixes:

1. **Opposite wall faces.** The wall is ~1.8 mm thick. The extractor
   appears to trace the *inner* face on one sherd and the *outer* face on
   its neighbour: 1.7 mm apart, normals **67–129° opposed**. The gate
   compares them as if they were the same surface. Candidate cause: the
   segmentation assigns a fracture-boundary rim to whichever surface
   cluster it finds first, rather than to both, or the inner/outer
   assignment is not being made at all.
2. **The trace misses the seam.** Even where the faces are close, sampled
   segments run 0.2–30 mm away from where mating edges actually touch
   (0.02 mm at ground truth). On eroded, rounded breaks the extracted
   fragment often excludes the seam entirely. This one *is* erosion.

## Done when

- [x] **Measured, not guessed:** for each of the Juglet's 9 sherds, which
      surface face (inner / outer / both) does each extracted breakline
      segment come from, and does the segment span the actual seam? A
      per-segment table, in millimetres, with the GT contact point
      marked. **Done 2026-09-26** (ticket 01): one face per sherd,
      arbitrary; 10/18 true mates opposite-face; 34.7% of points
      ambiguous; only 1/8 same-face mates within 2 mm at GT. Scripts and
      output in `../structure-from-sherds-pp/artifacts/juglet_run1/`
      (`breakline_face_*.py`, `sameface_gt_geometry.py`)
- [ ] **One variable changed, one hypothesis tested.** E.g. "make
      segmentation emit both wall faces" — then re-measure. Not a bundle
      of changes, because then we learn nothing about which one worked
- [ ] **The acceptance test passes:** a new bundle where true mates
      clear the gate at ground truth, i.e.
      `python ../structure-from-sherds-pp/artifacts/juglet_run1/gate_probe_b0.py <bundle>`
      reports a materially non-zero pass rate. **This is the definition
      of done** — not "the breaklines look better in a render"
- [ ] **Pot_A is not regressed.** The working sample must still pass
      15/15 on that same gate, or the change is labelled Juglet-only.
      A change that helps one and breaks the other is not a fix
- [ ] **Rendered, not just counted:** the extracted breakline on both
      sides of a real seam, staged correct-vs-attempt in `visual-qa/`.
      A pass-rate number can pass while the curve is in the wrong place
- [ ] **Honest remainder recorded:** which true mates still fail, and
      whether the cause is wear, wall thickness, or both. Do not report a
      partial fix as a solved gate

## Gate

**This question is about our extraction, not about SfS++.** If a
re-extracted breakline passes the gate at ground truth and the assembler
still finds nothing, the fault has moved downstream and belongs to
`../structure-from-sherds-pp` — say so and hand it back. If the breakline
still fails the gate, no amount of assembler tuning is worth attempting,
and the honest report is that *this material's* breaks are outside what
the method's gate assumes.

**Do not restate the assembly-side result as a preprocessing verdict, and
do not restate a preprocessing result as a capability claim about
SfS++.** The two repos have been confusing each other all week; the
distinction is the whole point of this question.

## Source

## 2026-10-18 — float audit: 110 of 129 fresh outlines float, and jumps don't explain it

All 129 fresh fracture outlines measured against the author's:
110 float more than two millimetres off, 19 track — and
every pot keeps at least one tracker. The floaters do not
share jumps (thirty have none; trackers carry up to ten).
What they share is coverage: every floater matches under
half the author's outline, every tracker over half — a
perfect split. Three pots float nearly whole at a uniform
five to nine millimetres: a systematic wrong-loop offset,
not piece-by-piece noise. And the author's position survives
inside at least one floater — masking recovers it to under
a millimetre — so the float is extra wrong-loop material,
the same family ticket 79 is correcting.

Weight: login-node measurement over all pots B–J, no runs.

## 2026-10-18 — pota-repro 80: most floats are a slot swap, not the walk

The walk is innocent in ninety-four of them: our Surface_0
carries the author's Surface_1 — exterior wall where the
interior should be — because a size sort puts the denser
wall first and the guard that would correct it never ran.
The trace faithfully drew the wrong wall's loop. Fourteen
more are the known doubled-walk defect; the trackers are
simply the pieces that escaped the swap. The fix is
re-running with the guard wired in, starting with the
smallest pot — ticket 81, held until the in-flight workers
are home.

Weight: login-node screening, render eye-checked.

## 2026-10-18 — the two in-flight workers came home silent, and the lead collected

Both workers' runs had finished hours earlier with no
report. The tallies: the guarded Pot E bundle crashes the
assembler at launch — fifteen-point rims where the working
bundle's smallest is seventy-eight — while the plain bundle
repeats the best fresh score. And the rim-shape re-walk
reproduced the same off-lip loop exactly, so re-walking
cannot correct that shape. Curing the crash is ticket 82;
the near-free swap cure, ticket 81, is released.

Weight: six end-to-end runs, controls green, render
eye-checked.

## 2026-10-18 — pota-repro 81: the swap cure seats a whole pot

Exchanging the slots back seats all six pieces of the
smallest pot, three runs in a row — the first full pot
beyond the control. One piece needed its loop densified
past the fifty-point loading gate. Every swapped rim now
rides the author's outline under a millimetre. Rolling the
same cure across the remaining swapped pots is next.

## 2026-10-18 — pota-repro 82: the crash was a file format, and the merge feeds the beam

The guarded bundle crashed on launch because every
outline file was saved headerless — the reader loaded
nothing and the scorer fell over on empty data. Not rim
size: long rims failed identically. Restored to proper
format, the crash is gone six runs in a row; merging the
fragments feeds the beam seventeen thousand hypotheses
and seats a couple of pieces. Short single rims alone
starve it. No piece had to be refused.

Weight: six end-to-end runs, all controls green, renders
eye-checked.

## 2026-10-19 — E1 close-out: swap roll-out complete; C01 traced to 210/211

The slot-exchange cure rolled out to every swapped pot in the census:
E (guarded re-run, 29+56), D, I (own-census correction + densified
I27), J (7+13), B (controls exact), C (C02/C04 at S24 bar), G (4/7+2/10
vs bar 4/7+3/10, one edge at the 50mm gate). Every E2E run bit-identical
across repeats, all Slurm jobs clean, all renders eye-checked. The
remaining question was never joins — it was the one rim that traced
badly: Pot C piece 1, whose lip folds back and nearly touches itself.

Forty tickets (99–139) traced that rim from a 402-point double-tracing
walk to 278 honest dots at gate 4.25mm, 210 of 211 author points covered
within 5mm. Recipe, all banked with controls: clean bag (row deletion),
multiscale un-blinding (r1), snap displacement caps (2.5), span-localized
admissions, a recovery walk that knows working from stuck (state-function
trigger, no re-tuned constants), and a segment-crediting gate ruled an
honest measurement by falsifiability check. Each refutation named its
owner: ROR deletion, boundary-test blindness, snap drag, walk refusal.
One author point (O37, 5.45mm) stands open — the only uncovered point,
pending upstream re-extraction in the lip gap. Tickets:
`.scratch/pota-repro/issues/99-*.md` through `139-last-point-o37.md`;
spec rows 99–139 in `.scratch/pota-repro/spec.md`.

Weight: single rim, login-node analysis, author loop as gate-evidence
only — the recipe generalises by construction (bag-relative rules, no
ported coordinates) but has been proven on one rim. Upstream
re-extraction for O37 and the E2E re-run of the finished C01 bundle are
the two open items.

## 2026-10-20 — C01 scan-defect ruling + veto cancelled (user decision)

C01's mesh is not watertight: it is an imperfect scan with unseen areas left open (636 boundary edges: MAIN-sheet hole loop1 247e ~26mm + hovering FLAKE + CRUMB -- in the source data as received, no full-res exists anywhere). The user ruled the hole a special case (mesh defective, not solid clay): the fix for this piece is to manually delete the second false edge before the walker, not a veto. The veto programme is CANCELLED for C01 -- its premise (clean mesh, veto the false lip) is void where the mesh itself is the defect; it stays valid only where it was proven (Pot A 8/8). Remaining C01 gaps are admission-side (sheet ends 2-6.4mm short of rim at all 13 gap runs; estimator exonerated bit-exact). 2026-10-20, extended by user: veto dropped for ALL, not just C01. Reason (user): the mechanism is wrong -- snap moves dots ~mm (163: med 2.19, on-rim), while veto destroys dots instead of moving them back (169: all 61 rim-seaters dropped in VAR). A logically wrong mechanism cannot be kept for one good result: the Pot A 8/8 cure it produced is now an unexplained good result under a wrong mechanism, and must be re-gated veto-free (171, queued behind 170) or re-explained. Lane continues veto-free: curated C01 walk (170), Pot A no-veto re-gate (171), then E2E.

Weight: user ruling on inspected evidence (opaque renders, planar cut, file boundary census) + 166/167/169 numbers.

## 2026-10-20 — veto dropped entirely (user ruling: mechanism incorrect)

The veto is removed from the pipeline everywhere, not parked per-piece. User verdict: the mechanism is wrong in itself -- it deletes dots instead of moving them back, so Pot A's seating predates the veto (user correction 2026-10-20) and stands on its own evidence -- no re-explanation owed. 171 continues as an information-only run (which pairs the veto touched), not a requirement.

## 2026-10-20 — agreed work order (user decision)

If C assembles (176): roll the split-fix out to every pot and test each like the Pot A cure (per-pot gate + E2E). If C still does not assemble: debug the cause, fix it, and only then write the full fixes ledger. Ledger comes last in both branches.

## 2026-10-20 — 174 accepted (a+b); 176 run-1 E2E ties bar; frame architecture found

174: mesh-stage reclaim proven same-binary (188/188 stations <2mm, Pot A ref-cover 0.97-1.00) and veto-free edge reproduces 171 red with first veto-free P04/P05/P06 loops, zero genuine leavers. Leg (c) closed as not-the-blocker (below). 176 run-1 (33449864 COMPLETED 0:0): A_orig 8/8+15/15, C_orig 4/4+5/5 (ORIG control seats Pot C fully -- the pipeline CAN assemble with author rims), C_176 2/3+1/3 -- ties the bar with T estimates byte-identical to 145. A gated-correct rim (0.95) does not move the search: the seating is stuck downstream of the rims, assembler-side. Frame architecture (lead relay finding): bundle breaklines live in MESH frame, the assembler applying T at runtime; the staged walk was already seated (worker's save), so the build now inverse-transforms and takes normals from author G0 (P39-fresh C01 is shredded, 19.6mm off rim). Runs 2-3 confirmed the tie (33449868/69 COMPLETED 0:0, same tallies). x3 VERDICT: honest negative on the E2E leg -- rim fix proven per-piece, assembly stuck assembler-side. Next: debug ticket on the assembler (why identical T estimates to 145 despite a corrected rim; search/hypotheses/scoring), then the fixes ledger. Both live lanes run veto-free by lead steer: 175's filed slot-0 true walk contains no veto stage; 176 builds its bundle from veto-free binaries only (no 1c6a8f9 chain); 174's re-segmentation fix must stand alone with cured-vs-noveto deltas void as a landing leg. The fixes ledger will carry no veto entry -- dropped mechanisms are not documented as fixes.

Assembly ticket 06 and `intent/S1` in `../structure-from-sherds-pp`
(2026-09-26, oracle-init proof + Pot_A control). Extractor:
`edgeline_extraction.cpp` (segment finding ~line 1632, segmentation
`clusteringOnNormals` ~line 2118, writer `writeBreaklinePCDWithSegments`
~line 1042). Juglet patches already in `patches/juglet_*.patch`.

## 2026-10-20 — 208 pristine-line E2E: chain proven, fresh seats 7/8+9/15 (below bar)

Pristine line (6da985d + 207 live reverts + vendored-dir deletion + D-evidence) compiles clean in the container and runs Pot A end to end. ORIG control 8/8+15/15 (ruler + reference hold). Fresh: 7/8 fragments, 9/15 joins; strict 4/8; p1 misplaced ~112 deg / ~271 mm, pieces 2-8 within ~3.4 deg / 13 mm; render shows a coherent vessel. Gap is search/selection on the denser fresh forest (253 vs 124), not rim fidelity (author parity) -- claim 1 (method-side), honestly below bar, no collapse vs 06. Weight: one full E2E on the clean line, control green. Next: restore-or-drop the 2 shelved Spartan stashes; debug ticket on assembler search (why the denser forest seats worse) before any rim retune.

## 2026-10-24 — twenty-six tickets from 21–23 October, written back

Why this section exists: sixteen tickets closed between 21 and 23 October while this file had
not moved since \`c26c7a3\` (2026-10-20), so the intent gate flagged every one of them. Their
results follow; each number names the ticket that holds the table it came from.

### The Pot A spine — settled, and why it took four tickets

- **210** — the fresh \`Bl1\` slot was carrying breaklines in the authors' opposite convention.
  Swapping \`Breakline_0\`/\`Breakline_1\` on P02–P08 (P01 untouched) took the paper-path fresh
  arm from 7/8 + 9/15 to **8/8 + 15/15**, level with ORIG; strict 4/8 -> 7/8, only P5 failing,
  at 11.19 mm against a 10 mm line. Job 33510738 COMPLETED 0:0.
- **236** — the +22-line "27-skip" was **dead code**: it compiled only in the subdirectory
  build, and every production end-to-end builds the root \`CMakeLists\`. Removing it is a
  byte-identical no-op on the P22 and P12 lanes, and Pot A stays 8/8 + 15/15, strict 8/8.
- **237** — the paper splitter merged to \`origin/main\` as \`e31be21\` (+497/−3 paper code,
  −22 skip), old path intact. Pot A 8/8 + 15/15, strict 8/8, but one defect was accepted on
  record: main's own root edge file built **stub lanes**, so the good lanes came from a stale
  binary whose source differed from main's file.
- **238** — that defect closed: restoring the root edge source from \`exp-218\` \`885f433\`
  (blob md5 \`89ab05b1\`) makes the tree-built binary byte-identical to the reference
  \`dc472b0e\`, and lanes come back full (P22 135/155, P12 153/158, both = REF). Main can now
  build its own chain, which is why 246's end-to-end result counts.

### The Pot D end-to-end, and the P03 regression traced to a downsample

- **239** — full Pot D on merged main: fresh **20/29 sherds + 36/69 edges**, ORIG 22/28 +
  53/66. Lane pattern 25 AGREE / 0 SWAP / 4 MIXED. P03-Bl0 had **regressed 0.70/99.1 ->
  2.43/45.5**, P22 and P27 persisted, P24 marginal. Rebuilds are byte-identical only with the
  build node pinned: \`-march=native\` differs per node.
- **240** — the edge code is innocent: the 124-line \`e962159..885f433\` diff compiles to
  **zero bytes**, V0 = VALL = \`dc472b0e\` byte-identical, and the good source still yields
  2.43/45.5 on 239's inputs. Arms VA 2.28/47.1, VB 15.43/31.3, VC 8.12/37.9.
- **241** — the mesh stage carries it. The paper splitter guts P03's S0 from **106,842 to 6,693
  points (6.3%)**; cut-region occupancy within 10 mm falls 2,391 -> 129 (18.5x) and unclustered
  fragments go 7 -> 61. Same binary \`dc472b0e\`: the old mesh traces 0.53/97.3, the paper mesh
  2.43/45.5.
- **242** — the merge gate is innocent too. All 28 P03 pairs die at Step 1; opening it to
  rhoD = 50 merges one pair, leaves S0 at 6,567 and **regresses Bl0 to 30.31/13.4**. The face
  cores are verified opposite faces (dot 0.9266 < 0.95), so Step 2 must keep rejecting them.
- **243** — the scale killer is the **19k downsample**: 164,403 -> 17,045 points, a 9.65x
  collapse, introduced at \`48fb588\` *before* the paper chain and shared with the old path. At
  17k even the old PCL path shatters, B-spline densify recovers only ~1.3x, so the cut-region
  ceiling at 17k is ~490 against the 2,391 bar. theta = 12 joins P03 but over-joins it into one
  face and closes P22's fork (11 -> 1 cluster).
- **244** — restoring the pre-\`48fb588\` **fixed 0.6 mm** downsample cures P03 with the paper's
  own numbers: S0 **107,109** (old 106,842), cut-region **2,396** (bar 2,391), Bl0
  **0.71/100.0** with 0 jumps, P22's fork intact. A raised uniform 164k target is refuted (it
  oversamples small pieces and degrades P22). Costs on record: sample-dataset match knowingly
  broken 3.4–3.6x, peak RSS 947 MB, and 0.97/52.7 on P03-\`Bl1\` with a 47 mm concatenation
  jump, where the author's lane sits on the surface at 0.25 mm median.
- **245** — the restore is **live on \`main\`** (\`93c33bc\`), rebuilt binary byte-identical to
  244 (\`b8eb3759\`); P03 spot-check reproduces S0 107,304, cut-region 2,396 exact, Bl0 0.72/97.8.
- **246** — it holds whole pots end to end on main: Pot A fresh 8/8 + 15/15 (== bar == ORIG),
  Pot C fresh 2/4 + 1/5 (== its earlier bar) with ORIG 4/4 + 5/5 valid.

### The braid bags — where the residue actually is

- **247** — the paper's vote-ordering is a **split, not a cure**: clean loops improve
  (P03-Bl0 0.58/100.0; P01 both lanes match or better), braid bags collapse (P03-Bl1 4,328
  points, median 8.69, coverage 11.0, 21 jumps; P22 4.79/14.4 and 4.43/15.8). The conviction
  measure separates them cleanly — NN-chain turnSum 4.5–9.0 rad on clean loops against
  44.8–64.5 rad on braid bags — and the missing stage is the paper's K-D tree filter, which was
  never ported. Not merged; the arm stays off by default.
- **271** — \`SFS_PAPER_THETA=3.4\` fixes the exam lane: P03-Bl1 median 0.85 -> **0.49 mm**,
  coverage **57.5 -> 99.0%**, 0 jumps over three draws; P03-Bl0 holds 216 dots at 100.0%. The
  mechanism is mechanical: at tau = 4 the exported exterior face runs **+5.04 mm** past the
  author's line with 822 points above +3 mm; at 3.4 the whole-surface maximum is 1.29 mm and
  those points go to 0. One bar crossing recorded (P01 Bl1 0.98 -> 1.01). The seven-pot
  re-rollout at 3.4 is still open.

### What was tested and did not work — kept, so it is not retried

- **211** — P01's fresh \`Bl1\` (92 points) is not a fracture rim but the **full-circle wall-base
  step**: radius median 26.25 mm (std 0.71), height span 1.8 mm, 355.2° coverage. The walker
  seeded on it, consumed 287 of 1,139 boundary points, and the true second rim (median
  28.33 mm away, 0/92 points within 2 mm) was never walked. Diagnosis only.
- **212** — the 154 split-walk cure ports cleanly and leaves \`Bl0\` untouched (0.52/100%), but
  fails the \`Bl1\` bar: the Pot-C-calibrated face veto keeps 113 points against the author's
  214; with the veto off the rim is walked whole (214/214 contiguous, median 0.81 mm) but the
  single slot then carries rim + step ring and forward coverage is 66.7%.
- **213** — veto keep-all plus a shape-based rim/ring split **meets the bar on both lanes**:
  P01 \`Bl1\` 224 points, median **0.67 mm, coverage 97.32%**; \`Bl0\` unchanged 0.50/100%. The
  step ring (r_med 26.29, std 0.72, h_span 1.99) is a P01-S1-only feature, now written to a
  sidecar.
- **215** — Pot D piece 16: both true rims lie in the **unclustered** cloud (m0 0.28 mm, m1
  0.23 mm), and the K=1 snap is a no-op (displacement median 0.00), so the walk ran on the
  patch's own eroded edge, 9–43 mm from the true rim. Feeding strip-only unclustered clouds
  fixed \`Bl0\` (0.80/76.2 -> 0.56/97.4, at bar); \`Bl1\` reached only 0.62/78.7, honestly, because
  the patch spans 235–273° while the rim sector is 230–308° — the corner has no inner face.
- **216** — that strip recipe does **not generalise: 0 of 5 fixed** (P12, P15, P22, P25, P27).
  Three no-change, P22 degraded (0.77/89.7 -> 3.37/44.1, and a segfault twice on a 10-point
  walk), P15 worse (8.49 -> 9.39 plus a new 45.1 mm interior jump). On all five the C-locus
  passes through the dots' own neighbourhood, so the snap stays local and reproduces the slid
  lane. Lead gate: HOLD on blanket strip.
- **217** — 89 of 230 P16-S1 pre-snap dots (**38.7%**) sit on the twisted face interior, more
  than 2 mm from any true rim; 141/230 (61.3%) are within 2 mm at median 0.87 mm. Since the
  snap is a proven no-op, those 89 flowed straight into the walk. The \`Bl0\` half is untested:
  its pre-dots were overwritten by the last-writer-wins \`Temp_edge\`.
- **218** — **no face-metric arm wins.** Control 1.45/51.8 with \`Bl0\` 0.80/76.2; ARM A
  1.17/51.8, ARM B 1.72/51.2, ARM C best median 0.86 at only 68.0% coverage while degrading
  \`Bl0\` to 1.63/55.7. ARM C drove face dots 89 -> 0 but halved the rim riders 141 -> 67. All
  three left uncommitted on branch \`exp-218\`; nothing landed.
- **219** — a flat screening of every local signal. Flatten + gap is the best single rule so
  far (137 of 141 rim dots kept, against 218-C's 67), but no cutoff reaches "89 face dots to
  ~0 and 130+ rim kept": the best smoothness trade is 125/51. Structural lesson: near-rim
  riders are locally identical to face-interior dots, so the separator must be global or
  walk-contextual. Unbending first changes nothing (curved rim p50 163 / face 169 against flat
  162 / 167).

### Defects on record, not yet fixed

- \`mesh_processing_headless.cpp:1526-1527\` seeds from an **unseeded \`std::random_device\`**, so
  P03's sheets differ run to run and its medians carry a ±0.1 mm band (271).
- Builds are reproducible only with the build node pinned, because \`-march=native\` differs per
  node (239).
- The paper's **K-D tree filter** is still unported; every braid-bag failure above points at it
  (247).



## 2026-10-25 -- pota-repro 290 and 291: the input corpus is frozen, and a run stages no geometry

Two changes affect what a lane score in this file can mean. Neither rules anything out about joins.

The clouds every lane was scored on can no longer be regenerated: the mesh stage samples its cloud
from the OBJ with CloudCompare's unseeded sampler (Pot A 01 gave 843,433 / 843,282 / 843,252 points
over three draws), so ticket 284 had to report that 2 of 148 scored clouds survived. The authors'
release closes that gap. `Mesh.zip` and `Point.zip` (Table V: A8 B9 C4 D29 E31 F6 G7 H11 I27 J11 =
143 pieces) are unpacked at `/data/gpfs/projects/punim2657/sfs_main/original_samples/SfS_pp/Point/`,
and the five pieces the authors excluded are derived from our own meshes in the pipeline's own
format: 148 clouds, each with a manifest row (md5, point count, header check). Five scored pieces
(F07, I28, I29, I30, J12) are therefore outside the authors' evaluation set and are never compared
with the paper's numbers.

Staging follows `scripts/stage_piece.sh`: mesh and cloud are symlinked in from that corpus and only
the 108-byte axis is copied, so a run adds no geometry (10 K staged against 17 M) and the inputs are
byte-identical to what any other run of the same piece would use. That the mesh stage is not
deterministic on every piece (Pot J 09 identical across four runs, Pot H 02 differing by 0.867 mm
between two runs of the same bytes) is now written into the project AGENTS.md as the identity rule.

So the tally above (265 of 294 valid lanes, Pot J 09 excluded by the conservator's reference ruling)
is history: it was measured at theta 4.0 on a binary that has since been stripped and reseeded.
Re-measuring it is a streaming job at the shipped defaults, geometry derived and deleted inside each
job. That decision is the one now open.


**2026-10-25 — the corpus re-score is done: 281 of 292 sound lanes at bar (ticket 292).**
One array job, 148 pieces, the frozen corpus staged by symlink, the shipped defaults with no `SFS_*`
override, theta 3.4, and the fixed scorer. Measured 283/296, valid 283/294, sound **281/292 = 96.2%**.
Per pot: A 16/16, B 18/18, C 6/7, D 55/58, E 61/62, F 14/14, G 14/14, H 20/22, I 56/60, J 21/21.
This measures **breakline extraction against the authors' own lines**, not joins: it says the edge we
hand to SfS++ is now the authors' edge on 96% of sound lanes, and says nothing yet about whether those
lanes produce correct rejoins.

The eleven sound misses are not blindness. Nine sit at median 0.67-0.88 mm with total length within
5% of the reference and differ over one stretch (D22 Bl0, D27 Bl0+Bl1, E16 Bl0, H02 Bl1, H10 Bl1,
I06 Bl1, I13 Bl1) -- ticket 286's "our kept region spans a fold the reference turns into", now with
eight members. Three lanes are different contours: Pot C 03 Bl1 (the known base-band partition mismatch) and
Pot I 25 both lanes, new. One 37.7 mm jump survives on Pot C 02 Bl1 at a 0.53 mm median, at bar.

Weight: one draw per piece, one binary, one commit, no repeat runs; the mesh stage is
piece-dependently non-deterministic, so a lane within about 1 mm of the bar (D22 Bl0 at 86.40%
coverage against 90) must not be quoted as clearing or missing it on this run alone.
Next: name the two remaining families -- Pot I 25's contour (ticket 293) and the eight-lane extent
family -- and then take the extraction result to the join-level question this entry actually asks,
which no run since the strip has measured.


**2026-10-27 — on sherds this small there is no surface for a breakline to be the edge of (ticket 20).**
Ticket 07 rebuilt the Juglet from its nine meshes with today's code and only four sherds came out with
any surface at all, so the run was paused and the cause was taken first. The walls exist: all nine meshes
are watertight and 2.09–2.90 mm thick, with two or more surface sheets on 78–99 % of ray samples. What the
pipeline never produces is inside-versus-outside. On the four pieces whose two clusters could be measured,
their mean normals point the same way (+0.46 to +0.92, where opposite walls give about −1); only Pot A 07
gives **−0.9989**. So the segmentation splits a sherd along its arc rather than through its thickness, and
the piece that ends up with one cluster is thrown away — no surface, two "Source file not found" warnings,
exit 0. Five of nine sherds disappear without a single failure.

This does not move the 281/292 tally: that was measured on the released corpus, where the pieces are
54–173 mm across and the two walls do come apart. It does draw a boundary on what the number covers. A
breakline is the boundary of Surface_0, so **where the surface stage fails the breakline question is not
answered, it is unasked** — and until the segmentation separates the two walls on a sherd much under
50 mm, no lane measurement on such material means anything. Weight: none on the tally, decisive on its
scope. Next: ticket 20's lead reading names the two candidate repairs (more neighbours for the normals,
or a one-wall surface instead of discarding the piece); the conservator picks which is tried first.

*Correction, same day, ticket 22: the two-cluster normals quoted above were measured **after** the 3 mm
boundary reassignment, not after clustering. On the clusters themselves, seven of nine pieces already have
their two walls facing opposite (−0.82 to −0.997). What merges them back is
`improveSurfaceBoundaryByFittingBSplineSurface` (`mesh_processing_headless.cpp:810`), which fits one
surface and then admits every point of the whole sherd within 3 mm of it. The consequence still stands: a
piece that ends with one cluster is written as no surface at all.*

**2026-10-27 — the spacing repair was tried, and it is not the repair (ticket 22).** Three environment
switches — owned reassignment, a piece-scaled spacing (`S = min(0.6, max(s0, diag/N))`), and count scaling
by `(0.6/S)^2` — over thirteen arms and 221 cells on the Juglet and Pot A. The defaults reproduce today's
output exactly (identical point sets on the Juglet; Pot A inside its own stochastic floor), so the switches
are safe to keep. What they do not do is fix the walls. **Coverage falls**: four pieces write a surface pair
today, two under every arm that refines the spacing. **One cell in 221 reaches the wall-pair conditions**:
piece 1 under D200/D400, dot −0.9139 against a −0.9 bar, cross distance 2.01 mm, share 0.035 — one unseeded
draw clearing the deciding number by 0.014. And **the pieces that lose their walls lose them upstream**: two
and nine return zero clusters at every retry, and under scaled counts pieces 3, 4 and 8 do too, because
`minCluster` 158–387 outruns the fragments of a cloud at its own spacing. Pot A is unharmed at N ≤ 200
(8 of 8 pieces) and fragments piece 08 only at N = 400.

So "which repair first" has an answer now, and it is neither of ticket 20's two as stated: the next repair is
the **silence** — write a one-cluster piece as one surface instead of discarding it — with a bound on the
scaled count floor so it cannot outrun the piece. Weight: none on the 281/292 tally; it decides the next
method ticket. Next: that fix, then the Juglet end-to-end run resumes.

## 2026-10-27 — where a breakline question cannot even be asked (ticket 23)

The question in this file assumes a piece has a surface whose edge can be walked. On the Juglet,
five of the nine sherds produced **no surface at all** until today, and the stage exited 0 while it
did it — so anything said about their breaklines was vacuous rather than failed. Ticket 23 removed
that: behind switches whose defaults change nothing (maximum displacement 0.0000 mm against the
pre-change binary), a one-cluster piece now writes one Surface_0, and a 1 % floor ceiling stops the
scaled patch floor from emptying a small sherd. Result: **all nine Juglet sherds write a surface**
(today: four).

What it does **not** do is give them two walls. No Juglet piece meets the wall-pair bar in any arm
(mean-normal dot <= -0.9, gap >= 1.5 mm, overlap <= 5 %); the closest is piece 4 at -0.9637 and
3.84 mm apart, failing only on 7.1 % overlap, and the two recovered sherds are corner patches —
piece 2 covering 28 % of its own cloud and piece 9 42 %. Pot A keeps 8 of 8 wall pairs in every arm,
so the corpus end of this file is untouched.

The consequence for breaklines is specific. The assembler reads Breakline_0, the boundary of
Surface_0, so a one-surface sherd still yields a line — but from whichever wall that one surface
happens to be, and the interior/exterior decision behind it was made by point count on no evidence.
A Juglet edgeline tally measured now would describe the surface stage, not the walk.

Weight: none on the 281/292 corpus tally, because no corpus piece changes. Next: ticket 24 measures
the normals, since the neighbour count is a function of point count (max(5, min(20, points/1000))),
so the sherds that fail are precisely the ones triangulated from 5 neighbours.

## 2026-10-27 — the walls are separated by the growth rule, and my wall test was wrong (ticket 24)

Two things came out of ticket 24, and the second is the one that changes this file.

The normals were the suspect because the neighbour count is a function of point count
(`max(5, min(20, points / 1000))` at `mesh_processing_headless.cpp:420`), so every Juglet sherd is
triangulated from 5 neighbours. Measured against each mesh's own surface normal — the only
non-circular reference — a wider neighbourhood does **not** improve them: median folded error
4.34° → 4.01° on piece 1, 6.83° → 7.38° on piece 4, 5.78° → 5.99° on piece 7, Pot A 0.88° → 0.93°
at every setting. Two-surface coverage: 4 of 9 today, 4 with a radius, 2 with a fixed 1 mm radius.
The normals step is deterministic (two passes, 0.0000 mm displacement on every Juglet surface), so
the run-to-run wobble lives downstream, in the boundary fit. **The normals are not where the walls
are lost.**

The correction matters more than the subject. The wall-pair bar this file has been quoting since
ticket 20 compared the two surfaces' **mean normals**, and on a curved sherd two separate patches of
one shell can point almost opposite ways. The single pass in 102 cells (piece 7, fixed 1 mm radius,
dot −0.9597, 4.49 mm apart) proved on an edge-on redraw to be two coplanar patches **0.230 mm** apart
through that normal — same shell, written twice. Every earlier "genuine pair" sentence resting on that
bar is withdrawn, including "piece 7 is the only real pair" in the September arm. The sound test takes
each Surface_1 point's nearest Surface_0 point and splits the step into **through** and **along** the
wall: Pot A every arm 3.56–7.13 mm through, 0.24–0.27 mm along, coincidence 0.0000; the Juglet has
exactly **two** pairs in the 36 cells of the 2×2 grid — piece 7 at native density and piece 5 at
today's 0.6 mm step (3.14 and 2.28 mm through, 0.31 and 0.36 mm along). **Both are in arms with the
paper chain off**; no arm running the newer growth produces one. Two of nine says nothing about a
rate, but it names the growth rule as the suspect — not the normals, and not (yet) the 3 mm
reassignment, since piece 5's pair survives that step.

For breaklines the consequence is unchanged and now better founded: the assembler reads
`Breakline_0` = the boundary of `Surface_0`, and on eight of nine Juglet sherds that surface is one
wall, whichever wall the clustering happened to keep — so a Juglet edgeline tally would still measure
the surface stage, not the walk.

Weight: none on the 281/292 corpus tally — no corpus piece changes, and Pot A keeps 8 of 8 in every
arm. Next: the growth rule. The per-step dump (ticket 25) shows in colour where a second wall is born
or lost, so the choice between "use the older region growing" and "fix the newer chain" is made on a
picture plus a count rather than on inference.
## 2026-10-27 — the admission window measured, and a defect in every surface this project writes (ticket 26)

The 3 mm admission window in `improveSurfaceBoundaryByFittingBSplineSurface` (`:1329`, `:1340`) is not what
merges the walls. Measured over 116 cells with the window as a per-piece quantity: at 0.5 mm a Juglet sherd's
two surfaces still are not the two faces of one wall (the through/across split stays wrong on every piece that
has two surfaces at all), and Pot A's pairs are unchanged — 8 of 8, 3.55-7.09 mm through the normal,
0.24-0.27 mm along it, coincidence 0.0000. The only two genuine Juglet pairs remain the ones ticket 24 found,
both in arms with the paper chain off. **Weight: none on the 283/291 tally.**

One finding here bears on every edgeline number this project has. `finishImprovedSurface`
(`mesh_processing_headless.cpp:1163`) is meant to remove duplicate points and does not: it builds
`improvedSurfacePointCloudNoDuplicates` at `:1189` and never assigns it back, and its loop stops at
`size() - 1` (`:1199`). Each exported surface therefore carries its own cluster's points twice — Pot A 01
Surface_0 66,759 vertices against 33,985 distinct positions, Surface_1 57,281 against 29,731, Juglet piece 1
Surface_0 3,580 against 2,955. Our Breakline_0 is the boundary of Surface_0, so **a dot count quoted from
these surfaces is an upper bound**; whether the duplicates reach the edgeline dots was not measured. The bar
itself is a coverage measure — a dot within 2 mm of the reference — and duplication does not change coverage,
so 283 of 291 stands as a coverage tally, not as a claim about how many distinct dots a line carries.

Next: the per-rung dump (ticket 25), then a small ticket to repair the de-duplication and re-measure whether
any edgeline count moves.

## 2026-10-27 — the breakline is the edge of a band, and most of the sherd is in no band (ticket 25)

The per-rung dump turned the surface question inside out. On the Juglet the stage that produces Surface_0
— and therefore our Breakline_0, which is its boundary — grows a region covering only about a fifth of the
sherd: 679 of 3 021 points on piece 5, 326 and 263 of 4 254 on piece 7, 169 and 99 of 1 467 on piece 3,
nothing at all on piece 2. So the line the assembler seats by is the rim of a **strip**, and whether that
strip's boundary is the sherd's real broken edge has not been measured; the earlier 281/292 tally was
measured on pieces whose regions cover far more of the sherd, and it is a coverage tally against the
authors' lines, not a statement that the strip's rim is the right rim.

The same run measured two further things that bear on any dot count: the 3 mm boundary reassignment
multiplies a region 1.2× to 4.8×, and the written surfaces carry 1.2× to 1.45× more vertices than distinct
positions (piece 5 chain off 1 845 vertices against 1 022 distinct). **Corrected 2026-10-27 (ticket 27):** the
duplication does *not* inflate a dot count — the edgeline writes each position once whatever the surface holds, so
a dot count is a count of places along the edge. The duplication repair is a storage fix, not a counting fix; see
the section dated 2026-10-27 below.

Weight: none on the 281/292 tally — nothing here re-scores an edgeline. The strip question is a new
measurement on one vessel, not a revision of the corpus tally.

Next: measure whether the boundary of the grown band lies on the sherd's real broken edge, on the pieces
that write a surface (1, 4, 6, 7), and repair the de-duplication so the count is of distinct dots.

## 2026-10-27 — the growth claims every point, and my unclaimed figure was measuring the floor (ticket 28)

The figure in the section above, "78–82 % of each sherd's points in no region at all", is wrong in a way that
matters for what an edgeline is. A calibrated Python replica of the growth step (it reproduces pieces 3, 5 and 7
exactly, and Pot A 07 to one region of ten points) shows the walk claims **every** point: piece 2's 1 031 points
come out as 661 regions summing to exactly 1 031. What happens to the 78–82 % is the **floor**: a region that ends
under `minCluster` is discarded from the output, and its points were already marked claimed when they were
admitted, so there is no second attempt. The number is "the share of the sherd on no surviving region", not "the
share the growth never reached".

Why that bears on breaklines: `Breakline_0` is the boundary of `Surface_0`, and on this vessel `Surface_0` is
often a **crumb** rather than a face — piece 2's largest region is 36 points (3.5 % of its cloud), piece 3's 169
(11.5 %), piece 7's 326 (7.7 %). The 281/292 line tally was measured on corpus pieces whose regions cover far more
of the sherd, so it says nothing about a boundary that is the rim of a 36-point crumb. The angle test is the only
gate that ever fires (4 703 rejections on piece 2 against 0 curvature rejections; the curvature gate cannot fire at
all, since PCA surface variation is bounded by 1/3 and the paper's κ is 1), and the paper's own 4° does not rescue
piece 2 (41 points) while costing piece 7 two regions and Pot A two.

Weight: none on the 281/292 tally — no edgeline is re-scored. What it does settle is that a breakline question
asked of these surfaces is being asked of a fragment of the sherd, so the strip question below has to name which
crumb it is measuring.

Next: the neighbour-angle distribution on pieces 2, 3, 5, 7 and Pot A 07, because that is what decides whether a
θ exists that serves both vessels — and until it does, no strip measurement has a stable object to be the edge of.

## 2026-10-27 — a dot count is not inflated by the duplicate surface vertices, and the dots are not stable (ticket 27)

Two corrections and one new fact, all measured rather than argued.

**The correction to the paragraph above.** I wrote that the surfaces carry 1.2× to 1.45× more vertices than
distinct positions, so "a dot count taken from these surfaces is an upper bound on distinct dots". The first half
is right and the second is wrong: the edgeline stage writes **each position once** whether or not the surface it
reads was de-duplicated. On 16 cells (Pot A 01/02/07/08 and Juglet 1/4/6/7, surfaces 0 and 1, de-duplication off
against on) there is **no breakline in which a dot position repeats** — `n == distinct` in all 32 arm-rows — and
the dot counts are identical in 14 of 16 rows, the other two differing by a single dot. So a dot count off these
surfaces is a count of places along the edge, not of copies.

**The new fact, and it matters for any dot-level comparison.** The *positions* of the dots are not stable. Same
sherd, same binary, two arms that differ only in whether the surface was de-duplicated: only 5 of 16 dot sets are
identical, the rest are shifted along the same boundary by a median of 0.06–0.61 mm and up to 2.15 mm — from a
fraction of a dot spacing to a couple of spacings. The edgeline follows the surface's *vertex list*, not only its
geometry, so a dot-level comparison against the authors' lines carries a noise floor of about half a dot spacing.
No same-binary repeat of the edgeline stage has been run, so how much of that is de-duplication and how much is the
mesh stage's own ordering is not separated; until it is, a sub-millimetre dot difference is not a finding.

**Why the whole-cloud picture is not the culprit, measured on the other vessel.** In the same session, today's
defaults leave **10–22 % of each Pot A sherd's points in no surviving region** (01: 0.1619 of 85 136; 02: 0.1045;
07: 0.2180; 08: 0.2200) against 54–100 % on the Juglet (1: 0.5382; 4: 0.8085; 6: 0.7541; 7: 0.8122; 2 and 9:
1.0000, no region at all). Pot A works while discarding a fifth of its cloud, so the discard fraction is not what
breaks the vessel — the size of the largest surviving region is, which is the section above.

Weight: none on the 281/292 tally. The noise-floor number does bound how finely any future dot-level tally can be
read, and that is the part to keep.

Next: one same-binary repeat of the edgeline stage, to separate de-duplication from the mesh stage's ordering, so
the dot-position noise floor is a number rather than a range.

## 2026-10-27 — the angle the region growing applies is calibrated on the sample, not on the material (ticket 29)

Every edgeline this project reports comes from a surface grown at `paperTheta = 3.4°`, and nothing had asked what
that figure meets. Measured on the clouds the growth actually sees (k = 10, the growth's own candidate set), the
median angle between neighbouring normals is **1.20° on Pot A 07** against **8.21–15.80°** on Juglet pieces
2, 3, 5 and 7, so 3.4° admits **72.4 %** of the pot's neighbour pairs and **7.9–19.5 %** of the vessel's. A theta
ladder on the calibrated replica leaves no overlap: the pot passes at 3.4° and nowhere else in 2–12°; the vessel's
clouds all pass only at 12°.

For the breakline question the consequence is direct: **on the sample the edgeline is the rim of a region that
covers most of a face; on the vessel it is the rim of a band a fifth the size**, and that difference is a
consequence of the threshold, not of the material. It bears on how the 283 of 291 coverage tally should be read —
that tally was made on pot-like material, where the grown region is a face.

Weight: none on the tally. This is a property of the growth's input, measured on nine distinct clouds; it scores no
edgeline.

Next: a theta derived from each cloud, and then whether the boundary of the region it grows lies on the sherd's
real broken edge — the strip question above, still unmeasured.

## 2026-10-27 — a sherd that surfaces as a corner patch has no breakline to walk (ticket 32)

The conservator asked whether the sherd-to-vessel size ratio could be tuned on, and the vessel sizes had
never been recorded for either pot: applying each pot's own ground-truth transforms gives **85.441470 mm**
for the Juglet (sides 41.508968 / 36.772109 / 65.000479) and **279.789935 mm** for Pot A (193.418983 /
194.118357 / 56.476264); the other two transform conventions scatter the pieces 1.3-1.5 m apart, so the
convention is identified rather than chosen.

The ratio does not predict the angle. Juglet ratios are 0.275-0.738 of its vessel (mean 0.443) and Pot A's
0.193-0.617 (mean 0.413) — overlapping ranges — and the two Juglet pieces that produce no surface at all
(2 at 0.331, 9 at 0.275) are relatively **larger** than two Pot A pieces that work (07 at 0.209, 08 at
0.193). At fixed physical windows the separation is by vessel, not by size: at a 1 mm window the vessel's
median neighbour angle is 19.8-25.8 deg and the pot's 0.84-1.60 deg.

For breaklines the consequence is direct and negative: forced below 50 points, the pipeline does write a
surface for piece 2 (220 points, 11.49 mm across, 28.4 % coverage) and piece 9 (277 points, 13.76 mm,
42.5 %), but at floor 10 the best region on those sherds is 46 and 16 points spanning 8.4 mm and 4.1 mm.
**A surface that covers a corner of a sherd has no line along the sherd's broken edge**, so the breakline
question cannot be asked of that piece at all — the same conclusion ticket 23 reached for a silent piece,
now with the floor as the named mechanism.

Weight: none on the 281/292 tally, and none on the Juglet's seating ceiling — it explains why two sherds
produce nothing to score, not how any existing edgeline scores.

Next: unchanged from ticket 29 — a threshold set from the outcome per piece, and then whether the boundary
of the region the growth returns lies on the real broken edge.

## 2026-10-27 — the merge is not the wall, and the normals help only when their ball is small (ticket 33)

Sherd 2 was pushed as far as the current switches allow: with the floor lowered to 36 points it grows two
regions of 43 and 39 points and writes two surfaces, 226 and 203 points, **12.1 and 11.8 mm across a 28.3 mm
sherd, covering 30.0 % and 35.4 % of it within 2 mm**. They are not two faces of one wall — their points sit
6.36 mm apart along the Surface_0 normal and **11.856 mm across it** (a real Pot A pair: 3.5-7.1 along,
0.24-0.27 across). Sherd 9 grows **no region at any setting tried**, down to a floor of 39 points on a
1,972-point cloud. The merge is not the blocker: lowering its required boundary pairs from 3 to 2 (SFS_MERGE_MIN_PAIRS)
changed nothing in any cell, and the criterion that refuses is still unlogged.

The normals lead was tested and half-refuted. At the shipped 0.6 mm spacing the normals the scan carries are
**worse** than the pipeline's own (3.87-9.95 deg from the mesh against 3.39-9.01, worse on all five pieces);
at arm C's smaller sampling radius the same carry gives **1.79-3.46 deg**, better than the pipeline anywhere.
The cause is the averaging ball, not the source: averaging unit normals over 0.6 mm mixes directions across a
surface folding over 0.7-5.3 mm. A nearest-normal carry is untested.

The trade is explicit: the finer spacing that lifted sherd 2's fragments over the floor cost pieces 3, 5 and 7
**all** of their surfaces (one region each). No setting yet tried gives a face on 2 or 9 without taking one
away from a sherd that had one.

Weight: none on the 281/292 tally. It tells us the Juglet's breakline question is blocked upstream of the
breakline — two of nine sherds still have no line to walk.

Next: nearest-normal carry at the shipped spacing, one cell; if the normals land near the 0.41-1.64 deg the
input clouds carry, run the growth at 3.4 deg on it for pieces 2 and 9 with Pot A as control. A fragment-merge
repair would have to change the 1.0 mm boundary criterion (a hardcoded metric), not the pair count.

## 2026-10-27 — the normals are innocent, and the growth's angle is the wall (ticket 34)

The nearest-normal carry finished what ticket 33 started and it is decisive. Carrying the normal of the
nearest source point, with no averaging, puts the cloud's own normals back on the working cloud at
**0.40-1.54 deg** from the mesh on the Juglet (pipeline 2.36-9.01; the mean carry 3.87-9.95), inside the
0.41-1.64 band the input clouds themselves carry. The normal step is deterministic (three arms identical to
six decimals) and the mean path is bit-for-bit the old one.

And sherds **2 and 9 still grow zero regions** — 21 retries each, every arm, nothing to write even with the
single-cluster write on. So the gate is the defect, not the normals: at 0.6 mm spacing a surface folding over
0.67-1.25 mm (piece 2, ticket 32) turns by roughly 27-51 deg between neighbouring points, an order of
magnitude above the 3.4 deg the growth allows. No normal estimate can pass a gate finer than the geometry's
own turning. That is ticket 30's curvature hypothesis arriving by a different road.

What the honest normals did fix is instructive: piece 3 writes a single **797-point surface covering 97.5 %**
of its cloud at **0.89 deg** from the mesh (against the 28 % / 42 % corner patches a lowered floor buys), piece
5 grows two regions where the pipeline keeps one, piece 1 and 7 reorganise. Pot A is untouched: **8 of 8**
two-surface in all five arms, pairs 3.5-7.1 mm along / 0.24-0.27 across / coincidence 0.0000.

Weight: none on the 281/292 tally, and this is the piece of evidence that closes the "estimate the normals
better" route for the Juglet.

Next: with the normals now honest, measure what angle the slide needs — a theta ladder on the nearest-carry
clouds, piece 3's single surface and Pot A 07 as controls — because any new criterion has to be built on the
turning per step rather than on a constant. Separately, whether piece 3's single surface is one wall or a
median surface between the two (a 3 mm admission radius on a 2.45 mm wall cannot tell them apart).

## 2026-10-27 — the sampling step is adaptive now, and two sherds are silent for another reason (ticket 36)

The conservator has asked since the start for the fixed 0.6 mm sampling step to be adaptive: on a sherd
23-63 mm across it leaves too few points to mean anything. The switch was built in ticket 22 and then left off,
so every arm from 24 to 34 ran at the literal 0.6 mm — which means the "27-51 deg per step" arithmetic that
closed the normals route was arithmetic at a step that discards two thirds of the samples on the two smallest
sherds.

Run with unscaled counts and the scan's own normals, the adaptive rule resolves to each sherd's **native**
spacing (0.203-0.338 mm) and more than doubles the points entering clustering: Juglet 2 1031 -> 2397,
Juglet 9 787 -> 1971, Juglet 1 14546 -> 23077. **Sherds 2 and 9 still return zero regions at 21 retries in all
five arms**, floor 50 unchanged. Sparsity is refused as the cause of their silence.

Adaptive spacing is otherwise safe and better: Pot A stays **8 of 8** two-surface with pairs 3.55-7.08 mm along /
0.13-0.27 across / coincidence 0.0000 (three of its pieces get a finer step and better pairs), the Juglet's
existing surfaces grow, and the fold-to-mesh of the honest normals falls to 0.41-1.59 deg. The one regression is
piece 1's pair collapsing to coincident (along 0.000 / across 0.000 / coincidence 0.531) - the ticket-27
de-duplication defect showing harder at a finer spacing.

For the breakline question this changes nothing directly: a sherd with no surface has no edge line to walk.

Weight: none on the 281/292 tally.

Next: what the two silent sherds actually are, measured on their meshes (ticket 35), and then the angle the
slide needs at native spacing — where a 1 mm fold radius turns ~12 deg per 0.21 mm step against a 3.4 deg gate.
## 2026-10-28 — on two of nine sherds there is no surface for a breakline to be the edge of (ticket 35)

The two sherds that never produce a face were finally measured on their own meshes. Both are watertight closed
solids — Euler characteristic 2, zero boundary edges, zero boundary loops — while the sample pot's only open mesh
in the same set is Pot A 07, with one 9-edge loop of 1.57691 mm. Rendered as per-vertex turning within 0.6 mm, the
pot is one large flat field with a red rim at the broken edge and the two sherds are red over most of their face
with small blue islands: the set of points a 3.4 deg growth rule can hold together is **fragmented**, not merely
small.

Ticket 28's replica — validated against the pipeline's own cluster sizes on pieces 3, 5, 7 and Pot A 07 — puts a
number on it for the first time. The largest region the gate can hold is **36 points** on Juglet 2 (39 with the
scan's own nearest-carried normals) and **17 / 33** on Juglet 9, against a floor of 50. The growth makes 541-711
fragments on those clouds and the best of them is a third of the size the floor requires, so no floor setting
between 17 and 50 can give either sherd a face, and the 228/277-point patches a lowered floor buys are 28 %/42 %
corner patches already measured in ticket 32.

For the breakline question this is one step upstream of it: a sherd with no surface has no Breakline_0, so two of
nine pieces cannot be asked the question at all. The tally of 281 of 292 is unaffected — those pieces were never
in it.

Two leads, recorded as leads and not as results: piece 9's rays cross up to 8 sheets with p90 thickness 8.18 mm
against a median of 2.59 mm, which reads as a compound feature; and Juglet 1 is the only genus-2 mesh in the set,
so this vessel demonstrably has a handle — and the paper excludes "special parts such as the handle, nose, or
ornament" from its own evaluation (`C:/PR/papers/text/sfspp-2502.13986v1.md:329`).

Weight: none on the 281/292 tally.

Next: why the compliant set is fragmented on these two sherds and one field on the pot — a compound feature, or
the growth rule itself. Ticket 37 runs the adaptive step as the default and draws the regions that die under the
floor.

## 2026-10-28 — the sampling step is adaptive by default, and on two sherds there is still no line to walk (ticket 37)

The one-line change is at `mesh_processing_headless.cpp:4356`: `std::string spacingPolicy = "piece";`. With
`SFS_SPACING_POLICY=fixed` the new binary still writes the same `SampledWithNormals.ply` md5 on 7 of 7 pieces, so the
old behaviour is reachable and the default is the only thing that moved. What the default now buys, measured on 55
cells: Juglet piece 1's large surface goes 3 580 → **10 800** points, Pot A 07 6 066 → **24 636**, and two Pot A wall
pairs tighten across (07 0.2487 → **0.1264 mm**, 08 0.2503 → **0.1285**).

What it does not buy is a surface on the two sherds where there is no region to build one from. With the adaptive step
and the scan's own normals, the replica — re-validated against the pipeline on 4 of 4 cells it can check — grows 1 765
regions on piece 2 whose **largest is 45 points** and 1 465 on piece 9 whose **largest is 16**, against a floor of 50.
The drawn regions are the reading that matters: Pot A 07's two largest regions hold **72.7 %** of its cloud, and the
eight largest on pieces 2 and 9 hold **7.5 %** and **5.1 %**, the remaining **92.5 %** and **94.9 %** of their points sit in regions ranked ninth and smaller (1 197 of
piece 9's 1 465 regions are a single point). **Corrected the same day, and it matters:** the count of points in *no*
region is **zero on every piece** — the growth claims every point and shatters it. A breakline is the boundary of a surface; on these two sherds the material for one is chips at the rim.

The finer step also has a cost that touches the lines this question is about: piece 1's two surfaces now lie on each
other (along 0.007 mm, coincidence 0.46 — the ticket-27 de-duplication defect showing harder at finer spacing), so its
`Breakline_0` is the boundary of one of two coincident sheets. No breakline score has been taken at the new default;
these are the surfaces the lines would come from.

Weight: none on the 281/292 tally — no edgeline was scored here.

Next: a criterion that is not a bare angle on neighbours (the second pass over "unclaimed" points is void — there are none), or a growth
criterion that is not a bare angle on neighbours. Until one of them gives those two sherds a face, the Juglet
end-to-end run cannot score more than seven of nine.

## 2026-10-28 — a correction that reaches six tickets: the pair statistic's along-column was inflated

Every pair measurement in this project since ticket 26 has used one instrument. On 2026-10-28 ticket 38 found, from a row where a component exceeded the vector it belonged to, that the instrument took the absolute value of the signed offset before splitting it into "through the wall" and "along the wall". Wherever the second sheet lies behind the first, the along-column is reported as twice-ish the true value; the fix keeps the signed component (`stage38/instruments/measure34.py:295-308`, self-tested in both directions).

What it touches, counted per ticket by re-reading every table that carries the three columns: ticket 26 one row of 116; ticket 33 twelve of thirteen and forty of forty in two tables; ticket 34 every per-cell table; ticket 37 forty-six of one hundred and two. Ticket 30's numbers came from these instruments but it kept no table of its own; ticket 36's tables are clean (53 rows, none inflated). The direction is always the same — the reported across was too large — so Pot A's clean pairs are cleaner than reported (a reported 7.10-7.86 mm is truly 0.29-0.57 mm) and no "is a pair" verdict flips to "is not". One sentence does not survive: ticket 34's **"the Juglet never yields two real faces"** is withdrawn, and ticket 38 replaces it with a measurement — at even sampling the two large regions of sherds 2 and 9 sit 2.12-2.28 mm apart through the wall with 0.02-0.16 mm of lateral slip, i.e. one wall thickness apart.

Next: unchanged — the admission window at dense sampling (ticket 38's proposal).

## 2026-10-29 — own mode separates both faces on all nine sherds, and the adaptive default has an unmeasured cost (ticket 40)

On a uniform covering at each sherd's own spacing, the own admission (`SFS_REASSIGN_MODE=own`, already in the
binary since ticket 39) gives two opposite-facing surfaces one wall thickness apart on **9 of 9** Juglet sherds —
shared points 0, mean dot -0.94 to -1.00, med_along 1.88-2.96 mm (70-90 % of each ray wall) — where the shipped
radius admission nests on **8 of 9** (shared 3833-10112 of the smaller surface, dot +0.68 to +1.00; piece 7 alone is
separated under both). Pot A is untouched: 8 of 8, shared 0, dot <= -0.9988 in both arms, counts within ±2 of the
recorded anchors. On the real released clouds own mode stops the point-sharing everywhere but yields a genuine
opposite-facing pair only on piece 1 (along 1.82 / across 0.53 / coin 0.035); pieces 5, 7 and 8 grow two regions in
different places — a growth-layout problem, not an admission problem.

Two things this grid found that no earlier grid could: the ticket-37 adaptive-spacing default **silently loses
Juglet pieces 4 and 6** (one cluster, no surface, both arms) — they were never in the ticket-36/37 piece lists, and at
the old fixed 0.6 mm they wrote pairs (182/732 and 608/1016); and the dense-cloud capability claim rests on
**synthetic coverings** (the mesh sampled at its own spacing, 4-10x the released downsampled densities), so it is a
capability statement, not a performance claim.

Weight: none on the 281/292 tally — no edgeline was scored.

Next: the default decision (own mode as shipped default, with the pieces-4/6 regression answered first), then the

## 2026-10-29 — own mode ships as the default, and the pieces-4/6 loss is growth-side (ticket 41)

Two code changes on main: `SFS_REASSIGN_MODE` now defaults to **own** (radius still reachable by env;
proof verified: radius reproduces the old counts, cluster sequences identical on 17 pieces, Pot A pair
statistics unchanged to three decimals), and `SFS_MERGE_SCALE=literal|spacing` added, default literal.
On real released clouds under the new default: piece 1 keeps the one genuine pair (shared 5497 → 532,
dot −0.914, along 1.815 / across 0.528 mm), pieces 5/7/8 keep patch pairs, pieces 2/3/4/6/9 stay silent,
Pot A 8 of 8 in every arm.

The pieces-4/6 regression is NOT repaired and is now located: at the adaptive spacing pieces 3, 4 and 6
arrive at the merge with **one cluster already** (289, 335, 707 points); the rhoD scaling changed nothing
on any piece; the old fixed 0.6 mm restores two surfaces that are same-facing patches (mean-normal dot
+0.978 and +0.581, across 6.2/8.2 mm), not two faces. Mechanism: at ~0.2 mm steps the per-step normal
turn falls below the 3.4° gate, so the growth no longer stops at the broken edge and one band wraps the
whole sherd — the ticket-30 conclusion returns as the live repair: a spacing-relative or
curvature-relative growth criterion.

Weight: none on the 281/292 tally — no edgeline was scored.

Next: the growth criterion (stop at the edge at fine spacing); fusion pieces 3/4/6 and fragmentation
pieces 2/9 likely need different fixes.
growth layout on real clouds (pieces 5/7/8) — the blocker upstream of the admission.

## 2026-10-29 — an outcome-set growth angle makes genuine wall pairs where the default cannot (ticket 42)

Setting the growth angle by outcome — a bidirectional ladder over paperTheta that keeps the largest
angle still leaving two floor-clearing regions — produces genuine inner/outer pairs on Juglet pieces
2-8 (med_along 1.77-2.52 mm at 0.65-0.95 of the ray-cast wall, med_across 0.38-0.67 mm, coincidence
0.00-0.015): seven sherds that today write nothing or only same-facing patches. J9 is borderline and
J1 regresses (its default 3.4 was already right). On Pot A the same rule damages 5 of 8 pieces, so the
rule as built must not ship; the repair is to fire the ladder only where the retry loop already
reports fewer than two regions (mesh_processing_headless.cpp:3544), plus a face-size floor (>=1% of
the cloud) on the second region so a sliver cannot satisfy it.

Weight: none on the 281/292 tally — no edgeline was scored; one vessel, one run per cell.

## 2026-10-30 — the growth angle is set by spacing over fold radius, and one constant serves both vessels (ticket 43)

The angle the growth applies is not a free parameter and not a property of the material: it is the turn
between two neighbouring samples, and that turn is **spacing divided by fold radius**. Measured on the
clouds the pipeline actually runs (the released clouds at the spacing each piece resolved), the within-face
median turn tracks `S/R` at Pearson **+0.9115 within Pot A** (n=8) and **+0.9581 within the Juglet** (n=9),
with a mean absolute error of **0.150 deg** and **0.562 deg**. The pooled correlation is +0.9910, but the
within-vessel figures are the ones that carry weight — a pooled figure across two scales proves nothing.

So `theta = k x S / R_fold` with **k = 3.3573**, calibrated on the Pot A median alone, leaves the control at
its shipped 3.4 (predicts 2.66-4.36) and predicts the Juglet at **8.16-12.68, median 10.05** — against the
**10.2** the ticket-42 ladder found by pure outcome search on those sherds, within 1 deg at the median and
bracketed by the range. The same law as a multiplier on the measured median turn gives the identical answer
with m = 2.8849. The cross-check that makes it a law rather than a fit: the theta ratio the two vessels need
is 10.2/3.4 = 3.00, and the turn ratio they show is 2.74 — one constant of about 2.9-3.0, never fitted on
the juglet. This is the connection the conservator asked for: Pot A is nearly flat so its angle is small, the
Juglet folds on a 3-6 mm radius so its angle is three times larger.

Two corrections this ticket had to make to itself. First, the rule it specified multiplied the within-face
**p90**, and the p90 is 6-8x the median because a few percent of pairs sit near 180 deg (sign flips): it was
measuring where the contamination had reached, not how curved the face is, which is why its Juglet angles
came out 4.43-8.48 — below the known-good 10.2 — and the sherds fragmented (retained points 15.8-76.7 %,
median 21.7 %, against the ladder's 54.7-95.4 %, median 68.7 %). Second, the ticket's own label test was
degenerate: measuring the turn between face normals and labelling a pair by whether the face normals differ
by 45 deg is the same quantity twice, so that field is pinned at 45 deg by construction and carries no
evidence.

And the objective was the wrong one. No theta separates within-face from across-fold pairs on these sherds —
the two fractions trade off monotonically and cross — but they do not have to be separated by the growth,
because `tryMergePair234` admits boundary-patch normals agreeing within `rhoN` 0.95 = **18.19 deg**
(`mesh_processing_headless.cpp:3339`), five times the growth gate, and the break face meets the sherd face
at roughly 90 deg so the merge can never weld them. The growth only has to stop at the break edge. That is
the conservator's reading and the source agrees with him.

Not yet tested: no pipeline cell has run at the curvature-derived angle. The prediction is arithmetic against
outcomes already measured, not a new outcome; a cell at `SFS_PAPER_THETA` = 2.66-4.36 on Pot A and
8.16-12.68 on the Juglet is the test that would settle it and needs a job, not a source change. Also named
rather than buried: the fold radius is an osculating fit capped at 60 mm, so a genuinely flat sherd would
report 60 and the rule would over-predict there; nothing in this set is near the cap (max 37.99 mm).

Weight: 17 sherds, two vessels, one constant, no edgeline scored — nothing on the tally. The clouds were
the real released ones at their own resolved spacing, not a synthetic upsample.

## 2026-10-30 — the law transferred through the pipeline: the formula's angles carry the wall pairs, 6 of 8 (ticket 44)

Run `20261030-1511_fa92002_t44-formula` (job 34028966, COMPLETED 0:0) put every one of the 17 pieces through
the shipped env switch at **its own** curvature-derived angle — Pot A 2.66-4.36, Juglet 8.16-12.68 — beside a
today-arm on the same clouds, plus four no-env proofs. Proofs first: the job's own `paper_grow` line confirms
every arm-B cell carried its committed theta (17/17 match, requested == committed to 3 dp); the no-env cells
reproduce the today-arm's sampled md5 4/4; corpus and staged-input md5s are unchanged before == after.

**Pot A, the control, holds: 8 of 8 two clean surfaces** at the formula's angles, surface point counts within
1-2 % of the today-arm — the vessel k was calibrated on is undisturbed by its own rule, so the run is not void
(ticket 43's arm-C collapse precedent does not fire).

**The Juglet at its own angles: J3-J8 reproduce the ladder's genuine wall pairs** — med_along 1.86-2.81 mm,
med_across 0.38-0.63 mm, angle 13-19 deg, coincidence 0. J4 (at 10.25) and J8 (at 10.05) match the 10.2 ladder
reference to the second decimal. The exceptions, named: **J2 is lost** — formula 12.40 from the set's tightest
fold (R 3.24 mm) leaves a 172-point fragment where 10.2 had a genuine 1.88/0.67 pair; directionally right,
about 2 deg wide, and the ladder stays its fallback. **J1 and J9 have no clean pair at any wide angle** (J1's
pair exists only at today's 3.4; J9's 392-point fragment at 12.68, like its 10.2 pair, is not wall-like).

So the growth-angle gate is **geometry in, angle out**: one rule fitted on Pot A alone carries the other
vessel's wall pairs with no per-vessel search, superseding the ticket-42 ladder as the default (the ladder
remains the audit and the J2 fallback). This is a preprocessing-stage outcome — the along/across pair
statistic, not a seating: whether these six wall pairs (plus J2 at 10.2) put the Juglet back together is U19's
remaining half, through ticket 07.

Weight: 17 sherds in one grid, both vessels, every cell proofed; one piece (J2) named against the rule.

## 2026-10-31 — the formula was right; the cloud was wrong (ticket 46)

Run `20261031-0123_a4d72f6_t46-covering4` (job 34071136, FAILED 3:0, exit 3 = one theta miss) replaced each
Juglet piece's released cloud with an **even covering of the same shipped mesh** at the spacing the run already
resolves — 2.1-2.8x the points, every point on the mesh, no subdivision — and left Pot A's clouds untouched as
the control. No `SFS_*` env in any of the 17 cells; corpus and inputs md5 unchanged; source untouched (the
`mesh_processing_headless.cpp` blob equals branch 45's, carried by a merge of ticket 45's tip into the ticket
branch, never into main).

**The theta answer.** On an even covering the pipeline's own curvature measurement delivers the ticket-43
prediction on **8 of 9** pieces within 2 % (J1 -0.62, J2 +1.61, J4 +0.35, J5 -0.22, J6 +0.91, J7 -0.01, J8 +0.98,
J9 +0.12 %; **J3 -2.27 %**, the single miss, 0.21 deg). Mean absolute error 0.79 %, no bias. Hours earlier the
same nine pieces, same commit, read 18.7-54.4 deg on the released clouds. So the port is faithful and the
constant is right, and ticket 45's failure was the input.

**The outcome answer.** All nine grow two surfaces — including **J2 (263 / 6 143) and J9 (3 770 / 4 855)**, which
were `none` at every angle tried before. J3-J9 keep the ticket-44 pair signature: along 1.88-2.70 mm, across
0.18-0.30 mm, 10.5-20.4 deg, coincidence 0.0000-0.0112. Pot A is unchanged: theta identical to ticket 45's arm F
to 5 dp on all eight, clusters identical, worst surface-size move 0.55 %.

**What it does not settle.** The covering is derived from the shipped mesh — this adds coverage, not detail, so
the synthetic-cloud question (ticket 38) stands and ticket 16 must be told. The 0.18-0.30 mm separation is a tenth
of the Juglet wall (2.4-3.3 mm), so these are still two layers of one face, not a wall pair, and the clustering is
still loose (2-9 clusters a piece). And because R is under-read 2-4x on a real released cloud, adopting the
formula today leaves the Juglet at ticket 45's wrong angles and changes nothing for Pot A: the formula is right
and inert until the input side is answered.

Weight: one diagnostic run, nine sherds, one control vessel, one covering per piece; every number above read
from the run's own tables by the lead, and both figures read directly.

**2026-11-01, ticket 55 — the full Juglet through the shipped FIXED chain at the conservator's dial, to
breaklines and no further.** All nine pieces went mesh-stage + edge-stage at SFS_WORNESS=0.7 on the
corpus clouds (run 20261101-2004_05be12c_t55-worness07-breaklines, job 34165367, COMPLETED 0:0):
9/9 cells green (classify + worness markers, S0/S1/Bl0/Bl1 exported), corpus frozen inputs verified
unchanged, capped thetas 6.4-17.1 deg. This is the first full pass on the post-47 corpus input and the
first at the 0.7 dial; the stage it exercises is the fixed one (interior Bl0 per ticket 04, filter 05,
resampling 06). The lead's on-mesh check (NN lane-to-mesh): 8/9 pieces both lanes hug the mesh at
median 0.15-0.30 mm; the exception is **J1 Bl0, where one consecutive run of 10/28 dots sits 3.3-5.2 mm
off the sherd** -- and Bl0 is the lane the assembler reads, so the future assembly ticket inherits it.
The mesh stage's unseeded ray-cast makes that single-run number unstable between runs. Nine on-mesh
pictures are with the conservator for the eye read; the 36-file geom bundle is kept on Spartan for the
assembly ticket. E1's question itself -- do these lines let SFS find joins -- is still open: this ticket
stops one step short on purpose. Ordering/vote direction (ticket 03) also still open.


**2026-11-02, ticket 57 — the dial cannot buy a clean split, and the breakline question inherits that.** The sweep the conservative separation test asked for (SFS_WORNESS 0.30-0.90 in 0.05 steps plus unset, nine pieces per arm, t55 harness) closes one escape route: **no dial value moves Surface_0 off the far face while holding the 9/9 genuine pairs.** On J1 the far-skin share stays 0.776-0.912 for every arm from 0.55 to 0.90 (in-arc 0.93-1.00); the low numbers at 0.30-0.50 are a surface-identity swap (0.30: S0 2532 points vs S1 13825) and lose J1/J5. Blind stretch and far-skin share are independent (blind 19.7-88.4 deg with no trend), so a shorter dead stretch does not mean the boundary moved to the near face. For E1 this matters twice: (a) it locates the J1 defect **upstream of the edge stage's knobs** — the crossing is set when the growth splits the cloud, before any wear cap acts, so a fix must know where the pottery ends, not how far it may bend; (b) it leaves a reusable read-only gate, check_separation.py (run 20261102-0450_05be12c_t57-sweep, md5 054ee00da99a1cf58d9d84ae5e0d361a), reporting far-skin share, double-cover, seam share, blind extent and Bl0 dot counts per arm — the check whose absence ticket 56 named. Control: the swept path reproduces the t55 run of record at 0.70 (metrics byte-identical). Lead-verified: re-ran the script on baseline and w065 (foldS0 2824/2919, farS0 0.8624/0.8615, genuine True both) and recomputed far share independently (0.8729/0.8544, fold edges exact). Given corrected: "717 fold points = 91.4 deg" was derived (717 = round(2824 x 91.4/360)); the lip is 1034 exact-duplicate pairs, not 37. The 50-dot floor this exposed is ticket 58, running. The question E1 poses — do our lines let SfS find joins — is still open, and ticket 57 stops before assembly by design.


**2026-11-02, ticket 58 — the short lanes are not the ceiling: neither the floor nor density seats a single Juglet piece.** The conservator read the t55 table, where only J7 clears the assembler's 50-dot gate, and asked whether the hard limit is costing seatable pieces, and whether the cure is to remove it or to densify. **The 50 is not an algorithmic threshold — it is the paper's own corpus-exclusion rule**, stated verbatim at papers/text/sfspp-2502.13986v1.md:329 and removing 8 of pot J's 9 pieces, exactly what the load-time gate (main_pristine_batch.cpp:86) does to our corpus. A second undocumented lane floor sits at class/reconstruction.cpp:72 (<10 dots, no R/t set); MINIMUM_NUMBER 6 is the LCS window (shortest run 7 dots) and is not binding on lanes of 23-54 dots. **Removing the floor buys nothing:** floor 10 and floor 0 are byte-identical, all nine pieces become active, 21 candidate pairs appear, and still 0 pieces seat — the one join made, (2,4), is not a ground-truth edge (GT(2,4)=0). **Densifying buys nothing either:** the same lanes resampled to 60 dots triple the candidates (63) and grow a 5-state graph, yet 0 of 16 testable GT edges pass and the pieces land ~0.46 m from home; three GT-adjacent pairs have lanes nearly touching (5.9-11.0 mm, 14-21 contacts under 2 mm) while facing 138-163 deg wrong — matching proximity without correct attitude, so the failure is not dot count. The density table shows why: the t55 lanes already sit at d = 1.82-1.92 mm, at or finer than the paper's 1.9 mm, so 8 of 9 short lanes are loop-length-limited — J9 needs d = 0.87 mm, 2.2x finer than the paper, and that is interpolating the same traced line, adding count and no boundary information. For E1 this sets a boundary on what line-side work can achieve: these lines are already at paper density, and neither more points nor a lower floor converts them into joins on this corpus. The shipped floor does not just discard pieces, it crashes: with 1-3 active pieces and zero candidates the batch exits 139 at ranking_system.cpp:727 (ext_state_[0] on an empty vector). Pot A's positive control reproduces 8/8 and 15/15, so the experimental binary is sound. Run 20261101-1913_d8f716f_t58-floor-density-panel, job 34175117 COMPLETED 0:0; lead-verified at the line. E1's question remains open.

**2026-11-02, ticket 59 — the break-surface stop does not rescue J1's breakline, and the ticket's control never ran.** Ticket 55 left one named defect for this question: J1's Bl0, where a run of 10 of 28 dots sits 3.3-5.2 mm off the sherd, because Surface_0 claims the **far face** of the wall (the J1 blind stretch; ticket 57's spine). Ticket 59 asked whether a growth stop at the break surface can move that claim onto the true face, and measured four signals from the meshes before building anything: **only thickness ray-pairing as a rate separates all nine** (wall 0.8915-0.9750, fracture 0.056-0.164, roll 0.011-0.255; interior faces 0.63-0.83), while plane-fit is 62 % J1-weighted and turn-over-5 mm separates 5 of 9. The **Pot A control is degenerate** at the primary parameters (0.286 mm dihedral noise; P01 top components 0.01 %) and its relabel retry OOM'd (job 34199355, 0:125), so the gate that should have gated Stage 1 never closed: the stop was built and run as a probe. Result, armed versus gate-closed on identical inputs: **J1 nS0 13 850 -> 351, farS0 0.8624 -> 0.1714, blindDeg 85.49 -> 22.60, but the genuine pair is lost (8/9)**; J3-J8 move -1 to -9 %, J2/J9 nearly unchanged. The mechanism is a contradiction the ticket records rather than explains: the in-growth test rejects 91 % of J1's candidates as break-like, while the offline measurement on the same piece pairs 89-98 % of its wall points and the mesh labels call 62.5 % of its faces wall — so J1's candidate bag, not the rule's polarity, is what is wrong. Nothing merged; the patch is run-dir provenance. The gate-closed rebuild is byte-identical to t55 on S0 (9/9 md5), so the t55 bundle remains the run of record.

Weight: four jobs, nine pieces, one control vessel; the lead re-verified the jobs, the identity gate, the U arm against t55, and re-ran the separation check itself. What it means for this question: the J1 Bl0 off-surface run is **not** cured at the source, so the assembly ticket inherits it exactly as ticket 55 left it. Ordering/vote direction (ticket 03) is still the other open lever.

**2026-11-15, ticket 72 — the patch carries the line, and trimming its break face buys a fifth of the defect for one join.** The conservator ruled that the sherds 5-8 fault is the surface, not a trace guard: on these sherds the boundary detector produced one loop and it is the outer lip, so there is nothing for a guard to choose between, and the paper's design expects the interior surface to stop short of the break face. Ticket 72 asked first whether the outboard stretches are break-face points of the interior patch, then whether trimming them moves the line. **Part A says the patch is the carrier**: carriers of the 86 off-lip dots pass ticket 59's ray-pair test 16/86 = 18.6% of the time, carriers of the 505 on-lip dots 449/505 = 88.9%, and 83 of the 86 outboard carriers are outward-facing; the run-time paired thickness on pieces 1/5/7 (1.85 / 2.53 / 2.87 mm) reproduces ticket 59's measured walls (1.876 / 2.527 / 2.839). **The trim works and is not enough**: one default-off switch (SFS_BREAK_TRIM) removes unpaired points from the cluster that becomes Surface_0, after the growth and before the spline boundary fit, with its window derived per run and a logged starvation guard; on all nine 3x pieces the pooled off-lip count at 0.8 mm falls 86/591 = 14.6% -> 69/591 = 11.7% (off-lip contour 51.0 -> 40.8 mm), piece 7 keeps 24.0 mm of a 101.9 mm contour, and touching pair 1-4 turns from +0.829 to -0.808 with 9 of 17 dots opposed, so the ticket's own definition names the reading the-trim-breaks-what-worked. **At 1x the switch is unusable**: the pass-1 thickness estimator collapses to 2.00 x spacing on seven of nine pieces (1.2537 / 0.6269), which calls 39-51% of the cluster unpaired and trips the guard, leaving those surfaces byte-identical — the guard, not the trim, is what protected them. Pot A is unchanged to within one dot with 9 of 9 lines. **Mechanism the lead added at landing**: the surface shrinks far more than the trim removes, because improveSurfaceBoundaryByFittingBSplineSurface re-derives its membership from the trimmed cluster and had been re-admitting the break-face strip (piece 1: 91 733 -> 69 117 Surface_0 points, -24.6%, against a 5.14% trim). That is why the cure is only a fifth and why the 1-4 correspondence set fell from 20 to 17 dots. For E1 this settles claim (1) on this vessel: the surface, not the tracer, puts the line on the outer lip, and the break-face signal is a real but partial lever; the estimator that makes it unusable at 1x is the next ticket's question, not a sweep. Crop: the 3x identity is bounded (+-1 dot against the shipped tree; no pristine 3x run exists), the 1x identity is byte-level, and Pot A's manifest is pinned from its own clouds so its gate catches drift only.

**2026-11-15, ticket 73 — the refinement is where the break face comes back, and gating it does not move the line.** Stage 0 attributed every off-lip dot of sherds 5-8: of 772 carrier dots, 69 sit off-lip at 0.8 mm (5: 22, 6: 1, 7: 39, 8: 7), and **39 of them (56.5%) were added back by `improveSurfaceBoundaryByFittingBSplineSurface`** (19 by its own patch's fit, 20 from another cluster), 30 were grown, 0 merged, and 29 the ticket-72 trim had already dropped. The paper's curvature gate (1.0) sees a median of 0.0096 and a maximum of 0.1345, so it can never fire on this data. **Arm A** (`SFS_REFINE_ADD_GATE`, 40 deg) leaves the pooled off-lip count 82/589 = 13.9% against 86/591, the off-lip contour 48.0 mm against 51.0 (sherd 7 31.8 -> 29.4 mm, short of the 12 mm bar), the touching pairs within 0.10 with 1-4 at +0.834 and none opposed, and at 1x J1's ruler splits (blindDeg 45.89 -> 21.59 and farS0 0.894 -> 0.254 better; ring 355 -> 325 and r2f 0.4435 -> 0.2901 worse). **Arm B** (`SFS_GROW_BASE_MM`) collapsed by construction: the ticket reused the per-step theta (3.87-6.77 deg) as the bound at a 5 mm base, where the measured wall turn is 22.8-27.2 deg and the off-lip turn 48.4-67.0, so piece 1 lost its interior altogether (Surface_0 6 753 points) and 236 of 415 dots sat off-lip; that is not evidence against a long base. Pot A is unchanged within one dot (piece 01 210 -> 161 dots, 8/8 pieces). Weight: one vessel, four sherds, one 3x draw per arm. What it means for E1: both causes are real — the refinement puts back 56.5% and the growth takes 43.5% — so no gate on the refinement alone can reach the dots that were grown; the next lever is the growth's own turn bound, at 45-55 deg over a 5 mm base and judged against the mean of the claimed points rather than the current front point.

**2026-11-16, ticket 74 - the chord growth is the strong lever and it misses sherd 7 by 5.4 mm; the merge gate cures only sherd 5, and the gate the ticket forced on every armed cell is what moved Pot A and sherd 1.** Three doors were tried one at a time on the 3x Juglet tree: Arm M refuses a whole break-face cluster at the merge (SFS_MERGE_CLUSTER_DOT, 0.887, which separates the bad sherd-5 join at 0.8838 from Pot A's worst accepted at 0.914), Arm G makes the growth judge a candidate's turn over a 1.5 mm chord against the chord's own bound (SFS_GROW_BASE_THETA_DEG 25 deg, chosen 6.65 deg above the wall p95 and 0.62 below the off-lip p90). Off-lip dots at the conservator's 0.8 mm cut: off 21/150, 3/141, 54/173 (31.80 mm), 9/126; M 0/147, 3/138, 49/165 (29.56), 9/124; G 0/145, 0/130, 29/170 (17.40), 0/120; GM identical to G on 6-8. So **the growth is what the break face listens to on sherds 6 and 8 and what halves it on 7, and the merge gate is what stops sherd 5's 1 190-point break-face cluster** - the two are complementary and neither reaches the 12 mm bar on sherd 7. Nine control cells with the refinement gate stripped show that the three failed side-bars are not the switches': Pot A (P02 +9, P04 +15 dots) and sherd 1's ruler (blindDeg 45.89 -> 21.59, farS0 0.894 -> 0.254, ring 355 -> 325, r2f 0.4435 -> 0.2901) move under the gate alone and are **byte-identical to the off arm under merge alone or growth alone**; pair 1-4's five opposed dots appear only when the gate and the merge switch run together; and pair 6-7's sign flip (+0.657, 0 opposed) is the chord growth's own cost, presenting a measured back-to-back join as a fold. Weight: one vessel, four sherds, one 3x draw per arm, a dot metric reproduced to the digit by a second implementation. What it means for E1: the surface-side cure has a strong lever now and a narrow remainder - sherd 7 keeps a 17.4 mm off-lip run whose chord turns are below 25 deg over 1.5 mm or are re-admitted later - and the next question is that remainder, not the doors already closed.

## 2026-11-16 - The remainder on sherd 7 is the patch boundary, and a negative pair dot means the line is on the break face (ticket 75)

Ticket 75 asked how sherd 7's last 30 off-lip dots survived the chord growth, and what the growth did to the 6-7 join. Both answers came back: a second, longer chord door (3.0 mm at 45 deg, on top of 1.5 mm at 25 deg) is tested at only 21 of the 30 dots - nine fall in the cnt2<3 fallback - and refuses 2, so the arm is neutral-to-harmful (sherd 7 17.40 -> 18.00 mm, pooled 30 -> 31 dots, one new dot on sherd 5). The dots sit on the exported patch boundary, which tickets 72 and 73 showed is settled upstream of the growth; no growth-side door can move them. And the 6-7 sign flip is not a fold: at the tight pairs the 7-side dot moves from 1.91 mm off its own inner wall (on the break face) to 0.15 mm (on the wall), with |n.radial| 0.504 -> 0.990. Two mating walls have parallel normals, two mating break faces anti-parallel ones, so a negative median is the defect, not a fold, and ticket 74's +0.657 reads the same way. Weight: one vessel, four sherds, one 3x draw per arm; Pot A 8 of 8 and the J1 ruler pass with the refinement gate stripped. What it means for E1: every growth-side door is now closed, the remaining 18.0 mm on sherd 7 is a surface-boundary property, and the next lever is where the patch's boundary is allowed to sit - a crease-aware re-cut before extraction, or a second trim on the refined cluster.


## 2026-11-16 - The break face is carried by the fitted surface, and the gate that would stop it needs the wall the loop does not have (ticket 76)

Ticket 76 asked why the refinement re-admits the strip the growth refused, and which gate could refuse it without costing the wall. Part A answered the why point by point: the 2,510 added points on sherd 7 are wall-like by ticket 59's ray-pair test (0.578, against 0.641 for the grown wall and 0.605 for the on-lip dots) while the 54 off-lip dots are not (0.074), so the band is not break face as a whole - the defect is the section of it that crosses the fracture face. The separation table then found no implementable gate: at a 5% wall cost every candidate removes nothing (window 0.70 -> 0.0000 removed / 0.0436 cost; band 1.50 -> 0.0000 / 0.0488; the pair test no threshold that low), the 140/40 normal-angle literals separate almost nothing, and the only rule that works is a ruler - each added point's distance to the interior wall - which at the admission rung does not exist yet because the surface that would supply it is the one being built (oracle at 0.8 mm: 64 of 65 refused, 0.0 carrier cost, 0.0495 wall cost). Armed anyway at the ticket's own 0.8 mm, the gate buys a tenth of the section and nothing more: sherd 7 53/176 (31.20 mm) -> 48/168 (28.20 mm), 16.20 mm short of the 12 mm bar, while sherds 5, 6, 8 and the pool hold; and it breaks both controls - Pot A P02 0 -> 4 and P04 3 -> 10 off-lip dots (6 of 8 within one dot), J1's r2f_le1 0.4435 -> 0.3329 (-24.9%). Weight: one vessel, four sherds, one 3x draw per arm, the off-lip ruler and the whole separation table reproduced to the digit by the lead's own scripts. What it means for E1: claim (1) again - the section is a property of the fitted surface, not of the growth, and no threshold on residual, angle or pairing can tell the crossing section from the wall it runs along; the cure needs the wall as an input, which points at a two-pass admission (export once with the gate off, measure each added point against that pass's interior wall, re-run admission with the ruler supplied) rather than another in-loop threshold.

## 2026-11-16 - The wall family is closed in its localised form too, and sherd 7's last 2.5 mm is not a wall-band problem (ticket 78)

The conservator's rule - refuse a point only when it is off the wall **and** fails ticket 59's ray-pair test, because a base floor is a real two-walled shell while a break face is not - was replayed offline on ticket 77's tables before any job (4 arms: conjunction vs local band, ed -0.40 and -0.70). The hypothesis is confirmed on its own terms: the conjunction spares the base floor (Pot A P05 **12 of 31,786** = 0.04 % refused, against 2,468 = 7.76 % for the band alone; P02 10 of 42,398; 1x J1 3.54 %), and it takes sherd 7 from **30 dots / 17.40 mm to 3 dots / 14.54 mm** - a tenfold cut in dots that still sits **2.5 mm short of the 12.0 mm bar**. The local-band variant (band only within 1.0 mm of an unpaired point) buys nothing on sherd 7 and costs 1x J1 **7.00 %** of S0 (969 / 13,834), firing the pre-registered stop rule: reading `localised-rule-hurts-controls`, and R1 on its own `localised-rule-too-weak`. Nothing shipped - no switch, no geometry moved. The 99.8 % precondition reproduced across three independent implementations (2,464 / 2,458 / 2,456 of 2,468, the spread being the probe step and the exit-dot convention). Weight: 26 pieces, offline, one draw each, guards active wherever a number is reported. What it means for E1: every wall-band family is now closed - whole-piece (ticket 77) and localised (ticket 78) - and the three points the ray-pair test still vouches for are the only part of the flap left; the surface side is no longer the lever.
## 2026-11-17 - Correction: the localised wall rule was measured with a broken contour metric, and it does clear sherd 7's flap (ticket 78)

Two measurement defects in ticket 78 were found on review and re-measured here (`C:/PR/artifacts/t78/lead_verify78b.py`, `lead_verify78c.py`). **First**, the off-lip contour length was summed as `np.diff` over the *surviving* dots (`stage0_78.py:65-68`, called at `:137`), so every gap left by a deleted dot became a straight chord: 3x sherd 7 at ed -0.70 decomposes into 0.601 mm (39->40) + 1.791 mm (40->43, two deleted dots) + **12.146 mm** (105->131, twenty-five deleted dots). The surviving off-lip dots are **three** (trace indices 40, 43, 131) in two patches, the larger spanning **1.79 mm**; no contiguous off-lip boundary survives. So R1 - wall band **and** ray-pair at ed -0.70, guard active - meets the offline bar of <= 3 dots and <= 3 mm on sherd 7, with the controls untouched (Pot A Piece 05 0.04 %, 1x Juglet Piece 1 3.54 %, no on-lip flip), and ticket 78's Part A reading `localised-rule-too-weak` is **withdrawn** as a measurement artifact. **Second**, the oracle arm seeded ground-truth poses without the axis conjugation the assembler documents (`hpc/tools/main_pristine_batch.cpp:319`, implemented at `:333` as `T_axis[y].GT[y]^-1.GT[x].T_axis[x]^-1`), so its 554-2,218 mm residuals measure the patch, not the data; and the blind arm's 0 of 9 cannot speak for the cleaned breaklines, because ticket 333 had already measured 0 of 9 for the 3x Juglet on that same shipped assembler. What stands from ticket 78 is the cell check (8 of 9 inner-wall sherds, sherd 7 alone at 32 dots / 18.60 mm) and the Pot A control (8 of 8, 15 of 15). The question now moves to two tickets: `structure-from-sherds-pp` ticket 361 puts the GMnr 3x breaklines through ticket 358's 6-DoF assembler, which already seats 9 of 14 joins on the older lanes; ticket 79 wires R1 into this pipeline and re-traces the boundary, because the offline replay deletes points but never re-traces.

## 2026-11-17 - The wall-pair rule is in the pipeline and clears sherd 7's flap in a real cell (ticket 79)

R1 (wall band **and** ticket 59's ray-pair test) is now one default-off switch, `SFS_WALL_PAIR_FILTER=pair`,
applied to the clustered cloud before the spline fit and to the refinement add-backs (`mesh_processing_headless.cpp:3105`,
`:3338-3340`, `:3561-3566`), and the extractor was run again on the trimmed cloud rather than the points merely deleted.
On the 3x bundle, sherd 7 goes from **34 off-lip dots / 13.6 mm** (switch off) to **2 dots in one adjacent pair,
**0.599 mm** — the bar is <= 3 dots and <= 3.0 mm. Controls hold: Pot A Piece 05 drops **0.401 %** of its S0
(62 of 15,460; P02 0.077 %, P03 0.082 %, P04 0.094 %, P06-P08 0, P01 `base_skip`), no on-lip Bl0 dot flips, and 1x
Juglet Piece 1 drops **0.947 %** (20 -> 6 off-lip dots). Coverage 36/36, 36/36, 32/32 files. The switch-off arm is
unchanged apart from the mesh stage's own unseeded ray-cast draw (34 / 36 / 33 off-lip dots across arms), so the
improvement is outside the run-to-run spread; identity is measured, not asserted.

Two limits travel with it. The gate's patch column was computed with a 3 mm spatial linkage rather than chords
between adjacent surviving dots, so the off-arm patch is **15.601 mm** by the ticket's metric, not the printed 13.639,
and 1x J1 keeps a **5.4 mm** contiguous run (its bar is the point share, not the patch). And the boundary where the
flap was removed is visibly stepped — the dot count cannot see that, so whether the new line helps assembly is the
assembler's question (ticket 361 measured 6 of 9 sherds and no seating with the GMnr lanes before this change).
Reading: `wall-pair-filter-cures-sherd-7-in-pipeline`. What it means for E1: the surface side is closed on this
family in the pipeline as well as offline, and the remaining question is no longer the breakline.

The switch-off arm is not byte-reproducible (the mesh stage draws 30 ray-cast points from an unseeded generator),
so identity here means within the run-to-run spread, measured: 8 of 36 geometry files come out identical between
two runs of the same build and the switch-off off-lip count itself moves 34 / 36 / 33, while the wall-pair arm's 2 is
outside that spread and no `[SFS-79]` line appears in any switch-off cell.

## 2026-11-17 - The wall-pair rule is on by default, and the new line is staged for the eye (ticket 80)

The conservator's decision: the rule is **on unless asked off**. `SFS_WALL_PAIR_FILTER` now defaults to
`pair`, only `off`/`0` turns it off, an unreadable value still warns and stays off, and the banner names
where the state came from — `on (default)`, `on (env)`, `off (env)` — so a log can never be ambiguous
about whether a run meant to filter (`mesh_processing_headless.cpp:2727-2754`). `bin-80` reproduces ticket 79
in both directions: sherd 7 **2 dots / 0.601 mm** (a second draw 3 / 1.199 mm), 1x J1 **6 dots / 5.400 mm**
against 20 / 33.998 off, Pot A Piece 05 **62 of 15,460 = 0.401 %**, P01 `base_skip`, coverage 36/36, 36/36,
32/32, and the off cells print no rule line. Two limits are recorded on the ticket: P04's **one** on-lip flip
breaches the ticket's zero-flip bar and is proven to be the ray-cast draw (its S0 is 32,683 points either way
but differs in md5), and ticket 79's "34 off-lip dots" is one draw of four (30 / 33 / 34 / 36, largest run
12.6-16.2 mm), so the off arm must be quoted as a range.

The line itself is not yet accepted. Three visual-qa looks stage the **old** edgeline (grey-blue) and the
**new** one (red-orange) together on all nine pieces — `edgeline_t80_3x`, `edgeline_t80_1x`, and
`edgeline_t80_truepose` (pieces 5-8 in the key pose, where the 6-7 seam is read directly) — because a stepped
boundary where the flap was removed is invisible to a dot count. Reading: `default-on-holds-and-overlay-staged`.
What it means for E1: the rule is the default from now on, but **the breakline is accepted by the conservator's
eye, not by this measurement**, and assembly on it (ticket 362) waits behind that look.

**2026-11-17 — the axis stage is fed the answer key, and our own axis is one to four wall thicknesses off
(ticket 332).** Every Juglet seating so far read its axis from `Dataset/Juglet_large` (the GT axis ×3) or from
the authors' released Pot A axes; the axes our code produces are right on **6 of 9** pieces (p2 13.16, p3 28.39,
p7 **47.92** deg). The cause is a criterion, not a unit or a pool: `profile_cost` measures a width over a k=24
neighbourhood of **0.116-0.175 mm** while the walls are **2.0-2.3 mm** apart, so a 2 deg line and a 48 deg line
differ by 3.8-6.7 % and piece 2's wrong line is preferred 0.00595 against 0.04594; a good line exists within
10 deg on 9 of 9 pieces (0.36-8.68) but sits at pre-refine cost rank 64-100 of 120 and is discarded. Nothing
shipped: 172 of 172 pot axes byte-identical. So the 9-of-9 seating stands, but it stands with a loan in it — on
our own axes an end-to-end run would be reading breakline error and axis error together, and the axis error is
the larger of the two.

**2026-11-17 — the axis is recoverable once the join is given, and not before (ticket 334).** Joining two or three
sherds at their true pose and pooling them drags piece 2 from 13.2 deg to about 1, piece 3 from 28.4 to about 1,
piece 9 from 29.8 to about 0.9: 9 of 9 pieces within 5 deg at 1x exact, 8 of 9 pairs within 5 deg under a +3 deg /
+1 mm joint error. But the pose was **given**, and the pipeline needs the axis first to find the pose, so this is a
refinement that belongs *inside* a join → pool → re-fit → re-join loop, not a fix that runs before it. Every
single-sherd route is now closed by measurement: the wall-thickness cost (333), a bounded polish (A1: 7/9 at 1x,
**3/9 at 3x**, and 15 of 141 corpus pieces lost), an uncollapsed shortlist (A2: 5/9, 75/141), and conditioning,
which flags three of the four spherical pieces but puts p9 at the 34th corpus percentile and flags four pieces that
are already solved. On the 3x lane the pair level is 6 of 9 at 200k and 5 of 9 at full density, with 3-5 and 7-9
failing at every estimator and density — so the 1x numbers must not be quoted for the seating lane. Nothing
shipped; the corpus is byte-identical.

**2026-11-17 — the axis cannot be found by shell thinness at all, so the answer key stays (ticket 333).** A
wider-width statistic (the p90-p10 radial spread of both walls, behind a default-on switch, polish capped at
5 deg) was built and measured against seven bars: 1x rank-0 **5 of 9**, 3x **3 of 9**, and **163 of 163** pot
axes moved (median 39.99 deg, max 89.83) — so it was discarded, not shipped, and `sfs_axes/` is unchanged.
The decisive number is not the score but its sign: on **all nine** pieces the GT axis costs **more** than our
wrong line (+0.12 to +0.39 mm). A wall patch of a surface of revolution is almost as thin about any nearby axis,
so no reweighting of this family can find the vessel axis — it can only move which wrong line wins. What did
work is the 5 deg bound on the polish (9 of 9, max 5.00 deg), which is where the current 6-of-9 partly comes
from luck. The key is therefore still the answer key, and the next axis design must use evidence that is not
the shell's thickness: the rim or base ring, the piece's boundary curvature, or several pieces at once.

**2026-11-17 — the eye passed, and the way it was shown was wrong.** The conservator looked and ruled the
Juglet's new edgeline right (*"the juglet new edgeline proven to work now"*), so the switch stays on and
assembly on it is legitimate. But the look itself failed: the old and the new line drawn colour-coded **in
one space** made neither readable — *"i can't see either very well"*. His ruling, now a standing rule in
`docs/agents/visual-qa.md`: never draw two candidates in one space to compare them; stage each as its own
look or as switchable toggles, and keep overlay for locking a disagreeing frame. Ticket 80's Status is
`resolved` on his eye, and what it does **not** say is that the line is right on any other pot — the 1x
set moved on seven of nine pieces and J1 keeps a 5.4 mm run, measured by the gate, not seen.


