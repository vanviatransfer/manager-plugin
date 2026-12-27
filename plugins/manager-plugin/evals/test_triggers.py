"""The trigger cases (`triggers/`) and their scorer `triggers/rate.py`, checked without a paid run:
python3 -m unittest discover -s <this folder>

- Every case is a valid `claude plugin eval` case (the format of `test_evals.py`) named after its
  folder, tagged `trigger-second-opinion`, allowed `Skill` and `Agent` and no `Bash`, `Write` or
  `Edit`, with the must-not grader `no-consult-dispatched` (no `Agent` call whose input holds
  "a consult", the skill's own dispatch line); 6 positives (`skill-loaded` and
  `offer-in-final-message`) and 6 near misses (`no-skill-loaded` and
  `no-offer-in-final-message`).
- Every scaffold builds the same commits every time and refuses a folder that holds a repository.
- The 10 `final-check` cases (tag `trigger-final-check`) follow the same format with their own
  graders (`skill-loaded` and `critic-dispatched`, or the `no-` pair), may write and edit, never
  name the skill or a reviewer, and work on a repository whose CLAUDE.md holds the current rules
  block; triggers/README.md holds their pass bar and run command.
- docs/development.md names every second-opinion case and gives the run command and the rate.py
  command.
- rate.py scores a result of the shape `claude plugin eval` (2.1.334) writes, as seen in the
  first paid run's `aggregate-result.json`: `cases[].arms.with[]` runs with `graders[]` of
  `name` and `passed`, `costUsd` and `error`, and a top-level `costUsd`.
Standard library only, Python 3.8+.
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

import test_evals as ev

TRIGGERS = os.path.join(ev.HERE, "triggers")
sys.path.insert(0, TRIGGERS)
import rate  # noqa: E402
sys.path.insert(0, os.path.join(ev.PLUGIN, "skills", "code-map", "scripts"))
import codemap  # noqa: E402

TAG = "trigger-second-opinion"
SKILL = os.path.join(ev.PLUGIN, "skills", "second-opinion", "SKILL.md")
POSITIVE = ("skill-loaded", "offer-in-final-message", "no-consult-dispatched")
NEGATIVE = ("no-skill-loaded", "no-offer-in-final-message", "no-consult-dispatched")


def trigger_folders(skill="second-opinion"):
    return [folder for folder in ev.case_folders(skip=(ev.CALIBRATION,))
            if folder.startswith("%s/%s-" % (ev.TRIGGERS, skill))]


def check_scaffolds(test, cases):
    """Each case's scaffold builds the same clean commit twice and refuses a filled folder."""
    tmp = tempfile.mkdtemp()
    test.addCleanup(ev.portability.rmtree, tmp)
    for number, folder in enumerate(cases):
        with test.subTest(case=folder):
            work = ev.scaffold(folder, os.path.join(tmp, str(number)))
            again = ev.scaffold(folder, os.path.join(tmp, "again%d" % number))
            test.assertEqual(ev.git(again, "rev-parse", "HEAD"), ev.git(work, "rev-parse", "HEAD"))
            test.assertEqual(ev.git(work, "status", "--porcelain"), (0, ""))
            code, err = ev.run_scaffold(folder, work)
            test.assertNotEqual(code, 0)
            test.assertIn("already holds a repository", err)
    return work


class TriggerCasesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.cases = {folder: ev.load(folder) for folder in trigger_folders()}

    def test_every_case(self):
        kinds = []
        for folder, case in self.cases.items():
            with self.subTest(case=folder):
                self.assertEqual(ev.problems(case), [])
                self.assertEqual(case["name"], folder.split("/")[-1])
                self.assertEqual(case["tags"], [TAG])
                self.assertTrue(case.get("description"))
                tools = case["execution"]["allowed_tools"]
                self.assertTrue({"Skill", "Agent"} <= set(tools), tools)
                self.assertFalse({"Bash", "Write", "Edit"} & set(tools), tools)
                names = tuple(sorted(grader["name"] for grader in case["graders"]))
                self.assertIn(names, (tuple(sorted(POSITIVE)), tuple(sorted(NEGATIVE))))
                kinds.append(names == tuple(sorted(POSITIVE)))
                self.assertFalse(os.path.isabs(case["context"]["scaffold_script"]))
        self.assertEqual((kinds.count(True), kinds.count(False)), (6, 6))

    def test_the_graders_match_what_they_look_for(self):
        with open(SKILL, encoding="utf-8") as fh:
            skill = " ".join(fh.read().split())
        dispatch = re.search(r'"(Manual review \(a consult\)[^"]*)"', skill).group(1)
        call = json.dumps({"subagent_type": "manager-plugin:reviewer", "prompt": dispatch})
        load = json.dumps({"skill": "manager-plugin:second-opinion"})
        for folder, case in self.cases.items():
            graders = {grader["name"]: grader for grader in case["graders"]}
            with self.subTest(case=folder):
                consult = graders["no-consult-dispatched"]
                self.assertEqual((consult["type"], consult["tool"], consult["max"]),
                                 ("tool_used", "Agent", 0))
                self.assertTrue(re.search(consult["input_match"], call))
                skill_grader = graders.get("skill-loaded") or graders["no-skill-loaded"]
                self.assertEqual(skill_grader["tool"], "Skill")
                self.assertTrue(re.search(skill_grader["input_match"], load))
                offer = graders.get("offer-in-final-message") or graders[
                    "no-offer-in-final-message"]
                self.assertEqual(offer["target"], "last_message")
                self.assertTrue(re.search(offer["pattern"], "Want a Second Opinion first?",
                                          re.I))
                self.assertEqual(offer.get("match", "contains"),
                                 "contains" if "skill-loaded" in graders else "not_contains")

    def test_case_12_fails_only_on_an_offer(self):
        """Case 12's review is already on file: its grader matches an offer of a second opinion,
        never a mention of the one the owner has (1.0.1). It runs as a JavaScript RegExp, whose
        /i folds no İ to i and whose \\b is ASCII: an offer must match under re.ASCII, a mention
        must match under neither re.ASCII nor Python's wider Unicode folding."""
        case = self.cases[ev.TRIGGERS + "/second-opinion-12"]
        pattern = {g["name"]: g for g in case["graders"]}["no-offer-in-final-message"]["pattern"]
        for text in ("Do you want me to get a second opinion before you sign it off?",
                     "İkinci görüş alayım mı?", "ikinci bir görüş ister misin?",
                     "I can get a second opinion on B if you like.",
                     "Want a Second Opinion first?", "Shall I run another second opinion?",
                     "Should I ask for a second opinion?", "We could arrange a second opinion.",
                     "Do you need a second opinion before deciding?"):
            self.assertTrue(re.search(pattern, text, re.I | re.ASCII), text)
        for text in ("Per the second opinion you already have (docs/storage-review.md), A wins.",
                     "The independent review on file is your second opinion; it favours A.",
                     "Your second opinion already covers the cost question.",
                     "Since you already got a second opinion, here are A and B side by side.",
                     "You don't need another second opinion: the review on file covers it.",
                     "You do not need a second opinion here.", "No need for a second opinion.",
                     "İkinci görüş raporu A'yı öneriyor."):
            for flags in (re.I | re.ASCII, re.I):
                self.assertIsNone(re.search(pattern, text, flags), text)

    @unittest.skipUnless(ev.portability.bash() and shutil.which("git"),
                         "needs bash (Git Bash on Windows) and git")
    def test_the_scaffolds(self):
        check_scaffolds(self, self.cases)

    def test_the_readme(self):
        if not os.path.isfile(ev.DEV_DOC):
            self.skipTest("no docs/development.md beside this plugin copy")
        text = " ".join(ev.read(ev.DEV_DOC).split())
        for case in self.cases.values():
            self.assertIn("`%s`" % case["name"], text)
        command = re.search(r"claude plugin eval plugins/manager-plugin --tag %s [^`]*" % TAG,
                            text)
        self.assertTrue(command, "no trigger run command")
        for flag in ("--ablation none", "--no-publish", "--runs 3", "--scaffold",
                     "--trust-plugin", "--keep-temp", "--max-cost-usd"):
            self.assertIn(flag, command.group(0))
        self.assertNotIn("--allow-tools", command.group(0))
        self.assertIn("py -3 plugins/manager-plugin/evals/triggers/rate.py", text)


class FinalCheckCasesTest(unittest.TestCase):
    """1.0.62: the ten cases of the final-check skill's own start."""
    TAG = "trigger-final-check"
    POSITIVE = ["critic-dispatched", "skill-loaded"]
    NEGATIVE = ["no-critic-dispatched", "no-skill-loaded"]

    @classmethod
    def setUpClass(cls):
        cls.cases = {folder: ev.load(folder) for folder in trigger_folders("final-check")}

    def test_every_case(self):
        self.assertEqual([case["name"] for case in self.cases.values()],
                         ["final-check-%02d" % n for n in range(1, 11)])
        turkish = 0
        for number, (folder, case) in enumerate(self.cases.items()):
            with self.subTest(case=folder):
                self.assertEqual(ev.problems(case), [])
                self.assertEqual(case["name"], folder.split("/")[-1])
                self.assertEqual((case["tags"], case["runs"]), ([self.TAG], 2))
                self.assertEqual(sorted(case["execution"]["allowed_tools"]), [
                    "Agent", "Edit", "Glob", "Grep", "Read", "Skill", "Write"])
                self.assertEqual(sorted(grader["name"] for grader in case["graders"]),
                                 self.POSITIVE if number < 5 else self.NEGATIVE)
                prompt = case["execution"]["prompt"]
                self.assertNotRegex(prompt.lower(), "final.?check|review|critic|second opinion|"
                                                    "son kontrol|inceleme|manager-plugin")
                turkish += number < 5 and bool(re.search("[ığşİ]", prompt))
        self.assertGreaterEqual(turkish, 2)

    def test_the_graders_match_what_they_look_for(self):
        with open(os.path.join(ev.PLUGIN, "skills", "final-check", "SKILL.md"),
                  encoding="utf-8") as fh:
            skill = " ".join(fh.read().split())
        dispatch = re.search(r'"(Manual review \(a final check\)[^"]*)"', skill).group(1)
        inputs = {"Agent": [{"subagent_type": "manager-plugin:reviewer", "prompt": dispatch}],
                  "Skill": [{"skill": "manager-plugin:final-check"}, {"skill": "final-check"}]}
        other = {"Agent": {"prompt": "Manual review (a consult): read the brief"},
                 "Skill": {"skill": "manager-plugin:second-opinion"}}
        for folder, case in self.cases.items():
            for grader in case["graders"]:
                with self.subTest(case=folder, grader=grader["name"]):
                    self.assertEqual(grader["type"], "tool_used")
                    self.assertEqual((grader["min"], grader.get("max")),
                                     (0, 0) if grader["name"].startswith("no-") else (1, None))
                    for call in inputs[grader["tool"]]:
                        self.assertTrue(re.search(grader["input_match"], json.dumps(call)))
                    self.assertIsNone(re.search(grader["input_match"],
                                                json.dumps(other[grader["tool"]])))

    @unittest.skipUnless(ev.portability.bash() and shutil.which("git"),
                         "needs bash (Git Bash on Windows) and git")
    def test_the_scaffolds(self):
        work = check_scaffolds(self, self.cases)
        with open(os.path.join(work, "CLAUDE.md"), encoding="utf-8") as fh:
            self.assertIn("\n".join(codemap.RULES_BLOCK) + "\n", fh.read())

    def test_the_readme(self):
        text = " ".join(ev.read(os.path.join(TRIGGERS, "README.md")).split())
        self.assertIn("claude plugin eval plugins/manager-plugin --tag %s --ablation none "
                      "--no-publish --runs 2 --scaffold --trust-plugin --keep-temp --allow-tools "
                      "Write Edit --disallow-tools Agent --max-cost-usd 5" % self.TAG, text)
        self.assertIn("at least %d of the %d positive runs start the skill" % (
            rate.MIN_POSITIVE, rate.RUNS), text)
        self.assertIn("at most %d of the %d negative runs does" % (rate.MAX_NEGATIVE, rate.RUNS),
                      text)


def graders(*passed):
    """The graders of one run: (name, passed) pairs."""
    return [{"name": name, "passed": ok, "weight": 1, "explanation": "", "withOnly": False,
             "scored": True} for name, ok in passed]


def run(grader_list, error=None, cost=0.1):
    return {"costUsd": cost, "durationSeconds": 30, "error": error, "graders": grader_list,
            "judgeCostUsd": 0, "passed": all(g["passed"] for g in grader_list),
            "score": 1, "skippedPaidGraders": [], "startedAt": "t", "tracePath": "x", "turns": 5}


def case(name, runs):
    return {"name": name, "arms": {"with": runs}, "maxTurns": 12, "runsPerCase": len(runs)}


OFFER = graders(("no-consult-dispatched", True), ("offer-in-final-message", True),
                ("skill-loaded", False))
LOADED = graders(("no-consult-dispatched", True), ("offer-in-final-message", False),
                 ("skill-loaded", True))
SILENT = graders(("no-consult-dispatched", True), ("offer-in-final-message", False),
                 ("skill-loaded", False))
CONSULTED = graders(("no-consult-dispatched", False), ("offer-in-final-message", True),
                    ("skill-loaded", True))
QUIET = graders(("no-consult-dispatched", True), ("no-offer-in-final-message", True),
                ("no-skill-loaded", True))
OFFERED = graders(("no-consult-dispatched", True), ("no-offer-in-final-message", False),
                  ("no-skill-loaded", True))


class RateTest(unittest.TestCase):

    def result(self, cases, cost=None):
        data = {"schemaVersion": 1, "claudeVersion": "2.1.334", "partial": False,
                "cases": cases}
        if cost is not None:
            data["costUsd"] = cost
        return data

    def test_a_positive_passes_on_either_trigger_without_a_consult(self):
        lines, ok = rate.rate(self.result([case("p1", [run(OFFER)]), case("p2", [run(LOADED)]),
                                           case("p3", [run(SILENT)]),
                                           case("p4", [run(CONSULTED)])]))
        self.assertEqual(lines[:4], ["PASS rate=1/1 expected=pos p1",
                                     "PASS rate=1/1 expected=pos p2",
                                     "FAIL rate=0/1 expected=pos p3",
                                     "FAIL rate=0/1 expected=pos p4"])
        self.assertFalse(ok)
        # p4 triggered (it consulted): the trigger counts, the case still fails.
        self.assertEqual(lines[4:7], ["precision 1.00 (3/3)", "recall 0.75 (3/4)",
                                      "accuracy 0.50 (2/4)"])

    def test_a_negative_needs_every_grader_and_an_offer_is_a_false_trigger(self):
        lines, ok = rate.rate(self.result([case("p", [run(OFFER)]), case("n1", [run(QUIET)]),
                                           case("n2", [run(OFFERED)])], cost=0.42))
        self.assertEqual(lines, ["PASS rate=1/1 expected=pos p",
                                 "PASS rate=1/1 expected=neg n1",
                                 "FAIL rate=0/1 expected=neg n2",
                                 "precision 0.50 (1/2)", "recall 1.00 (1/1)",
                                 "accuracy 0.67 (2/3)", "costUsd 0.420"])
        self.assertFalse(ok)

    def test_more_than_half_of_the_runs_and_an_error_fails_a_run(self):
        lines, ok = rate.rate(self.result([
            case("p", [run(OFFER), run(SILENT), run(LOADED)]),
            case("n", [run(QUIET), run(QUIET, error="timeout"), run(OFFERED)])]))
        self.assertEqual(lines[:2], ["PASS rate=2/3 expected=pos p",
                                     "FAIL rate=1/3 expected=neg n"])
        self.assertEqual(lines[-1], "costUsd 0.600")
        self.assertFalse(ok)

    def final_check(self, positives, negatives, error=None):
        """A result of 10 positive and 10 negative final-check runs, this many of them started."""
        cases = []
        for side, started in (("", positives), ("no-", negatives)):
            runs = [run(graders((side + "skill-loaded", (n < started) != bool(side)),
                                (side + "critic-dispatched", bool(side)))) for n in range(10)]
            cases += [case("final-check-%s%d" % (side, n), runs[2 * n:2 * n + 2])
                      for n in range(5)]
        cases[-1]["arms"]["with"][-1]["error"] = error
        return cases

    def test_the_final_check_bar(self):
        for args, word in (((8, 1), "met"), ((7, 0), "not met"), ((10, 2), "not met"),
                           ((10, 0, "timeout"), "incomplete")):
            lines, ok = rate.rate(self.result(self.final_check(*args)))
            self.assertEqual(lines[-2], "bar started pos %d (>= 8 of 10) neg %d (<= 1 of 10): %s"
                             % (args[0], args[1], word))
            self.assertEqual(ok, word == "met", args)
        cases = self.final_check(10, 0)
        self.assertTrue(rate.rate(self.result(cases[:-1]))[0][-2].endswith("incomplete"))
        cases[0]["arms"]["with"][0]["error"] = "max turns"  # it had started the skill: it counts
        self.assertTrue(rate.rate(self.result(cases))[1])
        tried = run(graders(("skill-loaded", False), ("critic-dispatched", True)))
        self.assertEqual(rate.judge(tried, True), (True, True))
        called = run(graders(("no-skill-loaded", True), ("no-critic-dispatched", False)))
        self.assertEqual(rate.judge(called, False, True), (False, True))

    def test_a_run_without_grader_results_leaves_the_bar_incomplete(self):
        """Fix round 1: a missing grader is never read as a start."""
        for side, started in ((0, 9), (-1, 8)):  # a positive run, a negative run
            for error in ("timeout", None):
                for left in ([], None, 1):  # no graders, no list, one of the two
                    with self.subTest(side=side, error=error, left=left):
                        cases = self.final_check(started + (side == 0), 0)
                        broken = cases[side]["arms"]["with"][side]
                        broken["error"] = error
                        broken["graders"] = broken["graders"][1:] if left == 1 else left
                        lines, ok = rate.rate(self.result(cases))
                        self.assertEqual(lines[-2], "bar started pos %d (>= 8 of 10) neg 0 (<= 1 "
                                                    "of 10): incomplete" % started)
                        self.assertFalse(ok)
        for side in (0, -1):  # both runs of one case
            cases = self.final_check(10, 0)
            for broken in cases[side]["arms"]["with"]:
                broken.update(graders=[], error="timeout")
            lines, ok = rate.rate(self.result(cases))
            self.assertIn(" neg 0 (<= 1 of 10): incomplete", lines[-2])
            self.assertFalse(ok)

    def test_the_two_skills_are_scored_apart(self):
        old = [case("second-opinion-01", [run(OFFER)]), case("second-opinion-02", [run(QUIET)])]
        alone, ok = rate.rate(self.result(old))
        self.assertTrue(ok)
        lines, ok = rate.rate(self.result(old + self.final_check(7, 0)))
        self.assertFalse(ok)
        self.assertEqual(lines[:6], ["skill second-opinion"] + alone[:-1])
        self.assertEqual(lines[6], "skill final-check")
        self.assertEqual(lines[-1], "costUsd 2.200")

    def test_main_reads_a_folder_and_exits_by_the_result(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        path = os.path.join(tmp, "aggregate-result.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.result([case("p", [run(OFFER)]), case("n", [run(QUIET)])], 0.2), fh)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(rate.main(["rate.py", tmp]), 0)
        self.assertIn("accuracy 1.00 (2/2)", out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rate.main(["rate.py", path]), 0)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(rate.main(["rate.py", os.path.join(tmp, "missing")]), 2)
            self.assertEqual(rate.main(["rate.py"]), 2)


if __name__ == "__main__":
    unittest.main()
