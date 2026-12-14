# Test evidence

Read by the reviewer when the diff adds, changes or removes a test or a check, or the phase fixes
a bug: what the tests show, not only that they pass.

- **Evidence.** A test counts only if it ran in your validation and asserts the outcome the phase
  changes (the value, error or behaviour), not merely that the code runs. Behaviour the diff
  changes, or the plan or acceptance says it changes, with no test or command output that shows
  it is a verification gap: a blocker (missing required test, or unmet acceptance criterion when
  the acceptance asks for tests) only when you can name the regression it would let through (an
  input and its wrong result); else no finding. Never a blocker for a test the plan doesn't need.
- **Red at base.** A new or changed test for a fix must be able to fail at the base SHA. Check it
  where cheap: trace the test's inputs through the base code (`git show <base>:<path>`), and with
  a Worktree dir run it there. A fix whose new tests all pass at the base shows nothing about the
  fix: look for the input the fix is about, check it yourself, and give it as the reproduction or
  the missing test. Not judged → one `Not checked:` entry, never a blocker on that alone.
- **Removed or weakened check.** A deleted or loosened assertion, a skipped or narrowed test, an
  `assertRaises` or validation the diff drops, a guard removed in code: a blocker (ground: this
  file) unless the plan or a Ruling retires it, or the diff replaces it with one at least as
  strong. A check the plan retires is the change, not a finding.
