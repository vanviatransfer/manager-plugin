#!/usr/bin/env python3
"""stop_jobs: holds a plugin agent back once when it stops with its own shell job still running.

Usage:
  stop_jobs.py < the hook input

The logic of `hooks/stop-jobs.sh`, the plugin's SubagentStop hook. Measured on Claude Code 2.1.334
(Windows): a foreground agent's still-running shell job was killed about 0.4 s after it stopped;
its result never reached anyone. When an agent that runs in the background stops, its job goes on
instead, and the job's end wakes the agent after its report was sent
(https://code.claude.com/docs/en/tools-reference.md, "When a background command stops").
So when a manager-plugin agent (implementer, worker, reviewer, researcher, fallback) stops while a
`shell` job it started is `running` and `stop_hook_active` is false, this prints
`{"decision": "block", "reason": ...}`: what happens to the job in both cases; wait for it and
report its result first, or stop a helper. With `stop_hook_active` true (the agent was already held
back once) it allows the stop. Entries of type `subagent` (a background-dispatched agent lists
itself) never count.

Whose job: the input's `background_tasks` (`{"id": ..., "type": "shell", "status": "running",
"command": ..., "description": ...}`) is "scoped to the parent session, not the subagent"
(https://code.claude.com/docs/en/hooks.md, SubagentStop), and no field that names a job's owner is
documented. The agent's own transcript (`agent_transcript_path`) decides: a job is its own when a
tool result there holds the message that started it, or a structured `backgroundTaskId`. The
message is not documented; measured on 2.1.345-2.1.353 (Windows), at the start of a line in
transcripts:
  Command running in background with ID: <id>. ...
  Command was moved to the background (ID: <id>) after running for 180s. ...
  Command did not complete within its 600s timeout and was moved to the background (ID: <id>). ...
Only read from the strings of the 2.1.352 binary, not seen in a transcript:
  Command was manually backgrounded by user with ID: <id>. ...
  Command was moved to the background (ID: <id>) so that a message that arrived ...
Ownership that can't be determined (no readable transcript, a job without an id) counts as its own:
a needless wait costs less than a lost result.

Silent, exit 0: another agent type, no running shell task of its own, `stop_hook_active` true, any
parse error or exception. Standard library only (Python 3.8+); it writes nothing.
"""
import json
import os
import re
import sys

AGENTS = {"manager-plugin:" + name for name in ("implementer", "worker", "reviewer",
                                                 "researcher", "fallback")}
JOB_ID = re.compile(r"[A-Za-z0-9_-]+")
# The text between the start of a line and the job's id in a message that a job started. The line
# starts with `Command `, so one printed with a line number or a file name before it is none; no
# quote in it, so a quoted message is none.
START = re.compile(r"Command [^\"'`]*\bbackground(?:ed)?\b[^\"'`]*\bID:\s*")
MAX_START = 200  # characters of that text


def clean(text, limit=60):
    text = re.sub(r"[\x00-\x1f\x7f`]", "?", text)
    return text if len(text) <= limit else text[:limit] + "..."


def running_shells(data):
    tasks = data.get("background_tasks")
    if not isinstance(tasks, list):
        return []
    return [t for t in tasks if isinstance(t, dict) and t.get("type") == "shell"
            and t.get("status") == "running"]


def is_start(text, ident):
    """Whether a tool result's text holds the message that started the job `ident`."""
    at = text.find(ident)
    while at >= 0:
        line = text.rfind("\n", max(0, at - MAX_START), at) + 1
        if (line or at <= MAX_START) and START.fullmatch(text, line, at) \
                and not JOB_ID.match(text, at + len(ident)):
            return True
        at = text.find(ident, at + 1)
    return False


def starts(entry, ident):
    """Whether a transcript line's object records the start of the job `ident`."""
    if not isinstance(entry, dict) or entry.get("type") != "user":
        return False
    result, message = entry.get("toolUseResult"), entry.get("message")
    if isinstance(result, dict) and result.get("backgroundTaskId") == ident:
        return True
    blocks = message.get("content") if isinstance(message, dict) else None
    for block in blocks if isinstance(blocks, list) else ():
        if isinstance(block, dict) and block.get("type") == "tool_result":
            content = block.get("content")
            for part in content if isinstance(content, list) else [content]:
                text = part.get("text") if isinstance(part, dict) else part
                if isinstance(text, str) and is_start(text, ident):
                    return True
    return False


def own_jobs(jobs, path):
    """The jobs that the agent whose transcript is `path` started, and those it may have."""
    ids = {job["id"] for job in jobs
           if isinstance(job.get("id"), str) and JOB_ID.fullmatch(job["id"])}
    if not ids or not isinstance(path, str) or not os.path.isfile(path):
        return jobs
    missing = {ident: ident.encode("ascii") for ident in ids}
    try:
        with open(path, "rb") as fh:
            for line in fh:  # many MB: only a line that holds an id is parsed
                here = [ident for ident, raw in missing.items() if raw in line]
                if not here:
                    continue
                try:
                    entry = json.loads(line.decode("utf-8", "replace"))
                    here = [ident for ident in here if starts(entry, ident)]
                except (ValueError, RecursionError):  # a cut line: may be the start
                    pass
                for ident in here:
                    del missing[ident]
                if not missing:
                    break
    except OSError:
        return jobs
    return [job for job in jobs if job.get("id") not in list(missing)]


def reason(data):
    """The reason to hold the agent back, or None to let it stop."""
    if not isinstance(data, dict) or data.get("agent_type") not in AGENTS:
        return None
    if data.get("stop_hook_active") is not False:
        return None
    jobs = own_jobs(running_shells(data), data.get("agent_transcript_path"))
    if not jobs:
        return None
    names = []
    for job in jobs[:3]:
        what = job.get("command") or job.get("description") or "?"
        ident = job.get("id")
        names.append("`%s`%s" % (clean(str(what)), " (%s)" % clean(str(ident), 20)
                                 if ident else ""))
    more = " and %d more" % (len(jobs) - 3) if len(jobs) > 3 else ""
    return ("manager-plugin: your background job %s%s is still running: it is killed when you "
            "stop or, if you run in the background, ends later and wakes you after your report. "
            "Wait for it to finish, then put its result in your final report; stop a helper, such "
            "as a dev server, yourself."
            % (", ".join(names), more))


def main():
    try:
        text = reason(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace")))
    except Exception:  # never hold an agent back on a hook error
        return 0
    if text:
        print(json.dumps({"decision": "block", "reason": text}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
