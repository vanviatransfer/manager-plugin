"""session_record.py (1.0.10): the session record of work outside a manager run, written by the
SubagentStop hook and the owner-side outcome commands, on synthetic inputs and transcripts.
python3 -m unittest discover -s <this folder>"""
import contextlib
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import record_check
import session_record

SID = "5e55a1d0-0000-4000-8000-000000000001"
HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "hooks",
                    "session-record.sh")
REVIEW = ("Done.\n```\nVERDICT: CHANGES REQUIRED\nReviewed SHA: abc\nBlockers:\n"
          "B1. a lock is not released\nB2. a test is missing\n```\nN1. a note\n")


class SessionRecordTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        self.config = os.path.join(self.tmp, "config")
        self.repo = os.path.join(self.tmp, "shop")
        os.makedirs(os.path.join(self.repo, ".git"))
        os.makedirs(os.path.join(self.repo, "src"))
        os.makedirs(self.home)
        os.makedirs(os.path.join(self.config, "manager-plugin"))
        env = {"HOME": self.home, "CLAUDE_CONFIG_DIR": self.config, "MANAGER_RETRO": "on"}
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)
        self.runs = os.path.join(self.home, ".claude", "manager-runs")

    def agent(self, agent, kind="reviewer"):
        """A subagent transcript of SID under the config folder."""
        folder = os.path.join(self.config, "projects", "p", SID, "subagents")
        os.makedirs(folder, exist_ok=True)
        record = {"type": "assistant", "timestamp": "2026-01-01T00:00:00Z",
                  "message": {"id": "m1", "model": "sonnet", "stop_reason": "end_turn",
                              "content": [{"type": "text", "text": REVIEW}],
                              "usage": {"input_tokens": 10, "output_tokens": 5,
                                        "cache_read_input_tokens": 1000}}}
        path = os.path.join(folder, "agent-%s.jsonl" % agent)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
        with open(os.path.join(folder, "agent-%s.meta.json" % agent), "w",
                  encoding="utf-8") as fh:
            json.dump({"agentType": "manager-plugin:" + kind}, fh)
        return path

    def stop(self, agent="a1b2c3", kind="reviewer", message=REVIEW, **more):
        data = {"session_id": SID, "transcript_path": "/t/s.jsonl",
                "cwd": os.path.join(self.repo, "src"), "hook_event_name": "SubagentStop",
                "stop_hook_active": False, "agent_id": agent,
                "agent_type": "manager-plugin:" + kind, "last_assistant_message": message,
                "background_tasks": []}
        data.update(more)
        return data

    def files(self):
        return sorted(glob.glob(os.path.join(self.runs, "*.md")))

    def lines(self):
        files = self.files()
        self.assertEqual(len(files), 1, files)
        with open(files[0], encoding="utf-8") as fh:
            return fh.read().splitlines()

    def test_switch_off_writes_nothing(self):
        with mock.patch.dict(os.environ, {"MANAGER_RETRO": "off"}):
            session_record.hook(self.stop())
        with mock.patch.dict(os.environ, {"MANAGER_RETRO": ""}):
            session_record.hook(self.stop())  # no flag file
        self.assertEqual(self.files(), [])
        with mock.patch.dict(os.environ, {"MANAGER_RETRO": ""}):
            open(os.path.join(self.config, "manager-plugin", "retro"), "w").close()
            session_record.hook(self.stop())  # the flag file
        self.assertEqual(len(self.files()), 1)

    def test_manager_run_marker_writes_nothing(self):
        os.makedirs(os.path.join(self.runs, "active"))
        open(os.path.join(self.runs, "active", SID), "w").close()
        session_record.hook(self.stop())
        self.assertEqual(self.files(), [])

    def test_a_stop_held_back_by_stop_jobs_writes_nothing(self):
        job = [{"type": "shell", "status": "running", "command": "sleep 60"}]
        session_record.hook(self.stop(message="still waiting", background_tasks=job))
        self.assertEqual(self.files(), [])
        session_record.hook(self.stop(background_tasks=job, stop_hook_active=True))
        self.assertEqual(self.lines()[3:][-1], "task | a1b2c3 | reviewer | CHANGES REQUIRED | 2")
        self.assertEqual(sum(line.startswith("task |") for line in self.lines()[3:]), 1)

    def test_an_invalid_session_id_writes_nothing(self):
        for session in (None, "", "../x", ["x"], "a b"):
            session_record.hook(self.stop(session_id=session))
        data = self.stop()
        data.pop("session_id")
        session_record.hook(data)
        self.assertEqual(self.files(), [])

    def test_other_agents_write_nothing(self):
        for kind in ("implementer", "critic"):
            session_record.hook(self.stop(kind=kind))
        session_record.hook(dict(self.stop(), agent_type="general-purpose"))
        session_record.hook(dict(self.stop(), agent_type="other-plugin:reviewer"))
        self.assertEqual(self.files(), [])

    def test_reviewer_stop_writes_header_usage_and_task(self):
        self.agent("a1b2c3")
        session_record.hook(self.stop())
        self.agent("d4e5f6", "worker")
        session_record.hook(self.stop("d4e5f6", "worker", "Done, all green."))
        lines = self.lines()
        name = os.path.basename(self.files()[0])
        self.assertRegex(name, r"^\d{4}-\d{2}-\d{2}-shop-S5e55a1d0\.md$")
        self.assertRegex(lines[0], r"^# shop S5e55a1d0 · session %s · plugin \S+ · session "
                                   r"record$" % SID)
        self.assertEqual(lines[1:3], [session_record.TASK_COLUMNS, record_check.COLUMNS[1]])
        self.assertTrue(lines[3].startswith("usage | a1b2c3 | manager-plugin:reviewer | sonnet"),
                        lines[3])
        self.assertEqual(len(lines[3].split(" | ")), 20)  # 1.0.31: + three gap fields
        self.assertEqual(lines[4], "task | a1b2c3 | reviewer | CHANGES REQUIRED | 2")
        self.assertTrue(lines[5].startswith("usage | d4e5f6 | "), lines[5])
        self.assertEqual(lines[6], "task | d4e5f6 | worker | none | 0")
        self.assertEqual(len(lines), 7)
        text = "\n".join(lines)
        self.assertNotIn("released", text)  # no message text stored
        self.assertNotIn(self.tmp, text)

    def test_later_append_goes_to_the_existing_file(self):
        os.makedirs(self.runs)
        old = os.path.join(self.runs, "2020-01-01-other-S5e55a1d0.md")
        with open(old, "w", encoding="utf-8") as fh:
            fh.write("# other S5e55a1d0 · plugin 1.0.10 · session record\n")
        session_record.hook(self.stop(message="VERDICT: PASS"))
        self.assertEqual(self.files(), [old])
        self.assertEqual(self.lines()[-1], "task | a1b2c3 | reviewer | PASS | 0")

    def test_verdict_from_the_transcript_when_no_message(self):
        path = self.agent("a1b2c3")
        session_record.hook(self.stop(message=None, agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | a1b2c3 | reviewer | CHANGES REQUIRED | 2")

    def handback(self, agent, text="", report=REVIEW, more=None):
        """A transcript whose last assistant record holds `text` and a SubagentHandback call
        with `report` as its message (1.0.12); `more` records come after it."""
        folder = os.path.join(self.config, "projects", "p", SID, "subagents")
        os.makedirs(folder, exist_ok=True)
        content = ([{"type": "text", "text": text}] if text else []) + [
            {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "x"}},
            {"type": "tool_use", "id": "t2", "name": "SubagentHandback",
             "input": {"message": report}}]
        records = [{"type": "assistant", "message": {"id": "m0", "content": [
                       {"type": "tool_use", "id": "t0", "name": "SubagentHandback",
                        "input": {"message": "VERDICT: PASS"}}]}},
                   {"type": "user", "message": {"content": "go on"}},
                   {"type": "assistant", "message": {"id": "m1", "content": content}}]
        path = os.path.join(folder, "agent-%s.jsonl" % agent)
        with open(path, "w", encoding="utf-8") as fh:
            for record in records + list(more or ()):
                fh.write(json.dumps(record) + "\n")
        return path

    def test_verdict_from_a_handback_call(self):
        """1.0.12: a report handed back as a SubagentHandback input, with no final text or no
        verdict line in it, gives the verdict and blockers; the agent's last such call counts."""
        wrapped = REVIEW.replace("VERDICT:", "**VERDICT:**")
        path = self.handback("a1b2c3", report=wrapped)
        self.assertEqual(session_record.last_handback(path), wrapped)
        session_record.hook(self.stop(message="", agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | a1b2c3 | reviewer | CHANGES REQUIRED | 2")
        path = self.handback("d4e5f6", text="Handing back now.")
        session_record.hook(self.stop("d4e5f6", message="Handing back now.",
                                      agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | d4e5f6 | reviewer | CHANGES REQUIRED | 2")
        path = self.handback("e5f6a7", report="**Verdict**: adopt it")
        session_record.hook(self.stop("e5f6a7", "researcher", message=None,
                                      agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | e5f6a7 | researcher | consult | 0")

    def test_a_final_check_is_no_review_without_a_verdict(self):
        """1.0.62: the critic answers `Open: <n>`; the line says so, never `none`."""
        session_record.hook(self.stop(message="Open: 2\n1. no notes page\n2. no test"))
        self.assertEqual(self.lines()[-1], "task | a1b2c3 | reviewer | final-check | 2")

    def test_a_trial_beside_the_critic_is_told_apart(self):
        """1.0.64: two agents of one round; the trial's first line is `Open (trial): <n>`."""
        session_record.hook(self.stop(message="Open: 2\n1. no notes page\n2. no test"))
        session_record.hook(self.stop("b2c3d4", message="Open (trial): 1\n1. a.md:3 against a.md:9\n"
                                                        "Steps gone through: 1 to 4"))
        self.assertEqual([line for line in self.lines() if line.startswith("task | ")][-2:],
                         ["task | a1b2c3 | reviewer | final-check | 2",
                          "task | b2c3d4 | reviewer | final-check-trial | 1"])

    def test_mixed_case_verdict_from_a_handback_only(self):
        """Fix round 1: a reviewer whose only report is a handback starting `**Verdict: PASS**`
        records PASS, not consult."""
        path = self.handback("b2c3d4", report="**Verdict: PASS**\nBlockers: none")
        session_record.hook(self.stop("b2c3d4", message="", agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | b2c3d4 | reviewer | PASS | 0")

    def test_handback_from_an_earlier_round_is_not_read(self):
        """Fix round 1: a resumed agent whose latest round ends in text without a verdict does
        not re-record the previous round's handback verdict."""
        path = self.handback("c3d4e5", more=[
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "t2", "content": "ok"}]}},
            {"type": "user", "message": {"content": [{"type": "text", "text": "a question"}]}},
            {"type": "assistant", "message": {"id": "m2", "content": [
                {"type": "text", "text": "The answer is yes."}]}}])
        self.assertEqual(session_record.last_handback(path), "")
        session_record.hook(self.stop("c3d4e5", message="The answer is yes.",
                                      agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | c3d4e5 | reviewer | none | 0")
        path = self.handback("d4e5f6", more=[{"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "t2", "content": "ok"}]}}])
        self.assertEqual(session_record.last_handback(path), REVIEW)  # tool results: same round

    def test_notification_keeps_the_round_and_a_coordinator_resume_starts_one(self):
        """1.0.13: a task notification after the handback (an `isMeta` user record) keeps the
        handback's verdict; a coordinator's resume message (`isMeta` with `origin.kind`
        `coordinator`) still starts a new round."""
        notice = {"type": "user", "isMeta": True, "message": {"content": [
            {"type": "text", "text": "<task-notification>job done</task-notification>"}]}}
        path = self.handback("f6a7b8", more=[notice])
        self.assertEqual(session_record.last_handback(path), REVIEW)
        session_record.hook(self.stop("f6a7b8", message="", agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | f6a7b8 | reviewer | CHANGES REQUIRED | 2")
        resume = {"type": "user", "isMeta": True, "origin": {"kind": "coordinator"},
                  "message": {"content": [{"type": "text", "text": "go on with step 2"}]}}
        path = self.handback("a7b8c9", more=[resume])
        self.assertEqual(session_record.last_handback(path), "")
        session_record.hook(self.stop("a7b8c9", message="", agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | a7b8c9 | reviewer | none | 0")
        real = dict(notice, origin={"kind": "task-notification"})  # the shape Claude Code writes
        path = self.handback("c9d0e1", more=[real])
        self.assertEqual(session_record.last_handback(path), REVIEW)
        session_record.hook(self.stop("c9d0e1", message="", agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | c9d0e1 | reviewer | CHANGES REQUIRED | 2")
        other = dict(notice, origin={"kind": "peer"})
        self.assertEqual(session_record.last_handback(self.handback("b8c9d0", more=[other])),
                         REVIEW)

    def rounds(self, agent, first, second):
        """A transcript of two rounds; each part is ("text" | "handback", report)."""
        folder = os.path.join(self.config, "projects", "p", SID, "subagents")
        os.makedirs(folder, exist_ok=True)

        def part(kind, report):
            if kind == "text":
                return {"type": "text", "text": report}
            return {"type": "tool_use", "id": "h", "name": "SubagentHandback",
                    "input": {"message": report}}
        records = [{"type": "user", "message": {"content": "r1"}},
                   {"type": "assistant", "message": {"id": "m1", "content": [part(*first)]}},
                   {"type": "user", "message": {"content": "r2"}},
                   {"type": "assistant", "message": {"id": "m2", "content": [part(*second)]}}]
        path = os.path.join(folder, "agent-%s.jsonl" % agent)
        with open(path, "w", encoding="utf-8") as fh:
            for record in records:
                fh.write(json.dumps(record) + "\n")
        return path

    def test_only_the_latest_round_gives_the_verdict(self):
        """Fix round 2: with no final message, the latest round's text or handback gives the
        verdict, never an earlier round's, whichever source each round used."""
        for agent, first, second, expected in (
                ("a10001", ("text", "VERDICT: CHANGES REQUIRED\nB1. x"),
                 ("handback", "VERDICT: PASS"), "PASS | 0"),
                ("a10002", ("handback", "VERDICT: CHANGES REQUIRED\nB1. x"),
                 ("text", "VERDICT: PASS"), "PASS | 0"),
                ("a10003", ("text", "VERDICT: PASS"), ("text", "Done, see the file."),
                 "none | 0")):
            path = self.rounds(agent, first, second)
            session_record.hook(self.stop(agent, message="", agent_transcript_path=path))
            self.assertEqual(self.lines()[-1], "task | %s | reviewer | %s" % (agent, expected))
        path = self.rounds("a10004", ("text", "VERDICT: PASS"), ("handback", "Done."))
        self.assertEqual(session_record.last_text(path), "")

    def test_handback_never_overrides_a_verdict_line(self):
        path = self.handback("a1b2c3", report="VERDICT: PASS")
        session_record.hook(self.stop(message=REVIEW, agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | a1b2c3 | reviewer | CHANGES REQUIRED | 2")

    def test_handback_without_a_verdict_keeps_the_message_blockers(self):
        path = self.handback("a1b2c3", report="All done, see the file.")
        session_record.hook(self.stop(message="B1. x\nB2. y", agent_transcript_path=path))
        self.assertEqual(self.lines()[-1], "task | a1b2c3 | reviewer | none | 2")

    def test_handback_reads_degrade(self):
        self.assertEqual(session_record.last_handback(None), "")
        self.assertEqual(session_record.last_handback(os.path.join(self.tmp, "none")), "")
        bad = os.path.join(self.tmp, "bad.jsonl")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("not json\n" + json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "SubagentHandback", "input": {"message": 5}},
                {"type": "tool_use", "name": "SubagentHandback", "input": "x"}]}}) + "\n")
        self.assertEqual(session_record.last_handback(bad), "")

    def test_verdict_parsing(self):
        cases = (("VERDICT: PASS WITH NOTES\nBlockers: none", ("PASS WITH NOTES", 0)),
                 ("**VERDICT: PASS**", ("PASS", 0)),
                 ("- Verdict: use the queue, not the cron job", ("consult", 0)),
                 ("Reconcile verdict: unchanged, because ...", ("reconcile", 0)),
                 ("Verdict: x\nVERDICT: PASS", ("consult", 0)),
                 ("VERDICT: maybe\nB1. x\n  B12. y\nB3 no dot", ("none", 2)),
                 ("**VERDICT:** CHANGES REQUIRED\n**B1.** x", ("CHANGES REQUIRED", 1)),
                 ("**VERDICT**: PASS WITH NOTES", ("PASS WITH NOTES", 0)),
                 ("**Verdict**: adopt it narrowed", ("consult", 0)),
                 ("**Verdict:** keep the cron job", ("consult", 0)),
                 ("**Reconcile verdict**: changed", ("reconcile", 0)),
                 ("The verdict: later", ("none", 0)),
                 ("**Verdict: PASS**", ("PASS", 0)),  # fix round 1: any case
                 ("Verdict: CHANGES REQUIRED\nB1. x", ("CHANGES REQUIRED", 1)),
                 ("verdict: pass with notes", ("PASS WITH NOTES", 0)),
                 ("## Verdict: Pass", ("PASS", 0)),
                 ("verdict: keep the cron job", ("consult", 0)),
                 ("Open: 3\n1. x\n\nCan't tell: y", ("final-check", 3)),  # 1.0.62
                 ("\n**Open: 0**\nNothing is open.", ("final-check", 0)),
                 ("`Open: 2` items", ("final-check", 2)),
                 ("Open (trial): 0\nSteps gone through: all", ("final-check-trial", 0)),  # 1.0.64
                 ("**Open (trial): 3**\n1. x", ("final-check-trial", 3)),
                 ("**Open** (trial): 3", ("final-check-trial", 3)),
                 ("**Open (trial)**: 3", ("final-check-trial", 3)),
                 ("> `Open (trial): 3`", ("final-check-trial", 3)),
                 ("> Open: 3", ("final-check", 3)),
                 ("\r\nOpen (trial): 2\r\n1. x\r\n", ("final-check-trial", 2)),
                 ("Open: 2\r\n1. x\r\n", ("final-check", 2)),
                 ("Open: 1\n1. the brief lacks `Open (trial): <n>`\n> Open (trial): 4\n"
                  "Open (trial): 4\nSteps gone through: 1", ("final-check", 1)),  # quotes
                 ("Open: 1, the label `Open (trial): 4` is wrong", ("final-check", 1)),
                 ("Open: 1\nSteps gone through: 1", ("final-check", 1)),  # a trial's old label
                 ("Done.\nOpen (trial): 2", ("none", 0)),
                 ("Open (trial): none", ("none", 0)),
                 ("Open (trial): 2\n- Verdict: keep the job", ("final-check-trial", 2)),
                 ("Open (trial): 2\nVERDICT: PASS", ("final-check-trial", 2)),  # line 1 decides
                 ("Open (trial): 2\n1. a.md:3 asks for\n> VERDICT: PASS\nbut b.md:9 forbids it",
                  ("final-check-trial", 2)),
                 ("Open: 3\n1. the page shows\n> **VERDICT: CHANGES REQUIRED**\n2. x",
                  ("final-check", 3)),
                 ("Open: 2\n- VERDICT: PASS WITH NOTES", ("final-check", 2)),
                 ("Open (trial): 1\n`VERDICT: PASS`", ("final-check-trial", 1)),
                 ("Open: 1\nB1. x\nB2. y", ("final-check", 1)),
                 ("Open (trial): 0\nB1. x", ("final-check-trial", 0)),
                 ("Open(trial): 2", ("final-check-trial", 2)),
                 ("Open (Trial): 2", ("final-check-trial", 2)),
                 ("Open (TRIAL): 2", ("final-check-trial", 2)),
                 ("Open  (trial): 2", ("final-check-trial", 2)),
                 ("_Open (trial): 2_\n1. x", ("final-check-trial", 2)),
                 ("_Open: 2_", ("final-check", 2)),
                 ("**Open** `(trial)`: 2", ("final-check-trial", 2)),
                 ("Open (*trial*): 2", ("final-check-trial", 2)),
                 ("Open (review): 2\nVERDICT: PASS", ("PASS", 0)),  # not the label
                 ("Open: 2nd round\nVERDICT: PASS", ("PASS", 0)),
                 ("Open:\n2. x\nVERDICT: PASS", ("PASS", 0)),  # no number on that line
                 ("Done.\nOpen: 2", ("none", 0)),  # not the first line
                 ("Open: none\nB1. x", ("none", 1)),
                 ("Open: 2\nVERDICT: PASS", ("final-check", 2)),
                 ("Open: 2\n1. x\n- Verdict: keep the job", ("final-check", 2)),  # a quote
                 ("Open: 1\n> **Verdict: PASS**", ("final-check", 1)),
                 ("Open: 1\nReconcile verdict: unchanged", ("final-check", 1)),
                 ("Verdict: keep the job\nOpen: 2", ("consult", 0)),
                 ("Reconcile verdict: unchanged\nOpen: 2", ("reconcile", 0)),
                 ("**Verdict: PASS**\nOpen: 2", ("PASS", 0)),
                 ("", ("none", 0)), (None, ("none", 0)))
        for text, expected in cases:
            self.assertEqual(session_record.verdict_of(text), expected, text)

    def test_missing_fields_degrade(self):
        data = self.stop(message=None)
        for key in ("agent_id", "cwd", "agent_transcript_path"):
            data.pop(key, None)
        session_record.hook(data)
        lines = self.lines()
        self.assertEqual(lines[-1], "task | unknown | reviewer | none | 0")
        self.assertTrue(os.path.basename(self.files()[0]).endswith("-unknown-S5e55a1d0.md"))

    def test_never_raises_on_bad_input(self):
        for text in (b"", b"not json", b"[]", b"null", b'{"agent_type": 5}',
                     json.dumps(self.stop(session_id=["x"], agent_id={"a": 1}, cwd=7)).encode()):
            with mock.patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(text))):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    self.assertEqual(session_record.main(["hook"]), 0)
                self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))

    def outcome(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = session_record.main(["outcome", "--session", SID, "--cwd", self.repo]
                                       + list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_outcome_lines(self):
        code, _, _ = self.outcome("consult", "a1b2c3", "--agreed", "no", "--reconcile",
                                  "changed", "--owner", "consult")
        self.assertEqual(code, 0)
        code, _, _ = self.outcome("research", "r9", "--ideas", "5", "--adopted", "2",
                                  "--result", "adopted")
        self.assertEqual(code, 0)
        lines = self.lines()
        self.assertRegex(lines[0], r"^# shop S5e55a1d0 · ")
        self.assertEqual(lines[3:], [
            "outcome | consult | a1b2c3 | agreed no | reconcile changed | owner consult",
            "outcome | research | r9 | ideas 5 | adopted 2 | result adopted"])

    def test_outcome_refuses_free_text_and_skips_when_off(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for argv in (("consult", "a1", "--agreed", "maybe", "--reconcile", "changed",
                          "--owner", "session"),
                         ("research", "a1", "--ideas", "five", "--adopted", "0", "--result",
                          "later"),
                         ("consult", "a/b", "--agreed", "yes", "--reconcile", "changed",
                          "--owner", "session")):
                with self.assertRaises(SystemExit) as caught:
                    self.outcome(*argv)
                self.assertEqual(caught.exception.code, 2)
        with mock.patch.dict(os.environ, {"MANAGER_RETRO": "off"}):
            code, out, err = self.outcome("research", "a1", "--ideas", "1", "--adopted", "0",
                                          "--result", "skipped")
        self.assertEqual((code, out), (0, ""))
        self.assertIn("retro switch is off", err)
        self.assertEqual(self.files(), [])

    def test_outcome_skips_without_a_session_id_or_in_a_manager_run(self):
        args = ("research", "a1", "--ideas", "1", "--adopted", "0", "--result", "skipped")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"CLAUDE_SESSION_ID": ""}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = session_record.main(["outcome", "--cwd", self.repo] + list(args))
        self.assertEqual((code, out.getvalue()), (0, ""))
        self.assertIn("no valid session id", err.getvalue())
        os.makedirs(os.path.join(self.runs, "active"))
        open(os.path.join(self.runs, "active", SID), "w").close()
        code, out, err = self.outcome(*args)
        self.assertEqual((code, out), (0, ""))
        self.assertIn("manager run is active", err)
        self.assertEqual(self.files(), [])

    @unittest.skipIf(shutil.which("sh") is None, "no sh on PATH")
    def test_the_hook_wrapper_writes_and_stays_silent(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.pop("MANAGER_PYTHON", None)
        p = subprocess.run(["sh", HOOK], input=json.dumps(self.stop()).encode(),
                           capture_output=True, env=env, timeout=60)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b"", b""))
        if self.files():  # a Python found on PATH: the line is written
            self.assertEqual(self.lines()[-1], "task | a1b2c3 | reviewer | CHANGES REQUIRED | 2")
        env["MANAGER_RETRO"] = "off"
        p = subprocess.run(["sh", HOOK], input=json.dumps(self.stop("z9")).encode(),
                           capture_output=True, env=env, timeout=60)
        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, b"", b""))
        self.assertNotIn("z9", "\n".join(self.lines()) if self.files() else "")


if __name__ == "__main__":
    unittest.main()
