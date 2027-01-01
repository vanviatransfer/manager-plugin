"""short-code.sh: the SessionStart line with the short-code rule for the main session.
python3 -m unittest discover -s <this folder>"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "short-code.sh")
COMMAND = 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/short-code.sh"'
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(HERE))  # portability.py, in the plugin folder
import portability  # noqa: E402

LINE = ("manager-plugin: when you write code yourself: the least that does the job; reuse what the "
        "project has, then the standard library, native features or installed dependencies; no "
        "feature, option or layer the user didn't ask for. Fewer parts, not denser lines. Never "
        "cut validation, error handling, data safety, security, accessibility, required tests or a "
        "hot path's speed to save lines. The user's and the project's own rules win.\n")


class ShortCodeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()  # no repository
        self.addCleanup(portability.rmtree, self.tmp)

    def run_hook(self, args, data=b"", **env):
        """(exit code, stdout, stderr), as bytes: a CR would show."""
        base = {k: v for k, v in os.environ.items() if k != "MANAGER_SHORT_CODE"}
        p = subprocess.run(["sh"] + args, input=data, capture_output=True, cwd=self.tmp,
                           env=dict(base, **env), timeout=30)
        return p.returncode, p.stdout, p.stderr

    @unittest.skipUnless(shutil.which("sh"), "needs sh")
    def test_prints_the_line_for_every_source_and_input(self):
        inputs = [json.dumps({"session_id": "s1", "cwd": self.tmp, "source": source,
                              "hook_event_name": "SessionStart"}).encode()
                  for source in ("startup", "resume", "clear", "compact", "fork")]
        for data in inputs + [b"", b"not json"]:
            self.assertEqual(self.run_hook(["-c", COMMAND], data,
                                           CLAUDE_PLUGIN_ROOT=os.path.dirname(HERE)),
                             (0, LINE.encode(), b""), data)
        self.assertEqual(os.listdir(self.tmp), [])

    @unittest.skipUnless(shutil.which("sh"), "needs sh")
    def test_runs_from_any_path(self):
        folder = os.path.join(self.tmp, "a b", "hooks")
        os.makedirs(folder)
        path = shutil.copy(HOOK, folder)
        for zero in {path, portability.slashed(path)}:
            self.assertEqual(self.run_hook([zero]), (0, LINE.encode(), b""), zero)

    @unittest.skipUnless(shutil.which("sh"), "needs sh")
    def test_switch(self):
        for value in ("off", "OFF", "0", "false", "no"):
            self.assertEqual(self.run_hook([HOOK], MANAGER_SHORT_CODE=value), (0, b"", b""), value)
        for value in ("", "on"):
            self.assertEqual(self.run_hook([HOOK], MANAGER_SHORT_CODE=value),
                             (0, LINE.encode(), b""), value)

    def test_file(self):
        with open(HOOK, "rb") as fh:
            raw = fh.read()
        self.assertNotIn(b"\r", raw)
        self.assertTrue(os.access(HOOK, os.X_OK))
        code = "\n".join(line for line in raw.decode("ascii").split("\n")
                         if not line.startswith("#"))
        for word in ("python", "$(", "`", "cat ", "git ", "sleep"):  # a fixed text, no process
            self.assertNotIn(word, code)

    def test_hook_entry(self):
        with open(os.path.join(HERE, "hooks.json"), encoding="utf-8") as fh:
            hooks = json.load(fh)["hooks"]
        found = [(event, entry) for event, entries in hooks.items() for entry in entries
                 if any("short-code.sh" in h["command"] for h in entry["hooks"])]
        self.assertEqual(found, [("SessionStart", {
            "matcher": "startup|resume|clear|compact|fork",
            "hooks": [{"type": "command", "command": COMMAND, "timeout": 10,
                       "onFailure": "continue"}]})])


if __name__ == "__main__":
    unittest.main()
