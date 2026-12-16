#!/bin/sh
# manager-plugin SubagentStop hook (since 1.0.10): with the retro switch on, a plugin worker,
# reviewer, researcher or fallback that stops outside a manager run adds its `usage` and `task`
# lines to the session record, `~/.claude/manager-runs/<date>-<repo>-S<id8>.md`, for the
# manager-retro skill. Plain POSIX sh: inputs of another agent type, or with the switch off
# (MANAGER_RETRO on/off, else the flag file manager-plugin/retro in $CLAUDE_CONFIG_DIR or
# ~/.claude, as retro.sh reads it), exit here with no process started; the rest (the manager-run
# marker, the verdict, the write) is session_record.py beside the manager skill's usage.py, run
# with the Python found with find-python.sh (MANAGER_PYTHON, python3, python, py -3; a python3 or
# python under WindowsApps last). It never blocks, prints nothing and fails open (exit 0) on any
# error.

input=$(cat) || exit 0
case "$input" in
  *'"manager-plugin:worker"'* | *'"manager-plugin:reviewer"'* | \
  *'"manager-plugin:researcher"'* | *'"manager-plugin:fallback"'*) ;;
  *) exit 0 ;;
esac
case "${MANAGER_RETRO:-}" in
  [Oo][Nn]) ;;
  [Oo][Ff][Ff]) exit 0 ;;
  *)
    if [ -n "${CLAUDE_CONFIG_DIR:-}" ]; then
      flag=$CLAUDE_CONFIG_DIR/manager-plugin/retro
    elif [ -n "${HOME:-}" ]; then
      flag=$HOME/.claude/manager-plugin/retro
    else
      exit 0
    fi
    [ -e "$flag" ] || exit 0 ;;
esac
# This script's folder: $0 up to its last / or \ (Git Bash on Windows may pass C:\...\x.sh).
here=${0%[/\\]*}
script="$here/../skills/manager/scripts/session_record.py"
[ -f "$script" ] || exit 0
[ -f "$here/find-python.sh" ] || exit 0
# The Python lookup (MANAGER_PYTHON, python3, python, py -3, WindowsApps last), no forks.
. "$here/find-python.sh"
run_py() {
  printf '%s' "$input" | PYTHONDONTWRITEBYTECODE=1 "$mp_exe" $mp_arg "$script" hook \
    >/dev/null 2>&1
}
mp_python run_py
exit 0
