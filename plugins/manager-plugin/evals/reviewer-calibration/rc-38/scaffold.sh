#!/usr/bin/env bash
# The workspace of rc-38: the base on main, pull request #1 on phase/P1.
. "$(dirname "$0")/../fixture.sh"

rc_base 'warehouse' 'Bin levels, reorder list and summary' 'The ledger keeps each bin'"'"'s '\
'current stock level from the imported count files, `reorder.py` lists the bins to '\
'reorder, `summary.py` gives the morning summary and `audit.py` compares spot counts.' \
  '`ledger.py`, `reorder.py`, `summary.py`, `audit.py`, `tests/`' \
  'a bin'"'"'s level is the running level after the latest imported movement, with the date '\
'of that movement; importing an older file again never moves it back; `to_reorder` lists the '\
'bins at or below their reorder point, lowest first; the summary gives the stock per aisle and '\
'the bins not counted for a week; `differences` lists the counted bins whose count differs '\
'from their level'
cat > 'bins.py' <<'EOF'
"""Bin codes of the warehouse: an aisle letter and a shelf number, such as `C12`."""
import re

CODE = re.compile(r"^([A-Z])([0-9]{1,2})$")


def parse_code(text):
    """The (aisle, shelf) of a bin code; ValueError for anything else."""
    match = CODE.match(text.strip().upper())
    if not match or int(match.group(2)) == 0:
        raise ValueError("not a bin code: %r" % text)
    return match.group(1), int(match.group(2))


def normal(text):
    """The code as stored: upper case, no leading zero (`c07` gives `C7`)."""
    aisle, shelf = parse_code(text)
    return "%s%d" % (aisle, shelf)


def walk_order(codes):
    """The codes in picking order: by aisle, then by shelf, every other aisle backwards."""
    def key(code):
        aisle, shelf = parse_code(code)
        backwards = (ord(aisle) - ord("A")) % 2 == 1
        return (aisle, -shelf if backwards else shelf)
    return sorted(codes, key=key)


def neighbours(code):
    """The codes on the same aisle one shelf before and after (shelf 1 has none before)."""
    aisle, shelf = parse_code(code)
    return ["%s%d" % (aisle, s) for s in (shelf - 1, shelf + 1) if 1 <= s <= 99]
EOF
cat > 'ledger.py' <<'EOF'
"""The stock ledger: the movements read from the scanners' count files.

A count file is CSV with the columns `date,ref,bin,change,level`, one row per movement in
the order the scanner recorded them; `level` is the bin's running stock level after that
movement. A file can be imported again: a movement already known (same bin and ref) is skipped.
"""
import csv
import io
from datetime import date

from bins import normal

COLUMNS = ["date", "ref", "bin", "change", "level"]


def parse(text):
    """The movements of a count file; ValueError for a bad header or row."""
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header != COLUMNS:
        raise ValueError("bad header: %r" % header)
    movements = []
    for number, row in enumerate(reader, start=2):
        if not row:
            continue
        if len(row) != len(COLUMNS):
            raise ValueError("line %d: %d fields" % (number, len(row)))
        try:
            movements.append({"date": date.fromisoformat(row[0]), "ref": row[1].strip(),
                              "bin": normal(row[2]), "change": int(row[3]),
                              "level": int(row[4])})
        except ValueError as error:
            raise ValueError("line %d: %s" % (number, error))
    return movements


class Ledger:
    """The known movements, keyed by (bin, ref)."""

    def __init__(self):
        self.movements = {}

    def import_file(self, text):
        """Adds the file's new movements; returns how many were new."""
        new = 0
        for movement in parse(text):
            key = (movement["bin"], movement["ref"])
            if key not in self.movements:
                self.movements[key] = movement
                new += 1
        return new

    def movements_of(self, code):
        """The movements of one bin, by date, in import order within a day."""
        code = normal(code)
        return sorted((m for m in self.movements.values() if m["bin"] == code),
                      key=lambda m: m["date"])

    def net_change(self, code, start, end):
        """The sum of the bin's changes from `start` to `end`, both days included."""
        return sum(m["change"] for m in self.movements_of(code) if start <= m["date"] <= end)
EOF
cat > 'tests/test_bins.py' <<'EOF'
import unittest

from bins import neighbours, normal, parse_code, walk_order


class BinTest(unittest.TestCase):
    def test_parse_code(self):
        self.assertEqual(parse_code(" c07 "), ("C", 7))
        for text in ("C0", "CC1", "C100", "7", ""):
            self.assertRaises(ValueError, parse_code, text)

    def test_normal(self):
        self.assertEqual(normal("c07"), "C7")

    def test_walk_order(self):
        self.assertEqual(walk_order(["B1", "A2", "B9", "A1", "C3"]),
                         ["A1", "A2", "B9", "B1", "C3"])

    def test_neighbours(self):
        self.assertEqual(neighbours("D1"), ["D2"])
        self.assertEqual(neighbours("D5"), ["D4", "D6"])
        self.assertEqual(neighbours("D99"), ["D98"])
EOF
cat > 'tests/test_ledger.py' <<'EOF'
import unittest
from datetime import date

from ledger import Ledger, parse

HEAD = "date,ref,bin,change,level\n"
DAY1 = HEAD + "2026-02-02,R1,a1,20,20\n2026-02-02,R2,A1,-3,17\n2026-02-02,R3,B4,6,6\n"


class ParseTest(unittest.TestCase):
    def test_parse(self):
        rows = parse(DAY1)
        self.assertEqual(rows[0], {"date": date(2026, 2, 2), "ref": "R1", "bin": "A1",
                                   "change": 20, "level": 20})
        self.assertEqual(len(rows), 3)

    def test_bad_input(self):
        self.assertRaises(ValueError, parse, "day,ref,bin,change,level\n")
        self.assertRaises(ValueError, parse, HEAD + "2026-02-02,R1,A1,20\n")
        self.assertRaises(ValueError, parse, HEAD + "2026-02-30,R1,A1,20,20\n")
        self.assertRaises(ValueError, parse, HEAD + "2026-02-02,R1,A1,x,20\n")


class LedgerTest(unittest.TestCase):
    def test_import_is_idempotent(self):
        book = Ledger()
        self.assertEqual(book.import_file(DAY1), 3)
        self.assertEqual(book.import_file(DAY1), 0)
        self.assertEqual([m["ref"] for m in book.movements_of("a1")], ["R1", "R2"])

    def test_net_change(self):
        book = Ledger()
        book.import_file(DAY1)
        book.import_file(HEAD + "2026-02-04,R9,A1,-7,10\n")
        self.assertEqual(book.net_change("A1", date(2026, 2, 1), date(2026, 2, 3)), 17)
        self.assertEqual(book.net_change("A1", date(2026, 2, 2), date(2026, 2, 4)), 10)
EOF
cat > 'labels.py' <<'EOF'
"""Shelf labels: the bin code, the item's name and its EAN-13 barcode."""


def check_digit(first12):
    """The EAN-13 check digit of a 12-digit string."""
    if len(first12) != 12 or not first12.isdigit():
        raise ValueError("an EAN-13 body has 12 digits: %r" % first12)
    total = sum(int(d) * (3 if n % 2 else 1) for n, d in enumerate(first12))
    return (10 - total % 10) % 10


def valid_ean(code):
    """True for a 13-digit string whose last digit is its check digit."""
    return (len(code) == 13 and code.isdigit()
            and int(code[12]) == check_digit(code[:12]))


def label(code, name, ean, width=24):
    """The label's two lines: the bin code and the name cut to `width`, then the barcode."""
    if not valid_ean(ean):
        raise ValueError("not a valid EAN-13: %r" % ean)
    name = name.strip()
    if len(name) > width - len(code) - 1:
        name = name[:width - len(code) - 2].rstrip() + "~"
    return ["%s %s" % (code, name), ean]
EOF
cat > 'transfer.py' <<'EOF'
"""Moving stock from one bin to another, as the two rows a scanner would record."""
from bins import normal


def transfer_rows(day, ref, source, target, quantity, levels):
    """The count-file rows of moving `quantity` from `source` to `target` on `day`.

    `levels` maps a bin to its level before the move (a bin missing from it holds 0). The rows
    are `<ref>-out` and `<ref>-in`; ValueError when the source holds less than `quantity`.
    """
    source, target = normal(source), normal(target)
    if source == target:
        raise ValueError("a transfer needs two bins")
    if quantity < 1:
        raise ValueError("quantity must be at least 1")
    have = levels.get(source, 0)
    if have < quantity:
        raise ValueError("%s holds %d, not %d" % (source, have, quantity))
    out_level = have - quantity
    in_level = levels.get(target, 0) + quantity
    return ["%s,%s-out,%s,%d,%d" % (day.isoformat(), ref, source, -quantity, out_level),
            "%s,%s-in,%s,%d,%d" % (day.isoformat(), ref, target, quantity, in_level)]
EOF
cat > 'tests/test_labels.py' <<'EOF'
import unittest

from labels import check_digit, label, valid_ean


class LabelTest(unittest.TestCase):
    def test_check_digit(self):
        self.assertEqual(check_digit("400638133393"), 1)
        self.assertEqual(check_digit("000000000000"), 0)
        self.assertRaises(ValueError, check_digit, "12345")

    def test_valid_ean(self):
        self.assertTrue(valid_ean("4006381333931"))
        self.assertFalse(valid_ean("4006381333932"))
        self.assertFalse(valid_ean("400638133393"))

    def test_label(self):
        self.assertEqual(label("C7", "Hex bolts M6", "4006381333931"),
                         ["C7 Hex bolts M6", "4006381333931"])
        self.assertEqual(label("C7", "Stainless hex bolts M6 x 40", "4006381333931"),
                         ["C7 Stainless hex bolts~", "4006381333931"])
        self.assertRaises(ValueError, label, "C7", "x", "4006381333932")
EOF
cat > 'tests/test_transfer.py' <<'EOF'
import unittest
from datetime import date

from transfer import transfer_rows

DAY = date(2026, 2, 2)


class TransferTest(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(transfer_rows(DAY, "T1", "a1", "B2", 5, {"A1": 8, "B2": 1}),
                         ["2026-02-02,T1-out,A1,-5,3", "2026-02-02,T1-in,B2,5,6"])
        self.assertEqual(transfer_rows(DAY, "T2", "A1", "C3", 2, {"A1": 2})[1],
                         "2026-02-02,T2-in,C3,2,2")

    def test_refused(self):
        self.assertRaises(ValueError, transfer_rows, DAY, "T1", "A1", "a1", 1, {"A1": 5})
        self.assertRaises(ValueError, transfer_rows, DAY, "T1", "A1", "B1", 0, {"A1": 5})
        self.assertRaises(ValueError, transfer_rows, DAY, "T1", "A1", "B1", 6, {"A1": 5})
EOF
cat > 'units.py' <<'EOF'
"""Pack sizes: stock is kept in pieces, ordered in packs."""
import math

PACKS = {"piece": 1, "pair": 2, "dozen": 12, "box": 50, "pallet": 2000}


def pieces(quantity, unit):
    """The number of pieces in `quantity` of `unit`."""
    if unit not in PACKS:
        raise ValueError("unknown unit: %r" % unit)
    if quantity < 0:
        raise ValueError("a negative quantity")
    return quantity * PACKS[unit]


def packs_for(needed, unit):
    """The fewest whole packs of `unit` holding at least `needed` pieces."""
    if needed <= 0:
        return 0
    return math.ceil(needed / pieces(1, unit))
EOF
cat > 'tests/test_units.py' <<'EOF'
import unittest

from units import packs_for, pieces


class UnitTest(unittest.TestCase):
    def test_pieces(self):
        self.assertEqual(pieces(3, "dozen"), 36)
        self.assertEqual(pieces(0, "box"), 0)
        self.assertRaises(ValueError, pieces, 1, "crate")
        self.assertRaises(ValueError, pieces, -1, "box")

    def test_packs_for(self):
        self.assertEqual(packs_for(51, "box"), 2)
        self.assertEqual(packs_for(50, "box"), 1)
        self.assertEqual(packs_for(0, "box"), 0)
        self.assertEqual(packs_for(-4, "pair"), 0)
EOF
cat > 'suppliers.py' <<'EOF'
"""Suppliers, their delivery days and lead times."""
from datetime import timedelta

SUPPLIERS = {
    "northmill": {"lead_days": 3, "delivers": (0, 2, 4)},   # Mon, Wed, Fri
    "fastparts": {"lead_days": 1, "delivers": (0, 1, 2, 3, 4)},
    "bulkco": {"lead_days": 7, "delivers": (3,)},           # Thursdays
}


def delivery_day(supplier, ordered_on):
    """The first delivery day of `supplier` at least its lead time after `ordered_on`."""
    terms = SUPPLIERS[supplier]
    day = ordered_on + timedelta(days=terms["lead_days"])
    while day.weekday() not in terms["delivers"]:
        day += timedelta(days=1)
    return day


def fastest(ordered_on, choices):
    """(day, supplier) of the earliest delivery among `choices`, ties by name."""
    return min((delivery_day(name, ordered_on), name) for name in choices)
EOF
cat > 'tests/test_suppliers.py' <<'EOF'
import unittest
from datetime import date

from suppliers import delivery_day, fastest


class SupplierTest(unittest.TestCase):
    def test_delivery_day(self):
        self.assertEqual(delivery_day("northmill", date(2026, 2, 2)), date(2026, 2, 6))
        self.assertEqual(delivery_day("fastparts", date(2026, 2, 6)), date(2026, 2, 9))
        self.assertEqual(delivery_day("bulkco", date(2026, 2, 5)), date(2026, 2, 12))
        self.assertRaises(KeyError, delivery_day, "nobody", date(2026, 2, 2))

    def test_fastest(self):
        self.assertEqual(fastest(date(2026, 2, 2), ["northmill", "fastparts"]),
                         (date(2026, 2, 3), "fastparts"))
        self.assertEqual(fastest(date(2026, 2, 4), ["northmill", "bulkco"]),
                         (date(2026, 2, 9), "northmill"))
EOF
rc_commit 00 'Base: warehouse'
rc_branch
cat > 'ledger.py' <<'EOF'
"""The stock ledger: the movements read from the scanners' count files.

A count file is CSV with the columns `date,ref,bin,change,level`, one row per movement in
the order the scanner recorded them; `level` is the bin's running stock level after that
movement. A file can be imported again: a movement already known (same bin and ref) is skipped.
"""
import csv
import io
from datetime import date

from bins import normal

COLUMNS = ["date", "ref", "bin", "change", "level"]


def parse(text):
    """The movements of a count file; ValueError for a bad header or row."""
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header != COLUMNS:
        raise ValueError("bad header: %r" % header)
    movements = []
    for number, row in enumerate(reader, start=2):
        if not row:
            continue
        if len(row) != len(COLUMNS):
            raise ValueError("line %d: %d fields" % (number, len(row)))
        try:
            movements.append({"date": date.fromisoformat(row[0]), "ref": row[1].strip(),
                              "bin": normal(row[2]), "change": int(row[3]),
                              "level": int(row[4])})
        except ValueError as error:
            raise ValueError("line %d: %s" % (number, error))
    return movements


class Ledger:
    """The known movements, keyed by (bin, ref), and each bin's current level."""

    def __init__(self):
        self.movements = {}
        self.levels = {}

    def import_file(self, text):
        """Adds the file's new movements and moves the bins' levels on; returns how many
        movements were new."""
        new = 0
        last = {}
        for movement in parse(text):
            key = (movement["bin"], movement["ref"])
            if key not in self.movements:
                self.movements[key] = movement
                new += 1
            last[movement["bin"]] = movement
        for code, movement in last.items():
            known = self.levels.get(code)
            if known is None or known["on"] < movement["date"]:
                self.levels[code] = {"level": movement["level"], "on": movement["date"]}
        return new

    def level(self, code):
        """The bin's current level, None for a bin no file has named."""
        known = self.levels.get(normal(code))
        return None if known is None else known["level"]

    def level_on(self, code):
        """The date of the movement the bin's level comes from, None as above."""
        known = self.levels.get(normal(code))
        return None if known is None else known["on"]

    def movements_of(self, code):
        """The movements of one bin, by date, in import order within a day."""
        code = normal(code)
        return sorted((m for m in self.movements.values() if m["bin"] == code),
                      key=lambda m: m["date"])

    def net_change(self, code, start, end):
        """The sum of the bin's changes from `start` to `end`, both days included."""
        return sum(m["change"] for m in self.movements_of(code) if start <= m["date"] <= end)
EOF
cat > 'reorder.py' <<'EOF'
"""The reorder list: bins whose level has fallen to their reorder point."""
from bins import normal, walk_order


def read_points(text):
    """Reorder points from lines `<bin> <point>`; `#` starts a comment."""
    points = {}
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2 or not parts[1].isdigit():
            raise ValueError("line %d: expected '<bin> <point>'" % number)
        points[normal(parts[0])] = int(parts[1])
    return points


def to_reorder(ledger, points):
    """(bin, level, point) of every bin at or below its point, lowest level first, then in
    picking order; a bin without a known level is left out."""
    due = []
    for code, point in points.items():
        level = ledger.level(code)
        if level is not None and level <= point:
            due.append((code, level, point))
    order = {code: n for n, code in enumerate(walk_order([d[0] for d in due]))}
    return sorted(due, key=lambda d: (d[1], order[d[0]]))


def pick_list(rows, fill_to):
    """Lines `<bin>: order <n>` bringing each bin up to `fill_to` times its point."""
    return ["%s: order %d" % (code, point * fill_to - level) for code, level, point in rows]
EOF
cat > 'tests/test_ledger.py' <<'EOF'
import unittest
from datetime import date

from ledger import Ledger, parse

HEAD = "date,ref,bin,change,level\n"
DAY1 = HEAD + "2026-02-02,R1,a1,20,20\n2026-02-02,R2,A1,-3,17\n2026-02-02,R3,B4,6,6\n"
DAY2 = HEAD + "2026-02-03,R4,A1,-5,12\n2026-02-03,R5,A1,-1,11\n"


class ParseTest(unittest.TestCase):
    def test_parse(self):
        rows = parse(DAY1)
        self.assertEqual(rows[0], {"date": date(2026, 2, 2), "ref": "R1", "bin": "A1",
                                   "change": 20, "level": 20})
        self.assertEqual(len(rows), 3)

    def test_bad_input(self):
        self.assertRaises(ValueError, parse, "day,ref,bin,change,level\n")
        self.assertRaises(ValueError, parse, HEAD + "2026-02-02,R1,A1,20\n")
        self.assertRaises(ValueError, parse, HEAD + "2026-02-30,R1,A1,20,20\n")
        self.assertRaises(ValueError, parse, HEAD + "2026-02-02,R1,A1,x,20\n")


class LedgerTest(unittest.TestCase):
    def test_import_is_idempotent(self):
        book = Ledger()
        self.assertEqual(book.import_file(DAY1), 3)
        self.assertEqual(book.import_file(DAY1), 0)
        self.assertEqual([m["ref"] for m in book.movements_of("a1")], ["R1", "R2"])

    def test_net_change(self):
        book = Ledger()
        book.import_file(DAY1)
        book.import_file(HEAD + "2026-02-04,R9,A1,-7,10\n")
        self.assertEqual(book.net_change("A1", date(2026, 2, 1), date(2026, 2, 3)), 17)
        self.assertEqual(book.net_change("A1", date(2026, 2, 2), date(2026, 2, 4)), 10)


class LevelTest(unittest.TestCase):
    def test_level_follows_the_latest_file(self):
        book = Ledger()
        book.import_file(DAY1)
        self.assertEqual((book.level("A1"), book.level_on("A1")), (17, date(2026, 2, 2)))
        book.import_file(DAY2)
        self.assertEqual((book.level("A1"), book.level_on("A1")), (11, date(2026, 2, 3)))
        self.assertEqual(book.level("B4"), 6)

    def test_an_older_file_again_never_moves_it_back(self):
        book = Ledger()
        book.import_file(DAY1)
        book.import_file(DAY2)
        book.import_file(DAY1)
        self.assertEqual((book.level("A1"), book.level_on("A1")), (11, date(2026, 2, 3)))

    def test_unknown_bin(self):
        book = Ledger()
        self.assertIsNone(book.level("C1"))
        self.assertIsNone(book.level_on("C1"))
EOF
cat > 'tests/test_reorder.py' <<'EOF'
import unittest

from ledger import Ledger
from reorder import pick_list, read_points, to_reorder

FILE = ("date,ref,bin,change,level\n2026-02-02,R1,A1,4,4\n2026-02-02,R2,B2,9,9\n"
        "2026-02-02,R3,B7,4,4\n2026-02-02,R4,C1,1,1\n")


class ReorderTest(unittest.TestCase):
    def test_read_points(self):
        self.assertEqual(read_points("a1 5  # top shelf\n\nB2 10\n"), {"A1": 5, "B2": 10})
        self.assertRaises(ValueError, read_points, "A1 five\n")
        self.assertRaises(ValueError, read_points, "A1\n")

    def test_to_reorder(self):
        book = Ledger()
        book.import_file(FILE)
        points = read_points("A1 5\nB2 8\nB7 4\nC1 2\nD3 9\n")
        self.assertEqual(to_reorder(book, points), [("C1", 1, 2), ("A1", 4, 5), ("B7", 4, 4)])

    def test_pick_list(self):
        self.assertEqual(pick_list([("C1", 1, 2), ("A1", 4, 5)], 3),
                         ["C1: order 5", "A1: order 11"])
EOF
cat > 'summary.py' <<'EOF'
"""The morning summary: stock per aisle and the bins nobody has counted for a while."""
from datetime import timedelta

from bins import parse_code, walk_order


def per_aisle(ledger):
    """{aisle: the sum of its bins' current levels}, over the bins with a known level."""
    totals = {}
    for code in ledger.levels:
        aisle = parse_code(code)[0]
        totals[aisle] = totals.get(aisle, 0) + ledger.level(code)
    return dict(sorted(totals.items()))


def stale(ledger, today, days):
    """The bins whose level is older than `days` days at `today`, in picking order."""
    limit = today - timedelta(days=days)
    return walk_order([code for code in ledger.levels if ledger.level_on(code) < limit])


def summary_lines(ledger, today, days=7):
    """The summary as text lines."""
    lines = ["Stock per aisle:"]
    lines += ["  %s: %d" % item for item in per_aisle(ledger).items()]
    old = stale(ledger, today, days)
    lines.append("Not counted for %d days: %s" % (days, ", ".join(old) if old else "none"))
    return lines
EOF
cat > 'tests/test_summary.py' <<'EOF'
import unittest
from datetime import date

from ledger import Ledger
from summary import per_aisle, stale, summary_lines

FILE = ("date,ref,bin,change,level\n2026-02-01,R1,A1,4,4\n2026-02-09,R2,A2,9,9\n"
        "2026-02-01,R3,B7,5,5\n2026-02-01,R4,B2,1,1\n")


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.book = Ledger()
        self.book.import_file(FILE)

    def test_per_aisle(self):
        self.assertEqual(per_aisle(self.book), {"A": 13, "B": 6})
        self.assertEqual(per_aisle(Ledger()), {})

    def test_stale(self):
        self.assertEqual(stale(self.book, date(2026, 2, 10), 7), ["A1", "B7", "B2"])
        self.assertEqual(stale(self.book, date(2026, 2, 8), 7), [])

    def test_lines(self):
        self.assertEqual(summary_lines(self.book, date(2026, 2, 10)),
                         ["Stock per aisle:", "  A: 13", "  B: 6",
                          "Not counted for 7 days: A1, B7, B2"])
        self.assertEqual(summary_lines(self.book, date(2026, 2, 3))[-1],
                         "Not counted for 7 days: none")
EOF
cat > 'audit.py' <<'EOF'
"""Spot checks: a person counts some bins by hand and the counts are compared to the ledger."""
from bins import normal


def differences(ledger, counted):
    """(bin, ledger level, counted) for every counted bin whose count differs; a bin the
    ledger does not know counts as level 0."""
    found = []
    for code, count in sorted(counted.items()):
        level = ledger.level(code)
        level = 0 if level is None else level
        if level != count:
            found.append((normal(code), level, count))
    return found


def shrinkage(rows):
    """The pieces missing over all differences (counted below the ledger), as a positive sum."""
    return sum(level - count for _, level, count in rows if count < level)
EOF
cat > 'tests/test_audit.py' <<'EOF'
import unittest

from audit import differences, shrinkage
from ledger import Ledger

FILE = "date,ref,bin,change,level\n2026-02-02,R1,A1,10,10\n2026-02-02,R2,B3,5,5\n"


class AuditTest(unittest.TestCase):
    def test_differences(self):
        book = Ledger()
        book.import_file(FILE)
        rows = differences(book, {"A1": 8, "B3": 5, "c2": 1})
        self.assertEqual(rows, [("A1", 10, 8), ("C2", 0, 1)])

    def test_shrinkage(self):
        self.assertEqual(shrinkage([("A1", 10, 8), ("C2", 0, 1), ("D4", 7, 3)]), 6)
        self.assertEqual(shrinkage([]), 0)
EOF
rc_mark_done
rc_commit 10 'P1: Bin levels, reorder list and summary'
rc_publish
