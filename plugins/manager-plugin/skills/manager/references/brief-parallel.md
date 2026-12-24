# Parallel phase

Read by either brief on a `Parallel: yes` dispatch field: this phase runs beside others,
each in its own clone or worktree, and lands without touching the plan.

**Implementer.**
- Work only in the `Project` path (your own clone or worktree), never in another checkout. Touch
  only the paths the `Rulings` list for this phase; a change needed outside them → `RESULT:
  BLOCKED`, Blocker `paths outside the list: <paths>`.
- Leave the living plan untouched: no status line, no change-log line, no plan record
  (`Plan records` is `none`). Put the phase's plan-row text (its status line as `done (PR #<n>)`
  and any change-log line you would have written) under `Changes` in the report; the
  orchestrator lands it in a plan-only PR after the phase lands. Generated code-map pages still
  ride your PR (step 5's `<code map> build`).
- **Hand-over.** Don't follow the default branch while you work. When the phase's or fix round's
  changes are done, before the final validation, fetch `<default>` once. If your branch lacks its
  head, integrate that head by the dispatch's `Integration method` as `brief-integration.md` says
  (for a rebase, this is the assigned one). Nothing pushed yet: a plain first push; else the
  lease's `<current-candidate>` is the head you last pushed. Run the full validation only on that
  tree and report that head as Base SHA. If the default moves again, hand over as you are. Not on
  an `Integrate` message: it names its head.
- An `Integrate ... by merge` message (any other method: `brief-integration.md` alone): exactly
  one merge commit on top of the reviewed head, nothing after it: `git merge --no-ff --no-commit
  <default-head>`; with a `Code map` command, then run `<code map> build` and stage its pages (a
  conflict only in those pages is resolved that way); a conflict elsewhere → resolve it within
  scope as `brief-integration.md` says; then `git commit` and push. Report `conflicts: none |
  code-map pages only | <files>` under `Changes`, and with a `Code map` command run `<code map>
  check` at the new head and list it under `Validation`. One exception: when the full validation
  on the integrated tree fails, fix it in commits after the merge (in scope, listed under
  `Changes`); they forfeit the clean integration, so the candidate gets a fresh review.

**Reviewer.** The PR leaves the living plan untouched: any plan edit is an out-of-scope blocker,
and a missing `done` status line is neither a blocker nor a note. A change outside the paths the
`Rulings` list for this phase is an out-of-scope blocker.

**Both.**
- A `Lock <resource>: <path>` line in the `Rulings`: run each step that needs it through this
  function, in a script file run in the background, and wait with your brief's end-marker wait.
  One lock at a time; the step's own `timeout` goes inside, so waiting doesn't use it up:
  ```
  locked() { l=$1; shift; n=0
    until (set -C; echo "<phase> <role> $$" > "$l") 2>/dev/null; do n=$((n+1))
      [ "$n" -le 120 ] || { echo "lock held: $l by $(cat "$l" 2>&1)"; return 75; }
      sleep 15; done
    r=0; "$@" || r=$?; rm -f "$l"; return "$r"; }
  echo "pid $$"; locked "<path>" <command> > "<log>" 2>&1 || r=$?; echo "exit $r"
  ```
  Keep `set -C` (the shell makes the file, one caller wins): `mkdir` lets two in on Ubuntu 26.04.
  `lock held` after its 30 minutes: implementer `RESULT: BLOCKED` naming the holder; reviewer
  `not run: lock held by <holder>`. Never remove another agent's lock. Your own script was killed →
  check that it is dead (`kill -0 <pid>` fails), end its step, then remove the lock only with
  `[ "$(cat "<path>")" = "<phase> <role> <pid>" ] && rm "<path>"`, `<pid>` as your
  script printed it. No `Lock` line → your brief's rule for a held resource.
- Before you return, stop every process, browser and container you started, by its id (check
  that it still is yours: ids are reused) or own name, never by program name, and check that it is
  gone.
