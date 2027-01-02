# Integration

Read on an `Integrate` message, or when step 3 finds the remote branch lacks the Base SHA or git
refuses its checkout.

Message: `Integrate <default-head> into PR #<n>[ by <method>].` (in step 3, `<default-head>` is
the Base SHA). Use that method, else the dispatch's, after fetching `<default>` (by refspec, as
in step 3):
- merge: `git merge <default-head>`; `git push origin <branch>`;
- rebase: `git rebase <default-head>`; `git push --force-with-lease=<branch>:<current-candidate>
  origin <branch>`;
- generated code-map pages: on a conflict take either side; after any integration run
  `<code map> build` and commit it (in a rebase: stage it and continue);
- none allowed, not actually allowed, or a conflict you can't resolve within scope → don't
  improvise; report `BLOCKED` with the reason.

**Ignored files.** Git silently replaces an ignored local file (an `.env`) that the incoming commits
track; `--no-overwrite-ignore` stops only a checkout or a fast-forward. So before any merge or
rebase here (also `--no-commit`), from the repo root:
```
git -c core.quotePath=false diff --no-renames --name-only --diff-filter=A HEAD <default-head> |
  git -c core.quotePath=false check-ignore --stdin |
  while IFS= read -r p; do q=$p
    until [ -e "$q" ] || [ "$q" = "${q%/*}" ]; do q=${q%/*}; done  # a file where a folder comes
    [ ! -e "$q" ] || { [ "$q" != "$p" ] && [ -d "$q" ]; } ||
    [ "$(git hash-object -- "$q" 2>/dev/null)" = "$(git rev-parse "<default-head>:$p")" ] ||
    printf '%s\n' "$q"; done
```
It prints what would be lost. Build output or a cache → go on, name it under Risks; anything else →
leave it, `BLOCKED` with the path; a `fatal:` line → `BLOCKED` too. A path this branch itself
stopped tracking survives a merge (not a rebase) → go on. A refused checkout: the same for each path
git names, but first delete the build output, cache or identical file.

Run targeted tests for what the integration changed, then the full validation once; report Base
SHA = `<default-head>` and the new Candidate SHA (in step 3: continue the phase, then report).
