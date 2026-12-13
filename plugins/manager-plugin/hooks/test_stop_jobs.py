"""Tests for stop-jobs.sh (SubagentStop) and its logic, skills/manager/scripts/stop_jobs.py, on
fixture inputs in the shapes a SubagentStop input had on Claude Code 2.1.334.
python3 -m unittest discover -s <this folder>"""
import json
import os
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(HERE))  # portability.py, in the plugin folder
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
            self.assertIn("killed when you stop", text)
            self.assertIn("Wait for it to finish, then put its result", text)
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
