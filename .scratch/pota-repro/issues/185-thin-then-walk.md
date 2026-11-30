# 185 - Thin band to centreline, then walk (arm 3 of 3-way shootout)

Status: resolved (WINS shootout)

## Lead verdict (2026-10-20)
- 204 dots / arc 365.0 / closure 1.79 / gaps 0 / D-tokens 2 (run 131) / rim-med 0.64.
- Passes every bar; verbatim walker, key-free, no walker change. Qualifications: arc 5%
  short (smoothing shrink), 8 contiguous author stations uncovered (24-31 kink sector).
- SHOOTOUT WINNER vs 183 (D28) and 184 (refuted). Evidence: artifacts/pota185/.
- Next: 186 bundles this loop for E2E (p180 pattern).
Answers: E1-do-our-breaklines-let-sfs-find-joins

## Goal
Collapse the ~2-wide TRUE strip to its centreline (worker's method), then run the verbatim existing walker on the thinned dots. With no width left it cannot zigzag.

## Common bar (all three arms): C01 new-edgeline TRUE-strip bag (paths in tickets 179 + 182; 182: .scratch/pota176_repro/p176_stepB2.txt, p176_lib.py walk_m144). Reference to match: p180 hand single loop, 220 dots / 383.5mm / closure 1.48 (.scratch/pota180_repro/p180_C01_single_walk.npy). Author key CHECK-ONLY never build: ORIG ring 211 / 380.0. Report: dots, arc, closure, med/max step, gaps over 5mm, D-tokens, order-coloured trace render (eye-checked), rim-truth med vs author, explicit key-free declaration (every input the rule used). Constraints: laptop-side read-only, COMMIT NOTHING, no Spartan. Honest negative with numbers is a result, not a failure. Acceptance: 240 dots or fewer, closure 2.0 or less, single station-wrap, render + numbers + key-free declaration. PLUS re-gated rim-truth (centreline invents points - prove med vs author still holds); or honest negative.
