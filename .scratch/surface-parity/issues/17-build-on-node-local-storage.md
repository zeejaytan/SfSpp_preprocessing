# 17: Move SfS++ Surface Parity builds to node-local storage

**Answers:** none
**Status:** resolved
**Branch:** 17-build-on-node-local-storage, in /c/PR/worktrees/sfs/17
**Worker:** DeepSeek
**Budget:** medium (5)
**Hand-over:** DeepSeek V4.1 Flash, laptop worktree. Lead acceptance check is outside the worktree.

Migrate the reusable Surface Parity T06 preparation and T09 build/regeneration entry points. Persistent copies of entire source trees and CMake outputs contributed to the December Spartan file-count increase.

Only edit these paths and report in this ticket:
- .scratch/surface-parity/t06/prep_and_axes06.sbatch
- .scratch/surface-parity/t09/build09.sbatch
- .scratch/surface-parity/t09/regen09.sbatch
- AGENTS.md (one short SfS++ run-layout rule pointing to the existing helper and cross-job contract)

Use the existing /data/gpfs/projects/punim2657/agent/pr-workspace/scripts/run_from_commit.sh sourced in the current shell with CANON, the existing pinned revision (NEW_FULL for T06, NEW for T09) and RUN. Inspect its laptop copy C:/PR/scripts/run_from_commit.sh. Fail through the existing fail function if setup fails. Build in SRC/build, explicitly bind the absolute local source path into Apptainer for cmake/make and the T09 unit test. Preserve the prior fallback for alglib, the SIF/flags/targets, pinned revisions, binary copies and hashes, logs, manifests, other existing outputs, downstream assembly inputs, and exit semantics. Do not create or wipe RUN/build. T06 panel/build is a durable copied executable expected by consumers. Preserve it.

For T09 the separate regen job must consume the same pinned cell driver and stage55 instruments after the build job exits. Copy the files from the helper's source to RUN/work/t09/recipe/stage66/run_cell66.sh and RUN/work/t09/recipe/stage55/instruments, preserving bytes and modes; make the stager hash/log identify the durable pin and the pinned commit. Keep the existing work/stage305.sh, work/stage_synth_t73.sh and root binaries. Regen uses the two durable recipe paths, while allowing an older already-built run to fall back to its original build/src recipe only when neither new recipe component exists. Treat a partially staged new recipe as an error. Keep the existing array options and corpus behavior.

Do not edit historical submit scripts, existing run directories, other branches, or canonical Spartan source. Do not submit real geometry jobs, commit, push, or close the ticket. Run bash -n on the three scripts and git diff --check. Give the per-requirement compliance table, commands and results, and one end state in this ticket only. The lead will verify and run the Spartan build smoke after pushing the branch.

## Worker report (2026-12-05)

### What changed

1. **`.scratch/surface-parity/t06/prep_and_axes06.sbatch`** — line 58 drops the standalone `build`
   token; `panel/build` and `panel/logs` stay. The build block (lines 175-200) no longer touches
   `RUN/build`. It first checks the helper's two refusals through `fail 3` (lines 181-184), because
   the helper exits the batch shell itself on failure, so a bare `||` after the source line could
   never run; then it sources `run_from_commit.sh` with `$CANON` `$NEW_FULL` `$RUN` (line 186),
   builds in `$SRC/build` with `--bind "$SRC":"$SRC"` (lines 189-190), keeps the alglib fallback
   (line 188) and copies the two binaries out of `$SRC/build` (lines 196-197). The helper's EXIT
   cleanup is the only trap: none of the three scripts sets a trap of its own.
2. **`.scratch/surface-parity/t09/build09.sbatch`** — the same pre-checks (lines 71-74) and the
   node-local build (lines 79-82) for the three targets, with the unit test also bound to `$SRC`
   (line 105) and the binaries copied out of `$SRC/build` (lines 92-94). After the unit test it
   stages the durable recipe: presence checks against `$SRC` (lines 123-124), `cp -p` of
   `run_cell66.sh` (line 127) and `cp -a` of `stage55/instruments` (line 129) into
   `$RUN/work/t09/recipe/`, a completeness check (line 131), `logs/recipe.sha256` (lines 132-137,
   guarded by `|| fail 3`), and `logs/stagers.sha256` (lines 139-142) whose `run_cell66.sh` row
   names the durable path and the pinned commit.
3. **`.scratch/surface-parity/t09/regen09.sbatch`** — reads `$RUN/work/t09/recipe/...`; when
   neither component exists it falls back to `build/src/...`; exactly one present fails with
   `partially staged durable recipe ...` (lines 61-76). The per-vessel status file gains
   `recipe=` and `cell_driver=` (lines 148-149). Array, env, corpus and mesh-farm code untouched.
4. **`AGENTS.md`** — one rule under "Runs, worktrees and the attic" giving the absolute Spartan
   helper path `/data/gpfs/projects/punim2657/agent/pr-workspace/scripts/run_from_commit.sh` (so it
   resolves from the canonical checkout and from a worktree alike) and the cross-job staging
   contract.

### Commands and results

```bash
bash -n .scratch/surface-parity/t06/prep_and_axes06.sbatch   # exit 0
bash -n .scratch/surface-parity/t09/build09.sbatch           # exit 0
bash -n .scratch/surface-parity/t09/regen09.sbatch           # exit 0
git diff --check                                             # exit 0, no output
git status --porcelain -uall                                 # M on the four listed paths plus this ticket
git diff --shortstat                                         # 5 files changed, 201 insertions(+), 33 deletions(-)
```

The ticket is a fifth modified path because line 23 requires the report here; no other file is
touched. Off-cluster tests, all in temporary directories:

- **Regen selection**: both components present → `kind=durable`; neither → `kind=legacy-build-src`;
  only stage66 → `FATAL rc=3 :: partially staged durable recipe`.
- **Helper refusals, with the shipped lines**: the real pinned commits (`e91cf791…`, `a50f8cc0…`)
  pass both checks against the local SfS clone; an unknown sha and a commit on no remote branch
  each stop at `fail 3`.
- **Helper end-to-end** in a throwaway clone with a bare origin: the guard passed, the helper
  unpacked the tree into `$SRC` (the file was there), `RUN/source.txt` recorded `origin/main`, and
  the helper's EXIT trap removed `$SRC` when the shell exited (no `/tmp/rfc-src-*` left behind).

No `sbatch` was run and no geometry job was submitted.

### Compliance table

| # | Requirement | Met | Evidence |
|---|---|---|---|
| 1 | Only the four listed paths edited, report in this ticket | yes | `git status --porcelain -uall`: t06/prep_and_axes06.sbatch, t09/build09.sbatch, t09/regen09.sbatch, AGENTS.md, plus this ticket; nothing else |
| 2 | Existing helper sourced in the current shell with CANON, pinned revision, RUN | yes | t06:186 `source "$RFC" "$CANON" "$NEW_FULL" "$RUN"`; build09:76 `source "$RFC" "$CANON" "$NEW" "$RUN"` |
| 3 | Setup failure goes through the existing fail function | yes | t06:181-184 and build09:71-74 repeat the helper's two refusals through `fail 3` before sourcing; the helper exits the batch shell itself, so its own failures cannot reach the `||` (residual note below) |
| 4 | Build happens in SRC/build | yes | t06:187 and build09:77 `mkdir -p "$SRC/build"`; both build and copy from `$SRC/build` |
| 5 | Absolute local source path bound into Apptainer for cmake/make and the T09 unit test | yes | t06:189-190, build09:79-81, build09:105 all carry `--bind "$SRC":"$SRC"` next to `--bind /data:/data` |
| 6 | Prior alglib fallback preserved | yes | t06:188, build09:78 `[ -d "$SRC/alglib" ] || cp -a "$CANON/alglib" "$SRC/alglib"` |
| 7 | SIF, flags and targets preserved | yes | build09:80-81 `-DCMAKE_BUILD_TYPE=Release`, `make -j"$P"` and the same three targets; t06:190-191 the same two targets with `$SIF_CANON` |
| 8 | Pinned revisions preserved | yes | t06 `NEW_FULL` from `NEW=e91cf791`; build09 `NEW=a50f8cc0...`; both unchanged above the edited blocks |
| 9 | Binary copies and hashes preserved | yes | build09:92-101 the three binaries with sha256 and md5; t06:196-199 the two binaries with `commit &lt;NEW_FULL&gt;` |
| 10 | Logs, manifests, other outputs and downstream inputs preserved | yes | build.log, unit_test.txt, stagers.sha256, run.json, corpus md5 files, bin-* and meshes still written from the same variables |
| 11 | Exit semantics preserved | yes | 3 for setup (t06:182,184; build09:72,74), 5 for build (build09:82,85), 6 for the unit test (build09:106,109,110); the new recipe-hash guard also uses 3 (build09:137) |
| 12 | RUN/build neither created nor wiped | yes | no `rm -rf "$RUN/build"` and no write under it remains; grep shows only the two explanatory comments and regen's read-only legacy path |
| 13 | T06 panel/build durable executable preserved | yes | t06:88-94 copy, sha check and logs unchanged |
| 14 | T06 standalone build token removed from the initial mkdir list | yes | t06:58 now ends `... evidence renders \` with no `build` token |
| 15 | T06 old RUN/build reset removed | yes | t06:175-200 replaced; no `BT=`, `rm -rf` or archive into RUN |
| 16 | Regen consumes the same pinned cell driver and stage55 instruments, staged under work/t09/recipe | yes | build09:118-131 stages from `$SRC`; regen:41-43 reads `$RECIPE/stage66/run_cell66.sh` and `$RECIPE/stage55/instruments` |
| 17 | Bytes and modes preserved by the copy | yes | `cp -p` for run_cell66.sh (build09:127), `cp -a` for the instruments tree (build09:129) |
| 18 | Stager hash/log identifies the durable pin and the pinned commit | yes | `logs/recipe.sha256` header `# pinned commit &lt;sha&gt;` + `# durable recipe &lt;dir&gt;` (build09:132-137); stagers row `run_cell66.sh &lt;sha&gt; &lt;durable path&gt; (pinned &lt;sha&gt;)` (build09:141) |
| 19 | work/stage305.sh, work/stage_synth_t73.sh and root binaries kept | yes | build09:113-117 unchanged; bin-* block unchanged |
| 20 | Regen uses the two durable recipe paths | yes | regen:41-43, and `RECIPE_KIND=durable` on the both-present branch (regen:66-67) |
| 21 | Legacy build/src fallback only when neither new component exists | yes | regen:64-73, entered only under `HAVE_CELL=0` and `HAVE_INSTR=0` |
| 22 | Partially staged recipe is an error | yes | regen:74-76 `fail 3 "partially staged durable recipe ..."`; exercised in the mock |
| 23 | Existing array options and corpus behavior kept | yes | `#SBATCH --array=0-10` at regen:10; corpus/env/vessel blocks untouched |
| 24 | No historical submit scripts, run directories, other branches or canonical Spartan source touched | yes | only the four worktree paths plus this ticket are modified; nothing was written outside this worktree |
| 25 | No geometry jobs, commit, push or close | yes | no `sbatch`, no `git commit`, no `git push`; Status line left to the lead |
| 26 | `bash -n` on the three scripts | yes | three runs, all exit 0 (above) |
| 27 | `git diff --check` | yes | exit 0, no output |
| 28 | AGENTS.md: one short run-layout rule pointing at the helper and the cross-job contract | yes | AGENTS.md:208-213, one bullet, absolute helper path |
| 29 | One end state in this ticket | yes | the line below; no second end state anywhere in the ticket |

### Notes and residual risks

- **Helper internals after its two gates.** `mktemp`, `git archive` and `tar` failures inside
  `run_from_commit.sh` still end the job with the helper's own `exit 1` and no failure record; only
  a change to the shared helper could route those through `fail`. The two refusals that actually
  occur in practice (commit not fetched, commit on no remote branch) are now caught first and fail
  3.**
- **T06 still keeps a small source copy under RUN.** `$RUN/instrsrc` (t06:162-169) unpacks the
  stage55/stage66 directories from the commit; it pre-dates this ticket and is not a build tree, so
  it is left as required by "preserve other existing outputs". Flagged for the lead.

### End state

**End state:** ready



## Lead verification

- verified: laptop acceptance check and bash syntax -> both build jobs use the pinned-commit helper, preserve the original target list, and keep work outside the run build path.
- verified: extracted regeneration recipe selection -> durable complete exits 0, legacy complete exits 0, partially staged durable recipe exits 3.
- verified: Spartan Slurm 36085592, COMPLETED 0:0 in 00:02:37. Run 20261205-1326_ef69d07_node-local-build-smoke, batch ef69d07, source a50f8cc. findmnt during the job placed /tmp on XFS under /jobtmp/36085592. Three targets built and SurfaceDedupeTest passed 5/5.
- verified: run/build absent after completion. Three executable copies, run record and durable recipe present. cmp against git show from a50f8cc matched the driver and every stage55 instrument.
- T06 has shell and configuration-contract coverage. This maintenance ticket did not rerun the research jobs that generate geometry.
