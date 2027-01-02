# Parallel phase

Read on a `Parallel: yes` field.

**Implementer.**
- Work only in the `Project` path. Touch only the paths the `Rulings` list; a change needed
  elsewhere → `RESULT: BLOCKED`, Blocker `paths outside the list: <paths>`.
- Leave the living plan untouched. Put its plan-row text (the status line as `done (PR #<n>)` and
  any change-log line) under `Changes`.
- **Hand-over.** Don't follow the default branch while you work. With the phase's or fix round's
  changes done, before the final validation, fetch `<default>` once. If your branch lacks its
  head, integrate it by the dispatch's `Integration method` as `brief-integration.md` says
  (for a rebase, this is the assigned one). Nothing pushed yet: a plain first push; else the
  lease's `<current-candidate>` is the head you last pushed. Run the full validation only on that
  tree and report that head as Base SHA. If the default moves again, hand over as you are. Not on
  an `Integrate` message: it names its head.
- An `Integrate ... by merge` message (any other method: `brief-integration.md` alone): exactly
  one merge commit on top of the reviewed head: after `brief-integration.md`'s **Ignored files**
  check, `git merge --no-ff --no-commit <default-head>`; with a `Code map` command, run
  `<code map> build` and stage its pages (which settles a conflict only there); a conflict
  elsewhere → `brief-integration.md`; then `git commit` and push. Report `conflicts: none | code-map
  pages only | <files>` under `Changes`, and list step 5's `<code map> check` under `Validation`.
  One
  exception: when the full validation on the integrated tree fails, fix it in commits after the
  merge (in scope, listed under `Changes`); they forfeit the clean integration.

**Reviewer.** Any edit of the living plan or change outside the paths the `Rulings` list is an
out-of-scope blocker; a missing `done` status line is neither a blocker nor a note.

**Both.**
- Always in the list: generated code-map pages, vault pages and a skill-records row your brief
  requires.
- Temporary files and logs go in a new folder of your own, never loose in `/tmp` or the shared
  scratchpad.
- A `Lock <resource>: <path>` line in the `Rulings`: run each step that needs it through this
  function, each in a background script of its own (reviewer too), output in a file (not `<log>`);
  wait on it with your brief's end-marker wait, marker `"exit [0-9]*"`. One lock at a time; the
  step's `timeout` goes inside.
  `<command>` is one simple command; a step with more (`cd`, `VAR=`) goes into its own script file,
  run as `sh "<file>"`: `set -e`, then one simple command per line. A variable is `VAR=x <command>`
  or `export VAR=x`. In neither: `;`, `&`, `&&`, `||`, `!`, `|` (use a file between), unless quoted
  as data; `$(...)`, backticks, unless in single quotes; commands for another shell in any form
  (string, input, your own script) or for an interpreter (string, input; a script file is fine):
  they go into that file one per line, each through the container or remote tool by itself:
  ```
  locked() { l=$1; shift; n=0
    until (set -C; echo "<phase> <role> $$" > "$l") 2>/dev/null; do n=$((n+1))
      [ "$n" -le 120 ] || { echo "lock held: $l by $(cat "$l" 2>&1)"; return 75; }
      sleep 15; done
    r=0; "$@" || r=$?; rm -f "$l"; return "$r"; }
  echo "pid $$"; locked "<path>" <command> > "<log>" 2>&1 || r=$?; echo "exit $r"
  ```
  Keep `set -C`: `mkdir` lets two in on Ubuntu 26.04.
  `lock held` (30 minutes): implementer `RESULT: BLOCKED` naming the holder; reviewer
  `not run: lock held by <holder>`. Never remove another agent's lock. Your own script was killed →
  check that it is dead (`kill -0 <pid>` fails), end its step, then remove the lock only with
  `[ "$(cat "<path>")" = "<phase> <role> <pid>" ] && rm "<path>"`, `<pid>` as your
  script printed it.
- Before you return, stop every process, browser and container you started, by its id (check
  that it still is yours) or own name, never by program name, and check it is gone.
