#!/bin/sh
# manager-plugin SessionStart hook: when the code-map rules block in AGENTS.md or CLAUDE.md at the
# top of the session's repository is older than this plugin's template (its begin marker carries a
# lower version, or none and the block's text differs from the template), print one line of JSON on
# stdout whose hookSpecificOutput.additionalContext Claude Code adds to the session's context. The
# hook is async (hooks.json), so the note can arrive after the first turns; an async hook's plain
# stdout is dropped, the JSON form is delivered. The note is an offer: unless a manager run is
# starting or under way (its setup PR updates the block), the session asks the user once whether
# to run the named `codemap.py rules-hint` command and commit the change, and runs it only on a
# yes. Where that command would refuse, the note doesn't offer it: for a symlink or a folder it
# names `rules-hint --check`, which says what to edit by hand; for broken block markers or a file
# that is not UTF-8 it says what to repair first. Silent
# everywhere else (no repository, no block, a current block, an unversioned block with the
# template's text). Plain POSIX sh; it finds Python with find-python.sh, no forks (MANAGER_PYTHON,
# python3, python, py -3; a python3 or python under WindowsApps last), reads those two files only
# (and git's index for one that may be a link checked out as a text file), writes nothing
# and fails open (exit 0, no output) on any error.

input=$(cat) || exit 0
# This script's folder: $0 up to its last / or \ (Git Bash on Windows may pass C:\...\x.sh).
here=${0%[/\\]*}
script="$here/../skills/code-map/scripts/codemap.py"
[ -f "$script" ] || exit 0
[ -f "$here/find-python.sh" ] || exit 0
# The Python lookup (MANAGER_PYTHON, python3, python, py -3, WindowsApps last), no forks.
. "$here/find-python.sh"
run_py() {
  out=$(printf '%s' "$input" | PYTHONDONTWRITEBYTECODE=1 "$mp_exe" $mp_arg "$script" \
    session-hook --python "$mp_name" 2>/dev/null) || return
  case "$out" in
    '{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"manager-plugin:'*)
      printf '%s\n' "$out" ;;
  esac
}
mp_python run_py
exit 0
