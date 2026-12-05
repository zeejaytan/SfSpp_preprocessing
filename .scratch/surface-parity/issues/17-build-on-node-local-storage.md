# 17: Move SfS++ Surface Parity builds to node-local storage

**Answers:** none
**Status:** in-progress
**Working in:** Spartan quota follow-up (2026-12-05)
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

