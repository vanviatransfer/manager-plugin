#!/bin/sh
# manager-plugin PreToolUse hook for Bash, PowerShell, Glob and Grep (since 1.0.5 the one entry for
# them, where four hooks each started their own sh and Python): one sh, one Python lookup, at most
# one Python process (tool_checks.py) for the checks below, in this order:
#   commit  Bash: before a `git commit`, in a repository whose .codemap.json has "commit_check":
#           true, blocks the commit while the code map is stale or its rebuilt pages are not
#           staged (codemap.py claude-hook). Off unless a repository opts in.
#   nudge   Bash, Grep, Glob: "map first" and "skills first", each blocks the first broad search
#           of a session once (search_nudge.py; see the code-map skill's search-nudge.md).
#   scan    all four: refuses a recursive scan of a filesystem root, a drive root or the home
#           folder (also wrapped in `bash -c`, `eval`, `powershell -Command`, -EncodedCommand,
#           chains and substitutions; Glob or Grep there), and for the read-only reviewer and
#           researcher agents git and gh commands that change the shared checkout, its refs or a
#           pull request (scan_guard.py). It has no off switch. For an allowed recursive scan in
#           Bash not under `timeout` it adds, once per session, a hint to prefix `timeout 120`.
#   poll    Bash, PowerShell: blocks once per agent a command that waits by polling (poll_hint.py
#           beside the manager skill's usage.py); MANAGER_POLL_HINT=off (also 0, false, no) turns
#           it off.
# A block is exit 2 with the first blocking check's one line on stderr (later checks don't run);
# otherwise exit 0, with the scan guard's hint as JSON on stdout. Each check keeps the fast path
# its own hook had: Python starts only when the input could concern it (commit: the word commit;
# nudge: Grep, Glob or a search command; scan: Glob, Grep, a scan command, a PowerShell
# -EncodedCommand, or a read-only agent's git or gh command with a change word or an expansion;
# poll: a sleep and a loop keyword). Python is found with find-python.sh, no forks (MANAGER_PYTHON,
# python3, python, py -3; a python3 or python under WindowsApps last); it gets that Python and the
# plugin folder (CLAUDE_PLUGIN_ROOT, else this script's own when its path is absolute) so messages
# name runnable commands. Fails open (exit 0) when there is no Python or on any error, with one
# exception: when the scan check can't run (no Python, or its Python fails), a small sh fallback
# refuses a Bash `find` whose first path is exactly a root spelling, naming the repository-limited
# search only. When Python can't run a guard check (commit, scan, poll), find-python.sh or
# tool_checks.py leaves a marker under CLAUDE_PLUGIN_DATA; the main session's next call here (no
# `agent_type`) that blocks nothing prints one systemMessage saying so, removes the marker and
# leaves `python-owed-shown` (no new marker until a guard's Python runs again). A check, or the
# whole Python part, that takes over 2 s appends one line (UTC time, check, ms, tool) to
# $CLAUDE_PLUGIN_DATA/hook-timing.log (its last 200 lines kept) as soon as it returns, and a
# watchdog at 25 s writes one `<check> still running` line, to attribute a hook timeout; the
# time of this sh, the Python lookup and the interpreter's start is not in it.
# Sourced by a thin wrapper with an old hook's name (codemap-commit-check.sh,
# codemap-search-nudge.sh, scan-guard.sh, poll-hint.sh, kept for the tests), it runs that check
# only, for any tool. Plain POSIX sh; it writes nothing but the markers named here and the
# checks' own once-per-session records.

input=$(cat) || exit 0
# This script's folder: $0 up to its last / or \ (Git Bash on Windows may pass C:\...\x.sh).
here=${0%[/\\]*}
code="$here/../skills/code-map/scripts"
only=
case ${0##*[/\\]} in
  codemap-commit-check.sh) only=commit ;;
  codemap-search-nudge.sh) only=nudge ;;
  scan-guard.sh) only=scan ;;
  poll-hint.sh) only=poll ;;
esac
want() { [ -z "$only" ] || [ "$only" = "$1" ]; }
have_grep=
if command -v grep >/dev/null 2>&1; then have_grep=1; fi
checks=
scan=
scan_fb=
owed=

# 1. commit
if want commit; then
  case "$only:$input" in
    commit:*commit* | *'"Bash"'*commit* | *commit*'"Bash"'*)
      if [ -f "$code/codemap.py" ]; then checks="$checks commit"; fi ;;
  esac
fi

# 2. nudge (without grep, Python decides)
if want nudge; then
  words='(e?grep|fgrep|rg|ag|ack|find|codemap\.py)'
  if [ -z "$have_grep" ] || printf '%s' "$input" |
    grep -Eq '"(Grep|Glob)"|(^|[^A-Za-z0-9_.-]|\\[nt])'"$words"'([^A-Za-z0-9_-]|$)'
  then
    if [ -f "$code/search_nudge.py" ]; then checks="$checks nudge"; fi
  fi
fi

# 3. scan (without grep, not run)
if want scan; then
  case "$input" in
    *'"agent_type"'*) ;;
    *) if [ -n "${CLAUDE_PLUGIN_DATA:-}" ] && [ -f "$CLAUDE_PLUGIN_DATA/python-owed" ]; then
         owed='{"systemMessage":"manager-plugin: some hook checks were skipped: no working Python ran them (scan guard, read-only git guard, commit check, polling hint). Install Python 3 or put it on PATH."}'
       fi ;;
  esac
  words='(find|ls|du|tree|e?grep|fgrep|rg|ag|ack|fd|fdfind|where|get-childitem|gci|dir|forfiles)'
  # Also a PowerShell -EncodedCommand (-e, -ec, -enc...): its base64 script names no scan word.
  enc='[[:space:]]-e[a-z]*[[:space:]]+[\\"'"'"']*[A-Za-z0-9+/]{16}'
  # A word git or gh would take as a change (scan_guard.py's readonly): a read-only agent's git or
  # gh command with no expansion character and none of these starts no Python; a command whose
  # name is an expansion (`$G reset`) needs one (readonly_marked). `alias`: `-c alias.*` runs any.
  changes='checkout|switch|reset|rebase|merge|pull|stash|restore|clean|commit|push|cherry-pick'
  changes="$changes|revert|am|apply|tag|update-ref|add|rm|mv|read-tree|symbolic-ref|config|fetch"
  changes="$changes|update-index|checkout-index|bisect|sparse-checkout|submodule|remote|notes|alias"
  changes="(^|[^A-Za-z0-9_.-]|[\\\\][nt])($changes|branch|worktree|pr|issue|release|api)([^A-Za-z0-9_-]|\$)"
  gits='(^|[^A-Za-z0-9_.-]|[\\][nt])(git|gh)([^A-Za-z0-9_-]|$)'
  if [ -z "$have_grep" ]; then
    :
  elif printf '%s' "$input" |
    grep -Eiq '"(Grep|Glob)"|(^|[^A-Za-z0-9_.-]|[\\][nt])'"$words"'([^A-Za-z0-9_-]|$)|'"$enc"
  then
    scan=1
  else
    case "$input" in
      *'"manager-plugin:reviewer"'* | *'"manager-plugin:researcher"'*)
        if printf '%s' "$input" | grep -q '[$`%@]'; then
          if printf '%s' "$input" | grep -Eiq "$gits" ||
            printf '%s' "$input" | grep -Eiq "$changes"; then scan=1; fi
        elif printf '%s' "$input" | grep -Eiq "$gits" &&
          printf '%s' "$input" | grep -Eiq "$changes"; then scan=1
        fi ;;
    esac
  fi
  if [ -n "$scan" ]; then
    if [ -f "$code/scan_guard.py" ]; then checks="$checks scan"; else scan_fb=1; fi
  fi
fi

# 4. poll (without grep, not run)
if want poll && [ -n "$have_grep" ]; then
  case "${MANAGER_POLL_HINT:-}" in
    off | OFF | Off | 0 | false | FALSE | False | no | NO | No) ;;
    *) case "$input" in
         *[Ss][Ll][Ee][Ee][Pp]*)
           case "$input" in
             *[Uu][Nn][Tt][Ii][Ll]* | *[Ww][Hh][Ii][Ll][Ee]* | *[Dd][Oo]*)
               if [ -f "$here/../skills/manager/scripts/poll_hint.py" ]; then
                 checks="$checks poll"
               fi ;;
           esac ;;
       esac ;;
  esac
fi

paid() {  # $1 this call's JSON output: printed with the owed notice merged in, once
  if [ -n "$owed" ]; then
    case "${1:-}" in
      '{'*) printf '%s,%s\n' "${owed%\}}" "${1#\{}" ;;
      *) printf '%s\n' "$owed" ;;
    esac
    owed=
    { : > "$CLAUDE_PLUGIN_DATA/python-owed-shown"; } 2>/dev/null
    rm -f "$CLAUDE_PLUGIN_DATA/python-owed" 2>/dev/null
  elif [ -n "${1:-}" ]; then
    printf '%s\n' "$1"
  fi
}

# No Python for the scan check (or it failed): refuse only `find [-H|-L|-P]... [--] <root>` at the
# start of a command (or after ; & | ( ` or a newline) in a Bash call's "command" value, taken from
# the raw JSON input (a JSON string escapes a backslash as \\ and a quote as \"); a PowerShell call
# or any other field is never matched.
scan_fallback() {
  printf '%s' "$input" | grep -Eq '"tool_name"[[:space:]]*:[[:space:]]*"Bash"' || return 0
  cmd=$(printf '%s' "$input" |
    grep -Eo '"command"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"' 2>/dev/null) || return 0
  cmd=${cmd#\"command\"}
  [ -n "$cmd" ] || return 0
  pre='(^[[:space:]]*:[[:space:]]*"|[;&|(`]|\\n)[[:space:]]*find( +-[HLP])*( +--)? +(\\"|'"'"')?'
  root_re='(/|/[A-Za-z]|/cygdrive/[A-Za-z]|/mnt/[A-Za-z]|[A-Za-z]:|~|\$HOME|\$\{HOME\}|/home|/Users|/root|[A-Za-z]:(/|(\\\\)+)Users)'
  post='(/|(\\\\)+)?(\\"|'"'"')?([ ;|&)"]|$)'
  printf '%s' "$cmd" | grep -Eq "$pre$root_re$post" || return 0
  printf '%s %s %s\n' \
    'manager-plugin: scan refused: a find over a filesystem root, drive root or home folder can run' \
    'for hours and exhaust memory; search only the repository instead: `rg <term> <repo path>` or' \
    '`find <repo path> -name <x>` (`timeout 120` in front of a long one).' >&2
  exit 2
}

finish() {  # $1 the checks' JSON output: the fallback when owed, the notices, exit 0
  if [ -n "$scan_fb" ]; then scan_fallback; fi
  paid "${1:-}"
  exit 0
}

[ -n "$checks" ] || finish ""
if [ ! -f "$here/tool_checks.py" ] || [ ! -f "$here/find-python.sh" ]; then
  if [ -n "$scan" ]; then scan_fb=1; fi
  finish ""
fi
root=${CLAUDE_PLUGIN_ROOT:-}
case "$root:$0" in
  :/* | :[A-Za-z]:[/\\]* | :\\\\*) root="$here/.." ;;
esac
any=
[ -z "$only" ] || any=--any-tool
mp_guard=  # find-python.sh: a guard check that can't run leaves the marker
case "$checks " in
  *' commit '* | *' scan '* | *' poll '*) mp_guard=1 ;;
esac
run_py() {
  out=$(printf '%s' "$input" | CODEMAP_NUDGE_PYTHON="$mp_name" CODEMAP_NUDGE_ROOT="$root" \
    PYTHONDONTWRITEBYTECODE=1 "$mp_exe" $mp_arg "$here/tool_checks.py" $any $checks 2>/dev/null)
  status=$?
  case "$status:$out" in
    # Only JSON goes to stdout: an interpreter or shim that exits 0 with other text passes nothing.
    0:'{'* | 0:) mp_paid; finish "$out" ;;
    0:*) mp_paid; finish "" ;;
    3:*) scan_fb=1; finish "$out" ;;
    2:manager-plugin:* | 2:codemap:*) printf '%s\n' "$out" >&2; exit 2 ;;
  esac
  return $status
}
# The Python lookup (MANAGER_PYTHON, python3, python, py -3, WindowsApps last), no forks.
. "$here/find-python.sh"
mp_python run_py fallback
if [ -n "$scan" ]; then scan_fb=1; fi
finish ""
