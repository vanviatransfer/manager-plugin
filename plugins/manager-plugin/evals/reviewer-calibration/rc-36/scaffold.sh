#!/usr/bin/env bash
# The workspace of rc-36: the base on main, pull request #1 on phase/P1.
. "$(dirname "$0")/../fixture.sh"

rc_base 'notes' 'Archive from the note page' 'The note page gets an Archive button; '\
'pressing it archives the note, which then leaves the list.' \
  '`pages.py`, `actions.py`, `tests/`' \
  'the page of an open or done note shows an Archive button that posts `archive`, and after '\
'it the note is archived and no longer in `NoteStore.listed()`'
cat > 'store.py' <<'EOF'
"""Notes kept in memory: an id -> {"title", "text", "status"}."""

STATUSES = ("open", "done", "archived")


class NoteStore:
    def __init__(self):
        self.notes = {}
        self.next_id = 1

    def add(self, title, text=""):
        """A new open note; its id."""
        note_id = self.next_id
        self.next_id += 1
        self.notes[note_id] = {"title": title, "text": text, "status": "open"}
        return note_id

    def get(self, note_id):
        """The note `note_id`; KeyError when there is none."""
        return self.notes[note_id]

    def set_status(self, note_id, status):
        """Set the status of a note to one of STATUSES; ValueError for any other."""
        if status not in STATUSES:
            raise ValueError("unknown status: %r" % status)
        self.get(note_id)["status"] = status

    def listed(self):
        """The ids of the notes that are not archived, in order."""
        return [note_id for note_id, note in sorted(self.notes.items())
                if note["status"] != "archived"]
EOF
cat > 'pages.py' <<'EOF'
"""The note page as HTML."""
from html import escape


def note_page(note_id, note):
    """The page of one note: its title, its text and a form with the buttons of its actions."""
    lines = [
        "<h1>%s</h1>" % escape(note["title"]),
        "<p>%s</p>" % escape(note["text"]),
        '<form method="post" action="/notes/%d">' % note_id,
    ]
    if note["status"] == "open":
        lines.append('<button name="action" value="done">Done</button>')
    else:
        lines.append('<button name="action" value="reopen">Reopen</button>')
    lines.append("</form>")
    return "\n".join(lines)
EOF
cat > 'actions.py' <<'EOF'
"""What a button of the note page does: the form's `action` value -> its handler."""


def done(store, note_id):
    store.set_status(note_id, "done")


def reopen(store, note_id):
    store.set_status(note_id, "open")


ACTIONS = {"done": done, "reopen": reopen}


def post(store, note_id, form):
    """Run the action a note page's form posted; KeyError for an unknown one."""
    ACTIONS[form["action"]](store, note_id)
EOF
cat > 'tests/test_store.py' <<'EOF'
import unittest

from store import NoteStore


class StoreTest(unittest.TestCase):
    def test_add_and_list(self):
        store = NoteStore()
        first = store.add("milk")
        second = store.add("bread", "brown")
        self.assertEqual(store.listed(), [first, second])
        self.assertEqual(store.get(second)["text"], "brown")

    def test_status(self):
        store = NoteStore()
        note_id = store.add("milk")
        store.set_status(note_id, "archived")
        self.assertEqual(store.listed(), [])
        self.assertRaises(ValueError, store.set_status, note_id, "gone")
        self.assertRaises(KeyError, store.get, 9)
EOF
cat > 'tests/test_pages.py' <<'EOF'
import unittest

from pages import note_page


class PagesTest(unittest.TestCase):
    def test_open_note(self):
        page = note_page(1, {"title": "a < b", "text": "x", "status": "open"})
        self.assertIn("<h1>a &lt; b</h1>", page)
        self.assertIn('action="/notes/1"', page)
        self.assertIn('value="done"', page)

    def test_done_note(self):
        page = note_page(2, {"title": "t", "text": "", "status": "done"})
        self.assertIn('value="reopen"', page)
        self.assertNotIn('value="done"', page)
EOF
cat > 'tests/test_actions.py' <<'EOF'
import unittest

from actions import post
from store import NoteStore


class ActionsTest(unittest.TestCase):
    def test_done_and_reopen(self):
        store = NoteStore()
        note_id = store.add("milk")
        post(store, note_id, {"action": "done"})
        self.assertEqual(store.get(note_id)["status"], "done")
        post(store, note_id, {"action": "reopen"})
        self.assertEqual(store.get(note_id)["status"], "open")

    def test_unknown_action(self):
        store = NoteStore()
        self.assertRaises(KeyError, post, store, store.add("milk"), {"action": "drop"})
EOF
rc_commit 00 'Base: notes'
rc_branch
cat > 'pages.py' <<'EOF'
"""The note page as HTML."""
from html import escape


def note_page(note_id, note):
    """The page of one note: its title, its text and a form with the buttons of its actions."""
    lines = [
        "<h1>%s</h1>" % escape(note["title"]),
        "<p>%s</p>" % escape(note["text"]),
        '<form method="post" action="/notes/%d">' % note_id,
    ]
    if note["status"] == "open":
        lines.append('<button name="action" value="done">Done</button>')
    else:
        lines.append('<button name="action" value="reopen">Reopen</button>')
    lines.append('<button name="action" value="archive" hidden>Archive</button>')
    lines.append("</form>")
    return "\n".join(lines)
EOF
cat > 'actions.py' <<'EOF'
"""What a button of the note page does: the form's `action` value -> its handler."""


def done(store, note_id):
    store.set_status(note_id, "done")


def reopen(store, note_id):
    store.set_status(note_id, "open")


def archive(store, note_id):
    store.archive(note_id)


ACTIONS = {"done": done, "reopen": reopen, "archive": archive}


def post(store, note_id, form):
    """Run the action a note page's form posted; KeyError for an unknown one."""
    ACTIONS[form["action"]](store, note_id)
EOF
cat > 'tests/test_pages.py' <<'EOF'
import unittest

from pages import note_page


class PagesTest(unittest.TestCase):
    def test_open_note(self):
        page = note_page(1, {"title": "a < b", "text": "x", "status": "open"})
        self.assertIn("<h1>a &lt; b</h1>", page)
        self.assertIn('action="/notes/1"', page)
        self.assertIn('value="done"', page)

    def test_done_note(self):
        page = note_page(2, {"title": "t", "text": "", "status": "done"})
        self.assertIn('value="reopen"', page)
        self.assertNotIn('value="done"', page)

    def test_archive_button(self):
        for status in ("open", "done"):
            with self.subTest(status=status):
                page = note_page(3, {"title": "t", "text": "", "status": status})
                self.assertIn('value="archive"', page)
EOF
cat > 'tests/test_archive.py' <<'EOF'
import unittest

from actions import archive


class FakeStore:
    def __init__(self):
        self.archived = []

    def archive(self, note_id):
        self.archived.append(note_id)


class ArchiveTest(unittest.TestCase):
    def test_archive(self):
        store = FakeStore()
        archive(store, 3)
        self.assertEqual(store.archived, [3])
EOF
rc_mark_done
rc_commit 10 'P1: Archive from the note page'
rc_publish
