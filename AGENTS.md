# AGENTS.md — SfSpp_preprocessing (project)

Follow the workspace root **`../AGENTS.md`** (laptop ↔ GitHub ↔ Spartan) for all shared rules. This file only adds project-specific paths and domain notes.

## How work is done (any agent)

Same for Claude Code, Codex, Antigravity, Cursor or any other agent (user, 2027-01-01). **Open
`C:\PR\AGENTS.md` first** (repo `zeejaytan/pr-workspace`): it holds the twelve hard rules and the
roles, and a tool that reads only from this repository's root down will not load it by itself.

- The agent the user opened is the **lead** and does the whole ticket: acceptance check first, then
  code, check, renders, write-up, commit. It hands no code to another model.
- A **different agent** gives a second opinion on a big spec before building, and reviews finished
  code once before the merge (not for small changes). Who: `C:\PR\docs\agents\workflow.md`.
- A new question goes `to-intent`, `grill-with-docs`, `to-spec`, `to-tickets`, `implement`,
  `code-review`, `to-intent`. Without Claude skills, read `C:\PR\.claude\skills\<name>\SKILL.md` and
  follow it. Steps in detail: the same `workflow.md`.

## Paths

| Role | Value |
|------|--------|
| GitHub fork (`origin`) | `zeejaytan/SfSpp_preprocessing` |
| Upstream | `DominicoRyu/SfSpp_preprocessing` |
| Spartan checkout (`REMOTE_ROOT`) | `/data/gpfs/projects/punim2657/sfs_preprocessing` |
| SSH | `Host spartan`, user `zhuojiat` |
| Remote helpers | `scripts/remote/pull_and_sbatch.sh`, `job_status.sh`, `fetch_artifacts.sh` |
| Canonical own-surface corpus | [sfs_axes/own_surfaces.json](sfs_axes/own_surfaces.json) (`20261125-1340_a50f8cc_t09-own-surfaces`: 148 `Pot A..J` + 9 `Juglet_def3x`, 314 walls / 0 dup XYZ) |

This is the **preprocessing** stage (axis extraction, breaklines, NURBS surfaces) feeding the SFS++ **assembly** repo (`zeejaytan/structure-from-sherds-pp`, at Spartan path `sfs_main/sfspreproc-docker` — misleading name, see that repo's AGENTS.md).

## Corpus caveats — read before scoring

The rules below are short; the measurements, tickets and reasons are in
[docs/notes/agents-detail.md](docs/notes/agents-detail.md), "Corpus caveats". Read it before
quoting a score on any piece named here.

- **Pot C 01 and Pot J 01:** a scan gap in the interior surface reads as a broken edge the sherd
  does not have, so their interior (Bl0) edgeline scores measure the input, not the method.
  Exterior (Bl1) lines stay usable. The C 01 gap does not move the seat: keep Pot C 01 in
  reassembly results (ticket 300).
- **Pot J 09:** never score against the authors' breaklines; both edgelines are out of the bar
  tally (ticket 289). **Pot C 03 Bl1:** out too; the authors' line is not a break edge (ticket
  295). Corpus tally: 283 of 291.
- **Pot D 18 and 29:** their released axis files are defective, so a miss there says nothing
  about our method. Do not "fix" the corpus (ticket 301).
- **Pot D 25 and 26:** the two released meshes represent the same sherd. D25 fits its
  assigned neighbours. D26 overlaps two of its assigned neighbours. Flag the repeat and
  report the full input denominator alongside any distinct-sherd count (SfS++ S5).
- **C, E, F, G, H, I:** the supplied positions put solid clay inside neighbouring
  pieces. Examples include C02/C03, E13/E28, F01/F04, G03/G06, H01/H05 and I01/I06.
  S5 found 119 affected pairs in one 100-scan selection. Keep the published
  positions and scoring denominators. Check physical fit separately. See the
  paired sections and the limits of this test in the notes.
- **The assembler reads only Breakline_0, the interior line,** so a wrong Bl1 cannot change a
  seating result.
- **A wrong reference is rare, not a licence:** 265 edgelines sit within 2 mm of the authors'
  lines.
- **Five scored pieces are outside the paper's set** (F 07, I 28, I 29, I 30, J 12): never beside
  its numbers. Pot C 07 has a mesh only and was never processed.
- **Pots A and B ship full-resolution meshes, C-J decimated ones:** a mesh-side measurement is not
  comparable across the two groups; a cloud-side one is.
- **The Juglet clouds were vertex dumps until 2026-10-31:** a Juglet number from before then that
  reads the cloud layout was measured on the dumps. A rebuild is a corpus change, never a silent
  refresh.
- **The Juglet's reference is `Dataset/Juglet_GT/`,** not `Dataset/Axes/Juglet` (our own
  output). The Juglet is 33 mm across and 60 mm tall; 8 of its 18 graph pairs do not touch; 9 of 9
  axes is not attainable (ticket 322).

## Repo history note (2026-07-19 migration)

The migration merged two unrelated histories; about 1 GB of Pot A data sits in history, so cloning
is slow. Detail: [docs/notes/agents-detail.md](docs/notes/agents-detail.md).

## Spartan-side data (skip-worktree)

On the Spartan checkout, **165 tracked data files** (`Segments/*.xyz`, `SegmentsRawPts/*`, `Temp/Data/Pot_A/*`, ~817MB) hold locally regenerated pipeline outputs that differ from the committed versions and are deliberately **not** committed. They are flagged with `git update-index --skip-worktree` on Spartan so the tree reads clean.

- If a future pull touches those paths, git will error — resolve by un-flagging (`git update-index --no-skip-worktree <file>`), stashing the data aside, pulling, and deciding which version wins. Do not blind-checkout over them: they may be the live inputs of the current assembly runs.
- List the flagged files with: `git ls-files -v | grep ^S`

Heavy untracked data (datasets, `.sif` containers, logs, `axis_output/`) stays on Spartan; `artifacts/` is the local rsync landing zone, **not a store**. Where every other kind of output goes, and how long each one lives, is `../docs/agents/workspace-hygiene.md`, "Where each kind of output goes"; check this folder with `python ../scripts/check_artifacts.py .` (exit 0 = still a landing zone).

## Runs, worktrees and the attic

Canonical checkout `/data/gpfs/projects/punim2657/sfs_preprocessing`: fetch only, no worktrees.
Runs go under `/data/gpfs/projects/punim2657/SfSpp/runs/<YYYYMMDD-HHMM>_<git7>_<tag>/` with the
append-only `index.tsv`; removed trees under `SfSpp/attic/`. Open and close tickets with
`C:/PR/scripts/ticket_start.sh` / `ticket_close.sh`; never `git worktree add <path> <commit>`.
A build unpacks the pushed commit on node-local disk with `run_from_commit.sh`; inputs are staged
by symlink with `scripts/stage_piece.sh`, never copied. The mesh stage is not deterministic, so
compare a change against that piece's own run-to-run spread, not zero (ticket 291). Tidying
follows `../docs/agents/workspace-hygiene.md`. Detail:
[docs/notes/agents-detail.md](docs/notes/agents-detail.md).

## Agent skills

Configured here so this repo works when opened on its own, not only from the `C:\PR`
umbrella. The full text of each convention lives at the workspace root; these are the
parts an agent needs before it can act.

- **Issue tracker — local markdown.** One feature per directory: the spec at
  `.scratch/<feature>/spec.md`, tickets one per file at
  `.scratch/<feature>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order.
  Every ticket carries an **`Answers:`** line naming the question in `intent/` it exists
  to settle — `E1` for this project, `U`-numbers for the workspace, or `none` for
  routine work. Conventions and the ticket template: `../docs/agents/issue-tracker.md`.
- **Triage labels.** `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`,
  `wontfix`, recorded as a `Status:` line near the top of the ticket. Details:
  `../docs/agents/triage-labels.md`.
- **Domain docs — single-context.** Three different things, kept apart: **this file** is
  how to work here and the traps; **`CONTEXT.md`** at the repo root is the glossary, and
  `/domain-modeling` creates it lazily when the first term is actually resolved — do not
  create it empty; **`../docs/glossary.md`** is the cross-project measurement vocabulary
  (`part_acc`, chamfer distance, best-of-N) and outranks any local redefinition. ADRs go
  under `docs/adr/`. Details: `../docs/agents/domain.md`.
- **Intent.** [`intent/`](intent/) holds what we are trying to establish and what would
  settle it -- prefix **`E`**, permanent, numbers never reused. `/to-intent` opens a
  question or writes a finished ticket's result back into one. Check the loop is wired
  with `python ../scripts/check_intent_links.py`.

**Do not run `/setup-matt-pocock-skills` in this repo.** It would replace the above with
its own defaults, and its ticket template has no `Answers:` line -- tickets would stop
being connected to the question they exist to answer, silently.

Typical loop:

```bash
git push origin HEAD
./scripts/remote/pull_and_sbatch.sh generate_complete_dataset_v2.sbatch
./scripts/remote/job_status.sh
./scripts/remote/fetch_artifacts.sh logs ./artifacts/
```
