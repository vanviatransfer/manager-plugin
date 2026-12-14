"""Tests for tool-checks.sh and tool_checks.py (1.0.5): the one PreToolUse entry for Bash,
PowerShell, Glob and Grep that runs the commit check, the search nudge, the scan guard and the
polling hint (four hooks until 1.0.4) in one sh and one Python. The checks themselves are
tested through their thin wrappers (codemap-commit-check.sh, codemap-search-nudge.sh,
scan-guard.sh, poll-hint.sh); these tests hold what the merge adds: the tool each check runs for,
the block order, a crashing check that takes no other down, and the timing record.
python3 -m unittest discover -s <this folder>"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.normpath(os.path.join(HERE, ".."))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(HERE))  # portability.py, in the plugin folder
import portability  # noqa: E402
sys.path.insert(0, HERE)
import tool_checks  # noqa: E402
from test_prefer_plugin_agents import CODEMAP, ENV  # noqa: E402

needs_sh = unittest.skipUnless(shutil.which("sh"), "needs sh")
OLD = ("codemap-commit-check.sh", "codemap-search-nudge.sh", "scan-guard.sh", "poll-hint.sh")


class EntryTest(unittest.TestCase):
    def test_one_entry_for_the_shell_and_search_tools(self):
        with open(os.path.join(HERE, "hooks.json"), encoding="utf-8") as fh:
            pre = json.load(fh)["hooks"]["PreToolUse"]
        mine = [e for e in pre if any(t in e["matcher"].split("|")
                                      for t in ("Bash", "PowerShell", "Glob", "Grep"))]
        self.assertEqual(len(mine), 1)
        self.assertEqual(mine[0]["matcher"], "Bash|PowerShell|Glob|Grep")
        hook = mine[0]["hooks"]
        self.assertEqual(len(hook), 1)
        self.assertEqual(hook[0]["command"], 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/tool-checks.sh"')
        # the commit check's 30 s; the nudge, scan and poll checks had 10 s each until 1.0.4
        self.assertEqual(hook[0]["timeout"], 30)
        self.assertEqual(hook[0].get("onFailure"), "continue")
        for key in ("async", "asyncRewake", "if"):
            self.assertNotIn(key, hook[0])
        text = json.dumps(pre)
        for name in OLD:
            self.assertNotIn(name, text)

    def test_the_checks_and_their_tools_as_the_old_matchers(self):
        self.assertEqual(list(tool_checks.CHECKS), ["commit", "nudge", "scan", "poll"])
        self.assertEqual(tool_checks.TOOLS, {
            "commit": ("Bash",), "nudge": ("Bash", "Grep", "Glob"),
            "scan": ("Bash", "PowerShell", "Glob", "Grep"), "poll": ("Bash", "PowerShell")})


class TimingRecordTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(portability.rmtree, self.tmp)
        self.saved = os.environ.get("CLAUDE_PLUGIN_DATA")
        self.addCleanup(self.restore)

    def restore(self):
        if self.saved is None:
            os.environ.pop("CLAUDE_PLUGIN_DATA", None)
        else:
            os.environ["CLAUDE_PLUGIN_DATA"] = self.saved

    def test_lines_hold_time_check_ms_and_tool_only_and_are_capped(self):
        os.environ["CLAUDE_PLUGIN_DATA"] = self.tmp
        for i in range(tool_checks.KEEP + 5):
            tool_checks.record([("scan", 2001 + i, "Bash")])
        with open(os.path.join(self.tmp, "hook-timing.log"), encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        self.assertEqual(len(lines), tool_checks.KEEP)
        stamp, check, ms, tool = lines[-1].split("\t")
        self.assertRegex(stamp, r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual((check, ms, tool), ("scan", str(2001 + tool_checks.KEEP + 4), "Bash"))
        self.assertEqual(lines[0].split("\t")[1:], ["scan", "2006", "Bash"])

    def test_unset_or_missing_folder_is_silent(self):
        os.environ.pop("CLAUDE_PLUGIN_DATA", None)
        tool_checks.record([("scan", 3000, "Bash")])
        os.environ["CLAUDE_PLUGIN_DATA"] = os.path.join(self.tmp, "nowhere")
        tool_checks.record([("scan", 3000, "Bash")])
        self.assertEqual(os.listdir(self.tmp), [])

    def test_a_slow_dispatch_is_recorded_without_the_command(self):
        """With the threshold at -1 ms every check that ran and the dispatch are recorded."""
        runner = os.path.join(self.tmp, "run.py")
        with open(runner, "w", encoding="utf-8") as fh:
            fh.write("import sys\nsys.path.insert(0, %r)\nimport tool_checks\n"
                     "tool_checks.SLOW_MS = -1\nsys.exit(tool_checks.main(sys.argv[1:]))\n"
                     % HERE)
        data = {"session_id": "s1", "cwd": self.tmp, "hook_event_name": "PreToolUse",
                "tool_name": "Bash", "tool_input": {"command": "ls -la secret-word"}}
        env = dict(ENV, CLAUDE_PLUGIN_DATA=self.tmp, TMPDIR=self.tmp, TEMP=self.tmp,
                   TMP=self.tmp)
        p = subprocess.run([sys.executable, runner, "scan", "poll"],
                           input=json.dumps(data).encode(), capture_output=True, env=env,
                           cwd=self.tmp, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(os.path.join(self.tmp, "hook-timing.log"), encoding="utf-8") as fh:
            text = fh.read()
        rows = [line.split("\t") for line in text.splitlines()]
        self.assertEqual([r[1] for r in rows], ["scan", "poll", "dispatch"])
        self.assertTrue(all(r[3] == "Bash" and r[2].isdigit() for r in rows), rows)
        self.assertNotIn("secret-word", text)
        self.assertNotIn(self.tmp, text)

    def run_main(self, checks, watch_s):
        """tool_checks.main in this process on a Bash input, with `checks` in place of commit
        and nudge, the watchdog at `watch_s` seconds from now and the threshold at -1 ms."""
        import io
        from unittest import mock
        os.environ["CLAUDE_PLUGIN_DATA"] = self.tmp
        raw = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}).encode()
        stdin = io.TextIOWrapper(io.BytesIO(raw))
        with mock.patch.dict(tool_checks.CHECKS, checks), \
                mock.patch.multiple(tool_checks, SLOW_MS=-1, WATCH_S=watch_s,
                                    START=tool_checks.time.perf_counter()), \
                mock.patch.object(sys, "stdin", stdin), \
                mock.patch.object(sys, "stdout", io.StringIO()):
            return tool_checks.main(["commit", "nudge"])

    def log(self):
        try:
            with open(os.path.join(self.tmp, "hook-timing.log"), encoding="utf-8") as fh:
                return [line.split("\t") for line in fh.read().splitlines()]
        except FileNotFoundError:
            return []

    def test_a_check_line_is_written_as_soon_as_the_check_returns(self):
        """The commit check's line is in the log while the nudge still runs (1.0.8)."""
        seen = []
        self.run_main({"commit": (lambda _p: 0, "err", "codemap:"),
                       "nudge": (lambda _p: seen.extend(self.log()) or 0, "err", "x")}, 600)
        self.assertEqual([r[1] for r in seen], ["commit"])
        self.assertEqual([r[1] for r in self.log()], ["commit", "nudge", "dispatch"])

    def test_the_watchdog_names_the_check_still_running(self):
        """A check that has not returned at WATCH_S leaves one `<check> still running` line
        (time, name, milliseconds so far, tool) before its own line (1.0.8)."""
        import time
        self.run_main({"commit": (lambda _p: 0, "err", "codemap:"),
                       "nudge": (lambda _p: time.sleep(1.5) or 0, "err", "x")}, 0.5)
        rows = self.log()
        self.assertEqual([r[1] for r in rows],
                         ["commit", "nudge still running", "nudge", "dispatch"])
        self.assertEqual(rows[1][3], "Bash")
        self.assertTrue(rows[1][2].isdigit() and int(rows[1][2]) < int(rows[2][2]), rows)

    def test_the_watchdog_is_cancelled_when_the_run_ends(self):
        import time
        timers = self.track_timers()
        self.run_main({"commit": (lambda _p: 0, "err", "codemap:"),
                       "nudge": (lambda _p: 0, "err", "x")}, 0.3)
        self.assertEqual(len(timers), 1)
        # cancel() sets `finished` at once; the timer would fire only at 0.3 s.
        self.assertTrue(timers[0].finished.is_set())
        time.sleep(0.8)
        self.assertNotIn("still running", " ".join(r[1] for r in self.log()))

    def test_the_watchdog_is_cancelled_when_a_check_raises(self):
        """A check raising past call() still reaches end() through `finally`."""
        timers = self.track_timers()

        def boom(_p):
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.run_main({"commit": (lambda _p: 0, "err", "codemap:"),
                           "nudge": (boom, "err", "x")}, 0.3)
        self.assertEqual(len(timers), 1)
        self.assertTrue(timers[0].finished.is_set())

    def track_timers(self):
        """The watchdog timers started from now on, in a list."""
        from unittest import mock
        started, real = [], tool_checks.threading.Timer

        def timer(*args, **kwargs):
            started.append(real(*args, **kwargs))
            return started[-1]

        patch = mock.patch.object(tool_checks.threading, "Timer", timer)
        patch.start()
        self.addCleanup(patch.stop)
        return started


@needs_sh
class DispatchTest(unittest.TestCase):
    """tool-checks.sh as hooks.json runs it, on the inputs where merging could change a result."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(portability.rmtree, self.tmp)
        state = os.path.join(self.tmp, "state")
        self.data = os.path.join(self.tmp, "data")
        self.plain = os.path.join(self.tmp, "plain")
        for folder in (state, self.data, self.plain):
            os.makedirs(folder)
        self.env = dict(ENV, TMPDIR=state, TEMP=state, TMP=state, CLAUDE_PLUGIN_ROOT=PLUGIN,
                        CLAUDE_PLUGIN_DATA=self.data)
        for name in ("MANAGER_POLL_HINT", "CLAUDE_PROJECT_DIR"):
            self.env.pop(name, None)
        self.session = 0

    def hook(self, script, tool, cwd, **tool_input):
        self.session += 1
        data = {"session_id": "s%d" % self.session, "cwd": cwd,
                "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input}
        return self.raw(script, data)

    def raw(self, script, data):
        p = subprocess.run(["sh", script], input=json.dumps(data).encode(),
                           capture_output=True, env=self.env, cwd=data["cwd"], timeout=120)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def stale_repo(self):
        """A repository opted in to the commit check, with a staged file its map lacks."""
        root = os.path.join(self.tmp, "stale")
        for rel, text in (("src/app.py", "def run():\n    pass\n"),
                          ("vault/index.md", "- [[map]]\n"),
                          (".codemap.json", '{"vault": "vault", "map": "vault/map.md", '
                                            '"commit_check": true, "search_nudge": false}\n')):
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)

        def git(*args):
            subprocess.run(["git", "-C", root] + list(args), check=True, capture_output=True,
                           env=self.env)
        git("init", "-q")
        subprocess.run([sys.executable, CODEMAP, "build", "--root", root], check=True,
                       capture_output=True, env=self.env)
        git("add", "-A")
        git("commit", "-qm", "init")
        with open(os.path.join(root, "src", "new.py"), "w", encoding="utf-8") as fh:
            fh.write("def fresh():\n    pass\n")
        git("add", "-A")
        return root

    def mapped_repo(self):
        root = os.path.join(self.tmp, "mapped")
        os.makedirs(os.path.join(root, ".git"))
        os.makedirs(os.path.join(root, "src"))
        with open(os.path.join(root, ".codemap.json"), "w", encoding="utf-8") as fh:
            fh.write('{"map": "map.md"}\n')
        with open(os.path.join(root, "src", "a.py"), "w", encoding="utf-8") as fh:
            fh.write("x = 1\n")
        return root

    def copy(self, broken=()):
        """A copy of the plugin's hooks and skills with each `broken` script raising on
        import: (the copy's tool-checks.sh, the copy's root)."""
        root = os.path.join(self.tmp, "plugin")
        shutil.copytree(os.path.join(PLUGIN, "hooks"), os.path.join(root, "hooks"))
        shutil.copytree(os.path.join(PLUGIN, "skills"), os.path.join(root, "skills"))
        for rel in broken:
            with open(os.path.join(root, *rel.split("/")), "w", encoding="utf-8") as fh:
                fh.write("raise RuntimeError('broken for the test')\n")
        self.env["CLAUDE_PLUGIN_ROOT"] = root
        return os.path.join(root, "hooks", "tool-checks.sh")

    def test_each_check_runs_only_for_its_old_matcher_s_tools(self):
        script = os.path.join(HERE, "tool-checks.sh")
        stale = self.stale_repo()
        code, _, err = self.hook(script, "Bash", stale, command="git commit -m x")
        self.assertEqual(code, 2, err)
        self.assertTrue(err.startswith("codemap: the code map is stale"), err)
        # A PowerShell `git commit` never had the commit check (its matcher was Bash).
        self.assertEqual(self.hook(script, "PowerShell", stale, command="git commit -m x"),
                         (0, "", ""))
        # The thin wrapper runs its check for any tool, as the old script run directly did.
        code, _, err = self.hook(os.path.join(HERE, "codemap-commit-check.sh"), "PowerShell",
                                 stale, command="git commit -m x")
        self.assertEqual(code, 2, err)
        # The polling hint never ran for Grep or Glob; the search nudge never for PowerShell.
        loop = "until [ -s r.txt ]; do sleep 20; done"
        self.assertEqual(self.hook(script, "Grep", self.plain, pattern=loop), (0, "", ""))
        mapped = self.mapped_repo()
        self.assertEqual(self.hook(script, "PowerShell", mapped, command="rg foo"), (0, "", ""))
        code, _, err = self.hook(script, "Bash", mapped, command="rg foo")
        self.assertEqual(code, 2, err)
        self.assertIn("manager-plugin: map first:", err)

    def test_the_first_blocking_check_wins(self):
        """A stale commit chained with a scan of `/`: the commit check (first in the old
        hooks.json order) gives the one line; each check alone blocks it too."""
        script = os.path.join(HERE, "tool-checks.sh")
        stale = self.stale_repo()
        data = {"session_id": "s1", "cwd": stale, "hook_event_name": "PreToolUse",
                "tool_name": "Bash", "tool_input": {"command": "git commit -m x; find / -name x"}}
        code, out, err = self.raw(script, data)
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("codemap: the code map is stale"), err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        code, out, err = self.raw(os.path.join(HERE, "scan-guard.sh"), data)
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("manager-plugin: scan refused"), err)

    def test_a_poll_loop_after_a_scan_block_still_blocks_once(self):
        """Later checks don't run after a block, so their once-per-agent block is not used up."""
        script = os.path.join(HERE, "tool-checks.sh")
        data = {"session_id": "s1", "cwd": self.plain, "hook_event_name": "PreToolUse",
                "tool_name": "Bash",
                "tool_input": {"command": "until [ -s r.txt ]; do sleep 20; done; find / -name x"}}
        code, _, err = self.raw(script, data)
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("manager-plugin: scan refused"), err)
        data["tool_input"]["command"] = "until [ -s r.txt ]; do sleep 20; done"
        code, _, err = self.raw(script, data)
        self.assertEqual(code, 2, err)
        self.assertNotIn("scan refused", err)
        self.assertEqual(self.raw(script, data), (0, "", ""))

    def test_a_crashing_check_takes_no_other_down(self):
        script = self.copy(broken=("skills/manager/scripts/poll_hint.py",))
        marker = os.path.join(self.data, "python-owed")
        code, _, err = self.hook(script, "Bash", self.plain,
                                 command="until [ -s r.txt ]; do sleep 20; done; find / -name x")
        self.assertEqual(code, 2, err)
        self.assertIn("manager-plugin: scan refused (`find` over `/`)", err)  # scan_guard.py's
        self.assertFalse(os.path.exists(marker))  # the polling hint did not run
        # It fails open and, as a guard, leaves the marker a guard whose Python failed leaves.
        self.assertEqual(self.hook(script, "Bash", self.plain,
                                   command="until [ -s r.txt ]; do sleep 20; done"), (0, "", ""))
        self.assertTrue(os.path.isfile(marker))

    def test_a_crashing_scan_guard_falls_back_to_the_sh_refusal(self):
        script = self.copy(broken=("skills/code-map/scripts/scan_guard.py",))
        marker = os.path.join(self.data, "python-owed")
        code, out, err = self.hook(script, "Bash", self.plain, command="find / -name x")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("manager-plugin: scan refused: a find over a filesystem "
                                       "root"), err)
        self.assertTrue(os.path.isfile(marker))
        # The next main-session call that blocks nothing names the skipped checks once.
        code, out, err = self.hook(script, "Bash", self.plain, command="ls -la")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("no working Python ran them", json.loads(out)["systemMessage"])
        self.assertFalse(os.path.exists(marker))

    def test_only_json_reaches_stdout(self):
        """1.0.6: a Python (or shim) that exits 0 with text that is not JSON passes nothing on;
        before, any stdout of an exit 0 went to Claude Code."""
        script = self.copy()
        with open(os.path.join(os.path.dirname(script), "tool_checks.py"), "w",
                  encoding="utf-8") as fh:
            fh.write("print('stray text from a shim')\n")
        self.assertEqual(self.hook(script, "Bash", self.plain, command="find . -name x"),
                         (0, "", ""))
        with open(os.path.join(os.path.dirname(script), "tool_checks.py"), "w",
                  encoding="utf-8") as fh:
            fh.write("print('{\"systemMessage\": \"ok\"}')\n")
        self.assertEqual(self.hook(script, "Bash", self.plain, command="find . -name x"),
                         (0, '{"systemMessage": "ok"}\n', ""))

    def test_without_the_dispatcher_script_the_scan_fallback_still_refuses(self):
        script = self.copy()
        os.remove(os.path.join(os.path.dirname(script), "tool_checks.py"))
        code, _, err = self.hook(script, "Bash", self.plain, command="find / -name x")
        self.assertEqual(code, 2)
        self.assertIn("a find over a filesystem root", err)
        self.assertEqual(self.hook(script, "Bash", self.plain, command="ls -la"), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
