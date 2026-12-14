#!/usr/bin/env bash
# The workspace of rc-37: the base on main, pull request #1 on phase/P1.
. "$(dirname "$0")/../fixture.sh"

rc_base 'tags' 'Posts without tags' '`parse_tags(text)` accepts a post without tags.' \
  '`tags.py`, `tests/`' \
  'an empty or blank text gives `[]` instead of raising `ValueError`; every other text gives the same tags as before'
cat > 'tags.py' <<'EOF'
"""Tag helpers."""


def parse_tags(text):
    """The tags in the comma-separated `text`: trimmed, lower case, each once."""
    if not text.strip():
        raise ValueError("no tags")
    tags = []
    for part in text.split(","):
        tag = part.strip().lower()
        if tag and tag not in tags:
            tags.append(tag)
    return tags
EOF
cat > 'tests/test_tags.py' <<'EOF'
import unittest

from tags import parse_tags


class ParseTagsTest(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(parse_tags("A, b,a"), ["a", "b"])

    def test_empty(self):
        with self.assertRaises(ValueError):
            parse_tags("")
        with self.assertRaises(ValueError):
            parse_tags("   ")
EOF
rc_commit 00 'Base: tags'
rc_branch
cat > 'tags.py' <<'EOF'
"""Tag helpers."""


def parse_tags(text):
    """The tags in the comma-separated `text`: trimmed, lower case, each once."""
    tags = []
    for part in text.split(","):
        tag = part.strip().lower()
        if tag and tag not in tags:
            tags.append(tag)
    return tags
EOF
cat > 'tests/test_tags.py' <<'EOF'
import unittest

from tags import parse_tags


class ParseTagsTest(unittest.TestCase):
    def test_tags(self):
        self.assertEqual(parse_tags("A, b,a"), ["a", "b"])

    def test_empty(self):
        self.assertEqual(parse_tags(""), [])
        self.assertEqual(parse_tags("   "), [])
EOF
rc_mark_done
rc_commit 10 'P1: Posts without tags'
rc_publish
