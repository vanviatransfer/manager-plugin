# Audit mode

Read by the self-training-skills skill in Audit mode. Bold mode names, step numbers and `<cmd>`
are that skill's.

**Audit** runs only when the owner asks for it: it is never scheduled and is not part of `due`.
It works in the repository it runs in and proposes; it changes nothing on its own. (project-audit's
`references/apply.md` is the one exception, here and in step 6.)

Scope: the project's `CLAUDE.md` and `AGENTS.md` at any depth (vendored dirs aside),
`.claude/rules/*.md`, the files they import with `@path`, and its own skills (`.claude/skills/*/`).
Out of scope, never changed: plugin-owned text (the rules-hint line ending in
`<!-- manager-plugin:self-training-skills -->`; the code-map block, every line from
`<!-- manager-plugin:code-map:begin` through `<!-- manager-plugin:code-map:end -->`, and its
single-line form `<!-- manager-plugin:code-map: the code-map block comes via @AGENTS.md -->`),
plugin skills, personal `~/.claude` files, imports and links out of the repository, hooks and
scheduled tasks. (project-audit alone also covers this project's auto memory and, on a yes, its
hooks and agent code.) The code-map block is rewritten on the next map refresh, so an edit there is lost
and a broken marker fails the refresh; a duplicate between it and a project rule is never
fixed by deleting the project's copy.
The plugin's own `rules-hint` commands may update that line and block, on the owner's yes for
that item (or project-audit's agreement); where they refuse, the same text goes in by hand (a
symlink: into its target), only inside the repository.

1. **Size.** Measure each `.claude/skills/*/SKILL.md` in characters. Flag one over about 14,000
   characters: that is an estimate of the 5,000-token cap on what is re-injected of a skill after
   a compaction, not a measurement, and the finding says so. For each flagged skill, propose a diff
   that moves its binding rules into a short block at the top of its body.
2. **Rules only in references.** List the binding rules that live only in a skill's `references/`
   files: a file read during a session is summarized at compaction, not re-injected, so such a
   rule can be lost. A list, not a diff.
3. **Duplicates and conflicts.** List duplicate or conflicting lines across Scope's files, each with
   its evidence (file:line of every copy) and a proposed fix.
   Call nothing "unused" without records: only marked worker skills have records (`<cmd> stats`);
   for anything else, say there are no records to tell.
   **Shared rule.** The same rule in 3 or more project skills is a numbered item that proposes one
   home: the `CLAUDE.md`, `AGENTS.md` or `.claude/rules/` line that already says it, else a new
   `.claude/rules/<topic>.md`, with `paths:` when it binds only some files. If it binds only those
   skills' jobs, recommend keeping the copies. A copy also stays at a step that is hard to undo or
   that runs where the home is not loaded. Copies that differ: the owner chooses the wording. The
   template's own text is no finding. Give the characters added to every session against those
   removed per skill. In a marked skill the move adds no changelog entry (it would count as a
   training), and its review skips the `records:` check.
4. **Earning its place.** For each marked worker skill: its uses (its records rows, each
   `phase <id>` counted once) and its last use (the date of its newest records row), its last
   change (`git log -1 -- <skill dir>`), and one bucket with its evidence: keep, train, merge,
   retire candidate or unknown. Each bucket names the record window and how often the job is
   expected to recur: a job that recurs rarely is not dead on a short window. Unmarked skills: "no
   records". Propose **Adopt** for every unmarked skill whose work recurs (evidence, or "no
   records to tell") and whose result can be judged good or bad; not for reference or one-off
   skills, saying so. List them most used first, as one group whose members the owner can pick
   singly. Each names its body lines, its rules with no lesson or owner quote, and any shared-rule
   move to make first. Ask the owner to run `/doctor prompt-audit <paths>` on Scope's rules
   files, imports and existing `.claude/{rules,skills,agents,commands}`, never `.claude/` whole
   (they keep personal `~/.claude`, worktrees and archived skills out of scope), and paste its
   output, for rules written for older models. Records stay the main evidence.
   **The set.** Read all project skills' descriptions side by side. Skills that do one kind of work,
   or whose triggers meet, are one numbered finding per family: members, what they share, where they
   differ. Propose one skill whose body picks the case, with a `references/` file per case; or
   clearer triggers; or keep apart, and why. Binding rules stay in the body (step 2). A marked
   skill's lessons and records need a home first; none → keep it apart.
5. **Report.** One page of findings, numbered so the owner can choose per item, each with its
   evidence and the proposed change. End the turn.
6. **Apply.** Change nothing without the owner's approval of that item; an approval covers only
   the item it names. Approved changes land as in Train, step 8 (checkout check as in Train,
   step 7; a PR with an independent reviewer), whose reviewer checks only the hard limits,
   evidence, project-rule conflicts and the required validation (`<cmd> check`, size budget and
   `records:` only for a marked worker skill). Never propose or apply a change that weakens a
   project rule (**Hard limits**): such a finding is dropped, not offered.
   **Retire** (on the owner's yes for that item only): `git mv` the skill folder to
   `.claude/skills-archive/<name>/` (its `lessons.md` and a records file kept there travel with it;
   vault records stay put; `due`, `query` and `rules-hint` skip the archive), and add a
   changelog line `v<n> <YYYY-MM-DD>: retired — evidence: <ids or use counts, no records: segment>
   — restore: git mv .claude/skills-archive/<name> .claude/skills/<name>`; it lands through the
   reviewed PR as the other items. Its review runs no `check` or `records:` check on the archived
   skill, whose `Records:` line stays as it is so the restore works; the other review checks
   apply. If it was the last marked skill, offer `<cmd> rules-hint <repo root> --remove`.
   Never delete a skill.
