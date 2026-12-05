# 18: Build older SfS++ assembly replays on node-local storage

**Answers:** none
**Status:** ready-for-human (worker done 2026-12-05; lead acceptance check pending)
**Branch:** 18-localize-assembly-replay-builds, in /c/PR/worktrees/sfs/18
**Worker:** DeepSeek
**Budget:** medium (5)
**Hand-over:** DeepSeek V4.1 Flash in the laptop worktree. Lead acceptance check is outside the worktree.

Migrate the replays produced by these four tracked launchers: .scratch/pota-repro/t322/make_e2e_runs.sh, .scratch/pota-repro/t323/make_e2e_323.sh, .scratch/surface-parity/t08/launch_e2e08.sh and .scratch/surface-parity/t09/launch_e2e09.sh. Keep the immutable Spartan submit scripts they read intact. Add just one reusable transformer scripts/remote/localize_assembly_replay.py (stdlib Python, stdin transformed sbatch -> stdout, one required mode panel or juglet, fail closed on unexpected template shape). Only these five files and ticket write-back may change.

Panel mode covers all T319 pot templates and the T323 legacy t320b Juglet template. Their build and run Apptainer invocations each contain --bind "$WORK":/panel (verified twice per original). Before first such invocation, make a new per-job directory via mktemp -d under job TMPDIR (fallback /tmp, which Spartan mounts per job). Create build child, echo its path to the Slurm log, and set EXIT cleanup for it. Give both invocations an explicit nested --bind from the local build child to /panel/build, after the original /panel bind. Do not move any other work, logs or data. Fail closed if two matching binds are not present, an EXIT trap pre-exists, or nested build override is already defined.

Juglet mode is the T05-derived template used by Surface Parity T08/T09. It sets PANEL=$RUN/arm/$ARM, creates "$PANEL"/psrc, extracts the unchanged src362.tar.gz there, verifies source bytes, and calls Apptainer twice (warm-up --bind "$PANEL":/panel and later $BIND constructed from --bind $PANEL:/panel). Allocate the same per-task scratch directory after PANEL assignment, with build and psrc children. Redirect all host "$PANEL"/psrc references to the local psrc. Attach explicit nested binds for /panel/build and /panel/psrc to both invocations (keep the original parent bind, and use quoted explicit arguments in the runtime invocation, not unquoted expanded new paths). Keep the container guest paths, all logs, shims/hashes, compiled-arm logic, data controls, postprocessing, resource and array semantics byte-for-byte outside the minimal changes. Use mktemp so array tasks do not share a build. No new tests committed; send evidence of syntax and representative transformations.

Pipe each launcher's existing sed output through the transformer before sbatch. Use the published canonical origin/main Git object to load the helper at launch (git -C /data/gpfs/projects/punim2657/sfs_preprocessing show origin/main:scripts/remote/localize_assembly_replay.py), with an optional SFS_REPLAY_LOCALIZER absolute path override for pre-merge/testing, and capture Git failures before invoking Python. T09's embedded generator scripts must work when run directly after generation, so make the helper selection available in both of them (or use an equivalent small mechanism that persists the helper beside them in the run). Run bash -n on launchers and transformed output before submitting. Do not change templates for axes or summary jobs. report dependency resolution and changed-file list. Do not commit, push, run geometry jobs or edit Spartan. The lead will independently verify with archived exact input templates and a Spartan container smoke.

## End state (worker, 2026-12-05)

Worker finished. Nothing committed, pushed or submitted; no Slurm job was run and nothing on
Spartan was created or edited. The five files below are the whole diff, plus this write-back and
the status line. The lead's acceptance check remains outside this worktree, as the Hand-over says.

## Dependency resolution

1. **Helper source.** Each launcher loads the transformer from the published object of the
   canonical Spartan checkout, never from this branch:
   git -C /data/gpfs/projects/punim2657/sfs_preprocessing show origin/main:scripts/remote/localize_assembly_replay.py.
   sfs_localizer_text() captures that failure (exit 3, message on stderr, nothing on stdout)
   *before* Python is invoked, so a missing or stale published helper aborts the launch instead of
   submitting a replay that would build in the run tree.
2. **Pre-merge override.** SFS_REPLAY_LOCALIZER overrides the lookup, absolute paths only (a
   relative path is refused with exit 3), so this branch can be tested before the merge.
3. **No temp file.** Python is fed the script on argv and the sed output on stdin:
   python3 -c "$text" "$mode". Nothing is written beside the helper, and Spartan needs no
   checkout of this branch.
4. **T09 products.** The two T09 make-scripts are written at launch time, so the launcher persists
   the same two functions as $RUN/work/t09/sfs_localize.sh and each generated script sources it via
   STAGE=$(cd "$(dirname "$0")" && pwd). Both still work when run directly after generation, from
   any working directory.
5. **Syntax gate before submission.** Every transformed sbatch is checked with bash -n before
   sbatch; the T09 launcher also checks both generated make-scripts before running them.

## Changed files (5)

| file | change | lines |
|---|---|---|
| scripts/remote/localize_assembly_replay.py | new transformer: stdlib only, one required mode, stdin sbatch to stdout, fail closed | 230 |
| .scratch/pota-repro/t322/make_e2e_runs.sh | helper (:14), sed output piped through localize_replay panel (:48), syntax gate (:51) | 60 |
| .scratch/pota-repro/t323/make_e2e_323.sh | same helper (:17); pot sed through panel mode (:71, gate :74); legacy t320b Juglet sed through panel mode (:93, gate :95) | 103 |
| .scratch/surface-parity/t08/launch_e2e08.sh | same helper (:38); pot sed through panel mode (:68, gate :76); juglet sed through juglet mode (:116, gate :118) | 154 |
| .scratch/surface-parity/t09/launch_e2e09.sh | persists the selector (:25); both generated scripts source it (:65, :129); pot sed through panel mode (:95, gate :98); juglet sed through juglet mode (:152, gate :154); generated-script gates (:174-175) | 183 |

Untouched, as required: the immutable Spartan submit scripts the launchers read
($RUNS/20261109-1426_ecd5bb8_t319-pot*/submit.sbatch, 20261110-0320_41494d0_t320b-juglet/submit.sbatch,
20261120-1106_9e0fe6a_t05-juglet/submit_t05_juglet.sbatch), the T323 axes heredoc and
build_axes323.py, and every summary job (T08 do_report, the t03_jugsum sed, the T09
submit_t09_jugsum.sbatch line inside the juglet generator).

## Compliance

| requirement | met | evidence |
|---|---|---|
| Four tracked launchers migrated | yes | t322 :48; t323 :71 and :93; t08 :68 and :116; t09 :95 and :152 |
| Immutable Spartan submit scripts intact | yes | no submit.sbatch template edited; git status shows the four modified launchers, this ticket and the one untracked helper |
| One reusable transformer, stdlib Python, stdin to stdout | yes | localize_assembly_replay.py (230 lines), imports re and sys only, reads sys.stdin.buffer, writes sys.stdout.buffer |
| Exactly one required mode, panel or juglet | yes | main() at :211 rejects any other argument with usage and exit 2; negative test bad-mode exits 2 with empty stdout |
| Fail closed on unexpected template shape | yes | TemplateError goes to stderr as localize_assembly_replay: MODE: reason with exit 2 and no stdout; 7 negative cases pass (missing bind, pre-existing EXIT trap, double transform, bad mode, empty stdin, no BIND= definition, no PANEL= line) |
| Panel mode covers all T319 pot templates and the T323 legacy t320b Juglet template | yes | all ten t319-potA..J and t320b-juglet transformed and verified; each holds exactly two --bind "$WORK":/panel (PANEL_BIND, :27) |
| Per-job directory via mktemp -d under job TMPDIR (fallback /tmp) before the first invocation | yes | PANEL_PRELUDE (:41-54): mktemp -d with TMPDIR fallback to /tmp, inserted above the first $APT statement |
| Build child created and its path echoed to the Slurm log | yes | SFS_LOCAL_BUILD=$SFS_LOCAL_ROOT/build, mkdir -p, echo "[LOCALIZE] job=... node-local build=..."; a single [LOCALIZE] job/task build-path echo per transformed job (the other [LOCALIZE] mentions are failure messages on stderr) |
| EXIT cleanup for the scratch root | yes | sfs_local_cleanup() removing $SFS_LOCAL_ROOT plus trap sfs_local_cleanup EXIT; trap count is 1 in every output |
| Both Apptainer invocations get a nested bind from the local build child to /panel/build, after the original /panel bind | yes | PANEL_NESTED appended to both markers; transformed potE arm line reads --bind "$MAIN":/workspace --bind "$WORK":/panel --bind "$SFS_LOCAL_BUILD":/panel/build --bind "$OUT":/out ... (output line 130) |
| No other work, logs or data moved | yes | verifier proves equality outside the prelude for all 7 pipelines; guest mkdir -p /panel/build /panel/logs, cmake /opt/sfs-pristine and bash /panel/arm67.sh unchanged |
| Fail closed if two matching binds are missing, an EXIT trap pre-exists, or a nested build override is already defined | yes | check_no_exit_trap plus check_no_local_vars plus exact marker counting; all three negative cases exit 2 with empty stdout |
| Juglet mode: T05 template, PANEL=$RUN/arm/$ARM, psrc, unchanged src362, byte check, two Apptainer calls | yes | juglet mode requires exactly one PANEL= line, one warm-up --bind "$PANEL":/panel, one BIND= definition, one invocation line using $BIND, and at least one host psrc reference |
| Per-task scratch after the PANEL assignment, with build and psrc children | yes | JUGLET_PRELUDE (:56-70): mktemp -d with TMPDIR fallback, SFS_LOCAL_BUILD, SFS_LOCAL_PSRC, one [LOCALIZE] task=... echo, EXIT trap; array tasks therefore never share a build |
| All host "$PANEL"/psrc references redirected to the local psrc | yes | host references rewritten to "$SFS_LOCAL_PSRC" (mkdir, tar, five md5sums, grep) and host psrc count is 0 in every transformed juglet output; tar still extracts the unchanged src362.tar.gz |
| Nested binds for /panel/build and /panel/psrc on both invocations, quoted explicit arguments after $BIND | yes | runtime line: $APT exec --writable-tmpfs $BIND --bind "$SFS_LOCAL_BUILD":/panel/build --bind "$SFS_LOCAL_PSRC":/panel/psrc --bind "$RUN"/out/$ARM:/out --bind "$TREE":/Dataset/SfS_pp "$SIF"; the BIND= string itself is byte-identical |
| Guest paths, logs, shims/hashes, arm logic, data controls, postprocessing, resource and array semantics unchanged | yes | guest cmake /panel/psrc kept; md5sum and grep paths follow the same files; verifier equality outside the prelude for all 7 pipelines |
| Each launcher's sed output piped through the transformer before sbatch | yes | t322 :48; t323 :71 and :93; t08 :68 and :116; t09 :95 and :152 |
| Helper loaded at launch from the origin/main Git object, Git failures captured before Python | yes | sfs_localizer_text() runs git -C /data/gpfs/projects/punim2657/sfs_preprocessing show origin/main:... with a failure branch returning 3; test with a failing git on PATH exits 3 with the message and empty stdout |
| Optional SFS_REPLAY_LOCALIZER absolute-path override | yes | absolute path accepted (byte-identical copy verified with cmp); relative path refused with exit 3 |
| T09 embedded generators work when run directly after generation, helper selection available in both | yes | $RUN/work/t09/sfs_localize.sh (:25-50) sourced at :65 and :129; both generated scripts parse and, run from / with a bogus T09_RUN, reached their axes-directory check with the selector loaded |
| bash -n on launchers and on transformed output before submitting | yes | all four launchers parse; a syntax gate follows each transform; all 7 transformed outputs parse |
| Axes and summary templates unchanged | yes | no edit outside the five files; T323 axes heredoc, T08 report, the jugsum seds and the T09 jugsum line untouched |
| No new tests committed | yes | the only untracked file is the transformer itself; test harnesses live in the Windows temp directory |
| No commit, push, geometry job or Spartan edit | yes | git status shows the four launchers, this ticket and the untracked helper only; no sbatch, no ssh, no git commit or push was run |

## Evidence (worker, focused test)

Transformer, run against the archived exact templates (t18-t319-potA..J.sbatch, t18-t320b.sbatch,
t18-t05.sbatch):

- **Ten T319 pot templates plus t320b** transform to 170 and 122 lines (158 and 110 in); **t05** to
  241 lines (228 in). All pass bash -n; each has exactly two nested build binds, one [LOCALIZE]
  job/task echo (three lines contain the marker: the build-path echo plus two failure messages), one EXIT trap and, for juglet, two nested psrc binds with zero surviving host psrc
  references.
- **Independent verifier** (t18-verify.py; derives the expected output from the input alone and
  imports nothing from the transformer) reports "only sanctioned insertions" for every template:
  the prelude is the only added block and each marker line differs only by the appended nested bind.
- **Representative transformation, potE.** Prelude inserted above the warm-up $APT (former line
  100); the warm-up bind becomes --bind "$MAIN":/workspace --bind "$WORK":/panel --bind
  "$SFS_LOCAL_BUILD":/panel/build; the arm invocation becomes the same plus --bind "$OUT":/out and
  --bind "$TREE":/Dataset/SfS_pp; guest mkdir -p /panel/build /panel/logs, cd /panel/build,
  cmake /opt/sfs-pristine, arm67.sh and the log paths are byte-identical.
- **Representative transformation, t05 juglet.** Prelude after PANEL=$RUN/arm/$ARM; mkdir,
  tar xzf "$RUN"/src362.tar.gz -C "$SFS_LOCAL_PSRC", five md5sum "$SFS_LOCAL_PSRC"/... and the grep
  follow the local psrc; the warm-up bind gains both nested binds; the runtime line gains the same
  two quoted binds immediately after $BIND, before the original out/Dataset binds; the BIND= string
  is unchanged.
- **Launcher pipelines** (each launcher's own sed arguments plus the helper text extracted from the
  committed launchers): t322 pot, t323 pot, t323 legacy juglet, t08 pot, t08 juglet, t09 pot
  (including the E/I resource branch) and t09 juglet. All 7 exit 0, parse, and pass the verifier.
- **Helper identity:** the two functions are byte-identical in all four launchers (889 bytes, md5
  bcfde2f4bb3de5fe3b8423266bd8e5de); the T09 persisted selector is the same three comment lines plus
  that exact body, and sourcing it under the override yields the library's own md5
  (6c58a0d8c6b1d3b19cb527121693c42a).
- **Negative tests:** missing bind, pre-existing EXIT trap, double transform, unknown mode, empty
  stdin, missing BIND= definition and missing PANEL= line all exit 2 with empty stdout; a relative
  override, a failing git and a failing transformer all exit 3 with a message and empty stdout.
- **T09 direct run:** both generated make-scripts parse and, run from / with a nonexistent T09_RUN,
  stop on missing .../out/axes09_own_regen and .../out/axes09_juglet_def3x_regen after loading the
  persisted selector, not on a missing selector.

- **Known nit (not a requirement):** the cleanup trap is installed after `mkdir -p "$SFS_LOCAL_BUILD"`, so a mkdir failure exits 3 leaving the empty mktemp root behind. The root lives under the job's TMPDIR, which Slurm discards with the job; a template-shape failure still exits before any directory is made.



## Lead verification

- verified: twelve frozen Spartan inputs -> ten T319 pot, one t320b Juglet and one T05 Juglet template transformed and passed bash syntax; unsupported input rejected before emitting a batch script.
- verified: Slurm 36086646 COMPLETED 0:0 -> explicit nested /panel mounts with the pinned assembly SIF used node-local XFS.
- verified: Slurm 36087520 COMPLETED 0:0, 00:01:06 -> configure and build ran successfully for T319 and T05 with the real SIF and T05 source tarball. Both used XFS at /jobtmp; neither shared panel contained compiler files; logs persisted and the two scratch roots were removed.
- The smoke verified compilation and cleanup without rerunning geometry or scoring. Two legacy launchers were normalized to LF for execution on Spartan. The workgroup watcher reported a sibling worktree disappearing; the project reflog and resolved Ticket 07 establish that it was independently merged during the worker run. Only the five authorized implementation files and this ticket were staged.
