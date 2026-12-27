"""Tests for poll-hint.sh (PreToolUse on Bash and PowerShell) and its logic,
skills/manager/scripts/poll_hint.py, on synthetic commands.
python3 -m unittest discover -s <this folder>"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(HERE))  # portability.py, in the plugin folder
import portability  # noqa: E402
from test_prefer_plugin_agents import ENV, MANAGER, command_in  # noqa: E402

sys.path.insert(0, os.path.join(MANAGER, "scripts"))
import poll_hint  # noqa: E402

HOOK = os.path.join(HERE, "poll-hint.sh")

# (tool, command, run_in_background) of commands that poll.
FLAGGED = (
    ("Bash", "timeout 590 bash -c 'until grep -q DONE out.log; do sleep 2; done'", False),
    ("Bash", "for i in $(seq 1 40); do grep -q OK r.log && break; sleep 60; done", False),
    ("Bash", "until [ -s r.txt ]; do sleep 20; done", False),
    ("Bash", "while ! [ -f x ]; do sleep 30; done", False),
    ("Bash", "timeout 700 sh -c 'until grep -qx END t.log; do sleep 15; done'", False),
    ("Bash", "timeout 540 sh -c 'until grep -qx END t.log; do sleep 15; done' &", False),
    ("Bash", "timeout 540 sh -c 'until grep -qx END a.log; do sleep 15; done'; "
             "timeout 540 sh -c 'until grep -qx END b.log; do sleep 15; done'", False),
    ("Bash", "timeout 540 sh -c 'until curl -sf http://localhost:8000/health; do sleep 15; "
             "done'", False),
    ("Bash", "timeout 540 sh -c 'until grep -qx END t.log; do sleep $n; done'", False),
    ("Bash", "sh -c 'until grep -qx END t.log; do sleep 15; done; echo ready'", True),
    ("Bash", "timeout 540 sh -c 'until grep -qx END t.log; do sleep 15; done'", True),
    ("PowerShell", "while (-not (Test-Path x)) { Start-Sleep 5 }", False),
    ("PowerShell", "do { $t = Get-Content r.log } until ($t -match 'END'); Start-Sleep 5", False),
    ("Bash", "pwsh -c \"while (-not (Test-Path x)) { Start-Sleep -Seconds 30 }\"", False),
    ("Bash", "powershell -Command 'while (-not (Test-Path x)) { Start-Sleep 30 }'", False),
    # The script of `sh -c` is code, also in double quotes and nested.
    ("Bash", "bash -c \"until grep -q \\\"OK\\\" r.log; do sleep 30; done\"", False),
    ("Bash", "sh -c 'zsh -c \"until [ -f x ]; do sleep 30; done\"'", False),
    ("Bash", "dash -c 'while ! grep -q OK r.log; do sleep 30; done'", False),
    # A heredoc body is data, but the code after it is not.
    ("Bash", "cat > a.txt <<'EOF'\nnotes\nEOF\nuntil [ -s r.txt ]; do sleep 20; done", False),
    # `$( )` outside quotes stays code.
    ("Bash", "x=$(until [ -s r.txt ]; do sleep 20; done; cat r.txt)", False),
    # A lone `&` right after the loop's own command detaches it.
    ("Bash", "nohup sh -c 'until grep -qx END t.log; do sleep 15; done' >/dev/null 2>&1 &",
     False),
    ("Bash", "(timeout 540 sh -c 'until grep -qx END t.log; do sleep 15; done') &", False),
    ("Bash", "timeout 60 sh -c 'until curl -sf localhost:8000; do sleep 1; done' & make", False),
    # A `for` that sleeps and tests a log polls.
    ("Bash", "for i in $(seq 1 9); do tail -1 r.log | grep -q OK && break; sleep 30; done",
     False),
)
# (tool, command, run_in_background) of commands that pass.
PASSED = (
    ("Bash", "timeout 590 bash -c 'until grep -q DONE out.log; do sleep 5; done'", False),
    ("Bash", "timeout 300 sh -c 'until grep -q DONE x.log; do sleep 5; done'", False),
    ("Bash", "sleep 2", False),
    ("Bash", "pytest -q", False),
    ("Bash", "timeout 600 pytest", False),
    ("Bash", "sh /tmp/x/validate.sh > /tmp/x/val.log 2>&1", True),
    ("Bash", "nohup sh -c 'make test > t.log 2>&1; echo END >> t.log' >/dev/null 2>&1 &", False),
    ("Bash", "grep -qx END t.log && tail -5 t.log", False),
    ("Bash", "timeout 60 sh -c 'until curl -sf http://localhost:8000/health; do sleep 1; done'",
     False),
    ("Bash", "timeout 540 sh -c 'until grep -qx <marker> <log>; do sleep 15; done'", False),
    ("Bash", "timeout 170 sh -c 'until grep -qx <marker> <summary>; do sleep 15; done'", False),
    ("Bash", "timeout -k 5 540 bash -c \"until [ -s summary.txt ]; do sleep 15; done\"", False),
    ("Bash", "pytest -q > t.log 2>&1; until grep -q passed t.log; do sleep 5; done", True),
    ("Bash", "for f in a b c; do process $f; sleep 1; done", False),
    ("Bash", "echo 'waiting for the do loop'; sleep 1", False),
    ("PowerShell", "Start-Sleep 2", False),
    ("PowerShell", "foreach ($f in Get-ChildItem) { Write-Host $f }", False),
    # Quoted text and here-document bodies are data (0.9.39 review).
    ("Bash", "echo 'until x; do sleep 5; done' >> notes.md", False),
    ("Bash", "gh pr create --body 'The loop `while true; do sleep 5; done` was removed'", False),
    ("Bash", "git commit -m \"$(cat <<'EOF'\nFix the wait\n\nuntil grep -q x f; do sleep 30; "
             "done\nEOF\n)\"", False),
    ("Bash", "cat > wait.sh <<'EOF'\nuntil [ -f x ]; do sleep 30; done\nEOF", False),
    ("Bash", "cat <<-END > w.sh\n\tuntil [ -f x ]; do sleep 30; done\n\tEND\nls", False),
    ("Bash", "echo \"while true; do sleep 5; done\"; Write-Host 'while (1) { Start-Sleep 1 }'",
     False),
    # An `&` in quoted text or after another command does not detach the loop.
    ("Bash", "timeout 60 sh -c 'until curl -sf \"http://localhost:8000/health?a=1&b=2\"; do "
             "sleep 1; done'", False),
    ("Bash", "python -m http.server 8000 & timeout 30 sh -c 'until curl -sf localhost:8000; do "
             "sleep 1; done'", False),
    # A `for` that retries a download or a push tests no file: no poll.
    ("Bash", "for i in 1 2 3; do curl -fsSO https://example.com/a.tgz && break; sleep 5; done",
     False),
    ("Bash", "for i in 1 2 3; do git push && break; sleep 5; done", False),
)


def lock_wait(brief):
    """The marker of a locked step (brief-parallel.md) and `brief`'s wait loop with it, waiting on
    r.log."""
    texts = []
    for name in ("brief-parallel.md", brief):
        with open(os.path.join(MANAGER, "references", name), encoding="utf-8") as fh:
            texts.append(" ".join(fh.read().split()))
    marker = re.findall(r"your brief's end-marker wait, marker `([^`]*)`", texts[0])
    loop = re.findall(r"`(timeout \d+ sh -c '[^`]*<marker>[^`]*')`", texts[1])
    assert len(marker) == len(loop) == 1, (brief, marker, loop)
    return marker[0], re.sub(r"<(log|summary)>", "r.log", loop[0].replace("<marker>", marker[0]))


def data(command, tool="Bash", background=False, **fields):
    ti = {"command": command}
    if background:
        ti["run_in_background"] = True
    return dict({"session_id": "s1", "transcript_path": "/t/s1.jsonl", "hook_event_name":
                 "PreToolUse", "tool_name": tool, "tool_input": ti}, **fields)


class FlagTest(unittest.TestCase):

    def test_poll_loops_are_flagged(self):
        for tool, command, background in FLAGGED:
            self.assertTrue(poll_hint.flagged(tool, command, background), command)

    def test_jobs_and_allowed_waits_pass(self):
        for tool, command, background in PASSED:
            self.assertFalse(poll_hint.flagged(tool, command, background), command)


class CodeTest(unittest.TestCase):

    def test_data_and_scripts(self):
        self.assertEqual(poll_hint.code("echo 'a; b' \"c\" x"), "echo _ _ x")
        self.assertEqual(poll_hint.code("cat <<'E'\nuntil x\nE\nls"), "cat  <<_ \nls")
        got = poll_hint.code("timeout 5 bash -c 'until a; do sleep 1; done'")
        self.assertEqual(got, "timeout 5 bash -c  \x01until a; do sleep 1; done\x02 ")


class ReviewNotesTest(unittest.TestCase):
    """Plugin 0.9.41: the 0.9.39 review notes, and `classify` (what usage.py counts)."""

    def test_rest_of_a_detached_script_is_no_foreground_wait(self):
        wait = "timeout 540 sh -c 'until grep -q x f; do sleep 15; done; echo hi'"
        self.assertTrue(poll_hint.flagged("Bash", wait + " &", False))
        self.assertFalse(poll_hint.flagged("Bash", wait, False))
        self.assertFalse(poll_hint.flagged("Bash", wait + " && echo ok", False))

    def test_length_expansion_is_code_not_a_comment(self):
        self.assertTrue(poll_hint.flagged(
            "Bash", "n=${#a}; until grep -q x f; do sleep 5; done", False))
        self.assertFalse(poll_hint.flagged("Bash", "ls # until x; do sleep 5; done", False))

    def test_classify(self):
        marker = "timeout 540 sh -c 'until grep -qx END r.log; do sleep 15; done'"
        ready = "timeout 30 sh -c 'until curl -sf localhost:1; do sleep 1; done'"
        for command, background, kind in (
                (marker, False, "marker"), (ready, False, "ready"),
                ("until [ -s r.txt ]; do sleep 20; done", False, "poll"),
                (marker + "; " + marker, False, "poll"),
                ("until grep -q x f; do sleep 30; done", True, "background"),
                ("make all > b.log 2>&1", True, None), ("pytest -q", False, None)):
            self.assertEqual(poll_hint.classify("Bash", command, background), kind, command)


class MarkerSleepTest(unittest.TestCase):
    """1.0.60: a marker wait may check every 3 s (10 s before)."""

    def kind(self, limit, test, body):
        return poll_hint.classify("Bash", "timeout %s sh -c 'until %s; do %s; done'"
                                  % (limit, test, body), False)

    def test_the_minimum_is_three_seconds(self):
        for body, kind in (("sleep 2", "poll"), ("sleep 2.9", "poll"), ("sleep 0.04m", "poll"),
                           ("sleep 3", "marker"), ("sleep 3s", "marker"), ("sleep 5", "marker"),
                           ("sleep 10", "marker"), ("sleep 0.1m", "marker"),
                           ("sleep $n", "poll"), ("sleep 15; sleep 1", "poll"),
                           ("sleep 1; sleep 15", "poll"), ("sleep 3; sleep 15", "marker")):
            self.assertEqual(self.kind(600, "grep -qx END r.log", body), kind, body)
        self.assertEqual(self.kind(601, "grep -qx END r.log", "sleep 3"), "poll")

    def test_a_wait_that_fits_both_forms_is_a_marker_wait(self):
        probe = "curl -sf localhost:1"
        piped = probe + " | grep -q ok"
        for limit, test, body, kind in (
                (300, piped, "sleep 2", "ready"), (300, piped, "sleep 3", "marker"),
                (300, piped, "sleep 5", "marker"), (600, piped, "sleep 5", "marker"),
                (600, piped, "sleep 2", "poll"), (601, piped, "sleep 5", "poll"),
                (300, probe, "sleep 5", "ready"), (301, probe, "sleep 5", "poll")):
            self.assertEqual(self.kind(limit, test, body), kind, (limit, test, body))


class LineTest(unittest.TestCase):

    def setUp(self):
        self.marks = set()
        self.saved = os.environ.pop("MANAGER_POLL_HINT", None)
        self.addCleanup(self.restore)

    def restore(self):
        os.environ.pop("MANAGER_POLL_HINT", None)
        if self.saved is not None:
            os.environ["MANAGER_POLL_HINT"] = self.saved

    def mark(self, key, keep_out=()):
        if key in self.marks:
            return False
        self.marks.add(key)
        return True

    def test_once_per_agent(self):
        poll = "until [ -s r.txt ]; do sleep 20; done"
        first = poll_hint.line(data(poll, agent_id="a1"), self.mark)
        self.assertTrue(first.startswith("manager-plugin: a wait or poll loop: "), first)
        self.assertEqual(len(first.splitlines()), 1)
        self.assertIn("Repeat the command to run it anyway.", first)
        self.assertIsNone(poll_hint.line(data(poll, agent_id="a1"), self.mark))
        other = "for i in $(seq 1 9); do tail -1 r.log | grep -q OK && break; sleep 30; done"
        self.assertIsNone(poll_hint.line(data(other, agent_id="a1"), self.mark))
        self.assertEqual(poll_hint.line(data(poll, agent_id="a2"), self.mark), first)

    def test_the_main_session_gets_its_own_line(self):
        """1.0.40: no `agent_id` in the input is the main session: no one to hand back to."""
        poll = "until [ -s r.txt ]; do sleep 20; done"
        sub = poll_hint.line(data(poll, agent_id="a1"), self.mark)
        self.assertIn("hand back with the log path", sub)
        self.assertNotIn("Monitor", sub)
        # 1.0.66: each brief gives its own wait, so the line names no number
        self.assertIn("as a manager implementer or reviewer, wait with your brief's own foreground "
                      "marker wait, one per message;", sub)
        self.assertNotRegex(sub, r"timeout \d")
        main = poll_hint.line(data(poll), self.mark)
        self.assertTrue(main.startswith("manager-plugin: a wait or poll loop: "), main)
        self.assertEqual(len(main.splitlines()), 1)
        self.assertIn("run the job itself in the background with the shell tool's own option, not `&` "
                      "(you are notified when it ends), or wait for a condition with the Monitor "
                      "tool if you have it.", main)
        self.assertIn("Repeat the command to run it anyway.", main)
        self.assertNotIn("hand back", main)
        self.assertNotIn("end your turn", main)  # a manager run keeps one continuous turn
        self.assertIsNone(poll_hint.line(data(poll), self.mark))  # once

    def test_silent_cases(self):
        poll = "until [ -s r.txt ]; do sleep 20; done"
        self.assertIsNone(poll_hint.line(dict(data(poll), session_id=""), self.mark))
        self.assertIsNone(poll_hint.line(data("pytest -q"), self.mark))
        self.assertIsNone(poll_hint.line({"session_id": "s1", "tool_input": "x"}, self.mark))
        self.assertIsNone(poll_hint.line([], self.mark))
        for value in ("off", "0", "false", "No"):
            os.environ["MANAGER_POLL_HINT"] = value
            self.assertIsNone(poll_hint.line(data(poll), self.mark), value)
        self.assertEqual(self.marks, set())


@unittest.skipIf(shutil.which("sh") is None, "no sh on PATH: the hook cannot run here")
class HookTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(portability.rmtree, self.tmp)

    def run_hook(self, payload, **env):
        state, work = os.path.join(self.tmp, "state"), os.path.join(self.tmp, "work")
        os.makedirs(state, exist_ok=True)
        os.makedirs(work, exist_ok=True)  # the cwds: the state folder is kept out of them
        base = dict(ENV, TMPDIR=state, TEMP=state, TMP=state)
        base.pop("MANAGER_POLL_HINT", None)
        payload = dict(payload, cwd=work)
        p = subprocess.run(["sh", HOOK], input=json.dumps(payload).encode(),
                           capture_output=True, env=dict(base, **env), cwd=work, timeout=30)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def test_blocks_once_per_agent_then_allows(self):
        poll = data("until grep -q DONE out.log; do sleep 5; done", agent_id="a1")
        code, out, err = self.run_hook(poll)
        self.assertEqual((code, out), (2, ""), err)
        self.assertTrue(err.startswith("manager-plugin: a wait or poll loop: "), err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertEqual(self.run_hook(poll), (0, "", ""))
        code, _, err = self.run_hook(dict(poll, agent_id="a2"))
        self.assertEqual(code, 2, err)

    def test_background_wait_and_powershell(self):
        code, _, err = self.run_hook(data("sh -c 'until [ -f done.txt ]; do sleep 30; done'",
                                          background=True, agent_id="b1"))
        self.assertEqual(code, 2, err)
        code, _, err = self.run_hook(data("while (-not (Test-Path x)) { Start-Sleep 5 }",
                                          tool="PowerShell", agent_id="b2"))
        self.assertEqual(code, 2, err)

    def test_allowed_and_plain_commands_are_silent(self):
        for tool, command, background in PASSED:
            self.assertEqual(self.run_hook(data(command, tool, background)), (0, "", ""),
                             command)

    def test_each_briefs_own_wait_passes(self):
        """1.0.66: the loops as the two briefs give them, repeated by one agent."""
        for brief, limit in (("implementer-brief.md", 540), ("reviewer-brief.md", 170)):
            wait = lock_wait(brief)[1]
            self.assertTrue(wait.startswith("timeout %d sh -c 'until grep -qx " % limit), wait)
            for _ in range(2):
                self.assertEqual(self.run_hook(data(wait, agent_id=brief)), (0, "", ""), wait)

    def test_off_switch_and_bad_input(self):
        poll = data("until [ -s r.txt ]; do sleep 20; done")
        for value in ("off", "0", "false", "no"):
            self.assertEqual(self.run_hook(poll, MANAGER_POLL_HINT=value), (0, "", ""), value)
        p = subprocess.run(["sh", HOOK], input=b"{not json sleep until", capture_output=True,
                           env=ENV, cwd=self.tmp, timeout=30)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b"", b""))

    def test_no_record_inside_the_cwd(self):
        """A temp folder inside the cwd gets no record, so nothing is blocked (fails open)."""
        inside = os.path.join(self.tmp, "work", "tmp")
        os.makedirs(inside)
        poll = data("until [ -s r.txt ]; do sleep 20; done")
        self.assertEqual(self.run_hook(poll, TMPDIR=inside, TEMP=inside, TMP=inside),
                         (0, "", ""))
        self.assertEqual(os.listdir(inside), [])

    def test_the_step_lock_of_parallel_phases(self):
        """1.0.55: a script holding `locked` (brief-parallel.md) runs in the background and is
        waited for with the marker wait, since 1.0.58 with the brief's own marker for it; the same
        loop typed inline is blocked once."""
        inline = command_in(os.path.join(MANAGER, "references", "brief-parallel.md"), "locked()")
        waits = [lock_wait(name)[1] for name in ("implementer-brief.md", "reviewer-brief.md")]
        for wait in waits:
            self.assertEqual(poll_hint.classify("Bash", wait, False), "marker", wait)
        for command, background, code in (
                ('sh "/tmp/x/build step.sh" > "/tmp/x/build.sum" 2>&1', True, 0),
                (waits[0], False, 0), (waits[1], False, 0), (inline, False, 2), (inline, False, 0)):
            got = self.run_hook(data(command, "Bash", background, agent_id="lock"))
            self.assertEqual(got[0], code, (command, got))


@unittest.skipIf(shutil.which("sh") is None, "no sh on PATH")
class StepLockTest(unittest.TestCase):
    """1.0.55: `locked` as brief-parallel.md gives it, run under each shell found; only its wait
    is shortened."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(portability.rmtree, self.tmp)
        block = command_in(os.path.join(MANAGER, "references", "brief-parallel.md"), "locked()")
        self.assertNotRegex(block, r"\b(local|function)\b|\[\[")
        self.assertIn("-le 120 ]", block)
        self.assertIn("sleep 15;", block)
        self.block = block.replace("sleep 15;", "sleep 1;")
        # portability.bash: a bare `bash` can start WSL's on Windows
        found = (("sh", shutil.which("sh")), ("bash", portability.bash()),
                 ("dash", shutil.which("dash")))
        self.shells = [(name, path) for name, path in found if path]

    def script(self, name, step, tries=120, first=""):
        text = self.block.replace("-le 120 ]", "-le %d ]" % tries)
        for slot, value in (('"<path>"', '"$PWD/lock file"'), ("<command>", step),
                            ('"<log>"', '"%s.log"' % name), ("<phase> <role>", name)):
            self.assertIn(slot, text)
            text = text.replace(slot, value)
        with open(os.path.join(self.tmp, name + ".sh"), "w", encoding="utf-8", newline="") as fh:
            fh.write(first + text + "\n")
        return name + ".sh"

    def run_step(self, shell, *args, **kw):
        p = subprocess.run([shell[1], self.script(*args, **kw)], cwd=self.tmp, env=ENV,
                           capture_output=True, timeout=60)
        words = p.stdout.decode().split()
        self.assertEqual(words[0], "pid")
        return words[2:]

    def removals(self):
        """The removal command of each text, with its slots for the lock and the line."""
        out = []
        for name in ("parallel.md", "brief-parallel.md"):
            with open(os.path.join(MANAGER, "references", name), encoding="utf-8") as fh:
                found = re.findall(r"`(\[ \"\$\(cat [^`]*)`", " ".join(fh.read().split()))
            self.assertEqual(len(found), 1, name)
            out.append(re.sub(r"<lock>|<path>", "lock file", re.sub(
                r'= "<[^"]*>"', '= "$1"', found[0])))
        return out

    def sh(self, shell, command, *args):
        return subprocess.run([shell[1], "-c", command, "sh", *args], cwd=self.tmp, env=ENV,
                              capture_output=True, timeout=60).returncode

    def start(self, shell, name, step):
        """A running holder and its lock line, whose process id is the one its script printed."""
        own = "%d.sh" % len(os.listdir(self.tmp))  # a running script's file is never rewritten
        os.replace(os.path.join(self.tmp, self.script(name, step)), os.path.join(self.tmp, own))
        p = subprocess.Popen([shell[1], own], cwd=self.tmp, env=ENV,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.addCleanup(p.stdout.close)
        pid = p.stdout.readline().decode().split()[1]
        return p, "%s %s" % (name, pid), pid

    def wait_by(self, line):
        by, end = os.path.join(self.tmp, "lock file"), time.monotonic() + 30
        while time.monotonic() < end:
            try:
                with open(by, encoding="utf-8") as fh:
                    if fh.read() == line + "\n":
                        return
            except OSError:
                pass
            time.sleep(0.1)
        self.fail("no lock held by " + line)

    def test_the_removal_spares_a_live_second_holder(self):
        """The first holder's step ends by itself while its lock is looked at and a waiting script
        with the same phase and role takes it: the removal leaves that lock."""
        lock = os.path.join(self.tmp, "lock file")
        for shell in self.shells:
            for removal in self.removals():
                first, line, pid = self.start(shell, "p1", "sleep 1")
                self.wait_by(line)
                second, new, _ = self.start(
                    shell, "p1", "sh -c 'until [ -f go ]; do sleep 1; done'")
                self.assertEqual(first.wait(timeout=60), 0)
                self.wait_by(new)
                self.assertNotEqual(self.sh(shell, 'kill -0 "$1"', pid), 0)
                self.assertNotEqual(self.sh(shell, removal, line), 0)
                self.wait_by(new)
                open(os.path.join(self.tmp, "go"), "w").close()
                self.assertEqual(second.wait(timeout=60), 0)
                os.remove(os.path.join(self.tmp, "go"))
                self.assertFalse(os.path.exists(lock))

    def test_the_removal_clears_a_dead_holders_lock(self):
        lock = os.path.join(self.tmp, "lock file")
        for shell in self.shells:
            for removal in self.removals():
                p, line, pid = self.start(shell, "p1", "sleep 2")
                self.wait_by(line)
                self.assertEqual(self.sh(shell, 'kill -0 "$1"', pid), 0)
                self.assertEqual(self.sh(shell, 'kill -9 "$1"', pid), 0)
                p.wait(timeout=60)
                self.assertNotEqual(self.sh(shell, 'kill -0 "$1"', pid), 0)
                self.wait_by(line)
                self.assertEqual(self.sh(shell, removal, line), 0)
                self.assertFalse(os.path.exists(lock))

    def test_an_empty_lock_file_counts_as_held(self):
        """Made but its line not written yet: a waiting script leaves it, and the text's removal
        takes only an empty one."""
        lock = os.path.join(self.tmp, "lock file")
        with open(os.path.join(MANAGER, "references", "parallel.md"), encoding="utf-8") as fh:
            found = re.findall(r'`(\[ -s [^`]*)`', fh.read())
        self.assertEqual(len(found), 1)
        removal = found[0].replace("<lock>", "lock file")
        for shell in self.shells:
            open(lock, "w").close()
            self.assertEqual(self.run_step(shell, "p1", "touch ran", tries=1), ["exit", "75"])
            self.assertEqual(os.path.getsize(lock), 0)
            self.assertFalse(os.path.exists(os.path.join(self.tmp, "ran")))
            self.assertEqual(self.sh(shell, removal), 0)
            self.assertFalse(os.path.exists(lock))
            with open(lock, "w", encoding="utf-8") as fh:
                fh.write("p9 reviewer 1\n")
            self.sh(shell, removal)
            self.assertTrue(os.path.exists(lock))
            os.remove(lock)

    def test_exit_code_and_release(self):
        """The step's own code comes out, a killed step's too, and the lock is gone after it, also
        under `set -e`."""
        lock = os.path.join(self.tmp, "lock file")
        for shell in self.shells:
            for first in ("", "set -e\n", "set -eu\n"):
                for step, code in (("true", "0"), ("sh -c 'exit 7'", "7"),
                                   ("sh -c 'kill -9 $$'", "137")):
                    self.assertEqual(self.run_step(shell, "p1", step, first=first),
                                     ["exit", code], (shell, first, step))
                    self.assertFalse(os.path.exists(lock), (shell, first, step))

    def test_the_end_marker_wait_ends_with_the_step(self):
        """1.0.58: the briefs' real loops, with the marker the brief gives, end on the script's own
        output whatever the step's code; a script still at its `pid` line doesn't match."""
        by, out = (os.path.join(self.tmp, name) for name in ("lock file", "r.log"))
        for brief in ("implementer-brief.md", "reviewer-brief.md"):
            marker, wait = lock_wait(brief)
            # no `timeout` on macOS; only the pause between two looks is shortened
            loop = re.sub(r"^timeout \d+ ", "", wait).replace("sleep 15;", "sleep 1;")
            look = "sh -c 'grep -qx %s r.log'" % marker
            self.assertIn("until grep -qx %s r.log;" % marker, loop)
            for shell in self.shells:
                for step, code, held in (("true", 0, False), ("sh -c 'exit 7'", 7, False),
                                         ("true", 75, True)):
                    if held:
                        with open(by, "w", encoding="utf-8") as fh:
                            fh.write("p9 reviewer 1\n")
                    name = self.script("p1", step, tries=1)
                    with open(out, "wb") as fh:
                        subprocess.run([shell[1], name], cwd=self.tmp, env=ENV, stdout=fh,
                                       timeout=60)
                    with open(out, encoding="utf-8") as fh:
                        lines = fh.read().splitlines()
                    self.assertEqual(lines[1:], ["exit %d" % code], (shell, step))
                    self.assertEqual(self.sh(shell, look), 0, (shell, step))  # else it hangs
                    self.assertEqual(self.sh(shell, loop), 0, (shell, step))
                    with open(out, "w", encoding="utf-8", newline="") as fh:
                        fh.write(lines[0] + "\n")
                    self.assertEqual(self.sh(shell, look), 1, (shell, step))
                    if held:
                        os.remove(by)

    def test_two_steps_in_one_script_would_end_the_wait_early(self):
        """1.0.58: why each locked step has a script of its own: in a shared one the marker matches
        while the second step still runs, seen here from inside that step."""
        with open(os.path.join(self.tmp, "look.sh"), "w", encoding="utf-8", newline="") as fh:
            fh.write("grep -qx %s r.log\n" % lock_wait("reviewer-brief.md")[0])
        for shell in self.shells:
            for steps, lines in ((("sh ./look.sh",), ["exit 1"]),
                                 (("true", "sh ./look.sh"), ["exit 0", "exit 0"])):
                path = os.path.join(self.tmp, self.script("p1", steps[0]))
                if len(steps) > 1:
                    with open(path, encoding="utf-8") as fh:
                        text = fh.read()
                    call = text.splitlines()[-1].split("; ", 1)[1]
                    self.assertEqual(call.count(" true > "), 1)
                    with open(path, "a", encoding="utf-8", newline="") as fh:
                        fh.write(call.replace(" true > ", " %s > " % steps[1]) + "\n")
                with open(os.path.join(self.tmp, "r.log"), "wb") as fh:
                    subprocess.run([shell[1], path], cwd=self.tmp, env=ENV, stdout=fh, timeout=60)
                with open(os.path.join(self.tmp, "r.log"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().splitlines()[1:], lines, (shell, steps))

    def test_the_lock_is_released_when_the_call_is_not_guarded(self):
        """`set -e` with a plain call ends the script at the step's code, never with the lock
        left behind."""
        self.assertEqual(self.block.count(" || r=$?; echo "), 1)
        self.block = self.block.replace(" || r=$?; echo ", "; echo ")
        for shell in self.shells:
            name = self.script("p1", "sh -c 'exit 7'", first="set -e\n")
            p = subprocess.run([shell[1], name], cwd=self.tmp, env=ENV, timeout=60,
                               stdout=subprocess.DEVNULL)
            self.assertEqual(p.returncode, 7, shell)
            self.assertFalse(os.path.exists(os.path.join(self.tmp, "lock file")), shell)

    def test_a_step_of_several_commands_is_a_script_file(self):
        """1.0.56: `cd x && <step>` typed bare holds the lock for the `cd` alone and still ends in
        `exit 0`. As the script file the brief asks for, here at a path with a space, the lock is
        there while each command runs, quotes reach it whole and the first failure is the result."""
        with open(os.path.join(MANAGER, "references", "brief-parallel.md"), encoding="utf-8") as fh:
            form = re.findall(r"own script file, run as `([^`]*<file>[^`]*)`: `([^`]*)`, then one "
                              r"simple command per line\.", " ".join(fh.read().split()))
        self.assertEqual(len(form), 1)
        call, head = form[0]
        for folder in ("x", "my steps"):
            os.mkdir(os.path.join(self.tmp, folder))

        def write(name, text):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8", newline="") as fh:
                fh.write(text + "\n")
        # says whether the lock is held, and its first argument; ends in its second one
        write("say.sh", 'cd "${0%/*}"\nstate=free\n[ -s "lock file" ] && state=held\n'
                        'echo "$state $1" >> seen\nexit "$2"')
        path = "my steps/a step.sh"
        call = call.replace("<file>", path)
        seen, lock = (os.path.join(self.tmp, name) for name in ("seen", "lock file"))
        cases = (("cd x && sh ../say.sh bare 0", None, "0", "free bare\n"),
                 (call, ("cd x", "sh ../say.sh 'q r' 0"), "0", "held q r\n"),
                 (call, ("cd x", "printf %s 'q r'", "sh ../say.sh 'it is' 4"), "4", "held it is\n"),
                 (call, ("sh ./say.sh one 3", "sh ./say.sh two 0"), "3", "held one\n"),
                 (call, ("cd missing", "sh ./say.sh two 0"), None, ""),
                 (call, ("sh ./say.sh one 5 > out", "cat < out"), "5", "held one\n"),
                 (call, ("LC_ALL=C sh ./say.sh one 0", "sh ./say.sh two 0"), "0",
                  "held one\nheld two\n"))
        for shell in self.shells:
            for step, lines, code, said in cases:
                if lines:
                    write(path, "\n".join((head,) + lines))
                write("seen", "")
                got = self.run_step(shell, "p1", step)
                self.assertEqual(got[0], "exit")
                if code is None:  # a shell's own code for a failed `cd`: 1 or 2
                    self.assertNotEqual(got[1], "0", (shell, lines))
                else:
                    self.assertEqual(got[1], code, (shell, step, lines))
                with open(seen, encoding="utf-8") as fh:
                    self.assertEqual(fh.read().lstrip("\n"), said, (shell, step, lines))
                self.assertFalse(os.path.exists(lock), (shell, step, lines))

    def test_quoted_marks_and_variables(self):
        """1.0.57: the forbidden marks count as shell syntax only, so a quoted test filter reaches
        the step whole, as `<command>` and in a script file; a variable reaches the step on its
        own line or by `export`, never alone on a line."""
        def write(name, *lines):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8", newline="") as fh:
                fh.write("\n".join(lines) + "\n")
        write("say.sh", "state=free", '[ -s "lock file" ] && state=held',
              'printf "%s\\n" "$state $1 ${STEP_NOTE:-unset}" > seen')
        marks = "a|b & (c); !d && e || f"
        single = marks + " $(touch ran) `touch ran`"
        lock = os.path.join(self.tmp, "lock file")
        for shell in self.shells:
            for step, lines, said in (
                    ('sh ./say.sh "%s"' % marks, (), "held %s unset" % marks),
                    ("sh ./say.sh '%s'" % single, (), "held %s unset" % single),
                    ('sh "step.sh"', ("sh ./say.sh '%s'" % single,), "held %s unset" % single),
                    ('sh "step.sh"', ("STEP_NOTE=x sh ./say.sh v",), "held v x"),
                    ('sh "step.sh"', ("export STEP_NOTE=x", "sh ./say.sh v"), "held v x"),
                    ('sh "step.sh"', ("STEP_NOTE=x", "sh ./say.sh v"), "held v unset")):
                write("step.sh", "set -e", *lines)
                write("seen", "nothing")
                self.assertEqual(self.run_step(shell, "p1", step), ["exit", "0"], (shell, step))
                with open(os.path.join(self.tmp, "seen"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read(), said + "\n", (shell, step, lines))
                self.assertFalse(os.path.exists(os.path.join(self.tmp, "ran")), (shell, step))
                self.assertFalse(os.path.exists(lock), (shell, step))
            # `VAR=x <command>` is no `<command>`: it needs the script file
            self.assertEqual(self.run_step(shell, "p1", "STEP_NOTE=x sh ./say.sh v"),
                             ["exit", "127"], shell)

    def test_a_container_step_is_one_command_per_line(self):
        """1.0.57: a command list handed to another shell as a string hides its first failure, also
        through a container tool. In the brief's form each command goes through the tool by
        itself, and the step ends with the first failure's code."""
        def write(name, *lines):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8", newline="") as fh:
                fh.write("\n".join(lines) + "\n")
        write("box.sh", "shift", '"$@"')  # stands in for the tool: box.sh <container> <command>
        write("say.sh", "state=free", '[ -s "lock file" ] && state=held',
              'echo "$state $1" >> seen', 'exit "$2"')
        one, two = "sh ./say.sh one 3", "sh ./say.sh 'two; |' 0"
        for shell in self.shells:
            for step, lines, code, said in (
                    ('sh ./box.sh app sh -c "%s; %s"' % (one, two), (), "0",
                     "held one\nheld two; |\n"),  # the forbidden form: a false success
                    ('sh "step.sh"', (one, two), "3", "held one\n"),
                    ('sh "step.sh"', (two, one), "3", "held two; |\nheld one\n"),
                    ('sh "step.sh"', (two, two), "0", "held two; |\n" * 2)):
                write("step.sh", "set -e", *("sh ./box.sh app " + line for line in lines))
                write("seen")
                self.assertEqual(self.run_step(shell, "p1", step), ["exit", code], (shell, step))
                with open(os.path.join(self.tmp, "seen"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().lstrip("\n"), said, (shell, step, lines))
                self.assertFalse(os.path.exists(os.path.join(self.tmp, "lock file")), shell)

    def test_a_list_sent_to_another_shell_hides_its_first_failure(self):
        """1.0.58: also by input or as a script file of the agent's own, not only as a string; one
        command per line in the brief's script file ends at the first failure. A project's own
        script stays one simple command."""
        def write(name, *lines):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8", newline="") as fh:
                fh.write("\n".join(lines) + "\n")
        write("other.sh", 'exec sh "$@"')  # stands in for another shell
        write("say.sh", 'echo "$1" >> seen', 'exit "$2"')
        one, two = "sh ./say.sh one 3", "sh ./say.sh two 0"
        write("list", one, two)
        write("project.sh", "set -e", one, two)
        for shell in self.shells:
            for step, lines, code, said in (
                    ('sh "step.sh"', ("sh ./other.sh < list",), "0", "one\ntwo\n"),  # forbidden
                    ("sh ./other.sh list", (), "0", "one\ntwo\n"),  # forbidden
                    ('sh "step.sh"', (one, two), "3", "one\n"),
                    ("sh ./project.sh", (), "3", "one\n")):
                write("step.sh", "set -e", *lines)
                write("seen")
                self.assertEqual(self.run_step(shell, "p1", step), ["exit", code], (shell, step))
                with open(os.path.join(self.tmp, "seen"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().lstrip("\n"), said, (shell, step, lines))

    def test_held_lock_returns_75_and_stays(self):
        by = os.path.join(self.tmp, "lock file")
        with open(by, "w", encoding="utf-8") as fh:
            fh.write("p9 reviewer\n")
        for shell in self.shells:
            self.assertEqual(self.run_step(shell, "p1", "touch ran", tries=1), ["exit", "75"])
            with open(os.path.join(self.tmp, "p1.log"), encoding="utf-8") as fh:
                self.assertRegex(fh.read(), r"^lock held: .*/lock file by p9 reviewer\n$")
            self.assertTrue(os.path.exists(by))
            self.assertFalse(os.path.exists(os.path.join(self.tmp, "ran")))

    # noclobber, as in `locked`: on Ubuntu 26.04 `mkdir` can succeed for two callers at once
    PROBE = "(set -C; : > in) 2>/dev/null || echo clash >> clash; "

    def test_one_holder_at_a_time(self):
        step = "sh -c '%scat \"lock file\" >> order; sleep 1; rm -f in'" % self.PROBE
        running = [subprocess.Popen([path, self.script("%s%d" % (name, k), step)],
                                    cwd=self.tmp, env=ENV, stdout=subprocess.PIPE)
                   for name, path in self.shells for k in (1, 2)]
        self.assertEqual([p.communicate(timeout=90)[0].split()[2:] for p in running],
                         [[b"exit", b"0"]] * len(running))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "clash")))
        with open(os.path.join(self.tmp, "order"), encoding="utf-8") as fh:
            self.assertEqual(sorted(line.split()[0] for line in fh),
                             sorted("%s%d" % (name, k) for name, _ in self.shells for k in (1, 2)))

    def test_the_probe_catches_a_lock_that_does_not_lock(self):
        self.assertEqual(self.block.count("(set -C; "), 1)
        self.block = self.block.replace("(set -C; ", "(")
        clash = os.path.join(self.tmp, "clash")
        for shell in self.shells:
            first, _, _ = self.start(
                shell, "p1", "sh -c '%suntil [ -f go ]; do sleep 1; done; rm -f in'" % self.PROBE)
            end = time.monotonic() + 30
            while not os.path.exists(os.path.join(self.tmp, "in")) and time.monotonic() < end:
                time.sleep(0.1)
            self.assertFalse(os.path.exists(clash), shell)
            self.assertEqual(self.run_step(shell, "p2", "sh -c '%s'" % self.PROBE), ["exit", "0"])
            self.assertTrue(os.path.exists(clash), shell)
            open(os.path.join(self.tmp, "go"), "w").close()
            self.assertEqual(first.wait(timeout=60), 0)
            for name in ("clash", "go"):
                os.remove(os.path.join(self.tmp, name))


if __name__ == "__main__":
    unittest.main()
