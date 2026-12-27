#!/usr/bin/env python3
"""session_record: a session record for work outside a manager run, for the manager-retro skill.

Usage:
  session_record.py hook < the SubagentStop hook input
  session_record.py outcome [--session SID] [--cwd DIR] consult AGENT --agreed yes|no
                    --reconcile changed|unchanged --owner session|consult|other|pending
  session_record.py outcome [--session SID] [--cwd DIR] research AGENT --ideas N --adopted N
                    --result adopted|later|skipped

Since plugin 1.0.10. Sessions that run worker, reviewer, researcher and second-opinion loops
without a manager run keep a record too, beside the run records:
`~/.claude/manager-runs/<YYYY-MM-DD>-<repo>-S<first 8 chars of the session id>.md` (the folder the
run records and run markers use; `<repo>`: the folder name of the git top level of the input's
`cwd`, found by walking up to a `.git`, else of `cwd`; the date is the file's creation date, and
later appends go to the existing file of that S-id; the retro counts one task per agent id, its
last `task` line, except a consult agent, whose `consult` and `reconcile` lines count apart).
A new file starts with
`# <repo> S<id8> · session <full session id> · plugin <version> · session record` (the full id
since 1.0.12, for `usage.py <session id> orchestrator`) and two column lines:
`task | agent | role | verdict | blockers` and the run record's `usage` column line.

`hook` (`hooks/session-record.sh`, a SubagentStop hook) acts only when all hold: the retro switch
is on (as `retro.sh` reads it: `MANAGER_RETRO` on/off overrides, else the flag file
`manager-plugin/retro` under `$CLAUDE_CONFIG_DIR`, else `~/.claude`); `agent_type` is
`manager-plugin:worker`, `reviewer`, `researcher` or `fallback` (not the implementer: manager
phases have their own record); the session id is a valid id; the session has no manager-run
marker (`~/.claude/manager-runs/active/<session_id>`); and `stop_jobs.py` does not hold this stop
back (a running shell job and `stop_hook_active` false: the agent stops again later, and that stop
writes the lines). Then it appends, in one locked write, the
agent's `usage` line (`usage.py` in-process for session_id and agent_id; a later line of the same
agent is just appended: the retro takes an agent's last line) and
`task | <agent_id> | <role> | <verdict> | <n>`. The verdict comes from the agent's final message
(`last_assistant_message`; when it has no verdict line, the `message` input of the agent's last
`SubagentHandback` tool call. With no `last_assistant_message`, the newest assistant text or
`SubagentHandback` message in `agent_transcript_path` that has a verdict line wins. The
transcript is read back only to the agent's latest prompt (a coordinator's resume message is
one, a system notification such as a task notification is not), so a resumed agent never
re-records an earlier round's verdict): the first line `VERDICT: <v>` (PASS, PASS WITH NOTES or
CHANGES REQUIRED; label and value in any case), else `Reconcile verdict: ...` (`reconcile`:
second-opinion step 4 asks for it) or `Verdict: ...` (`consult`; `verdict:` too; an all-caps
label with another value is a malformed review's: `none`; a consult whose verdict starts with
PASS or CHANGES REQUIRED reads as a review), else `none`. `Open: <n>` on the first line that is
not blank (`final-check`: the final-check skill's critic) wins over all of these but a later
all-caps `VERDICT: <v>`. Markdown around the label counts too (`**VERDICT:**`,
`**Verdict: PASS**`, `**Verdict**:`); `<n>` counts the `B<digits>.` blocker lines, for
`final-check` its open items. A final check with a line `Steps gone through` is the skill's trial
of finished instructions (`final-check-trial`, its findings).
Nothing else of the message is stored. A missing
field reads `unknown`. It prints nothing and exits 0 on any input or error.

`outcome` appends `outcome | consult | <agent> | agreed <yes|no> | reconcile <changed|unchanged>
| owner <choice>` or `outcome | research | <agent> | ideas <n> | adopted <n> | result <r>`
(numbers and fixed words only), creating the file as above. `--session` defaults to
`$CLAUDE_SESSION_ID`, `--cwd` to the current folder. Switch off, no valid session id, or a
manager-run marker for the session (the outcome then belongs in the run record): a stderr note,
nothing written, exit 0. Exit 2: a usage error; 3: a file error. Standard library only.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # beside it, also under `-I`
import record_check  # noqa: E402
import record_row  # noqa: E402
import stop_jobs  # noqa: E402
import usage  # noqa: E402

AGENTS = {"manager-plugin:" + name: name
          for name in ("worker", "reviewer", "researcher", "fallback")}
TASK_COLUMNS = "task | agent | role | verdict | blockers"
REVIEW = re.compile(
    r"^[\s>*_`#-]*VERDICT[*_`]*:[\s*_`]*(PASS WITH NOTES|CHANGES REQUIRED|PASS)\b", re.I)
RECONCILE = re.compile(r"^[\s>*_`#-]*Reconcile verdict[*_`]*:", re.I)
CONSULT = re.compile(r"^[\s>*_`#-]*[Vv]erdict[*_`]*:")  # an all-caps label is a review's
CHECK = re.compile(r"^[\s>*_`#-]*Open[*_`]*:[\s*_`]*(\d+)\b")  # a final check's first line
TRIAL = re.compile(r"^[\s>*_`#-]*Steps gone through\b", re.I | re.M)  # in trial-brief.md's Answer
HANDBACK = "SubagentHandback"
BLOCKER = re.compile(r"^[\s>*_`#-]*B\d+\.")
TAIL = 4 * 1024 * 1024  # the transcript's last bytes read for its final message


def home():
    return os.environ.get("HOME") or os.path.expanduser("~")


def retro_on():
    """The retro switch, as `retro.sh status` reads it."""
    setting = os.environ.get("MANAGER_RETRO", "").lower()
    if setting in ("on", "off"):
        return setting == "on"
    config = os.environ.get("CLAUDE_CONFIG_DIR") or (
        os.path.join(home(), ".claude") if home() else "")
    return bool(config) and os.path.exists(os.path.join(config, "manager-plugin", "retro"))


def runs_dir():
    return os.path.join(home(), ".claude", "manager-runs")


def repo_name(cwd):
    """The folder name of the git top level above `cwd`, else of `cwd`, as one safe word."""
    if not isinstance(cwd, str) or not cwd:
        return "unknown"
    path = os.path.abspath(cwd)
    probe = path
    while True:
        if os.path.exists(os.path.join(probe, ".git")):
            path = probe
            break
        parent = os.path.dirname(probe)
        if parent == probe:
            break
        probe = parent
    return usage.tag(os.path.basename(path.rstrip("\\/")))


def short_id(session):
    if isinstance(session, str) and usage.NAME.fullmatch(session):
        return session[:8]
    return "unknown"


def verdict_of(text):
    """(verdict, blocker count) of an agent's final message."""
    verdict, blockers = "none", 0
    check = CHECK.match((text or "").lstrip())
    for line in (text or "").splitlines():
        if verdict == "none":
            found = REVIEW.match(line)
            if check:  # a later `Verdict:` or `Reconcile verdict:` line is a quote, not its answer
                if found and "VERDICT" in line[:found.start(1)]:
                    verdict = " ".join(found.group(1).upper().split())
            elif found:
                verdict = " ".join(found.group(1).upper().split())
            elif RECONCILE.match(line):
                verdict = "reconcile"
            elif CONSULT.match(line):
                verdict = "consult"
        if BLOCKER.match(line):
            blockers += 1
    if check and verdict == "none":  # its number of open items stands in the blockers column
        return "final-check-trial" if TRIAL.search(text) else "final-check", int(check.group(1))
    return verdict, blockers


def contents(path):
    """(type, content, record) of each user or assistant record in a transcript file's last
    bytes, newest first."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - TAIL))
            data = fh.read().decode("utf-8", "replace")
    except (OSError, TypeError, ValueError):
        return
    for line in reversed(data.splitlines()):
        try:
            record = json.loads(line)
            kind = record.get("type")
            if kind not in ("user", "assistant"):
                continue
            content = record["message"]["content"]
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        yield kind, content, record


def prompt(content, record=None):
    """True for a user record that starts a round: one with text (not only tool results) that is
    not a system notification, an `isMeta` record (a task notification) whose `origin.kind` is
    not `coordinator` (a coordinator's resume message is `isMeta` too and starts a round)."""
    if isinstance(record, dict) and record.get("isMeta"):
        origin = record.get("origin")
        if not (isinstance(origin, dict) and origin.get("kind") == "coordinator"):
            return False
    if isinstance(content, str):
        return True
    return isinstance(content, list) and any(
        isinstance(part, dict) and part.get("type") == "text" for part in content)


def round_parts(path):
    """("text", <text>) and ("handback", <SubagentHandback message>) of the agent's latest round
    (the records after its latest prompt) in a transcript file, newest first."""
    for kind, content, record in contents(path):
        if kind == "user":
            if prompt(content, record):
                return
            continue
        if isinstance(content, str):
            if content:
                yield "text", content
            continue
        if not isinstance(content, list):
            continue
        for part in reversed(content):
            if isinstance(part, dict) and part.get("type") == "tool_use" \
                    and part.get("name") == HANDBACK and isinstance(part.get("input"), dict) \
                    and isinstance(part["input"].get("message"), str):
                yield "handback", part["input"]["message"]
        texts = [part.get("text", "") for part in content if isinstance(part, dict)
                 and part.get("type") == "text"]
        if any(texts):
            yield "text", "\n".join(texts)


def last_text(path):
    """The last assistant text of the agent's latest round in a transcript file, or ''."""
    return next((value for kind, value in round_parts(path) if kind == "text"), "")


def last_handback(path):
    """The `message` input of the agent's last `SubagentHandback` tool call in its latest round,
    or ''."""
    return next((value for kind, value in round_parts(path) if kind == "handback"), "")


def transcript_verdict(path):
    """(verdict, blockers) of the agent's latest round: its newest text or handback with a
    verdict line; else the last text's blockers (the handback's when there is no text)."""
    for _, value in round_parts(path):
        found = verdict_of(value)
        if found[0] != "none":
            return found
    return verdict_of(last_text(path) or last_handback(path))


def record_path(folder, session, cwd):
    """The session's existing record (by its S-id), else a new name dated today."""
    sid = short_id(session)
    found = sorted(glob.glob(os.path.join(glob.escape(folder), "[0-9]*-S%s.md" % sid)))
    if found:
        return found[0], None
    repo = repo_name(cwd)
    name = "%s-%s-S%s.md" % (datetime.date.today().isoformat(), repo, sid)
    full = session if sid != "unknown" else "unknown"
    header = "# %s S%s · session %s · plugin %s · session record" % (
        repo, sid, full, record_row.running_version() or "unknown")
    return os.path.join(folder, name), header


def write(session, cwd, lines):
    """Appends the lines to the session's record in one write under a lock; returns its path."""
    folder = runs_dir()
    os.makedirs(folder, exist_ok=True)
    with record_row.Lock(os.path.join(folder, "S%s" % short_id(session))):
        path, header = record_path(folder, session, cwd)
        text = record_row.read_record(path)
        if not text:
            lines = [header or "# unknown · session record", TASK_COLUMNS,
                     record_check.COLUMNS[1]] + list(lines)
        chunk = ("" if not text or text.endswith("\n") else "\n") + "".join(
            line + "\n" for line in lines)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, chunk.encode("utf-8"))
        finally:
            os.close(fd)
    return path


def usage_line(session, agent, kind):
    """The agent's `usage` line, or None without both ids."""
    if not (isinstance(session, str) and usage.NAME.fullmatch(session)
            and usage.NAME.fullmatch(agent)):
        return None
    try:
        name, found, totals = usage.rows(session, [agent])[0]
        big = usage.large(usage.paths(session, agent))
        return usage.render(name, found or kind, totals, big=big)
    except Exception:  # degrade, never fail
        return usage.render(agent, kind, None)


def manager_run(session):
    return isinstance(session, str) and usage.NAME.fullmatch(session) is not None and \
        os.path.exists(os.path.join(runs_dir(), "active", session))


def hook(data):
    """Writes the stopped agent's lines when the rules in the docstring hold."""
    if not isinstance(data, dict) or data.get("agent_type") not in AGENTS or not retro_on():
        return
    session = data.get("session_id")
    if short_id(session) == "unknown" or manager_run(session) or stop_jobs.reason(data):
        return
    kind = AGENTS[data["agent_type"]]
    agent = data.get("agent_id")
    agent = agent if isinstance(agent, str) and usage.NAME.fullmatch(agent) else "unknown"
    message = data.get("last_assistant_message")
    path = data.get("agent_transcript_path")
    if not isinstance(message, str) or not message.strip():
        verdict, blockers = transcript_verdict(path)
    else:
        verdict, blockers = verdict_of(message)
        if verdict == "none":  # a report handed back as the input of a SubagentHandback call
            found = verdict_of(last_handback(path))
            if found[0] != "none":
                verdict, blockers = found
    lines = [usage_line(session, agent, kind) if agent != "unknown" else None,
             "task | %s | %s | %s | %d" % (agent, kind, verdict, blockers)]
    write(session, data.get("cwd"), [line for line in lines if line])


def count(text):
    if not text.isdigit():
        raise argparse.ArgumentTypeError("not a whole number: %r" % text)
    return int(text)


def ident(text):
    if not usage.NAME.fullmatch(text):
        raise argparse.ArgumentTypeError("not an id: %r" % text)
    return text


def outcome(argv):
    ap = argparse.ArgumentParser(prog="session_record.py outcome",
                                 description="Append a consult or research outcome line.")
    ap.add_argument("--session", type=ident, default=None)
    ap.add_argument("--cwd", default=None)
    kinds = ap.add_subparsers(dest="kind", required=True)
    consult = kinds.add_parser("consult")
    consult.add_argument("agent", type=ident)
    consult.add_argument("--agreed", choices=("yes", "no"), required=True)
    consult.add_argument("--reconcile", choices=("changed", "unchanged"), required=True)
    consult.add_argument("--owner", choices=("session", "consult", "other", "pending"),
                         required=True)
    research = kinds.add_parser("research")
    research.add_argument("agent", type=ident)
    research.add_argument("--ideas", type=count, required=True)
    research.add_argument("--adopted", type=count, required=True)
    research.add_argument("--result", choices=("adopted", "later", "skipped"), required=True)
    args = ap.parse_args(argv)
    session = args.session or os.environ.get("CLAUDE_SESSION_ID", "")
    if not retro_on():
        print("session_record.py: the retro switch is off: nothing written", file=sys.stderr)
        return 0
    if short_id(session) == "unknown":
        print("session_record.py: no valid session id: nothing written", file=sys.stderr)
        return 0
    if manager_run(session):
        print("session_record.py: a manager run is active in this session: nothing written; "
              "note the outcome in the run record", file=sys.stderr)
        return 0
    if args.kind == "consult":
        line = "outcome | consult | %s | agreed %s | reconcile %s | owner %s" % (
            args.agent, args.agreed, args.reconcile, args.owner)
    else:
        line = "outcome | research | %s | ideas %d | adopted %d | result %s" % (
            args.agent, args.ideas, args.adopted, args.result)
    try:
        path = write(session, args.cwd or os.getcwd(), [line])
    except OSError as error:
        print("session_record.py: %s" % error, file=sys.stderr)
        return 3
    print("appended to %s: %s" % (path, line))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["hook"]:
        try:
            hook(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace")))
        except Exception:  # a hook never fails: no output, exit 0
            pass
        return 0
    if argv[:1] == ["outcome"]:
        return outcome(argv[1:])
    print("usage: session_record.py hook < input | outcome ...", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
