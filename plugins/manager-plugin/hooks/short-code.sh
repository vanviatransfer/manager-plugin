#!/bin/sh
# manager-plugin SessionStart (startup, resume, clear, compact, fork) hook: adds one fixed line to
# the main session's context, the short-code rule for code it writes itself (the plugin's agents
# carry it in their own texts). In every session; MANAGER_SHORT_CODE=off turns it off. Reads nothing.

case "${MANAGER_SHORT_CODE:-}" in
  off | OFF | Off | 0 | false | FALSE | False | no | NO | No) exit 0 ;;
esac
printf '%s\n' "manager-plugin: when you write code yourself: the least that does the job; reuse \
what the project has, then the standard library, native features or installed dependencies; no \
feature, option or layer the user didn't ask for. Fewer parts, not denser lines. Never cut \
validation, error handling, data safety, security, accessibility, required tests or a hot path's \
speed to save lines. The user's and the project's own rules win." 2>/dev/null
exit 0
