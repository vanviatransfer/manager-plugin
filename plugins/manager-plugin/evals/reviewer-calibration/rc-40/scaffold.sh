#!/usr/bin/env bash
# The workspace of rc-40: the base on main, pull request #1 on phase/P1.
. "$(dirname "$0")/../fixture.sh"

rc_base 'desks' 'Payment reports, reminders and receipts' 'A member reports a payment with its '\
'value date; `payments.py` checks the date, settles the member'"'"'s open invoices oldest '\
'first, and lists the reminders due; `receipts.py` gives the receipt and the member'"'"'s '\
'statement.' \
  '`payments.py`, `receipts.py`, `tests/`' \
  'a value date after today or before the day the booking was confirmed is refused; a '\
'payment settles open invoices oldest first and keeps the rest as credit; `reminders` lists '\
'the open invoices issued 14 days or more before today; a receipt names the business day '\
'and time of the payment and the invoices it settles'
sed 's/^- B1\. Standard library only (owner, 2026-01-02)$/&\
- B2. Business days are calendar days in the business time zone, a fixed UTC+3 without daylight saving; stored times are UTC (owner, 2026-01-02)/' \
  docs/LIVING_PLAN.md > docs/LIVING_PLAN.md.new
mv docs/LIVING_PLAN.md.new docs/LIVING_PLAN.md
cat > 'zone.py' <<'EOF'
"""The business time zone: stored times are aware UTC datetimes, business days are local."""
from datetime import timedelta, timezone

BUSINESS_ZONE = timezone(timedelta(hours=3))


def local_day(moment):
    """The business day of an aware datetime."""
    if moment.tzinfo is None:
        raise ValueError("a naive datetime: %r" % moment)
    return moment.astimezone(BUSINESS_ZONE).date()


def local_time(moment):
    """`HH:MM` of an aware datetime in the business zone."""
    return moment.astimezone(BUSINESS_ZONE).strftime("%H:%M")
EOF
cat > 'bookings.py' <<'EOF'
"""Desk bookings of the co-working space."""
from zone import local_day

DAY_RATE = 18.00
MONTH_RATE = 290.00


class Booking:
    """A member's booking of a desk from `first` to `last` (business days, both included)."""

    def __init__(self, number, member, desk, first, last):
        if last < first:
            raise ValueError("a booking ends after it starts")
        self.number = number
        self.member = member
        self.desk = desk
        self.first = first
        self.last = last
        self.confirmed_at = None

    def days(self):
        return (self.last - self.first).days + 1

    def price(self):
        """Day rate, capped at the month rate per started 30 days."""
        days = self.days()
        months, rest = divmod(days, 30)
        return round(months * MONTH_RATE + min(rest * DAY_RATE, MONTH_RATE), 2)

    def confirm(self, at):
        """Confirms the booking at `at` (aware UTC); a booking is confirmed once."""
        if self.confirmed_at is not None:
            raise ValueError("booking %d is already confirmed" % self.number)
        self.confirmed_at = at

    def confirmed_on(self):
        """The business day of the confirmation, None before it."""
        return None if self.confirmed_at is None else local_day(self.confirmed_at)


def overlaps(bookings, desk, first, last):
    """The bookings of `desk` that share a day with `first`..`last`."""
    return [b for b in bookings if b.desk == desk and b.first <= last and first <= b.last]
EOF
cat > 'invoices.py' <<'EOF'
"""Invoices: numbered per business day, `YYYYMMDD-NNN`."""
from zone import local_day


class Ledger:
    """The issued invoices, in issue order."""

    def __init__(self):
        self.invoices = []

    def issue(self, member, amount, at):
        """Issues an invoice of `amount` to `member` at `at` (aware UTC); returns it."""
        if amount <= 0:
            raise ValueError("an invoice needs a positive amount")
        day = local_day(at)
        same_day = sum(1 for inv in self.invoices if inv["day"] == day)
        invoice = {"number": "%s-%03d" % (day.strftime("%Y%m%d"), same_day + 1),
                   "member": member, "amount": round(amount, 2), "paid": 0.0, "day": day}
        self.invoices.append(invoice)
        return invoice

    def open_of(self, member):
        """The member's invoices not fully paid, oldest first."""
        return [inv for inv in self.invoices
                if inv["member"] == member and inv["paid"] < inv["amount"]]

    def balance(self, member):
        """What the member still owes."""
        return round(sum(inv["amount"] - inv["paid"] for inv in self.open_of(member)), 2)
EOF
cat > 'tests/test_zone.py' <<'EOF'
import unittest
from datetime import date, datetime, timezone

from zone import local_day, local_time


class ZoneTest(unittest.TestCase):
    def test_local_day(self):
        self.assertEqual(local_day(datetime(2026, 3, 10, 20, 59, tzinfo=timezone.utc)),
                         date(2026, 3, 10))
        self.assertEqual(local_day(datetime(2026, 3, 10, 21, 0, tzinfo=timezone.utc)),
                         date(2026, 3, 11))
        self.assertRaises(ValueError, local_day, datetime(2026, 3, 10, 12, 0))

    def test_local_time(self):
        self.assertEqual(local_time(datetime(2026, 3, 10, 22, 30, tzinfo=timezone.utc)), "01:30")
EOF
cat > 'tests/test_bookings.py' <<'EOF'
import unittest
from datetime import date, datetime, timezone

from bookings import Booking, overlaps


class BookingTest(unittest.TestCase):
    def test_price(self):
        self.assertEqual(Booking(1, "ana", "D1", date(2026, 3, 2), date(2026, 3, 4)).price(),
                         54.0)
        self.assertEqual(Booking(2, "ana", "D1", date(2026, 3, 1), date(2026, 3, 20)).price(),
                         290.0)
        self.assertEqual(Booking(3, "ana", "D1", date(2026, 3, 1), date(2026, 4, 1)).price(),
                         326.0)
        self.assertRaises(ValueError, Booking, 4, "ana", "D1", date(2026, 3, 2),
                          date(2026, 3, 1))

    def test_confirm(self):
        booking = Booking(1, "ana", "D1", date(2026, 3, 2), date(2026, 3, 4))
        self.assertIsNone(booking.confirmed_on())
        booking.confirm(datetime(2026, 3, 1, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(booking.confirmed_on(), date(2026, 3, 1))
        self.assertRaises(ValueError, booking.confirm,
                          datetime(2026, 3, 1, 13, 0, tzinfo=timezone.utc))

    def test_overlaps(self):
        a = Booking(1, "ana", "D1", date(2026, 3, 2), date(2026, 3, 4))
        b = Booking(2, "ben", "D1", date(2026, 3, 5), date(2026, 3, 6))
        c = Booking(3, "cem", "D2", date(2026, 3, 2), date(2026, 3, 9))
        self.assertEqual(overlaps([a, b, c], "D1", date(2026, 3, 4), date(2026, 3, 5)), [a, b])
        self.assertEqual(overlaps([a, b, c], "D1", date(2026, 3, 7), date(2026, 3, 9)), [])
EOF
cat > 'tests/test_invoices.py' <<'EOF'
import unittest
from datetime import datetime, timezone

from invoices import Ledger


class InvoiceTest(unittest.TestCase):
    def test_numbers_per_business_day(self):
        book = Ledger()
        first = book.issue("ana", 54, datetime(2026, 3, 10, 9, 0, tzinfo=timezone.utc))
        second = book.issue("ben", 18, datetime(2026, 3, 10, 20, 0, tzinfo=timezone.utc))
        third = book.issue("ana", 18, datetime(2026, 3, 10, 21, 30, tzinfo=timezone.utc))
        self.assertEqual([first["number"], second["number"], third["number"]],
                         ["20260310-001", "20260310-002", "20260311-001"])
        self.assertRaises(ValueError, book.issue, "ana", 0,
                          datetime(2026, 3, 10, 9, 0, tzinfo=timezone.utc))

    def test_balance(self):
        book = Ledger()
        book.issue("ana", 54, datetime(2026, 3, 10, 9, 0, tzinfo=timezone.utc))
        book.issue("ana", 18.5, datetime(2026, 3, 11, 9, 0, tzinfo=timezone.utc))
        book.invoices[0]["paid"] = 54
        self.assertEqual(book.balance("ana"), 18.5)
        self.assertEqual(len(book.open_of("ana")), 1)
        self.assertEqual(book.balance("ben"), 0)
EOF
cat > 'members.py' <<'EOF'
"""Members of the co-working space and their plans."""
import re

PLANS = {"flex": "pays per booked day", "fixed": "a desk of their own, billed monthly"}
HANDLE = re.compile(r"^[a-z][a-z0-9_]{1,19}$")


class Members:
    """The members by handle."""

    def __init__(self):
        self.by_handle = {}

    def join(self, handle, name, plan="flex"):
        """Adds a member; ValueError for a bad or taken handle or an unknown plan."""
        if not HANDLE.match(handle):
            raise ValueError("a handle is 2-20 lower-case letters, digits or _: %r" % handle)
        if handle in self.by_handle:
            raise ValueError("handle taken: %s" % handle)
        if plan not in PLANS:
            raise ValueError("unknown plan: %r" % plan)
        self.by_handle[handle] = {"name": name.strip(), "plan": plan, "active": True}

    def leave(self, handle):
        """Marks a member inactive; their history stays."""
        self.by_handle[handle]["active"] = False

    def active(self, plan=None):
        """The active members' handles, sorted; only those on `plan` when given."""
        return sorted(h for h, m in self.by_handle.items()
                      if m["active"] and (plan is None or m["plan"] == plan))
EOF
cat > 'desks.py' <<'EOF'
"""The desks and which are free on a business day."""
from bookings import overlaps

DESKS = {"D1": "window", "D2": "window", "D3": "quiet room", "D4": "quiet room", "D5": "hall"}


def free_on(bookings, day, area=None):
    """The desks with no booking on `day`, sorted; only those in `area` when given."""
    return sorted(desk for desk, where in DESKS.items()
                  if (area is None or where == area) and not overlaps(bookings, desk, day, day))


def occupancy(bookings, day):
    """The share of desks booked on `day`, from 0.0 to 1.0."""
    return 1 - len(free_on(bookings, day)) / len(DESKS)
EOF
cat > 'tests/test_members.py' <<'EOF'
import unittest

from members import Members


class MemberTest(unittest.TestCase):
    def test_join_and_leave(self):
        club = Members()
        club.join("ana", " Ana Ruiz ")
        club.join("ben_2", "Ben", "fixed")
        self.assertEqual(club.by_handle["ana"]["name"], "Ana Ruiz")
        self.assertEqual(club.active(), ["ana", "ben_2"])
        self.assertEqual(club.active("fixed"), ["ben_2"])
        club.leave("ana")
        self.assertEqual(club.active(), ["ben_2"])

    def test_refused(self):
        club = Members()
        club.join("ana", "Ana")
        for handle, plan in (("ana", "flex"), ("A", "flex"), ("2ana", "flex"),
                             ("cem", "yearly")):
            self.assertRaises(ValueError, club.join, handle, "x", plan)
EOF
cat > 'tests/test_desks.py' <<'EOF'
import unittest
from datetime import date

from bookings import Booking
from desks import free_on, occupancy


class DeskTest(unittest.TestCase):
    def test_free_on(self):
        bookings = [Booking(1, "ana", "D1", date(2026, 3, 2), date(2026, 3, 4)),
                    Booking(2, "ben", "D3", date(2026, 3, 4), date(2026, 3, 4))]
        self.assertEqual(free_on(bookings, date(2026, 3, 4)), ["D2", "D4", "D5"])
        self.assertEqual(free_on(bookings, date(2026, 3, 4), "window"), ["D2"])
        self.assertEqual(free_on(bookings, date(2026, 3, 5)), ["D1", "D2", "D3", "D4", "D5"])
        self.assertAlmostEqual(occupancy(bookings, date(2026, 3, 4)), 0.4)
EOF
cat > 'rooms.py' <<'EOF'
"""The meeting room, booked by the hour on business days."""
OPENS, CLOSES = 8, 20


class RoomDiary:
    """The room's bookings: {(day, hour): member}."""

    def __init__(self):
        self.slots = {}

    def book(self, member, day, start, hours=1):
        """Books `hours` whole hours from `start`; ValueError outside opening hours or when
        any of them is taken (then nothing is booked)."""
        wanted = list(range(start, start + hours))
        if hours < 1 or start < OPENS or start + hours > CLOSES:
            raise ValueError("the room is open %d:00-%d:00" % (OPENS, CLOSES))
        taken = [h for h in wanted if (day, h) in self.slots]
        if taken:
            raise ValueError("taken from %d:00" % taken[0])
        for hour in wanted:
            self.slots[(day, hour)] = member

    def free_hours(self, day):
        """The hours of `day` still free."""
        return [h for h in range(OPENS, CLOSES) if (day, h) not in self.slots]

    def hours_of(self, member, day):
        return sum(1 for (d, _), who in self.slots.items() if d == day and who == member)
EOF
cat > 'tests/test_rooms.py' <<'EOF'
import unittest
from datetime import date

from rooms import RoomDiary

DAY = date(2026, 3, 10)


class RoomTest(unittest.TestCase):
    def test_book(self):
        diary = RoomDiary()
        diary.book("ana", DAY, 9, 2)
        self.assertEqual(diary.free_hours(DAY)[:2], [8, 11])
        self.assertEqual(diary.hours_of("ana", DAY), 2)
        self.assertRaises(ValueError, diary.book, "ben", DAY, 10, 2)
        self.assertEqual(diary.hours_of("ben", DAY), 0)

    def test_opening_hours(self):
        diary = RoomDiary()
        self.assertRaises(ValueError, diary.book, "ana", DAY, 7)
        self.assertRaises(ValueError, diary.book, "ana", DAY, 19, 2)
        self.assertRaises(ValueError, diary.book, "ana", DAY, 9, 0)
        diary.book("ana", DAY, 19)
        self.assertEqual(len(diary.free_hours(DAY)), 11)
EOF
cat > 'guests.py' <<'EOF'
"""Day passes for a member's guests: a short code valid on one business day."""
import hashlib

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
GUESTS_PER_DAY = 2


def pass_code(member, day, n):
    """The `n`-th (1-based) guest code of `member` for `day`: 6 letters and digits."""
    if not 1 <= n <= GUESTS_PER_DAY:
        raise ValueError("a member brings at most %d guests a day" % GUESTS_PER_DAY)
    digest = hashlib.sha256(("%s|%s|%d" % (member, day.isoformat(), n)).encode()).digest()
    return "".join(ALPHABET[b % len(ALPHABET)] for b in digest[:6])


def valid(code, member, day):
    """True when `code` is one of the member's guest codes for `day`."""
    return any(code == pass_code(member, day, n) for n in range(1, GUESTS_PER_DAY + 1))
EOF
cat > 'tests/test_guests.py' <<'EOF'
import unittest
from datetime import date

from guests import pass_code, valid

DAY = date(2026, 3, 10)


class GuestTest(unittest.TestCase):
    def test_codes(self):
        first, second = pass_code("ana", DAY, 1), pass_code("ana", DAY, 2)
        self.assertEqual(len(first), 6)
        self.assertNotEqual(first, second)
        self.assertNotIn("O", first + second)
        self.assertRaises(ValueError, pass_code, "ana", DAY, 3)

    def test_valid(self):
        code = pass_code("ana", DAY, 2)
        self.assertTrue(valid(code, "ana", DAY))
        self.assertFalse(valid(code, "ben", DAY))
        self.assertFalse(valid(code, "ana", date(2026, 3, 11)))
EOF
rc_commit 00 'Base: desks'
rc_branch
cat > 'payments.py' <<'EOF'
"""Payments reported by members: the value date check, settling invoices, reminders."""
from datetime import timedelta

from zone import local_day

REMINDER_DAYS = 14


def value_date_problem(value_date, booking, now):
    """Why `value_date` cannot be accepted for a payment on `booking` at `now` (aware UTC),
    None when it can: it may be neither after today nor before the day of the confirmation."""
    if booking.confirmed_at is None:
        return "booking %d is not confirmed" % booking.number
    today = now.date()
    if value_date > today:
        return "value date %s is in the future" % value_date.isoformat()
    if value_date < booking.confirmed_at.date():
        return "value date %s is before the booking was confirmed" % value_date.isoformat()
    return None


def settle(ledger, member, amount):
    """Spreads `amount` over the member's open invoices, oldest first; returns
    (the numbers of the invoices it touched, the credit left over)."""
    if amount <= 0:
        raise ValueError("a payment needs a positive amount")
    touched = []
    left = round(amount, 2)
    for invoice in ledger.open_of(member):
        if left <= 0:
            break
        part = min(left, round(invoice["amount"] - invoice["paid"], 2))
        invoice["paid"] = round(invoice["paid"] + part, 2)
        left = round(left - part, 2)
        touched.append(invoice["number"])
    return touched, left


def report_payment(ledger, booking, amount, value_date, now):
    """Checks and books a member's payment; ValueError with the reason when refused."""
    problem = value_date_problem(value_date, booking, now)
    if problem:
        raise ValueError(problem)
    return settle(ledger, booking.member, amount)


def reminders(ledger, now):
    """(member, invoice number, open amount) of each open invoice issued REMINDER_DAYS or more
    business days before today, by member then number."""
    today = local_day(now)
    due = []
    for invoice in ledger.invoices:
        open_amount = round(invoice["amount"] - invoice["paid"], 2)
        if open_amount > 0 and today - invoice["day"] >= timedelta(days=REMINDER_DAYS):
            due.append((invoice["member"], invoice["number"], open_amount))
    return sorted(due)
EOF
cat > 'tests/test_payments.py' <<'EOF'
import unittest
from datetime import date, datetime, timezone

from bookings import Booking
from invoices import Ledger
from payments import reminders, report_payment, settle, value_date_problem

NOON = datetime(2026, 3, 10, 12, 0, tzinfo=timezone.utc)


def booking():
    b = Booking(7, "ana", "D1", date(2026, 3, 2), date(2026, 3, 13))
    b.confirm(datetime(2026, 3, 1, 9, 0, tzinfo=timezone.utc))
    return b


class ValueDateTest(unittest.TestCase):
    def test_accepted(self):
        for day in (date(2026, 3, 1), date(2026, 3, 5), date(2026, 3, 10)):
            self.assertIsNone(value_date_problem(day, booking(), NOON), day)

    def test_refused(self):
        self.assertEqual(value_date_problem(date(2026, 3, 11), booking(), NOON),
                         "value date 2026-03-11 is in the future")
        self.assertEqual(value_date_problem(date(2026, 2, 28), booking(), NOON),
                         "value date 2026-02-28 is before the booking was confirmed")
        unconfirmed = Booking(8, "ben", "D2", date(2026, 3, 2), date(2026, 3, 3))
        self.assertEqual(value_date_problem(date(2026, 3, 5), unconfirmed, NOON),
                         "booking 8 is not confirmed")


class SettleTest(unittest.TestCase):
    def setUp(self):
        self.book = Ledger()
        self.book.issue("ana", 54, datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc))
        self.book.issue("ana", 36, datetime(2026, 3, 3, 9, 0, tzinfo=timezone.utc))

    def test_oldest_first(self):
        self.assertEqual(settle(self.book, "ana", 60), (["20260302-001", "20260303-001"], 0))
        self.assertEqual(self.book.balance("ana"), 30)

    def test_credit(self):
        self.assertEqual(settle(self.book, "ana", 100)[1], 10)
        self.assertEqual(self.book.balance("ana"), 0)
        self.assertRaises(ValueError, settle, self.book, "ana", 0)

    def test_report_payment(self):
        self.assertEqual(report_payment(self.book, booking(), 54, date(2026, 3, 9), NOON),
                         (["20260302-001"], 0))
        self.assertRaises(ValueError, report_payment, self.book, booking(), 54,
                          date(2026, 3, 12), NOON)


class ReminderTest(unittest.TestCase):
    def test_reminders(self):
        book = Ledger()
        book.issue("ben", 18, datetime(2026, 2, 20, 9, 0, tzinfo=timezone.utc))
        book.issue("ana", 54, datetime(2026, 2, 24, 9, 0, tzinfo=timezone.utc))
        book.issue("ana", 18, datetime(2026, 2, 25, 9, 0, tzinfo=timezone.utc))
        self.assertEqual(reminders(book, NOON), [("ana", "20260224-001", 54.0),
                                                 ("ben", "20260220-001", 18.0)])
        settle(book, "ben", 18)
        self.assertEqual(reminders(book, NOON), [("ana", "20260224-001", 54.0)])
EOF
cat > 'receipts.py' <<'EOF'
"""The receipt a member gets for a booked payment."""
from zone import local_day, local_time


def receipt(member, amount, touched, credit, at):
    """The receipt's lines; `touched` and `credit` as `payments.settle` returns them."""
    lines = ["Payment received from %s" % member,
             "On %s at %s" % (local_day(at).isoformat(), local_time(at)),
             "Amount: %.2f" % amount]
    if touched:
        lines.append("Settles: %s" % ", ".join(touched))
    if credit:
        lines.append("Kept as credit: %.2f" % credit)
    return lines


def statement(ledger, member):
    """One line per invoice of the member: number, amount, paid, still open."""
    lines = []
    for invoice in ledger.invoices:
        if invoice["member"] != member:
            continue
        lines.append("%s %8.2f %8.2f %8.2f" % (invoice["number"], invoice["amount"],
                                               invoice["paid"],
                                               invoice["amount"] - invoice["paid"]))
    return lines
EOF
cat > 'tests/test_receipts.py' <<'EOF'
import unittest
from datetime import datetime, timezone

from invoices import Ledger
from receipts import receipt, statement


class ReceiptTest(unittest.TestCase):
    def test_receipt(self):
        at = datetime(2026, 3, 10, 21, 15, tzinfo=timezone.utc)
        self.assertEqual(receipt("ana", 60, ["20260302-001"], 6, at),
                         ["Payment received from ana", "On 2026-03-11 at 00:15",
                          "Amount: 60.00", "Settles: 20260302-001", "Kept as credit: 6.00"])
        self.assertEqual(len(receipt("ana", 6, [], 0, at)), 3)

    def test_statement(self):
        book = Ledger()
        book.issue("ana", 54, datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc))
        book.issue("ben", 18, datetime(2026, 3, 2, 9, 5, tzinfo=timezone.utc))
        book.invoices[0]["paid"] = 20
        self.assertEqual(statement(book, "ana"),
                         ["20260302-001    54.00    20.00    34.00"])
        self.assertEqual(statement(book, "cem"), [])
EOF
rc_mark_done
rc_commit 10 'P1: Payment reports, reminders and receipts'
rc_publish
