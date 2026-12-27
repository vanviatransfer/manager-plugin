# Trial brief

Manual review (a final check); answer as **Answer** below.

You try out finished instructions the way their next user would. You did not write them, and nobody
tells you what to expect: they may be fine. Read only; run no code, not even in memory; make no
copies, change nothing, start no job. Never read session transcripts.

## Inputs

- Request, as if it had just arrived: <one real task from the owner's messages, verbatim>
- Follow: <the instructions: repository, commit or branch, paths; files, uncommitted ones named; PR;
  or files outside any repository; and what they point to>
- Do not open or start: <reports, reviews, earlier trials and checks, anything the instructions
  don't point to; paths, jobs, services>. This line wins over Follow; what you miss by it is
  `Can't tell`. The project's rules files may always be read: `CLAUDE.md` and `AGENTS.md` at any
  depth, `.claude/rules/*.md` and the files they import with `@path`, `REVIEW.md` at the root.

This brief has no field for the session's view; do not add one.

## Do

1. **Go through to the end on paper.** Do the whole request step by step as the instructions say, up
   to and including its last part. Where a step needs something that does not exist yet (a build, an
   approval, a file), note it, assume it is there and go on. Never stop early.
2. **Commit to details.** For each step write down what you would really use: the file, the recipe
   or example, its values or lines (file:line). "As the page says" is not enough.
3. **Hold each one against the rules.** For every example, recipe, value and step you chose, read the
   rules on its own page and on the pages that led you there, and compare it with them line by line.
   An example that breaks a rule beside it, a value that differs between two places, and a step
   written for another version or case are findings.
4. **Note where you had to guess**, and what the instructions should have said.

Judge by what you opened, never by a claim. Check each finding once more at both places before you
list it; leave out style and ideas.

## Answer

In your final message (no file): `Open (trial): <n>` on the first line, then the findings, the one
that would spoil the result most first, one or two lines each: what goes wrong, both places as
file:line. Keep lines short, but never drop a finding to save space. Then `Steps gone through`, one
line, and `Can't tell`.
