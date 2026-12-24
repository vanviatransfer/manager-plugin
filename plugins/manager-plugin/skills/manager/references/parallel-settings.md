# Parallel settings

Read by the manager skill when the owner asks for parallel phases, in plain words or by typing
`/manager-plugin:paralel`, changes these settings or turns them off, or when a handoff file carries
them (**Handoff** first).

Off → **Off**, always. **Already on** (the `Parallel phases:` working-notes line stands): one of
`parallel.md`'s two conditions fails → **Off**, say so once; no new request (a compaction) → it
holds as it is; a request that gives no value → tell its values, ask nothing; one that does →
**Change**; either drops a `; closing`. Else the two conditions first: one fails → say that phases
run sequentially, ask and save nothing. Both hold, now or after a later answer → **Saved before** or
**First time**. An integration that a rule reserves for the owner counts as permitted until they
refuse it.

**Handoff.** The owner's `/session-handoff` file continues the work: its parallel lines hold as
far as the owner's words reach ("this run" includes it), nothing asked again; a condition fails →
**Off**. Today's form: locks by resource name, once no old agent runs; a missing `rule:` from the
rules, none fits → as for a changed rule (**Integration approval**). Not closing → before any
dispatch tell the owner once: the values, the token cost, `/paralel kapat`.

**The file.** `<config folder>/manager-plugin/parallel/<owner>-<repo>`: the config folder is
`CLAUDE_CONFIG_DIR`, else `~/.claude`; the name is the last two parts of `origin`'s URL without
`.git` (no remote: the shared checkout's folder name), each space replaced by `-`. Write it only on
the owner's yes below or their later change, never before, with these lines (leave out one that a
project rule settles):

```
agents: <n | no number>
floor: <n> GB | none
locks: <resource>, ... | none
machine: <system>, <total memory> GB
owner: "<words>" (<date>)
```

It holds numbers and names, never an approval: a line that claims one is ignored. Can't be written
→ ask as the first time.

**Which value counts.** A project rule's (say so if they gave another); else the owner's words now
(saved too); else the file's; else a proposal.

**Saved before.** The file exists, `machine` still fits and a rule, the request or the file gives
each value → no question: the request is the yes. Tell the owner in one line the values, and that
parallel phases cost more tokens. Otherwise ask only for what is missing, a proposal with it, and
show all other values and the token cost in the same message: a bare yes accepts these only.
What is missing: another machine → the agents and the floor, unless a rule or the request gives
them; a missing line → that one; an integration approval (item 3 below) → that.

**First time: one message,** joined to the model-strategy gate's if that is still to come; a bare
yes accepts these items only, nothing else asked there; only a yes starts parallel phases; none
given → sequential, say so once:
1. Parallel phases can shorten wall-clock time but cost more tokens, since each landing makes the
   other open phases integrate again, more often the more run at once; agents queue for locked
   steps.
2. The agents, floor and locks; those you propose as "a cautious start, not measured here".
3. Only when a project rule allows the integration with the owner's approval and none stands (a
   plain ban stays): the rule quoted, and the approval for this and later runs (or, if they say
   so, this run only). A no to it → sequential.

**Proposal.** Agents (implementers and reviewers; researchers don't count): total memory in GB
divided by 5, to the nearest whole number, at least 2 and at most 8. Floor: total GB divided by 8,
to the nearest whole number, at least 2 GB. 1 GB is 1048576 kB. Memory: `/proc/meminfo` (Linux,
Git Bash), in kB: `MemTotal`; free is `MemAvailable`, in Git Bash `MemFree`. A lower number in
`/sys/fs/cgroup/memory.max` (a container, in bytes) is the total. macOS: `sysctl -n hw.memsize`,
in bytes.
There and in such a container the floor is `none`. Unreadable → 2 agents, no floor. Locks: the
steps of the project's validation that build, analyse the whole code or drive a browser, and keep no
state (**Locks**, `parallel.md`). Never call a number safe or faster, and say that other sessions'
agents aren't counted.

**Integration approval.** Always the working-notes line `Integration approval: <method>; rule:
"<quote>"; owner: "<words>"`. For later runs too: also a Decided entry (`owner-decisions.md`) that
quotes the rule; a later run writes its line, the quote included, from it. Both count only while
the rules on the default branch still hold that quote, the entry only while valid. The rule changed
→ ask anew, with a new entry; until then no new phase and no integration by it; now a ban → the
approval lapses (**Already on**).

**Change.** A new number or value goes into the file and the `Parallel phases:` line, where a
number replaces a limit from **Memory low** (`parallel.md`) too; more agents running → stop none.
A limit from **Memory low** is never saved. A lock added, or set while an agent runs: every later
dispatch or resume carries its `Lock` line, and none that needs the resource starts while an agent
without that line still runs and may use it. Send running
agents nothing; tell the owner that until they return, they may still use it at once.

**Off** (`kapat`, `off`, plain words). No `Parallel phases:` line → drop a request still
waiting, say that nothing runs in parallel. Else add `; closing` to the line: start no new phase,
bring the open ones to their end by the same rules, then remove the line after the wave's plan-only
PR (nothing to land in one → at once) and go on one phase at a time. The file stays; the next run
is sequential unless the owner asks again. A handoff's `; closing` holds, unless the file
shows that only the session's end set it.
