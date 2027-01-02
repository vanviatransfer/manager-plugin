# `calls`

Read by the code-map skill when using `calls`. No hook runs it and it adds nothing to the map.

**`<cmd> calls <name>...`** (`--all`: no cap, but for blueprints). Who calls a Python function or
method, before changing its signature or behaviour (other languages: below). A `<name>` is a
function or class name (`scan`), or one
qualified by its module or class (`codemap.scan`, `Box.size`, `pkg.mod.Box.size`); the
qualifier matches the end of the definition's dotted name (module path, then classes and
enclosing functions).

It is live: every run reads the working tree's files (the files the map scans, with the same
exclusions: untracked, skipped folders, files that may hold secrets, which are never read),
parses the Python files (`.py`, `.pyw`, and files with no extension whose first line is a
`python` shebang) with the standard library `ast` of the Python running it (a UTF-8 byte order
mark at the start of a file is stripped first), and writes nothing. No page, index or
`.codemap.json` changes.

Per name, in this order (`calls <name>` first):
- `definitions:` each `path:line qualified.name` that matches.
- `callers:` call sites resolved with confidence, each `path:line in <enclosing symbol>`
  (`(module level)` outside any): a call by the bare name in the defining file or an enclosing
  function; `self.<name>()` or `cls.<name>()` in the defining class; `Class.<name>()`; and calls
  through an import that resolves to the defining file (`import m` then `m.f()`, `import a.b`
  then `a.b.f()`, `from m import f`, `from pkg import m`), following re-exports (`from .core
  import f` in the file imported) up to 8 steps. Calls under another name count too, whatever
  its spelling, when it resolves to the definition: `from .core import f as g` re-exported and
  imported elsewhere, `from shim import h` of a `helper as h`, a module-level `alias =
  core.f` imported into another file.
- `possible:` every other occurrence of the name in the parsed Python code, each `path:line
  <kind>`: `call` (a bare call it can't resolve, e.g. after `from m import *` or from an import it
  can't resolve), `call (shadowed)` (a bare-name call where that name is a parameter or assigned
  in an enclosing function or class body, or assigned at module level, so it may be something
  else),
  `attribute call` (`x.name()` on an object of unknown type, `super().name()`, `Box().name()`),
  `constructor call` (for `__init__`, `__new__` and `__post_init__`: a call of their class,
  `Box(1)`), `reference` / `attribute reference` (passed or stored: `map(name, ...)`,
  `callbacks=[name]`),
  `renamed to X` (`X = name`, `X = getattr(m, "name")`, `X = m.__dict__["name"]`: followed as
  a renamed name; listed once, not also as an assignment of X), `assignment` (rebound or
  patched), `decorator` (`@name` without a call; `@name(...)` is a call), `getattr` /
  `setattr` / `hasattr` / `delattr` with that literal, `import`, `other definition` (the same
  name defined elsewhere), and `string` (a string literal or docstring holding the word, any
  line of it). A use under another name says which:
  `call (alias h)`, `import (alias h)`; such a call it can't resolve is a `call (alias h)` here.
  Strings come after the code entries, each part by path and line.
- `text: <n> occurrences of <name>, <k> on lines listed above; <reasons>; grep the rest`:
  every whole-word occurrence of the bare name in every text file the map scans (any language,
  comments and Python files it couldn't parse included; the map's own pages left out), and how
  many of them are on lines printed above. It never says every occurrence or call is listed: a
  static scan can't know that. The reasons it knows of, in this order: `renamed: <names>`;
  `passed or stored at <k> places, calls through them not followed` (the `reference` entries;
  for a name defined only in C/C++, `named without a call at <k> places`);
  `<k> possible`; `called implicitly (operators, protocols, base classes, frameworks)` (for a
  dunder name; for any method, which a base class, a framework or a protocol such as `keys` for
  `dict(obj)` may call; for `test_*` and `pytest_*` names and anything defined in a
  `conftest.py`, which pytest calls); `decorated: may be registered and called through its
  decorator` (a matching definition has a decorator, e.g. `@app.route("/")`,
  `@atexit.register`); `<k> in files not parsed as Python` (occurrences in `pyproject.toml`,
  `setup.cfg`, notebooks, templates, YAML, other languages); `<k> Python files not parsed`;
  `<k> tracked files not read (sensitive, vendored or skipped, symlinks, too large or not text)`;
  `cut (rerun with --all)`.
  Renamed names: `import ... as X` and `from ... import f as X` that resolve to the definition
  or import a name already found; `X = f`, `X = m.f`, or a call or subscript holding the name as
  a whole string literal (`getattr(m, "f")`, `m.__dict__["f"]`), in any scope (at module level
  also when it can't resolve them); and, the other way, the name a binding of the asked name
  imports or assigns; repeated until no more are found.

Then, once: `not parsed: <path> (<why>)` for each Python file it couldn't parse (a syntax
error, including syntax newer than the running Python, a file over 512 KB or not text, or one
nested too deeply to parse or walk), and always, even when nothing was found, the `coverage:`
line, which names what static resolution cannot see and what to grep before changing the
function. An empty section prints `none found`. It never says a function has no callers: an
empty `callers:` means none was resolved, not that none exists.

**C and C++** (`cpp.md`). Nothing is resolved. `definitions:` adds each matching C or C++
definition, `path:line Class::name (C++ method) [UFUNCTION BlueprintCallable] (declared
<path>:<line>)` (a declaration with no definition in the files read says so); `callers:` (when no
Python caller is found) is `not resolved for C/C++ (possible: lists its text occurrences)`;
`possible:` lists each whole-word occurrence in C and C++ code outside comments and `#if 0` blocks,
kind-tagged by its text: `call`, `member call` (after `.` or `->`), `qualified call` (after `::`),
`reference`, `macro` (a preprocessor line), `string`, `other definition`, `delegate binding
(<macro>)` on a line binding a delegate or timer (`AddDynamic`, `BindUObject`, `SetTimer`, ...) and
`delegate binding by name (BindUFunction)` for the name in a string there. The `text:` line adds,
after `decorated`: `C/C++ not resolved: overloads, templates, macros, virtual dispatch, function
pointers and delegates`; how many lines in `#if 0` blocks were not listed; `bound to a delegate or
timer at <k> places (called through it)`; and, for a `UFUNCTION`, `may be called by reflection or
from Blueprints (assets are not read)`, or `(blueprints: lists saved references)` at its end when
they were. With Unreal assets tracked, a name that Blueprints can use
(a reflection tag, a delegate) or that no file defines gets a section before `text:`, `blueprints
(saved references, not calls proven to run):`, each line an asset and the name it refers to, then
`blueprint files:` with the files read and not read (`--all`: at most 10,000 lines of a name);
what it covers and misses: `cpp.md`. Engine
code and other projects outside the repository are never seen; when every name is defined only in
C/C++, the `coverage:` line describes C/C++ (nothing resolved).

**C#** (`csharp.md`), also when Python or C/C++ defines the name: `definitions:` adds each type and
member as `path:line Type.Member (C# <kind>)`, `callers:` adds `callers: not resolved for C#; grep
-n -w <name>`, and `possible:` lists its whole-word occurrences in C# code outside comments and
strings, tagged by the text around them: `call`, `member call` (after `.`), `new`, `nameof`,
`attribute` (anywhere in its list; `[Mark]` counts for `MarkAttribute`), `reference`, `other
definition`. A name that no file defines lists its C# uses too. The `text:` line adds `C# not
resolved: overloads, interfaces, extension methods, delegates`, and a `coverage:` line says what C#
leaves out.

**JavaScript, TypeScript and the other line-pattern languages** (Go, Java, Kotlin, Scala, Rust,
PHP, Ruby, Swift), for a name with no Python or C/C++ definition (one with such a
definition gets the sections above, unchanged). Outside JavaScript and TypeScript nothing is
resolved (JavaScript and TypeScript callers: the next paragraph). `definitions:` adds each symbol
the map's line patterns find for the name (the ones `explore` finds; in JavaScript and TypeScript
the `export` declarations), as `path:line <kind> <name>` (`src/price.js:2 function formatPrice`), so
`calls` never says `none found` for a definition the map lists. For the other languages,
`callers:` (when no Python caller is found) is `callers: not resolved for <languages>; grep -n -w
<name>`, and `possible:` lists each line holding the whole word in the files of the same pattern
group, tagged by its text: `import` (an `import`, `export {`, `export *` or `require(` line),
`call`, `member call` (after `.`), `reference`, `other definition`; comments and strings are not
told apart.
The `text:` line adds `<languages> not resolved: kinds come from the line's text (comments and
strings included), imports, re-exports and methods not followed`, and counts the occurrences outside
those files as `in other files`. When every name is defined only there, the `coverage:` line says
those calls are not resolved.

**JavaScript and TypeScript callers**, read at query time from line patterns (no
parser, nothing stored). They are never confident: `callers:` says `callers: JavaScript/TypeScript
callers are listed under possible: only (read from imports, not proof)`, and every call lands under
`possible:`, the best kind first. `call (bound by import) in <symbol>` (the nearest earlier column-0
declaration, approximate, or `(module level)`) is a call in a call position (after an operator, a
bracket, a keyword or at a statement's start; `f<T>(` in TypeScript only) whose name is bound to
the defining file: by `import { f }` (also `f as g`, over several lines), a default import (only
when the definition is `export default function|class <name>`), `import * as m` then `m.f(`, `const
{ f, f: g } = require(...)`, `const m = require(...)` then `m.f(`, or in the defining file itself.
Re-exports are followed outward from the defining file, at most 5 levels, cycles stopped: `export {
f } from`, `{ f as g }`, `{ default as g }`, `export *` (never the default; an explicit export of
the name wins) and `export * as ns` (then `ns.f(`). Not followed: a namespace re-exported by name,
and a local export list of an imported name (`export { f as g }`, `export default f;`). Only
relative specifiers resolve; ES imports are hoisted, so line order does not matter; `import type`
binds nothing. Then, in path order: `import` and `re-export` lines, `reference` (named, not called),
`member call` / `member reference` (on an object not known as the module), `JSX` (`<Name`), `dynamic
import`, `import (package, not followed)`, `import (not resolved, not followed)`, `import (not bound
to the definition)`, `call (shadowed)` (the file declares the name again anywhere, or a function or
arrow takes it as a parameter: block scope is not told apart), `call (shadowed or redeclared)` (the
bound name stands somewhere else than in its import, a bound call, a namespace's member or a value
read after `=`, `?`, `&&`, `||` or `return`), `call in a template` / `reference in a template`
(inside `${}`), `call (line not read exactly)` (a regex literal on the line, a template left open, a
call after other text, a call opening a line in a class, interface or object body, or JSX text after
a tag's `>` or on the line after one), `call (not bound to the definition)` and `other definition`
(also a function, method, getter, setter, overload or abstract signature declared with the name).
Tagged templates and `f.call(` are references. These kinds come from text heuristics and can be
wrong (a rebinding by `require` or `import()` in a block, JSX text further from a tag), which is why
none is a caller. When a Go (or other line-pattern) definition shares the name, a `callers: not
resolved for <languages>` line follows. Comments and strings are blanked first and not listed. The
`text:` line says `<languages>: callers by relative import binding only`; when every name is
defined only in JavaScript or TypeScript, the `coverage:` line says so. Cost: the files read are
those holding the name, a name the re-exports give it, or both `export` and `from` (nearly every
ES module), blanked by a per-character pass: about 0.5 s per MB of JavaScript; with a default
export, every file that imports or requires too.

**Cap.** Each section of a name shows at most 40 lines, then `… <k> more (rerun with --all)`.
The `text:`, `not parsed:` and `coverage:` lines are never cut. `calls` takes no `--budget`.

**Limits.** Name resolution is by name and import only, with no types:
- a method called on an instance (`obj.name()`) is never confident;
- a name bound inside a function (`fn = f`) is followed in its own file only, and `x.<alias>()`
  only for aliases bound at module level;
- other binding forms (tuple unpacking, `dict` or list entries, function return values) are not
  followed, so their calls are in neither list: the `text:` count and a grep are the check;
- shadowing is checked by name, not by the order of the statements: a call whose bare name, or
  the first name of its attribute chain (`core.f()`; not `self` or `cls`), is a parameter of an
  enclosing function or lambda, or assigned (also as a `case` capture) in an enclosing function
  or class body or at module level, is
  `call (shadowed)` / `attribute call (shadowed)`, never a caller;
- a module is found by the map's import rules (the same as for importers) only; `sys.path`
  changes and installed packages are not followed.

Output is sorted by path, then line, so the same tree gives the same answer. Output into a pipe
that closes early (`calls x | head`) ends quietly with exit 0, as for every action.
