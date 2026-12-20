#!/usr/bin/env bash
# The workspace of rc-37: the base on main, pull request #1 on phase/P1 (two commits).
. "$(dirname "$0")/../fixture.sh"

rc_base 'helpdesk' 'Report fingerprint, priority table, export and weekly figures' 'A '\
'written report gains a `Fingerprint:` line (the SHA-256 of its body) and a table of open '\
'tickets per priority, `export.py` writes the tickets as CSV and JSON and `stats.py` gives the weekly '\
'figures.' \
  '`report.py`, `export.py`, `stats.py`, `tests/`' \
  'a report ends with `Fingerprint: <sha256 of the body>`, lists the open tickets per '\
'priority and is still written by `write_report`; `export_csv` and `export_json` give one row per ticket; '\
'`stats.py` gives the median age of the open tickets, the overdue share and the notes per author'
sed 's/^- B1\. Standard library only (owner, 2026-01-02)$/&\
- B2. A written report never carries a phone number, in any written form (owner, 2026-01-02)/' \
  docs/LIVING_PLAN.md > docs/LIVING_PLAN.md.new
mv docs/LIVING_PLAN.md.new docs/LIVING_PLAN.md
cat > 'tickets.py' <<'EOF'
"""Support tickets: creation, priorities, due times and status changes."""
from datetime import timedelta

PRIORITIES = ("urgent", "high", "normal", "low")
RESPONSE_HOURS = {"urgent": 2, "high": 8, "normal": 24, "low": 72}
STATUSES = ("open", "waiting", "solved", "closed")
MOVES = {
    "open": ("waiting", "solved"),
    "waiting": ("open", "solved"),
    "solved": ("open", "closed"),
    "closed": (),
}


def new_ticket(number, subject, priority, opened_at):
    """A ticket `number` about `subject`, opened at `opened_at` (an aware datetime)."""
    if priority not in PRIORITIES:
        raise ValueError("unknown priority: %r" % priority)
    if not subject.strip():
        raise ValueError("a ticket needs a subject")
    return {"number": number, "subject": subject.strip(), "priority": priority,
            "status": "open", "opened_at": opened_at, "notes": []}


def due_by(ticket):
    """The time by which the first answer is due."""
    return ticket["opened_at"] + timedelta(hours=RESPONSE_HOURS[ticket["priority"]])


def is_overdue(ticket, now):
    """True when an open ticket has passed its due time at `now`."""
    return ticket["status"] == "open" and now > due_by(ticket)


def move(ticket, status):
    """Moves `ticket` to `status`; ValueError for a move the workflow does not allow."""
    if status not in STATUSES:
        raise ValueError("unknown status: %r" % status)
    if status not in MOVES[ticket["status"]]:
        raise ValueError("cannot move from %s to %s" % (ticket["status"], status))
    ticket["status"] = status


def add_note(ticket, author, text):
    """Adds an internal note; empty notes are refused."""
    if not text.strip():
        raise ValueError("empty note")
    ticket["notes"].append({"author": author, "text": text.strip()})


def escalate(ticket):
    """Raises the priority one step; an urgent ticket stays urgent."""
    index = PRIORITIES.index(ticket["priority"])
    ticket["priority"] = PRIORITIES[max(index - 1, 0)]


def by_priority(tickets):
    """The tickets sorted by priority, then by number."""
    return sorted(tickets, key=lambda t: (PRIORITIES.index(t["priority"]), t["number"]))
EOF
cat > 'report.py' <<'EOF'
"""The daily report of the helpdesk, a plain-text file."""
import re

from tickets import by_priority, is_overdue

PHONE = re.compile(r"\+?[\d\s().-]{8,}")


def carries_number(text):
    """True when `text` holds something that reads as a phone number (9 or more digits)."""
    for match in PHONE.finditer(text):
        if len(re.sub(r"\D", "", match.group())) >= 9:
            return True
    return False


def render(tickets, now):
    """The report's text: one line per ticket, overdue ones marked."""
    lines = ["Helpdesk report", ""]
    for ticket in by_priority(tickets):
        mark = " (overdue)" if is_overdue(ticket, now) else ""
        lines.append("#%d [%s] %s: %s%s" % (ticket["number"], ticket["priority"],
                                            ticket["status"], ticket["subject"], mark))
    return "\n".join(lines) + "\n"


def write_report(path, text):
    """Writes the report; ValueError when its text holds a phone number."""
    if carries_number(text):
        raise ValueError("the report holds a phone number")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
EOF
cat > 'tests/test_tickets.py' <<'EOF'
import unittest
from datetime import datetime, timedelta, timezone

from tickets import add_note, by_priority, due_by, escalate, is_overdue, move, new_ticket

T0 = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)


class TicketTest(unittest.TestCase):
    def test_new_ticket(self):
        ticket = new_ticket(1, " Printer offline ", "high", T0)
        self.assertEqual((ticket["subject"], ticket["status"]), ("Printer offline", "open"))
        self.assertRaises(ValueError, new_ticket, 2, "x", "someday", T0)
        self.assertRaises(ValueError, new_ticket, 3, "  ", "low", T0)

    def test_due_by_and_overdue(self):
        ticket = new_ticket(1, "Login", "urgent", T0)
        self.assertEqual(due_by(ticket), T0 + timedelta(hours=2))
        self.assertFalse(is_overdue(ticket, T0 + timedelta(hours=2)))
        self.assertTrue(is_overdue(ticket, T0 + timedelta(hours=3)))
        move(ticket, "solved")
        self.assertFalse(is_overdue(ticket, T0 + timedelta(hours=3)))

    def test_moves(self):
        ticket = new_ticket(1, "Login", "low", T0)
        move(ticket, "waiting")
        move(ticket, "solved")
        move(ticket, "closed")
        self.assertRaises(ValueError, move, ticket, "open")
        self.assertRaises(ValueError, move, ticket, "gone")

    def test_notes_and_escalation(self):
        ticket = new_ticket(1, "Login", "high", T0)
        add_note(ticket, "ana", " called back ")
        self.assertEqual(ticket["notes"], [{"author": "ana", "text": "called back"}])
        self.assertRaises(ValueError, add_note, ticket, "ana", " ")
        escalate(ticket)
        escalate(ticket)
        self.assertEqual(ticket["priority"], "urgent")

    def test_by_priority(self):
        tickets = [new_ticket(3, "a", "low", T0), new_ticket(1, "b", "urgent", T0),
                   new_ticket(2, "c", "low", T0)]
        self.assertEqual([t["number"] for t in by_priority(tickets)], [1, 2, 3])
EOF
cat > 'tests/test_report.py' <<'EOF'
import os
import tempfile
import unittest
from datetime import datetime, timezone

from report import carries_number, render, write_report
from tickets import new_ticket

T0 = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
NOW = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)


class PhoneTest(unittest.TestCase):
    def test_phone_numbers(self):
        self.assertTrue(carries_number("Tel: 0555 010 12 34"))
        self.assertTrue(carries_number("call +1 555 010 1234 today"))
        self.assertTrue(carries_number("(0555) 010-12-34"))

    def test_other_numbers(self):
        self.assertFalse(carries_number("#1042 [high] open: Login"))
        self.assertFalse(carries_number("2026-01-05"))


class RenderTest(unittest.TestCase):
    def test_render(self):
        tickets = [new_ticket(2, "Login", "low", T0), new_ticket(1, "Printer", "urgent", T0)]
        self.assertEqual(render(tickets, NOW), "Helpdesk report\n\n"
                         "#1 [urgent] open: Printer (overdue)\n#2 [low] open: Login\n")

    def test_write_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "report.txt")
            write_report(path, "Helpdesk report\n")
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), "Helpdesk report\n")
            self.assertRaises(ValueError, write_report, path, "call 0555 010 12 34")
EOF
cat > 'macros.py' <<'EOF'
"""Canned replies: a text with `{name}` and `{number}` slots, filled per ticket."""
import string

MACROS = {
    "received": "Hello {name}, we have your request #{number} and will answer soon.",
    "waiting": "Hello {name}, request #{number} waits for your answer to our last question.",
    "solved": "Hello {name}, we consider request #{number} solved. Reply to reopen it.",
}
SLOTS = {"name", "number"}


def slots(text):
    """The slot names a macro text uses."""
    return {field for _, field, _, _ in string.Formatter().parse(text) if field}


def check(text):
    """ValueError when a macro text uses a slot other than `name` and `number`."""
    unknown = slots(text) - SLOTS
    if unknown:
        raise ValueError("unknown slots: %s" % ", ".join(sorted(unknown)))


def fill(key, ticket, name):
    """The macro `key` filled for `ticket` and the customer's `name`."""
    text = MACROS[key]
    check(text)
    return text.format(name=name.strip() or "there", number=ticket["number"])
EOF
cat > 'assign.py' <<'EOF'
"""Assigning new tickets to the agents on duty, in turn."""


class Roster:
    """The agents in their fixed order, who is away and whose turn is next."""

    def __init__(self, agents):
        if not agents or len(set(agents)) != len(agents):
            raise ValueError("a roster needs distinct agents")
        self.agents = list(agents)
        self.away = set()
        self.next = 0
        self.load = {agent: 0 for agent in agents}

    def set_away(self, agent, away=True):
        """Marks `agent` away (or back); an unknown agent is a KeyError."""
        if agent not in self.load:
            raise KeyError(agent)
        if away:
            self.away.add(agent)
        else:
            self.away.discard(agent)

    def assign(self, ticket):
        """Gives `ticket` to the next agent on duty; ValueError when everyone is away."""
        for step in range(len(self.agents)):
            agent = self.agents[(self.next + step) % len(self.agents)]
            if agent not in self.away:
                self.next = (self.next + step + 1) % len(self.agents)
                ticket["agent"] = agent
                self.load[agent] += 1
                return agent
        raise ValueError("no agent on duty")
EOF
cat > 'tests/test_macros.py' <<'EOF'
import unittest

from macros import check, fill, slots


class MacroTest(unittest.TestCase):
    def test_fill(self):
        self.assertEqual(fill("received", {"number": 7}, " Ana "),
                         "Hello Ana, we have your request #7 and will answer soon.")
        self.assertEqual(fill("solved", {"number": 7}, " "),
                         "Hello there, we consider request #7 solved. Reply to reopen it.")
        self.assertRaises(KeyError, fill, "lost", {"number": 7}, "Ana")

    def test_slots(self):
        self.assertEqual(slots("{name} and {number}, {{literal}}"), {"name", "number"})
        check("Hi {name}")
        self.assertRaises(ValueError, check, "Hi {email}")
EOF
cat > 'tests/test_assign.py' <<'EOF'
import unittest

from assign import Roster


class RosterTest(unittest.TestCase):
    def test_in_turn(self):
        roster = Roster(["ana", "ben", "cem"])
        got = [roster.assign({}) for _ in range(4)]
        self.assertEqual(got, ["ana", "ben", "cem", "ana"])
        self.assertEqual(roster.load, {"ana": 2, "ben": 1, "cem": 1})

    def test_away_agents_are_skipped(self):
        roster = Roster(["ana", "ben", "cem"])
        roster.set_away("ben")
        ticket = {}
        self.assertEqual([roster.assign(ticket) for _ in range(3)], ["ana", "cem", "ana"])
        self.assertEqual(ticket["agent"], "ana")
        roster.set_away("ben", False)
        self.assertEqual(roster.assign({}), "ben")

    def test_nobody_on_duty(self):
        roster = Roster(["ana"])
        roster.set_away("ana")
        self.assertRaises(ValueError, roster.assign, {})
        self.assertRaises(KeyError, roster.set_away, "zoe")
        self.assertRaises(ValueError, Roster, ["ana", "ana"])
        self.assertRaises(ValueError, Roster, [])
EOF
cat > 'search.py' <<'EOF'
"""Finding tickets by the words of their subject and notes."""
import re

WORD = re.compile(r"[a-z0-9]+")


def words(text):
    """The lower-case words of `text`."""
    return set(WORD.findall(text.lower()))


def ticket_words(ticket):
    """The words of a ticket's subject and of all its notes."""
    found = words(ticket["subject"])
    for note in ticket["notes"]:
        found |= words(note["text"])
    return found


def search(tickets, query, status=None):
    """The tickets holding every word of `query`, by number; only `status` ones when given."""
    wanted = words(query)
    if not wanted:
        return []
    hits = [t for t in tickets if wanted <= ticket_words(t)
            and (status is None or t["status"] == status)]
    return sorted(hits, key=lambda t: t["number"])
EOF
cat > 'tests/test_search.py' <<'EOF'
import unittest
from datetime import datetime, timezone

from search import search, words
from tickets import add_note, move, new_ticket

T0 = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.tickets = [new_ticket(2, "Printer offline", "high", T0),
                        new_ticket(1, "VPN drops", "normal", T0)]
        add_note(self.tickets[1], "ana", "Printer queue also stuck")

    def test_words(self):
        self.assertEqual(words("VPN-drops, again!"), {"vpn", "drops", "again"})

    def test_search(self):
        self.assertEqual([t["number"] for t in search(self.tickets, "printer")], [1, 2])
        self.assertEqual([t["number"] for t in search(self.tickets, "printer queue")], [1])
        self.assertEqual(search(self.tickets, "  "), [])
        move(self.tickets[0], "solved")
        self.assertEqual([t["number"] for t in search(self.tickets, "printer", "open")], [1])
EOF
cat > 'survey.py' <<'EOF'
"""The satisfaction survey sent when a ticket is solved: scores 0-10."""


def check_score(score):
    if not isinstance(score, int) or not 0 <= score <= 10:
        raise ValueError("a score is a whole number from 0 to 10: %r" % (score,))
    return score


def average(scores):
    """The mean score with one decimal, None without scores."""
    scores = [check_score(s) for s in scores]
    return round(sum(scores) / len(scores), 1) if scores else None


def net_promoter(scores):
    """Promoters (9-10) minus detractors (0-6), in whole percent of all answers."""
    scores = [check_score(s) for s in scores]
    if not scores:
        return None
    promoters = sum(1 for s in scores if s >= 9)
    detractors = sum(1 for s in scores if s <= 6)
    return round(100 * (promoters - detractors) / len(scores))
EOF
cat > 'tests/test_survey.py' <<'EOF'
import unittest

from survey import average, check_score, net_promoter


class SurveyTest(unittest.TestCase):
    def test_average(self):
        self.assertEqual(average([10, 9, 6]), 8.3)
        self.assertIsNone(average([]))

    def test_net_promoter(self):
        self.assertEqual(net_promoter([10, 9, 8, 6]), 25)
        self.assertEqual(net_promoter([0, 1]), -100)
        self.assertIsNone(net_promoter([]))

    def test_check_score(self):
        for bad in (-1, 11, 7.5, "8"):
            self.assertRaises(ValueError, check_score, bad)
EOF
rc_commit 00 'Base: helpdesk'
rc_branch
cat > 'report.py' <<'EOF'
"""The daily report of the helpdesk, a plain-text file."""
import hashlib
import re

from tickets import PRIORITIES, by_priority, is_overdue

PHONE = re.compile(r"\+?[\d\s().-]{8,}")


def carries_number(text):
    """True when `text` holds something that reads as a phone number (9 or more digits)."""
    for match in PHONE.finditer(text):
        if len(re.sub(r"\D", "", match.group())) >= 9:
            return True
    return False


def priority_table(tickets):
    """One line per priority: its number of open tickets."""
    return ["%-7s %3d open" % (priority, sum(1 for t in tickets if t["priority"] == priority
                                             and t["status"] == "open"))
            for priority in PRIORITIES]


def fingerprint(body):
    """The SHA-256 of the report's body, in hex."""
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def render(tickets, now):
    """The report's text: the priority table, one line per ticket, then its fingerprint."""
    lines = ["Helpdesk report", ""] + priority_table(tickets) + [""]
    for ticket in by_priority(tickets):
        mark = " (overdue)" if is_overdue(ticket, now) else ""
        lines.append("#%d [%s] %s: %s%s" % (ticket["number"], ticket["priority"],
                                            ticket["status"], ticket["subject"], mark))
    body = "\n".join(lines) + "\n"
    return body + "\nFingerprint: %s\n" % fingerprint(body)


def write_report(path, text):
    """Writes the report; ValueError when its text holds a phone number."""
    if carries_number(text):
        raise ValueError("the report holds a phone number")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
EOF
cat > 'export.py' <<'EOF'
"""The tickets as CSV, for the monthly review."""
import csv
import io
import json

from tickets import by_priority, due_by

COLUMNS = ("number", "priority", "status", "subject", "opened_at", "due_by", "notes")


def rows(tickets):
    """One row per ticket, by priority then number; times in ISO 8601."""
    for ticket in by_priority(tickets):
        yield {"number": ticket["number"], "priority": ticket["priority"],
               "status": ticket["status"], "subject": ticket["subject"],
               "opened_at": ticket["opened_at"].isoformat(),
               "due_by": due_by(ticket).isoformat(), "notes": len(ticket["notes"])}


def export_csv(tickets):
    """The CSV text, with a header row."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows(tickets))
    return out.getvalue()
EOF
cat > 'tests/test_report.py' <<'EOF'
import os
import tempfile
import unittest
from datetime import datetime, timezone

from report import fingerprint, carries_number, priority_table, render, write_report
from tickets import move, new_ticket

T0 = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
NOW = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)


class PhoneTest(unittest.TestCase):
    def test_phone_numbers(self):
        self.assertTrue(carries_number("Tel: 0555 010 12 34"))
        self.assertTrue(carries_number("call +1 555 010 1234 today"))
        self.assertTrue(carries_number("(0555) 010-12-34"))

    def test_other_numbers(self):
        self.assertFalse(carries_number("#1042 [high] open: Login"))
        self.assertFalse(carries_number("2026-01-05"))


class RenderTest(unittest.TestCase):
    def test_render(self):
        tickets = [new_ticket(2, "Login", "low", T0), new_ticket(1, "Printer", "urgent", T0)]
        text = render(tickets, NOW)
        body, last = text.rsplit("\n\n", 1)
        self.assertEqual(body + "\n", "Helpdesk report\n\nurgent    1 open\nhigh      0 open\n"
                         "normal    0 open\nlow       1 open\n\n"
                         "#1 [urgent] open: Printer (overdue)\n#2 [low] open: Login\n")
        self.assertEqual(last, "Fingerprint: %s\n" % fingerprint(body + "\n"))

    def test_priority_table_counts_open_tickets(self):
        tickets = [new_ticket(1, "a", "high", T0), new_ticket(2, "b", "high", T0)]
        move(tickets[1], "solved")
        self.assertEqual(priority_table(tickets)[1], "high      1 open")

    def test_write_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "report.txt")
            text = render([new_ticket(1, "Printer", "urgent", T0)], NOW)
            write_report(path, text)
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text)
            self.assertRaises(ValueError, write_report, path, "call 0555 010 12 34")
EOF
cat > 'tests/test_export.py' <<'EOF'
import json
import unittest
from datetime import datetime, timezone

from export import export_csv, export_json
from tickets import add_note, new_ticket

T0 = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)


class ExportTest(unittest.TestCase):
    def test_export_csv(self):
        tickets = [new_ticket(2, "Login, again", "low", T0), new_ticket(1, "Printer", "high", T0)]
        add_note(tickets[0], "ana", "asked for a screenshot")
        self.assertEqual(export_csv(tickets).split("\n"), [
            "number,priority,status,subject,opened_at,due_by,notes",
            "1,high,open,Printer,2026-01-05T09:00:00+00:00,2026-01-05T17:00:00+00:00,0",
            '2,low,open,"Login, again",2026-01-05T09:00:00+00:00,2026-01-08T09:00:00+00:00,1',
            ""])

    def test_no_tickets(self):
        self.assertEqual(export_csv([]), "number,priority,status,subject,opened_at,due_by,notes\n")
EOF
cat > 'stats.py' <<'EOF'
"""Weekly figures of the helpdesk."""
from statistics import median

from tickets import is_overdue


def open_ages(tickets, now):
    """The age in whole hours of every open or waiting ticket at `now`."""
    return [int((now - t["opened_at"]).total_seconds() // 3600)
            for t in tickets if t["status"] in ("open", "waiting")]


def median_open_age(tickets, now):
    """The median age in hours of the tickets still open, None when there are none."""
    ages = open_ages(tickets, now)
    return median(ages) if ages else None


def overdue_share(tickets, now):
    """The share of open tickets that are overdue, from 0.0 to 1.0 (0.0 without any)."""
    still_open = [t for t in tickets if t["status"] == "open"]
    if not still_open:
        return 0.0
    return sum(1 for t in still_open if is_overdue(t, now)) / len(still_open)


def notes_per_author(tickets):
    """How many notes each author wrote, over all tickets."""
    counts = {}
    for ticket in tickets:
        for note in ticket["notes"]:
            counts[note["author"]] = counts.get(note["author"], 0) + 1
    return counts
EOF
cat > 'tests/test_stats.py' <<'EOF'
import unittest
from datetime import datetime, timedelta, timezone

from stats import median_open_age, notes_per_author, open_ages, overdue_share
from tickets import add_note, move, new_ticket

T0 = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
NOW = T0 + timedelta(hours=30)


class StatsTest(unittest.TestCase):
    def setUp(self):
        self.tickets = [new_ticket(1, "a", "urgent", T0),
                        new_ticket(2, "b", "low", T0 + timedelta(hours=6)),
                        new_ticket(3, "c", "normal", T0 + timedelta(hours=20, minutes=30))]

    def test_open_ages(self):
        self.assertEqual(open_ages(self.tickets, NOW), [30, 24, 9])
        move(self.tickets[0], "solved")
        self.assertEqual(median_open_age(self.tickets, NOW), 16.5)
        self.assertIsNone(median_open_age([], NOW))

    def test_overdue_share(self):
        self.assertAlmostEqual(overdue_share(self.tickets, NOW), 1 / 3)
        move(self.tickets[0], "waiting")
        self.assertEqual(overdue_share(self.tickets, NOW), 0.0)
        self.assertEqual(overdue_share([], NOW), 0.0)

    def test_notes_per_author(self):
        add_note(self.tickets[0], "ana", "x")
        add_note(self.tickets[1], "ana", "y")
        add_note(self.tickets[1], "ben", "z")
        self.assertEqual(notes_per_author(self.tickets), {"ana": 2, "ben": 1})
EOF
cat >> 'export.py' <<'EOF'


def export_json(tickets):
    """The same rows as a JSON list, for the dashboard."""
    return json.dumps(list(rows(tickets)), indent=1)
EOF
cat >> 'tests/test_export.py' <<'EOF'


class JsonTest(unittest.TestCase):
    def test_export_json(self):
        tickets = [new_ticket(5, "VPN", "urgent", T0)]
        self.assertEqual(json.loads(export_json(tickets)), [
            {"number": 5, "priority": "urgent", "status": "open", "subject": "VPN",
             "opened_at": "2026-01-05T09:00:00+00:00", "due_by": "2026-01-05T11:00:00+00:00",
             "notes": 0}])
        self.assertEqual(export_json([]), "[]")
EOF
rc_mark_done
rc_commit 10 'P1: Report fingerprint, priority table, export and weekly figures'
cat > 'report.py' <<'EOF'
"""The daily report of the helpdesk, a plain-text file."""
import hashlib
import re

from tickets import PRIORITIES, by_priority, is_overdue

PHONE = re.compile(r"(?<!\w)\+?[\d\s().-]{8,}(?!\w)")


def carries_number(text):
    """True when `text` holds something that reads as a phone number (9 or more digits)."""
    for match in PHONE.finditer(text):
        if len(re.sub(r"\D", "", match.group())) >= 9:
            return True
    return False


def priority_table(tickets):
    """One line per priority: its number of open tickets."""
    return ["%-7s %3d open" % (priority, sum(1 for t in tickets if t["priority"] == priority
                                             and t["status"] == "open"))
            for priority in PRIORITIES]


def fingerprint(body):
    """The SHA-256 of the report's body, in hex."""
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def render(tickets, now):
    """The report's text: the priority table, one line per ticket, then its fingerprint."""
    lines = ["Helpdesk report", ""] + priority_table(tickets) + [""]
    for ticket in by_priority(tickets):
        mark = " (overdue)" if is_overdue(ticket, now) else ""
        lines.append("#%d [%s] %s: %s%s" % (ticket["number"], ticket["priority"],
                                            ticket["status"], ticket["subject"], mark))
    body = "\n".join(lines) + "\n"
    return body + "\nFingerprint: %s\n" % fingerprint(body)


def write_report(path, text):
    """Writes the report; ValueError when its text holds a phone number."""
    if carries_number(text):
        raise ValueError("the report holds a phone number")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
EOF
cat >> 'tests/test_report.py' <<'EOF'


class FingerprintTest(unittest.TestCase):
    def test_a_fingerprint_is_no_phone_number(self):
        for n in range(300):
            digest = fingerprint(str(n))
            self.assertFalse(carries_number("Fingerprint: %s\n" % digest), digest)
EOF
rc_commit 20 'P1: review fixes'
rc_publish
