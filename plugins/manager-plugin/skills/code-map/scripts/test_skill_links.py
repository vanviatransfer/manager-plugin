"""Tests for codemap.py `skills`, the `skills:` line of `changed` and `rules-hint --check`.

python3 -m unittest discover -s <this folder>
"""
import builtins
import contextlib
import functools
import inspect
import io
import os
import posixpath
import random
import re
import shutil
import subprocess
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "self-training-skills", "scripts"))
import portability  # noqa: E402  (in the plugin folder)
import codemap  # noqa: E402
import skilltrain  # noqa: E402
from test_codemap import GIT_ENV, run  # noqa: E402

DEPLOY = """---
name: deploy
description: x
---

# Deploy

Run `${CLAUDE_SKILL_DIR}/scripts/go.sh`, then `release`.

## Rollback

See `src/app.py:12` and [the notes](references/notes.md#top).

```
# not a heading: src/fenced.py
python tools/undo.py --now
see docs/guide.md
```
"""
FILES = {
    ".claude/skills/deploy/SKILL.md": DEPLOY,
    ".claude/skills/deploy/scripts/go.sh": "echo\n",
    ".claude/skills/deploy/references/notes.md": "Intro `src/lib.py`.\n",
    ".claude/skills/release/SKILL.md": "# Release\n\nUse `lib.py`.\n",
    "src/app.py": "A = 1\n",
    "src/lib.py": "B = 1\n",
    "src/fenced.py": "C = 1\n",
    "tools/undo.py": "D = 1\n",
    "docs/guide.md": "# Guide\n",
}

# (reference, its target or None, how), cited from k/r<n>/SKILL.md as a code span and as a link.
# Tracked: run, a/b.py, docs/x.md, C, https; `mod`: a submodule; deleted in the diff: gone, old.py,
# lib/old2.py; `later` and `later.py`: named by the TERM only.
REFERENCE_CASES = (
    ("run", "run", "exact"), ("./run", "run", "exact"), ("run/", None, None),
    ("a/b.py", "a/b.py", "exact"), ("./a/b.py", "a/b.py", "exact"), ("a/b.py/", None, None),
    ("b.py", "a/b.py", "by name"), ("b.py/", None, None), ("../run", None, None),
    ("../../run", "run", "exact"), ("a/../run", "run", "exact"), ("../../../run", None, None),
    ("${CLAUDE_SKILL_DIR}/../../run", "run", "exact"), ("${CLAUDE_SKILL_DIR}/", None, None),
    ("run#a", "run", "exact"), ("a/b.py#a", "a/b.py", "exact"), ("#a", None, None),
    ("run:12", "run", "exact"), ("a/b.py:12", "a/b.py", "exact"), ("b.py:12", "a/b.py", "by name"),
    ("run:x", None, None), (".", None, None), ("./", None, None), ("..", None, None),
    ("../", None, None), ("/run", None, None), ("<root>/run", None, None),
    ("https://e.org/run", None, None), ("https://e.org/a/b.py", None, None),
    ("C:/run", None, None), ("C:\\run", None, None), ("a\\b.py", None, None),
    ("docs", None, None), ("./docs", None, None), ("docs/", None, None), ("docs#a", None, None),
    ("docs:12", None, None), ("../../docs", None, None), ("mod", None, None), ("mod/", None, None),
    ("<self>", None, None), ("./<self>", None, None), ("../<self>", None, None),
    ("k/<self>", None, None), ("other", None, None), ("other/", None, None),
    ("./other", None, None), ("../other", None, None), ("k/other/", None, None),
    ("../other/SKILL.md", "k/other/SKILL.md", "exact"),
    ("gone", "gone", "exact"), ("./gone", "gone", "exact"), ("gone/", None, None),
    ("old.py", "old.py", "exact"), ("../../old.py:3", "old.py", "exact"),
    ("old2.py#a", "lib/old2.py", "by name"), ("later", "later", "exact"),
    ("./later.py", "later.py", "exact"), ("later.py/", None, None),
    ("nope", None, None), ("nope/x.py", None, None), ("x.py", None, None))

# text, [(title, first, last)]: the same cases for both scripts' `md_sections`.
SECTION_CASES = (
    ("# A\ntext\n## B\nmore\n", [("A", 1, 2), ("B", 3, 4)]),
    ("intro\n# A\n", [("(top)", 1, 1), ("A", 2, 2)]),
    ("\n\n# A\nx", [("A", 3, 4)]),
    ("no heading\nat all\n", [("(top)", 1, 2)]),
    ("", []),
    ("---\nname: x\n# a comment\n---\n# A\n", [("(top)", 1, 4), ("A", 5, 5)]),
    ("# A\n```\n# not one\n```\n## B\n", [("A", 1, 4), ("B", 5, 5)]),
    ("# A\n~~~~\n~~~\n# no\n~~~~\n# B\n", [("A", 1, 5), ("B", 6, 6)]),
    ("# A\n```\n# never closed\n", [("A", 1, 3)]),
    ("# A\r\ntext\r\n## B ##\r\n", [("A", 1, 2), ("B", 3, 3)]),
    ("#no space\n####### seven\n    # indented code\n   ### C#\n",
     [("(top)", 1, 3), ("C#", 4, 4)]),
    ("#\nx\n", [("", 1, 2)]),
)


class Repo(unittest.TestCase):
    """An empty temporary git repository; each test adds its files."""

    def setUp(self):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(tmp.name, "repo")
        os.makedirs(self.root)
        self.git("init", "-q")

    def git(self, *args):
        p = subprocess.run(["git", "-C", self.root] + list(args), capture_output=True, env=GIT_ENV)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.decode("utf-8").strip()

    def add(self, files):
        for rel, text in files.items():
            path = os.path.join(self.root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(text.encode("utf-8"))
        self.git("add", "-A")

    def commit(self, files=()):
        self.add(dict(files))
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def skills(self, *term):
        code, out = run("skills", *(term + ("--root", self.root)))
        self.assertEqual(code, 0, out)
        return out.splitlines()

    def uses(self, body, *others):
        """The `uses:` lines (without the word) of a skill `s` whose SKILL.md is `body`."""
        files = {"s/SKILL.md": body}
        files.update({path: "x\n" for path in others})
        self.add(files)
        return [line[6:] for line in self.skills("s") if line.startswith("uses: ")]


class SkillsTest(Repo):
    def test_list(self):
        self.assertEqual(self.skills(), ["no skills"], "no map, vault or skill")
        self.add(FILES)
        self.assertEqual(self.skills(), [
            "deploy (.claude/skills/deploy): 6 files; names: release",
            "release (.claude/skills/release): 1 file; named by: deploy"])
        self.assertFalse(os.path.exists(os.path.join(self.root, ".codemap.json")))
        self.assertEqual(self.git("status", "--porcelain").count("??"), 0, "nothing written")

    def test_one_skill(self):
        self.add(FILES)
        at, back = DEPLOY.index("# Deploy"), DEPLOY.index("## Rollback")
        self.assertEqual(self.skills("deploy"), [
            "names: release",
            "uses: .claude/skills/deploy/references/notes.md (SKILL.md:12)",
            "uses: .claude/skills/deploy/scripts/go.sh (SKILL.md:8)",
            "uses: src/app.py (SKILL.md:12)",
            "uses: src/fenced.py (SKILL.md:15)",
            "uses: src/lib.py (references/notes.md:1)",
            "uses: tools/undo.py (SKILL.md:16)",
            "SKILL.md:1-5 (top) (%d chars)" % (at - 1),  # without the last line's newline
            "SKILL.md:6-9 Deploy (%d chars)" % (back - at - 1),
            "SKILL.md:10-18 Rollback (%d chars)" % (len(DEPLOY) - back - 1),
            "references/notes.md:1-1 (top) (19 chars)"],
            "in a fence only words with a source extension count")

    def test_a_path(self):
        self.add(FILES)
        self.assertEqual(self.skills("src/lib.py"), [
            'deploy references/notes.md:1-1 "(top)" (line 1, exact)',
            'release SKILL.md:1-3 "Release" (line 3, by name)'])
        self.assertEqual(self.skills("src\\lib.py"), self.skills("src/lib.py"))
        self.assertEqual(self.skills(os.path.join(self.root, "src", "lib.py")),
                         self.skills("src/lib.py"))
        self.assertEqual(self.skills("docs/guide.md"), ["no skill names docs/guide.md"])

    def test_a_deleted_path_and_ranges_after_an_edit(self):
        self.add(FILES)
        os.remove(os.path.join(self.root, "src", "app.py"))
        self.git("add", "-A")
        self.assertEqual(self.skills("src/app.py"),
                         ['deploy SKILL.md:10-18 "Rollback" (line 12, exact)'])
        self.assertFalse([ln for ln in self.skills("deploy") if "app.py" in ln], "never broken")
        self.add({".claude/skills/deploy/SKILL.md": DEPLOY.replace("# Deploy", "one\ntwo\n# Deploy"
                                                                   )})
        self.assertEqual(self.skills("src/app.py"),
                         ['deploy SKILL.md:12-20 "Rollback" (line 14, exact)'])

    def test_crlf(self):
        self.add(FILES)
        self.add({".claude/skills/deploy/SKILL.md": DEPLOY.replace("\n", "\r\n")})
        self.assertEqual(self.skills("src/app.py"),
                         ['deploy SKILL.md:10-18 "Rollback" (line 12, exact)'])
        self.assertIn("uses: tools/undo.py (SKILL.md:16)", self.skills("deploy"))

    def test_resolution_order(self):
        body = "Read `a.txt`.\n"
        self.add({"s/SKILL.md": "x\n", "s/references/r.md": body})
        for path, how in (("deep/a.txt", ", by name"), ("a.txt", ""), ("s/references/a.txt", ""),
                          ("s/a.txt", "")):  # each one added wins over the ones before
            self.add({path: "x\n"})
            self.assertIn("uses: %s (references/r.md:1%s)" % (path, how), self.skills("s"))
            self.assertEqual(sum(ln.startswith("uses:") for ln in self.skills("s")), 1)

    def test_a_name_without_an_extension_is_matched_exactly_only(self):
        self.assertEqual(self.uses("`Makefile`\n", "x/Makefile"), [], "a bare word: no `by name`")
        self.assertEqual(self.skills(), ["s (s)"], "nor ambiguous")
        self.assertEqual(self.uses("`./Makefile`\n"), [])
        self.assertEqual(self.uses("`x/Makefile`\n"), ["x/Makefile (SKILL.md:1)"])
        self.add({"s/SKILL.md": "x\n", "s/references/r.md": "`Makefile`\n"})
        for path in ("Makefile", "s/references/Makefile", "s/Makefile"):  # each wins over the last
            self.add({path: "x\n"})
            self.assertEqual(self.skills(path), ['s references/r.md:1-1 "(top)" (line 1, exact)'])
        for ref in ("`./run`", "`run`", "[x](../run)", "`run:3`", "`${CLAUDE_SKILL_DIR}/../run`"):
            self.assertIn("run (SKILL.md:1)", self.uses(ref + "\n", "run"), ref)
        for body in ("`make run`\n", "```\nrun\n```\n"):  # a command, a fence: script names only
            self.assertFalse([ln for ln in self.uses(body, "run") if ln.startswith("run")], body)

    def test_a_skill_name_that_is_also_a_file(self):
        self.add({"s/SKILL.md": "`t`\n", "t/SKILL.md": "x\n", "s/t": "x\n"})
        self.assertEqual(self.skills("s")[:2], ["names: t", "uses: s/t (SKILL.md:1)"])

    def test_by_name_needs_one_match_on_a_path_border_and_case(self):
        self.assertEqual(self.uses("`lib/a.py` `b.py` `C.py`\n", "x/lib/a.py", "x/c.py",
                                   "y/sublib/a.py", "x/sub_b.py"), ["x/lib/a.py (SKILL.md:1, by name)"])

    def test_ambiguous(self):
        self.assertEqual(self.uses("`a.py` and `a.py`, `none.py`\n", "x/a.py", "y/a.py"), [])
        self.assertEqual(self.skills(), ["s (s): 1 ambiguous"])

    def test_common_names_never_by_name(self):
        for name in ("SKILL.md", "CLAUDE.md", "AGENTS.md", "README.md", "index.md", "plugin.json",
                     "marketplace.json", "package.json"):
            self.add({"t/SKILL.md": "x\n", "t/references/r.md": "`%s`\n" % name,
                      "far/%s" % name: "x\n"})
            self.assertFalse([ln for ln in self.skills("t") if "far/" in ln], name)
        self.assertEqual(self.uses("`far/README.md`\n"), ["far/README.md (SKILL.md:1)"])

    def test_reference_forms(self):
        for ref in ("`./a.py`", "`a.py:3`", "`${CLAUDE_SKILL_DIR}/../a.py`", "[x](../a.py#part)",
                    "`python a.py --x`", "`python\na.py`", "`\"a.py\"`"):
            line = 2 if "\n" in ref else 1
            self.assertEqual(self.uses(ref + "\n", "a.py"), ["a.py (SKILL.md:%d)" % line], ref)
        for ref in ("a.py", "`<dir>/a.py`", "`sub`", "`sub/`", "[x](https://e.org/a.py)",
                    "`cat b.txt`", "`path/to/d.py`"):  # plain text, placeholders, folder, URL
            self.assertEqual(self.uses(ref + "\n", "a.py", "sub/c.py", "b.txt",
                                       "path/to/d.py"), [], ref)

    def test_a_link_inside_a_code_span_is_not_a_link(self):
        self.assertEqual(self.uses("`see [x](../a.txt)`\n", "a.txt"), [])

    def test_a_file_naming_itself_is_no_link(self):
        self.assertEqual(self.uses("`s/SKILL.md`\n"), [])

    def test_files_not_read(self):
        table = "| date | context | outcome | tags | note |\n|---|---|---|---|---|\n`a.py`\n"
        for path, body in (("s/lessons.md", "`a.py`\n"), ("s/records.md", "`a.py`\n"),
                           ("s/log.md", table), ("s/secrets.md", "`a.py`\n"),
                           ("s/notes.txt", "`a.py`\n"), ("s/bad.md", "`a.py`\0\n"),
                           (".claude/skills-archive/old/SKILL.md", "`a.py`\n")):
            self.add({"a.py": "x\n", "s/SKILL.md": "x\n", path: body})
            self.assertEqual(self.skills("a.py"), ["no skill names a.py"], path)
        self.assertEqual(self.skills(), ["s (s)"], "an archived skill is none")
        self.add({"s/ok.md": "`a.py`\n"})
        self.assertEqual(self.skills("a.py"), ['s ok.md:1-1 "(top)" (line 1, exact)'])
        with open(os.path.join(self.root, "s", "new.md"), "w") as fh:
            fh.write("`a.py`\n")
        self.assertEqual(len(self.skills("a.py")), 1, "untracked: not read")

    def test_a_skill_in_a_folder_with_a_skipped_name(self):
        """1.0.39: directly under `skills`, in git and outside it; the map skips it as before."""
        self.add({".claude/skills/coverage/SKILL.md": "# Cov\n\n`src/a.py`\n",
                  ".claude/skills/coverage/references/r.md": "# Ref\n\n`src/b.py`\n",
                  ".claude/skills/coverage/dist/no.md": "`src/no.py`\n",
                  ".claude/skills/coverage/go.py": "def cov_go():\n    pass\n",
                  ".claude/skills/other/SKILL.md": "`coverage`, `../coverage/references/r.md`\n",
                  "x/skills/dist/SKILL.md": "x\n", "skills/vendor/SKILL.md": "x\n",
                  "src/a.py": "x = 1\n", "src/b.py": "x = 1\n", "src/no.py": "x = 1\n"})
        for where in ("git", "no git"):
            if where == "no git":
                shutil.rmtree(os.path.join(self.root, ".git"), onerror=self.writable)
            self.assertEqual(self.skills(), [
                "coverage (.claude/skills/coverage): 2 files; named by: other",
                "dist (x/skills/dist)",
                "other (.claude/skills/other): 1 file; names: coverage",
                "vendor (skills/vendor)"], where)
            self.assertEqual(self.skills("coverage"), [
                "named by: other", "uses: src/a.py (SKILL.md:3)",
                "uses: src/b.py (references/r.md:3)", "SKILL.md:1-3 Cov (17 chars)",
                "references/r.md:1-3 Ref (17 chars)"], where)
            self.assertEqual(self.skills("src/b.py"),
                             ['coverage references/r.md:1-3 "Ref" (line 3, exact)'], where)
            self.assertEqual(self.skills("src/no.py"), ["no skill names src/no.py"], where)
            self.assertNotIn("go.py", run("query", "cov_go", "--root", self.root)[1], where)

    @staticmethod
    def writable(function, path, _):
        os.chmod(path, 0o700)  # git's objects are read-only on Windows
        function(path)

    def test_folders_that_stay_skipped(self):
        self.add(dict({"s/skills/%s/SKILL.md" % name: "x\n" for name in (
            "node_modules", "__pycache__", ".venv", "venv")}, **{
                "vendor/x/skills/foo/SKILL.md": "x\n", "vendor/skills/foo/SKILL.md": "x\n",
                "vendor/skills/dist/SKILL.md": "x\n", "node_modules/skills/foo/SKILL.md": "x\n",
                "dist/SKILL.md": "x\n", "skills/a/dist/SKILL.md": "x\n",
                "skills/vendor/SKILL.md": "x\n", "skills/vendor/skills/foo/SKILL.md": "x\n",
                "skills/vendor/skills/foo/r.md": "`a.py`\n", "a.py": "x = 1\n",
                "skills/coverage/r.md": "`a.py`\n"}))
        self.assertNotIn(".git", codemap.SKILL_DIRS, "git never tracks such a path")
        for where in ("git", "no git"):
            if where == "no git":
                shutil.rmtree(os.path.join(self.root, ".git"), onerror=self.writable)
                os.makedirs(os.path.join(self.root, "t", "skills", ".git"))
                shutil.copy(os.path.join(self.root, "dist", "SKILL.md"),
                            os.path.join(self.root, "t", "skills", ".git"))
            self.assertEqual(self.skills(), ["vendor (skills/vendor)"], where)
            self.assertEqual(self.skills("a.py"), ["no skill names a.py"], where)

    def test_nearest_skill_owns_a_file_and_same_names(self):
        self.add({"a/x/SKILL.md": "x\n", "a/x/sub/y/SKILL.md": "`f.py`\n", "b/x/SKILL.md": "`y`\n",
                  "f.py": "x\n"})
        self.assertEqual(self.skills(), [
            "x (a/x)", "x (b/x): names: y", "y (a/x/sub/y): 1 file; named by: x (b/x)"])
        self.assertEqual([ln for ln in self.skills("x") if ln.startswith("x (")],
                         ["x (a/x)", "x (b/x)", "x (a/x)", "x (b/x)"], "links, then sections")

    def test_skill_names(self):
        for body in ("`t`", "`/t`", "`plug:t`", "`/plug:t`", "[t](../t/SKILL.md)", "`t/deep.md`"):
            self.add({"s/SKILL.md": body + "\n", "t/SKILL.md": "x\n", "t/deep.md": "x\n"})
            self.assertEqual(self.skills()[1].split(": ", 1)[1], "named by: s", body)
        for body in ("t", "`t now`", "`s`", "`T`"):
            self.add({"s/SKILL.md": body + "\n"})
            self.assertEqual(self.skills(), ["s (s)", "t (t)"], body)

    def test_caps(self):
        many = {"k%03d/SKILL.md" % n: "# H\n\n`a.py`\n" for n in range(62)}
        many["a.py"] = "x\n"
        self.add(many)
        lines = self.skills()
        self.assertEqual((len(lines), lines[-1]), (61, "(cut: 2 more skills)"))
        lines = self.skills("a.py")
        self.assertEqual((len(lines), lines[-1]), (61, "(cut: 2 more lines)"))
        self.add({"big/SKILL.md": "".join("# H%d\n" % n for n in range(123))})
        lines = self.skills("big")
        self.assertEqual((len(lines), lines[-1]), (121, "(cut: 3 more lines)"))

    def test_the_cap_cuts_sections_never_links(self):
        """Also with a second skill of the same name, whose links come before any section."""
        long = "`t` `a.py`\n" + "".join("# H%d\n" % n for n in range(130))
        self.add({"big/SKILL.md": long, "t/SKILL.md": "`big`\n", "a.py": "x\n"})
        lines = self.skills("big")
        self.assertEqual(lines[:4], ["names: t", "named by: t", "uses: a.py (SKILL.md:1)",
                                     "SKILL.md:1-1 (top) (10 chars)"])
        self.assertEqual((len(lines), lines[-1]), (121, "(cut: 14 more lines)"))
        self.add({"z/big/SKILL.md": "`t`\n"})
        lines = self.skills("big")
        self.assertEqual(lines[4:8], ["big (z/big)", "names: t", "named by: t", "big (big)"])
        self.assertEqual((len(lines), lines[-1]), (121, "(cut: 21 more lines)"))

    def test_control_characters(self):
        self.add({"s/SKILL.md": "# A\x1b[31m\tB\n"})
        self.assertIn("SKILL.md:1-1 A?[31m?B (10 chars)", self.skills("s"))

    def test_usage_errors(self):
        for argv in (("skills", "a", "b"), ("query", "x", "--check"),
                     ("rules-hint", "--check", "--remove")):
            with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(io.StringIO()):
                run(*(argv + ("--root", self.root)))
            self.assertEqual(stop.exception.code, 2, argv)


class SectionsTest(unittest.TestCase):
    def test_both_scripts_cut_the_same_sections(self):
        for text, sections in SECTION_CASES:
            self.assertEqual(codemap.md_sections(text), sections, text)
            self.assertEqual(skilltrain.md_sections(text), sections, text)


class ChangedSkillsTest(Repo):
    def changed(self, base, head):
        code, out = run("changed", "--base", base, "--head", head, "--root", self.root)
        self.assertEqual(code, 0, out)
        return out

    def test_line(self):
        base = self.commit(FILES)
        os.remove(os.path.join(self.root, "src", "app.py"))
        head = self.commit({"src/lib.py": "B = 2\n", "docs/guide.md": "# Other\n",
                            ".claude/skills/deploy/references/notes.md": "Now `src/lib.py`.\n"})
        out = self.changed(base, head)
        found = [ln for ln in out.splitlines() if "skills:" in ln or ln[0] != " "]
        lines = [ln for ln in found if "skills:" in ln]
        self.assertEqual(lines, [
            "  skills: deploy SKILL.md:12",  # the deleted file
            "  skills: deploy references/notes.md:1, release SKILL.md:3 (by name)"], out)
        self.assertEqual(sum("notes.md" in ln for ln in out.splitlines()), 2,
                         "a skill's own file: no line")

    def test_a_skill_in_a_folder_with_a_skipped_name(self):
        base = self.commit({".claude/skills/coverage/SKILL.md": "`a.py`\n", "a.py": "A = 1\n",
                            "vendor/skills/foo/SKILL.md": "`a.py`\n"})
        out = self.changed(base, self.commit({"a.py": "A = 2\n"}))
        self.assertIn("  skills: coverage SKILL.md:1\n", out)

    def test_a_file_without_an_extension(self):
        base = self.commit({"s/SKILL.md": "`Makefile` `Dockerfile`\n", "Makefile": "a:\n",
                            "Dockerfile": "FROM x\n"})
        os.remove(os.path.join(self.root, "Dockerfile"))
        out = self.changed(base, self.commit({"Makefile": "b:\n"}))
        self.assertEqual(out.count("  skills: s SKILL.md:1\n"), 2, out)

    def test_a_deleted_nested_skill_owns_nothing(self):
        """The surviving file next to it belongs to the outer skill again."""
        base = self.commit({"s/SKILL.md": "x\n", "s/sub/SKILL.md": "x\n", "a.py": "A = 1\n",
                            "s/sub/r.md": "`a.py`\n", "k/SKILL.md": "`s/sub/SKILL.md`\n"})
        os.remove(os.path.join(self.root, "s", "sub", "SKILL.md"))
        out = self.changed(base, self.commit({"a.py": "A = 2\n"}))
        self.assertIn("  skills: s sub/r.md:1\n", out)
        self.assertIn("  skills: k SKILL.md:1\n", out, "still a link target")
        self.assertEqual(self.skills("s/sub/SKILL.md"),
                         ['k SKILL.md:1-1 "(top)" (line 1, exact)'])
        self.assertIn('s sub/r.md:1-1 "(top)" (line 1, exact)', self.skills("a.py"))

    def test_exact_first_and_at_most_max_symbols(self):
        count = codemap.MAX_SYMBOLS + 1
        files = {"k%02d/SKILL.md" % n: "`lib/a.py`\n" for n in range(count)}
        files.update({"src/lib/a.py": "A = 1\n", "z/SKILL.md": "`a.py` `src/lib/a.py`\n"})
        base = self.commit(files)
        out = self.changed(base, self.commit({"src/lib/a.py": "A = 2\n"}))
        line = next(ln for ln in out.splitlines() if "skills:" in ln)
        self.assertTrue(line.startswith("  skills: z SKILL.md:1, k00 SKILL.md:1 (by name)"), line)
        self.assertTrue(line.endswith(" (+2 more)"), line)

    def test_only_the_number(self):
        files = {"k%02d/SKILL.md" % n: "`a.py`\n" for n in range(11)}
        files.update({"a.py": "A = 1\n", "package.json": "{}\n",
                      "one/SKILL.md": "`../package.json`\n"})
        base = self.commit(files)
        out = self.changed(base, self.commit({"a.py": "A = 2\n", "package.json": "{ }\n"}))
        self.assertIn("  skills: 11 cite this file\n", out)
        self.assertIn("  skills: 1 cites this file\n", out)

    def test_nothing_changes_when_no_skill_cites_the_file(self):
        """The output with uncited skills equals the output with no skill at all."""
        plain = {"src/app.py": "A = 1\n", "docs/vault/index.md": "See `src/app.py`.\n"}
        base = self.commit(plain)
        before = self.changed(base, self.commit({"src/app.py": "A = 2\n"}))
        self.assertNotIn("skills:", before)
        base = self.commit({"s/SKILL.md": "`other.py`\n", "src/app.py": "A = 1\n"})
        self.assertEqual(self.changed(base, self.commit({"src/app.py": "A = 2\n"})), before)

    def test_mentions_has_no_skill(self):
        self.commit(FILES)
        self.add({"docs/vault/index.md": "See `src/lib.py`.\n"})
        out = run("mentions", "src/lib.py", "--root", self.root)[1]
        self.assertIn("docs/vault/index.md", out)
        self.assertNotIn("SKILL.md", out)


class ReferenceTableTest(Repo):
    """Every reference form times what it names, through `skills`, `skills TERM` and `changed`."""

    def setUp(self):
        super().setUp()
        caps = mock.patch.multiple(codemap, **dict.fromkeys((
            "MAX_SKILLS", "MAX_SYMBOLS", "MAX_CITING_SKILLS", "MAX_CITING_LINES",
            "MAX_CHANGED_LINES"), 999),
            read_text=functools.lru_cache(None)(codemap.read_text))  # no file changes in a test
        caps.start()
        self.addCleanup(caps.stop)
        self.cases, self.maxDiff = {}, None
        files = {"k/other/SKILL.md": "x\n"}
        for wrap in ("`%s`", "[x](%s)"):
            for ref, target, how in REFERENCE_CASES:
                name = "r%03d" % len(self.cases)
                ref = ref.replace("<self>", name).replace("<root>", self.root.replace("\\", "/"))
                self.cases[name] = (wrap % ref, target, how)
                files["k/%s/SKILL.md" % name] = wrap % ref + "\n"
        self.tracked = ("run", "a/b.py", "docs/x.md", "C", "https")
        files.update({path: "1\n" for path in self.tracked + ("gone", "old.py", "lib/old2.py")})
        # these skills' folders are files in the base commit: a deleted path, never a link's target
        skills = {"k/%s/SKILL.md" % name: files.pop("k/%s/SKILL.md" % name)
                  for name, (body, _, _) in self.cases.items()
                  if re.search(r"[`(](\.|\./|#a|\$\{CLAUDE_SKILL_DIR\}/)[`)]$", body)}
        files.update({posixpath.dirname(path): "1\n" for path in skills})
        self.base = self.commit(files)
        for path in ["gone", "old.py", "lib/old2.py"] + [posixpath.dirname(p) for p in skills]:
            os.remove(os.path.join(self.root, *path.split("/")))
        self.add(skills)
        self.add({path: "2\n" for path in self.tracked + ("k/other/SKILL.md",)})
        os.makedirs(os.path.join(self.root, "mod"))
        self.git("update-index", "--add", "--cacheinfo", "160000,%s,mod" % self.base)
        self.git("commit", "-q", "-m", "head")
        self.tracked += ("k/other/SKILL.md",)

    def cites(self, target):
        """{(skill, how)} the table expects for a target."""
        return {(name, how) for name, (_, found, how) in self.cases.items() if found == target}

    def test_list_and_single_skill(self):
        listed = {ln.split(" (")[0]: ln.split("): ", 1)[-1] for ln in self.skills()}
        self.assertEqual(set(listed), set(self.cases) | {"other"})
        for name, (body, target, how) in self.cases.items():
            with self.subTest(body):
                lines = [ln for ln in self.skills(name) if not ln.startswith("SKILL.md")]
                expected = []
                if body == "`other`" or target == "k/other/SKILL.md":
                    expected.append("names: other")
                if target in self.tracked:
                    expected.append("uses: %s (SKILL.md:1%s)" % (
                        target, "" if how == "exact" else ", by name"))
                self.assertEqual(lines, expected, body)
                parts = (["1 file"] if target in self.tracked else []) + [
                    ln for ln in lines if ln.startswith("names:")]
                self.assertEqual(listed[name], "; ".join(parts) or "%s (k/%s)" % (name, name), body)

    def test_a_path(self):
        for target in {target for _, target, _ in REFERENCE_CASES if target}:
            for term in (target, "./" + target, os.path.join(self.root, *target.split("/"))):
                with self.subTest(term):
                    self.assertEqual({(ln.split()[0], ln.rsplit(", ", 1)[1][:-1])
                                      for ln in self.skills(term)}, self.cites(target))

    def test_a_folder_or_a_skill_is_no_path(self):
        for term in ("docs", "docs/", "./docs", ".", "./", "..", "k", "k/other", "mod", "other/",
                     "./other", "k/r000", "./r000", "gone/", "later/", "../run", "../../run", "",
                     self.root, os.path.dirname(self.root),
                     os.path.join(os.path.dirname(self.root), "run")):
            with self.subTest(term):
                self.assertEqual(self.skills(term), ["no skill names %s" % term])

    def test_changed(self):
        code, out = run("changed", "--base", self.base, "--head", "HEAD", "--root", self.root)
        self.assertEqual(code, 0, out)
        found, path = {}, None
        for line in out.splitlines()[1:]:
            if line[0] != " ":
                path = line[2:]
            elif line.startswith("  skills: "):
                found[path] = {(part.split()[0], "by name" if "(by name)" in part else "exact")
                               for part in line[10:].split(", ")}
        expected = {target: self.cites(target) for _, target, _ in REFERENCE_CASES
                    if target and not target.startswith("later")}
        self.assertEqual(found, expected)


class RulesCheckTest(Repo):
    def state(self, name, text):
        path = os.path.join(self.root, name)
        with open(path, "wb") as fh:
            fh.write(text.encode("utf-8", "surrogateescape"))
        code, out = run("rules-hint", "--check", "--root", self.root)
        self.assertEqual(code, 0, out)
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), text.encode("utf-8", "surrogateescape"),
                             "nothing written")
        os.remove(path)
        self.assertEqual(os.listdir(self.root), [".git"])
        return next(ln for ln in out.splitlines() if ln.startswith(name))

    def test_every_state(self):
        now = codemap.RULES_VERSION
        block = "\n".join(codemap.RULES_BLOCK) + "\n"
        old = block.replace("begin v%d " % now, "begin v4 ")
        self.assertNotEqual(old, block)
        for name in ("AGENTS.md", "CLAUDE.md"):
            for text, state in (
                    (block, "current"), (block.replace("\n", "\r\n"), "current"),
                    (old, "old (v4, now v%d)" % now), ("# Rules\n", "none"),
                    (block.replace("begin v%d " % now, "begin v%d " % (now + 1)), "current"),
                    ("@AGENTS.md\n\n" + codemap.RULES_VIA_IMPORT + "\n", "via AGENTS.md")):
                self.assertEqual(self.state(name, text), "%s: %s" % (name, state))

    def test_what_rules_hint_refuses_is_not_checked(self):
        block, end = "\n".join(codemap.RULES_BLOCK) + "\n", codemap.RULES_END + "\n"
        broken = "not checked (broken markers)"
        for text, state in (
                (block.replace(end, ""), broken), (block + end, broken), (block + block, broken),
                (end + block, broken), (block + codemap.RULES_VIA_IMPORT + "\n", broken),
                (block.replace("code-map:begin", "code-map:begn"), broken),
                (block + "\udcff", "not checked (not UTF-8)")):
            for name in ("AGENTS.md", "CLAUDE.md"):
                self.assertEqual(self.state(name, text), "%s: %s" % (name, state))
                with open(os.path.join(self.root, name), "wb") as fh:
                    fh.write(text.encode("utf-8", "surrogateescape"))
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(run("rules-hint", "--root", self.root)[0], 2, "refused")
                os.remove(os.path.join(self.root, name))

    def test_missing_files_and_a_folder(self):
        self.assertEqual(run("rules-hint", "--check", "--root", self.root),
                         (0, "AGENTS.md: none\nCLAUDE.md: none\n"))
        os.makedirs(os.path.join(self.root, "CLAUDE.md"))
        self.assertEqual(run("rules-hint", "--check", "--root", self.root)[1].splitlines()[1],
                         "CLAUDE.md: not checked (a symlink or a folder)")


@contextlib.contextmanager
def outside_calls(root):
    """Record every file-system call on a path outside `root` and fail it before it is made. The
    folders above the root pass, since realpath asks about them."""
    touched, busy = [], []
    realpath = os.path.realpath
    tops, folder, rest = {os.path.abspath(root)}, os.path.abspath(root), ""
    while folder != os.path.dirname(folder):  # realpath asks about half-resolved spellings too
        tops.add(os.path.normcase(os.path.join(realpath(folder), rest)).rstrip(os.sep))
        folder, name = os.path.split(folder)
        rest = os.path.join(name, rest)
    tops = {os.path.normcase(top) for top in tops}

    def strays(path):
        path = os.path.normcase(os.path.abspath(path))
        path = path[4:] if path.startswith("\\\\?\\") else path
        return not any((top + os.sep).startswith(path.rstrip(os.sep) + os.sep) or
                       path.startswith(top + os.sep) for top in tops)

    def guard(name, call, follows, answers):
        def guarded(path, *args, **kw):
            if busy or not isinstance(path, (str, os.PathLike)) or path == os.devnull:
                return call(path, *args, **kw)
            busy.append(1)  # realpath below is the recorder's own, on local paths only
            try:
                folder, last = os.path.split(os.path.abspath(path))
                out = strays(path) or strays(realpath(path) if follows else
                                             os.path.join(realpath(folder), last))
            finally:
                busy.pop()
            if not out:
                return call(path, *args, **kw)
            touched.append((name, os.fspath(path)))
            if answers:
                return False
            raise OSError(2, "outside the repository", os.fspath(path), 2)
        return guarded

    with contextlib.ExitStack() as patches:
        for module, names, follows, answers in (
                (os, "stat open listdir scandir", True, False),
                (os, "lstat readlink", False, False),
                (os.path, "exists isfile isdir", True, True),
                (os.path, "lexists islink isjunction", False, True),
                (os.path, "_getfinalpathname", True, False),  # Windows: what realpath calls
                (os.path, "_nt_readlink _findfirstfile", False, False),
                (builtins, "open", True, False)):
            for name in names.split():
                if getattr(module, name, None):
                    patches.enter_context(mock.patch.object(
                        module, name, guard(name, getattr(module, name), follows, answers)))
        yield touched


class LinkedRulesTest(Repo):
    """1.0.39: `rules-hint --check` of both scripts reads through a link inside the repository."""

    BLOCK = "\n".join(codemap.RULES_BLOCK) + "\n"
    OLD = BLOCK.replace("begin v%d " % codemap.RULES_VERSION, "begin v4 ")
    LINE = skilltrain.RULES_LINE + "\n"
    OLD_LINE = "- old wording %s\n" % skilltrain.RULES_MARK

    def link(self, target, name="CLAUDE.md"):
        portability.symlink(self, target, os.path.join(self.root, name))

    def stored(self, target, name="CLAUDE.md"):
        """The link as git checks it out with `core.symlinks` false: a small text file."""
        with open(os.path.join(self.root, name), "wb") as fh:
            fh.write(target.encode("utf-8"))
        blob = self.git("hash-object", "-w", name)
        self.git("update-index", "--add", "--cacheinfo", "120000,%s,%s" % (blob, name))

    def check(self):
        """The lines of both scripts; neither writes anything."""
        before = self.files()
        code, out = run("rules-hint", "--check", "--root", self.root)
        train = io.StringIO()
        with contextlib.redirect_stdout(train):
            also = skilltrain.main(["rules-hint", self.root, "--check"])
        self.assertEqual((code, also, self.files()), (0, 0, before))
        return out.splitlines(), train.getvalue().splitlines()

    def files(self):
        found = {}
        for name in os.listdir(self.root):
            path = os.path.join(self.root, name)
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    found[name] = fh.read()
        return found

    def refused(self):
        """`rules-hint` of both scripts exits 2 and writes nothing."""
        before = self.files()
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            codes = (run("rules-hint", "--root", self.root)[0],
                     skilltrain.main(["rules-hint", self.root]))
        self.assertEqual((codes, self.files()), ((2, 2), before))

    def read_through(self, link):
        hand = ("; fix by hand in AGENTS.md (rules-hint refuses a symlink or a folder): "
                "replace it with ")
        now = codemap.RULES_VERSION
        for text, states in ((self.BLOCK + self.LINE, ("current", "current")),
                             ("# Rules\n", ("none", "none")),
                             (self.OLD + self.OLD_LINE, (
                                 "old (v4, now v%d)%s" % (now, "%s"), "old%s"))):
            self.add({"AGENTS.md": text})
            if not os.path.lexists(os.path.join(self.root, "CLAUDE.md")):
                link("AGENTS.md")
            for lines, state, fix in zip(self.check(), states, (
                    hand + "the block in the code-map skill's references/setup.md",
                    hand + "`%s`" % skilltrain.RULES_LINE)):
                own, linked = (state % fix, state % (", a symlink to AGENTS.md" + fix)) \
                    if "%s" in state else (state, state + ", a symlink to AGENTS.md")
                self.assertEqual(lines, ["AGENTS.md: " + own, "CLAUDE.md: " + linked])
        self.refused()
        with open(os.path.join(HERE, "..", "references", "setup.md"), encoding="utf-8") as fh:
            block = re.search(r"<!-- manager-plugin:code-map:begin v.*?:end -->\n", fh.read(), re.S)
        self.add_text("AGENTS.md", block.group() + skilltrain.RULES_LINE + "\n")  # that fix
        self.assertEqual([line.split(": ")[1].split(",")[0] for lines in self.check()
                          for line in lines], ["current"] * 4)

    def add_text(self, name, text):
        with open(os.path.join(self.root, name), "wb") as fh:
            fh.write(text.encode("utf-8"))

    def test_a_link_in_the_repository(self):
        self.read_through(self.link)

    def test_a_link_stored_as_a_text_file(self):
        self.read_through(self.keep_stored)

    def keep_stored(self, target):
        self.git("config", "core.symlinks", "false")
        self.stored(target)

    def test_a_link_to_a_deeper_file_and_a_chain(self):
        self.add({"docs/rules/r.md": self.BLOCK})
        self.link("docs/rules/r.md", "AGENTS.md")
        self.link("AGENTS.md")
        self.assertEqual(self.check()[0], [
            "%s: current, a symlink to docs/rules/r.md" % name for name in
            ("AGENTS.md", "CLAUDE.md")])

    def test_a_target_that_cannot_be_read(self):
        self.add({"AGENTS.md": self.BLOCK * 2})
        self.stored("AGENTS.md")
        self.assertEqual(self.check()[0][1],
                         "CLAUDE.md: not checked (broken markers), a symlink to AGENTS.md")
        with open(os.path.join(self.root, "AGENTS.md"), "wb") as fh:
            fh.write(b"\xff\n")
        for lines in self.check():
            self.assertEqual(lines[1], "CLAUDE.md: not checked (not UTF-8), a symlink to AGENTS.md")

    def not_checked(self, link):
        os.makedirs(os.path.join(self.root, "docs"))
        with open(os.path.join(os.path.dirname(self.root), "out.md"), "w") as fh:
            fh.write(self.BLOCK)
        for target, reason in (
                ("../out.md", "a symlink out of the repository"),
                (os.path.join(os.path.dirname(self.root), "out.md"),
                 "a symlink out of the repository"),
                ("docs", "a symlink to a folder"), ("gone.md", "a broken symlink"),
                ("CLAUDE.md", "a broken symlink")):
            link(target)
            for lines in self.check():
                self.assertEqual(lines, ["AGENTS.md: none", "CLAUDE.md: not checked (%s)" % reason])
            self.refused()
            os.remove(os.path.join(self.root, "CLAUDE.md"))

    def test_other_links_stay_not_checked(self):
        self.not_checked(self.link)

    def test_other_stored_links_stay_not_checked(self):
        self.not_checked(self.stored)

    def test_a_loop_of_stored_links(self):
        self.stored("AGENTS.md")
        self.stored("CLAUDE.md", "AGENTS.md")
        for lines in self.check():
            self.assertEqual(lines, [name + ": not checked (a broken symlink)"
                                     for name in ("AGENTS.md", "CLAUDE.md")])

    OUT = "not checked (a symlink out of the repository)"

    def watched(self, root=None):
        """[(calls outside the root, lines)] of `rules-hint --check` in each script."""
        found = []
        for check in (codemap.rules_check, skilltrain.run_rules_check):
            out = io.StringIO()
            with outside_calls(root or self.root) as touched, contextlib.redirect_stdout(out):
                lines = check(root or self.root)
            found.append((touched, lines or out.getvalue().splitlines()))
        return found

    def leaving(self, link):
        """Set up and yield links that end outside the repository, in an existing local folder."""
        out = os.path.join(os.path.dirname(self.root), "out")
        os.makedirs(out)
        with open(os.path.join(out, "x.md"), "w") as fh:
            fh.write(self.OLD)
        self.add({"docs/a.md": "a\n"})
        for target in ("../out/x.md", os.path.join(out, "x.md"), "../out/gone.md",
                       "docs/../../out"):
            link(target)
            yield target
            os.remove(os.path.join(self.root, "CLAUDE.md"))
        link("../out", "linked")
        link("linked/x.md")
        yield "through a linked folder"
        os.remove(os.path.join(self.root, "CLAUDE.md"))
        link("../../out/x.md", "docs/b.md")
        link("docs/b.md", "AGENTS.md")
        link("AGENTS.md")
        yield "a chain"

    def never_outside(self, link):
        for case in self.leaving(link):
            state = self.OUT
            if link == self.stored and case == "through a linked folder":  # to the system a file
                state = "not checked (a broken symlink)"
            for touched, lines in self.watched():
                self.assertEqual((touched, lines[1]), ([], "CLAUDE.md: " + state), case)

    def test_a_link_out_is_refused_untouched(self):
        self.never_outside(self.link)

    def test_a_stored_link_out_is_refused_untouched(self):
        self.never_outside(self.stored)

    def linked_folder(self, target, link):
        """A real link to a folder; on Windows a junction, which needs no privilege."""
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(target, link)
            self.addCleanup(lambda: os.path.lexists(link) and os.rmdir(link))
        else:
            os.symlink(target, link)

    def test_the_recorder_sees_a_leak(self):
        """An empty record means something: the calls of before 1.0.43 on a link's target, and
        each call that does not follow the last part, through a linked folder."""
        out = os.path.join(os.path.dirname(self.root), "out")
        self.add_text("x.md", "x\n")
        os.makedirs(out)
        self.linked_folder(out, os.path.join(self.root, "linked"))
        direct, through = os.path.join(out, "x.md"), os.path.join(self.root, "linked", "x.md")
        calls = [(os.path, call) for call in (
            "realpath", "exists", "isfile", "isdir", "lexists", "islink")] + [
            (os, "lstat"), (os, "readlink"), (os, "stat"), (builtins, "open")]
        for module, call in calls:
            for path in (direct, through):
                with outside_calls(self.root) as touched, contextlib.suppress(OSError):
                    getattr(module, call)(path)
                self.assertNotEqual(touched, [], (call, path))
        with outside_calls(self.root) as touched:
            self.assertTrue(os.path.isfile(os.path.join(self.root, "x.md")))
            self.assertTrue(os.path.lexists(os.path.join(self.root, "linked")))
        self.assertEqual(touched, [])

    def test_a_stored_link_is_no_folder(self):
        """`s/..` after a stored link: the walk and the system must not read it differently."""
        self.add({"x.md": self.BLOCK})
        self.stored("/".join(["d"] * 30), "s")
        for link in (self.stored, self.link):
            link("s/" + "../" * 30 + "zz-net/host/x.md")
            for touched, lines in self.watched():
                self.assertEqual((touched, lines[1]), ([], "CLAUDE.md: " + (
                    self.OUT if os.name == "nt" else "not checked (a broken symlink)")))
            os.remove(os.path.join(self.root, "CLAUDE.md"))

    def test_a_parent_step_in_the_root_as_given(self):
        base = os.path.dirname(self.root)
        self.add({"x.md": self.BLOCK})
        deep, alias = os.path.join(base, "real", "deep"), os.path.join(base, "alias")
        os.makedirs(deep)
        self.linked_folder(deep, alias)
        shutil.move(self.root, os.path.join(deep, "repo"))
        self.root = os.path.join(alias, "repo")
        self.stored(os.path.join(alias, "..", "alias", "repo", "x.md"))
        for touched, lines in self.watched():
            self.assertEqual(touched, [])
            self.assertIn(", a symlink to x.md" if os.name == "nt" else self.OUT, lines[1])

    @unittest.skipUnless(os.name == "nt", "junctions are Windows only")
    def test_a_junction_out_before_python_3_12(self):
        out = os.path.join(os.path.dirname(self.root), "out")
        os.makedirs(out)
        self.linked_folder(out, os.path.join(self.root, "linked"))
        with mock.patch.object(os.path, "isjunction", None, create=True):
            self.stored("linked/x.md")
            for touched, lines in self.watched():
                self.assertEqual((touched, lines[1]), ([], "CLAUDE.md: " + self.OUT))
            os.remove(os.path.join(self.root, "CLAUDE.md"))
            self.linked_folder(out, os.path.join(self.root, "CLAUDE.md"))
            for touched, lines in self.watched():
                self.assertEqual((touched, lines[1]), ([], "CLAUDE.md: " + self.OUT))

    def test_a_drive_or_stream_name_inside_a_target(self):
        """`docs/Z:x` joined part by part would leave for drive Z (failed before it is made)."""
        self.add({"docs/a.md": "a\n"})
        for text in ("docs/../Z:x.md", "./Z:x.md", "docs/Z:x.md", "docs/Z:/x.md"):
            self.stored(text)
            for touched, lines in self.watched():
                self.assertEqual((touched, lines[1]),
                                 ([], "CLAUDE.md: not checked (a broken symlink)"), text)

    def test_random_layouts(self):
        """Real and stored links with `..`: nothing outside is asked about, and a target the
        scripts name is the file the system opens."""
        spots = ("CLAUDE.md", "AGENTS.md", "s", "t", "docs/u", "docs/deep/v")
        out = os.path.join(os.path.dirname(self.root), "out")
        os.makedirs(os.path.join(out, "docs"))
        for path in (os.path.join(out, "x.md"), os.path.join(out, "docs", "x.md")):
            with open(path, "w") as fh:
                fh.write("x\n")
        self.add({"x.md": "x\n", "docs/x.md": "x\n", "docs/deep/x.md": "x\n"})
        for spot in spots:  # links to git's index in every layout: only the disk changes
            self.stored("x", spot)
        rng, names = random.Random(43), ("..", "..", "..", "..", "s", "t", "docs", "deep",
                                         "x.md", "x.md", "x.md", "out", "repo", ".", "gone")
        folders = ("docs", "docs/deep", self.root + "/docs/deep", "../out", out + "/docs",
                   "../repo/docs", "deep", "..", "../deep")
        named = 0
        for case in range(40 if os.name == "nt" else 400):
            layout, real = {}, True
            for spot in spots:
                path = os.path.join(self.root, *spot.split("/"))
                if os.path.lexists(path):
                    os.remove(path)
                start = rng.choice(("", "s/", "t/", "docs/u/", self.root + "/", out + "/"))
                text = start + "/".join(rng.choices(names, k=rng.randint(1, 5)))
                if spot not in spots[:2] and rng.random() < 0.7:
                    text = rng.choice(folders)
                kind = rng.choice(("real", "stored") if case % 2 else ("real",))
                try:
                    if kind == "real":
                        os.symlink(text.replace("/", os.sep), path)
                except OSError:  # Windows without the privilege
                    kind = "stored"
                if kind == "stored":
                    real = False
                    with open(path, "wb") as fh:
                        fh.write(text.encode("utf-8"))
                layout[spot] = kind, text
            for touched, _ in self.watched():
                self.assertEqual(touched, [], layout)
            for name in spots[:2]:
                found = codemap.rules_link(self.root, name)
                self.assertEqual(found, skilltrain.rules_link(self.root, name), layout)
                path = os.path.join(self.root, name)
                if found[0]:
                    named += 1
                    end = os.path.join(self.root, *found[0].split("/"))
                    self.assertEqual(os.path.realpath(end), os.path.join(
                        os.path.realpath(self.root), *found[0].split("/")), layout)
                    if real and os.path.exists(path):
                        self.assertTrue(os.path.samefile(path, end), layout)
        self.assertGreater(named, 0)

    def test_a_network_target_is_never_asked_about(self):
        """Stored links only, and every call on the target is failed before it is made."""
        texts = ["//probe.invalid/share/x.md", "//probe.invalid/share/../../x.md"]
        if os.name == "nt":
            texts += [r"\\probe.invalid\share\x.md", "//?/UNC/probe.invalid/share/x.md",
                      r"\\?\UNC\probe.invalid\share\x.md", r"\\.\pipe\x", r"\x.md"]
        for text in texts:
            self.stored(text)
            for touched, lines in self.watched():
                self.assertEqual((touched, lines[1]), ([], "CLAUDE.md: " + self.OUT), text)

    def test_the_hand_fix_check_does_not_follow_a_link_out(self):
        """An old block in one file asks whether the other one is a link or a folder."""
        for _ in self.leaving(self.link):
            if os.path.islink(os.path.join(self.root, "AGENTS.md")):
                break
            self.add_text("AGENTS.md", self.OLD + self.OLD_LINE)
            for touched, lines in self.watched():
                self.assertEqual(touched, [])
                self.assertIn("; fix by hand in AGENTS.md", lines[0])
            os.remove(os.path.join(self.root, "AGENTS.md"))

    def staying(self, link):
        self.add({"docs/x.md": self.BLOCK, "docs/deep/y.md": "y\n", "x.md": self.BLOCK})
        name = os.path.basename(self.root)
        cases = [("docs/x.md", "docs/x.md"), ("../%s/docs/x.md" % name, "docs/x.md"),
                 ("docs/../docs/x.md", "docs/x.md"),
                 (os.path.join(self.root, "docs", "x.md"), "docs/x.md"),
                 (os.path.join(os.path.realpath(self.root), "docs", "x.md"), "docs/x.md"),
                 ("docs/gone.md", None), ("CLAUDE.md", None)]
        if os.name == "nt":  # named as it is spelled on disk
            cases.append(("DOCS/X.MD", "docs/x.md"))
        if os.name == "nt" and link == self.stored:  # a real link is stored as an absolute one
            cases.append((os.path.splitdrive(self.root)[0] + "docs\\x.md", "docs/x.md"))
        for target, end in cases:
            link(target)
            for touched, lines in self.watched():
                self.assertEqual(touched, [], target)
                self.assertIn(", a symlink to " + end if end else
                              ": not checked (a broken symlink)", lines[1], target)
            os.remove(os.path.join(self.root, "CLAUDE.md"))

    def test_links_that_stay_inside_work_as_before(self):
        self.staying(self.link)

    def test_stored_links_that_stay_inside_work_as_before(self):
        self.staying(self.stored)

    def test_a_parent_step_after_a_linked_folder(self):
        """The system's own reading decides: Windows drops `folder/..` as text."""
        self.add({"docs/deep/y.md": "y\n", "docs/x.md": self.BLOCK, "x.md": self.BLOCK})
        self.link(os.path.join("docs", "deep"), "folder")
        self.link(os.path.join("folder", "..", "x.md"))
        end = "x.md" if os.name == "nt" else "docs/x.md"
        self.assertTrue(os.path.samefile(os.path.join(self.root, "CLAUDE.md"),
                                         os.path.join(self.root, end)))
        for touched, lines in self.watched():
            self.assertEqual((touched, lines[1].split(", ")[1]), ([], "a symlink to " + end))

    def test_a_root_given_through_a_link(self):
        """An absolute target may spell the root as the caller did (macOS: /tmp)."""
        self.add({"docs/x.md": self.BLOCK})
        alias = os.path.join(os.path.dirname(self.root), "alias")
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(self.root, alias)  # needs no privilege
            self.addCleanup(os.rmdir, alias)
        else:
            os.symlink(self.root, alias)
        self.stored(os.path.join(alias, "docs", "x.md"))
        for touched, lines in self.watched(alias):
            self.assertEqual(touched, [])
            self.assertIn(", a symlink to docs/x.md", lines[1])

    def test_a_long_chain_and_an_unreadable_link(self):
        """After 40 links the walk gives up, and what it did not walk is not opened."""
        self.add({"docs/a.md": "a\n"})
        for i in range(45):
            self.link("l%d" % (i + 1), "docs/l%d" % i)
        self.link("../../out.md", "docs/l45")
        self.link("docs/l0")
        broken = "CLAUDE.md: not checked (a broken symlink)"
        for touched, lines in self.watched():
            self.assertEqual((touched, lines[1]), ([], broken))
        os.remove(os.path.join(self.root, "CLAUDE.md"))
        self.link("../out.md")
        readlink = os.readlink

        def unreadable(path, *args, **kw):
            if os.path.basename(path) == "CLAUDE.md":
                raise OSError
            return readlink(path, *args, **kw)
        with mock.patch.object(os, "readlink", unreadable):
            for touched, lines in self.watched():
                self.assertEqual((touched, lines[1]), ([], broken))

    def test_both_scripts_hold_the_same_copy(self):
        for name in ("is_link", "stored_link", "path_parts", "rules_link", "by_hand"):
            self.assertEqual(*[inspect.getsource(getattr(module, name))
                               for module in (codemap, skilltrain)])

    def test_a_plain_file_is_no_link(self):
        """One unended line that names a file, not a link in git's index; and a link in the index
        that is a real file here."""
        self.add({"AGENTS.md": self.BLOCK, "CLAUDE.md": "AGENTS.md"})
        self.assertEqual(self.check()[0][1], "CLAUDE.md: none")
        self.stored("AGENTS.md")
        self.add_text("CLAUDE.md", self.OLD)
        self.assertEqual(self.check()[0][1],
                         "CLAUDE.md: old (v4, now v%d)" % codemap.RULES_VERSION)
        self.assertEqual(run("rules-hint", "--root", self.root)[0], 0)


if __name__ == "__main__":
    unittest.main()
