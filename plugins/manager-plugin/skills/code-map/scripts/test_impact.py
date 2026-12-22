"""Tests for codemap.py `impact` and `query --budget`.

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
from test_codemap import run  # noqa: E402

# A chain a -> b -> c (a imports b, b imports c), another importer of c, a test of c, a file whose
# name only contains "core", and a vault.
FILES = {
    "pkg/c.py": "def core():\n    return 1\n\n\nclass Store:\n    pass\n",
    "pkg/b.py": "from pkg import c\n\n\ndef middle():\n    return c.core()\n",
    "pkg/a.py": "from pkg import b\n\n\ndef top():\n    return b.middle()\n",
    "pkg/core_utils.py": "def core_helper():\n    return 2\n",
    "pkg/score.py": "from pkg import c\n\n\ndef score():\n    return c.Store()\n",
    "tests/test_c.py": "from pkg.c import core\n\n\ndef test_core():\n    assert core() == 1\n",
    "docs/vault/index.md": "# Index\n\nThe core lives in `pkg/c.py`.\n",
    "docs/vault/core.md": "# Core notes\n\nSee [[index]].\n",
}

# `query` output at plugin 0.9.10, before `--budget` existed: without it, nothing may change.
GOLDEN = {
    "core": """defined:
  pkg/c.py:1 core
  pkg/core_utils.py:1 core_helper
  pkg/score.py:4 score
  tests/test_c.py:4 test_core
paths:
  pkg/core_utils.py (imported by 0 local files)
  pkg/score.py (imported by 0 local files)
vault pages:
  docs/vault/core.md — Core notes (5 words, linked from 0)
""",
    "c.py": """defined: none
paths:
  pkg/c.py (imported by 3 local files)
    <- pkg/b.py
    <- pkg/score.py
    <- tests/test_c.py
    mentioned in docs/vault/index.md:3
  tests/test_c.py (imported by 0 local files)
vault pages: none
""",
    "zzz": "defined: none\npaths: none\nvault pages: none\n",
}


class ImpactTest(unittest.TestCase):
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
                              + list(args), capture_output=True, check=True).stdout.decode().strip()

    def refused(self, *args):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            run(*args, "--root", self.root)
        self.assertEqual(stop.exception.code, 2, args)

    def impact(self, *args):
        code, out = run("impact", *args, "--root", self.root)
        self.assertEqual(code, 0)
        return out.splitlines()

    def test_impact_lists_the_chain_and_the_test(self):
        lines = self.impact("pkg/c.py")
        self.assertIn("import-based", lines[0])
        self.assertIn("name-based, may include false matches", lines[0])
        self.assertEqual(lines[1:], [
            "pkg/c.py",
            "  imported by: pkg/b.py, pkg/score.py",
            "  depth 2: pkg/a.py",
            "  tests: tests/test_c.py",
            "  referenced: core: pkg/b.py, tests/test_c.py",
            "  referenced: Store: pkg/score.py",
        ])

    def test_depth_limits_the_dependents(self):
        lines = self.impact("pkg/c.py", "--depth", "1")
        self.assertIn("  imported by: pkg/b.py, pkg/score.py", lines)
        self.assertFalse(any("pkg/a.py" in line for line in lines), lines)
        self.refused("impact", "pkg/c.py", "--depth", "0")

    def test_each_dependent_once_and_other_files_named(self):
        self.write("pkg/a.py", "from pkg import b, c\n\n\ndef top():\n    return b.middle()\n")
        self.git("add", "-A")
        lines = self.impact("./pkg/c.py", "README.md")
        self.assertIn("  imported by: pkg/a.py, pkg/b.py, pkg/score.py", lines)
        self.assertFalse(any(line.startswith("  depth") for line in lines), lines)
        self.assertEqual(lines[-1], "not a source file in the map (other type, skipped or "
                                    "deleted): README.md")

    def test_base_takes_the_changed_files(self):
        self.git("commit", "-q", "-m", "fixture")
        base = self.git("rev-parse", "HEAD")
        self.write("pkg/c.py", FILES["pkg/c.py"] + "\n\ndef extra():\n    pass\n")
        lines = self.impact("--base", base)
        self.assertTrue(lines[0].startswith("impact: 1 source file "), lines[0])
        self.assertEqual(lines[1:4], ["pkg/c.py", "  imported by: pkg/b.py, pkg/score.py",
                                      "  depth 2: pkg/a.py"])
        self.refused("impact")  # no paths, no --base

    def test_base_with_no_changes_says_so(self):
        self.git("commit", "-q", "-m", "fixture")
        base = self.git("rev-parse", "HEAD")
        self.assertEqual(run("impact", "--base", base, "--root", self.root),
                         (0, "no files changed since %s\n" % base))

    def test_absolute_path_inside_the_root(self):
        absolute = os.path.join(os.path.abspath(self.root), "pkg", "c.py")
        self.assertEqual(self.impact(absolute), self.impact("pkg/c.py"))
        self.assertEqual(self.impact(absolute)[1], "pkg/c.py")

    def test_tests_by_name_need_an_affix_and_the_same_language(self):
        self.write("pkg/__init__.py", "")
        self.write("tests/sub/__init__.py", "")  # a test folder's __init__ is no test of pkg's
        self.write("tests/test_score.py", "def test_it():\n    pass\n")
        self.write("tests/test_score.js", "export function check() {}\n")
        self.git("add", "-A")
        self.assertNotIn("tests by name", "\n".join(self.impact("pkg/__init__.py")[1:]))
        self.assertIn("  tests by name: tests/test_score.py", self.impact("pkg/score.py"))

    def test_budget_keeps_the_50_item_cap(self):
        self.write("pkg/many.py", "".join("def many_%02d():\n    pass\n" % n for n in range(60)))
        self.git("add", "-A")
        plain = run("query", "many_", "--root", self.root)[1]
        self.assertIn("  (10 more)\n", plain)
        out = run("query", "many_", "--budget", "100000", "--root", self.root)[1].splitlines()
        self.assertEqual(len([line for line in out if " many_" in line]), 50)
        self.assertEqual(out[-1], "\u2026 10 more (narrow the term)")  # no budget shows them
        out = run("query", "many_", "--budget", "100", "--root", self.root)[1]
        self.assertLessEqual(len(out), 100 * 4)
        shown = out.count(" many_")
        self.assertTrue(0 < shown < 50, out)
        self.assertTrue(out.endswith("\n\u2026 %d more (raise --budget for %d, narrow the term "
                                     "for 10)\n" % (60 - shown, 50 - shown)), out)

    def test_the_cap_line_counts_towards_the_budget(self):
        """At every budget around the full size the output fits and its counts add up."""
        self.write("pkg/many.py", "".join("def many_%02d():\n    pass\n" % n for n in range(60)))
        self.git("add", "-A")
        full = len(run("query", "many_", "--budget", "100000", "--root", self.root)[1])
        cuts = set()
        for budget in range(full // 4 - 12, full // 4 + 16):
            out = run("query", "many_", "--budget", str(budget), "--root", self.root)[1]
            self.assertLessEqual(len(out), budget * 4)
            cut = 50 - out.count(" many_")
            self.assertIn("\u2026 %d more (%s)\n" % (
                cut + 10, "raise --budget for %d, narrow the term for 10" % cut if cut
                else "narrow the term"), out)
            cuts.add(cut)
        self.assertIn(0, cuts)
        self.assertGreater(max(cuts), 1)

    def both(self, term, budget="100000"):
        return [run("query", term, *extra, "--root", self.root)[1]
                for extra in ((), ("--budget", budget))]

    def test_a_cut_list_of_a_path_says_so(self):
        """Importers, possible importers and mentions: 20 whole, 21 with a `(+1 more ...)`."""
        self.write("pkg/hub.py", "X = 1\n")
        self.write("odd/deep/far.h", "int far();\n")
        for n in range(20):
            self.write("use/u%02d.py" % n, "from pkg import hub\n")
            self.write("cpp/c%02d.cpp" % n, "#include <deep/far.h>\n")
        self.write("docs/vault/hub.md", "# H\n\n" + "`pkg/hub.py`\n" * 20)
        self.git("add", "-A")
        for term in ("pkg/hub.py", "far.h"):
            for out in self.both(term):
                self.assertEqual(max(out.count("    <- "), out.count("possibly imported")), 20)
                self.assertNotIn("more", out)
        self.write("use/u20.py", "from pkg import hub\n")
        self.write("cpp/c20.cpp", "#include <deep/far.h>\n")
        self.write("docs/vault/hub.md", "# H\n\n" + "`pkg/hub.py`\n" * 21)
        self.git("add", "-A")
        for out in self.both("pkg/hub.py"):
            self.assertIn("    <- use/u19.py\n    (+1 more importers)\n    mentioned in ", out)
            self.assertIn("    mentioned in docs/vault/hub.md:22\n    (+1 more mentions)\n", out)
            self.assertEqual(out.count("more"), 2)
        for out in self.both("far.h"):
            self.assertIn("possibly imported by cpp/c19.cpp (not followed: an unresolved "
                          "`#include` ends this path)\n    (+1 more possible importers)\n", out)
            self.assertEqual(out.count("more"), 1)

    NOT_READ = ("not read: %s (missing, too large, symlink or not text); grep for the term\n")

    def test_query_counts_the_source_files_it_could_not_read(self):
        self.write("big.bin", "x\0")
        self.write("vendor/v.py", "x = '\0'\n")
        self.git("add", "-A")
        for out in self.both("zzz"):  # no source file, a vendored one: not counted
            self.assertEqual(out, GOLDEN["zzz"])
        self.write("pkg/zero.py", "def zzz():\n    return '\0'\n")
        self.git("add", "-A")
        for out in self.both("zzz"):
            self.assertEqual(out, GOLDEN["zzz"] + self.NOT_READ % "1 source file")
        self.write("pkg/big.py", "def zzz():\n    pass\n" + "#" * 512 * 1024)
        self.write("pkg/gone.py", "def zzz():\n    pass\n")
        self.git("add", "-A")
        os.remove(os.path.join(self.root, "pkg", "gone.py"))
        for out in self.both("zzz"):
            self.assertEqual(out, GOLDEN["zzz"] + self.NOT_READ % "3 source files")
        plain, cut = self.both("core", "80")
        self.assertEqual(plain, GOLDEN["core"] + self.NOT_READ % "3 source files")
        self.assertTrue(cut.endswith(" more (raise --budget)\n" + self.NOT_READ
                                     % "3 source files"), cut)
        self.assertLessEqual(len(cut), 80 * 4)

    def test_a_submodule_named_like_a_source_file_is_not_counted(self):
        os.makedirs(os.path.join(self.root, "libs", "three.js"))
        self.git("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",libs/three.js")
        self.assertIn("libs/three.js", self.git("ls-files"))
        for out in self.both("zzz"):
            self.assertEqual(out, GOLDEN["zzz"])
        for name in ("core", "zzz"):
            self.assertNotIn("not read", run("explore", name, "--root", self.root)[1])

    def test_query_counts_a_symlink_outside_git(self):
        """In git a link (mode 120000) is no scanned file; without git the walk lists it."""
        with portability.temp_dir() as root:
            with open(os.path.join(root, "real.py"), "w", encoding="utf-8") as fh:
                fh.write("def real():\n    pass\n")
            portability.symlink(self, "real.py", os.path.join(root, "link.py"))
            out = run("query", "real", "--root", root)[1]
            self.assertTrue(out.endswith("\n" + self.NOT_READ % "1 source file"), out)

    def test_query_without_budget_is_unchanged(self):
        for term, expected in GOLDEN.items():
            code, out = run("query", term, "--root", self.root)
            self.assertEqual((code, out), (0, expected), term)

    def test_budget_cut_keeps_the_exact_match(self):
        code, out = run("query", "core", "--budget", "1", "--root", self.root)
        self.assertEqual(code, 0)
        self.assertEqual(out, "defined:\n  pkg/c.py:1 core\n… 6 more (raise --budget)\n")
        out = run("query", "core", "--budget", "40", "--root", self.root)[1]
        self.assertLessEqual(len(out), 40 * 4)
        self.assertIn("docs/vault/core.md", out)  # an exact page name ranks next
        self.assertTrue(out.endswith(" more (raise --budget)\n"), out)

    def test_budget_ranks_by_importers_and_ends_without_a_cut(self):
        out = run("query", "py", "--budget", "1000", "--root", self.root)[1]
        lines = out.splitlines()
        self.assertEqual(lines[lines.index("paths:") + 1], "  pkg/c.py (imported by 3 local files)")
        self.assertNotIn("raise --budget", out)
        self.assertEqual(run("query", "zzz", "--budget", "5", "--root", self.root)[1],
                         GOLDEN["zzz"])
        for bad in (["query", "core", "--budget", "0"], ["impact", "pkg/c.py", "--budget", "9"]):
            self.refused(*bad)


if __name__ == "__main__":
    unittest.main()
