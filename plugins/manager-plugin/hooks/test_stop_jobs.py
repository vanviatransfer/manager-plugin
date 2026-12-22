"""Tests for stop-jobs.sh (SubagentStop) and its logic, skills/manager/scripts/stop_jobs.py, on
fixture inputs in the shapes a SubagentStop input had on Claude Code 2.1.334.
python3 -m unittest discover -s <this folder>"""
import json
import os
import shutil
import subprocess
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(HERE))  # portability.py, in the plugin folder
import portability  # noqa: E402
from test_prefer_plugin_agents import ENV, MANAGER  # noqa: E402

sys.path.insert(0, os.path.join(MANAGER, "scripts"))
import stop_jobs  # noqa: E402

HOOK = os.path.join(HERE, "stop-jobs.sh")


def shell(status="running", command="sleep 40", ident="b5q87zp1z"):
    return {"id": ident, "type": "shell", "status": status, "description": "wait for the build",
            "command": command}


def stop(tasks, agent="manager-plugin:worker", active=False):
    """A SubagentStop input as measured: the fields a foreground agent's stop carried."""
    return {"session_id": "s1", "transcript_path": "/t/s1.jsonl", "cwd": "C:\\r",
            "permission_mode": "default", "hook_event_name": "SubagentStop",
            "stop_hook_active": active, "agent_id": "a1b2c3", "agent_type": agent,
            "agent_transcript_path": "/t/s1/subagents/agent-a1b2c3.jsonl",
            "last_assistant_message": "done", "background_tasks": tasks, "session_crons": []}


# A background-dispatched agent lists itself, as a running `subagent` entry.
ITSELF = {"id": "a1b2c3", "type": "subagent", "status": "running", "description": "the task"}

BLOCKED = (
    stop([shell()]),
    stop([ITSELF, shell()]),  # dispatched in the background, with its own shell job
    stop([shell("completed", "make", "b1"), shell()]),
    stop([shell()], agent="manager-plugin:implementer"),
    stop([shell()], agent="manager-plugin:reviewer"),
    stop([shell()], agent="manager-plugin:researcher"),
    stop([shell()], agent="manager-plugin:fallback"),
)
ALLOWED = (
    stop([]),
    stop([ITSELF]),  # only itself: a subagent entry never counts
    stop([shell("completed")]),
    stop([shell("killed")]),
    stop([shell()], active=True),  # already held back once
    stop([ITSELF, shell()], active=True),
    stop([shell()], agent="general-purpose"),
    stop([shell()], agent="other-plugin:worker"),
    stop([{"type": "subagent", "status": "running", "command": "x"}]),
)


class LogicTest(unittest.TestCase):
    def test_a_running_shell_job_holds_the_agent_back(self):
        for data in BLOCKED:
            text = stop_jobs.reason(data)
            self.assertIsNotNone(text, data)
            self.assertTrue(text.startswith("manager-plugin: your background job `sleep 40`"),
                            text)
            self.assertIn("is still running: it is killed when you stop or, if you run in the "
                          "background, ends later and wakes you after your report. Wait for it to "
                          "finish, then put its result", text)
            self.assertTrue(text.endswith("; stop a helper, such as a dev server, yourself."),
                            text)
            self.assertNotIn("task tool", text)  # no plugin agent has a task-stop tool
            self.assertIn("final report", text)

    def test_the_rest_is_allowed(self):
        for data in ALLOWED:
            self.assertIsNone(stop_jobs.reason(data), data)

    def test_a_missing_or_odd_field_is_allowed(self):
        for data in ({}, [], "x", dict(stop([shell()]), stop_hook_active=None),
                     dict(stop([shell()]), background_tasks="x"),
                     {k: v for k, v in stop([shell()]).items() if k != "stop_hook_active"}):
            self.assertIsNone(stop_jobs.reason(data), data)
        self.assertIsNotNone(stop_jobs.reason(stop(["x", None, shell()])))  # strays skipped

    def test_many_jobs_are_named_up_to_three(self):
        text = stop_jobs.reason(stop([shell(command="job%d" % i, ident="b%d" % i)
                                      for i in range(5)]))
        self.assertIn("`job2` (b2) and 2 more", text)
        self.assertNotIn("job3", text)

    def test_a_long_or_odd_command_is_cut_and_cleaned(self):
        text = stop_jobs.reason(stop([shell(command="x" * 200 + "\n`y`")]))
        self.assertIn("x" * 60 + "...", text)
        self.assertNotIn("\n", text)


OUT = " Output is being written to: C:\\t\\tasks\\%s.output. You will be notified."
RUNNING = "Command running in background with ID: %s." + OUT
MOVED = "Command was moved to the background (ID: %s) after running for 180s." + OUT
TIMED_OUT = ("Command did not complete within its 600s timeout and was moved to the background "
             "(ID: %s)." + OUT)
# Read from the 2.1.352 binary, not seen in a transcript.
BY_USER = "Command was manually backgrounded by user with ID: %s." + OUT
FOR_MESSAGE = ("Command was moved to the background (ID: %s) so that a message that arrived while "
               "it was running can reach you; it was not interrupted." + OUT)


def result(content, **more):
    """A transcript line with one tool result, as Claude Code writes it."""
    return dict({"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t1", "content": content}]}}, **more)


def started(ident, wording=RUNNING):
    return result(wording % (ident, ident))


class OwnerTest(unittest.TestCase):
    """1.0.39: only a job whose start is in the agent's own transcript holds it back."""

    def setUp(self):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        folder = os.path.join(tmp.name, "\u00f6zel klas\u00f6r")
        os.makedirs(folder)
        self.path = os.path.join(folder, "agent-a1.jsonl")

    def transcript(self, *lines):
        """`lines`: objects, or bytes for a raw line."""
        with open(self.path, "wb") as fh:
            for line in lines:
                fh.write(line if isinstance(line, bytes) else
                         json.dumps(line, ensure_ascii=False).encode("utf-8") + b"\n")

    def reason(self, *jobs):
        return stop_jobs.reason(dict(stop(list(jobs)), agent_transcript_path=self.path))

    def test_each_start_message(self):
        for wording in (RUNNING, MOVED, TIMED_OUT, BY_USER, FOR_MESSAGE):
            for before in ("", "some output\n", "x" * 5000 + "\r\n", "b5q87zp1z first\n"):
                text = before + wording % ("b5q87zp1z", "b5q87zp1z")
                for content in (text, [{"type": "image"}, {"type": "text", "text": text}]):
                    self.transcript(result("\u00e7"), result(content))
                    self.assertIsNotNone(self.reason(shell()), text[-150:])

    def test_a_structured_id(self):
        self.transcript(result("", toolUseResult={"backgroundTaskId": "b5q87zp1z"}))
        self.assertIsNotNone(self.reason(shell()))
        self.transcript(result("", toolUseResult={"backgroundTaskId": "bother"}))
        self.assertIsNone(self.reason(shell()))

    def test_a_mention_is_no_start(self):
        text = RUNNING % ("b5q87zp1z", "b5q87zp1z")
        hold = stop_jobs.reason(stop([shell()]))
        self.assertIn("(b5q87zp1z)", hold)
        for line in (
                {"type": "user", "message": {"role": "user", "content": text}},  # a prompt
                {"type": "user", "message": {"role": "user", "content": [
                    {"type": "text", "text": text}, {"type": "other", "content": text}]}},
                {"type": "user", "message": {"role": "user", "content": hold}},
                {"type": "user", "message": {"role": "user", "content":
                    "<task-notification><task-id>b5q87zp1z</task-id></task-notification>"}},
                {"type": "assistant", "message": {"role": "assistant", "content": [
                    {"type": "tool_use", "name": "Bash", "input": {"command": text}}]}},
                {"type": "attachment", "message": {"content": [
                    {"type": "tool_result", "content": text}]}},
                result(hold), result("C:\\t\\tasks\\b5q87zp1z.output"), result("b5q87zp1z"),
                result("In the background: b5q87zp1z"),
                result(json.dumps(started("b5q87zp1z"))),  # another transcript, printed
                result("see `%s`" % text),
                result("   1\t" + text), result("a.log:12:" + text),  # a file read, grep
                result("Command `x` in background with ID: b5q87zp1z"),
                result("Command background " + "x" * 300 + " ID: b5q87zp1z"),
                started("b5q87zp1z9"), started("b5q87zp1z-2"), started("xb5q87zp1z"),
                started("another")):
            self.transcript(line)
            self.assertIsNone(self.reason(shell()), line)

    def test_only_own_jobs_are_named(self):
        self.transcript(started("bown"), result("C:\\t\\tasks\\bforeign.output"))
        text = self.reason(shell(command="theirs", ident="bforeign"),
                           shell(command="mine", ident="bown"))
        self.assertIn("job `mine` (bown) is", text)
        self.assertNotIn("theirs", text)
        self.assertNotIn("more", text)
        self.assertIsNone(self.reason(shell(ident="bforeign")))

    def test_an_unknown_owner_holds_back(self):
        self.assertIsNotNone(self.reason(shell()), "no such file")
        for path in (None, "", 0, 7, [], os.path.dirname(self.path)):
            self.assertIsNotNone(stop_jobs.reason(
                dict(stop([shell()]), agent_transcript_path=path)), path)
        data = stop([shell()])
        del data["agent_transcript_path"]
        self.assertIsNotNone(stop_jobs.reason(data))
        self.transcript(result("x"))
        with mock.patch("builtins.open", side_effect=PermissionError):
            self.assertIsNotNone(self.reason(shell()), "unreadable")
        for ident in (None, "", 5, [], "a b"):
            text = self.reason(shell(command="mine", ident=ident), shell(command="theirs"))
            self.assertIn("`mine`", text)
            self.assertNotIn("theirs", text)

    def test_odd_lines(self):
        """A line that can't be parsed may be the start; one that parses to no message is none."""
        self.transcript(json.dumps(started("b5q87zp1z")).encode("utf-8")[:-9])
        self.assertIsNotNone(self.reason(shell()))
        for line in (b'["b5q87zp1z"]\n', b'"b5q87zp1z"\n', b"{cut\n", b"\xff\n", b"",
                     {"type": "user", "id": "b5q87zp1z"},
                     {"type": "user", "message": {"content": ["b5q87zp1z", None]}},
                     result(None, id="b5q87zp1z"), result([None, "x"], id="b5q87zp1z")):
            self.transcript(line)
            self.assertIsNone(self.reason(shell()), line)

    @unittest.skipIf(shutil.which("sh") is None, "no sh on PATH: the hook cannot run here")
    def test_the_hook_reads_the_transcript(self):
        """The path has a space and non-ASCII letters, and on Windows backslashes."""
        self.transcript(started("bown"))
        for ident, held in (("bown", True), ("bforeign", False)):
            for ascii_only in (True, False):
                data = json.dumps(dict(stop([shell(ident=ident)]),
                                       agent_transcript_path=self.path), ensure_ascii=ascii_only)
                p = subprocess.run(["sh", HOOK], input=data.encode("utf-8"), capture_output=True,
                                   env=ENV, timeout=60)
                self.assertEqual((p.returncode, p.stderr), (0, b""))
                self.assertEqual(b"(bown)" in p.stdout, held)
                self.assertEqual(bool(p.stdout), held)


@unittest.skipIf(shutil.which("sh") is None, "no sh on PATH: the hook cannot run here")
class HookTest(unittest.TestCase):
    def run_hook(self, data, raw=None):
        p = subprocess.run(["sh", HOOK], input=raw if raw is not None else
                           json.dumps(data).encode(), capture_output=True, env=ENV, timeout=60)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def test_the_hook_blocks_once_with_a_decision(self):
        for data in BLOCKED:
            code, out, err = self.run_hook(data)
            self.assertEqual((code, err), (0, ""), data)
            got = json.loads(out)
            self.assertEqual(got["decision"], "block")
            self.assertTrue(got["reason"].startswith("manager-plugin: your background job"))

    def test_the_hook_is_silent_otherwise(self):
        for data in ALLOWED:
            self.assertEqual(self.run_hook(data), (0, "", ""), data)
        self.assertEqual(self.run_hook(None, b"not json \"manager-plugin:\" \"shell\" "
                                             b"\"running\""), (0, "", ""))
        self.assertEqual(self.run_hook(None, b""), (0, "", ""))

    def test_the_prefilter_needs_all_three_words(self):
        with open(HOOK, encoding="utf-8") as fh:
            text = fh.read()
        for word in ("'\"stop_hook_active\":true'", "'\"manager-plugin:'", "'\"shell\"'",
                     "'\"running\"'"):
            self.assertIn(word, text)
        self.assertLess(text.index("'\"running\"'"), text.index('. "$here/find-python.sh"'))


if __name__ == "__main__":
    unittest.main()
