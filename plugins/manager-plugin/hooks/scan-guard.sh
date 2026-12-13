#!/bin/sh
# manager-plugin PreToolUse hook for Bash, PowerShell, Glob and Grep: refuses a recursive scan of a
# filesystem root, a drive root or the home folder (`find /`, `ls -R C:\`, `rg x ~`, `Get-ChildItem
# C:\ -Recurse`, `cmd /c dir /s C:\`, also wrapped in `bash -c`, `eval`, `powershell -Command` or
# `-EncodedCommand`, chains and substitutions; with no path when the cwd is such a root; Glob or
# Grep there): exit 2, one `manager-plugin:` line on stderr naming the runnable code-map and
# skilltrain commands and a search limited to the repository. Such a scan can run for hours and
# exhaust memory. PreToolUse fires inside subagents too. It has no off switch (`"search_nudge":
# false` turns off the nudge, not this). For an allowed recursive scan in Bash not under `timeout`
# it prints, once per session, a non-blocking hint to prefix `timeout 120`. Plain POSIX sh; the
# logic is scan_guard.py beside the code-map script, run only when the input names Glob, Grep, a
# scan command or a PowerShell -EncodedCommand. It finds Python with find-python.sh, no forks
# (MANAGER_PYTHON, python3, python, py -3; a python3 or python under WindowsApps last) and passes it
# and the plugin folder, as the search nudge's wrapper does. Without Python, or when its Python
# fails with a status other than not found, a small fallback: refuse a `find` whose first path is
# exactly a root spelling, with a message naming the repository-limited search only. Any other
# error: exit 0 (fail open).
# For the read-only reviewer and researcher agents (input `agent_type` manager-plugin:reviewer or
# manager-plugin:researcher) it also refuses git and gh commands that change the session's shared
# checkout, its refs or a pull request (scan_guard.py's `readonly`); Python runs for those only
# when such an input names git or gh and holds a change word or an expansion character, or holds
# an expansion and a change word (a plain read such as `git status` starts no Python). When
# Python can't run a guard hook's check (find-python.sh leaves a marker under CLAUDE_PLUGIN_DATA),
# the main session's next call here (no `agent_type`) prints one systemMessage saying so, removes
# the marker and leaves `python-owed-shown` (no new marker until a guard's Python runs again); it
# never blocks for it.

input=$(cat) || exit 0
mp_guard=1  # find-python.sh: a check that can't run leaves the marker
owed=
case "$input" in
  *'"agent_type"'*) ;;
  *) if [ -n "${CLAUDE_PLUGIN_DATA:-}" ] && [ -f "$CLAUDE_PLUGIN_DATA/python-owed" ]; then
       owed='{"systemMessage":"manager-plugin: some hook checks ran unchecked: no working Python was found for them (scan guard, read-only git guard, commit check, polling hint). Install Python 3 or put it on PATH."}'
     fi ;;
esac
paid() {  # $1 exit status, $2 this call's JSON output: the owed notice merged in, once
  if [ -n "$owed" ] && [ "$1" = 0 ]; then
    case "${2:-}" in
      '{'*) printf '%s,%s\n' "${owed%\}}" "${2#\{}" ;;
      *) printf '%s\n' "$owed" ;;
    esac
    owed=
    { : > "$CLAUDE_PLUGIN_DATA/python-owed-shown"; } 2>/dev/null
    rm -f "$CLAUDE_PLUGIN_DATA/python-owed" 2>/dev/null
  elif [ -n "${2:-}" ]; then
    printf '%s\n' "$2"
  fi
}
trap 'paid $?' EXIT
command -v grep >/dev/null 2>&1 || exit 0
words='(find|ls|du|tree|e?grep|fgrep|rg|ag|ack|fd|fdfind|where|get-childitem|gci|dir|forfiles)'
# Also a PowerShell -EncodedCommand (-e, -ec, -enc...): its base64 script names no scan word.
enc='[[:space:]]-e[a-z]*[[:space:]]+[\\"'"'"']*[A-Za-z0-9+/]{16}'
# A word git or gh would take as a change (scan_guard.py's readonly): a read-only agent's git or
# gh command with no expansion character and none of these starts no Python; a command whose
# name is an expansion (`$G reset`) needs one (readonly_marked). `alias`: `-c alias.*` runs any.
changes='checkout|switch|reset|rebase|merge|pull|stash|restore|clean|commit|push|cherry-pick'
changes="$changes|revert|am|apply|tag|update-ref|add|rm|mv|read-tree|symbolic-ref|config|fetch"
changes="$changes|update-index|checkout-index|bisect|sparse-checkout|submodule|remote|notes|alias"
changes="(^|[^A-Za-z0-9_.-]|\\\\[nt])($changes|branch|worktree|pr|issue|release|api)([^A-Za-z0-9_-]|\$)"
if ! printf '%s' "$input" |
  grep -Eiq '"(Grep|Glob)"|(^|[^A-Za-z0-9_.-]|\\[nt])'"$words"'([^A-Za-z0-9_-]|$)|'"$enc"; then
  case "$input" in
    *'"manager-plugin:reviewer"'* | *'"manager-plugin:researcher"'*)
      if printf '%s' "$input" | grep -q '[$`%@]'; then
        printf '%s' "$input" |
          grep -Eiq '(^|[^A-Za-z0-9_.-]|\\[nt])(git|gh)([^A-Za-z0-9_-]|$)' ||
          printf '%s' "$input" | grep -Eiq "$changes" || exit 0
      else
        printf '%s' "$input" |
          grep -Eiq '(^|[^A-Za-z0-9_.-]|\\[nt])(git|gh)([^A-Za-z0-9_-]|$)' &&
          printf '%s' "$input" | grep -Eiq "$changes" || exit 0
      fi ;;
    *) exit 0 ;;
  esac
fi
# This script's folder: $0 up to its last / or \ (Git Bash on Windows may pass C:\...\x.sh).
here=${0%[/\\]*}
script="$here/../skills/code-map/scripts/scan_guard.py"
root=${CLAUDE_PLUGIN_ROOT:-}
case "$root:$0" in
  :/* | :[A-Za-z]:[/\\]* | :\\\\*) root="$here/.." ;;
esac
run_py() {
  out=$(printf '%s' "$input" | CODEMAP_NUDGE_PYTHON="$mp_name" CODEMAP_NUDGE_ROOT="$root" \
    PYTHONDONTWRITEBYTECODE=1 "$mp_exe" $mp_arg "$script" 2>/dev/null)
  status=$?
  case "$status:$out" in
    0:'{"hookSpecificOutput"'*) paid 0 "$out" ;;
    2:manager-plugin:*) printf '%s\n' "$out" >&2; exit 2 ;;
  esac
  return $status
}
if [ -f "$script" ] && [ -f "$here/find-python.sh" ]; then
  # The Python lookup (MANAGER_PYTHON, python3, python, py -3, WindowsApps last), no forks.
  . "$here/find-python.sh"
  mp_python run_py fallback
fi
# No Python (or it failed): refuse only `find [-H|-L|-P]... [--] <root>` at the start of a
# command (or after ; & | ( ` or a newline) in a Bash call's "command" value, taken from the raw
# JSON input (a JSON string escapes a backslash as \\ and a quote as \"); a PowerShell call or any
# other field is never matched.
printf '%s' "$input" | grep -Eq '"tool_name"[[:space:]]*:[[:space:]]*"Bash"' || exit 0
cmd=$(printf '%s' "$input" |
  grep -Eo '"command"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"' 2>/dev/null) || exit 0
cmd=${cmd#\"command\"}
[ -n "$cmd" ] || exit 0
pre='(^[[:space:]]*:[[:space:]]*"|[;&|(`]|\\n)[[:space:]]*find( +-[HLP])*( +--)? +(\\"|'"'"')?'
root_re='(/|/[A-Za-z]|/cygdrive/[A-Za-z]|/mnt/[A-Za-z]|[A-Za-z]:|~|\$HOME|\$\{HOME\}|/home|/Users|/root|[A-Za-z]:(/|(\\\\)+)Users)'
post='(/|(\\\\)+)?(\\"|'"'"')?([ ;|&)"]|$)'
printf '%s' "$cmd" | grep -Eq "$pre$root_re$post" || exit 0
printf '%s %s %s\n' \
  'manager-plugin: scan refused: a find over a filesystem root, drive root or home folder can run' \
  'for hours and exhaust memory; search only the repository instead: `rg <term> <repo path>` or' \
  '`find <repo path> -name <x>` (`timeout 120` in front of a long one).' >&2
exit 2
