#!/usr/bin/env python3
"""Move the SfS++ assembly replay build onto node-local storage.

Reads one frozen sbatch template on stdin and writes the transformed script on stdout.
Exactly one mode argument is required:

  panel   T319 pot templates and the T323 legacy t320b Juglet template. Both Apptainer
          invocations bind "$WORK":/panel. A private per-job scratch root is created under
          TMPDIR (fallback /tmp), its build child is echoed to the Slurm log and removed on
          EXIT, and it is bound nested onto /panel/build right after the original /panel bind.
  juglet  The T05-derived template used by Surface Parity T08/T09. PANEL=$RUN/arm/$ARM holds
          psrc and build. Both move into per-task scratch, every host "$PANEL"/psrc reference
          follows them, and the two invocations get nested /panel/build and /panel/psrc binds.

Fail closed: an unexpected shape, a missing marker, a pre-existing EXIT trap or an existing
nested override aborts with exit 2 and writes nothing to stdout. Standard library only.
"""

import re
import sys

PROG = "localize_assembly_replay"
USAGE = (
    "usage: %s {panel|juglet} < template.sbatch > localized.sbatch" % PROG
)

PANEL_BIND = '--bind "$WORK":/panel'
PANEL_NESTED = ' --bind "$SFS_LOCAL_BUILD":/panel/build'

JUGLET_WARM_BIND = '--bind "$PANEL":/panel'
JUGLET_PSRC = '"$PANEL"/psrc'
JUGLET_LOCAL_PSRC = '"$SFS_LOCAL_PSRC"'
JUGLET_NESTED = (
    ' --bind "$SFS_LOCAL_BUILD":/panel/build --bind "$SFS_LOCAL_PSRC":/panel/psrc'
)
JUGLET_PANEL_DEF = re.compile(r"^PANEL=\$RUN/arm/\$ARM[ \t]*\n?$")
JUGLET_BIND_DEF = re.compile(r'^BIND=".*\$PANEL:/panel.*"[ \t]*\n?$')
TRAP_LINE = re.compile(r"^[ \t]*trap[ \t]")
TRAP_SIGNAL = re.compile(r"\b(EXIT|SIGEXIT|0)\b")

PANEL_PRELUDE = """\
# --- Ticket 18: node-local replay build -------------------------------------------
# The assembly build no longer writes into the run tree: this job gets a private
# scratch root under TMPDIR (fallback /tmp) and its build child is nested onto
# /panel/build after the original /panel bind. Shims, includes, logs and results
# keep their original paths.
SFS_LOCAL_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/sfs_replay.XXXXXX") || {
  echo "[LOCALIZE] mktemp -d under ${TMPDIR:-/tmp} failed" >&2; exit 3; }
SFS_LOCAL_BUILD=$SFS_LOCAL_ROOT/build
mkdir -p "$SFS_LOCAL_BUILD" || { echo "[LOCALIZE] cannot create $SFS_LOCAL_BUILD" >&2; exit 3; }
echo "[LOCALIZE] job=${SLURM_JOB_ID:-na} node-local build=$SFS_LOCAL_BUILD"
sfs_local_cleanup() { rm -rf "$SFS_LOCAL_ROOT"; }
trap sfs_local_cleanup EXIT
"""

JUGLET_PRELUDE = """\
# --- Ticket 18: node-local replay build -------------------------------------------
# Each array task gets a private scratch root under TMPDIR (fallback /tmp) holding
# build and psrc children, nested onto /panel/build and /panel/psrc after the
# original /panel bind. The run tree keeps logs, shims, arm work and results.
SFS_LOCAL_ROOT=$(mktemp -d "${TMPDIR:-/tmp}/sfs_juglet.XXXXXX") || {
  echo "[LOCALIZE] mktemp -d under ${TMPDIR:-/tmp} failed" >&2; exit 3; }
SFS_LOCAL_BUILD=$SFS_LOCAL_ROOT/build
SFS_LOCAL_PSRC=$SFS_LOCAL_ROOT/psrc
mkdir -p "$SFS_LOCAL_BUILD" "$SFS_LOCAL_PSRC" || {
  echo "[LOCALIZE] cannot create scratch under $SFS_LOCAL_ROOT" >&2; exit 3; }
echo "[LOCALIZE] task=${SLURM_ARRAY_TASK_ID:-na} node-local build=$SFS_LOCAL_BUILD psrc=$SFS_LOCAL_PSRC"
sfs_local_cleanup() { rm -rf "$SFS_LOCAL_ROOT"; }
trap sfs_local_cleanup EXIT
"""


class TemplateError(Exception):
    """The template does not have the shape this transformer was written for."""


def fail(message):
    raise TemplateError(message)


def count(lines, needle):
    return sum(line.count(needle) for line in lines)


def statement_start(lines, index):
    """First line of the continued command that contains lines[index]."""
    start = index
    while start > 0 and lines[start - 1].rstrip("\n").endswith("\\"):
        start -= 1
    return start


def require_apt(lines, index):
    start = statement_start(lines, index)
    if "$APT" not in "".join(lines[start:index + 1]):
        fail("bind at line %d is not part of an $APT invocation" % (index + 1))
    return start


def check_no_exit_trap(lines):
    for number, line in enumerate(lines, 1):
        if line.lstrip().startswith("#"):
            continue
        if TRAP_LINE.match(line) and TRAP_SIGNAL.search(line):
            fail("an EXIT trap already exists at line %d" % number)


def check_no_local_vars(lines):
    for number, line in enumerate(lines, 1):
        if "SFS_LOCAL_" in line:
            fail("a node-local override is already defined at line %d" % number)


def transform_panel(lines):
    check_no_local_vars(lines)
    hits = [i for i, line in enumerate(lines) if PANEL_BIND in line]
    if len(hits) != 2:
        fail(
            'expected exactly two %s invocations, found %d'
            % (PANEL_BIND, len(hits))
        )
    for index in hits:
        if lines[index].count(PANEL_BIND) != 1:
            fail("line %d carries the /panel bind more than once" % (index + 1))
    for number, line in enumerate(lines, 1):
        if "--bind" in line and "/panel/build" in line:
            fail("a nested /panel/build override already exists at line %d" % number)
    check_no_exit_trap(lines)

    start = require_apt(lines, hits[0])
    for index in hits[1:]:
        require_apt(lines, index)

    prelude = PANEL_PRELUDE.splitlines(keepends=True)
    out = lines[:start] + prelude + lines[start:]
    shift = len(prelude)
    for index in hits:
        line = out[index + shift]
        out[index + shift] = line.replace(PANEL_BIND, PANEL_BIND + PANEL_NESTED, 1)

    if count(out, PANEL_NESTED) != 2:
        fail("internal error: expected two nested /panel/build binds after rewrite")
    return out


def transform_juglet(lines):
    check_no_local_vars(lines)

    panel_def = [i for i, line in enumerate(lines) if JUGLET_PANEL_DEF.match(line)]
    if len(panel_def) != 1:
        fail("expected exactly one PANEL=$RUN/arm/$ARM line, found %d" % len(panel_def))

    warm = [i for i, line in enumerate(lines) if JUGLET_WARM_BIND in line]
    if len(warm) != 1:
        fail(
            'expected exactly one warm-up %s invocation, found %d'
            % (JUGLET_WARM_BIND, len(warm))
        )

    runtime = [i for i, line in enumerate(lines) if "$BIND" in line and "$APT" in line]
    if len(runtime) != 1:
        fail(
            "expected exactly one $APT invocation using $BIND, found %d"
            % len(runtime)
        )

    bind_def = [i for i, line in enumerate(lines) if JUGLET_BIND_DEF.match(line)]
    if len(bind_def) != 1:
        fail("expected exactly one BIND= definition built from $PANEL:/panel, found %d"
             % len(bind_def))

    psrc_refs = [i for i, line in enumerate(lines) if JUGLET_PSRC in line]
    if not psrc_refs:
        fail('no host %s reference to redirect' % JUGLET_PSRC)

    if "--bind" not in lines[warm[0]] or "--bind" not in lines[runtime[0]]:
        fail("the /panel invocations are not Apptainer bind lines")
    for number, line in enumerate(lines, 1):
        if "--bind" in line and ("/panel/build" in line or "/panel/psrc" in line):
            fail("a nested /panel/build or /panel/psrc override already exists at "
                 "line %d" % number)
    check_no_exit_trap(lines)

    prelude = JUGLET_PRELUDE.splitlines(keepends=True)
    out = lines[:panel_def[0] + 1] + prelude + lines[panel_def[0] + 1:]
    shift = len(prelude)

    out = [line.replace(JUGLET_PSRC, JUGLET_LOCAL_PSRC) for line in out]

    warm_line = warm[0] + shift
    out[warm_line] = out[warm_line].replace(
        JUGLET_WARM_BIND, JUGLET_WARM_BIND + JUGLET_NESTED, 1
    )

    runtime_index = runtime[0] + shift
    out[runtime_index], replaced = re.subn(
        r"(\s)\$BIND(\s)", r"\1$BIND" + JUGLET_NESTED + r"\2", out[runtime_index]
    )
    if replaced != 1:
        fail("internal error: could not attach the nested binds to $BIND")

    if count(out, '"$SFS_LOCAL_BUILD":/panel/build') != 2:
        fail("internal error: expected two nested /panel/build binds after rewrite")
    if count(out, '"$SFS_LOCAL_PSRC":/panel/psrc') != 2:
        fail("internal error: expected two nested /panel/psrc binds after rewrite")
    if count(out, JUGLET_PSRC) != 0:
        fail("internal error: host $PANEL/psrc references survived the rewrite")
    return out


def main(argv):
    if len(argv) != 2 or argv[1] not in ("panel", "juglet"):
        sys.stderr.write(USAGE + "\n")
        return 2
    text = sys.stdin.buffer.read().decode("utf-8")
    if not text.strip():
        sys.stderr.write("%s: %s: empty template on stdin\n" % (PROG, argv[1]))
        return 2
    try:
        lines = text.splitlines(keepends=True)
        out = transform_panel(lines) if argv[1] == "panel" else transform_juglet(lines)
    except TemplateError as error:
        sys.stderr.write("%s: %s: %s\n" % (PROG, argv[1], error))
        return 2
    sys.stdout.buffer.write("".join(out).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
