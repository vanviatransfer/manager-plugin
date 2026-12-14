"""manager-plugin: the PreToolUse checks for Bash, PowerShell, Glob and Grep in one Python process.
Started by tool-checks.sh (never by Claude Code directly) with the names of the checks its sh
prefilters kept, in this order: commit (codemap.py claude-hook), nudge (search_nudge.py), scan
(scan_guard.py), poll (poll_hint.py). Each check runs in this process, fed the same stdin, as its
own script ran until 1.0.4; a check that crashes takes no other one down.

Output for tool-checks.sh: exit 2 and the first blocking check's line on stdout (later checks
don't run, so their once-per-session blocks are not used up); else exit 0 and the notices
(the scan guard's timeout hint), as one JSON line; exit 3 instead of 0 when the scan guard
could not run (tool-checks.sh then runs its sh fallback). A guard check (commit, scan, poll) that
crashes leaves the python-owed marker, as find-python.sh does for a guard whose Python fails.

Without --any-tool a check runs only for the tools its old hooks.json matcher named. A check or
the whole Python part (timed from this module's import, so not the sh, the Python lookup or the
interpreter's start) that takes over 2 s appends one line (UTC time, check, milliseconds, tool)
to $CLAUDE_PLUGIN_DATA/hook-timing.log, which keeps its last 200 lines; a check's line is written
as soon as it returns. A watchdog (a daemon timer, WATCH_S after the import) writes one
`<check> still running` line for a check that has not returned by then, so a call Claude Code
kills at its 30 s timeout can leave that line. Standard library only."""
import time

START = time.perf_counter()

import contextlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, "..", "skills", "code-map", "scripts")
MANAGER = os.path.join(HERE, "..", "skills", "manager", "scripts")
# check: the tools its old hooks.json matcher named
TOOLS = {"commit": ("Bash",), "nudge": ("Bash", "Grep", "Glob"),
         "scan": ("Bash", "PowerShell", "Glob", "Grep"), "poll": ("Bash", "PowerShell")}
GUARDS = ("commit", "scan", "poll")
SLOW_MS = 2000
KEEP = 200
TIMING = "hook-timing.log"
WATCH_S = 25  # under the hook's 30 s timeout


def commit(python):
    import codemap
    return codemap.main(["claude-hook", "--python", python or "python3"])


def nudge(_python):
    import search_nudge
    return search_nudge.main()


def scan(_python):
    import scan_guard
    return scan_guard.main([])


def poll(_python):
    import poll_hint
    return poll_hint.main()


# check: (function, the stream its old wrapper read, the prefix of a blocking line)
CHECKS = {"commit": (commit, "err", "codemap:"), "nudge": (nudge, "err", "manager-plugin:"),
          "scan": (scan, "out", "manager-plugin:"), "poll": (poll, "err", "manager-plugin:")}


def call(func, raw, python):
    """(exit status, stdout, stderr) of one check run in this process on stdin bytes `raw`; an
    exception is status 1, as an uncaught one in its own process was."""
    enc = getattr(sys.__stdin__, "encoding", None) or "utf-8"
    errors = getattr(sys.__stdin__, "errors", None) or "strict"
    out, err = io.StringIO(), io.StringIO()
    saved = sys.stdin
    sys.stdin = io.TextIOWrapper(io.BytesIO(raw), encoding=enc, errors=errors)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                status = func(python)
            except SystemExit as e:
                status = e.code
                if status is not None and not isinstance(status, int):
                    print(status, file=sys.stderr)
                    status = 1
            except Exception:
                status = 1
    finally:
        sys.stdin = saved
    return (status or 0), out.getvalue(), err.getvalue()


def owe():
    """A guard's check did not run: the marker find-python.sh's mp_owe leaves (never fails)."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    if not data or not os.path.isdir(data):
        return
    if os.path.isfile(os.path.join(data, "python-owed-shown")):
        return
    try:
        with open(os.path.join(data, "python-owed"), "a", encoding="utf-8"):
            pass
    except OSError:
        pass


def record(rows):
    """Append (check, ms, tool) rows to the timing log under CLAUDE_PLUGIN_DATA, keeping the last
    KEEP lines; silent when unset or unwritable."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    if not rows or not data or not os.path.isdir(data):
        return
    path = os.path.join(data, TIMING)
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    lines = ["%s\t%s\t%d\t%s\n" % (now, name, ms, tool) for name, ms, tool in rows]
    try:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                old = fh.readlines()
        except FileNotFoundError:
            old = []
        keep = (old + lines)[-KEEP:]
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.writelines(keep)
    except OSError:
        pass


class Watch:
    """Writes the timing lines, the per-check ones from the main thread and the watchdog's from
    its timer thread, one at a time; the watchdog writes nothing once the run has ended."""

    def __init__(self, tool):
        self.tool, self.name, self.began, self.done = tool, None, START, False
        self.lock = threading.Lock()
        self.timer = threading.Timer(max(0.0, WATCH_S - (time.perf_counter() - START)),
                                     self.fire)
        self.timer.daemon = True
        self.timer.start()

    def enter(self, name):
        with self.lock:
            self.name, self.began = name, time.perf_counter()

    def record(self, rows):
        with self.lock:
            record(rows)

    def fire(self):
        with self.lock:
            if self.done or self.name is None:
                return
            ms = int((time.perf_counter() - self.began) * 1000)
            record([("%s still running" % self.name, ms, self.tool)])

    def end(self):
        with self.lock:
            self.done = True
        self.timer.cancel()


def tool_of(raw):
    """The input's tool name, cut to letters, digits and _ (it goes in the timing log), or None."""
    try:
        name = json.loads(raw.decode("utf-8", "replace")).get("tool_name")
    except Exception:
        return None
    if not isinstance(name, str):
        return None
    return "".join(c for c in name if c.isalnum() or c in "_-")[:40] or None


def notices(texts):
    """One JSON line for the checks' PreToolUse notices: the only one as it was, or their
    additionalContext joined, in check order."""
    if len(texts) == 1:
        return texts[0]
    parts = []
    for text in texts:
        try:
            parts.append(json.loads(text)["hookSpecificOutput"]["additionalContext"])
        except Exception:
            continue
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                              "additionalContext": "\n\n".join(parts)}})


def main(argv):
    any_tool = "--any-tool" in argv
    names = [a for a in argv if a in CHECKS]
    raw = sys.stdin.buffer.read()
    tool = tool_of(raw)
    python = os.environ.get("CODEMAP_NUDGE_PYTHON")
    for folder in (CODE, MANAGER):
        sys.path.insert(0, os.path.normpath(folder))
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except AttributeError:
            pass
    watch = Watch(tool or "-")
    try:
        found, code, block = run(names, raw, tool, python, any_tool, watch)
        total = int((time.perf_counter() - START) * 1000)
        if total > SLOW_MS:
            watch.record([("dispatch", total, tool or "-")])
    finally:
        watch.end()
    if block is not None:
        sys.stdout.write(block + "\n")
        return 2
    if found:
        sys.stdout.write(notices(found) + "\n")
    return code


def run(names, raw, tool, python, any_tool, watch):
    """Run the checks in order: (notices, exit code, blocking line or None). A slow check's
    timing line is written as soon as it returns."""
    found, code, block = [], 0, None
    for name in names:
        if not any_tool and tool is not None and tool not in TOOLS[name]:
            continue
        func, stream, prefix = CHECKS[name]
        watch.enter(name)
        status, out, err = call(func, raw, python)
        ms = int((time.perf_counter() - watch.began) * 1000)
        watch.enter(None)
        if ms > SLOW_MS:
            watch.record([(name, ms, tool or "-")])
        text = (out if stream == "out" else err).rstrip("\n")
        if status == 2 and text.startswith(prefix):
            block = text
            break
        if status == 0:
            if stream == "out" and text.startswith('{"hookSpecificOutput"'):
                found.append(text)
            continue
        if name in GUARDS:
            owe()
        if name == "scan":
            code = 3
    return found, code, block


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
