---
name: session-handoff
description: Writes a handoff file and a new-session prompt (devir). Use when the user asks to hand this session over ("devret", "devir notu yaz", "write a handoff") or says yes to your one-line offer. Offer the file and plugin updates once, only when about to tell them to continue in a new session. Never unasked, for a compaction, in a subagent; no offer during a manager run.
---

# Hand this session over to a new one

Talk in the owner's language. Never uninstall anything.

**Started by you, not typed by the owner** (step 0's `devam` continues a typed start): go on only if
the owner's latest message asks for a handoff or says yes to your offer; else stop (offer it only
as the description allows). In a manager run: only their own request, no offer. In a subagent:
stop. Step 0 runs only if the owner asked for the updates or said yes to an offer naming them; it
never asks for a restart or waits: report and go on. Skipped → one line in step 4 says so. A yes to
the handoff approves nothing else: no merge, no decision.

## 0. Update plugins

Run `claude plugin list` and `claude plugin marketplace list`. For each installed plugin whose
marketplace appears in the marketplace list run `claude plugin marketplace update <marketplace>` and
`claude plugin update <plugin>@<marketplace>` (at least the marketplace and plugin this skill
belongs to; take both names from the lists). Show the output in short. A
command that fails → show its error in one line and go on. `claude` not found → ask the owner to
type those lines in the chat themselves, each starting with `!`, and wait for them.

Then a `${CLAUDE_SKILL_DIR}/../../../manifest.json` whose entry for this plugin has
`marketplaceKind` `account_marketplace` → the loaded copy is claude.ai-synced: report in one line
the running version, read from the loaded copy's own plugin.json (path below), that entry's
`updatedAt`, and, named separately, the CLI install's version (`claude plugin list`); never present
the CLI version as the running one. That copy older than the CLI install → tell the owner the CLI update does not reach
it; claude.ai updates it on its own from the connected GitHub repository; removing the marketplace
on claude.ai and adding it again fixed a stale copy once (cause unknown); also check there for a
sync error and that the Claude GitHub App still has access to the repository; a restart alone
does not help. No restart, no `devam`: go on, and step 4 repeats this. Otherwise compare
`version` in the loaded copy's
`${CLAUDE_SKILL_DIR}/../../.claude-plugin/plugin.json`
with the updated copy of the same plugin: its `source` folder in
`~/.claude/plugins/marketplaces/<marketplace>/.claude-plugin/marketplace.json`, then
`<source>/.claude-plugin/plugin.json` under that marketplace folder; report both in one line. This
skill's plugin from no listed marketplace, a marketplace added from a local folder (no folder under
`marketplaces/`), a `source` that is not a relative path (a git or URL object, or
`metadata.pluginRoot`), or no marketplace copy → say the version can't be compared and go on. Loaded
one older → after step 1, tell the owner to quit the Claude app completely, reopen it and type
`devam` in this same session; end the turn. On `devam` check again; still older → say so and go
on. A version unreadable → say so and go on.

## 1. Safe point

Start nothing new, merge nothing. A subagent running → wait for its result; note any you cannot
wait for (role, PR, head SHA). Cloud (`CLAUDE_CODE_REMOTE` is `true`) and work not pushed (changes,
stashes, commits): the new session won't have it → name it and ask whether to push it to a branch
first.

## 2. Handoff file

Write `~/.claude/handoffs/handoff-<YYYY-MM-DD-HHMM>-${CLAUDE_SESSION_ID}.md` (stamp from
`date`, `mkdir -p`; never overwrite a file: name taken → add `-2`, `-3`), outside every
repository; never commit it. The id empty or still `${...}` → the name ends at the stamp. Each
item names its durable source (file, plan section, PR number, commit SHA); anything that exists
only in this conversation is marked `ONLY HERE`. Point to what a file or PR says, don't
copy it. Quote only words you still see or read in a file; words known only from a compaction
summary (first try the `recall.py` command, if given one) are marked `(paraphrased)`; such an
approval is an open question, never an approval line.
No secrets, tokens or passwords. Write it in English, quoting the owner's words unchanged. Sections:

- Goal and what is done; per item, how it was checked (command, result, commit) or `not checked`.
- Current state per repository: branch, open PRs with head SHAs, uncommitted changes, stashes,
  an unfinished merge or rebase, commits on no remote (`git log HEAD --branches --not --remotes
  --simplify-by-decoration --format='%h %D'`; skip branches whose PR merged), in flight;
  the base..head range or PR that shows what changed; up to 5 key files, a few words each on why
  (no diffs).
- The owner's decisions, preferences and standing instructions, in their exact words: each merge
  approval as a line `Merge approval PR #<n> at <sha>: "<owner's words>"`, what needs their
  approval, what they declined and must not be asked again.
- Open questions waiting for the owner, never marked `ONLY HERE`.
- Dead ends: one line per approach tried and ruled out, `Tried <X>: failed because <Y> (<source> |
  ONLY HERE)`, or `none`. A rejected alternative goes here too. Manager run → point to its notes'
  `Dead ends:` line below, no second copy (notes not shortened → write them out here).
- The exact next step, its done condition, and the first command the new session runs to check the
  state (e.g. `git status`, a test).
- Manager run, whenever this conversation holds a run still open (until a final report leaves
  no decision batch open or the owner ends it): run id; the owner's model-strategy answer
  verbatim; the working-notes lines verbatim from
  `~/.claude/manager-runs/notes/${CLAUDE_SESSION_ID}.md` (the new session won't read it by itself),
  after the manager's `references/establish-state.md`, **Shortening the notes** (cloud: also give
  the owner the files `Earlier notes:` and `Taking over:` name, and one left unshortened, to attach
  with it; no such tool → copy the lines verbatim), or, with no id or no such file, as last
  stated in this conversation, marked `ONLY HERE` except open questions; phase in flight (PR, head
  SHA, review round, latest verdict, blockers); answered decisions and merge approvals (lines as
  above); each session-check recommendation and bracketed model-strategy item (vault, code map,
  Python, landing) and its answer; pending self-training records or a due retro. With an id, `sh
  "${CLAUDE_SKILL_DIR}/../manager/scripts/retro.sh" status` printing `on` and the run's record
  present → first append to it the `orchestrator --since <marker>` usage line and a `summary:` line
  (manager `references/run-record.md`, **Usage lines**). Then, only with an id, remove the active
  marker file and keep the notes file. The owner goes on with the run here after all → write the
  marker again first.
- Work outside any manager run that is half done, with enough to resume it.
- The language the owner wants used with them (`ONLY HERE`), e.g. Turkish.

## 3. New-session prompt

No prompt file: the prompt goes only into the reply (step 4). A cloud session is one where
`CLAUDE_CODE_REMOTE` is `true`; any other is local. Local → the prompt names the handoff file by
its full path; cloud → it refers to the attached handoff file, with no path.
Turkish, exactly, with `<FILE>` and `<X>` replaced: local → `Handoff dosyasını (<path>)`; cloud →
`Ekteki handoff dosyasını`.

"Bu oturum boyunca benimle Türkçe iletişim kur. Önce yüklü manager-plugin sürümünü tek satırla
söyle: oturum başındaki manager-plugin satırında geçen betik yolunda `skills` klasörünün yanındaki
`.claude-plugin/plugin.json`; satır yoksa `manager-plugin:second-opinion` skill'ini yalnızca
klasörünü öğrenmek için yükle, uygulama. `claude plugin list` ve depodaki sürüm sayılmaz.
Okuyamazsan söyle ve devam et. Sürüm <X> sürümünden eskiyse (sayı sayı karşılaştır) dur ve `devam`
dememi bekle. <FILE> baştan sona oku ve işe oradan devam et.
Handoff git, dosyalar ya da PR'larla çelişirse onlar geçerlidir; her çelişkiyi bana tek satırla
söyle. ONLY HERE ile işaretli maddeler benim girdimdir: yeniden sorma. Dead ends'teki yaklaşımları
yeni kanıt olmadan yeniden deneme. Bir manager run'ı varsa manager skill'inin 0. adımını (Establish
state) yürüt, sonra devam et; yoksa sıradaki adımı bana söyle ve onayımı bekle."

`<X>` = the newest version step 0 read (synced copy: the CLI install's, else the marketplace
copy's); step 0 skipped or nothing to compare → leave out the prompt's sentence with `<X>`. Never
put this session's plugin path in the prompt.

## 4. Hand over

Give the handoff file as a downloadable attachment (the session's file-sending tool, when it has
one) and its full path; no such tool → the path only, and in a cloud session also the handoff's full
contents before the fence, telling the owner to save them as a file and attach it. Then one line:
local → the owner need not attach the file, the new local session reads it from the path; cloud →
the owner must attach the handoff file, and any notes file given with it, to the new session's first
message. A claude.ai-synced
copy found older in step 0 → one more line: the new session loads that same old copy until
claude.ai syncs it. Never start the new session or send it this prompt yourself: the owner
does. End the reply with only the prompt inside a four-backtick fence, nothing after it.
