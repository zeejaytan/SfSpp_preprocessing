# Ticket 04 implementation notes

All heavy work runs through `run04.sbatch` on Spartan Sapphire. The upstream
corpus, frozen t09/t03/t331 runs, SIF and binary are read-only. Every stage,
dump, log and deliverable stays under this ticket run directory.

## Frame and measurement rules

- Pots use 1x millimetres. Juglet_def3x walls, dumps and selector inputs stay
  in native 3x tree units; distance, display and GT scoring divide positions by 3.0.
- `med_thick_mm` is the median of `cKDTree(S0).query(S1)`. Protrusion uses
  `max(d - med_thick_mm, 0) > 4.0`; the second fraction uses
  `d > 1.5 * med_thick_mm and d > 2.0`.
- Part B uses each piece baseline_t09 median thickness for every arm, holding
  the protrusion threshold fixed while clustering parameters change.
- Part C identifies the handle as `d(S1,S0) > 4.0 mm` in the 1x frame (7,658
  points), centres the circular crop on it, and calls the frozen
  `draw_pool(seeds=10, step=10) -> select_union_lines(max_candidates=6,
  tri_select=None)` selector in native 3x coordinates. Rank-0, best-of-up-to-3
  and radial/axial GT error follow Ticket 17 exactly.
- Juglet baseline and merge arms set `SFS_PAPER_THETA=3.4` explicitly. In the
  frozen binary, `SFS_WORNESS=0.7` otherwise replaces the default theta with a
  formula-derived value (3.865608 on the first attempt). The two theta arms
  explicitly override it to 2.5 or 2.0. The parser and output gate enforce the
  effective r2 JSON theta for every arm.

## Part B deterministic stage enum

Final S1 protrusion points map to both pre-merge r2 and post-merge r3 dump
clouds with 0.1 mm tolerance in the 1x scoring frame. SciPy query returns
`(distances, indices)`; `query_nearest` normalizes that to `(indices, distances)`
before label indexing. Classification uses only points that map to both rungs:

- `growth_r2`: at least 95% of the mapped band is already in r2 top two clusters.
- `merge_r3`: at least 95% of the band outside r2 top two enters r3 top two
  through that destination cluster's recorded multi-source `cluster_pre_merge_tags`
  lineage. Unrelated accepted merges cannot trigger this label.
- `split_clean`: a nonempty band remains outside the top-two body clusters,
  including the no-protrusion case.
- `shattered`: r2 has fewer than two clusters or fewer than 95% of the band
  maps to both rung clouds, so ownership cannot be assigned without guessing.

Accepted merges are cross-checked between `r3_after_merge.json.merges` and
`[PAPER-234] pass N: merge X into Y` lines in the final `paper grow` attempt of
`mesh.log`, with the `[RETRY-23]` retry number checked against r3 JSON. Full per-arm cluster
sizes, mapping distances and JSON evidence are in `logs/crease_details.json`. The
frozen JSON stores `clusters` as a size array; the parser also verifies those
sizes against PLY cluster IDs and checks `sum(cluster sizes) +
points_in_no_cluster == npts` at both rungs. S0 is mandatory; a missing S1 is
accepted only for a one-cluster r2 arm, and the output gate enforces the same rule.
Part C's `NO_HANDLE` arm removes every point in the 7,658-point handle mask;
the gate checks `NO_HANDLE s1_pts = FULL s1_pts - FULL handle_pts` at every span.

## Reproducibility caveat

The frozen mesh stage draws unseeded random ray-cast samples, so identical
inputs do not guarantee byte-identical mesh outputs. The final contract has 20
valid arms. Three initial Juglet baseline/merge outputs used the wrong
worness-derived theta and were superseded by explicit `theta=3.4` reruns; the
invalid outputs are retained under `work/superseded_worness/`. Classification
is deterministic, but binary output is not claimed to be deterministic.

## Verification

`check_outputs04.py` checks exact headers, row/column counts, expected arm and
piece coverage, finite numeric fields, the 7,658-point full handle identity,
PNG byte size/DPI, all 20 mapping diagnostics (including the 0.1 mm p95 bound
for every nonempty band), exact effective theta and env overrides, and optionally
final Slurm status. Visual inspection
of all three PNGs remains separate. The worker writes `logs/run_status.txt` only after
`sacct` reaches a terminal state, then reruns the gate with `--run-status`.
