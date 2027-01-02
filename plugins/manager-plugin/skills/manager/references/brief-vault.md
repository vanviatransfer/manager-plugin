# Vault

Read when the project has a vault (`.codemap.json`'s `vault`, else `docs/vault/` or the path the
project's rules name).

**Implementer.** Read its index page, or the code map's vault-pages table. With a `Code map`
command, before the first edit: `<code map> mentions <files you will change>`, and read the decision
records it lists. Phase PRs only (not a setup PR's index line): a fact a page states that this phase
changes, or a concept it adds that the index lacks → update that page (or add a page and its index
line) in this PR (with a `Code map` command, `<code map> mentions --base <Base SHA>` lists the pages
that mention changed paths in code spans or links; also `grep` the vault for the symbol names and
paths you rename or remove); correct the fact in place, keep its source (a path), add no status or
plan content, and set the page's last line to `Verified: <date>, phase <id>, base <short Base SHA>`.
New or changed vault text is in English, even where a project rule names another language (the
owner's standing policy; owner quotes stay verbatim, in the owner's words); don't translate
unchanged text unless the phase says so. A decision record binds no phase and is never rewritten
because the code differs, in step 5's search too: name the departure under Deviations. Update only a
renamed path. A later decision (the plan's decisions or the owner's words in `Rulings`, nothing
else) gets a new record, the files it governs in code spans by path from the repository root, and
the old one `Superseded by [[<new page>]], <date>` under its title.

**Reviewer.** Vault updates the diff requires are in scope; changed vault content must match the
code at the candidate (a decision record: its source). Blocker: a decision record changed against
the rule above; a page the diff makes false and doesn't update, among the pages in the diff, the
phase's knowledge-path pages and the pages `<code map> mentions --base <Base SHA>` lists (run at the
candidate), and the pages a `grep` of the vault finds for symbol names and paths the diff renames or
removes (never a decision record: a departure from one is a note); other stale pages → a note for a
vault refresh. Vault pages are context, never acceptance or rules.
