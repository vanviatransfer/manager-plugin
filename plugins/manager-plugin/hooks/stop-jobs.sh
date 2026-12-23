#!/bin/sh
# manager-plugin SubagentStop hook: holds a plugin agent (implementer, worker, reviewer,
# researcher, fallback) back once when it stops while its own background shell job still runs:
# such a job is killed when a foreground agent stops (measured on Claude Code 2.1.334, about
# 0.4 s after the stop), so its result reaches no one. The input's `background_tasks` lists the
# whole session's jobs (`"type":"shell","status":"running"`); stop_jobs.py keeps those whose start
# is in the agent's own transcript (`agent_transcript_path`), and with `stop_hook_active` false it
# prints `{"decision":"block","reason":...}`: wait for the job and report its
# result first. Before 2.1.353 the block came after a SubagentHandback report was delivered; since
# then the report is held and the agent hands back again (8 of 8 observed on 2.1.353).
# With `stop_hook_active` true it allows the stop; a `subagent` entry never counts. Plain POSIX
# sh: inputs without a plugin agent, a shell task and a running one exit here with no process
# started; the logic is stop_jobs.py beside the manager skill's usage.py, run with the Python
# found with find-python.sh, no forks (MANAGER_PYTHON, python3, python, py -3; a python3 or python
# under WindowsApps last). It writes nothing and fails open (exit 0, no output) on any error.

input=$(cat) || exit 0
case "$input" in
  *'"stop_hook_active":true'* | *'"stop_hook_active": true'*) exit 0 ;;
esac
case "$input" in
  *'"manager-plugin:'*) ;;
  *) exit 0 ;;
esac
case "$input" in
  *'"shell"'*) ;;
  *) exit 0 ;;
esac
case "$input" in
  *'"running"'*) ;;
  *) exit 0 ;;
esac
# This script's folder: $0 up to its last / or \ (Git Bash on Windows may pass C:\...\x.sh).
here=${0%[/\\]*}
script="$here/../skills/manager/scripts/stop_jobs.py"
[ -f "$script" ] || exit 0
[ -f "$here/find-python.sh" ] || exit 0
# The Python lookup (MANAGER_PYTHON, python3, python, py -3, WindowsApps last), no forks.
. "$here/find-python.sh"
run_py() {
  out=$(printf '%s' "$input" | PYTHONDONTWRITEBYTECODE=1 "$mp_exe" $mp_arg "$script" \
    2>/dev/null)
  status=$?
  case "$status:$out" in
    0:'{"decision"'*) printf '%s\n' "$out" ;;
  esac
  return $status
}
mp_python run_py
exit 0
