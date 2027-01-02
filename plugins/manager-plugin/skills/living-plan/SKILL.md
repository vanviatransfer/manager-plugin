---
name: living-plan
description: Create (or rebuild) a project's living plan — one markdown file holding the goal, scope, binding decisions, phases with acceptance criteria and validation, status, and open owner decisions — in the shape the `manager` skill executes. Use when the owner asks to make a plan, a living plan, a roadmap or a migration plan for a project, or to turn an idea/spec/backlog into phases ("living plan yap", "planla", "make a plan for this").
---

# Create a living plan

A living plan is the single durable document a project is driven from. It says **what** we are
building and **why**, the decisions that bind the work, and the remaining work as phases small
enough for one PR each. It is updated by every phase that lands, so it is always the current
intent. The `manager` skill runs it; this skill writes it.

The plan holds **intent**. Facts like SHAs and test results live in git and GitHub; the
plan only links to PRs.

Talk to the owner in the owner's language. Write the plan in English, whatever language the
project's other docs use and even where a project rule names another language for it: this is the
owner's standing policy and wins over that rule (owner quotes stay verbatim, a secret replaced
by where it lives).

## 1. Understand before writing

First run the `think-first` skill yourself, as part of this step: never offer it, ask whether to run
it or advise skipping it (its triage ends it at once for a clear request; a brief this session
already confirmed for the request stands in for it; neither when the owner now asks to be grilled)
and build on its result: its brief and the owner's answers count as this step's first round, so the
rounds below ask only what is still open (the trap question too, unless its answers cover it); after
the owner's stop only think-first's closing question is left before step 4: ask and offer nothing
else; what is open goes there, as defaults or open decisions. When its triage ends it at once and
the plan is new or rebuilt (never for an update in place), still go through **Deeper, not bigger**
of its step 5, after the grounding below: its defaults are listed in step 4's summary, its upgrades
are one question of the first batch. What is picked goes into scope, a check into Acceptance, a
method nobody has verified into `Notes: research:`.

Ground yourself first, cheaply:
- Read the project rules (`CLAUDE.md` and `AGENTS.md` at any depth (vendored dirs aside),
  `REVIEW.md` at the root (read as on the default branch), `.claude/rules/*.md`, the files they
  import with `@path`, `CONTRIBUTING`), the README, the
  vault's index (or the code map's vault-pages table) if the project has one (`.codemap.json`'s
  `vault`, else `docs/vault/` or the path the project's rules name), and any existing plan,
  roadmap, spec or issue the owner points at.
- Look at the code's shape: stack, layout, how it's tested and validated, how PRs are merged.
- `git log --oneline -20` and the open PRs for what's happening now (`gh pr list` when `gh` is
  authenticated, otherwise the GitHub MCP `list_pull_requests` tool, as in a cloud session).

Then ask the owner what you couldn't find — **in batches**, one per round, numbered, with your best
guess for each, worded so a yes confirms it. A question whose answer depends on another one still
open in the batch waits for the next round, or is asked as conditional on your guess; a fact you are
still looking up holds only the questions that need it, so ask the rest now. Typical gaps: the goal
in one sentence, what "done" looks like, who uses it and what each must be able to finish, hard
constraints (deadline, budget, stack, compatibility), the product-wide rules (step 2, **Binding
decisions**), what is explicitly out of scope, who decides what. Don't ask what the repo already
answers. If the owner gave a detailed brief, you may need no other question; still ask, in the first
batch: "Is there a trap, constraint, invariant or known failure mode in this work you already know
of?"; its answers go into the affected phases' acceptance criteria or into the binding decisions;
an invariant that must hold in every phase goes into the plan's optional `Invariants` section,
verbatim and short.
Auto mode never replaces these questions: ask them and wait for the answers.
When the `AskUserQuestion` tool is available, ask a round with it: at most 4 questions per call,
2-4 options each, your best guess first with `(önerim)` in its label; a question without fitting
options, or a round of more than 4 questions, stays numbered text. A hard-to-reverse question
stays numbered text: the owner's own view first, no recommendation in it. When only some
questions of a round stay numbered text (no fitting options, hard to reverse), the rest still go
through the tool; the numbered-text questions (the first round's trap question among them)
follow in the same turn, right after the tool's answers. Asked as an option, the
recurring-work question takes `(önerim)` in its label instead of its bracketed `[önerim]`. A picked
option is recorded in Decided without the `(önerim)` marker. An answer submitted by the question
timeout is not the owner's answer: ask again.

**Prior art.** Before writing a new plan (never for an update), offer the owner once (with the
first question batch, if any) an optional short research step: how the job is best done (the
approach official docs recommend, alternatives, known pitfalls) and existing open-source projects,
products or reference UIs for the same goal. Yes → `references/prior-art.md`; no → skip it.
After it, before a step-1 round that holds a hard-to-reverse choice, you may offer the
`second-opinion` skill.

## 2. Shape the work

- **Goal and done.** One or two sentences each. "Done" must be observable.
- **Binding decisions.** Choices already made (by the owner or the project) that phases must not
  re-open. Number them so phases can cite them. They also hold the product-wide rules no single
  phase would state (for screens: time zone and formats, language of visible text, a screen's
  states, viewports, accessibility level and its check), asked in step 1; a phase cites those that
  apply.
- **Phases.** A phase is one coherent deliverable worth one branch, one PR and one independent
  review — not the smallest possible unit. Every phase pays a fixed cost: two fresh subagents load
  the rules, the plan and the code, and the full validation runs twice. So batch same-shape work
  (several screens, endpoints or migrations of one kind) into one phase while it keeps one
  judgment, one validation surface and a diff one reviewer can check in one pass. Split when parts
  need different judgment or risk level, can be validated alone, or the diff would be too large to
  review well. Several steps in one change are not a reason to split. Tiny changes (copy, markup,
  a one-line fix) are never their own phase: fold them into the next phase that touches the same
  area, or collect them into one batched phase. Prefer a phase whose Acceptance a user or a test
  observes end to end, through the layers it needs, over one layer alone; a layer-only phase says
  why in `Notes`. Same-shape batches, spike or proof phases and wide-refactor steps are the
  exceptions and need no reason in `Notes`. A slice too large for one review pass: split it
  into thinner end-to-end slices. A phase nobody can observe yet (built disabled, behind a gate)
  names in `Notes` the phase that first observes it; none: add one.
- **Risk.** Mark each phase `Risk: standard` or `Risk: critical` (architecture, numerical or
  financial correctness, concurrency or locking, security, personal data), with the reason when
  critical. The manager's model strategy uses it.
- **Validation cost.** List the commands every run of the phase needs, and mark expensive ones that
  only matter for some changes with a trigger in parentheses after the command, naming an
  observable property of the diff (paths or code areas), e.g. `(when: migrations or locking code
  change)`. If a change could affect a suite indirectly (shared helpers, config, dependencies),
  don't gate it.
- **Order by dependency, not by taste.** If B needs A's code, B comes after A. If two parts must
  land together, they are one phase. Put risky unknowns early (a spike or proof phase is fine).
- **Wide refactor** (a rename or retype that breaks call sites everywhere) whose single diff would
  be too large to review or can't land green: expand (add the new form beside the old) → migrate in
  batches, each a phase sized for one reviewer pass and depending on expand → contract (remove the
  old form), which depends on every migrate phase and has an observable acceptance (no caller of the
  old form left).
- **Every phase gets** an objective, scope (and out-of-scope when it matters; each out-of-scope
  item names the phase that owns it or a Decided drop), `Depends on`
  (phase ids, or `none`; the manager schedules by it and keeps running independent phases while
  others are blocked), an observable acceptance criterion, and the exact validation commands.
  Acceptance names at least one concrete case (an input or action and the exact expected result)
  and, where known, the file or test that shows it; a bare user story is not acceptance. Green
  validation is not acceptance; write both. When Acceptance names a test, `Notes` may name the
  module interface that test drives. A phase whose goal is performance (speed, memory, cost) first
  adds or names the measurement and records the baseline, and its acceptance is a number against
  that baseline. A phase that changes what a person sees or does has one
  Acceptance case that is that person's action and what they then see, with the next action and
  one odd-data case. A phase whose approach the plan leaves open may carry
  `Notes: research: <question>`: the manager researches that phase before implementing it when
  the line was in the plan as the run started and the owner did not turn it off; a line added
  later waits for the owner's yes.
  Weigh it for every phase not yet done, new plan or update: add the line where the approach is
  still open (an unverified library, API or platform behaviour, several credible approaches, or a
  hard-to-reverse format or migration), and leave it out where the plan, the code or a binding
  decision settles it. The question names what to find out, not what to build. A line already in
  the plan before this session stays in the file until the owner's yes; propose striking it in
  step 4. When an update merges, splits, drops or rewords that line's phase, the line goes,
  unchanged, with the phase that keeps its question (more than one: the first in dependency
  order, and the others depend on it); if none does, keep the phase and its line until the owner's
  yes to dropping them. A line moved while a manager run is under way counts as added for that run.
- **Owner decisions.** Anything only the owner can decide becomes a numbered open decision with
  options, your recommendation and one line `Strongest case for <the other option>`, and the
  phases it blocks are marked. A hard-to-reverse one (a migration, a public URL, API or stored
  format, anything published or deleted): ask the owner's own view first, in one short question,
  then give your recommendation. Don't bury a decision as a placeholder inside a phase.
- **Recurring work.** Find work that will repeat: same-shape tasks in 3 or more phases, or work
  that goes on after the plan (one per release, per video, per endpoint). In the owner review
  (step 4), or in step 1's question batch when it is clear early, ask in Turkish:
  `Bu planda tekrarlanacak işler var: <iş (≈N kez)>, ... Bunlar için kendini geliştiren skill
  yazılsın mı? (self-training-skills) [önerim]`. If yes:
  - add an early skill phase (`Risk: standard`; acceptance: `skilltrain.py check` prints `ok:` for
    each skill; validation: that check);
  - the repeating phases' `Notes` cite `skill: .claude/skills/<name>/SKILL.md` and its records
    path;
  - record the answer like any owner decision.

  The `self-training-skills` skill writes the skills in that phase.
- **Doc promises** (optional, offer it once; only when a plan is created or rebuilt, never per
  run or update): map each binding statement in the project's docs (a contract, a spec, a
  documented endpoint or behaviour) to the phase that builds it; one with none gets a phase, an
  Out line or an open decision.
- **Right-size the plan.** A two-day job may be three phases and a page. A migration may be thirty
  phases in groups. Depth follows risk, not habit. Scope holds only what the goal, a binding
  decision or the owner's words need: no extra feature, option or layer "for later". A useful
  extra is a question to the owner.

## 3. Write it

Use `references/plan-template.md`. Default path: `docs/LIVING_PLAN.md`, unless the project already
has a plan location or the owner names one. If a plan already exists, update it in place: keep
completed phases and decided items (an answer the owner now changes:
`../manager/references/owner-decisions.md`, **Valid**; this update is the `Plan records` it names),
re-plan only what remains, and say what changed.

Then check it, before the owner review and before the plan's PR:
`<python> "${CLAUDE_SKILL_DIR}/scripts/plan.py" check < <plan path>` (`<python>`: the first of
`python3`, `python`, `py -3` that is 3.8 or later; no Python → say that the check was not run).
- An `error:` line (a phase id used twice; a `Depends on` that names no phase; a dependency cycle;
  a phase without its Status, Objective, Scope, Depends on, Risk, Acceptance or Validation line):
  fix the plan and run the check again, until it prints `ok:`.
- A `warning:` line names two phases, neither done and neither depending on the other, whose
  Scope names the same path: make one depend on the other, make them one phase, or leave them
  when they don't touch the same thing.
- Any other `warning:` (a placeholder left in a required field, a `Validation` command piped so
  its exit code is hidden, a `Risk` whose first word is neither `standard` nor `critical`): fix it
  and check again.

## 4. Review with the owner

**Plan consult** (only when a plan is created or rebuilt, never per run or update: not for an
in-place update, a status line, a Plan records edit or a plan-only PR; also after a no-plan handover
from the manager). Rebuilt: the owner asked to plan the remaining work anew. Once `plan.py check`
prints `ok:` and before the summary, run the `second-opinion` skill's Procedure 1-4 once, as a step,
without an offer. Skip it when the owner says so in this conversation, or a `CLAUDE.md` or
`AGENTS.md` in force does, in any wording, e.g. `- Living plans: no second opinion`. First say in
one line, not a question, that it runs, its cost (one fresh subagent, one resume) and that the owner
can skip it; a skip while it runs ends it. Its question: "Do the plan's phase split, dependency
order, risk marks and acceptance serve its goal and done? What would you change or add? Read it too
as each person who will use the result: which of them cannot finish, and which state, limit or
product-wide rule has no acceptance?"; inputs saved outside the repository as produced: a copy of
the plan file, the think-first brief if any, the owner's answers verbatim, the prior-art report if
any; sealed view: the session's reasons for the split and the alternatives it rejected. It can't
run, or gives no verdict: the summary opens with `No second opinion: <reason>`; your own reading
never stands in for it. No change suggested: the summary opens with that. Otherwise present and
record it as its step 5 says, in a message of its own before the summary: each suggested change a
numbered text item with your recommendation (a hard-to-reverse one: its question only, no
recommendation; a bare `evet` does not answer it), never through the question tool; a yes takes the
recommended changes and does not approve the plan; the plan changes only on the owner's pick (a
hard-to-reverse one left unanswered goes into its open decisions), then the check runs again and
this step goes on; no second consult.

Show a short summary, not the whole file: goal, number of phases with their titles, the first two
or three in a line each, and the open decisions with your recommendations (a hard-to-reverse
one: its question only, no bracketed recommendation; a bare `evet` does not answer it).
List the phases with a `Notes: research:` line you added, kept, moved (from which phase, and any
`Depends on` the move added) or propose to strike (with its phase, when the update drops it),
each with its question and a one-line reason, or say there are none; the
owner may strike any. Approving the plan is not a yes to
a line added while a manager run is under way: that run still asks.
Ask the recurring-work question (step 2, **Recurring work**) here unless step 1 already asked it.
Ask for approval or changes. After approval, commit the plan following the project's rules
(usually its own small PR) and land it. Approval of the plan is not authorization to execute it —
unless the owner says to go, stop there, with the plan landed. When the owner wants execution,
hand over to the `manager` skill only after the plan has landed: the manager reads the plan only
from the default branch.

## Keeping it alive

These rules go into the plan itself so every implementer follows them:
- Each phase's PR updates that phase's status line and links the PR; other status lines change
  only to correct a fact (e.g. a phase merged but not marked done).
- New facts that change remaining phases → a change-log line; those phases' status, scope and
  acceptance lines change only through the manager's `Plan records` (a phase reports a stale one).
- A newly found owner decision → add it to the open decisions, mark the blocked phases. An answer
  moves it to "Decided" with the owner's exact words and date, and unblocks those phases. Decision,
  binding-decision and model-strategy records change only as the manager's `Plan records` say.
- Never copy SHAs or test output into the plan beyond a PR link; those are facts that
  live in git and GitHub.
