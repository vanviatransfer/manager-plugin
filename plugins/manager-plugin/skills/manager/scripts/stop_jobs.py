#!/usr/bin/env python3
"""stop_jobs: holds a plugin agent back once when it stops with its own shell job still running.

Usage:
  stop_jobs.py < the hook input

The logic of `hooks/stop-jobs.sh`, the plugin's SubagentStop hook. Measured on Claude Code 2.1.334
(Windows): a SubagentStop input lists the stopping agent's background jobs in `background_tasks`
(`{"type": "shell", "status": "running", "command": ..., "description": ...}`), and a foreground
agent's still-running shell job was killed about 0.4 s after it stopped; its result never reached
anyone. So when a manager-plugin agent (implementer, worker, reviewer, researcher, fallback)
stops while a `shell` task of its list is `running` and `stop_hook_active` is false, this prints
`{"decision": "block", "reason": ...}`: the job is killed when the agent stops; wait for it (or
stop it with the task tool) and report its result first. With `stop_hook_active` true (the agent
was already held back once) it allows the stop. Entries of type `subagent` (a background-dispatched
agent lists itself) never count.

Silent, exit 0: another agent type, no running shell task, `stop_hook_active` true, any parse
error or exception. Standard library only (Python 3.8+); it writes nothing.
"""
import json
import re
import sys

AGENTS = {"manager-plugin:" + name for name in ("implementer", "worker", "reviewer",
                                                 "researcher", "fallback")}


def clean(text, limit=60):
    text = re.sub(r"[\x00-\x1f\x7f`]", "?", text)
    return text if len(text) <= limit else text[:limit] + "..."


def running_shells(data):
    tasks = data.get("background_tasks")
    if not isinstance(tasks, list):
        return []
    return [t for t in tasks if isinstance(t, dict) and t.get("type") == "shell"
            and t.get("status") == "running"]


def reason(data):
    """The reason to hold the agent back, or None to let it stop."""
    if not isinstance(data, dict) or data.get("agent_type") not in AGENTS:
        return None
    if data.get("stop_hook_active") is not False:
        return None
    jobs = running_shells(data)
    if not jobs:
        return None
    names = []
    for job in jobs[:3]:
        what = job.get("command") or job.get("description") or "?"
        ident = job.get("id")
        names.append("`%s`%s" % (clean(str(what)), " (%s)" % clean(str(ident), 20)
                                 if ident else ""))
    more = " and %d more" % (len(jobs) - 3) if len(jobs) > 3 else ""
    return ("manager-plugin: your background job %s%s is still running, and it is killed when you "
            "stop, so its result reaches no one. Wait for it to finish (or stop it with the task "
            "tool if it is no longer needed), then put its result in your final report."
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
