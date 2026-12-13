"""Time the plugin's hooks the way Claude Code starts them. A dev tool: not shipped in the
plugin, not run by unittest.

    python3 dev/bench_hooks.py [--root <plugin folder>] [-n 30] [--bash <bash>] [--only <regex>]

It reads <root>/hooks/hooks.json and runs each matching hook's command as `bash -c "<command>"`
with CLAUDE_PLUGIN_ROOT=<root>, the hook input on stdin, on fixed inputs (Bash `ls -la`,
`find .`, `git commit -m x`, a sleep-until loop, a SendMessage, SessionStart startup, resume,
clear and compact, SubagentStart, a reviewer's `git status` and `git checkout main`, SubagentStop
without and with a running shell job). Per hook: median, p95 and max wall time over N runs, one
at a time, and how many runs took over 10 s and over the hook's own hooks.json timeout. Per
input: the same for all its matching hooks started together (Claude Code runs them in
parallel); there a run counts as over the timeout when one of its hooks took longer than its own
timeout. --only keeps the inputs whose label the regex finds (e.g. `^Bash|startup`). The hooks
run in a throwaway git repository, with HOME, TMPDIR, TEMP and TMP in a throwaway folder, so they
read and write nothing of the user's; the folder is removed at the end. Point --root at another
checkout's plugins/manager-plugin to measure it (e.g. a `git worktree add` of the base commit).

--base <git rev> also extracts that commit's plugins/manager-plugin (`git archive`, into the
throwaway folder) and, per input, compares this root's matching hooks started together with the
base's started together and with the base's run one after another (their sum): e.g. the 1.0.5
PreToolUse dispatcher (tool-checks.sh) for a Bash call against the four hooks it replaced."""
import argparse
import io
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.normpath(os.path.join(HERE, "..", "plugins", "manager-plugin"))


def find_bash():
    """Git Bash on Windows (as Claude Code uses it; not WSL's System32 bash), else bash."""
    if os.name == "nt":
        git = shutil.which("git")
        if git:
            for rel in (("..", "bin", "bash.exe"), ("..", "..", "bin", "bash.exe")):
                cand = os.path.normpath(os.path.join(os.path.dirname(git), *rel))
                if os.path.isfile(cand):
                    return cand
    return shutil.which("bash")


def cases():
    """(label, event, matcher target, input) for each fixed input."""
    def tool(name, **tool_input):
        return {"hook_event_name": "PreToolUse", "tool_name": name, "tool_input": tool_input}
    def stop(tasks):
        return {"hook_event_name": "SubagentStop", "stop_hook_active": False, "agent_id": "a1",
                "agent_type": "manager-plugin:worker", "last_assistant_message": "done",
                "background_tasks": tasks}
    loop = "until [ -f done.txt ]; do sleep 5; done"
    reviewer = {"agent_id": "a1", "agent_type": "manager-plugin:reviewer"}
    return [
        ("Bash ls -la", "PreToolUse", "Bash", tool("Bash", command="ls -la")),
        ("Bash find .", "PreToolUse", "Bash", tool("Bash", command="find . -name '*.py'")),
        ("Bash git commit", "PreToolUse", "Bash", tool("Bash", command="git commit -m x")),
        ("Bash sleep loop", "PreToolUse", "Bash", tool("Bash", command=loop)),
        ("SendMessage", "PreToolUse", "SendMessage",
         tool("SendMessage", to="a1", message="continue")),
        ("SessionStart startup", "SessionStart", "startup",
         {"hook_event_name": "SessionStart", "source": "startup"}),
        ("SessionStart resume", "SessionStart", "resume",
         {"hook_event_name": "SessionStart", "source": "resume"}),
        ("SessionStart clear", "SessionStart", "clear",
         {"hook_event_name": "SessionStart", "source": "clear"}),
        ("SessionStart compact", "SessionStart", "compact",
         {"hook_event_name": "SessionStart", "source": "compact"}),
        ("SubagentStart", "SubagentStart", "worker",
         {"hook_event_name": "SubagentStart", "agent_id": "a1",
          "agent_type": "manager-plugin:worker"}),
        ("Bash git status (reviewer)", "PreToolUse", "Bash",
         dict(tool("Bash", command="git status"), **reviewer)),
        ("Bash git checkout (reviewer)", "PreToolUse", "Bash",
         dict(tool("Bash", command="git checkout main"), **reviewer)),
        ("SubagentStop, no job", "SubagentStop", "worker", stop([])),
        ("SubagentStop, a running job", "SubagentStop", "worker",
         stop([{"id": "b1", "type": "shell", "status": "running", "command": "sleep 40"}])),
    ]


def matching(config, event, target):
    """(command, timeout s) of hooks.json's entries for `event` whose matcher takes `target`
    (Claude Code's default command timeout, 600 s, when the entry names none)."""
    out = []
    for entry in config.get("hooks", {}).get(event, []):
        matcher = entry.get("matcher", "")
        if matcher in ("", "*") or re.fullmatch(matcher, target):
            out += [(h["command"], h.get("timeout", 600)) for h in entry.get("hooks", [])
                    if h.get("type") == "command"]
    return out


def short(command):
    """`<script>.sh [arg]` from a hook command."""
    m = re.search(r'hooks/([\w.-]+\.sh)"?\s*(.*)$', command)
    return (m.group(1) + (" " + m.group(2) if m.group(2) else "")) if m else command


def run_once(bash, commands, data, env, cwd):
    """(wall seconds, [seconds per command]) to run `commands` together, each fed `data`; one
    thread per process takes its end time, so a slow one doesn't delay the others' times."""
    payload = json.dumps(data).encode()
    start = time.perf_counter()
    procs = [subprocess.Popen([bash, "-c", c], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, env=env, cwd=cwd) for c in commands]
    ends = [None] * len(procs)

    def wait(i):
        procs[i].wait()
        ends[i] = time.perf_counter() - start
    threads = [threading.Thread(target=wait, args=(i,)) for i in range(len(procs))]
    for t in threads:
        t.start()
    for p in procs:
        try:
            p.stdin.write(payload)
            p.stdin.close()
        except OSError:
            pass
    for t in threads:
        t.join()
    return time.perf_counter() - start, ends


def extract(rev, scratch):
    """The plugin folder of commit `rev` (this repository's plugins/manager-plugin), extracted
    under `scratch`."""
    top = os.path.normpath(os.path.join(HERE, ".."))
    tar = subprocess.run(["git", "-C", top, "archive", "--format=tar", rev,
                          "plugins/manager-plugin"], check=True, capture_output=True).stdout
    dest = os.path.join(scratch, "base")
    with tarfile.open(fileobj=io.BytesIO(tar)) as archive:
        if sys.version_info >= (3, 12):
            archive.extractall(dest, filter="data")
        else:
            archive.extractall(dest)
    return os.path.join(dest, "plugins", "manager-plugin").replace("\\", "/")


def serial(bash, commands, data, env, cwd):
    """Wall seconds to run `commands` one after another (the sum of their times)."""
    return sum(run_once(bash, [c], data, env, cwd)[0] for c in commands)


def writable(func, path, _exc):
    """rmtree's onexc (onerror before 3.12): git's read-only object files on Windows."""
    os.chmod(path, 0o700)
    func(path)


def stats(times, over):
    """median, p95 and max in ms, runs over 10 s, and `over` (the runs over the timeout)."""
    ordered = sorted(times)
    p95 = ordered[min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))]
    return (statistics.median(ordered) * 1000, p95 * 1000, ordered[-1] * 1000,
            sum(1 for t in times if t > 10), over)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=DEFAULT_ROOT, help="plugin folder (has hooks/hooks.json)")
    ap.add_argument("-n", type=int, default=30, help="runs per hook and per input (30)")
    ap.add_argument("--bash", default=None, help="bash to start the commands with")
    ap.add_argument("--only", default=None, help="regex: keep the inputs whose label it finds")
    ap.add_argument("--base", default=None,
                    help="git rev: compare with that commit's hooks (together and one by one)")
    args = ap.parse_args(argv)
    if args.n < 1:
        ap.error("-n must be 1 or more")
    root = os.path.abspath(args.root).replace("\\", "/")
    bash = args.bash or find_bash()
    if not bash:
        ap.error("no bash found; pass --bash")
    with open(os.path.join(root, "hooks", "hooks.json"), encoding="utf-8") as fh:
        config = json.load(fh)
    scratch = tempfile.mkdtemp(prefix="bench-hooks-")
    try:
        repo = os.path.join(scratch, "repo")
        home = os.path.join(scratch, "home")
        tmp = os.path.join(scratch, "tmp")
        for d in (repo, home, tmp):
            os.makedirs(d)
        subprocess.run(["git", "init", "-q", repo], check=False)
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=root, CLAUDE_PROJECT_DIR=repo, HOME=home,
                   USERPROFILE=home,
                   TMPDIR=tmp, TEMP=tmp, TMP=tmp, PYTHONDONTWRITEBYTECODE="1")
        print("root: %s | bash: %s | runs: %d" % (root, bash, args.n))
        print()
        head = "median ms | p95 ms | max ms | > 10 s | > timeout |"
        print("| input | hook | timeout s | " + head)
        print("|---|---|---:|---:|---:|---:|---:|---:|")
        events = []
        for label, event, target, data in cases():
            if args.only and not re.search(args.only, label):
                continue
            hooks = matching(config, event, target)
            if not hooks:
                continue
            base = dict(data, cwd=repo, transcript_path=os.path.join(home, "t", "s.jsonl"))
            for c, limit in hooks:
                times = [run_once(bash, [c], dict(base, session_id="s%d" % i), env, repo)[0]
                         for i in range(args.n)]
                over = sum(1 for t in times if t > limit)
                print("| %s | %s | %s | %.0f | %.0f | %.0f | %d | %d |"
                      % ((label, short(c), limit) + stats(times, over)))
            runs = [run_once(bash, [c for c, _ in hooks], dict(base, session_id="p%d" % i), env,
                             repo) for i in range(args.n)]
            over = sum(1 for _, ends in runs
                       if any(e > limit for e, (_, limit) in zip(ends, hooks)))
            events.append((label, len(hooks)) + stats([wall for wall, _ in runs], over))
        print()
        print("| input (all matching hooks in parallel) | hooks | " + head)
        print("|---|---:|---:|---:|---:|---:|---:|")
        for row in events:
            print("| %s | %d | %.0f | %.0f | %.0f | %d | %d |" % row)
        if args.base:
            compare(args, bash, config, extract(args.base, scratch), env, repo, home)
    finally:
        if sys.version_info >= (3, 12):
            shutil.rmtree(scratch, onexc=writable)
        else:
            shutil.rmtree(scratch, onerror=writable)
    return 0


def compare(args, bash, config, base_root, env, repo, home):
    """Per input: this root's matching hooks together, the base's together, the base's one by
    one; median, p95 and max ms of each, runs in turn so both see the same machine load."""
    with open(os.path.join(base_root, "hooks", "hooks.json"), encoding="utf-8") as fh:
        base_config = json.load(fh)
    base_env = dict(env, CLAUDE_PLUGIN_ROOT=base_root)
    print()
    print("base: %s (%s) | runs: %d" % (args.base, base_root, args.n))
    print()
    print("| input | hooks head/base | head together median/p95/max ms | "
          "base together median/p95/max ms | base one by one (sum) median/p95/max ms |")
    print("|---|---:|---:|---:|---:|")
    for label, event, target, data in cases():
        if args.only and not re.search(args.only, label):
            continue
        head = [c for c, _ in matching(config, event, target)]
        base = [c for c, _ in matching(base_config, event, target)]
        if not head or not base:
            continue
        base_data = dict(data, cwd=repo, transcript_path=os.path.join(home, "t", "s.jsonl"))
        times = {"head": [], "together": [], "sum": []}
        for i in range(args.n):
            times["head"].append(run_once(bash, head, dict(base_data, session_id="h%d" % i), env,
                                          repo)[0])
            times["together"].append(run_once(bash, base, dict(base_data, session_id="b%d" % i),
                                              base_env, repo)[0])
            times["sum"].append(serial(bash, base, dict(base_data, session_id="c%d" % i),
                                       base_env, repo))
        cells = ["%.0f / %.0f / %.0f" % stats(times[k], 0)[:3] for k in ("head", "together", "sum")]
        print("| %s | %d/%d | %s |" % (label, len(head), len(base), " | ".join(cells)))


if __name__ == "__main__":
    sys.exit(main())
