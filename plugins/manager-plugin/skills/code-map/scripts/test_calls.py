"""Tests for codemap.py `calls`.

python3 -m unittest discover -s <this folder>
"""
import contextlib
import io
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import portability  # noqa: E402  (in the plugin folder)
import codemap  # noqa: E402
from test_codemap import run  # noqa: E402

FILES = {
    "pkg/__init__.py": "from pkg.core import helper\n",  # a re-export
    "pkg/core.py": (
        "import os\n"
        "\n"
        "\n"
        "def helper(x):\n"
        "    return x + 1\n"
        "\n"
        "\n"
        "def local_user():\n"
        "    return helper(2)\n"
        "\n"
        "\n"
        "class Box:\n"
        "    def size(self):\n"
        "        return 1\n"
        "\n"
        "    def double(self):\n"
        "        return self.size() * 2\n"
        "\n"
        "\n"
        "@helper\n"
        "def decorated():\n"
        "    pass\n"),
    "pkg/use_import.py": (
        "import pkg.core\n"
        "from pkg import core as c\n"
        "\n"
        "\n"
        "def one():\n"
        "    return pkg.core.helper(1)\n"
        "\n"
        "\n"
        "def two():\n"
        "    return c.helper(2)\n"),
    "pkg/use_from.py": (
        "from pkg.core import helper\n"
        "from pkg.core import helper as h\n"
        "from pkg.core import Box\n"
        "\n"
        "\n"
        "def three():\n"
        "    return helper(3) + h(4)\n"
        "\n"
        "\n"
        "def four():\n"
        "    return Box().size() + Box.size(None)\n"),
    "pkg/use_reexport.py": "from pkg import helper\n\nhelper(5)\n",
    "pkg/other.py": (
        "def uses(obj):\n"
        "    obj.helper(1)\n"
        "    fns = [helper]\n"
        "    getattr(obj, \"helper\")()\n"
        "    label = \"calls helper here\"\n"
        "    return list(map(helper, fns))\n"),
    "pkg/star.py": "from pkg.core import *\n\nhelper(6)\n",
    "pkg/broken.py": "def broken(:\n    helper(1)\n",
    "docs/notes.md": "The helper is documented here; helper twice.\n",
    "web/main.js": "helper();\n",
}

HELPER = [
    "calls helper",
    "definitions:",
    "  pkg/core.py:4 helper",
    "callers:",
    "  pkg/core.py:9 in local_user",
    "  pkg/use_from.py:7 in three",
    "  pkg/use_import.py:6 in one",
    "  pkg/use_import.py:10 in two",
    "  pkg/use_reexport.py:3 in (module level)",
    "possible:",
    "  pkg/__init__.py:1 import",
    "  pkg/core.py:20 decorator",
    "  pkg/other.py:2 attribute call",
    "  pkg/other.py:3 reference",
    "  pkg/other.py:4 getattr",
    "  pkg/other.py:6 reference",
    "  pkg/star.py:3 call",
    "  pkg/use_from.py:1 import",
    "  pkg/use_from.py:2 import",
    "  pkg/use_from.py:2 import (alias h)",
    "  pkg/use_reexport.py:1 import",
    "  pkg/other.py:5 string",  # strings after the code entries
    # 18 in Python (1 in broken.py, not parsed), 2 in notes.md, 1 in main.js
    "text: 21 occurrences of helper, 17 on lines listed above; renamed: h; passed or stored at 2 "
    "places, calls through them not followed; 12 possible; 3 in files not parsed as Python; 1 "
    "Python file not parsed; grep the rest",
    "not parsed: pkg/broken.py (syntax error, line 1)",
    codemap.CALLS_COVERAGE,
]


class CallsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = portability.temp_dir()
        self.root = self.tmp.name
        for rel, text in FILES.items():
            self.write(rel, text)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.git("add", "-A")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.root, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def git(self, *args):
        return subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@t"]
                              + list(args), capture_output=True, check=True).stdout.decode()

    def calls(self, *args):
        code, out = run("calls", *args, "--root", self.root)
        self.assertEqual(code, 0)
        self.assertNotIn("no callers", out)
        self.assertEqual(out.splitlines()[-1], codemap.CALLS_COVERAGE)
        return out.splitlines()

    def refused(self, *args):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            run(*args, "--root", self.root)
        self.assertEqual(stop.exception.code, 2, args)

    def snapshot(self):
        found = {}
        for d, dirs, names in os.walk(self.root):
            dirs[:] = [x for x in dirs if x != ".git"]  # git status refreshes its index
            for name in names:
                path = os.path.join(d, name)
                found[path] = (os.path.getmtime(path), os.path.getsize(path))
        return found

    def test_the_full_answer(self):
        self.assertEqual(self.calls("helper"), HELPER)

    def test_a_qualified_name_finds_the_same_definition(self):
        for name in ("core.helper", "pkg.core.helper"):
            self.assertEqual(self.calls(name)[1:], HELPER[1:], name)
        lines = self.calls("other.helper")  # no such definition: nothing is confident
        self.assertEqual(lines[1:4], ["definitions: none found", "callers: none found",
                                      "possible:"])
        self.assertIn("  pkg/use_import.py:6 attribute call", lines)
        self.assertIn("  pkg/core.py:4 other definition", lines)

    def test_methods(self):
        lines = self.calls("Box.size")
        self.assertEqual(lines[:6], [
            "calls Box.size", "definitions:", "  pkg/core.py:13 Box.size", "callers:",
            "  pkg/core.py:17 in Box.double", "  pkg/use_from.py:11 in four"])
        self.assertEqual(lines[6:8], ["possible:", "  pkg/use_from.py:11 attribute call"])

    def test_nothing_found_still_ends_with_coverage(self):
        self.assertEqual(self.calls("nowhere"), [
            "calls nowhere", "definitions: none found", "callers: none found",
            "possible: none found", "text: 0 occurrences of nowhere, 0 on lines listed above; "
            "1 Python file not parsed; grep the rest",
            "not parsed: pkg/broken.py (syntax error, line 1)", codemap.CALLS_COVERAGE])
        self.write("pkg/broken.py", "")
        self.assertEqual(self.calls("nowhere")[-2:],
                         ["text: 0 occurrences of nowhere, 0 on lines listed above; grep the "
                          "rest", codemap.CALLS_COVERAGE])

    def test_several_names_one_coverage_line(self):
        lines = self.calls("Box.size", "helper")
        self.assertEqual(lines.count(codemap.CALLS_COVERAGE), 1)
        self.assertEqual([x for x in lines if x.startswith("calls ")],
                         ["calls Box.size", "calls helper"])
        self.assertEqual(lines[lines.index("calls helper"):], HELPER)

    def test_deterministic_and_writes_nothing(self):
        before, status = self.snapshot(), self.git("status", "--porcelain")
        self.assertEqual(self.calls("helper"), self.calls("helper"))
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.git("status", "--porcelain"), status)

    def test_map_pages_are_left_out_and_a_secret_file_is_counted_unread(self):
        self.assertEqual(run("build", "--root", self.root)[0], 0)
        self.git("add", "-A")
        self.assertEqual(self.calls("helper"), HELPER)  # the map pages: not counted
        self.write("secrets/keys.py", "helper = 1\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        self.assertEqual(lines[-3], HELPER[-3].replace(
            "; grep the rest", "; 1 tracked file not read (sensitive, vendored or skipped, "
            "symlinks, too large or not text); grep the rest"))
        self.assertNotIn("secrets/keys.py", "\n".join(lines))

    def test_the_cap_and_all(self):
        self.write("pkg/many.py", "from pkg.core import helper\n"
                   + "".join("helper(%d)\n" % n for n in range(45)))
        self.git("add", "-A")
        lines = self.calls("helper")
        callers = lines[lines.index("callers:") + 1:lines.index("possible:")]
        self.assertEqual(len(callers), codemap.CALLS_LIMIT + 1)
        self.assertEqual(callers[-1], "  … 10 more (rerun with --all)")  # 5 + 45 callers
        self.assertEqual(lines[-3], "text: 67 occurrences of helper, 53 on lines listed above; "
                                    "renamed: h; passed or stored at 2 places, calls through "
                                    "them not followed; 13 possible; 3 in files not parsed "
                                    "as Python; 1 Python file not parsed; "
                                    "cut (rerun with --all); grep the rest")
        full = self.calls("helper", "--all")
        callers = full[full.index("callers:") + 1:full.index("possible:")]
        self.assertEqual(len(callers), 50)
        self.assertFalse(any("rerun with --all" in x for x in full))
        self.assertIn("63 on lines listed above", full[-3])

    def test_unreadable_python_is_named(self):
        with open(os.path.join(self.root, "pkg", "blob.py"), "wb") as fh:
            fh.write(b"\0helper\n")
        self.git("add", "-A")
        self.assertEqual(self.calls("x")[-2], "not parsed: pkg/blob.py (unreadable, too large or "
                                              "not text), pkg/broken.py (syntax error, line 1)")

    def test_alias_of_an_unresolved_import_stays_possible(self):
        self.write("pkg/alias.py", "from elsewhere import helper as hp\n\nhp(1)\nx = hp\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        for line in ("  pkg/alias.py:1 import", "  pkg/alias.py:3 call (alias hp)",
                     "  pkg/alias.py:4 renamed to x"):
            self.assertIn(line, lines)

    def test_assignment_and_attribute_reference(self):
        self.write("pkg/patch.py", "import pkg.core\n\npkg.core.helper = print\nf = pkg.core.helper"
                                   "\nhelper = 3\ng = [pkg.core.helper]\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        for line in ("  pkg/patch.py:3 assignment", "  pkg/patch.py:4 renamed to f",
                     "  pkg/patch.py:5 assignment", "  pkg/patch.py:6 attribute reference"):
            self.assertIn(line, lines)

    def test_a_stored_reference_is_no_complete_list(self):
        self.write("pkg/table.py", "from pkg.core import local_user\n\nFNS = [local_user]\n"
                                   "FNS[0]()\n")
        self.git("add", "-A")
        self.assertEqual(self.calls("local_user")[-3], (
            "text: 3 occurrences of local_user, 3 on lines listed above; passed or stored at 1 "
            "place, calls through it not followed; 2 possible; 1 Python file not parsed; grep "
            "the rest"))
        self.write("pkg/broken.py", "")
        self.assertEqual(self.calls("double")[-2], "text: 1 occurrence of double, 1 on lines "
                                                   "listed above; called implicitly (operators, "
                                                   "protocols, base classes, frameworks); grep "
                                                   "the rest")  # a method

    def test_refusals(self):
        self.refused("calls")
        self.refused("calls", "not a name")
        self.refused("calls", "helper(")
        self.refused("query", "helper", "--all")
        self.refused("calls", "helper", "--budget", "9")


# The target bound under other names: a renamed re-export, an alias imported into a second file,
# a module-level alias imported elsewhere.
RENAMED = {
    "pkg/core.py": "def helper(x):\n    return x\n",
    "pkg/__init__.py": "from .core import helper as public_helper\n",
    "app.py": "from pkg import public_helper\n\n\ndef main():\n    public_helper(1)\n",
    "shim.py": "from pkg.core import helper as h\n",
    "user.py": "from shim import h\n\n\ndef run():\n    h(2)\n",
    "al.py": "from pkg import core\nalias = core.helper\n",
    "al_user.py": "from al import alias\nalias(3)\n",
}


class RenamedTest(CallsTest):
    def setUp(self):
        self.tmp = portability.temp_dir()
        self.root = self.tmp.name
        for rel, text in RENAMED.items():
            self.write(rel, text)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.git("add", "-A")

    def test_calls_through_other_names_are_callers(self):
        for name in ("helper", "pkg.core.helper"):
            self.assertEqual(self.calls(name)[1:-1], [
                "definitions:", "  pkg/core.py:1 helper",
                "callers:", "  al_user.py:2 in (module level)", "  app.py:5 in main",
                "  user.py:5 in run",
                "possible:", "  al.py:2 renamed to alias",
                "  al_user.py:1 import (alias alias)", "  app.py:1 import (alias public_helper)",
                "  pkg/__init__.py:1 import", "  pkg/__init__.py:1 import (alias public_helper)",
                "  shim.py:1 import", "  shim.py:1 import (alias h)",
                "  user.py:1 import (alias h)",
                "text: 4 occurrences of helper, 4 on lines listed above; renamed: alias, h, "
                "public_helper; 8 possible; grep the rest"], name)

    def test_an_alias_it_cannot_follow_is_still_named(self):
        self.write("al.py", "import elsewhere\nalias = elsewhere.helper\n")  # unresolved
        self.write("loc.py", "from pkg.core import helper\n\n\ndef go():\n    fn = helper\n"
                             "    return fn(1)\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        self.assertIn("  al_user.py:2 call (alias alias)", lines)  # possible, not a caller
        self.assertIn("  loc.py:6 call (alias fn)", lines)
        self.assertEqual(lines[-2], "text: 6 occurrences of helper, 6 on lines listed above; "
                                    "renamed: alias, fn, h, public_helper; 12 possible; grep the "
                                    "rest")

    def test_the_text_line_never_claims_completeness_with_a_renamed_binding(self):
        for name in ("helper", "public_helper", "h", "alias"):
            text = [x for x in self.calls(name) if x.startswith("text: ")]
            self.assertEqual(len(text), 1, name)
            self.assertNotIn("all on lines", text[0], name)
            self.assertIn("grep", text[0], name)

    test_the_full_answer = test_a_qualified_name_finds_the_same_definition = None
    test_methods = test_nothing_found_still_ends_with_coverage = None
    test_several_names_one_coverage_line = None
    test_map_pages_are_left_out_and_a_secret_file_is_counted_unread = None
    test_the_cap_and_all = test_unreadable_python_is_named = None
    test_alias_of_an_unresolved_import_stays_possible = None
    test_assignment_and_attribute_reference = test_refusals = None
    test_deterministic_and_writes_nothing = test_a_stored_reference_is_no_complete_list = None


class Fixture(unittest.TestCase):
    """A temporary repository of the given files, with CallsTest's helpers."""
    files = {}
    calls, write, git = CallsTest.calls, CallsTest.write, CallsTest.git
    tearDown = CallsTest.tearDown

    def setUp(self):
        self.tmp = portability.temp_dir()
        self.root = self.tmp.name
        for rel, text in self.files.items():
            self.write(rel, text)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.git("add", "-A")

    def text(self, *args):
        return [x for x in self.calls(*args) if x.startswith("text: ")]


class LookupTest(Fixture):
    """A literal getattr or lookup assigned to a name: the name is renamed, its calls possible."""
    files = {
        "pkg/__init__.py": "",
        "pkg/core.py": "def helper(x):\n    return x\n\n\nclass Box:\n    def size(self):\n"
                       "        return 1\n",
        "g.py": "from pkg import core\ng = getattr(core, \"helper\")\ng()\n",
        "d.py": "from pkg import core\nh = core.__dict__[\"helper\"]\nh()\n",
        "s.py": "class Thing:\n    def run(self):\n        fn = getattr(self, \"size\", None)\n"
                "        fn()\n",
        "o.py": "import operator\nfrom pkg import core\noperator.attrgetter(\"Box\")(core)\n",
    }

    def test_getattr_and_dict_lookups(self):
        lines = self.calls("helper")
        self.assertIn("callers: none found", lines)
        for line in ("  d.py:2 renamed to h", "  d.py:3 call (alias h)", "  g.py:2 getattr",
                     "  g.py:2 renamed to g", "  g.py:3 call (alias g)", "  d.py:2 string"):
            self.assertIn(line, lines)
        self.assertFalse(any("assignment (alias" in x for x in lines), lines)  # listed once
        self.assertEqual(lines[-2], "text: 3 occurrences of helper, 3 on lines listed above; "
                                    "renamed: g, h; 6 possible; grep the rest")

    def test_getattr_with_a_default_on_self(self):
        lines = self.calls("Box.size")
        self.assertIn("  s.py:3 renamed to fn", lines)
        self.assertIn("  s.py:4 call (alias fn)", lines)
        self.assertIn("renamed: fn;", lines[-2])

    def test_attrgetter_is_possible(self):
        lines = self.calls("Box")
        self.assertIn("  o.py:3 string", lines)
        self.assertEqual(lines[-2], "text: 2 occurrences of Box, 2 on lines listed above; "
                                    "1 possible; grep the rest")


class UnreadTest(Fixture):
    """A tracked Python file the scan can't read is named, and the text line says so."""
    files = {"core.py": "def f():\n    pass\n\n\ndef g():\n    f()\n"}

    def test_a_big_file_and_a_nul_byte(self):
        self.assertEqual(self.text("f"), ["text: 2 occurrences of f, 2 on lines listed above; "
                                          "grep the rest"])
        for name, data in (("big.py", b"f()\n" + b"#" * (600 * 1024) + b"\n"),
                           ("zero.py", b"f()\n\0\n")):
            with open(os.path.join(self.root, name), "wb") as fh:
                fh.write(data)
        self.git("add", "-A")
        lines = self.calls("f")
        self.assertEqual(lines[-3], "text: 2 occurrences of f, 2 on lines listed above; 2 Python "
                                    "files not parsed; grep the rest")
        self.assertEqual(lines[-2], "not parsed: big.py (unreadable, too large or not text), "
                                    "zero.py (unreadable, too large or not text)")


class NotPythonTest(Fixture):
    """Occurrences in files not parsed as Python (an entry point in pyproject.toml, a notebook,
    YAML) are counted on the text line; a Python file it couldn't parse is counted on its own."""
    files = {"core.py": "def main():\n    pass\n",
             "pyproject.toml": "[project.scripts]\ntool = \"core:main\"\n",
             "nb.ipynb": "{\"cells\": [{\"source\": [\"main()\"]}]}\n",
             "ci.yml": "run: python -c 'import core; core.main()'\n"}

    def test_the_count_and_the_coverage(self):
        self.assertEqual(self.text("main"), [
            "text: 4 occurrences of main, 1 on lines listed above; 3 in files not parsed as "
            "Python; grep the rest"])
        self.write("bad.py", "main(\n")
        self.git("add", "-A")
        self.assertEqual(self.text("main"), [
            "text: 5 occurrences of main, 1 on lines listed above; 3 in files not parsed as "
            "Python; 1 Python file not parsed; grep the rest"])
        self.assertIn("other languages, code outside the repository (frameworks or tools calling "
                      "it by name, other packages), untracked files", codemap.CALLS_COVERAGE)


class CompletenessTest(Fixture):
    """The text line never says every occurrence is listed; it gives the reasons it knows."""
    files = {"core.py": "def f():\n    pass\n\n\ndef g():\n    f()\n"}

    def test_never_all_and_the_reasons(self):
        bare = "text: 2 occurrences of f, 2 on lines listed above; grep the rest"
        self.assertEqual(self.text("f"), [bare])
        many = "from core import f\n" + "f()\n" * 45
        for label, rel, text, args, expected in (
                ("possible", "x.py", "def g(obj):\n    obj.f()\n", (), "; 1 possible;"),
                ("not parsed", "x.py", "def (:\n", (), "; 1 Python file not parsed;"),
                ("renamed", "x.py", "from core import f as g\ng()\n", (), "; renamed: g;"),
                ("shadowed", "x.py", "def g(f):\n    f()\n", (), "; 1 possible;"),
                ("cut", "x.py", many, (), "; 1 possible; cut (rerun with --all);"),
                ("cut, all", "x.py", many, ("--all",), "; 1 possible; grep the rest"),
                ("sensitive", "secrets.py", "f()\n", (), "; 1 tracked file not read"),
                ("vendored", "vendor/v.py", "f()\n", (), "; 1 tracked file not read"),
                ("not text", "x.bin", "\0f\n", (), "; 1 tracked file not read")):
            self.write(rel, text)
            self.git("add", "-A")
            out = run("calls", "f", *args, "--root", self.root)[1]
            self.assertNotIn("all on lines listed", out, label)
            line = self.text("f", *args)[0]
            self.assertIn(expected, line, label)
            self.assertTrue(line.endswith("; grep the rest"), label)
            os.remove(os.path.join(self.root, *rel.split("/")))
            self.git("add", "-A")
            self.assertEqual(self.text("f"), [bare], label)
        self.write("x.py", "import core\n" + "core.f()\n" * 39)  # 40 callers, no cut
        self.git("add", "-A")
        self.assertEqual(self.text("f"), ["text: 41 occurrences of f, 41 on lines listed above; "
                                          "grep the rest"])

    @unittest.skipIf(not hasattr(os, "symlink") or sys.platform == "win32", "no symlinks")
    def test_a_tracked_symlink_is_counted(self):
        os.symlink("core.py", os.path.join(self.root, "link.py"))
        self.git("add", "-A")
        self.assertIn("; 1 tracked file not read", self.text("f")[0])

    def test_submodules_are_not_counted(self):
        """1.0.42: a submodule's entry is a folder, whatever its name ends like."""
        before = self.calls("f")
        for path in ("libs/three.js", "libs/plain", "libs/mod.py"):
            os.makedirs(os.path.join(self.root, *path.split("/")))
            self.git("update-index", "--add", "--cacheinfo", "160000,%s,%s" % ("1" * 40, path))
        self.assertEqual(self.calls("f"), before)
        self.write("secrets.py", "f()\n")
        self.git("add", "secrets.py")
        self.assertIn("; 1 tracked file not read", self.text("f")[0])
        for text in (codemap.CALLS_COVERAGE, codemap.CPP_COVERAGE, codemap.JS_COVERAGE,
                     codemap.PATTERN_COVERAGE):
            self.assertIn("untracked files, submodules, and tracked files", text)


IMPLICIT = "; called implicitly (operators, protocols, base classes, frameworks);"


class ImplicitTest(Fixture):
    """Calls with no name in the text: constructors, protocols, base classes."""
    files = {
        "box.py": "class Box:\n    def __init__(self, n):\n        self.n = n\n\n"
                  "    def __add__(self, other):\n        return self.n + other.n\n\n\n"
                  "class Worker(Base):\n    def run(self):\n        pass\n\n\n"
                  "class Base:\n    def go(self):\n        pass\n",
        "use.py": "from box import Box\nimport box\n\nb = Box(1) + box.Box(2)\nkind = Box\n",
        "tool": "#!/usr/bin/env python3\nfrom box import Box\nBox(3)\n",
        "plain.py": "def plain():\n    pass\n",
    }

    def test_constructor_calls_are_possible(self):
        lines = self.calls("Box.__init__")
        for line in ("  use.py:4 constructor call", "  tool:3 constructor call"):
            self.assertIn(line, lines)
        self.assertIn(IMPLICIT, lines[-2])

    def test_dunders_methods_and_test_names_say_implicit(self):
        self.write("tests/conftest.py", "def db():\n    pass\n")
        self.write("tests/test_box.py", "def test_add():\n    pass\n")
        self.git("add", "-A")
        for name in ("__add__", "Worker.run", "Base.go", "db", "test_add", "pytest_configure"):
            self.assertIn(IMPLICIT, self.text(name)[0], name)
        self.assertNotIn("implicitly", self.text("plain")[0])

    def test_a_decorated_function_says_so(self):
        self.write("web.py", "import atexit\napp = object()\n\n\n@app.route(\"/\")\n"
                             "def index():\n    pass\n\n\n@atexit.register\ndef bye():\n"
                             "    pass\n")
        self.git("add", "-A")
        for name in ("index", "bye"):
            line = self.text(name)[0]
            self.assertIn("; decorated: may be registered and called through its decorator;",
                          line, name)
            self.assertNotIn("implicitly", line, name)
        self.assertNotIn("decorated", self.text("plain")[0])


class ShadowTest(Fixture):
    """A bare-name call of a parameter or of a name assigned in its function or at module level
    is no confident caller."""
    files = {
        "core.py": "def helper():\n    pass\n",
        "a.py": "from core import helper\n\n\ndef p(helper):\n    helper()\n\n\n"
                "def q():\n    helper = print\n    helper()\n\n\ndef r():\n    helper()\n",
        "b.py": "from core import helper\nhelper = staticmethod(helper)\nhelper()\n",
    }

    def test_a_shadowed_module_and_a_lambda_parameter(self):
        self.write("c.py", "import core\nfrom core import helper\n\n\ndef g(core):\n"
                           "    core.helper()\n\n\nh = lambda helper: helper()\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        self.assertIn("  c.py:6 attribute call (shadowed)", lines)
        self.assertIn("  c.py:9 call (shadowed)", lines)
        self.assertFalse(any(x.startswith("  c.py:") and " in " in x for x in lines), lines)

    def test_a_file_nested_too_deeply_is_not_parsed(self):
        deep = "x = 1" + "+1" * 3000 + "\n"  # parses, but its tree is too deep to walk
        self.write("deep.py", "from core import helper\nhelper()\n" + deep)
        self.git("add", "-A")
        lines = self.calls("helper")
        self.assertIn("  a.py:14 in r", lines)  # the other files still answer
        self.assertTrue(any(x.startswith("not parsed: ") and "deep.py (" in x for x in lines),
                        lines)  # nested too deeply to walk, or (older Pythons) to parse

    def test_class_body_and_match_captures_shadow(self):
        self.write("k.py", "from core import helper\n\n\nclass K:\n    helper = print\n"
                           "    helper()\n")
        self.write("m.py", "from core import helper\n\n\ndef f(v):\n    match v:\n"
                           "        case [helper]:\n            helper()\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        self.assertIn("  k.py:6 call (shadowed)", lines)
        if sys.version_info >= (3, 10):
            self.assertIn("  m.py:7 call (shadowed)", lines)
        self.assertFalse(any(x.startswith(("  k.py:", "  m.py:")) and " in " in x
                             for x in lines), lines)

    def test_too_many_parentheses_is_nested_too_deeply(self):
        self.write("paren.py", "x = " + "[" * 300 + "]" * 300 + "\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        self.assertIn("not parsed: paren.py (nested too deeply)", lines)

    def test_shadowed_calls_are_possible(self):
        lines = self.calls("helper")
        self.assertEqual(lines[lines.index("callers:"):lines.index("callers:") + 2],
                         ["callers:", "  a.py:14 in r"])
        for line in ("  a.py:5 call (shadowed)", "  a.py:10 call (shadowed)",
                     "  b.py:3 call (shadowed)"):
            self.assertIn(line, lines)


class LinePatternTest(Fixture):
    """JavaScript and TypeScript: the map's line-pattern definitions, never `definitions: none
    found` for a name the map lists; callers by import (`JsImportTest`); Go and the other
    line-pattern languages: text occurrences, callers not resolved."""
    files = {"src/price.js": "// prices\nexport function formatPrice(n) {\n  return n;\n}\n",
             "src/cart.ts": "import { formatPrice } from './price';\n"
                            "export const total = (x: number) => formatPrice(x);\n"
                            "const f = formatPrice;\nobj.formatPrice(3);\n",
             "README.md": "formatPrice\n"}

    def calls(self, *args):
        code, out = run("calls", *args, "--root", self.root)
        self.assertEqual(code, 0)
        return out.splitlines()

    def test_definitions_possible_and_the_coverage(self):
        lines = self.calls("formatPrice")
        self.assertEqual(lines[:9], [
            "calls formatPrice", "definitions:", "  src/price.js:2 function formatPrice",
            codemap.JS_CALLERS, "possible:", "  src/cart.ts:2 call (bound by import) in total",
            "  src/cart.ts:1 import", "  src/cart.ts:3 reference", "  src/cart.ts:4 member call"])
        self.assertNotIn("definitions: none found", lines)
        self.assertTrue(lines[-2].startswith("text: 6 occurrences of formatPrice, 5 on lines "
                                             "listed above;"), lines[-2])
        self.assertIn("JavaScript: callers by relative import binding only", lines[-2])
        self.assertIn("1 in other files", lines[-2])
        self.assertEqual(lines[-1], codemap.JS_COVERAGE)

    def test_a_typescript_definition(self):
        lines = self.calls("total")
        self.assertEqual(lines[1:4], ["definitions:", "  src/cart.ts:2 const total",
                                      codemap.JS_CALLERS])
        self.assertEqual(lines[-1], codemap.JS_COVERAGE)

    def test_a_go_name_keeps_the_pattern_coverage(self):
        self.write("srv/main.go", "package main\n\nfunc Serve() {}\n\nfunc main() { Serve() }\n")
        self.git("add", "-A")
        lines = self.calls("Serve")
        self.assertEqual(lines[1:5], ["definitions:", "  srv/main.go:3 function Serve",
                                      "callers: not resolved for Go; grep -n -w Serve",
                                      "possible:"])
        self.assertIn("  srv/main.go:5 call", lines)
        self.assertIn("Go not resolved", lines[-2])
        self.assertEqual(lines[-1], codemap.PATTERN_COVERAGE)

    def test_a_go_definition_beside_javascript_callers_says_go_is_not_resolved(self):
        self.write("srv/main.go", "package main\n\nfunc Serve() {}\n")
        self.write("src/srv.js", "export function Serve() {}\n")
        self.write("src/up.js", "import { Serve } from './srv';\nServe();\n")
        self.git("add", "-A")
        lines = self.calls("Serve")
        start = lines.index(codemap.JS_CALLERS)
        self.assertEqual(lines[start:start + 3], [
            codemap.JS_CALLERS, "callers: not resolved for Go; grep -n -w Serve", "possible:"])
        self.assertIn("  src/up.js:2 call (bound by import) in (module level)", lines)

    def test_a_go_definition_beside_javascript_with_no_calls_states_both(self):
        self.write("srv/main.go", "package main\n\nfunc Serve() {}\n")
        self.write("src/srv.js", "export function Serve() {}\n")
        self.git("add", "-A")
        lines = self.calls("Serve")
        start = lines.index(codemap.JS_CALLERS)
        self.assertEqual(lines[start + 1], "callers: not resolved for Go; grep -n -w Serve")

    def test_a_python_name_keeps_the_python_coverage(self):
        self.write("core.py", "def helper():\n    pass\n")
        self.git("add", "-A")
        lines = self.calls("helper")
        self.assertEqual(lines[1:3], ["definitions:", "  core.py:1 helper"])
        self.assertEqual(lines[-1], codemap.CALLS_COVERAGE)

    def test_a_python_name_also_defined_in_javascript_keeps_its_python_result(self):
        self.write("b.py", "def unused():\n    pass\n")
        self.git("add", "-A")
        before = self.calls("unused")
        self.write("c.js", "export function unused() {}\n")
        self.git("add", "-A")
        lines = self.calls("unused")
        self.assertEqual(lines[:4], ["calls unused", "definitions:", "  b.py:1 unused",
                                     "callers: none found"])
        self.assertEqual(lines[:-2], before[:-2])
        self.assertEqual(lines[-2], "text: 2 occurrences of unused, 1 on lines listed above; 1 "
                         "in files not parsed as Python; grep the rest")
        self.assertEqual(lines[-1], codemap.CALLS_COVERAGE)

    def test_cpp_call_sites_of_a_typescript_name_keep_the_js_coverage(self):
        self.write("src/cart.ts", "export function onlyTs(n: number) {\n  return n;\n}\n")
        self.write("c.cpp", "int main() { return onlyTs(1); }\n")
        self.git("add", "-A")
        lines = self.calls("onlyTs")
        self.assertIn("  src/cart.ts:1 function onlyTs", lines)
        self.assertIn("  c.cpp:1 call", lines)
        self.assertEqual(lines[-1], codemap.JS_COVERAGE)
        self.assertNotIn(codemap.CPP_COVERAGE, lines)


class JsImportTest(Fixture):
    """JavaScript and TypeScript callers by import binding (1.0.15): named, aliased, default and
    namespace imports, `require`, re-exports through barrels (two levels, a cycle), shadowing,
    comments and template strings, a same-named export elsewhere (never a caller)."""
    files = {
        "src/lib/price.ts": "// prices\nexport function formatPrice(n: number) {\n"
                            "  return n.toFixed(2);\n}\n\nexport function twice(n: number) {\n"
                            "  return formatPrice(n) + formatPrice(n);\n}\n\n"
                            "export default function main() {\n  return 1;\n}\n",
        "src/lib/index.ts": "export { formatPrice, formatPrice as fp } from './price';\n",
        "src/barrel.ts": "export * from './lib/index';\nexport * as prices from './lib/price';\n",
        "src/cycle.ts": "export * from './barrel';\nexport * from './cycle2';\n",
        "src/cycle2.ts": "export * from './cycle';\n",
        "src/ui/cart.tsx": "import {\n  formatPrice,\n  fp as money,\n} from '../lib/index';\n"
                           "import main from '../lib/price';\n"
                           "import * as m from '../lib/price';\n\n"
                           "export function Cart(props) {\n"
                           "  // formatPrice(1) in a comment\n"
                           "  const s = `total ${formatPrice(2)}`;\n"
                           "  const t = 'formatPrice(3)';\n"
                           "  return money(1) + m.formatPrice(2) + main();\n}\n\n"
                           "export const Row = () => <formatPrice />;\n",
        "src/ui/req.js": "const { formatPrice: fmt } = require('../lib/price');\n"
                         "const lib = require('../barrel');\n\nfunction useIt() {\n"
                         "  return fmt(1) + lib.formatPrice(2) + obj.formatPrice(3);\n}\n",
        "src/ui/shadow.ts": "import { formatPrice } from '../cycle';\n\n"
                            "function local(formatPrice) {\n  return formatPrice(1);\n}\n",
        "src/ui/ns.ts": "import { prices } from '../barrel';\n"
                        "export const p = prices.formatPrice(1);\n",
        "other/price.ts": "export function formatPrice(x) { return x; }\n",
        "other/use.ts": "import { formatPrice } from './price';\nformatPrice(5);\n",
    }

    def calls(self, *args):
        code, out = run("calls", *args, "--root", self.root)
        self.assertEqual(code, 0)
        return out.splitlines()

    def bound(self, lines):
        """The `call (bound by import)` lines as `path:line in <symbol>`; there is never a
        confident caller of a JavaScript or TypeScript definition (since 1.0.15)."""
        self.assertIn(codemap.JS_CALLERS, lines)
        self.assertNotIn("callers:", lines)
        sep = " %s in " % codemap.JS_BOUND
        return ["%s in %s" % tuple(x.split(sep, 1)) for x in lines if sep in x]

    def section(self, lines, head):
        start = lines.index(head)
        end = next(i for i in range(start + 1, len(lines)) if not lines[i].startswith("  "))
        return lines[start + 1:end]

    def test_callers_by_import_binding(self):
        lines = self.calls("lib.price.formatPrice")
        self.assertEqual(lines[1:3], ["definitions:", "  src/lib/price.ts:2 function formatPrice"])
        self.assertEqual(self.bound(lines), [
            "  src/lib/price.ts:7 in twice",  # its own file
            "  src/ui/cart.tsx:12 in Cart",  # alias through a barrel, `m.formatPrice`
            "  src/ui/ns.ts:2 in p",  # `export * as prices`
            "  src/ui/req.js:5 in useIt"])  # require: destructured and namespace
        possible = self.section(lines, "possible:")
        for line in ("  src/barrel.ts:1 re-export", "  src/barrel.ts:2 re-export",
                     "  src/lib/index.ts:1 re-export", "  src/cycle.ts:1 re-export",
                     "  src/ui/cart.tsx:1 import", "  src/ui/cart.tsx:10 call in a template",
                     "  src/ui/cart.tsx:15 JSX", "  src/ui/req.js:5 member call",
                     "  src/ui/shadow.ts:4 call (shadowed)", "  other/price.ts:1 other definition",
                     "  other/use.ts:2 call (not bound to the definition)"):
            self.assertIn(line, possible)
        for gone in ("src/ui/cart.tsx:9", "src/ui/cart.tsx:11", "other/use.ts:2 in"):
            self.assertFalse(any(gone in x for x in lines if not x.startswith("text:")), gone)
        self.assertEqual(lines[-1], codemap.JS_COVERAGE)

    def test_the_default_export_and_a_bare_name(self):
        lines = self.calls("main")
        self.assertEqual(self.bound(lines), ["  src/ui/cart.tsx:12 in Cart"])
        lines = self.calls("formatPrice")  # both definitions: each one's own callers
        self.assertIn("  other/use.ts:2 in (module level)", self.bound(lines))

    def test_a_regex_literal_line_is_possible(self):
        self.write("src/ui/re.js", "import { twice } from '../lib/price';\n"
                                   "const x = /a'b/.test(s) && twice(1);\ntwice(2);\n")
        self.git("add", "-A")
        lines = self.calls("twice")
        self.assertEqual(self.bound(lines), ["  src/ui/re.js:3 in (module level)"])
        self.assertIn("  src/ui/re.js:2 call (line not read exactly)", lines)

    def test_re_exports_stop_at_five_levels_whatever_the_file_names(self):
        for prefix, order in (("l", range(1, 9)), ("z", range(8, 0, -1))):
            # `l`: names sort in chain order; `z`: the deepest level sorts first
            names = ["%s%d" % (prefix, k) for k in order]
            self.write("chain/%s.ts" % names[0], "export * from '../src/lib/price';\n")
            for up, down in zip(names, names[1:]):
                self.write("chain/%s.ts" % down, "export * from './%s';\n" % up)
            for level in (5, 6):
                self.write("chain/use_%s%d.ts" % (prefix, level),
                           "import { twice } from './%s';\ntwice(%d);\n"
                           % (names[level - 1], level))
        self.git("add", "-A")
        callers = self.bound(self.calls("twice"))
        for prefix in "lz":
            self.assertIn("  chain/use_%s5.ts:2 in (module level)" % prefix, callers)
            self.assertFalse(any("use_%s6" % prefix in x for x in callers), callers)

    def test_a_namespace_behind_another_object_is_no_caller(self):
        self.write("src/ui/deep.ts", "import * as ns from '../lib/price';\n\n"
                                     "export function two() {\n"
                                     "  return obj.ns.formatPrice(3) + this.ns.formatPrice(4);\n"
                                     "}\n")
        self.git("add", "-A")
        lines = self.calls("lib.price.formatPrice")
        self.assertFalse(any("deep.ts" in x for x in self.bound(lines)), lines)
        self.assertIn("  src/ui/deep.ts:4 member call", lines)

    def test_parameter_lists_holding_parentheses_shadow(self):
        self.write("src/ui/s2.ts", "import { twice } from '../lib/price';\n"
                                   "function d(a = b(), twice) { return twice(2); }\n")
        self.write("src/ui/s5.ts", "import { twice } from '../lib/price';\n"
                                   "function q(n: (x: number) => void, twice: any) {\n"
                                   "  return twice(5);\n}\n"
                                   "const r = (a = b(), twice) => twice(6);\n")
        self.git("add", "-A")
        lines = self.calls("twice")
        self.assertFalse(any(x.startswith(("  src/ui/s2.ts", "  src/ui/s5.ts")) and " in " in x
                             for x in lines), lines)
        for line in ("  src/ui/s2.ts:2 call (shadowed)", "  src/ui/s5.ts:3 call (shadowed)",
                     "  src/ui/s5.ts:5 call (shadowed)"):
            self.assertIn(line, lines)

    def test_a_declared_member_or_signature_is_no_caller(self):
        self.write("src/ui/decl.ts", "import { twice, twice as tw } from '../lib/price';\n"
                   "export class Box {\n  twice() {\n    return 1;\n  }\n"  # 2-5
                   "  static twice(n: number): number;\n"  # 6: overload signature
                   "  async twice(n) { return n; }\n  get twice() { return 1; }\n"  # 7-8
                   "  set twice(v) { }\n  *twice() { yield 1; }\n"  # 9-10
                   "  @dec() twice() { }\n  abstract twice(n: number): void;\n}\n"  # 11-13
                   "export interface Renderer {\n  twice(node: number): number;\n"  # 14-15
                   "  twice(node: string);\n}\n"  # 16-17
                   "export const helpers = {\n  twice(x) { return x; },\n"  # 18-19
                   "  tw(y) {\n    return y;\n  },\n};\n"  # 20-23: an alias
                   "type T = { twice(x: number): number };\n"  # 24
                   "const inline = { twice(x) { return x; } };\n"  # 25
                   "export class Pane extends Base<number> {\n  @dec()\n"  # 26-27
                   "  twice<U>(x: U): U { return x; }\n}\n")  # 28-29
        self.write("src/ui/decl2.ts", "import { twice } from '../lib/price';\n"
                   "declare function twice(n: number): number;\n"
                   "function twice(a: string): string;\n"
                   "const g = function twice(n) { return n; };\n")
        self.git("add", "-A")
        lines = self.calls("twice")
        self.assertFalse(any(x.startswith(("  src/ui/decl.ts", "  src/ui/decl2.ts"))
                             and " in " in x for x in lines), lines)
        for n in (3, 6, 7, 8, 9, 10, 11, 12, 15, 19, 20, 24, 25, 28):
            self.assertIn("  src/ui/decl.ts:%d other definition" % n, lines)
        self.assertIn("  src/ui/decl.ts:16 call (shadowed or redeclared)", lines)  # no type
        for n in (2, 3, 4):
            self.assertIn("  src/ui/decl2.ts:%d other definition" % n, lines)

    def test_calls_in_every_call_position_stay_callers(self):
        self.write("src/ui/call.ts", "import { twice } from '../lib/price';\n"
                   "export function run(x?: (n: number) => number) {\n"
                   "  twice(1);\n  twice?.(2);\n  if (x) twice(3);\n"  # 3-5
                   "  const a = [...twice(4)];\n  const b = cond ? twice(5) : 0;\n"  # 6-7
                   "  const o = {\n    a: twice(6),\n  };\n"  # 8-10
                   "  return twice<number>(7);\n}\n"  # 11-12: type arguments
                   "export class K {\n  @twice() m() {}\n  run(): void {\n"  # 13-15
                   "    twice(8);\n  }\n  field = () => twice(9);\n}\n"  # 16-19
                   "export default twice(10);\nconst v = await twice(\n  11,\n);\n")  # 20-23
        self.write("src/ui/call.js", "import { twice } from '../lib/price';\n"
                   "const w = twice<number>(1);\n")  # JavaScript: a comparison, not a call
        self.git("add", "-A")
        callers = [x.split(" in ")[0] for x in self.bound(self.calls("twice"))
                   if x.startswith("  src/ui/call.")]
        self.assertEqual(callers, ["  src/ui/call.ts:%d" % n
                                   for n in (3, 4, 5, 6, 7, 9, 11, 14, 16, 18, 20, 21)])

    def test_a_name_used_otherwise_in_the_file_makes_its_calls_possible(self):
        imp = "import { twice } from '../lib/price';\n"
        self.write("src/ui/r1.js", imp + "export function p() {\n  let a = 1, twice = () => 0;\n"
                   "  return twice(2);\n}\n")  # a second declarator
        self.write("src/ui/r2.js", imp + "export function p(xs) {\n"
                   "  for (const { twice } of xs) twice(1);\n}\n")  # destructured before `of`
        self.write("src/ui/r3.js", imp + "class K { run(twice) { return twice(1); } }\n"
                   "const o = { go(twice) { return twice(2); } };\n")  # method parameters
        self.write("src/ui/r4.ts", imp + "export class Q {\n  run<T>(\n    twice: T,\n  ) {\n"
                   "    return twice(3);\n  }\n}\n")  # over several lines
        self.write("src/ui/r5.jsx", imp + "export const Doc = () => (\n  <div>\n"
                   "    <code>twice(x)</code>\n    Use twice() for this.\n  </div>\n);\n")
        self.write("src/ui/r6.jsx", imp + "export const C = () => <p>twice()</p>;\n")
        self.write("src/ui/r7.js", imp + "export const p = <p>\n  twice()\n</p>;\n")
        self.write("src/ui/r8.ts", imp + "const g = twice;\nexport const h = twice(1);\n")
        self.git("add", "-A")
        lines = self.calls("twice")
        callers = self.bound(lines)
        for n in range(1, 8):
            self.assertFalse(any(x.startswith("  src/ui/r%d." % n) for x in callers), lines)
        for line in ("  src/ui/r1.js:4 call (shadowed or redeclared)",
                     "  src/ui/r2.js:3 call (shadowed or redeclared)",
                     "  src/ui/r3.js:2 call (shadowed or redeclared)",
                     "  src/ui/r4.ts:6 call (shadowed or redeclared)"):
            self.assertIn(line, lines)
        for jsx in ("r5.jsx:4", "r5.jsx:5", "r6.jsx:2", "r7.js:3"):  # JSX text, never a caller
            self.assertTrue(any(x.startswith("  src/ui/%s call (" % jsx) for x in lines), jsx)
        self.assertIn("  src/ui/r8.ts:3 in h", callers)  # a value read stays understood

    def test_a_rebinding_by_require_or_dynamic_import_is_never_a_caller(self):
        imp = "import { formatPrice } from '../lib/price';\n"
        self.write("src/ui/dyn.js", imp + "export async function z() {\n"
                   "  const { formatPrice } = await import('../../other/price');\n"
                   "  return formatPrice(1);\n}\n")
        self.write("src/ui/rq.js", imp + "export function y() {\n"
                   "  const { formatPrice } = require('../../other/price');\n"
                   "  return formatPrice(2);\n}\n")
        self.write("src/ui/rq2.js", "const P = require('../lib/price');\n"
                   "export function x() {\n  const P = require('../../other/price');\n"
                   "  return P.formatPrice(3);\n}\n")
        self.git("add", "-A")
        lines = self.calls("lib.price.formatPrice")
        self.bound(lines)  # no confident caller; the calls stay under possible
        for at in ("src/ui/dyn.js:4 ", "src/ui/rq.js:4 ", "src/ui/rq2.js:4 "):
            self.assertTrue(any(x.startswith("  " + at) for x in self.section(
                lines, "possible:")), at)

    def test_jsx_text_is_never_a_caller(self):
        self.write("src/ui/jsx.tsx", "import { formatPrice } from '../lib/price';\n"
                   "export function View() {\n  return (\n    <p>\n      Some text here\n"
                   "      formatPrice()\n      formatPrice(),\n    </p>\n  );\n}\n")
        self.git("add", "-A")
        lines = self.calls("lib.price.formatPrice")
        self.bound(lines)
        for n in (6, 7):
            self.assertTrue(any(x.startswith("  src/ui/jsx.tsx:%d " % n) for x in lines), n)

    def test_a_consumer_holding_only_an_alias_of_a_re_export(self):
        self.write("src/g.ts", "import { fp } from './lib/index';\n"
                               "function g1() { return fp(5); }\n")
        self.write("src/h.ts", "import * as B from './lib/index';\n"
                               "function h1() { return B.fp(6); }\n")
        self.write("src/ui/multi.ts", "import { formatPrice as\n  fp2,\n} from '../lib/price';\n"
                                      "fp2(1);\n")
        self.git("add", "-A")
        bound = self.bound(self.calls("lib.price.formatPrice"))
        for line in ("  src/g.ts:2 in g1", "  src/h.ts:2 in h1",
                     "  src/ui/multi.ts:4 in (module level)"):
            self.assertIn(line, bound)

    def test_explore_lists_the_callers(self):
        code, out = run("explore", "lib.price.formatPrice", "--root", self.root)
        self.assertEqual(code, 0)
        out = out.splitlines()
        start = out.index(codemap.JS_CALLERS)
        self.assertTrue(out[start + 1].startswith("possible: "), out)
        self.assertTrue(out[start + 1].endswith("(calls lib.price.formatPrice lists them); "
                                                "bound by import:"), out)
        self.assertEqual(out[start + 2], "  src/lib/price.ts:7 call (bound by import) in twice")
        self.assertNotIn("callers:", out)
        self.assertFalse(any("not resolved for TypeScript" in x for x in out), out)


if __name__ == "__main__":
    unittest.main()
