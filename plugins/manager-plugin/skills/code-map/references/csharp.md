# C# in the code map

Read by the code-map skill when the repository holds C# (`.cs`).

Strings (verbatim, raw, interpolated), character literals, comments and preprocessor lines are
blanked first; the code inside `$"{...}"` is kept. Then the declarations are read from left to
right, standard library only: no compiler, nothing is built, run or downloaded.

## What is listed

- Types, nested ones too: `class`, `struct`, `interface`, `enum`, `record`, `record struct`,
  `delegate`.
- Members, with their type (`Orders.Place`): `method`, `constructor`, `finalizer`
  (`Orders.~Orders`), `operator` (`operator+`, `operator int`), `indexer` (`this[]`), `property`,
  `event`, `const`. An explicit interface member (`int IStock.Count()`) is `Type.Count`. Members of
  an `extension(...)` block belong to its static class.
- Not listed: other fields, enum members, positional record parameters, locals, local functions,
  top-level statements. Grep for those.

A range runs from the first attribute line to the closing brace or `;` (an `[assembly: ...]` or
`[module: ...]` attribute is in none). It is exact when the file's braces balance (but see `#if`);
else `explore` says `(end approximate: braces do not balance in this file)`. A body that never
closes, or more than 64 open scopes, ends the scan.

`#if`: every branch is read, except `#if false` ones. When the braces then don't balance, only the
first branch of each `#if` is read. A member with a body or value per branch is one
member, up to the end of its last one. `@class` is the name `class`, in the code and as a term.

Three limits that no output line reports:
- A head cut by an `#if`. When a branch ends in the middle of a head or value and the next branch
  starts another one (`int P => #else int P => 1; int[] q = #endif [...];`), or when an `#if`
  stands inside a head (after `where T :` or `) :`, between type and name, among the parameters),
  that member can be missing, cut short or named wrongly. Before you rely on a range or a
  `defined: none` in a file with such an `#if`, read the file there.
- An attribute above an `#if` is only in the range of the first branch's member.
- C# up to version 14 is read. A `union` or `closed` type of C# 15 is missing, or listed as a
  member when it is nested; its own members are missing.

## When a file was not read whole

Every command and the page then say so: `C# not read whole: <file> (<why>); definitions may be
missing, ranges approximate`, with `scan stopped at line N`, `braces do not balance` or `only the
first branch of each #if read`. `defined: none` is then no proof: grep that file. `query`, `calls`
and `explore` name the files that hold the name you asked for, `impact` its target, `changed` the
base or the head version. Without that line, the script noticed nothing unread.

## What the commands say

- `query <term>` prints `Type.Member (kind)`. A term finds a definition by its own name; with a dot,
  by the whole (`query Orders.Place`). Exact names come first, then types, then members; generated
  files (`*.Designer.cs`, `*.g.cs`) last.
- `explore`: every part of a `partial` type; above three files headers only, so qualify the name.
- `calls`: definitions and possible uses, never callers (`calls.md`).
- `changed`: the innermost type or member holding each changed line (a comment right above one
  counts for it; `(module level)`: usings and namespaces). When the braces of one version don't
  balance: the types only, approximate, after the line above.
- The map page lists types: top-level ones first, then nested ones that are not `private` or
  `protected` (`Outer.Inner`), six names a file.

## No file dependencies

A `using` names a namespace, not a file, so no importer is ever claimed. `impact <path>` lists, as
`referenced:`, the other C# files whose code holds the name of one of its types (the first 20).
- It is by name only: another type of the same name counts too; open the file.
- It misses what does not write the name: `var`, calls of extension methods, reflection, dependency
  injection, Razor and XAML files, and `[Mark]` for `MarkAttribute` (`calls MarkAttribute` has it).
- A widely used type shows six files, then `(+<k> more)`: grep for its name to see all.

`.cs` files in an `obj/` or `bin/` folder beside a tracked `.csproj` are not scanned; the page
counts them. Files over 512 KB are not read.
