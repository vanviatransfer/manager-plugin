# Skills in detail

Back to the [README](../README.md). Moved from the README; the text is unchanged
apart from link paths and the repository name; later versions add to it.

A Claude Code plugin with twelve skills:

- **`living-plan`** — writes a project's living plan: goal, scope, binding decisions, phases sized
  for one PR each (with acceptance criteria and validation), and open owner decisions. Acceptance
  names a concrete case (an input or action and the exact expected result). Its
  `plan.py` (standard-library Python) checks the plan before its PR: every phase id used once,
  every `Depends on` naming phases of the plan (or `none`), no dependency cycle, every phase with
  its seven required lines, and a warning when two phases that are not done and don't depend on
  each other name the same path in their scope, when a required line still holds a placeholder
  (`<...>`, `TODO`, `TBD`, `???`, `NEEDS CLARIFICATION`), or when a validation command is piped
  into `tail`, `head`, `grep`, `less` or `tee` without `pipefail`. Since 0.9.54, before writing a
  new plan it offers once an optional prior-art step: a researcher looks for open-source projects,
  products or reference UIs solving the same goal (what to reuse, copy as a reference or avoid,
  licence notes), and its summary shapes scope, decisions and phases; a new dependency stays the
  owner's choice. Since 1.0.15 a new or rebuilt plan that passes its check gets one `second-opinion`
  consult on the phase split, order, risk marks and acceptance, apart from the approval question; a
  suggested change reaches the plan only on the owner's pick. Since 1.0.85 it runs without asking
  first (one fresh subagent plus one resume): say skip, or put a line like `- Living plans: no
  second opinion` in a `CLAUDE.md` or `AGENTS.md`, to go without it. Since 1.0.16
  that consult also reads the plan as each person who will use the result, the binding decisions
  hold the product-wide rules (for screens: time zone and formats, language, states, viewports,
  accessibility), and a phase that changes what a person sees or does has an Acceptance case for
  that person's action. Since 1.0.77 the scope holds only what the goal, a binding decision or your
  words need; a useful extra comes to you as a question.
- **`manager`** — runs that plan to completion. Since 1.0.86 a run that completes a plan of two or
  more phases has one fresh agent compare the whole result with the plan's goal, "Done means", scope
  and decisions before the final report. A confirmed breach of a written line becomes a fix phase;
  the rest is in the report. Cost: one read-only subagent per completed plan. A line like `- Manager
  runs: no final check` in a `CLAUDE.md` or `AGENTS.md` turns it off.
- **`create-vault`** — creates a project vault in `docs/vault/`, or adopts or refreshes an existing
  one: short linked pages of durable facts about the code (index, glossary, decision records, topic
  pages), each with its sources and a `Verified` line, landed through a reviewed PR. The plan's
  phases point to the pages they need, and the manager's implementers keep those pages current in
  their phase PRs. The vault holds durable knowledge about the code; progress and history live in
  the plan and git. Always-read pages hold one-line operational facts, not overviews. In every
  mode the same PR also sets up the code map and the rules block (below).
- **`code-map`** — a generated map of the repository: directories, entry points, most imported files
  and top-level symbols per file, plus a vault index (every page with its title, size and inbound
  links), broken links and orphan pages, so agents read one page instead of exploring. `query` finds
  where a name is defined, who imports a file and which vault pages mention it (since
  1.0.41 it also says how many source files it could not read, and where a list is cut);
  `mentions` lists the vault pages to check after a change; `changed` gives a reviewer pointers into a diff (the changed
  files, each with the top-level definitions whose text differs, its importers, its tests and the
  vault lines that mention it, and since 1.0.38 the other skills that cite it; at most 60 lines;
  then, only when it finds one, possible weakened guards: test files deleted or moved, skip
  markers or suppressions added, assert lines removed,
  lint or CI configuration edited; approximate, so never a filter on what is reviewed). Two more
  run only when asked: `impact` lists what depends on files (importers up to a depth, their
  tests, the files naming their definitions) and `query --budget` ranks a long
  query and cuts it at about that many tokens. `check` also warns of dead sources: file paths a
  vault page cites that no longer exist. It finds an existing vault wherever it is (a
  `.obsidian/` folder, a known folder name, or the folder with most `[[wikilinks]]`), including
  vaults made without this plugin, and records the layout in `.codemap.json`. It is the plugin's own
  standard-library Python script (3.8+; no packages, nothing sent anywhere; files that may hold
  secrets are never read). A map always comes with a vault: in a repository without one, the skill
  first creates it (`create-vault`, Create mode) in the same PR. Without Python it offers the
  install command and skips the map only if you decline.
  - **`skills [<skill>|<path>]` (since 1.0.38; run only when asked).** Which skills use which
    files and name each other, from the code spans and links in their tracked Markdown files; one
    skill's links, then its sections with line ranges (at most 120 lines, so a cut takes sections
    first); or the sections citing a file. Live, so nothing is stored and no map or
    vault is needed. A link found by name alone is marked `by name`, a name that fits several files is
    only counted as ambiguous, and nothing is reported as stale or broken.
    `rules-hint --check` prints whether the rules block is current and writes nothing;
    `skilltrain.py rules-hint <repo root> --check` does the same for its line. Since 1.0.39 both
    read through a symlink to a file in the repository (`CLAUDE.md` linking to `AGENTS.md`) and name
    it; `rules-hint` itself still refuses a link, so an old block there is fixed by hand in the
    target. Also since 1.0.39 `skills` reads a skill whose own folder, directly under `skills/`, has
    a name the map skips, such as `coverage` or `dist`; the map still skips it.
  - **`calls <name>` (run only when asked).** Who calls a Python function, before changing it:
    its definitions, the call sites it resolves with confidence (same file, or through an import
    of the defining file, with re-exports, also under another name: `import ... as`, a
    module-level `alias = mod.f`), then every other use of the name in Python code as `possible`
    (attribute calls on unknown objects, shadowed names, constructor calls for `__init__`, the
    name passed or stored, in a string, `getattr`, decorators), then a whole-word count over
    every text file with how many it listed and the reasons the list may be short (other names
    the function is bound to, implicit or framework calls, decorators, occurrences in files not
    parsed as Python, files not parsed or not read), and always a
    coverage line naming what it cannot see. It parses with `ast` on each run and writes
    nothing. It never claims a complete list: the count line always ends "grep the rest".
    Since 0.9.55, for JavaScript, TypeScript and the other line-pattern languages it lists the
    map's definitions (`path:line kind name`) and each whole-word line of those files tagged
    `import`, `call`, `member call`, `reference` or `other definition`, with
    `callers: not resolved for <languages>`. Since 1.0.15 JavaScript and TypeScript callers are
    read by relative import binding (named, default and namespace imports, `require`,
    re-exports up to 5 levels) and listed under `possible:` only, never as confident callers.
  - **`explore <name>`.** A definition's line-numbered source (exact `ast` range for Python,
    brace-matched for C/C++ and C#; marked approximate for other languages and for Python files that
    fail to parse) and its callers, within a character budget; what is cut is listed with ranges
    to read. Live, writes nothing; the implementer brief points to it.
  - **C, C++ and Unreal Engine.** Line-pattern symbols with `UCLASS`/`UFUNCTION` tags, resolved
    `#include "..."`s, `.Build.cs` module dependencies; `calls` lists text occurrences only.
    Since 1.0.92 it also lists the Unreal Blueprints and levels whose saved references name a
    tagged C++ name, a delegate or a name that is gone: references, never proven calls. It counts
    the files it could not read; `impact` and `changed` only point to it.
    Since 1.0.88 also the functions that the project's own macros make (`UNIT_TEST(name) {`),
    Unreal gameplay tags and automation test names (by their quoted text too), and, as a last
    resort, the include folders of `.vcxproj` files; an importer that rests on a guessed folder
    says so.
    Vendored folders (`third_party`, `thirdparty`, `ThirdParty`, `3rdparty`, `vendor`,
    `node_modules`) are not scanned in any language, and the map page now says so on a `Not
    scanned: vendored folders (...)` line with the count of tracked files left out (outside git,
    the files on disk; only in a repository that has such folders).
  - **C#.** Since 1.0.89 types and members (`Orders.Place`) with their exact range, read by the
    script's own parser: `query` and `explore` find them, `changed` names the member a changed line
    is in, `calls` lists uses without claiming a caller. File dependencies are not resolved (a
    `using` names a namespace); `impact` lists the files that name a type, and says so.
  - **Rules block.** Sessions don't use the map unless told, so the setup PR adds a short marked
    block to `AGENTS.md` and `CLAUDE.md` (`codemap.py rules-hint`; created if missing; when
    `CLAUDE.md` imports `@AGENTS.md`, only a marker line there). It tells every session to read the
    vault index and use the skill's `query` before broad searches, to rebuild the map after
    changes, and to use `manager-plugin:worker`, `researcher` or `reviewer` instead of
    `general-purpose`. It names the skill, never a script path; nothing else in the files changes.
    The block's marker carries a template version. When a plugin update changes the template, a
    session-start hook adds one line: unless a manager run is starting or under way (its setup PR
    does this), the session asks the user once whether to run the command that updates the block
    (`rules-hint` again) and commit the change, and runs it only on a yes. Since 1.0.42 the
    line doesn't offer `rules-hint` where it would refuse: for a symlink or a folder it names
    `rules-hint --check`, whose output says what to edit by hand; for broken block markers or a
    file that is not UTF-8 it says what to repair first. A block without a
    version (plugin 0.8.2 and earlier) whose text equals the template counts as current and needs
    no setup PR.
  - **Commit hooks (opt-in, off by default).** A git pre-commit hook, per clone
    (`codemap.py install-hook`, off with `uninstall-hook`): when a commit changes the map's inputs
    it rebuilds the map and stages its pages into the same commit; it stops the commit when an
    input has unstaged changes or the build refuses, and keeps an existing hook, run first. A
    Claude Code commit check, versioned (`"commit_check": true` in `.codemap.json`): before a
    `git commit` it runs `check --quiet` (the full check) and blocks the commit while the map is
    stale, or rebuilt but not staged, telling Claude to rebuild it and `git add` the pages it
    names, each as a command of its own: the check runs before the command starts, so a `build`
    or a `git add` chained with the commit is not seen. Exact commands: the `code-map` skill.
  - **Map first (on by default).** In a repository whose `.codemap.json` has a `map`, a Claude
    Code hook on Grep, Glob and Bash blocks the first broad search of each session (or subagent)
    once: the whole repository or a top-level folder, by the Grep or Glob tool or by `grep -r`,
    `rg`, `ag`, `ack`, `find` or `git grep`. Its one line gives the exact `codemap.py query`
    command to run (so agents without the Skill tool can run it; the skill's name when the path
    can't be resolved), or the vault index or map page to read, and then says to repeat the
    search, which is allowed; a `query` run first means no block. Narrow searches pass, and so
    does a `find` for rules files only (`CLAUDE.md`, `AGENTS.md`, `REVIEW.md`). Off:
    `"search_nudge": false` in `.codemap.json`. The state is a marker file in the OS temp
    folder, never in the repository.
  - **Skills first (same hook).** In a repository with at least one marked self-training skill,
    the first search of skill files in a session (`.claude/skills/`, `SKILL.md`, `lessons.md`, a
    skill's `references/`, a marked skill's records file) is blocked once the same way,
    with the exact `skilltrain.py query <repo root> -- <term>` command; repeated, it is allowed. Its
    one-time state is its own, so it neither uses up nor gets the map-first block, and it needs
    no code map (`"search_nudge": false` turns it off too). With no marked skill, such a search
    goes to the map-first branch as before.
  - **In the manager.** At the start of every run the manager checks that the default branch has
    the vault, the map and the current rules block. With no vault it asks once, in the
    model-strategy question, whether to set one up (yes / not this time / never in this repo); with
    a vault, it sets up what is missing or outdated without asking. Either lands as one reviewed
    setup PR before the first
    phase; the commit hooks are a separate yes. Creating a vault costs the same whether you run
    `create-vault` yourself or the manager does it; the manager just does it once, at the first
    run, and later sessions read the index and `query` instead of exploring. For a short-lived or
    tiny repository, decline it (the "never" answer, a Decided entry or a project rule), and the
    manager honours that. Once set up, implementers regenerate the map in every phase PR and
    reviewers run its `check` and, for pointers into the diff, its `changed`.
- **`self-training-skills`** — writes skills for work that repeats in a project (offered when a
  living plan has recurring work): a worker skill in `.claude/skills/<name>/`, per-use records (in
  the vault if there is one) and a labelled lessons table; the owner's reactions in conversation
  become records too. On request it trains a skill from that evidence: it measures the records,
  proposes at most three changes per skill, and lands them through a reviewed PR. Since 1.0.47 you
  don't pick them one by one: one `second-opinion` consult judges the proposals of all skills
  trained together, and what both sides agree on is applied without asking. Inside a manager run it
  still asks you. To choose the changes yourself, say so when you ask for the training (that
  training only), or put a line like `- Skill training: ask me which changes to apply` in the
  project's root `CLAUDE.md` or `AGENTS.md`. (The line 1.0.46 asked for is no longer needed and
  changes nothing.)
  The PR and the independent review stay; the merge waits for your request or for a standing merge
  rule in the default branch's root `CLAUDE.md` or `AGENTS.md`. What they don't agree on, and
  anything that touches your own decisions, verdicts or taste, is not applied: the report lists it
  for you. It costs one extra agent plus one resume per training, none without a proposal. Its Audit
  mode (0.9.68, only when you ask) reports oversized project skills, rules that live only in a
  skill's `references/`, and duplicate or conflicting rule lines, and changes only what you approve;
  since 1.0.22 it also buckets each marked skill by its records (keep, train, merge, retire
  candidate, unknown), and a retired skill is moved to `.claude/skills-archive/`, never deleted;
  since 1.0.37 it also proposes one home for a rule repeated in 3 or more skills (or keeping the
  copies) and adopting unmarked skills whose work recurs.
  A skill can never override the project rules, the plan or the manager's review and owner-authority
  rules. Its `skilltrain.py` (standard-library Python) checks the files (shape, routing of every
  `references/` file from `## Knowledge`, cited lesson ids and their verifier outcomes, and with
  `--triggers-from <ref>` the description's quoted trigger phrases, including a retired
  trainer's; invisible or direction-changing Unicode characters in the skill's files and its
  `references/**/*.md` are reported), flags stale
  lessons for the next training, finds a term in every skill's files (`query`; since 1.0.41 it
  names the files it could not read, since 1.0.42 also links under `references/`), writes one instruction
  line into `CLAUDE.md` (`rules-hint`), and tells the manager which skills are due for training and which fail their check.
  Since 0.9.55, `check --migrate` (old five-column lessons table) writes nothing while any
  evidence note would become a problem, unless `--force`: a skill is migrated at its own next
  training, and a lesson only a decision record backs is re-confirmed by the owner, one at a time.
- **`session-handoff`** — type `/manager-plugin:session-handoff` before a big plugin update or a
  long-context break, or (since 1.0.51) ask for it in plain words ("devir notu yaz", "write a
  handoff") or say yes when the session offers it in one line (since 1.0.52 the offer names the
  plugin updates too); it never starts unasked, for a compaction or in a subagent, and is never
  offered during a manager run. Your yes approves nothing else. Typed, it updates the plugins from listed
  marketplaces and compares the loaded and updated versions (an older loaded copy: quit the app,
  reopen, type `devam`); asked for or offered, it does so only if your request or the offer named the updates, and never asks for a restart. It
  stops at a safe point (starts and merges nothing, waits for running subagents), then writes `~/.claude/handoffs/handoff-<stamp>-<session id>.md` outside every
  repository (each item with its durable source; what only the conversation holds marked
  `ONLY HERE`, except open questions, which the new session may ask; a manager run's notes lines
  shortened (since 1.0.81; what is settled moves to a file beside the notes, which in a cloud
  session you attach too) and carried over, its marker removed; with the retro switch on, the run
  record first gets the orchestrator's `usage` line and a `summary:` line). Per repository it points
  to the base..head range or PR and up to 5 key files; it lists the dead ends (each approach tried
  and ruled out, with why) and the next step with its done condition and the first command that
  checks the state. It gives the file as an attachment and ends with the new-session prompt in a
  fence: in a local session the prompt names the file's path and you need not attach it; in a cloud
  session it refers to the attached file and you attach it to the new session's first message
  (without a file-sending tool, the reply also holds its contents to save and attach). Since 1.0.67
  that prompt first has the new session name the plugin version it runs, and wait for your `devam`
  when it is older than the newest one the handoff saw.
- **`second-opinion`** — a blind consult, offered or run as a step of another skill, before a
  costly or hard-to-reverse decision. The session offers it in one line (at most once per decision;
  never for lookups, reversible or cosmetic choices, a settled decision, a repeat consult, every
  question round or inside a manager phase). On a yes it saves the inputs as produced, seals its own view in a scratch note, and
  sends a fresh read-only reviewer (a researcher when the load-bearing claims are web sources)
  the question, stated neutrally, through a template with no slot for that view; then it shows
  the sealed view to the same agent once, which changes its verdict only with evidence.
  Disagreement left goes to you, both positions side by side. Cost: one fresh subagent plus one
  resume. Skill training runs it without an offer, unless you choose the changes yourself (above);
  since 1.0.48 so does `manager-retro` (since 1.0.68 on its whole result, with no proposal too), and
  there the choice stays yours. Since 1.0.85 `living-plan` runs it the same way on a new or rebuilt
  plan.
  With the retro switch on and no manager run, the outcome (agreement, reconcile, your
  choice; research ideas adopted) goes into the session record for `manager-retro`.
- **`final-check`** — a fresh agent compares your request and the reports with what exists, before
  the session calls the work finished (since 1.0.62). It starts by itself outside a manager run when
  the request had several parts or its result rests on research, or when you type
  `/manager-plugin:final-check` (after work: checks the latest work; with a new request: the work is
  done first and checked near its end); by itself never for questions, lookups, small or one-step
  changes, plans, consults or a manager retro. A manager run that completes its
  plan runs the critic once (since 1.0.86). A check of a retro is refused when typed too, since your
  words must not reach a review prompt (since 1.0.65); the retro itself runs. It comes before the PR's review when there is one,
  else before a merge, publish or send, and replaces neither that review nor a required validation. The
  agent gets your messages verbatim, the reports as produced and a list of what is still to come
  (later steps, running ones, parts you put off or gave to another job), never the session's own
  summary; a part the session put off by itself counts as open. The session checks each open item,
  finishes the ones inside your request, and runs at most one more round. When the result is
  something others follow (a skill, guide, recipe or example), a second fresh agent beside the first
  one tries it out once on a real task from your messages, or on a made-up one the final message
  names as such (since 1.0.64). It only reads and runs nothing, so a fault that needs a run is not
  covered. The final message names what is not done and what could not be checked, also a check or
  trial that could not run, and what changed in the instructions after their trial. Typed again, it
  tries them out again only if they changed. Cost: one fresh read-only subagent per round, one more
  for a trial.
- **`think-first`** — for open-ended work you can't fully state (since 1.0.12). The
  session offers it in one line (never for clear requests, small tasks, lookups, a repeat offer or
  during a manager run); `living-plan` runs it first. It triages the request (a clear one stops
  at once), reads what the project already answers, plays the goal back and names which parts of
  the message are which, asks at most two rounds
  of option questions (recommended option first), offers 2-3 approaches and up to 3 upgrades you
  pick from, and splits the work into 2-6 goals with a done check each. It ends with one question
  on the finished brief (commit and start / check it first / change / add context); checking it
  first runs a fresh read-only agent that looks for gaps. It asks and writes the brief; it never
  does the task itself. Since 1.0.78 you can also ask to be questioned on an idea or a finished plan
  ("grill me", "beni sorgula"): it starts at once, has no round limit (it ends when nothing that
  matters is open or you say stop) and questions a plan without editing it. With no task to start,
  a yes at the end only confirms the brief. Since 1.0.83 typing the skill's name starts this
  interview too, and before the brief it asks every choice that matters and was not yet put to you
  or stated as a default. Since 1.0.95 it also looks for what would make the result deeper, not
  bigger (what a top professional would add, the rawest material, the methods, an outside check):
  what only sharpens the result is a stated default, the rest you pick. The brief ends in an
  improved prompt you can copy into another session. `living-plan` does this look for a new plan
  even when the request is clear.
- **`project-audit`** — audits a project's rules, skills and, since 1.0.75, its auto memory (since
  1.0.37). Only you start it, by typing
  `/manager-plugin:project-audit [max-usd] [report only] [merge on PASS]`; never inside a
  manager run. It measures (free: sizes, `skilltrain.py`, the self-training skill's Audit steps, and
  since 1.0.38 what is behind the plugin: a stale map, old rules lines; paid: headless
  `/skill-doctor` and `/doctor prompt-audit` runs, since 1.0.75 also one on this project's own auto
  memory), runs one `second-opinion` consult on the repository's findings, and
  ends with a report: how the second opinion came out (its first line since 1.0.43), one line per
  project skill, then numbered findings. It can cost money, so it asks first, once,
  with one cap for all these runs (a number typed with the command is that cap and the yes; a run
  can pass it slightly, the consults and the PR's reviews are not capped); on a no,
  only the free steps, `/skill-doctor` (0
  USD in every run measured, limit 0.50 USD) and the report run. Since 1.0.76 the same happens
  without a question when there are no rules files, project skills, agents or commands, no memory and
  no harness-audit to offer. If the terminal is signed out, the question says so, or a chat line when
  there is no question.
  In a project with its own hooks or code that runs agents, the same question offers
  `/claude-api harness-audit` of that code, with its own cap and its own yes; a typed number never
  covers it: then only this is asked, in the chat, and the audit goes on meanwhile (since 1.0.81; no
  answer by the end of the other runs: not run). Findings on memory and on the computer stay out of
  the repository's consult, commits and PRs: since 1.0.86 stale notes get a consult of their own, and
  agreed corrections are made after a copy;
  for the computer the report only names commands, always with plain `/doctor`, which the audit does
  not run. The report is saved under `~/.claude/project-audits/`, outside the repository. Where they
  fit, the report also names `/claude-api` commands for you to type (since 1.0.40): one for a
  behavior that began with a new model, one for the project's own hooks or agent code if its audit
  did not run, and two for code that calls the Claude API (cost, latency).
  Since 1.0.86 it fixes what the session and the consult agree on without asking: repository text
  through one reviewed PR, memory after a copy. Disputed items, new always-loaded lines, code, and
  archiving or joining skills wait for your pick. The PR is merged only if you typed `merge on PASS`
  or have a line such as `- project-audit: merge on PASS` in the project's root `CLAUDE.md` or
  `AGENTS.md` or in your own `~/.claude/CLAUDE.md`. `report only`, typed or as a line there, changes
  nothing.
  Since 1.0.84 it also
  looks at the project's skills as a set (which do one kind of work, and whether to join them, clear up
  their triggers or keep them apart) and for steps that still lead to a replaced script, settings
  file or recipe.
- **`paralel`** — turns parallel phases on or off (since 1.0.57). Only you start it, by typing
  `/manager-plugin:paralel` (or `/paralel`, unless another command has that name): alone it starts
  them, with a number (`5`) it sets how many implementers and reviewers may run at once, with
  `kapat` or `off` it goes back to one phase at a time. The first use in a project asks once, with
  a proposal for this machine; the answer is saved per project outside the repository, so later uses
  start without a question. In a session without a manager run it starts one, whose model-strategy
  question stays. The rules are the manager's own (`references/parallel-settings.md`), so asking in
  plain words during a run does the same. Details: [Install and use](usage.md), "Parallel phases on
  one machine".
