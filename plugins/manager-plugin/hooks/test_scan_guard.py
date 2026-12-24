"""Tests for scan-guard.sh, agent-paths.sh and scan_guard.py: whole-disk scans refused, the
timeout hint, and the start-context line with the plugin's script paths:
python3 -m unittest discover -s <this folder>"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
GUARD = os.path.join(HERE, "scan-guard.sh")
PATHS = os.path.join(HERE, "agent-paths.sh")
NUDGE = os.path.join(HERE, "codemap-search-nudge.sh")
PLUGIN = os.path.normpath(os.path.join(HERE, ".."))
SCRIPTS = os.path.join(PLUGIN, "skills", "code-map", "scripts")
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(HERE))  # portability.py, in the plugin folder
import portability  # noqa: E402
sys.path.insert(0, SCRIPTS)
import scan_guard  # noqa: E402
import search_nudge  # noqa: E402

PY = portability.hook_python()  # the Python the hooks' messages name
SL = portability.slashed  # a path as the hooks print it (`/` on Windows)

FAKE_HOME = "/home/tester"
CWD = "/home/tester/proj"

# Bash commands refused from CWD.
BLOCK_BASH = [
    "find / -name codemap.py -path '*manager*'",
    "find / -name CLAUDE.md",  # a rules file: the search nudge passes it, this guard doesn't
    "find -L / -name x", "find . / -name x", "find -H -- / -name x", "find / -type f",
    # Git Bash, Cygwin and WSL drive roots, any letter and case
    "find /c -name x", "find /c/ -name x", "find /C -name x", "find /d/ -name x",
    "find /cygdrive/c -name x", "find /mnt/c -name x", "find /mnt/D/ -name x",
    # Windows spellings
    "find C:/ -name x", "find C:\\ -name x", "find c: -name x", "find C:\\\\ -name x",
    "find 'C:\\' -name x", 'find "C:\\\\" -name x', "find 'c:/' -name x",
    "find 'C:\\Users' -name x", "find C:\\Users -name x", "find /c/Users -name x",
    # home
    "find ~ -name x", "find ~/ -name x", "find $HOME -name x", "find ${HOME} -name x",
    'find "$HOME" -name x', "find $HOME/ -name x", "find /home -name x", "find /Users -name x",
    "find /root -name x", "find %s -name x" % FAKE_HOME, "find ../.. -name x",
    "find /* -name x",
    # other recursive scans
    "ls -R /", "ls -lR ~", "ls -Ra C:/", "ls --recursive /home", "du /", "du -sh ~",
    "du -sh /c/", "tree /", "tree ~", "grep -r foo /", "grep -R foo ~", "grep --recursive foo /",
    "grep -rn foo /", "egrep -r foo $HOME", "rg foo /", "rg --files /", "rg foo C:/", "ag foo /",
    "ack foo ~", "fd codemap.py /", "fd -t f x ~", "fd x --search-path /",
    # wrappers
    'bash -c "find / -name x"', "sh -c 'find / -name x'", "bash -lc 'ls -R /'",
    "bash -o pipefail -c 'rg foo /'", 'powershell -Command "Get-ChildItem C:\\ -Recurse"',
    "pwsh -c 'gci ~ -r'", "powershell.exe -NoProfile -Command \"gci -Path 'C:\\' -Recurse\"",
    "cmd /c dir /s C:\\", "cmd //c dir //s C:\\\\", "cmd.exe /c \"dir /s/b C:\\\"",
    "echo x | find / -name x", "true && find / -name x", "false || find / -name x",
    "cd src; find / -name x", "(find / -name x)", "echo $(find / -name x)",
    "echo `find / -name x`", 'echo "$(find / -name x)"', 'x="`ls -R /`"',
    "timeout 120 find / -name x", "sudo find / -name x", "nice -n 5 du -sh /",
    "env LC_ALL=C grep -r foo /", "FOO=1 find / -name x", "find / -name x 2>/dev/null | head",
    # implicit path, the cwd moved to a root first
    "cd / && find . -name x", "cd ~ && rg foo", "cd && grep -r foo .", "cd C:/ && ls -R",
    # unparseable (unbalanced quote): the token check still sees find on a root
    "find / -name 'x",
]
# Bash commands allowed from CWD.
PASS_BASH = [
    "find . -name x", "find scripts -type f", 'find "$REPO" -name x',
    "find /home/u/proj -name x", "find ~/proj", "find ~/.claude/plugins -name codemap.py",
    "find /tmp -name x", "find C:/Users/me/proj -name x", "find / -maxdepth 1",
    "find / -maxdepth 0 -name x", "find --help", "rg foo src", "rg foo", "grep -rn foo src",
    "grep -r foo .", "du -sh node_modules", "ls -la /", "ls /", "ls ~", "grep x /etc/hosts",
    "tree -L 1 /", "tree src", "ls -R ~/proj", "du -sh ~/proj", "git grep foo",
    "echo 'find / -name x'", "grep -rn 'find /' src", "echo find / > notes.txt",
    "printf '%s' 'rg foo /' | wc", "cat <<'EOF'\nfind / -name x\nEOF",
    "git commit -m \"$(cat <<'EOF'\nfind / -name x\nEOF\n)\"",
    "cd /tmp && find . -name x", "cd / && ls", "cd ~ && ls -la", "locate codemap.py",
    "find \"unbalanced / -name x", "bash script.sh /", "cat / 2>&1",
    "python3 -m unittest discover -s hooks", "rg -n foo -- /home/u/proj",
    # cmd's find.exe and tree.com: /x are switches
    'cmd /c find /i "x" file', 'cmd //c find //c "x" file.txt', "cmd /c tree /f",
]
# PowerShell commands refused from a Windows cwd.
BLOCK_PS = [
    "Get-ChildItem C:\\ -Recurse", "gci -r C:/", "dir -rec C:", "ls -Recurse \\",
    "Get-ChildItem / -Recurse", "gci ~ -Recurse", "gci $HOME -Recurse",
    "gci $env:USERPROFILE -Recurse -Filter codemap.py", "gci $env:HOMEDRIVE\\ -Recurse",
    "gci ${env:USERPROFILE} -Recurse", "GET-CHILDITEM c:\\ -RECURSE", "gci -R C:\\",
    "Get-ChildItem -Path C:\\ -Recurse -Filter x", "Get-ChildItem -Path:C:\\ -Recurse",
    "Get-ChildItem -LiteralPath 'C:\\' -Recurse", "Get-ChildItem -Filter x -Path C:\\ -Recurse",
    "Get-ChildItem C:\\ -Depth 5", "gci 'C:\\Users' -Recurse", "gci D:\\ -Recurse | select -f 1",
    "cmd /c dir /s C:\\", "cmd /c \"dir C:\\ /s\"", "cd C:\\; gci -Recurse",
    "Set-Location ~; Get-ChildItem -Recurse", "$x = gci C:\\ -Recurse", "& gci C:\\ -Recurse",
    "powershell -Command \"gci C:\\ -Recurse\"", "pwsh -c 'gci ~ -r'",
    "bash -c 'find / -name x'", "rg foo C:\\", "where.exe /r C:\\ codemap.py",
    "1..2 | ForEach-Object { gci C:\\ -Recurse }", "tree C:\\ /f", "cmd /c tree C:\\ /f",
    "find / ", "gci C:\\ -Depth 2", "Get-ChildItem C:\\ -Recurse -Depth 5",
]
PASS_PS = [
    "Get-ChildItem -Recurse .\\scripts", "gci C:\\", "Get-ChildItem C:\\ -Filter *.txt",
    "gci -Recurse C:\\Users\\me\\proj", "gci -Recurse", "Get-ChildItem -Recurse -Path src",
    "Write-Output 'gci C:\\ -Recurse'", "rg foo src", "dir", "ls -la /",
    # find.exe and tree.com switches are no Git Bash drive roots; /c is no root here
    "tree /f", "tree /f /a", 'tasklist | find /i "python"', 'find /c "x" file.txt',
    'find /v /n "x" a.txt', "find /?", 'cmd /c find /i "x" file', "cmd /c tree /f",
    "gci /c -Recurse", "rg foo /c", "Get-ChildItem C:\\ -Depth 0", "gci C:\\ -Depth 1",
    "gci -Depth:1 C:\\", "Get-ChildItem -Recurse -Depth 1 C:\\",
]
WIN_CWD = "C:\\Users\\me\\proj"


needs_sh = unittest.skipUnless(shutil.which("sh"), "needs sh")


def refused(tool, cwd=CWD, **tool_input):
    return scan_guard.refused({"session_id": "s", "cwd": cwd, "hook_event_name": "PreToolUse",
                               "tool_name": tool, "tool_input": tool_input})


class PredicateTest(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.dict(os.environ, {"HOME": FAKE_HOME})
        patch.start()
        self.addCleanup(patch.stop)
        os.environ.pop("USERPROFILE", None)

    def test_bash_table(self):
        for cmd in BLOCK_BASH:
            self.assertIsNotNone(refused("Bash", command=cmd), cmd)
        for cmd in PASS_BASH:
            self.assertIsNone(refused("Bash", command=cmd), cmd)

    def test_a_cd_to_a_named_users_home_is_resolved_for_scans(self):
        """1.0.3 fix round: `~user` stays unknown only for the read-only guard; a scan from it,
        or from above it, is still refused (the user's own name resolves to the home)."""
        real = os.path.expanduser

        def expand(path):
            return FAKE_HOME + path[len("~tester"):] if path.startswith("~tester") else real(path)

        with mock.patch.object(scan_guard.os.path, "expanduser", side_effect=expand):
            for cmd in ("cd ~tester && grep -r x .", "cd ~tester/.. && find ."):
                self.assertIsNotNone(refused("Bash", command=cmd), cmd)
            self.assertIsNone(refused("Bash", command="cd ~tester/proj && grep -r x ."))

    def test_powershell_table(self):
        for cmd in BLOCK_PS:
            self.assertIsNotNone(refused("PowerShell", cwd=WIN_CWD, command=cmd), cmd)
        for cmd in PASS_PS:
            self.assertIsNone(refused("PowerShell", cwd=WIN_CWD, command=cmd), cmd)

    def test_cwd_root_makes_an_implicit_path_a_root_scan(self):
        for cwd in ("/", "C:\\", "c:/", "/c", "/home", FAKE_HOME, "/Users", "C:\\Users"):
            for cmd in ("find . -name x", "find -name x", "rg foo", "grep -r foo .", "ls -R",
                        "du -sh", "tree", "fd x"):
                self.assertIsNotNone(refused("Bash", cwd=cwd, command=cmd), (cwd, cmd))
            ps = refused("PowerShell", cwd=cwd, command="gci -Recurse")
            if cwd == "/c":  # a Git Bash spelling: in PowerShell, a folder of the current drive
                self.assertIsNone(ps, cwd)
            else:
                self.assertIsNotNone(ps, cwd)
            self.assertIsNotNone(refused("Grep", cwd=cwd, pattern="x"), cwd)
            self.assertIsNotNone(refused("Glob", cwd=cwd, pattern="**/x"), cwd)
            self.assertIsNone(refused("Bash", cwd=cwd, command="find src -name x"), cwd)
            self.assertIsNone(refused("Bash", cwd=cwd, command="ls -la"), cwd)
            self.assertIsNone(refused("Bash", cwd=cwd, command="rg foo proj"), cwd)

    def test_glob_and_grep(self):
        for path in ("/", "C:\\", "C:/", "c:", "/c/", "~", "$HOME", "/home", "/Users", FAKE_HOME):
            self.assertIsNotNone(refused("Grep", pattern="x", path=path), path)
            self.assertIsNotNone(refused("Glob", pattern="*.py", path=path), path)
        for pattern in ("/**/x", "C:/**/x", "C:\\**\\codemap.py", "~/**/x", "/home/**/x",
                        "$HOME/**/codemap.py", "../../**/x"):
            self.assertIsNotNone(refused("Glob", pattern=pattern), pattern)
        for ti in ({"pattern": "x"}, {"pattern": "x", "path": "src"},
                   {"pattern": "x", "path": "/home/u/proj"}, {"pattern": "x", "path": "~/proj"}):
            self.assertIsNone(refused("Grep", **ti), ti)
        for ti in ({"pattern": "**/*.py"}, {"pattern": "src/**"}, {"pattern": "/etc/*.conf"},
                   {"pattern": "/home/u/proj/**/x"}, {"pattern": "~/.claude/plugins/**/x"},
                   {"pattern": "*.py", "path": "/home/u/proj"}, {"pattern": "/*"}):
            self.assertIsNone(refused("Glob", **ti), ti)

    def test_home_that_is_a_repository_top_is_no_root(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(portability.rmtree, tmp)
        app = os.path.join(tmp, "app")
        os.makedirs(os.path.join(app, "src"))
        with mock.patch.dict(os.environ, {"HOME": app}):
            # Bash takes an unquoted `\` as an escape: the command names the path with `/`.
            self.assertIsNotNone(refused("Bash", command="find %s -name x" % SL(app)), "no repo")
            os.makedirs(os.path.join(app, ".git"))
            for cmd in ("find %s -name x" % SL(app), "rg foo %s" % SL(app)):
                self.assertIsNone(refused("Bash", cwd=app, command=cmd), cmd)
            self.assertIsNone(refused("Bash", cwd=app, command="find . -name x"))
            self.assertIsNone(refused("Grep", cwd=app, pattern="x"))
            self.assertIsNotNone(refused("Bash", cwd=app, command="find ~ -name x"),
                                 "the ~ spelling stays a root")
            sub = os.path.join(app, "src")
            with mock.patch.dict(os.environ, {"HOME": sub}):
                self.assertIsNotNone(refused("Bash", command="find %s -name x" % SL(sub)),
                                     "inside a repository but not its top: still a root")

    def test_other_tools_and_bad_input_pass(self):
        self.assertIsNone(refused("Read", file_path="/"))
        self.assertIsNone(scan_guard.refused("not a dict"))
        self.assertIsNone(scan_guard.refused({"tool_name": "Bash", "tool_input": "x"}))
        self.assertIsNone(refused("Bash", command=None))
        self.assertEqual(scan_guard.main.__name__, "main")


class ReadOnlyTest(unittest.TestCase):
    """The read-only git and gh guard for the plugin's reviewer and researcher, in a real
    checkout (CLAUDE_PROJECT_DIR) and a scratch repository; the corpus holds the wider table."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(portability.rmtree, self.tmp)
        self.checkout = os.path.join(self.tmp, "checkout")
        self.scratch = os.path.join(self.tmp, "scratch")
        for folder in (self.checkout, self.scratch):
            os.makedirs(os.path.join(folder, ".git"))
        patch = mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": SL(self.checkout)})
        patch.start()
        self.addCleanup(patch.stop)

    def data(self, command, agent="manager-plugin:reviewer", cwd=None, tool="Bash"):
        return {"session_id": "s1", "cwd": cwd or self.checkout, "hook_event_name": "PreToolUse",
                "tool_name": tool, "tool_input": {"command": command}, "agent_id": "a1",
                "agent_type": agent}

    def test_run_refuses_with_the_route(self):
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(scan_guard.run(self.data("git reset --hard")), 2)
        text = out.getvalue().strip()
        self.assertTrue(text.startswith(
            "manager-plugin: refused for the read-only reviewer agent: `git reset`: it would "
            "change the session's shared checkout (%s)" % SL(self.checkout)), text)
        self.assertIn("No part of this call ran.", text)
        self.assertIn("`git worktree add --detach <folder outside the checkout> <sha>`", text)
        self.assertIn("put the text in a here-document body, then run it again.", text)
        self.assertNotIn("Write tool", text)  # the reviewer has none
        self.assertEqual(len(text.splitlines()), 1)
        out = io.StringIO()
        with mock.patch("sys.stdout", out):
            self.assertEqual(scan_guard.run(self.data("git checkout x",
                                                      "manager-plugin:researcher")), 2)
        self.assertIn("read-only researcher agent: `git checkout`", out.getvalue())
        self.assertIn("`git show <rev>:<path>`", out.getvalue())
        self.assertNotIn("worktree add --detach", out.getvalue())
        self.assertIn("here-document body or in a file you write with the Write tool",
                      out.getvalue())

    def test_gh_refusal_names_the_report(self):
        found = scan_guard.refused(self.data("gh pr comment 1 -b x"))
        self.assertEqual(found, ("gh pr comment", None))
        text = scan_guard.denial("reviewer", found)
        self.assertIn("`gh pr comment`", text)
        self.assertIn("put what you would post or change in your report instead", text)

    def test_an_expansion_refusal_names_the_expanded_word(self):
        """A refusal caused by an expansion says to write that part out and names no option the
        agent never typed; one the words show names that option."""
        for cmd, shown_word in (('git worktree remove "$W"', "git worktree remove $W"),
                                ("git branch $F old", "git branch $F"),
                                ("git apply --check $X", "git apply $X"),
                                ("git tag $T", "git tag $T")):
            text = scan_guard.denial("reviewer", scan_guard.refused(self.data(cmd)))
            self.assertIn("`%s`" % shown_word, text, cmd)
            self.assertIn("Write that part out", text, cmd)
            self.assertNotIn("--force", text, cmd)
        text = scan_guard.denial("reviewer", scan_guard.refused(self.data(
            'git worktree remove --force "$W"')))
        self.assertIn("`git worktree remove --force`", text)
        self.assertNotIn("Write that part out", text)

    def test_graphql_reads_pass_and_mutations_are_refused(self):
        self.setUp_files()

        def gh(cmd):
            return scan_guard.refused(self.data(cmd))
        for cmd in ("gh api graphql -f query='{ viewer { login } }'",
                    "gh api graphql -f query='query Foo($n: Int) { viewer { login } }' -F n=3",
                    "gh api graphql --raw-field 'query=query { a(mutation: 1) { b } }'",
                    "gh api graphql -F query=@read.graphql",
                    "gh api graphql -f query='# mutation\n{ viewer { login } }'"):
            self.assertIsNone(gh(cmd), cmd)
        for cmd, what in (
                ("gh api graphql -f query='mutation { addComment(input: {}) { x } }'",
                 "gh api graphql mutation"),
                ("gh api graphql -f 'query=MUTATION Add { a { b } }'", "gh api graphql mutation"),
                ("gh api graphql --field=query='query A { a } mutation B { b }'",
                 "gh api graphql mutation"),
                ("gh api graphql -F query=@write.graphql", "gh api graphql mutation"),
                ("gh api graphql -F query=@-", "gh api graphql -F query=@-"),
                ("gh api graphql -F query=@missing.graphql",
                 "gh api graphql -F query=@missing.graphql"),
                ("gh api graphql --input q.json", "gh api graphql --input"),
                ("gh api repos/o/r/issues -f title=x", "gh api -f")):
            self.assertEqual(gh(cmd), (what, None), cmd)
        text = scan_guard.denial("reviewer", ("gh api graphql -F query=@-", None))
        self.assertIn("its GraphQL query can't be read here", text)
        self.assertIn("`-F query=@<file>`", text)

    def test_expansions_count_as_unseen(self):
        """A word the shell expands is not the word git or gh reads: where it could turn a read
        into a change it counts as that change; single-quoted text is read as written."""
        self.setUp_files()

        def found(cmd, tool="Bash", cwd=None):
            got = scan_guard.refused(self.data(cmd, tool=tool, cwd=cwd))
            return scan_guard.shown(got[0]) if got else None
        refused = (
            # the graphql query value
            ('gh api graphql -f query="$(cat write.graphql)"', "gh api graphql -f query=$"),
            ('gh api graphql -f query="$Q"', "gh api graphql -f query=$Q"),
            ("gh api graphql -f query=\"`cat write.graphql`\"", "gh api graphql -f query=$"),
            ("gh api graphql -f query=$'mutation { a }'", "gh api graphql -f query=$mutation { a }"),
            ('gh api graphql -f "$K=mutation { a }"', "gh api graphql -f $K=mutation { a }"),
            ('gh api graphql -F query=@"$F"', "gh api graphql -F query=@$F"),
            ("gh api graphql -f query=$Q", "gh api -f query=$Q"),
            # the command name, the subcommand, the pr verb
            ('"$(echo gh)" pr merge 1', "gh pr merge"),
            ("$G reset --hard", "git reset"),
            ("git $s --hard", "git $s"),
            ('git "$s"', "git $s"),
            ("gh $s merge 1", "gh $s"),
            ("gh pr $v 1", "gh pr $v"),
            ("gh pr {view,merge} 1", "gh pr {view,merge}"),
            ("gh pr mer?e 1", "gh pr mer?e"),
            # gh api: the method, an option, the endpoint, the repository
            ('gh api -X "$M" repos/o/r/pulls/1', "gh api -X $M"),
            ("gh api --method=$M repos/o/r/pulls/1", "gh api --method=$M"),
            ("gh api repos/o/r/pulls $OPTS", "gh api $OPTS"),
            ('gh api "$E"', "gh api $E"),
            ("gh api repos/$R/pulls", "gh api repos/$R/pulls"),
            ('gh -R "$R" pr merge 1', "gh pr merge"),
            ("gh -R o/r pr merge 1 $X", "gh pr merge"),
            # git branch and worktree options
            ("git branch $F old", "git branch $F"),
            ('git worktree remove "$F" ../wt', "git worktree remove $F"),
            ('git worktree remove --force "$F"', "git worktree remove --force"),
            ('git branch -D "$B"', "git branch -D"),
            ('git worktree "$w" ../wt', "git worktree $w"),
            # PowerShell and cmd
            ('gh api graphql -f query="$q"', "gh api graphql -f query=$q", "PowerShell"),
            ('gh api graphql -f query="$(Get-Content write.graphql)"',
             "gh api graphql -f query=$", "PowerShell"),
            ("gh pr $verb 1", "gh pr $verb", "PowerShell"),
            ("& $git reset --hard", "git reset", "PowerShell"),
            ("gh pr @a", "gh pr $a", "PowerShell"),
            ("cmd /c gh pr %V% 1", "gh pr $"),
        )
        for case in refused:
            cmd, what = case[:2]
            self.assertEqual(found(cmd, *case[2:]), what, cmd)
        passes = (
            "gh api graphql -f query='{ viewer { login } }'",
            "gh api graphql -f query='query($n: Int!) { a(first: $n) { b } }' -F n=3",
            'gh api graphql -f query="{ viewer { login } }" -F owner="$O"',
            'gh api graphql -f query="query(\\$n: Int!) { a(first: \\$n) { b } }"',
            'gh pr view "$N" --json title',
            'gh api "repos/$R/pulls/$N/comments" --jq ".[].body"',
            'gh api repos/o/r/pulls -H "Authorization: $T"',
            "gh api 'repos/o/r/pulls?state=open'",
            "gh api repos/o/r/pulls?state=open --jq .[].number",
            'git -C "$D" log --oneline',
            'git log "$BASE..$HEAD"',
            'git show "$SHA":README.md',
            'git diff "$BASE"...HEAD -- "*.py"',
            'git worktree add --detach "$DIR" "$SHA"',
            'git branch --contains "$SHA"',
            "git fetch origin +refs/heads/$B:refs/remotes/origin/$B",
            'git tag --contains "$SHA"',
            '"$PY" -m unittest discover',
            "echo $(git status)",
            "gh api graphql -f query='{ viewer { login } }'",
        )
        for cmd in passes:
            self.assertIsNone(found(cmd), cmd)
        for cmd in ("gh api graphql -f query='{ viewer { login } }'", 'gh pr view $n',
                    "git log $base"):
            self.assertIsNone(found(cmd, "PowerShell"), cmd)
        self.assertIsNone(found("git $s --hard", cwd=self.scratch), "scope still decides")
        text = scan_guard.denial("reviewer", scan_guard.refused(self.data("gh pr $v 1")))
        self.assertIn("`gh pr $v`: part of it is a shell expansion", text)
        self.assertIn("single quotes keep text as it is", text)

    def test_a_change_in_a_named_users_home_is_refused(self):
        """1.0.3 fix round: for the read-only guard `~user` stays unknown even where it resolves
        (an existing user, the user's own name), so a change there is refused."""
        real = os.path.expanduser

        def expand(path):
            return SL(self.scratch) + path[len("~tester"):] if path.startswith("~tester")                 else real(path)

        with mock.patch.object(scan_guard.os.path, "expanduser", side_effect=expand):
            for cmd in ("cd ~tester/x && git reset --hard", "cd ~tester && git checkout main",
                        "cd ~nobody/x && git reset --hard"):
                self.assertIsNotNone(scan_guard.refused(self.data(cmd, cwd=self.scratch)), cmd)
            self.assertIsNone(scan_guard.refused(self.data("cd ~tester && git status",
                                                           cwd=self.scratch)))

    def test_a_change_in_a_folder_that_cant_be_told_is_refused(self):
        """B1: a change whose folder (-C, --work-tree, --git-dir, a cd before it) holds an
        expansion or can't be resolved may be the checkout; a read there, and a change in a
        named folder outside the checkout, pass."""
        home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(home, "x"))
        with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home}):
            for cmd in ('git -C "$d" reset --hard', "git -C $d reset --hard",
                        "d=.; git -C $d checkout main", 'cd "$d" && git reset --hard',
                        "cd $(git rev-parse --show-toplevel) && git checkout main",
                        'git --work-tree="$w" checkout main', "git --git-dir=$g reset --hard",
                        'sh -c "git -C $d reset --hard"', "cd ~nobody/x && git reset --hard"):
                self.assertIsNotNone(scan_guard.refused(self.data(cmd)), cmd)
            for cmd in ('git -C "$wt" log', "cd $d && git status", 'git -C "$d" diff HEAD~1',
                        "cd ~/x && git reset --hard",
                        "git -C %s checkout x" % SL(self.scratch),
                        "cd %s && git commit -m x" % SL(self.scratch)):
                self.assertIsNone(scan_guard.refused(self.data(cmd)), cmd)
        text = scan_guard.denial("reviewer", scan_guard.refused(self.data(
            "cd $X && git reset --hard")))
        self.assertIn("the folder it works in can't be told here", text)
        text = scan_guard.denial("reviewer", scan_guard.refused(self.data(
            'git -C "$d" reset --hard')))
        self.assertIn("`git reset (folder: $d)`: part of it is a shell expansion", text)

    def test_gh_repository_is_compared_with_the_remotes(self):
        """B2: `-R`/`--repo` naming the checkout's own repository (any form a remote or gh
        writes) or one that can't be told counts as the session's; another one passes."""
        def gh(cmd):
            return scan_guard.refused(self.data(cmd))
        self.assertIsNotNone(gh("gh pr merge 1 -R other/repo"), "no remote: can't tell")
        with open(os.path.join(self.checkout, ".git", "config"), "w", encoding="utf-8") as fh:
            fh.write('[core]\n\tbare = false\n[remote "origin"]\n'
                     '\turl = git@github.com:Owner/Name.git\n'
                     '\tfetch = +refs/heads/*:refs/remotes/origin/*\n'
                     '[branch "main"]\n\tremote = origin\n')
        for repo in ("owner/name", "OWNER/Name", "github.com/owner/name",
                     "https://github.com/owner/name", "https://github.com/Owner/Name.git",
                     "ssh://git@github.com:22/owner/name", '"$R"', "x"):
            for cmd in ("gh pr merge 1 -R %s", "gh pr comment 1 --repo %s -b hi",
                        "gh pr merge 1 --repo=%s", "gh issue comment 1 -R%s -b hi"):
                self.assertIsNotNone(gh(cmd % repo), cmd % repo)
        self.assertIsNotNone(gh("gh pr merge 1 -R other/x -R owner/name"), "the last -R counts")
        self.assertIsNone(gh("gh pr merge 1 -R owner/name -R other/x"), "the last -R counts")
        for cmd in ("gh pr merge 1 -R other/name", "gh pr merge 1 -R owner/other",
                    "gh pr merge 1 --repo https://gitlab.example/owner/name",
                    "gh pr view 1 -R owner/name", "gh issue list --repo owner/name"):
            self.assertIsNone(gh(cmd), cmd)
        self.assertEqual(scan_guard.repo_key("git@github.com:o/r.git"), ("github.com", "o", "r"))
        self.assertIsNone(scan_guard.repo_key("name"))

    def test_more_changes_are_refused(self):
        """N1: index and config writes, a fetch into a local branch, an alias from `-c`, and gh
        verbs that change an issue, a release or a pull request's state."""
        refused = ("git add -A", "git rm a.py", "git mv a b", "git checkout-index -a -f",
                   "git read-tree HEAD", "git symbolic-ref HEAD refs/heads/x",
                   "git symbolic-ref -d HEAD", "git config user.name x", "git config --unset a.b",
                   "git config set a.b c", "git -c alias.x=reset x --hard",
                   "git -c $C x", "git fetch origin main:main", "git fetch . HEAD:main",
                   "git fetch origin +refs/heads/a:refs/heads/a", 'git fetch origin "$S"',
                   "gh pr ready 1", "gh pr reopen 1", "gh pr lock 1", "gh issue comment 1 -b x",
                   "gh issue create -t x", "gh issue edit 1", "gh issue close 1",
                   "gh release create v1", "gh release edit v1", "gh release delete v1",
                   "gh issue $v 1", "git bisect start HEAD HEAD~3", "git bisect reset",
                   "git sparse-checkout set x", "git submodule update --init",
                   "git submodule foreach git reset --hard", "git remote add x u",
                   "git remote remove x", "git remote set-url origin x", "git notes add -m x",
                   "git notes $N", "git update-index --assume-unchanged x",
                   'echo "a <<X\nb"\ngit reset --hard')
        for cmd in refused:
            self.assertIsNotNone(scan_guard.refused(self.data(cmd)), cmd)
        passes = ("git symbolic-ref HEAD", "git symbolic-ref --short HEAD", "git config a.b",
                  "git config --get a.b", "git config --list", "git config -l",
                  "git config get a.b", "git config --get-regexp 'remote[.].*[.]url'",
                  "git fetch origin", "git fetch origin main",
                  "git fetch origin +refs/heads/main:refs/remotes/origin/main",
                  "git -c core.pager=cat log", "git -c alias.x=reset log",
                  "gh issue view 1", "gh issue list", "gh release view v1", "gh pr checks 1",
                  "git bisect log", "git sparse-checkout list", "git submodule status",
                  "git submodule", "git remote -v", "git remote show origin",
                  "git remote get-url origin", "git notes list", "git notes show HEAD")
        for cmd in passes:
            self.assertIsNone(scan_guard.refused(self.data(cmd)), cmd)
        for cmd in refused[:3]:
            self.assertIsNone(scan_guard.refused(self.data(cmd, cwd=self.scratch)), cmd)

    def setUp_files(self):
        for name, text in (("read.graphql", "query Q {\n  viewer { login }\n}\n"),
                           ("write.graphql", "# add one\nmutation {\n  addStar { x }\n}\n")):
            with open(os.path.join(self.checkout, name), "w", encoding="utf-8") as fh:
                fh.write(text)

    def test_scope(self):
        self.assertIsNotNone(scan_guard.refused(self.data("git commit -m x")))
        self.assertIsNone(scan_guard.refused(self.data("git commit -m x", cwd=self.scratch)))
        self.assertIsNone(scan_guard.refused(self.data("git commit -m x",
                                                       "manager-plugin:worker")))
        no_agent = self.data("git commit -m x")
        del no_agent["agent_type"], no_agent["agent_id"]
        self.assertIsNone(scan_guard.refused(no_agent))
        self.assertEqual(scan_guard.refused(self.data("cd $X && git reset --hard",
                                                      cwd=self.scratch)),
                         ("git reset (folder: unknown)", self.checkout),
                         "a change in a folder that can't be told: refused")
        self.assertIsNone(scan_guard.refused(self.data("cd $X && git log", cwd=self.scratch)),
                          "a read in a folder that can't be told: passes")
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": ""}):
            self.assertIsNotNone(scan_guard.refused(self.data("git commit -m x")),
                                 "no project folder: the cwd's checkout")

    @unittest.skipUnless(os.name == "nt", "Git Bash drive paths: Windows only")
    def test_git_bash_drive_paths(self):
        drive, rest = os.path.splitdrive(self.checkout)
        bash = "/%s%s" % (drive[0].lower(), rest.replace(os.sep, "/"))
        self.assertTrue(os.path.samefile(scan_guard.local_dir(bash), self.checkout))
        self.assertIsNotNone(scan_guard.refused(self.data("git -C %s checkout x" % bash,
                                                          cwd=self.scratch)))
        self.assertIsNotNone(scan_guard.refused(self.data("cd /cygdrive%s && git stash" % bash,
                                                          cwd=self.scratch)))


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(portability.rmtree, self.tmp)
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(self.state)
        self.root = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(self.root, ".git"))
        os.makedirs(os.path.join(self.root, "src"))
        self.env = dict(os.environ, TMPDIR=self.state, TEMP=self.state, TMP=self.state,
                        PYTHONDONTWRITEBYTECODE="1", HOME=FAKE_HOME, CLAUDE_PLUGIN_ROOT=PLUGIN)
        self.env.pop("USERPROFILE", None)
        self.session = "s1"

    def data(self, tool, cwd=None, **tool_input):
        return json.dumps({"session_id": self.session, "transcript_path": "/t/s.jsonl",
                           "cwd": cwd or self.root, "hook_event_name": "PreToolUse",
                           "tool_name": tool, "tool_input": tool_input})

    def run_sh(self, script, data, env=None, args=(), sh="sh"):
        p = subprocess.run([sh, script] + list(args), input=data.encode(), capture_output=True,
                           env=env or self.env)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def guard(self, tool, **kw):
        return self.run_sh(GUARD, self.data(tool, **kw))

    def expected(self, name, path):
        top = self.root.replace("\\", "/")
        code = os.path.join(PLUGIN, "skills", "code-map", "scripts", "codemap.py")
        skill = os.path.join(PLUGIN, "skills", "self-training-skills", "scripts", "skilltrain.py")
        return ('manager-plugin: scan refused (`%s` over `%s`): a recursive scan of a filesystem, '
                'drive or home root can run for hours and exhaust memory. Code map: `%s "%s" '
                'query <term> --root "%s"`; skill files: `%s "%s" query "%s" -- <term>`; or '
                'search only the repository: `rg <term> "%s"` or `find "%s" -name <x>` (prefix '
                '`timeout 120` for a long one). Never search for these scripts: their paths come '
                'here and at session and agent start.'
                % (name, path, PY, SL(code), top, PY, SL(skill), top, top, top))

    @needs_sh
    def test_block_message(self):
        code, out, err = self.guard("Bash", command="find / -name codemap.py -path '*manager*'")
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.strip(), self.expected("find", "/"))
        code, out, err = self.guard("PowerShell", command="Get-ChildItem C:\\ -Recurse")
        self.assertEqual(code, 2)
        self.assertEqual(err.strip(), self.expected("get-childitem", "C:\\"))
        code, _, err = self.guard("Glob", pattern="/**/codemap.py")
        self.assertEqual(code, 2)
        self.assertEqual(err.strip(), self.expected("Glob", "/"))

    @needs_sh
    def test_block_message_without_a_plugin_root(self):
        self.env["CLAUDE_PLUGIN_ROOT"] = os.path.join(self.tmp, "missing")
        code, _, err = self.guard("Bash", command="find / -name x")
        self.assertEqual(code, 2)
        self.assertIn("Code map: the `manager-plugin:code-map` skill's `query <term>`; skill "
                      "files: the `manager-plugin:self-training-skills` skill's `skilltrain.py "
                      "query <repo root> -- <term>`;", err)
        self.assertTrue(err.strip().endswith(
            "Never search for these scripts: their paths come at session and agent start."), err)
        self.assertNotIn("come here", err)

    @needs_sh
    def test_block_message_outside_a_repository(self):
        code, _, err = self.guard("Bash", cwd="/", command="find . -name x")
        self.assertEqual(code, 2)
        self.assertIn("`rg <term> <repo path>` or `find <repo path> -name <x>`", err)
        self.assertIn('query <repo root> -- <term>', err)

    @needs_sh
    def test_wrapped_and_root_cases_through_the_hook(self):
        for cmd in ('bash -c "find / -name x"', "cmd //c dir //s C:\\\\", "echo $(ls -R ~)",
                    "find C:\\ -name x", "du -sh /c/"):
            self.assertEqual(self.guard("Bash", command=cmd)[0], 2, cmd)
        self.assertEqual(self.guard("Grep", cwd="/", pattern="x")[0], 2)
        for cmd in ("find . -name x", "ls -la /", "echo hi"):
            self.assertEqual(self.guard("Bash", command=cmd)[0], 0, cmd)

    @needs_sh
    def test_timeout_hint_once(self):
        code, out, err = self.guard("Bash", command="find . -name x")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), {"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "additionalContext": "manager-plugin: long recursive scans: prefix `timeout 120`."}})
        self.assertNotIn("permissionDecision", out)
        for cmd in ("find . -name x", "rg foo src", "grep -r foo ."):
            self.assertEqual(self.guard("Bash", command=cmd), (0, "", ""), "once per session")
        self.session = "s2"
        for cmd in ("timeout 120 find . -name x", "timeout -k 5 60 rg foo", "ls -la", "echo find",
                    "grep foo README.md", "find . -maxdepth 1"):
            self.assertEqual(self.guard("Bash", command=cmd), (0, "", ""), cmd)
        self.assertEqual(self.guard("PowerShell", command="gci -Recurse src"), (0, "", ""))
        self.assertEqual(self.guard("Grep", pattern="x"), (0, "", ""))
        self.assertIn("timeout 120", self.guard("Bash", command="ls -R src")[1])
        self.assertEqual(self.guard("Bash", command="du -sh src"), (0, "", ""))

    @needs_sh
    def test_hint_ignores_search_nudge_off(self):
        with open(os.path.join(self.root, ".codemap.json"), "w", encoding="utf-8") as fh:
            fh.write('{"map": "map.md", "search_nudge": false}\n')
        self.assertEqual(self.guard("Bash", command="find / -name x")[0], 2, "no off switch")

    def nopy_env(self, tools=("cat", "grep")):
        bin_dir = os.path.join(self.tmp, "bin")
        os.makedirs(bin_dir, exist_ok=True)
        for t in tools:
            path = shutil.which(t)
            if path and not os.path.exists(os.path.join(bin_dir, t)):
                portability.symlink(self, path, os.path.join(bin_dir, t))
        return dict(self.env, PATH=bin_dir)

    @unittest.skipUnless(os.path.exists("/bin/sh") and hasattr(os, "symlink")
                         and shutil.which("cat") and shutil.which("grep"), "POSIX, cat, grep")
    def test_fallback_without_python(self):
        env = self.nopy_env()
        msg = ("manager-plugin: scan refused: a find over a filesystem root, drive root or home "
               "folder can run for hours and exhaust memory; search only the repository "
               "instead: `rg <term> <repo path>` or `find <repo path> -name <x>` (`timeout 120` "
               "in front of a long one).")
        for cmd in ("find / -name x", "find /", "find -L / -name x", "find -H -- / -name x",
                    "find C:\\ -name x", "find C:\\\\ -name x", "find c: -name x",
                    "find C:/ -name x", "find /c/ -name x", "find /cygdrive/c -name x",
                    "find /mnt/c -name x", "find ~ -name x", "find ~/ -name x",
                    "find $HOME -name x", "find ${HOME} -name x", 'find "$HOME" -name x',
                    "find /home -name x", "find /Users", "find /root -name x",
                    "find 'C:\\Users' -name x", "cd x && find / -name x"):
            code, out, err = self.run_sh(GUARD, self.data("Bash", command=cmd), env, sh="/bin/sh")
            self.assertEqual((code, err.strip()), (2, msg), cmd)
        for cmd in ("find . -name x", "find /home/u/proj -name x", "find ~/proj",
                    "find ~/.claude/plugins -name codemap.py", "find . /", "ls -R /",
                    "rg foo /", "find /tmp", "echo hi"):
            code, out, err = self.run_sh(GUARD, self.data("Bash", command=cmd), env, sh="/bin/sh")
            self.assertEqual((code, out, err), (0, "", ""), cmd)
        code, _, _ = self.run_sh(GUARD, self.data("Grep", cwd="/", pattern="x"), env, sh="/bin/sh")
        self.assertEqual(code, 0, "no Python: Glob and Grep fail open")
        compact = json.dumps(json.loads(self.data("Bash", command="find / -name x")),
                             separators=(",", ":"))
        self.assertEqual(self.run_sh(GUARD, compact, env, sh="/bin/sh")[0], 2, "no spaces")
        for tool, cmd in (("PowerShell", 'tasklist | find /i "py"'), ("PowerShell", "find /"),
                          ("Bash", "echo find / x"), ("Bash", 'echo "find / -x"'),
                          ("Bash", "grep -n 'find /' notes")):
            for sep in ((", ", ": "), (",", ":")):
                data = json.dumps(json.loads(self.data(tool, command=cmd)), separators=sep)
                self.assertEqual(self.run_sh(GUARD, data, env, sh="/bin/sh"), (0, "", ""),
                                 (tool, cmd))
        for sep in ((", ", ": "), (",", ":")):
            data = json.dumps({"session_id": "s", "cwd": "/x", "tool_name": "Bash",
                               "tool_input": {"command": "rg foo src",
                                              "description": "not a find / scan"}},
                              separators=sep)
            self.assertEqual(self.run_sh(GUARD, data, env, sh="/bin/sh"), (0, "", ""),
                             "the description field is never matched")
        for cmd in ("cd x && find / -name x", "echo $(find / -name x)", "a; find ~ -name x",
                    "echo x |find / -name x"):
            code, _, _ = self.run_sh(GUARD, self.data("Bash", command=cmd), env, sh="/bin/sh")
            self.assertEqual(code, 2, cmd)
        env = self.nopy_env(())
        env["PATH"] = os.path.join(self.tmp, "empty")
        code, _, _ = self.run_sh(GUARD, self.data("Bash", command="find / -name x"), env,
                                 sh="/bin/sh")
        self.assertEqual(code, 0, "no grep either: fail open")

    @needs_sh
    def test_nudge_state_not_used_by_a_refused_command(self):
        with open(os.path.join(self.root, ".codemap.json"), "w", encoding="utf-8") as fh:
            fh.write('{"map": "map.md"}\n')
        open(os.path.join(self.root, "src", "a.py"), "w", encoding="utf-8").close()
        cmd = "find / -name x; grep -r foo ."  # refused, and broad for the nudge
        self.assertEqual(self.run_sh(GUARD, self.data("Bash", command=cmd))[0], 2)
        self.assertEqual(self.run_sh(NUDGE, self.data("Bash", command=cmd))[0], 0)
        code, _, err = self.run_sh(NUDGE, self.data("Bash", command="grep -r foo ."))
        self.assertEqual(code, 2, "the nudge's block is still there")
        self.assertIn("map first", err)
        # Without the guard's predicate the nudge would have used its block on that command.
        self.session = "s3"
        data = json.loads(self.data("Bash", command=cmd))
        env = {"TMPDIR": self.state, "TEMP": self.state, "TMP": self.state}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(scan_guard, "refused", return_value=None):
            self.assertEqual(search_nudge.run(data), 2)

    def start(self, event="SubagentStart", cwd=None, env=None):
        data = json.dumps({"session_id": "s", "cwd": cwd or self.root, "hook_event_name": event,
                           "agent_id": "a1", "agent_type": "manager-plugin:worker"})
        code, out, err = self.run_sh(PATHS, data, env=env, args=[event])
        self.assertEqual((code, err), (0, ""))
        return json.loads(out)["hookSpecificOutput"] if out else None

    def start_line(self):
        top = self.root.replace("\\", "/")
        code = os.path.join(PLUGIN, "skills", "code-map", "scripts", "codemap.py")
        skill = os.path.join(PLUGIN, "skills", "self-training-skills", "scripts", "skilltrain.py")
        return ('manager-plugin: the plugin\'s scripts, runnable as given (never search the disk '
                'for these): code map `%s "%s" query <term> --root "%s"`; skill files '
                '`%s "%s" query "%s" -- <term>`.' % (PY, SL(code), top, PY, SL(skill), top))

    @needs_sh
    def test_start_line_needs_the_condition(self):
        self.assertIsNone(self.start(), "a repository without the plugin's marks")
        self.assertIsNone(self.start("SessionStart"))
        self.assertIsNone(self.start(cwd=self.tmp), "no repository")

    @needs_sh
    def test_start_line_with_a_codemap_config(self):
        open(os.path.join(self.root, ".codemap.json"), "w", encoding="utf-8").close()
        for event in ("SubagentStart", "SessionStart"):
            out = self.start(event, cwd=os.path.join(self.root, "src"))
            self.assertEqual(out, {"hookEventName": event, "additionalContext": self.start_line()})
        self.env["CLAUDE_PLUGIN_ROOT"] = os.path.join(self.tmp, "missing")
        self.assertIsNone(self.start(), "no runnable command: nothing to say")

    @needs_sh
    def test_start_line_with_a_rules_marker_or_a_marked_skill(self):
        path = os.path.join(self.root, "CLAUDE.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# x\n<!-- manager-plugin:code-map:begin v2 (managed by the code-map skill)"
                     " -->\n")
        self.assertEqual(self.start()["additionalContext"], self.start_line())
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("- use skilltrain <!-- manager-plugin:self-training-skills -->\n")
        self.assertEqual(self.start()["additionalContext"], self.start_line())
        os.remove(path)
        self.assertIsNone(self.start())
        skill = os.path.join(self.root, ".claude", "skills", "deploy")
        os.makedirs(skill)
        with open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8") as fh:
            fh.write("---\nname: deploy\ndescription: x\n---\n<!-- self-training-skill v1 -->\n")
        self.assertEqual(self.start()["additionalContext"], self.start_line())

    @needs_sh
    def test_start_line_without_git_finds_the_config(self):
        shutil.rmtree(os.path.join(self.root, ".git"))
        open(os.path.join(self.root, ".codemap.json"), "w", encoding="utf-8").close()
        out = self.start(cwd=os.path.join(self.root, "src"))
        self.assertEqual(out["additionalContext"], self.start_line())

    def mark(self, top):
        os.makedirs(os.path.join(top, ".git"), exist_ok=True)
        open(os.path.join(top, ".codemap.json"), "w", encoding="utf-8").close()

    @needs_sh
    def test_start_line_above_the_repository(self):
        above = self.tmp  # holds `repo` (and `state`, no repository)
        self.assertIsNone(self.start("SessionStart", cwd=above), "an unmarked repository below")
        self.mark(self.root)
        self.assertEqual(self.start("SessionStart", cwd=above)["additionalContext"],
                         self.start_line(), "one marked repository below: its line")
        if hasattr(os, "symlink"):
            portability.symlink(self, self.root, os.path.join(above, "linked"))
            self.assertEqual(self.start(cwd=above)["additionalContext"], self.start_line(),
                             "a symlinked folder is skipped")
        second = os.path.join(above, "second")
        self.mark(second)
        line = self.start(cwd=above)["additionalContext"]
        one = self.start_line()
        top = self.root.replace("\\", "/")
        uses = one[one.index("code map"):-1]
        self.assertTrue(line.startswith(
            "manager-plugin: the plugin's scripts, runnable as given (never search the disk for "
            "these), for the 2 repositories below this folder that use the plugin (cd into the "
            "repository you work on): `repo`: %s; `second`: " % uses), line)
        self.assertIn('--root "%s"' % second.replace("\\", "/"), line)
        self.assertIn('--root "%s"' % top, line)
        for name in ("third", "fourth", "fifth"):
            self.mark(os.path.join(above, name))
        line = self.start(cwd=above)["additionalContext"]
        self.assertIn("for the 5 repositories below", line)
        self.assertTrue(line.endswith(" and 2 more."), line[-80:])
        self.assertEqual(line.count("code map `"), 3)
        self.assertIsNone(self.start(cwd=self.state), "no repository at or below")
        deeper = os.path.join(self.tmp, "a", "b")
        os.makedirs(deeper)
        self.mark(os.path.join(deeper, "repo"))
        self.assertIsNone(self.start(cwd=os.path.join(self.tmp, "a")), "two levels down: no")

    def test_repos_below_is_bounded(self):
        import time
        many = os.path.join(self.tmp, "many")
        for i in range(210):
            os.makedirs(os.path.join(many, "d%03d" % i, ".git"))
        os.makedirs(os.path.join(many, ".hidden", ".git"))
        start = time.monotonic()
        found = list(search_nudge.repos_below(many))
        took = time.monotonic() - start
        self.assertEqual(len(found), 200, "at most 200 folders examined")
        self.assertFalse(any(".hidden" in f for f in found))
        self.assertLess(took, 3)
        self.assertLessEqual(len(list(search_nudge.repos_below(many, entries=50))), 50,
                             "at most `entries` directory entries listed")
        now = [0.0]
        seen = []
        for top in search_nudge.repos_below(many, clock=lambda: now[0]):
            seen.append(top)
            now[0] += 1.1  # the caller's work on each folder counts against the bound
        self.assertEqual(len(seen), 3, "nothing yielded after 3 s, the caller's time included")

    def paths_env(self):
        return mock.patch.dict(os.environ, {"CODEMAP_NUDGE_PYTHON": "python3",
                                            "CODEMAP_NUDGE_ROOT": PLUGIN})

    def test_start_line_bound_covers_the_marker_work(self):
        many = os.path.join(self.tmp, "many")
        for i in range(5):
            self.mark(os.path.join(many, "d%d" % i))
        now = [0.0]
        real = scan_guard.marked

        def slow(top):  # each folder's marker check takes 1.1 s of the 3 s bound
            now[0] += 1.1
            return real(top)

        with mock.patch.object(scan_guard, "marked", slow), self.paths_env():
            line = scan_guard.start_line({"cwd": many}, clock=lambda: now[0])
        self.assertIn("for the 3 repositories below", line)

    @unittest.skipIf(os.name == "nt", "Windows folder names hold no control characters")
    def test_start_line_skips_a_repository_below_it_cant_quote(self):
        above = os.path.join(self.tmp, "above")
        self.mark(os.path.join(above, "bad\x01name"))
        with self.paths_env():
            self.assertIsNone(scan_guard.start_line({"cwd": above}))
            self.mark(os.path.join(above, "good"))
            line = scan_guard.start_line({"cwd": above})
        self.assertTrue(line.startswith("manager-plugin: the plugin's scripts, runnable as given "
                                        "(never search the disk for these): "), line)
        self.assertNotIn("bad", line)

    def compact(self, transcript, source="compact", event="SessionStart", session="s",
                cwd=None):
        """agent-paths.sh's additionalContext for a session start, or None."""
        data = json.dumps({"session_id": session, "transcript_path": transcript,
                           "cwd": cwd or self.root, "hook_event_name": event, "source": source})
        code, out, err = self.run_sh(PATHS, data, args=[event])
        self.assertEqual((code, err), (0, ""))
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else None

    def recall_transcript(self, *lines, name="t s.jsonl"):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(line + "\n" for line in lines))
        return path

    def recall_line(self, transcript):
        script = os.path.join(PLUGIN, "skills", "manager", "scripts", "recall.py")
        return ('manager-plugin: this session was compacted. To recover one exact detail the '
                'summary lost (an error line, an owner quote, a SHA), run `%s "%s" "%s" '
                '"<exact text>"` (newest matches first; `--max 20` for more). Search one detail '
                'at a time. Never grep, Read or open the transcript, even when recall finds '
                'nothing or a summary names its path; on no match, try another exact phrase '
                'or ask the user.'
                % (PY, SL(script), SL(transcript)))

    @needs_sh
    def test_recall_line_after_a_compaction_under_each_gate(self):
        plain = self.recall_transcript(json.dumps({"type": "user", "message": {"content": "hi"}}))
        sent = self.recall_transcript(
            json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Agent",
                 "input": {"subagent_type": "manager-plugin:worker"}}]}}), name="d.jsonl")
        other = self.recall_transcript(
            json.dumps({"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Agent",
                 "input": {"subagent_type": "general-purpose"}}]}}), name="g.jsonl")
        self.assertIsNone(self.compact(plain), "no gate: an unmarked repository, no run")
        self.assertIsNone(self.compact(other), "a general-purpose dispatch is no gate")
        # gate: the transcript dispatched a plugin agent
        line = self.recall_line(sent)
        self.assertEqual(self.compact(sent), line)
        self.assertLess(len(line), 600)
        for source in ("startup", "resume", "clear"):
            self.assertIsNone(self.compact(sent, source=source), source)
        self.assertIsNone(self.compact(sent, event="SubagentStart"))
        self.assertIsNone(self.compact(os.path.join(self.tmp, "none.jsonl")))
        self.assertIsNone(self.compact(self.tmp), "a folder")
        # gate: a manager-run marker for this session
        home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(home, ".claude", "manager-runs", "active"))
        open(os.path.join(home, ".claude", "manager-runs", "active", "s"), "w").close()
        self.env["HOME"] = home
        self.assertEqual(self.compact(plain), self.recall_line(plain))
        self.assertIsNone(self.compact(plain, session="other"), "another session's marker")
        self.assertIsNone(self.compact(plain, source="resume"))
        self.env["HOME"] = FAKE_HOME
        # gate: a repository that uses the plugin; the paths line stays first and unchanged
        open(os.path.join(self.root, ".codemap.json"), "w", encoding="utf-8").close()
        self.assertEqual(self.compact(plain), self.start_line() + "\n" + self.recall_line(plain))
        for source in ("startup", "resume", "clear"):
            self.assertEqual(self.compact(plain, source=source), self.start_line(), source)
        self.env["CLAUDE_PLUGIN_ROOT"] = os.path.join(self.tmp, "missing")
        self.assertIsNone(self.compact(plain), "no runnable command: nothing to say")

    def test_recall_line_quotes_the_transcript_path(self):
        odd = os.path.join(self.tmp, "a `b` $c")
        os.makedirs(odd)
        path = self.recall_transcript('{"subagent_type": "manager-plugin:reviewer"}',
                                      name=os.path.join(odd, "t.jsonl"))
        with self.paths_env():
            line = scan_guard.recall_line({"source": "compact", "transcript_path": path,
                                           "hook_event_name": "SessionStart"}, False)
        quoted = search_nudge.quote_path(path, os.name == "nt")
        self.assertIn('/recall.py" %s "<exact text>"`' % quoted, line)
        self.assertIn("\\`b\\` \\$c", quoted)
        self.assertNotIn("\\t.jsonl", line, "a Windows path is printed with forward slashes")
        with self.paths_env():
            self.assertIsNone(scan_guard.recall_line(
                {"source": "compact", "transcript_path": path, "agent_id": "a1"}, True))
            self.assertIsNone(scan_guard.recall_line(
                {"source": "compact", "transcript_path": path,
                 "hook_event_name": "SubagentStart"}, True))

    def test_hook_entries(self):
        with open(os.path.join(HERE, "hooks.json"), encoding="utf-8") as fh:
            hooks = json.load(fh)["hooks"]
        guard = [e for e in hooks["PreToolUse"] if "tool-checks.sh" in e["hooks"][0]["command"]]
        self.assertEqual(len(guard), 1)
        self.assertEqual(set(guard[0]["matcher"].split("|")), {"Bash", "PowerShell", "Glob", "Grep"})
        sub = hooks["SubagentStart"]
        self.assertEqual(len(sub), 1)
        self.assertNotIn("matcher", sub[0], "every agent type")
        start = [e for e in hooks["SessionStart"] if "agent-paths.sh" in e["hooks"][0]["command"]]
        self.assertEqual(len(start), 1)
        self.assertEqual(set(start[0]["matcher"].split("|")),
                         {"startup", "resume", "clear", "compact"})
        for entry, event in ((guard[0], None), (sub[0], "SubagentStart"),
                             (start[0], "SessionStart")):
            hook = entry["hooks"][0]
            self.assertEqual(hook.get("onFailure"), "continue")
            if event:
                self.assertEqual(hook["command"],
                                 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/agent-paths.sh" ' + event)


if __name__ == "__main__":
    unittest.main()
