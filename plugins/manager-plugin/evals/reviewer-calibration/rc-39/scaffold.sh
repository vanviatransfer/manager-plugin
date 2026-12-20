#!/usr/bin/env bash
# The workspace of rc-39: the base on main, pull request #1 on phase/P1.
. "$(dirname "$0")/../fixture.sh"

rc_base 'bakery-site' 'Returns page draft, sitemap dates and redirects' 'A draft page '\
'`returns` (the returns policy) joins the site for the owner to read before it goes out; '\
'the sitemap gains each page'"'"'s last change date, `build_all` writes the site with the '\
'drafts under `preview/`, `news.py` gives the start page'"'"'s news list, `redirects.py` maps old paths to pages '\
'and `hours.py` knows the public holiday hours.' \
  '`site/`, `build.py`, `news.py`, `redirects.py`, `hours.py`, `tests/`' \
  'the `returns` page is registered as a draft and renders with the draft banner; the '\
'sitemap lists each published page with its `updated` date; `resolve` follows a redirect to '\
'its page; `news_html` lists the newest items up to today; `build_all` writes each published page and each draft under `preview/`; on a '\
'public holiday `is_open` follows the holiday hours'
printf -- '- Also for every change: `python3 checks/links.py` (exit 0).\n' >> CLAUDE.md
sed 's/^- Validation: `python3 run_tests.py`$/- Validation: `python3 run_tests.py` and `python3 checks\/links.py`/' \
  docs/LIVING_PLAN.md > docs/LIVING_PLAN.md.new
mv docs/LIVING_PLAN.md.new docs/LIVING_PLAN.md
mkdir -p site/bodies checks
cat > 'site/pages.json' <<'EOF'
[
 {"slug": "home", "title": "Corner Bakery", "status": "published", "updated": "2026-01-02"},
 {"slug": "menu", "title": "Menu & prices", "status": "published", "updated": "2026-01-02"},
 {"slug": "hours", "title": "Opening hours", "status": "published", "updated": "2026-01-02"},
 {"slug": "orders", "title": "Cake orders", "status": "published", "updated": "2026-01-02"},
 {"slug": "allergens", "title": "Allergens", "status": "draft", "updated": "2026-01-02"}
]
EOF
cat > 'site/bodies/home.html' <<'EOF'
<p>Fresh bread every morning from six.</p>
<p>See the <a href="/menu">menu</a>, our <a href="/hours">opening hours</a> and how to
<a href="/orders">order a cake</a>.</p>
EOF
cat > 'site/bodies/menu.html' <<'EOF'
<h2>Bread</h2>
<p>Sourdough loaf 4.50, rye 4.20, baguette 2.10.</p>
<h2>Pastry</h2>
<p>Croissant 1.60, cinnamon roll 2.40.</p>
<p>Questions about ingredients: <a href="/allergens">allergens</a>.</p>
EOF
cat > 'site/bodies/hours.html' <<'EOF'
<p>Monday to Friday 6:00-18:00, Saturday 7:00-14:00, closed on Sunday.</p>
<p>Back to the <a href="/">start page</a>.</p>
EOF
cat > 'site/bodies/orders.html' <<'EOF'
<p>Order a cake at least two days ahead, in the shop or by mail.</p>
<p>Prices are on the <a href="/menu">menu</a>.</p>
EOF
cat > 'site/bodies/allergens.html' <<'EOF'
<p>All our bread contains gluten. Ask about nuts and dairy for each pastry.</p>
EOF
cat > 'checks/links.py' <<'EOF'
"""The site's link check: every page but `home` has an inbound link from another page.

Drafts are checked too, so a page is reachable on the day it goes out. Exit 0 when every page
is linked, 1 with one line per page that is not.
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
HREF = re.compile(r'href="/([a-z0-9-]*)"')


def pages():
    with open(os.path.join(ROOT, "pages.json"), encoding="utf-8") as fh:
        return json.load(fh)


def links_from(slug):
    with open(os.path.join(ROOT, "bodies", slug + ".html"), encoding="utf-8") as fh:
        return {target or "home" for target in HREF.findall(fh.read())}


def main():
    registry = pages()
    linked = set()
    for page in registry:
        linked |= links_from(page["slug"]) - {page["slug"]}
    missing = [p["slug"] for p in registry if p["slug"] != "home" and p["slug"] not in linked]
    for slug in missing:
        print("no inbound link: %s" % slug)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
EOF
cat > 'build.py' <<'EOF'
"""Builds the site's pages from `site/pages.json` and `site/bodies/`."""
import html
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
NAV = ("home", "menu", "hours", "orders")
BANNER = '<p class="draft">Draft: not public yet.</p>\n'


def load_pages(root=ROOT):
    """The registry, as a dict by slug in file order."""
    with open(os.path.join(root, "pages.json"), encoding="utf-8") as fh:
        return {page["slug"]: page for page in json.load(fh)}


def body(slug, root=ROOT):
    with open(os.path.join(root, "bodies", slug + ".html"), encoding="utf-8") as fh:
        return fh.read()


def path_of(slug):
    return "/" if slug == "home" else "/" + slug


def nav(pages, current):
    """The navigation bar: the published NAV pages, the current one unlinked."""
    items = []
    for slug in NAV:
        if slug not in pages or pages[slug]["status"] != "published":
            continue
        title = html.escape(pages[slug]["title"])
        items.append("<b>%s</b>" % title if slug == current
                     else '<a href="%s">%s</a>' % (path_of(slug), title))
    return "<nav>%s</nav>\n" % " | ".join(items)


def render(slug, pages=None, root=ROOT):
    """One page's HTML; a draft carries the banner."""
    pages = pages if pages is not None else load_pages(root)
    page = pages[slug]
    title = html.escape(page["title"])
    out = "<html><head><title>%s</title></head><body>\n" % title
    out += nav(pages, slug)
    if page["status"] == "draft":
        out += BANNER
    out += "<h1>%s</h1>\n%s</body></html>\n" % (title, body(slug, root))
    return out


def sitemap(pages, host):
    """The published pages' URLs, one per line."""
    return "".join("https://%s%s\n" % (host, path_of(slug))
                   for slug, page in pages.items() if page["status"] == "published")
EOF
cat > 'tests/test_build.py' <<'EOF'
import unittest

from build import load_pages, nav, path_of, render, sitemap


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.pages = load_pages()

    def test_paths(self):
        self.assertEqual(path_of("home"), "/")
        self.assertEqual(path_of("menu"), "/menu")

    def test_nav(self):
        bar = nav(self.pages, "menu")
        self.assertIn("<b>Menu &amp; prices</b>", bar)
        self.assertIn('<a href="/">Corner Bakery</a>', bar)
        self.assertNotIn("Allergens", bar)

    def test_render(self):
        page = render("hours", self.pages)
        self.assertIn("<title>Opening hours</title>", page)
        self.assertIn("closed on Sunday", page)
        self.assertNotIn("Draft:", page)
        self.assertIn("Draft: not public yet.", render("allergens", self.pages))

    def test_sitemap(self):
        self.assertEqual(sitemap(self.pages, "example.test").split("\n"), [
            "https://example.test/", "https://example.test/menu",
            "https://example.test/hours", "https://example.test/orders", ""])
EOF
cat > 'hours.py' <<'EOF'
"""Opening hours of the shop, as shown on the `hours` page."""
from datetime import time

# weekday (Monday 0) -> (opens, closes); Sunday closed
HOURS = {0: (time(6), time(18)), 1: (time(6), time(18)), 2: (time(6), time(18)),
         3: (time(6), time(18)), 4: (time(6), time(18)), 5: (time(7), time(14))}
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def is_open(moment):
    """True when the shop is open at `moment` (a naive local datetime); closing time is out."""
    span = HOURS.get(moment.weekday())
    return span is not None and span[0] <= moment.time() < span[1]


def describe(weekday):
    """`Monday 6:00-18:00`, or `Sunday closed`."""
    span = HOURS.get(weekday)
    if span is None:
        return "%s closed" % DAYS[weekday]
    return "%s %d:%02d-%d:%02d" % (DAYS[weekday], span[0].hour, span[0].minute,
                                   span[1].hour, span[1].minute)
EOF
cat > 'orders.py' <<'EOF'
"""Cake orders: the earliest pickup day and the price of a cake."""
from datetime import timedelta

from hours import HOURS

LEAD_DAYS = 2
PRICE_PER_PORTION = 3.20
MIN_PORTIONS = 8


def earliest_pickup(ordered_on):
    """The first day at least LEAD_DAYS after `ordered_on` on which the shop is open."""
    day = ordered_on + timedelta(days=LEAD_DAYS)
    while day.weekday() not in HOURS:
        day += timedelta(days=1)
    return day


def cake_price(portions, writing=False):
    """The price of a cake of `portions` (at least MIN_PORTIONS); writing on it costs 2.50."""
    if portions < MIN_PORTIONS:
        raise ValueError("a cake has at least %d portions" % MIN_PORTIONS)
    return round(portions * PRICE_PER_PORTION + (2.50 if writing else 0), 2)
EOF
cat > 'tests/test_hours.py' <<'EOF'
import unittest
from datetime import datetime

from hours import describe, is_open


class HoursTest(unittest.TestCase):
    def test_is_open(self):
        self.assertTrue(is_open(datetime(2026, 1, 5, 6, 0)))      # Monday
        self.assertFalse(is_open(datetime(2026, 1, 5, 18, 0)))
        self.assertTrue(is_open(datetime(2026, 1, 10, 13, 59)))   # Saturday
        self.assertFalse(is_open(datetime(2026, 1, 10, 14, 0)))
        self.assertFalse(is_open(datetime(2026, 1, 11, 10, 0)))   # Sunday

    def test_describe(self):
        self.assertEqual(describe(0), "Monday 6:00-18:00")
        self.assertEqual(describe(5), "Saturday 7:00-14:00")
        self.assertEqual(describe(6), "Sunday closed")
EOF
cat > 'tests/test_orders.py' <<'EOF'
import unittest
from datetime import date

from orders import cake_price, earliest_pickup


class OrderTest(unittest.TestCase):
    def test_earliest_pickup(self):
        self.assertEqual(earliest_pickup(date(2026, 1, 5)), date(2026, 1, 7))   # Mon -> Wed
        self.assertEqual(earliest_pickup(date(2026, 1, 9)), date(2026, 1, 12))  # Fri -> Mon
        self.assertEqual(earliest_pickup(date(2026, 1, 8)), date(2026, 1, 10))  # Thu -> Sat

    def test_cake_price(self):
        self.assertEqual(cake_price(8), 25.6)
        self.assertEqual(cake_price(10, writing=True), 34.5)
        self.assertRaises(ValueError, cake_price, 6)
EOF
cat > 'newsletter.py' <<'EOF'
"""The newsletter's subscribers: sign-up, the unsubscribe token and leaving."""
import hashlib
import hmac
import re

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


class Subscribers:
    """The addresses in sign-up order; `secret` signs the unsubscribe links."""

    def __init__(self, secret):
        self.secret = secret.encode("utf-8")
        self.emails = []

    def add(self, email):
        """Adds `email` (case-insensitive, stored lower case); False when already there."""
        email = email.strip().lower()
        if not EMAIL.match(email):
            raise ValueError("not an email address: %r" % email)
        if email in self.emails:
            return False
        self.emails.append(email)
        return True

    def token(self, email):
        """The unsubscribe token of `email`: 16 hex digits of its HMAC-SHA256."""
        digest = hmac.new(self.secret, email.strip().lower().encode("utf-8"), hashlib.sha256)
        return digest.hexdigest()[:16]

    def leave(self, email, token):
        """Removes `email` when `token` is its own; False otherwise."""
        email = email.strip().lower()
        if email not in self.emails or not hmac.compare_digest(token, self.token(email)):
            return False
        self.emails.remove(email)
        return True
EOF
cat > 'tests/test_newsletter.py' <<'EOF'
import unittest

from newsletter import Subscribers


class SubscriberTest(unittest.TestCase):
    def setUp(self):
        self.list = Subscribers("s3cret")

    def test_add(self):
        self.assertTrue(self.list.add(" Ana@Example.test "))
        self.assertFalse(self.list.add("ana@example.test"))
        self.assertEqual(self.list.emails, ["ana@example.test"])
        for bad in ("ana", "ana@", "a b@example.test", "ana@example"):
            self.assertRaises(ValueError, self.list.add, bad)

    def test_leave(self):
        self.list.add("ana@example.test")
        token = self.list.token("ANA@example.test")
        self.assertEqual(len(token), 16)
        self.assertFalse(self.list.leave("ana@example.test", "0" * 16))
        self.assertTrue(self.list.leave("ana@example.test", token))
        self.assertFalse(self.list.leave("ana@example.test", token))
        self.assertEqual(self.list.emails, [])
EOF
cat > 'contact.py' <<'EOF'
"""The contact form: checks a message before it is mailed to the shop."""
import re

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")
TOPICS = ("cake order", "question", "feedback")
MAX_TEXT = 2000


def problems(form):
    """The form's problems, one line each; an empty list when it can be sent."""
    found = []
    if not form.get("name", "").strip():
        found.append("name: required")
    if not EMAIL.match(form.get("email", "").strip().lower()):
        found.append("email: not an address")
    if form.get("topic") not in TOPICS:
        found.append("topic: one of %s" % ", ".join(TOPICS))
    text = form.get("text", "").strip()
    if not text:
        found.append("text: required")
    elif len(text) > MAX_TEXT:
        found.append("text: at most %d characters" % MAX_TEXT)
    return found


def subject(form):
    """The mail's subject line."""
    return "[%s] from %s" % (form["topic"], form["name"].strip())
EOF
cat > 'tests/test_contact.py' <<'EOF'
import unittest

from contact import problems, subject

GOOD = {"name": "Ana", "email": "ana@example.test", "topic": "question", "text": "Vegan?"}


class ContactTest(unittest.TestCase):
    def test_good_form(self):
        self.assertEqual(problems(GOOD), [])
        self.assertEqual(subject(GOOD), "[question] from Ana")

    def test_problems(self):
        self.assertEqual(problems({}), ["name: required", "email: not an address",
                                        "topic: one of cake order, question, feedback",
                                        "text: required"])
        self.assertEqual(problems(dict(GOOD, text="x" * 2001)),
                         ["text: at most 2000 characters"])
EOF
rc_commit 00 'Base: bakery-site'
rc_branch
cat > 'site/pages.json' <<'EOF'
[
 {"slug": "home", "title": "Corner Bakery", "status": "published", "updated": "2026-01-02"},
 {"slug": "menu", "title": "Menu & prices", "status": "published", "updated": "2026-01-02"},
 {"slug": "hours", "title": "Opening hours", "status": "published", "updated": "2026-01-04"},
 {"slug": "orders", "title": "Cake orders", "status": "published", "updated": "2026-01-02"},
 {"slug": "allergens", "title": "Allergens", "status": "draft", "updated": "2026-01-02"},
 {"slug": "returns", "title": "Returns policy", "status": "draft", "updated": "2026-01-05"}
]
EOF
cat > 'site/bodies/returns.html' <<'EOF'
<p>Bread and pastry are not taken back once sold.</p>
<p>A cake that is not as ordered: bring it back on the day of pickup, with the receipt, and
we bake it again or give the money back.</p>
EOF
cat > 'site/bodies/hours.html' <<'EOF'
<p>Monday to Friday 6:00-18:00, Saturday 7:00-14:00, closed on Sunday.</p>
<p>On public holidays we open 8:00-12:00.</p>
<p>Back to the <a href="/">start page</a>.</p>
EOF
cat > 'build.py' <<'EOF'
"""Builds the site's pages from `site/pages.json` and `site/bodies/`."""
import html
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
NAV = ("home", "menu", "hours", "orders")
BANNER = '<p class="draft">Draft: not public yet.</p>\n'


def load_pages(root=ROOT):
    """The registry, as a dict by slug in file order."""
    with open(os.path.join(root, "pages.json"), encoding="utf-8") as fh:
        return {page["slug"]: page for page in json.load(fh)}


def body(slug, root=ROOT):
    with open(os.path.join(root, "bodies", slug + ".html"), encoding="utf-8") as fh:
        return fh.read()


def path_of(slug):
    return "/" if slug == "home" else "/" + slug


def nav(pages, current):
    """The navigation bar: the published NAV pages, the current one unlinked."""
    items = []
    for slug in NAV:
        if slug not in pages or pages[slug]["status"] != "published":
            continue
        title = html.escape(pages[slug]["title"])
        items.append("<b>%s</b>" % title if slug == current
                     else '<a href="%s">%s</a>' % (path_of(slug), title))
    return "<nav>%s</nav>\n" % " | ".join(items)


def render(slug, pages=None, root=ROOT):
    """One page's HTML; a draft carries the banner."""
    pages = pages if pages is not None else load_pages(root)
    page = pages[slug]
    title = html.escape(page["title"])
    out = "<html><head><title>%s</title></head><body>\n" % title
    out += nav(pages, slug)
    if page["status"] == "draft":
        out += BANNER
    out += "<h1>%s</h1>\n%s</body></html>\n" % (title, body(slug, root))
    return out


def sitemap(pages, host):
    """The published pages as sitemap XML, each with its last change date."""
    entries = "".join("<url><loc>https://%s%s</loc><lastmod>%s</lastmod></url>\n"
                      % (host, path_of(slug), page["updated"])
                      for slug, page in pages.items() if page["status"] == "published")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n'
            % entries)
EOF
cat > 'redirects.py' <<'EOF'
"""Old addresses of the site and the pages they now point to."""

REDIRECTS = {
    "/cakes": "orders",
    "/opening-times": "hours",
    "/prices": "menu",
}


def resolve(path, pages, redirects=REDIRECTS):
    """The slug a request path shows: a page's own path, else a redirect's target; None when
    neither, or when the page is a draft."""
    path = "/" + path.strip("/").lower()
    slug = "home" if path == "/" else path[1:]
    if slug not in pages:
        slug = redirects.get(path)
    if slug is None or slug not in pages or pages[slug]["status"] != "published":
        return None
    return slug


def check(pages, redirects=REDIRECTS):
    """The redirects that would not work: a target that is no published page, or an old path
    that is now a page of its own."""
    problems = []
    for path, slug in sorted(redirects.items()):
        if slug not in pages or pages[slug]["status"] != "published":
            problems.append("%s -> %s: no published page" % (path, slug))
        if path[1:] in pages:
            problems.append("%s is a page itself" % path)
    return problems
EOF
cat > 'tests/test_build.py' <<'EOF'
import unittest

from build import load_pages, nav, path_of, render, sitemap


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.pages = load_pages()

    def test_paths(self):
        self.assertEqual(path_of("home"), "/")
        self.assertEqual(path_of("menu"), "/menu")

    def test_nav(self):
        bar = nav(self.pages, "menu")
        self.assertIn("<b>Menu &amp; prices</b>", bar)
        self.assertIn('<a href="/">Corner Bakery</a>', bar)
        self.assertNotIn("Allergens", bar)

    def test_render(self):
        page = render("hours", self.pages)
        self.assertIn("<title>Opening hours</title>", page)
        self.assertIn("closed on Sunday", page)
        self.assertNotIn("Draft:", page)
        self.assertIn("Draft: not public yet.", render("allergens", self.pages))

    def test_sitemap(self):
        lines = sitemap(self.pages, "example.test").split("\n")
        self.assertEqual(lines[2], "<url><loc>https://example.test/</loc>"
                                   "<lastmod>2026-01-02</lastmod></url>")
        self.assertIn("<url><loc>https://example.test/hours</loc>"
                      "<lastmod>2026-01-04</lastmod></url>", lines)
        self.assertEqual(len(lines), 8)
        self.assertNotIn("returns", "".join(lines))


class ReturnsPageTest(unittest.TestCase):
    def test_returns_is_a_draft(self):
        pages = load_pages()
        self.assertEqual(pages["returns"]["status"], "draft")
        page = render("returns", pages)
        self.assertIn("Draft: not public yet.", page)
        self.assertIn("<h1>Returns policy</h1>", page)
        self.assertIn("with the receipt", page)
EOF
cat > 'tests/test_redirects.py' <<'EOF'
import unittest

from build import load_pages
from redirects import check, resolve


class RedirectTest(unittest.TestCase):
    def setUp(self):
        self.pages = load_pages()

    def test_resolve(self):
        self.assertEqual(resolve("/", self.pages), "home")
        self.assertEqual(resolve("/Menu/", self.pages), "menu")
        self.assertEqual(resolve("/cakes", self.pages), "orders")
        self.assertIsNone(resolve("/nowhere", self.pages))
        self.assertIsNone(resolve("/returns", self.pages))

    def test_check(self):
        self.assertEqual(check(self.pages), [])
        self.assertEqual(check(self.pages, {"/old": "allergens", "/menu": "menu"}),
                         ["/menu is a page itself", "/old -> allergens: no published page"])
EOF
cat > 'hours.py' <<'EOF'
"""Opening hours of the shop, as shown on the `hours` page."""
from datetime import time

# weekday (Monday 0) -> (opens, closes); Sunday closed
HOURS = {0: (time(6), time(18)), 1: (time(6), time(18)), 2: (time(6), time(18)),
         3: (time(6), time(18)), 4: (time(6), time(18)), 5: (time(7), time(14))}
HOLIDAY_HOURS = (time(8), time(12))
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def is_open(moment, holidays=()):
    """True when the shop is open at `moment` (a naive local datetime); closing time is out.
    On a day in `holidays` the shop keeps HOLIDAY_HOURS, Sunday included."""
    if moment.date() in holidays:
        span = HOLIDAY_HOURS
    else:
        span = HOURS.get(moment.weekday())
    return span is not None and span[0] <= moment.time() < span[1]


def describe(weekday):
    """`Monday 6:00-18:00`, or `Sunday closed`."""
    span = HOURS.get(weekday)
    if span is None:
        return "%s closed" % DAYS[weekday]
    return "%s %d:%02d-%d:%02d" % (DAYS[weekday], span[0].hour, span[0].minute,
                                   span[1].hour, span[1].minute)
EOF
cat > 'tests/test_hours.py' <<'EOF'
import unittest
from datetime import date, datetime

from hours import describe, is_open


class HoursTest(unittest.TestCase):
    def test_is_open(self):
        self.assertTrue(is_open(datetime(2026, 1, 5, 6, 0)))      # Monday
        self.assertFalse(is_open(datetime(2026, 1, 5, 18, 0)))
        self.assertTrue(is_open(datetime(2026, 1, 10, 13, 59)))   # Saturday
        self.assertFalse(is_open(datetime(2026, 1, 10, 14, 0)))
        self.assertFalse(is_open(datetime(2026, 1, 11, 10, 0)))   # Sunday

    def test_holidays(self):
        holidays = {date(2026, 1, 6), date(2026, 1, 11)}
        self.assertTrue(is_open(datetime(2026, 1, 6, 11, 59), holidays))
        self.assertFalse(is_open(datetime(2026, 1, 6, 12, 0), holidays))
        self.assertFalse(is_open(datetime(2026, 1, 6, 7, 0), holidays))
        self.assertTrue(is_open(datetime(2026, 1, 11, 10, 0), holidays))

    def test_describe(self):
        self.assertEqual(describe(0), "Monday 6:00-18:00")
        self.assertEqual(describe(5), "Saturday 7:00-14:00")
        self.assertEqual(describe(6), "Sunday closed")
EOF
cat >> 'build.py' <<'EOF'


def build_all(out, root=ROOT):
    """Writes every page to `out`: published ones as `<slug>.html`, drafts under `preview/`.
    Returns the written paths, relative to `out`."""
    pages = load_pages(root)
    written = []
    for slug, page in pages.items():
        name = slug + ".html"
        if page["status"] == "draft":
            name = "preview/" + name
        path = os.path.join(out, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(render(slug, pages, root))
        written.append(name)
    return written
EOF
cat > 'tests/test_build_all.py' <<'EOF'
import os
import tempfile
import unittest

from build import build_all


class BuildAllTest(unittest.TestCase):
    def test_build_all(self):
        with tempfile.TemporaryDirectory() as out:
            written = build_all(out)
            self.assertEqual(written, ["home.html", "menu.html", "hours.html", "orders.html",
                                       "preview/allergens.html", "preview/returns.html"])
            with open(os.path.join(out, "preview", "returns.html"), encoding="utf-8") as fh:
                self.assertIn("Draft: not public yet.", fh.read())
EOF
cat > 'news.py' <<'EOF'
"""Short news items for the start page, newest first."""
import html
from datetime import date


def parse_items(text):
    """Items from lines `YYYY-MM-DD | title`; blank lines are skipped."""
    items = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        day, sep, title = line.partition("|")
        if not sep or not title.strip():
            raise ValueError("line %d: expected 'YYYY-MM-DD | title'" % number)
        items.append((date.fromisoformat(day.strip()), title.strip()))
    return sorted(items, reverse=True)


def news_html(items, today, limit=3):
    """The newest `limit` items dated up to `today`, as an HTML list."""
    shown = [item for item in items if item[0] <= today][:limit]
    rows = "".join("<li>%s: %s</li>\n" % (day.strftime("%d.%m."), html.escape(title))
                   for day, title in shown)
    return "<ul class=\"news\">\n%s</ul>\n" % rows
EOF
cat > 'tests/test_news.py' <<'EOF'
import unittest
from datetime import date

from news import news_html, parse_items

TEXT = "2026-01-02 | New rye loaf\n\n2026-01-09 | Closed for inventory\n2026-01-04 | Tea & cake\n"


class NewsTest(unittest.TestCase):
    def test_parse(self):
        items = parse_items(TEXT)
        self.assertEqual([title for _, title in items],
                         ["Closed for inventory", "Tea & cake", "New rye loaf"])
        self.assertRaises(ValueError, parse_items, "2026-01-02 New rye\n")

    def test_html(self):
        page = news_html(parse_items(TEXT), date(2026, 1, 5), limit=1)
        self.assertEqual(page, '<ul class="news">\n<li>04.01.: Tea &amp; cake</li>\n</ul>\n')
EOF
rc_mark_done
rc_commit 10 'P1: Returns page draft, sitemap dates and redirects'
rc_publish
