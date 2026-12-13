#!/usr/bin/env python3
"""scan_guard: refuse whole-disk scans, and hand every session and subagent the plugin's paths.

PreToolUse check on Bash, PowerShell, Glob and Grep (the scan check of hooks/tool-checks.sh). A
command that recursively scans a filesystem root, a drive root or the home folder (`find /`,
`ls -R C:\\`, `du ~`, `grep -r x /`, `rg x $HOME`, `Get-ChildItem C:\\ -Recurse`, `cmd /c dir /s C:\\`, also in
`bash -c`, `eval`, `powershell -Command`, a decoded `-EncodedCommand`, `iex`, pipes, chains,
subshells, `$( )` and backticks; here-document bodies are text, whatever they are fed to; a
scan with no path, or with `.`, when the cwd is such a root; Glob or Grep there) is refused:
exit 2, one line naming the code map's and skilltrain's runnable commands and a search limited
to the repository.
Why: such a scan can run for hours and exhaust memory, and an agent that doesn't know where
`codemap.py` is tends to look for it with exactly such a scan. It has no off switch, and
`"search_nudge": false` doesn't touch it. Everything else passes; a command it can't parse (an
unbalanced quote) gets only a conservative token check (`find` on a root); any error allows. Hooks
fire for tool calls inside subagents too (the input then carries `agent_id`).

Read-only guard, an accident guard (a cooperative reviewer or researcher changing the session's
shared checkout or its pull request by mistake), not a security boundary: in a call of the plugin's
reviewer or researcher (input `agent_type` `manager-plugin:reviewer` or
`manager-plugin:researcher`), a git command in GIT_CHANGES (stash list/show, a tag listing and
`apply --check/--stat/--numstat/--summary` pass), GIT_READ_VERBS other than the listed reads,
GIT_WRITE_VERBS, `symbolic-ref` with a value, a `config` write, a `fetch` into a local branch,
`branch -d/-D/-f/-m`, `worktree remove --force`, a non-builtin subcommand after `-c alias.*`, and
for the researcher `worktree add`, is refused when its target (the `-C` path,
`--work-tree`/`--git-dir`, else the folder after `cd`, else the input `cwd`) is in the session
checkout (the repository of CLAUDE_PROJECT_DIR) or can't be told (an expansion, a path it can't
resolve); a read there, a separate worktree or a scratch repository passes. So is a gh call in
GH_CHANGES or one that posts through `gh api` (a method other than GET or HEAD, or fields; for
`gh api graphql` a `mutation` operation, or a query it can't read: `@-`, an unreadable `@file`,
`--input`), unless the last `-R`/`--repo` names a repository none of the checkout's remotes is
(other_repo). A word the shell expands (mark_bash, mark_ps, mark_cmd) counts as unseen where it
could turn a read into a change (readonly_marked). Git's global options are skipped, `--help`
passes, `git.exe`, full paths and upper case count as git. The refusal names the allowed route.
Known gaps: a command substitution in an unquoted here-document body (bodies stay text), a same-line
quoted `<<X`, GIT_DIR/GIT_WORK_TREE, `cd -`, ref, config and remote changes from a linked worktree
of the session repository, unlisted verbs.

For an allowed recursive scan in Bash (find, grep -r, rg, ls -R, du, tree) that isn't under
`timeout`, it prints once per session (each subagent counts as its own) a non-blocking
additionalContext: prefix `timeout 120`. The state is the search nudge's marker file, own key.

`scan_guard.py start` is the SessionStart and SubagentStart hook (hooks/agent-paths.sh): in a
repository with a `.codemap.json`, a manager-plugin rules marker in AGENTS.md or CLAUDE.md, or a
marked self-training skill, it adds one line with the absolute `codemap.py` and `skilltrain.py`
commands to the session's or the subagent's context; elsewhere it prints nothing. After a
compaction (SessionStart, source `compact`), with a readable transcript, in such a repository,
in a manager run (its marker) or in a session that dispatched a manager-plugin agent, it adds
one more line: the runnable `recall.py` command to find one exact lost detail in the transcript.

The search nudge (search_nudge.py) imports `refused` so a command refused here doesn't use up
its once-per-session block. Output goes to stdout; the sh wrapper sends a refusal to stderr.
Standard library only (Python 3.8+); it writes nothing but the hint's marker file.
"""
import base64
import json
import os
import posixpath
import re
import shlex
import sys

import search_nudge as sn

# Roots, after norm(): lower case, forward slashes, no trailing slash ("/" is "").
ROOT_RES = [re.compile(p) for p in (r"", r"[a-z]:", r"/root", r"(?:[a-z]:)?/(?:home|users)")]
# Git Bash, Cygwin and WSL drive spellings: roots in a POSIX shell only. In PowerShell and cmd,
# `/c` is a folder of the current drive or a switch (`find /c`, `tree /f`).
POSIX_RES = [re.compile(p) for p in (
    r"/[a-z]", r"/cygdrive/[a-z]", r"/mnt/[a-z]",
    r"(?:/[a-z]|/cygdrive/[a-z]|/mnt/[a-z])/(?:home|users)")]
# find.exe and tree.com switches (`/i`, `/c`, `/f`, `/?`), dropped before the path check.
WIN_SWITCH = re.compile(r"/[A-Za-z?]+")
HOME_WORDS = {"~", "$home", "${home}", "$userprofile", "${userprofile}", "$env:userprofile",
              "${env:userprofile}", "$env:homedrive", "${env:homedrive}", "$env:systemdrive",
              "${env:systemdrive}", "%userprofile%", "%homedrive%", "%systemdrive%"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "ash"}
POWERSHELLS = {"powershell", "pwsh"}
PS_LIST = {"get-childitem", "gci", "dir", "ls"}
PS_CD = {"cd", "chdir", "set-location", "sl", "pushd", "push-location"}
# Wrappers that run the rest of the line: the words they take before it.
WRAPPERS = {"sudo": "ugCDhpRrt", "doas": "uC", "nice": "n", "env": "uCS", "nohup": "",
            "stdbuf": "ioe", "builtin": "", "xargs": "dEIiLlnPs", "ionice": "cnp",
            "busybox": "", "time": "fo", "command": "", "exec": "a"}
# powershell.exe and pwsh options that take a value (any unambiguous prefix), and aliases.
PS_VALUE_OPTS = ("executionpolicy", "windowstyle", "version", "inputformat", "outputformat",
                 "configurationname", "psconsolefile", "workingdirectory", "settingsfile",
                 "custompipename")
PS_VALUE_ALIASES = {"ep", "ex", "w", "v", "if", "of", "o", "wd"}
# A file name or wildcard as the last part of a path (`C:\codemap.py`, `C:\*.py`).
LEAF_FILE = re.compile(r"^(.*[/\\]|[A-Za-z]:)([^/\\]*[*?]|[^/\\.][^/\\]*\.[^/\\]+)$")
UP_LEVELS = re.compile(r"^(.*?)(?:[/\\]+\.\.)+[/\\]*$")
TIMED = {"find", "grep", "egrep", "fgrep", "rg", "ls", "du", "tree"}  # for the timeout hint
# A here-document opener: <<WORD, <<-WORD, <<\WORD, <<'WORD', <<"WORD" (quoted: spaces allowed).
HEREDOC = re.compile(r"<<(-?)[ \t]*\\?(?:'([^'\n]+)'|\"([^\"\n]+)\"|([A-Za-z_][\w.-]*))")
HINT = "manager-plugin: long recursive scans: prefix `timeout 120`."
MAX_DEPTH = 4
# Longer command text is not scanned (fails open): shlex and the tokenizers grow superlinearly
# on one long word (a 160 KB base64 -EncodedCommand took about 1 s, 850 KB 24 s), past a hook's
# time budget, and no hand-written scan is that long.
MAX_COMMAND = 64 * 1024
# The recall line's gates: a plain session id, and a transcript line that dispatched a plugin
# agent (as manager-run-compact.sh greps it).
RUN_ID = re.compile(r"[A-Za-z0-9_-]+\Z")
DISPATCH = re.compile(rb'"subagent_type"\s*:\s*"manager-plugin:')
# The read-only agents (input `agent_type`, absent in the main session): git and gh commands that
# change the session's shared checkout, its refs or a pull request are refused for them.
READONLY = {"manager-plugin:reviewer": "reviewer", "manager-plugin:researcher": "researcher"}
GIT_CHANGES = {"checkout", "switch", "reset", "rebase", "merge", "pull", "stash", "restore",
               "clean", "commit", "push", "cherry-pick", "revert", "am", "apply", "tag",
               "update-ref", "add", "rm", "mv", "checkout-index", "read-tree", "update-index"}
# `git tag` options that make it a listing, and ones that create, delete or sign a tag.
TAG_LISTS = {"-l", "--list", "--contains", "--no-contains", "--points-at", "--merged",
             "--no-merged"}
TAG_WRITE = {"--annotate", "--sign", "--no-sign", "--local-user", "--force", "--delete",
             "--message", "--file", "--edit", "--create-reflog", "--cleanup", "--trailer"}
# `git apply` options that turn applying off (`--apply` turns it back on).
APPLY_NO_APPLY = {"--check", "--stat", "--numstat", "--summary"}
# Subcommands refused unless their first operand is a read (None: no operand).
GIT_READ_VERBS = {"bisect": {None, "log", "view", "visualize", "help"},
                  "sparse-checkout": {"list"}, "submodule": {None, "status", "summary"},
                  "notes": {None, "list", "show", "get-ref"}}
# Subcommands refused when their first operand is one of these.
GIT_WRITE_VERBS = {"remote": {"add", "remove", "rm", "rename", "set-url", "set-head",
                              "set-branches", "prune"}}
# git's own commands (an alias can't replace one): with `-c alias.*` any other name may run any.
GIT_BUILTINS = GIT_CHANGES | {
    "branch", "worktree", "config", "symbolic-ref", "fetch", "log", "show", "diff", "status",
    "rev-parse", "rev-list", "merge-base", "ls-files", "ls-tree", "ls-remote", "cat-file",
    "blame", "grep", "describe", "shortlog", "reflog", "remote", "for-each-ref", "show-ref",
    "name-rev", "version", "help", "init", "clone", "notes", "bisect", "submodule",
    "format-patch", "range-diff", "whatchanged", "var", "count-objects", "fsck", "gc", "prune",
    "archive", "bundle", "diff-tree", "diff-files", "diff-index", "check-ignore", "check-attr",
    "hash-object", "verify-commit", "verify-tag", "cherry", "rerere", "sparse-checkout",
    "maintenance", "annotate", "show-branch", "difftool", "mergetool", "replace", "repack",
    "pack-refs", "commit-tree", "mktree", "mktag", "write-tree", "update-index", "merge-tree",
    "merge-file", "request-pull", "fast-export", "fast-import", "filter-branch"}
# git's global options that take a value (as the next word, or after `=` for the long ones).
GIT_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix",
             "--config-env"}
GH_PR = {"merge", "comment", "review", "create", "edit", "close", "checkout", "ready", "reopen",
         "lock", "unlock"}
# gh's commands whose verbs change something on GitHub (`gh pr merge`, `gh issue comment`).
GH_CHANGES = {"pr": GH_PR,
              "issue": {"comment", "create", "edit", "close", "reopen", "delete", "lock",
                        "unlock", "transfer", "pin", "unpin", "develop"},
              "release": {"create", "edit", "delete", "upload", "delete-asset"}}
GH_FIELDS = ("-f", "-F", "--field", "--raw-field", "--input")
# Options of `gh api` that take the next word as their value.
GH_API_VALUE = set(GH_FIELDS) | {"-X", "--method", "-H", "--header", "-q", "--jq", "-t",
                                 "--template", "-p", "--preview", "--hostname", "--cache"}
# Options of `git branch` that take the next word as their value.
BRANCH_VALUE = {"--contains", "--no-contains", "--merged", "--no-merged", "--points-at",
                "--format", "--sort"}


def norm(path):
    s = path.strip().replace("\\", "/").lower()
    m = re.match(r"^([a-z]):([^/].*)$", s)
    if m:  # Git Bash eats an unquoted backslash: C:\Users arrives as C:Users
        s = "%s:/%s" % m.groups()
    s = re.sub(r"/{2,}", "/", s)
    if s:
        s = posixpath.normpath(s)
    while s.endswith(("/*", "/**")) or s in ("*", "**"):
        s = s.rsplit("/", 1)[0] if "/" in s else "."
    return "" if s == "/" else s.rstrip("/")


def home_values(posix=True):
    """The literal HOME and USERPROFILE paths, unless one is itself a repository's top (a
    container with HOME=/app holding the repository: scanning it is scanning the repository).
    posix: a Windows-form home in its Git Bash, Cygwin and WSL spellings too (`/c/Users/x`)."""
    out = set()
    for var in ("HOME", "USERPROFILE"):
        v = os.environ.get(var)
        if v and (v.startswith("/") or sn.is_drive(v.replace("\\", "/") + "/")):
            top = sn.find_top(v) if os.path.isdir(v) else None
            if top and os.path.normcase(top) == os.path.normcase(os.path.abspath(v)):
                continue
            n = norm(v)
            out.add(n)
            drive = re.match(r"^([a-z]):(/.*)?$", n)
            if posix and drive:
                out.update(p + "/" + drive.group(1) + (drive.group(2) or "")
                           for p in ("", "/cygdrive", "/mnt"))
    return out


def is_root_norm(s, posix=True):
    return s in HOME_WORDS or any(r.fullmatch(s) for r in ROOT_RES) or \
        (posix and any(r.fullmatch(s) for r in POSIX_RES)) or s in home_values(posix)


def absolute(path):
    p = path.replace("\\", "/")
    return p.startswith(("/", "~", "$", "%")) or bool(re.match(r"^[A-Za-z]:", p))


def is_root(path, cwd, posix=True):
    """True if the path is one of the roots; a relative path counts from cwd (None: unknown).
    posix=False (PowerShell, cmd): the Git Bash drive spellings such as /c are no roots."""
    if not isinstance(path, str) or not path.strip():
        return False
    if is_root_norm(norm(path), posix):
        return True
    up = UP_LEVELS.match(path.strip())  # above a root is a root: `~/..`, `$HOME/..`
    if up and up.group(1) and is_root(up.group(1), cwd, posix):
        return True
    if absolute(path) or cwd is None:
        return False
    return is_root_norm(norm(sn.join(cwd, path)), posix)


def drop_heredocs(cmd):
    """The command without here-document bodies: their lines are text, never commands, whatever
    they are fed to (`bash <<EOF` included: a known gap, see TODO 21). A `<<` whose delimiter
    can't be read (`1<<2`, `<< ""`) stays as text."""
    out, ends = [], []
    for line in cmd.split("\n"):
        if ends:
            tab, word = ends[0]
            if (line.lstrip("\t") if tab else line) == word:
                ends.pop(0)
            continue
        i = 0
        while True:
            i = line.find("<<", i)
            if i < 0:
                break
            if line.startswith("<<<", i):
                i += 3
                continue
            m = HEREDOC.match(line, i)
            if not m:
                i += 2
                continue
            ends.append((m.group(1) == "-", next(g for g in m.groups()[1:] if g)))
            i = m.end()
        out.append(line)
    return "\n".join(out)


def substitutions(cmd):
    """The bodies of `$( )` and backticks inside double quotes (simple_commands splits the
    unquoted ones itself; single quotes are literal)."""
    out, quote, i, n = [], None, 0, len(cmd)
    while i < n:
        c = cmd[i]
        if quote == "'":
            quote = None if c == "'" else quote
        elif c == "\\":
            i += 1
        elif c == "'" and quote is None:
            quote = "'"
        elif c == '"':
            quote = None if quote == '"' else '"'
        elif quote == '"' and c == "$" and cmd[i + 1:i + 2] == "(":
            depth, j = 1, i + 2
            while j < n and depth:
                depth += {"(": 1, ")": -1}.get(cmd[j], 0)
                j += 1
            out.append(cmd[i + 2:j - 1])
            i = j - 1
        elif quote == '"' and c == "`":
            j = cmd.find("`", i + 1)
            if j < 0:
                break
            out.append(cmd[i + 1:j])
            i = j
        i += 1
    return out


# Marks for text the shell expands before a command reads it (the read-only guard's copy of a
# command): QUOTED an expansion inside double quotes (stays one word); SPLIT one outside quotes
# and BRACE a brace expansion (may become several words, options among them); GLOB a glob
# character outside quotes.
QUOTED, SPLIT, GLOB, BRACE = "\x01", "\x02", "\x03", "\x04"
MARKS = QUOTED + SPLIT + GLOB + BRACE


def unseen(word):
    """True when the shell may change a word before the command reads it."""
    return word is not None and any(m in word for m in MARKS)


def may_flag(word):
    """True when an expansion may turn a word into an option or into several words."""
    return word[:1] in MARKS or SPLIT in word or BRACE in word or \
        (word.startswith("-") and unseen(word))


def shown(text):
    """A marked word as the command wrote it, near enough: each expansion shown as `$`."""
    text = text.replace(GLOB, "").replace(BRACE, "")
    return text.replace(QUOTED, "$").replace(SPLIT, "$")


def closing(cmd, i):
    """The index after the `)` that closes the `(` at cmd[i]."""
    depth, j = 0, i
    while j < len(cmd):
        depth += {"(": 1, ")": -1}.get(cmd[j], 0)
        j += 1
        if depth == 0:
            break
    return j


def mark_bash(cmd):
    """The command with each expansion outside single quotes marked: `$(...)`, `${...}` and
    backticks replaced by the mark, `$name` and `$'...'` given it in place of the `$`, unquoted
    glob characters and brace expansions (`{a,b}`) prefixed by theirs."""
    out, quote, i, n = [], None, 0, len(cmd)
    while i < n:
        c, nxt = cmd[i], cmd[i + 1:i + 2]
        mark = QUOTED if quote == '"' else SPLIT
        if quote == "'":
            quote = None if c == "'" else quote
            out.append(c)
        elif c == "\\":
            out.append(cmd[i:i + 2])
            i += 1
        elif c == "'" and quote is None:
            quote = "'"
            out.append(c)
        elif c == '"':
            quote = None if quote == '"' else '"'
            out.append(c)
        elif c == "$" and nxt == "(":
            out.append(mark)
            i = closing(cmd, i + 1) - 1
        elif c == "$" and nxt == "{":
            j = cmd.find("}", i)
            out.append(mark)
            i = n - 1 if j < 0 else j
        elif c == "$" and (nxt.isalnum() or nxt == "_" or
                           (quote is None and nxt in ("'", '"') and nxt)):
            out.append(QUOTED if nxt in ("'", '"') else mark)  # the name or a quote follows
        elif c == "$" and nxt and nxt in "@*#?$!-":
            out.append(mark)
            i += 1
        elif c == "`":
            j = cmd.find("`", i + 1)
            out.append(mark)
            i = n - 1 if j < 0 else j
        elif quote is None and c in "*?[":
            out.append(GLOB + c)
        elif quote is None and c == "{" and \
                re.match(r"\{[^\s{}'\"]*(,|\.\.)[^\s{}'\"]*\}", cmd[i:]):
            out.append(BRACE + c)
        else:
            out.append(c)
        i += 1
    return "".join(out)


def mark_ps(cmd):
    """mark_bash for PowerShell: `$(...)`, `${...}`, `$name` and a splatted `@name` or `@(...)`
    outside single quotes (the backtick escapes)."""
    out, quote, i, n = [], None, 0, len(cmd)
    while i < n:
        c, nxt = cmd[i], cmd[i + 1:i + 2]
        mark = QUOTED if quote == '"' else SPLIT
        if quote == "'":
            quote = None if c == "'" else quote
            out.append(c)
        elif c == "`":
            out.append(cmd[i:i + 2])
            i += 1
        elif c == "'" and quote is None:
            quote = "'"
            out.append(c)
        elif c == '"':
            quote = None if quote == '"' else '"'
            out.append(c)
        elif c == "$" and nxt == "(":
            out.append(mark)
            i = closing(cmd, i + 1) - 1
        elif c == "$" and nxt == "{":
            j = cmd.find("}", i)
            out.append(mark)
            i = n - 1 if j < 0 else j
        elif c == "$" and (nxt.isalnum() or (nxt and nxt in "_:?$^")):
            out.append(mark)
        elif c == "@" and quote is None and (nxt.isalnum() or nxt in ("_", "(")) and nxt and \
                (i == 0 or cmd[i - 1] in " \t\r\n;|&(){}"):
            out.append(SPLIT)
            if nxt == "(":
                i = closing(cmd, i + 1) - 1
        else:
            out.append(c)
        i += 1
    return "".join(out)


def mark_cmd(text):
    """mark_bash for cmd.exe: each `%name%`, expanded before the line is read, quotes or not."""
    return re.sub(r"%[^%\s]+%", SPLIT, text)


def ps_commands(cmd):
    """[(words, after_pipe)] of a PowerShell command: quotes ' and " (backtick escapes), splits
    at ; | & ( ) { } and newlines, drops redirections and comments; `${...}` stays one word."""
    cmds, words = [], []
    word, quote, skip, pipe, i, n = None, None, False, False, 0, len(cmd)

    def flush():
        nonlocal word, skip
        if word is not None:
            if skip:
                skip = False
            else:
                words.append(word)
        word = None

    while i < n:
        c = cmd[i]
        if quote == "'":
            if c == "'" and cmd[i + 1:i + 2] == "'":
                word += "'"
                i += 1
            elif c == "'":
                quote = None
            else:
                word += c
        elif quote == '"':
            if c == "`" and i + 1 < n:
                i += 1
                word += cmd[i]
            elif c == '"':
                quote = None
            else:
                word += c
        elif c == "`" and i + 1 < n:
            i += 1
            word = (word or "") + cmd[i]
        elif c in "'\"":
            quote, word = c, word or ""
        elif c == "$" and cmd[i + 1:i + 2] == "{":
            j = cmd.find("}", i)
            j = n - 1 if j < 0 else j
            word = (word or "") + cmd[i:j + 1]
            i = j
        elif c in " \t\r":
            flush()
        elif c in "<>":
            if word is not None and word.isdigit():
                word = None
            flush()
            while i + 1 < n and cmd[i + 1] in "<>&":
                i += 1
            skip = True
        elif c in ";|&(){}\n":
            flush()
            if words:
                cmds.append((words, pipe))
            words, skip, pipe = [], False, c == "|"
        elif c == "#" and word is None:
            while i + 1 < n and cmd[i + 1] != "\n":
                i += 1
        else:
            word = (word or "") + c
        i += 1
    flush()
    if words:
        cmds.append((words, pipe))
    return cmds


def cmd_commands(text):
    """[(words, False)] of a cmd.exe command line: splits at & | ( ), quotes "...", no escapes."""
    out = []
    for part in re.split(r"[&|()]+", text):
        words = re.findall(r'"([^"]*)"|(\S+)', part)
        words = [a or b for a, b in words]
        if words:
            out.append((words, False))
    return out


class Scan:
    """What a command holds: the first refused scan, and whether an untimed scan runs."""

    def __init__(self, agent=None, project=None):
        self.refused = None  # (command, path)
        self.untimed = False
        self.agent = agent  # "reviewer" or "researcher": the read-only git and gh check runs
        self.project = project  # the session's folder (CLAUDE_PROJECT_DIR, else the input cwd)
        self.denied = None  # (git or gh command, checkout top or None for a pull request)
        self._top = False

    def top(self):
        """The top level of the session's shared checkout, None outside a repository."""
        if self._top is False:
            self._top = top_of(self.project)
        return self._top

    def check(self, name, paths, cwd, timed=False, hint=True, posix=True):
        for p in paths:
            if self.refused is None and is_root(p, cwd, posix):
                self.refused = (name, p)
        if paths and hint and not timed and name in TIMED:
            self.untimed = True


def strip_wrappers(words):
    """(words without leading keywords, assignments and wrappers such as `timeout 120`, under
    timeout)."""
    timed = False
    while words:
        w, name = words[0], sn.command_name(words[0])
        if (w in sn.PREFIXES and name not in WRAPPERS) or sn.is_assignment(w):
            words = words[1:]
        elif name == "timeout":
            words, timed = words[1:], True
            while words and words[0].startswith("-"):
                words = words[2:] if words[0] in ("-s", "-k", "--signal", "--kill-after") \
                    else words[1:]
            words = words[1:]  # the duration
        elif name in WRAPPERS:
            takes, words = WRAPPERS[name], words[1:]
            while words and (words[0].startswith("-") or sn.is_assignment(words[0])):
                a, words = words[0], words[1:]
                if name == "command" and a in ("-v", "-V"):
                    return [], timed  # a lookup: nothing runs
                if a == "--":
                    break
                if len(a) == 2 and a[1] in takes and words:
                    words = words[1:]
        else:
            break
    return words, timed


def first_operand(args):
    return next((a for a in args if not a.startswith("-")), None)


def shallow(values, keys):
    """True if one of the depth options is 0 or 1: a listing of one folder, as find's
    -maxdepth 0|1 and Get-ChildItem's -Depth 0|1."""
    return any(values.get(k, "").strip() in ("0", "1") for k in keys if values.get(k))


def leaf_dir(path, dotted=False, cwd=None):
    """The folder a path with a wildcard leaf (or, dotted=True, a dotted name that is not an
    existing folder, such as codemap.py) searches from: cmd's `dir /s C:\\codemap.py` walks all
    of C:\\, `dir /s C:\\Users\\me\\my.app` (a folder) only that folder."""
    m = LEAF_FILE.match(path)
    if not m:
        return path
    if any(c in m.group(2) for c in "*?"):
        return m.group(1)
    if dotted:
        full = expand(path)
        if full is None:
            return path  # a spelling this can't expand: taken for a folder (fails open)
        if not os.path.isdir(full if absolute(full) or cwd is None else sn.join(cwd, full)):
            return m.group(1)  # a dotted name that is no folder here: a file name
    return path


ENV_REF = re.compile(r"%([A-Za-z_]\w*)%|\$\{env:(\w+)\}|\$env:(\w+)|\$\{(\w+)\}|\$(\w+)", re.I)


def expand(path):
    """The path with a leading ~ and %VAR%, $env:NAME, ${NAME}, $NAME expanded from the
    environment, separators as /; None when one is unset (or ~user)."""
    p = path.replace("\\", "/")
    if p.startswith("~"):
        if p[1:2] not in ("", "/"):
            return None
        home = os.environ.get("HOME") or os.environ.get("USERPROFILE")
        if not home:
            return None
        p = home.replace("\\", "/").rstrip("/") + p[1:]
    missing = []

    def value(m):
        name = next(g for g in m.groups() if g)
        v = os.environ.get(name) or os.environ.get(name.upper())
        if not v and name.upper() == "HOME":  # PowerShell's $HOME is the profile folder
            v = os.environ.get("USERPROFILE")
        if not v:
            missing.append(name)
            return ""
        return v.replace("\\", "/").rstrip("/")
    p = ENV_REF.sub(value, p)
    return None if missing else re.sub(r"/{2,}", "/", p)


def decode_ps(text):
    """The script of a -EncodedCommand (base64 of UTF-16LE), or None."""
    try:
        return base64.b64decode(text.strip(), validate=True).decode("utf-16-le")
    except (ValueError, UnicodeDecodeError):
        return None


def powershell_args(scan, low, args, cwd, depth):
    """`powershell -Command <script>`, `-EncodedCommand <base64>` (decoded and scanned), or
    powershell.exe's bare script after its options (pwsh takes a bare word as a file)."""
    k = 0
    while k < len(args):
        a = args[k]
        opt = a[1:].lower() if a.startswith("-") and len(a) > 1 else None
        if opt is not None and re.fullmatch(r"c|com|comm|comma|comman|command", opt):
            scan_ps(scan, " ".join(args[k + 1:]), cwd, depth + 1)
            return
        if opt is not None and (opt in ("e", "ec") or
                                (len(opt) >= 2 and "encodedcommand".startswith(opt))):
            text = decode_ps(args[k + 1]) if k + 1 < len(args) else None
            if text:
                scan_ps(scan, text, cwd, depth + 1)
            return
        if opt is not None and (opt == "f" or (len(opt) >= 2 and "file".startswith(opt))):
            return  # a script file
        if opt is None:
            if low == "powershell":
                scan_ps(scan, " ".join(args[k:]), cwd, depth + 1)
            return
        takes = opt in PS_VALUE_ALIASES or \
            (len(opt) >= 3 and any(v.startswith(opt) for v in PS_VALUE_OPTS))
        k += 2 if takes else 1


def forfiles_path(args):
    """The folder `forfiles /s` walks (its /p value, else the cwd), or None without /s."""
    low = [a.lower() for a in args]
    if not any(re.fullmatch(r"[/-]+s", a) for a in low):
        return None
    for k, a in enumerate(low):
        if re.fullmatch(r"[/-]+p", a) and k + 1 < len(args):
            return args[k + 1]
        if re.match(r"[/-]+p:", a):
            return args[k].split(":", 1)[1]
    return "."


def scan_unix(scan, name, args, cwd, after_pipe, timed, hint=True, posix=True):
    """The POSIX scan tools (also when PowerShell or cmd runs them)."""
    if name == "find":
        paths = sn.find_paths(args)
    elif name == "ls":
        flags, _, operands = sn.parse(args, "wIT", {"hide", "ignore", "width", "tabsize"})
        paths = (operands or ["."]) if flags & {"-R", "--recursive"} else None
    elif name == "du":
        flags, values, operands = sn.parse(args, "dBtX", {"max-depth", "block-size",
                                                          "threshold", "exclude",
                                                          "exclude-from", "time-style"})
        paths = None if "--files0-from" in flags else (operands or ["."])
    elif name == "tree":
        flags, values, operands = sn.parse(args, "LPIoHT", {"charset", "filelimit", "timefmt",
                                                            "sort", "fromfile"})
        paths = None if values.get("-L") in ("0", "1") else (operands or ["."])
    elif name in ("fd", "fdfind"):
        flags, values, operands = sn.parse(
            args, "etEdxXSjcb", {"extension", "type", "exclude", "max-depth", "exec",
                                 "exec-batch", "size", "threads", "color", "base-directory",
                                 "search-path", "min-depth", "exact-depth", "changed-within",
                                 "changed-before", "owner", "ignore-file", "format"})
        paths = operands[1:] + [values[k] for k in ("--search-path", "--base-directory")
                                if values.get(k)]
        paths = None if shallow(values, ("-d", "--max-depth", "--exact-depth")) else \
            (paths or ["."])
    else:
        paths = sn.search_paths(name, args, after_pipe)
        if paths and name in ("rg", "ag"):
            values = sn.parse(args, sn.OPTIONS[name][0], sn.OPTIONS[name][1])[1]
            if shallow(values, ("-d", "--max-depth", "--maxdepth", "--depth")):
                paths = None
    if paths:
        scan.check(name, paths, cwd, timed, hint, posix)


def new_cwd(arg, cwd, posix=True, other_home=True):
    """The folder a `cd <arg>` from cwd lands in (None: unknown). other_home=False (the read-only
    guard): `~user` stays unknown, so a change there is refused; the scan guard resolves it (an
    unknown folder counts as no root there), so `cd ~<name> && grep -r x .` stays refused."""
    if not arg or arg == "-":
        return None if arg else "~"
    if is_root_norm(norm(arg), posix):
        return arg
    if "$" in arg or "%" in arg or unseen(arg):
        return None
    if arg.startswith("~"):
        if not other_home and arg != "~" and arg[1] not in "/\\":
            return None  # `~user`: expanduser resolves an existing user's, or guesses
        home = os.path.expanduser(arg)  # `~/x`, `~user`
        return home if absolute(home) and not home.startswith("~") else None
    return None if cwd is None and not absolute(arg) else sn.join(cwd or "/", arg)


def drive_roots(cmd):
    """An unquoted drive root before a space (`find C:\\ -name x`): Git Bash would read `\\ ` as
    an escaped space; the model meant the drive."""
    return re.sub(r"(?<![\w\\])([A-Za-z]:)\\(?=[\s;|&)\"']|$)", r"\1/", cmd)


def splits(cmd):
    try:
        shlex.split(drive_roots(cmd), comments=True, posix=True)
    except ValueError:
        return False
    return True


def scan_bash(scan, cmd, cwd, depth=0):
    if depth > MAX_DEPTH:
        return
    original, cmd = cmd, drop_heredocs(cmd)
    if not splits(cmd):
        if cmd == original or not splits(original):
            return fallback(scan, drive_roots(cmd), cwd)
        cmd = original  # a here-document opener inside a quote ate lines: read them all
    cmd = drive_roots(cmd)
    for inner in substitutions(cmd):
        scan_bash(scan, inner, cwd, depth + 1)
    if scan.agent and scan.denied is None:
        readonly_marked(scan, sn.simple_commands(mark_bash(cmd)), cwd, "bash")
    for words, after_pipe in sn.simple_commands(cmd):
        words, timed = strip_wrappers(words)
        if not words:
            continue
        name = sn.command_name(words[0])
        args = words[1:]
        if name in ("cd", "pushd"):
            cwd = new_cwd(first_operand(args), cwd)
        elif name == "eval":
            scan_bash(scan, " ".join(args), cwd, depth + 1)
        elif name in SHELLS:
            shell_c(scan, args, cwd, depth)
        else:
            scan_other(scan, name, args, cwd, after_pipe, timed, depth, hint=True, posix=True)


def shell_c(scan, args, cwd, depth):
    """`bash -c '<script>'` (also -lc, -ec, ...): scan the script."""
    for k, a in enumerate(args):
        if a.startswith("-") and not a.startswith("--") and "c" in a[1:]:
            script = first_operand(args[k + 1:])
            if script:
                scan_bash(scan, script, cwd, depth + 1)
            return


def local_dir(path):
    """A shell path as this Python opens it, or None when it can't be told (a variable, a
    relative path): `~` expanded; on Windows a Git Bash `/c/x` (also `/cygdrive/c`, `/mnt/c`) is
    `C:/x`."""
    if not isinstance(path, str) or not path.strip() or "$" in path or "%" in path or \
            unseen(path):
        return None
    p = os.path.expanduser(path.strip())
    if os.name == "nt":
        m = re.match(r"^(?:/cygdrive|/mnt)?/([A-Za-z])(/.*)?$", p.replace("\\", "/"))
        if m:
            p = m.group(1) + ":" + (m.group(2) or "/")
    return p if absolute(p) else None


def top_of(path):
    """The top level of the repository holding a folder, None if there is none."""
    p = local_dir(path)
    return sn.find_top(p) if p else None


def same_dir(a, b):
    if not (a and b):
        return False
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def join_dir(base, path):
    """A folder named on a command line, from the folder the command runs in (None: unknown)."""
    if absolute(path):
        return path
    return sn.join(base, path) if base else None


def git_parts(args, cwd):
    """(subcommand in lower case, its arguments, the folder git works on, aliased) of git's
    arguments: global options skipped (`-C x` taken from the cwd, `--work-tree`, `--git-dir`);
    aliased when a `-c` or `--config-env` may define an alias (`alias.*`, or a value the shell
    expands); None without a subcommand."""
    target, other, i, aliased = cwd, None, 0, False
    while i < len(args) and args[i].startswith("-"):
        a = args[i]
        opt, eq, value = a.partition("=")
        if a in GIT_VALUE:
            if i + 1 >= len(args):
                return None
            opt, value, i = a, args[i + 1], i + 2
        else:
            i += 1
            if not (eq and opt in GIT_VALUE and opt.startswith("--")):
                continue
        if opt in ("-c", "--config-env") and (unseen(value) or
                                               value.lower().startswith("alias.")):
            aliased = True
        if opt == "-C" and value:
            target = join_dir(target, value) if target or absolute(value) else None
        elif opt in ("--work-tree", "--git-dir") and value and (other is None or
                                                                opt == "--work-tree"):
            other = value
    if i >= len(args):
        return None
    where = (join_dir(target, other) if target or absolute(other) else None) if other else target
    return args[i].lower(), args[i + 1:], where, aliased


def git_change(agent, sub, rest, strict=True):
    """The git command as refused (`git reset`), or None for one that leaves the checkout, its
    refs and branches as they are. strict: a subcommand, or a word of `git branch` or `git
    worktree` the shell expands, could be any (marks, mark_bash), so it is refused."""
    if "--help" in rest:
        return None
    first = first_operand(rest)
    if strict and unseen(sub):
        return "git " + sub
    # A change the words show is named before an expansion (writing that part out would not
    # help); a refusal for an expansion names the expanded word, so denial says to write it out.
    if strict and sub == "branch" and not branch_change(rest):
        for k, a in enumerate(rest):
            if may_flag(a) and not (k and rest[k - 1] in BRANCH_VALUE):
                return "git branch " + a
    if strict and sub == "worktree" and unseen(first):
        return "git worktree " + first
    if strict and sub == "worktree" and first == "remove" and not forced(rest):
        for a in rest:
            if may_flag(a):
                return "git worktree remove " + a
    if sub in GIT_READ_VERBS or sub in GIT_WRITE_VERBS:
        if (strict and unseen(first)) or first not in GIT_READ_VERBS.get(sub, {first}) or \
                first in GIT_WRITE_VERBS.get(sub, ()):
            return "git %s %s" % (sub, first or "")
        return None
    if sub in GIT_CHANGES:
        if sub == "stash" and first in ("list", "show"):
            return None
        if sub == "tag" and tag_listing(rest):
            return None
        if sub == "apply" and any(a in APPLY_NO_APPLY for a in rest) and "--apply" not in rest:
            for a in rest:
                if strict and may_flag(a):
                    return "git apply " + a
            return None
        if strict and sub == "tag" and tag_listing([a for a in rest if not may_flag(a)]):
            for a in rest:
                if may_flag(a):
                    return "git tag " + a
        return "git " + sub
    if sub == "branch":
        return branch_change(rest)
    if sub == "worktree":
        if first == "remove" and forced(rest):
            return "git worktree remove --force"
        if first == "add" and agent == "researcher":
            return "git worktree add"
    if sub == "fetch":
        return fetch_change(rest, strict)
    if sub == "symbolic-ref":
        operands = [a for k, a in enumerate(rest) if not a.startswith("-") and
                    not (k and rest[k - 1] == "-m")]
        if any(a in ("-d", "--delete") for a in rest) or len(operands) >= 2 or \
                (strict and any(may_flag(a) for a in rest)):
            return "git symbolic-ref " + " ".join(rest)
    if sub == "config":
        return config_change(rest, strict)
    return None


def tag_listing(rest):
    """True for a `git tag` that only lists: no arguments, `-l`/`--list`, an option that implies
    a listing (`--contains`, `--points-at`, `-n`, ...), or `--sort=<key>` with no tag name; never
    with an option that creates, deletes or signs a tag."""
    flags = [a.split("=", 1)[0] for a in rest if a.startswith("-")]
    if any(f in TAG_WRITE or re.fullmatch(r"-[A-Za-z]*[asudfmFe][A-Za-z]*", f)
           for f in flags):
        return False
    if not rest or any(f in TAG_LISTS or re.fullmatch(r"-n[0-9]*", f) for f in flags):
        return True
    return all(a.startswith("--sort=") for a in rest)


def branch_change(rest):
    """`git branch` that deletes, forces or moves a branch, as refused; else None."""
    for a in rest:
        if a in ("--delete", "--force", "--move") or \
                (re.fullmatch(r"-[A-Za-z]+", a) and set(a[1:]) & set("dDfmM")):
            return "git branch " + a
    return None


def forced(rest):
    """True when a `git worktree remove` forces the removal."""
    return any(a == "--force" or re.fullmatch(r"-f+", a) for a in rest)


def fetch_change(rest, strict):
    """`git fetch` with a refspec whose destination is a local ref (`main:main`, `. HEAD:x`), or
    one the shell expands, as refused; a remote-tracking destination (`refs/remotes/...`) or
    none passes, also when the source after its first character holds an expansion
    (`+refs/heads/$B:refs/remotes/origin/$B`)."""
    operands = [a for a in rest if not a.startswith("-")]
    for spec in operands[1:]:
        src, colon, dst = spec.lstrip("+").partition(":")
        if colon and dst.startswith("refs/remotes/") and src[:1] not in MARKS:
            continue
        if strict and (SPLIT in spec or BRACE in spec or spec[:1] in MARKS):
            return "git fetch " + spec
        if colon and dst and not dst.startswith("refs/remotes/"):
            return "git fetch " + spec
        if strict and colon and unseen(dst) and not dst.startswith("refs/remotes/"):
            return "git fetch " + spec
    return None


CONFIG_READ = {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--get-color",
               "--get-colorbool", "--list", "-l"}
CONFIG_WRITE = {"--add", "--unset", "--unset-all", "--replace-all", "--rename-section",
                "--remove-section", "-e", "--edit"}
CONFIG_VALUE = {"-f", "--file", "--blob", "--type", "--default", "--comment", "--value"}


def config_change(rest, strict):
    """`git config` that writes (two operands, `--unset`, `set`, ...) as refused; a read
    (`--get`, `--list`, `-l`, `get`, `list`, one name) passes."""
    operands, k = [], 0
    while k < len(rest):
        a, k = rest[k], k + 1
        flag = a.split("=", 1)[0]
        if flag in CONFIG_WRITE:
            return "git config " + a
        if flag in CONFIG_READ:
            return None
        if a in CONFIG_VALUE:
            k += 1
        elif not a.startswith("-"):
            operands.append(a)
    if operands and operands[0] in ("get", "list"):
        return None
    if strict and any(may_flag(a) for a in rest):
        return "git config " + next(a for a in rest if may_flag(a))
    if len(operands) >= 2 or (operands and operands[0] in ("set", "unset", "rename-section",
                                                           "remove-section", "edit")):
        return "git config " + " ".join(operands[:2])
    return None


def gh_fields(args):
    """(flag, value) of each `gh api` field (`-f k=v`, `-Fk=v`, `--field=k=v`, `--raw-field`) and
    ("--input", value) of an input file."""
    out = []
    for k, a in enumerate(args):
        if a in GH_FIELDS:
            out.append((a, args[k + 1] if k + 1 < len(args) else ""))
        elif a.startswith(("--field=", "--raw-field=", "--input=")):
            out.append(tuple(a.split("=", 1)))
        elif a[:2] in ("-f", "-F") and len(a) > 2:
            out.append((a[:2], a[2:]))
    return out


def graphql_mutation(text):
    """True if a GraphQL document has a `mutation` operation: the word at the top level (outside
    braces, parentheses, strings and comments), in any case."""
    text = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|#[^\n]*', " ", text)
    depth = 0
    for m in re.finditer(r"[{}()]|[A-Za-z_]\w*", text):
        t = m.group()
        if t in "{(":
            depth += 1
        elif t in "})":
            depth = max(0, depth - 1)
        elif depth == 0 and t.lower() == "mutation":
            return True
    return False


def graphql_change(args, cwd):
    """`gh api graphql` as refused, or None: a query whose text holds a mutation, or one whose
    text can't be seen (`-F query=@-`, an unreadable `@file`, `--input`). A read passes."""
    for flag, value in gh_fields(args):
        if flag == "--input":
            return "gh api graphql --input"
        key, _, text = value.partition("=")
        if unseen(key) or (key == "query" and unseen(text)):
            return "gh api graphql %s %s" % (flag, value)  # text the shell expands: unseen
        if key != "query":
            continue
        if flag in ("-F", "--field") and text.startswith("@"):
            path = text[1:]
            where = None
            if path and path != "-":
                where = local_dir(path) or join_dir(local_dir(cwd), path)
            try:
                with open(where, encoding="utf-8", errors="replace") as fh:
                    text = fh.read(1 << 20)
            except (OSError, TypeError, ValueError):
                return "gh api graphql -F query=@" + (path or "-")
        if graphql_mutation(text):
            return "gh api graphql mutation"
    return None


def gh_repo(args):
    """The value of gh's repository option (`-R x`, `-Rx`, `--repo x`, `--repo=x`), or None;
    the last one counts, as for gh."""
    repo = None
    for k, a in enumerate(args):
        if a in ("-R", "--repo"):
            repo = args[k + 1] if k + 1 < len(args) else None
        elif a.startswith("--repo="):
            repo = a.split("=", 1)[1]
        elif a.startswith("-R"):
            repo = a[2:]
    return repo


def gh_api_unseen(args):
    """The first word of `gh api`'s arguments the shell may turn into an option or a method
    (marks, mark_bash), or None. A value the shell keeps one word passes (`-H "$h"`); the
    endpoint passes when it starts with literal text."""
    k, endpoint = 0, False
    while k < len(args):
        a, k = args[k], k + 1
        if SPLIT in a or BRACE in a:
            return a
        if a in GH_API_VALUE:
            v = args[k] if k < len(args) else ""
            k += 1
            if SPLIT in v or BRACE in v or v[:1] == GLOB or \
                    (a in ("-X", "--method") and unseen(v)):
                return a + " " + v
        elif a.startswith("-"):
            flag = a.split("=", 1)[0] if a.startswith("--") else a[:2]
            if unseen(flag) or (flag in ("-X", "--method") and unseen(a)):
                return a
        elif a[:1] in MARKS or (endpoint and unseen(a)):
            return a
        elif a.lower() != "api":
            endpoint = True
    return None


def repo_key(text):
    """(host or None, owner, name) in lower case of a repository as gh or a git remote names it
    (`owner/name`, `host/owner/name`, an https or ssh URL, `git@host:owner/name.git`), or None."""
    t = text.strip().lower()
    t = re.sub(r"^[a-z][a-z0-9+.-]*://", "", t)
    t = re.sub(r"^[^@/]+@", "", t).replace(":", "/")
    parts = [p for p in t.split("/") if p]
    if len(parts) > 2 and parts[1].isdigit():
        del parts[1]  # a port
    if parts:
        parts[-1] = re.sub(r"\.git$", "", parts[-1])
    if len(parts) < 2 or not all(parts[-2:]):
        return None
    host = parts[0] if len(parts) > 2 else None
    if host and host.startswith("www."):
        host = host[4:]
    return host, parts[-2], parts[-1]


def git_dir(top):
    """The folder holding a checkout's config (`.git`, or a worktree's common folder)."""
    d = os.path.join(top, ".git")
    if os.path.isfile(d):
        with open(d, encoding="utf-8", errors="replace") as fh:
            m = re.match(r"gitdir:\s*(.+)", fh.read(4096).strip())
        if not m:
            return None
        d = os.path.join(top, m.group(1).strip())
        common = os.path.join(d, "commondir")
        if os.path.isfile(common):
            with open(common, encoding="utf-8", errors="replace") as fh:
                d = os.path.join(d, fh.read(4096).strip())
    return d


def remote_urls(top):
    """The remote URLs in a checkout's git config (`[remote "x"] url = ...`), [] if none."""
    try:
        with open(os.path.join(git_dir(top), "config"), encoding="utf-8",
                  errors="replace") as fh:
            text = fh.read(1 << 20)
    except (OSError, TypeError, ValueError):
        return []
    urls, remote = [], False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("["):
            remote = bool(re.match(r'\[\s*remote\s+"', line, re.I))
        elif remote:
            m = re.match(r"(?i)(?:push)?url\s*=\s*(.+)", line)
            if m:
                urls.append(m.group(1).strip().strip('"'))
    return urls


def other_repo(repo, top):
    """True when gh's `-R` value names a repository that none of the session checkout's remotes
    is; False when one is, or when it can't be told (an expansion, no checkout, no remote)."""
    want = repo_key(repo) if repo and not unseen(repo) else None
    if want is None or not top:
        return False
    keys = [k for k in (repo_key(u) for u in remote_urls(top)) if k]
    if not keys:
        return False
    return not any(k[1:] == want[1:] and (not k[0] or not want[0] or k[0] == want[0])
                   for k in keys)


def gh_change(args, cwd=None, strict=True, top=None):
    """The gh command as refused (`gh pr merge`, `gh issue comment`, `gh api -X POST`), or None.
    A command whose `-R`/`--repo` names a repository none of the session checkout's (top)
    remotes is passes (other_repo). `gh api graphql` is refused only for a mutation or a query
    it can't read (graphql_change). strict: a word the shell expands where it could make the
    command a change (the subcommand, the verb, an option or the method of `gh api`, the
    repository) counts as that change."""
    repo = gh_repo(args)
    if repo and other_repo(repo, top) and not (strict and any(may_flag(a) for a in args)):
        return None
    words = [a.lower() for k, a in enumerate(args) if not a.startswith("-") and
             not (k and args[k - 1] in ("-R", "--repo"))] + [None, None]
    if strict and unseen(words[0]):
        return "gh " + words[0]
    if strict and words[0] in GH_CHANGES and unseen(words[1]):
        return "gh %s %s" % (words[0], words[1])
    if words[0] in GH_CHANGES and words[1] in GH_CHANGES[words[0]]:
        return "gh %s %s" % (words[0], words[1])
    if words[0] != "api":
        return None
    hidden = gh_api_unseen(args) if strict else None
    if hidden:
        return "gh api " + hidden
    if words[1] and words[1].strip("/") == "graphql":
        return graphql_change(args, cwd)
    method, fields = None, False
    for k, a in enumerate(args):
        if a in ("-X", "--method") and k + 1 < len(args):
            method = args[k + 1]
        elif a.startswith("--method="):
            method = a.split("=", 1)[1]
        elif a.startswith("-X") and len(a) > 2:
            method = a[2:]
        elif a in GH_FIELDS or a.startswith(("--field=", "--raw-field=", "--input=")) or \
                (a[:2] in ("-f", "-F") and len(a) > 2):
            fields = True
    if method is not None:  # with -X GET the fields are query parameters
        return None if method.upper() in ("GET", "HEAD") else "gh api -X " + method.upper()
    return "gh api -f" if fields else None


def readonly(scan, name, args, cwd, loose=False):
    """(command, checkout top or None) when a read-only agent's git or gh command would change
    the session's shared checkout, its refs or a pull request; else None. git counts only when
    the folder it works on (`-C`, `--work-tree`, `--git-dir`, else the cwd after any `cd`) is in
    the session's checkout: a scratch repository or another worktree passes; a folder that
    can't be told is refused (it may be the checkout). gh without a repository flag, or naming
    the checkout's own (a remote's) or one it can't tell, counts as the session's. loose: the
    command name is an expansion (could be git or gh), so only what the words show counts."""
    if name == "gh":
        what = gh_change(args, cwd, strict=not loose, top=scan.top())
        return (what, None) if what else None
    parts = git_parts(args, cwd)
    if not parts:
        return None
    sub, rest, where, aliased = parts
    if aliased and not loose and sub not in GIT_BUILTINS:
        what = "git -c alias.* " + sub  # an alias may run any command
    else:
        what = git_change(scan.agent, sub, rest, strict=not loose)
    if not what or not scan.top():
        return None
    folder = local_dir(where)
    if folder is None:  # an expansion or a path that can't be resolved: may be the checkout
        parts = re.split(r"[/\\]", where or "unknown")
        k = next((k for k, p in enumerate(parts) if unseen(p)), 0)
        return ("%s (folder: %s)" % (what, "/".join(parts[k:])), scan.top())
    return (what, scan.top()) if same_dir(sn.find_top(folder), scan.top()) else None


def scan_other(scan, name, args, cwd, after_pipe, timed, depth, hint, posix):
    """posix=False: run from PowerShell or cmd, where `find` is find.exe and `tree` tree.com
    (their `/x` arguments are switches) and /c is no drive root."""
    low = name.lower()
    if scan.agent and scan.denied is None and low in ("git", "gh"):
        scan.denied = readonly(scan, low, args, cwd)
    if not posix and low in ("find", "tree"):
        args = [a for a in args if not WIN_SWITCH.fullmatch(a)]
    if low in POWERSHELLS:
        powershell_args(scan, low, args, cwd, depth)
    elif low == "forfiles":
        path = forfiles_path(args)
        if path:
            scan.check("forfiles /s", [path], cwd, hint=False, posix=posix)
    elif low == "cmd":
        for k, a in enumerate(args):
            if re.fullmatch(r"/+[ck]", a, re.I):
                scan_cmd(scan, " ".join(args[k + 1:]), cwd, depth + 1)
                break
    elif low == "where" and any(re.fullmatch(r"/+r", a, re.I) for a in args):
        k = next(k for k, a in enumerate(args) if re.fullmatch(r"/+r", a, re.I))
        if k + 1 < len(args):
            scan.check("where", [args[k + 1]], cwd, hint=False, posix=posix)
    elif low in ("find", "ls", "du", "tree", "grep", "egrep", "fgrep", "rg", "ag", "ack", "fd",
                 "fdfind"):
        scan_unix(scan, low, args, cwd, after_pipe, timed, hint, posix)


def ps_param(name, full, least):
    return len(name) >= least and full.startswith(name)


def ps_child_item(args):
    """(recursive, [paths]) of Get-ChildItem's arguments (parameters in any case, abbreviated);
    `-Depth 0|1` is a listing, as find's -maxdepth 0|1."""
    recurse, paths, positional, i, shallow = False, [], [], 0, False
    while i < len(args):
        a = args[i]
        i += 1
        if not (a.startswith("-") and len(a) > 1):
            positional.append(a)
            continue
        name, colon, value = a[1:].partition(":")
        name = name.lower()
        takes = False
        if ps_param(name, "recurse", 1):
            recurse = value.strip().lower() != "$false" if colon else True
        elif ps_param(name, "depth", 2):
            recurse = True
            if not colon and i < len(args):
                value, i = args[i], i + 1
            shallow = value.strip() in ("0", "1")
        elif name in ("p", "lp", "pspath") or ps_param(name, "path", 2) or \
                ps_param(name, "literalpath", 2):
            if not colon and i < len(args):
                value, i = args[i], i + 1
            paths.extend(v for v in value.split(",") if v)
        elif ps_param(name, "filter", 4) or any(ps_param(name, w, 2) for w in
                                                 ("include", "exclude", "attributes")):
            takes = True
        if takes and not colon:
            i += 1
    if positional and not paths:
        paths = [v for v in positional[0].split(",") if v]
    return recurse and not shallow, paths or ["."]


def scan_ps(scan, cmd, cwd, depth=0):
    if depth > MAX_DEPTH:
        return
    if scan.agent and scan.denied is None:
        readonly_marked(scan, ps_commands(mark_ps(cmd)), cwd, "ps")
    for words, after_pipe in ps_commands(cmd):
        while words and (words[0] in ("&", ".") or words[0].startswith("$") and
                         words[1:2] in (["="], ["+="])):
            words = words[2:] if words[0].startswith("$") else words[1:]
        if not words:
            continue
        name = sn.command_name(words[0]).lower()
        args = words[1:]
        if name in PS_CD:
            arg = next((a for a in args if not a.startswith("-")), None)
            cwd = new_cwd(arg, cwd, posix=False)
        elif name in PS_LIST:
            recurse, paths = ps_child_item(args)
            if recurse:
                scan.check(name, [leaf_dir(p) for p in paths], cwd, hint=False, posix=False)
        elif name in ("iex", "invoke-expression"):
            scan_ps(scan, " ".join(a for a in args if a.lower() not in ("-command", "-c")),
                    cwd, depth + 1)
        elif name in SHELLS:
            shell_c(scan, args, cwd, depth)
        else:
            scan_other(scan, name, args, cwd, after_pipe, False, depth, hint=False, posix=False)


def scan_cmd(scan, text, cwd, depth=0):
    if depth > MAX_DEPTH:
        return
    if scan.agent and scan.denied is None:
        readonly_marked(scan, cmd_commands(mark_cmd(text)), cwd, "cmd")
    for words, _ in cmd_commands(text):
        glued = re.match(r"^([A-Za-z]+(?:\.exe)?)(/.+)$", words[0])  # dir/s
        if glued and glued.group(1).lower() in ("dir", "tree", "where", "forfiles",
                                                 "where.exe", "forfiles.exe"):
            words = [glued.group(1), glued.group(2)] + words[1:]
        name = sn.command_name(words[0]).lower()
        args = words[1:]
        switches = {s.lower() for a in args if a.startswith("/") for s in a.split("/") if s}
        if name == "dir" and "s" in switches:
            paths = [leaf_dir(a.replace('"', ""), dotted=True, cwd=cwd) for a in args
                     if not a.startswith("/")] or ["."]
            scan.check("dir /s", paths, cwd, hint=False, posix=False)
        elif name in ("cd", "chdir"):
            cwd = new_cwd(next((a for a in args if not a.startswith("/")), None) or "", cwd,
                          posix=False)
        else:
            scan_other(scan, name, args, cwd, False, False, depth, hint=False, posix=False)


def fallback(scan, cmd, cwd):
    """An unparseable command: only `find` whose first path is a root counts."""
    words = [w.strip("'\"") for w in cmd.split()]
    for k, w in enumerate(words):
        if sn.command_name(w) == "find":
            rest = [a for a in words[k + 1:] if a not in ("-H", "-L", "-P", "--")]
            if rest and not rest[0].startswith("-") and is_root_norm(norm(rest[0])):
                scan.check("find", [rest[0]], None, hint=False)


def glob_base(pattern):
    """(the folder a glob pattern starts in, whether it recurses with **)."""
    parts = pattern.replace("\\", "/").split("/")
    for k, part in enumerate(parts):
        if sn.has_glob(part):
            base = "/".join(parts[:k])
            return (base or ("/" if pattern[:1] in "/\\" else ".")), "**" in "/".join(parts[k:])
    return pattern, False


def inspect(data):
    """A Scan for a hook input, or None when the tool is none of ours."""
    tool, ti = data.get("tool_name"), data.get("tool_input")
    if not isinstance(ti, dict):
        return None
    cwd = data.get("cwd") if isinstance(data.get("cwd"), str) and data.get("cwd") else None
    agent = READONLY.get(data.get("agent_type")) if tool in ("Bash", "PowerShell") else None
    scan = Scan(agent, os.environ.get("CLAUDE_PROJECT_DIR") or cwd)
    path = ti.get("path") if isinstance(ti.get("path"), str) and ti.get("path").strip() else None
    if tool in ("Grep", "Glob"):
        scan.check(tool, [path or "."], cwd, hint=False)
        pattern = ti.get("pattern")
        if tool == "Glob" and isinstance(pattern, str) and pattern:
            full = pattern if absolute(pattern) else (path or ".").rstrip("/\\") + "/" + pattern
            base, recursive = glob_base(full)
            if recursive:
                scan.check(tool, [base], cwd, hint=False)
    elif tool in ("Bash", "PowerShell") and isinstance(ti.get("command"), str):
        if len(ti["command"]) > MAX_COMMAND:
            return scan  # too long to parse in time: fail open
        if tool == "Bash":
            scan_bash(scan, ti["command"], cwd)
        else:
            scan_ps(scan, ti["command"], cwd)
            scan.untimed = False  # no hint for PowerShell
    else:
        return None
    return scan


def refused(data):
    """(command, path) of the first whole-disk scan in a hook input, else (command, checkout
    top or None) of a read-only agent's refused git or gh command, or None. Writes nothing; the
    search nudge calls it so a refused command doesn't use up its block."""
    try:
        scan = inspect(data) if isinstance(data, dict) else None
    except Exception:
        return None
    return (scan.refused or scan.denied) if scan else None


def repo_top(cwd):
    top = sn.find_top(cwd) if isinstance(cwd, str) and cwd else None
    return None if not top or is_root(top, None) else top


def clean(text, limit=60):
    text = re.sub(r"[\x00-\x1f\x7f`]", "?", text)
    return text if len(text) <= limit else text[:limit] + "..."


def commands(top):
    """(code map command, skilltrain command) with the repository filled in, None for one the
    sh wrapper's Python or plugin folder can't give."""
    qtop = sn.quote_path(top, os.name == "nt") if top else None
    code = sn.map_command()
    skill = sn.plugin_command("self-training-skills", "skilltrain.py")
    if code:
        code = "%s query <term>%s" % (code, " --root %s" % qtop if qtop else "")
    if skill:
        skill = "%s query %s -- <term>" % (skill, qtop or "<repo root>")
    return code, skill


def message(found, cwd):
    name, path = found
    top = repo_top(cwd)
    qtop = sn.quote_path(top, os.name == "nt") if top else None
    where = qtop or "<repo path>"
    code, skill = commands(top)
    known = "here and at" if code and skill else "at"
    code = "`%s`" % code if code else "the `manager-plugin:code-map` skill's `query <term>`"
    skill = "`%s`" % skill if skill else ("the `manager-plugin:self-training-skills` skill's "
                                          "`skilltrain.py query <repo root> -- <term>`")
    return ("manager-plugin: scan refused (`%s` over `%s`): a recursive scan of a filesystem, "
            "drive or home root can run for hours and exhaust memory. Code map: %s; skill files: "
            "%s; or search only the repository: `rg <term> %s` or `find %s -name <x>` (prefix "
            "`timeout 120` for a long one). Never search for these scripts: their paths come %s "
            "session and agent start."
            % (clean(name), clean(path), code, skill, where, where, known))


def readonly_marked(scan, commands, cwd, shell):
    """The read-only check on a command whose expansions are marked (mark_bash, mark_ps,
    mark_cmd): the words git and gh would read are not the words written, so a word the shell
    expands is taken as unseen. Substitutions, `eval` and `bash -c` scripts are scanned by the
    caller."""
    for words, _ in commands:
        if scan.denied is not None:
            return
        if shell == "bash":
            words = strip_wrappers(words)[0]
        while shell == "ps" and words and (words[0] in ("&", ".") or
                                           words[0][:1] in ("$", SPLIT) and
                                           words[1:2] in (["="], ["+="])):
            words = words[1:] if words[0] in ("&", ".") else words[2:]
        if not words:
            continue
        name = sn.command_name(words[0]).lower()
        args = words[1:]
        if (shell == "bash" and name in ("cd", "pushd")) or (shell != "bash" and name in PS_CD):
            arg = next((a for a in args if not a.startswith("/" if shell == "cmd" else "-")),
                       "" if shell == "cmd" else None)
            cwd = new_cwd(arg, cwd, posix=shell == "bash", other_home=False)
        elif name in ("git", "gh"):
            scan.denied = readonly(scan, name, args, cwd)
        elif unseen(name):
            scan.denied = readonly(scan, "git", args, cwd, loose=True) or \
                readonly(scan, "gh", args, cwd, loose=True)


def denial(agent, found):
    what, top = found
    if unseen(what):
        why = ("part of it is a shell expansion (a variable, `$(...)`, a backtick, a glob or "
               "brace) this hook can't read, so it may %s" % (
                   "change a pull request or the repository on GitHub" if top is None else
                   "change the session's shared checkout, its refs or branches"))
        route = ("Write that part out (single quotes keep text as it is), or read the value "
                 "first and put it in the command.")
        what = shown(what)
    elif top is not None and "(folder: " in what:
        why = ("the folder it works in can't be told here, so it may be the session's shared "
               "checkout (%s)" % clean(top.replace("\\", "/"), 120))
        route = ("Name the folder as a full path (`git -C <path>`); a separate worktree or a "
                 "scratch repository passes.")
    elif top is None and what.startswith(("gh api graphql -F", "gh api graphql --input")):
        why = "its GraphQL query can't be read here, so it may be a mutation"
        route = ("Put a read query in the command (`-f query='...'`) or in a file it names "
                 "(`-F query=@<file>`).")
    elif top is None:
        why = "it would change a pull request or the repository on GitHub"
        route = ("The orchestrator does that: put what you would post or change in your report "
                 "instead.")
    else:
        why = "it would change the session's shared checkout (%s), its refs or branches" % (
            clean(top.replace("\\", "/"), 120))
        route = ("To see or run another commit, use `git worktree add --detach <folder outside "
                 "the checkout> <sha>` and work there"
                 if agent == "reviewer" else
                 "To read another commit, use `git show <rev>:<path>`, `git log` or `git diff`, "
                 "or clone into a scratch folder")
        route += "; a separate worktree or a scratch repository passes."
    return ("manager-plugin: refused for the read-only %s agent: `%s`: %s. No part of this call "
            "ran. %s If the command only mentions these words (a grep pattern, a message), put "
            "the text in a here-document body%s, then run it again." % (
                agent, clean(what), why, route,
                "" if agent == "reviewer" else " or in a file you write with the Write tool"))


def hint_once(data, cwd):
    top = sn.find_top(cwd) if cwd else None
    key = sn.state_key(data, top or "")
    if not key:
        return False
    keep_out = tuple(d for d in (top, cwd, os.getcwd()) if d and os.path.isdir(d))
    return sn.mark(key + "\0timeout-hint", keep_out)


def run(data):
    if not isinstance(data, dict):
        return 0
    scan = inspect(data)
    if scan is None:
        return 0
    cwd = data.get("cwd") if isinstance(data.get("cwd"), str) and data.get("cwd") else None
    if scan.refused:
        print(message(scan.refused, cwd))
        return 2
    if scan.denied:
        print(denial(scan.agent, scan.denied))
        return 2
    if scan.untimed and hint_once(data, cwd):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "additionalContext": HINT}}))
    return 0


def has_marker(top):
    """True if the repository uses the plugin: a .codemap.json, a manager-plugin rules marker in
    AGENTS.md or CLAUDE.md, or a marked self-training skill."""
    if os.path.isfile(os.path.join(top, sn.CONFIG)):
        return True
    for name in ("AGENTS.md", "CLAUDE.md"):
        path = os.path.join(top, name)
        if os.path.isfile(path) and not os.path.islink(path) and \
                os.path.getsize(path) <= 512 * 1024:
            with open(path, "rb") as fh:
                text = fh.read().decode("utf-8", "replace")
            if "<!-- manager-plugin:code-map" in text or \
                    "<!-- manager-plugin:self-training-skills" in text:
                return True
    here = os.path.dirname(os.path.abspath(__file__))
    scripts = os.path.normpath(os.path.join(here, "..", "..", "self-training-skills", "scripts"))
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import skilltrain
    return bool(skilltrain.marked_skills(top))


def find_repo(cwd):
    """The repository top: the nearest folder with .git, else with .codemap.json."""
    top = sn.find_top(cwd)
    if top:
        return top
    d = os.path.abspath(cwd)
    while os.path.isdir(d):
        if os.path.isfile(os.path.join(d, sn.CONFIG)):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent
    return None


def start_line(data, clock=None):
    """The start-context line for a SessionStart or SubagentStart input, or None. `clock`: the
    scan bound's clock (`repos_below`; tests inject one)."""
    cwd = data.get("cwd") if isinstance(data, dict) else None
    if not isinstance(cwd, str) or not cwd:
        cwd = os.getcwd()
    top = find_repo(cwd)
    if top:
        uses = [(top, repo_uses(top))] if has_marker(top) else []
    else:  # opened above the repository: look exactly one level down, within its bound;
        # a folder whose path can't be quoted on one line is skipped (no command without --root)
        uses = [(t, repo_uses(t)) for t in sn.repos_below(cwd, clock=clock)
                if sn.quote_path(t, os.name == "nt") and marked(t)]
    recall = recall_line(data, bool(uses))
    uses = [(t, u) for t, u in uses if u]
    if not uses:
        return recall
    head = ("manager-plugin: the plugin's scripts, runnable as given (never search the disk for "
            "these)")
    if len(uses) == 1:
        line = "%s: %s." % (head, uses[0][1])
    else:
        named = ["`%s`: %s" % (clean(os.path.basename(t)), u) for t, u in uses]
        more = " and %d more" % (len(named) - 3) if len(named) > 3 else ""
        line = ("%s, for the %d repositories below this folder that use the plugin (cd into the "
                "repository you work on): %s%s." % (head, len(named), "; ".join(named[:3]),
                                                     more))
    return "%s\n%s" % (line, recall) if recall else line


def recall_line(data, plugin_repo):
    """After a compaction (SessionStart, source `compact`) with a readable transcript, in a
    session that is a manager run (its marker), that dispatched a manager-plugin agent or that
    works in a repository using the plugin: the runnable `recall.py` command, or None."""
    if not isinstance(data, dict) or data.get("source") != "compact" or data.get("agent_id"):
        return None
    if data.get("hook_event_name") not in (None, "SessionStart"):
        return None
    path = data.get("transcript_path")
    if not isinstance(path, str) or not path or not os.path.isfile(path) or \
            not os.access(path, os.R_OK):
        return None
    if not (plugin_repo or run_marker(data.get("session_id")) or dispatched(path)):
        return None
    cmd = sn.plugin_command("manager", "recall.py")
    quoted = sn.quote_path(path, os.name == "nt")
    if not cmd or not quoted:
        return None
    return ("manager-plugin: this session was compacted. To recover one exact detail the summary "
            "lost (an error line, an owner quote, a SHA), run `%s %s \"<exact text>\"` (newest "
            "matches first; `--max 20` for more). Search one detail at a time. Never grep, Read "
            "or open the transcript, even when recall finds nothing or a summary names its "
            "path; on no match, try another exact phrase or ask the user." % (cmd, quoted))


def run_marker(session):
    """True if ~/.claude/manager-runs/active/<session id> exists (a manager run)."""
    if not isinstance(session, str) or not RUN_ID.match(session):
        return False
    homes = {h for h in (os.environ.get("HOME"), os.path.expanduser("~")) if h}
    return any(os.path.isfile(os.path.join(h, ".claude", "manager-runs", "active", session))
               for h in homes)


def dispatched(path):
    """True if the transcript dispatched a manager-plugin agent; read line by line, stops at the
    first one."""
    try:
        with open(path, "rb") as fh:
            return any(DISPATCH.search(line) for line in fh)
    except OSError:
        return False


def marked(top):
    try:
        return has_marker(top)
    except Exception:  # one unreadable repository below doesn't silence the others
        return False


def repo_uses(top):
    """`code map ...; skill files ...` for one repository, or None."""
    code, skill = commands(top)
    uses = ["code map `%s`" % code] if code else []
    uses += ["skill files `%s`" % skill] if skill else []
    return "; ".join(uses) or None


def start(data, event):
    line = start_line(data)
    if line:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event,
                                                 "additionalContext": line}}))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
        if argv[:1] == ["start"]:
            event = data.get("hook_event_name") if isinstance(data, dict) else None
            if event not in ("SessionStart", "SubagentStart"):
                event = argv[1] if len(argv) > 1 else "SessionStart"
            return start(data, event)
        return run(data)
    except Exception:  # fail open: never block a command on a hook error
        return 0


if __name__ == "__main__":
    sys.exit(main())
