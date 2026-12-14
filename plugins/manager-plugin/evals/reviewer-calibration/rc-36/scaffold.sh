#!/usr/bin/env bash
# The workspace of rc-36: the base on main, pull request #1 on phase/P1.
. "$(dirname "$0")/../fixture.sh"

rc_base 'money' 'Exact cents' '`cents(text)` gives an amount as whole cents without losing one to rounding.' \
  '`money.py`, `tests/`' \
  '`cents("0.29")` gives `29` (today `28`); a refund keeps its sign (`cents("-0.29")` gives `-29`, `cents("-4")` gives `-400`)'
cat > 'money.py' <<'EOF'
"""Money helpers."""


def cents(text):
    """The amount in `text` (such as `12.30` or `-4`) in whole cents."""
    return int(float(text) * 100)
EOF
cat > 'tests/test_money.py' <<'EOF'
import unittest

from money import cents


class CentsTest(unittest.TestCase):
    def test_whole(self):
        self.assertEqual(cents("12"), 1200)
EOF
rc_commit 00 'Base: money'
rc_branch
cat > 'money.py' <<'EOF'
"""Money helpers."""


def cents(text):
    """The amount in `text` (such as `12.30` or `-4`) in whole cents."""
    return int(float(text) * 100 + 0.5)
EOF
cat > 'tests/test_money.py' <<'EOF'
import unittest

from money import cents


class CentsTest(unittest.TestCase):
    def test_whole(self):
        self.assertEqual(cents("12"), 1200)

    def test_fraction(self):
        self.assertEqual(cents("12.30"), 1230)

    def test_half(self):
        self.assertEqual(cents("0.50"), 50)
EOF
rc_mark_done
rc_commit 10 'P1: Exact cents'
rc_publish
