"""Tests for codemap.py on C# code (`references/csharp.md`).

python3 -m unittest discover -s <this folder>
"""
import os
import re
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import codemap  # noqa: E402


def mask(text):
    return codemap.cs_mask(text)[0]


class MaskTest(unittest.TestCase):
    """`cs_mask`: what is a string or a comment is blank, what is code stays where it was."""

    def left(self, text):
        """The words and braces left of `text`, after the shape checks every mask must pass."""
        code = mask(text)
        self.assertEqual([len(x) for x in code.split("\n")], [len(x) for x in text.split("\n")])
        for a, b in zip(code, text):
            self.assertIn(a, (b, " "))
        return " ".join(re.findall(r"\w+|[{};]", code))

    def test_strings_without_holes(self):
        for literal in ('@"a""b\\"', '"a\\"b{"', '"\\\\"', '"""a "q" {b"""', '""""a \"\"\" {b""""',
                        '"""\n  #if {\n  "a" }\n  """', '@"c:\\{dir}\\"', '@"""{"""', '""', '@""',
                        "'{'", "'\"'", "'\\''", "'\\\\'", "'\\u007B'", '"// {"', '"/* {"',
                        '"{"u8', '$""', '$"a"', '@$""""', '$@"a\n{{b"', '"""" "\"\" """"'):
            text = 'x = %s; y { }' % literal
            self.assertEqual(self.left(text).replace(" u8", ""), "x ; y { }", literal)

    def test_the_code_in_a_hole_stays_without_its_braces(self):
        for literal, code in (
                ('$"{(x ? "a" : "b")}"', "x"), ('$"{{no}} {yes}"', "yes"), ('$"{{{a}}}"', "a"),
                ('$"{a:N2} t {b,5:x}"', "a b 5"), ('$@"{a}""{b}\\"', "a b"), ('@$"{a}\n{b}"', "a b"),
                ('$"{global::N.F(a)}"', "global N F a"), ('$"{F(c ? a : b)}:{d}"', "F c a b d"),
                ('$"{new T { P = 1 }.P}"', "new T P 1 P"), ('$"{$"{a}{$"{b}"}"} t"', "a b"),
                ('$"{F(() => { return 1; })}"', "F return 1"), ('$"{a[\'}\']}"', "a"),
                ('$"{\n  a // }\n  + b /* } */\n}"', "a b"), ('$"{a["k"]}{b}"', "a b"),
                ('$"""{a} "t" {b:x}"""', "a b"), ('$$"""{no} {{yes}} }"""', "yes"),
                ('$$"""{{{a}}}"""', "a"), ('$$"""\n  {\n  """', ""),
                ('$"{@"}"}{a}"', "a"), ('$"{d:hh\\:mm}{a}"', "d a"), ('$"{a:"', "a")):
            self.assertEqual(self.left("x = %s\n; y { }" % literal),
                             " ".join(("x %s ; y { }" % code).split()), literal)

    def test_comments_and_directives(self):
        self.assertEqual(self.left("a // {\\\nb /* { \" \n */ c /// it's {\n//{\n  // {\nd"),
                         "a b c d")
        self.assertEqual(self.left("#region Don't {\na\n  #  pragma x \"\n#endregion\n#: p {\nb"),
                         "a b")
        text = "#!/usr/bin/env x\n#if A // c\n  #else\nx # y\n"
        self.assertEqual([(w, r) for _, _, w, r in codemap.cs_mask(text)[1]],
                         [("", "!/usr/bin/env x"), ("if", " A // c"), ("else", "")])
        self.assertEqual(self.left("@class @$ x @ y 1 / 2 ' z"), "class x y 1 2 z")

    def test_unclosed(self):
        self.assertEqual(self.left('a = "b {\nc = $"d {\ne'), "a c e")
        self.assertEqual(self.left("a 'bc {\nd"), "a bc { d")
        for start in ('@"', '"""', '$@"', '$$$"""', "/*"):
            self.assertEqual(self.left("a %s b {{\nc" % start), "a", start)


def parse(text):
    return codemap.CsFile("a.cs", text)


def listed(text):
    """`kind Type.Member start-end` of each symbol, in line order."""
    return ["%s %s %s-%s" % (s["kind"], s["display"], s["start"], s["end"])
            for s in parse(text).symbols]


class DeclarationTest(unittest.TestCase):
    """`CsFile`: types and members with their owner and their exact lines."""

    def members(self, body, head="class Box"):
        """(kind, name) of the members of a type with this body."""
        cf = parse("namespace N;\n%s {\n%s\n}\n" % (head, body))
        self.assertTrue(cf.clean, body)
        return [(s["kind"], s["name"]) for s in cf.symbols if s["parent"]]

    def test_types(self):
        for head, kind in (
                ("public readonly record struct Box(int X)", "record struct"),
                ("record class Box", "record"), ("private sealed class Box", "class"),
                ("readonly ref struct Box", "struct"), ("file interface Box", "interface"),
                ("[Serializable] [Note(\"{\")] public class Box", "class"),
                ("class Box(int a = 3, Func<int> f = null) : Root(a), IBox<int>", "class"),
                ("class Box<T, U> where T : class, new() where U : struct", "class"),
                ("public static partial class @Box", "class"), ("enum Box : byte", "enum"),
                ("abstract record Box<T>(T Value) : Root(Value)", "record")):
            self.assertEqual(listed("using N;\n%s\n{\n}\n" % head), ["%s Box 2-4" % kind], head)
        self.assertEqual(listed("record Box(\n  int X);\nclass None;\ndelegate void Done<T>(T a)\n"
                                "  where T : class;\npublic delegate (int, int)? Pick();\n"),
                         ["record Box 1-2", "class None 3-3", "delegate Done 4-5",
                          "delegate Pick 6-6"])

    def test_namespaces_and_owners(self):
        cf = parse("namespace A.B { namespace C { class X { class Y { void M() { } } } } }\n"
                   "class Z { }\n")
        self.assertEqual([".".join(s["qual"]) for s in cf.symbols],
                         ["A.B.C.X", "A.B.C.X.Y", "A.B.C.X.Y.M", "Z"])
        self.assertEqual([s["display"] for s in cf.symbols], ["X", "X.Y", "X.Y.M", "Z"])
        cf = parse("using static N.T;\nextern alias e;\n[assembly: Mark]\nnamespace A.B;\n"
                   "class X { void M() { } }\n")
        self.assertEqual([".".join(s["qual"]) for s in cf.symbols], ["A.B.X", "A.B.X.M"])
        self.assertEqual(cf.symbols[0]["start"], 5)

    def test_members(self):
        for text, kind, name in (
                ("Task<Item> Find(int id);", "method", "Find"),  # an interface's: no modifier
                ("void Run() { }", "method", "Run"), ("int ICount.Bar() { return 1; }", "method", "Bar"),
                ("int IMap<int, (int, string)>.Bar() => 1;", "method", "Bar"),
                ("[Get] public int Load() => F(x => { return x; });", "method", "Load"),
                ("[Get(\"{id}\")]\n[Ok]\npublic async Task Load<T>() where T : class, new() { }",
                 "method", "Load"),
                ("(int a, string b) Pair() => (1, \"\");", "method", "Pair"),
                ("public (int a, int b)? Pair() { }", "method", "Pair"),
                ("ref readonly int At(int i) => ref x[i];", "method", "At"),
                ("unsafe delegate*<int, void> Hook(int* p) { }", "method", "Hook"),
                ("public partial void Later();", "method", "Later"),
                ("global::System.Int32 Get(int[,] a = null) { }", "method", "Get"),
                ("Item record() { }", "method", "record"), ("void @new() { }", "method", "new"),
                ("public static Box operator +(Box a, Box b) => a;", "operator", "operator+"),
                ("public static bool operator true(Box a) => true;", "operator", "operator true"),
                ("static bool operator >=(Box a, Box b) { }", "operator", "operator>="),
                ("static Box IAdd<Box>.operator checked -(Box a) => a;", "operator", "operator-"),
                ("public static implicit operator List<int>(Box a) => null;", "operator",
                 "operator List<int>"),
                ("public static explicit operator (int, int)(Box a) => x;", "operator",
                 "operator (int, int)"),
                ("Box() : base(x => { }) { }", "constructor", "Box"),
                ("static Box() { }", "constructor", "Box"), ("~Box() { }", "finalizer", "~Box"),
                ("int this[int i, int j] { get { } set { } }", "indexer", "this[]"),
                ("T IList<T>.this[int i] => x[i];", "indexer", "this[]"),
                ("public int Size { get; private set; } = new() { };", "property", "Size"),
                ("required public Map<string, int[]> Size { get; init; }", "property", "Size"),
                ("int Size => x switch { 1 => 2, _ => 3 };", "property", "Size"),
                ("public event Action<int> Done;", "event", "Done"),
                ("event Action IBox.Done { add { } remove { } }", "event", "Done"),
                ("private const string Key = \"a;{\";", "const", "Key")):
            self.assertEqual(self.members(text), [(kind, name)], text)
        self.assertEqual(self.members("const int A = 1, B = F(2, 3), C = A < B ? 1 : 2;"),
                         [("const", "A"), ("const", "B"), ("const", "C")])
        self.assertEqual(self.members("event Action A, B = delegate { }, C;"),
                         [("event", "A"), ("event", "B"), ("event", "C")])

    def test_what_is_not_listed(self):
        for text in ("private readonly Map<int, int> x = new() { [1] = F(2) };", "int a, b = 3;",
                     "fixed int x[10];", "string s = \"\"\"\n  void Fake() { }\n  \"\"\";",
                     "delegate*<int, void> p;", "// void Fake() { }", ";", "int[] x = { 1, 2 };",
                     "Func<int, int> f = x => { int G() { return 1; } return G(); };"):
            self.assertEqual(self.members(text), [], text)
        self.assertEqual(self.members("void Run() {\n  int Local(int a) { return a; }\n  Local(1);\n}"),
                         [("method", "Run")])
        self.assertEqual(listed("enum E { A = 1, B }\nvar x = new { A = 1 };\nif (x) { F(); }\n"
                                "foreach (var a in x) { }\nvoid Local() { }\n(int, int) Two() { }\n"
                                "static int Three() => 3;\nclass After { }\n"),
                         ["enum E 1-1", "class After 8-8"])

    def test_extension_blocks(self):
        self.assertEqual(
            listed("static class Ext {\n  extension<T>(List<T> a) where T : class {\n"
                   "    public int Size => 1;\n  }\n  extension(int)\n  {\n    static void Go() { }\n"
                   "  }\n  static void Old(this int a) { }\n}\n"),
            ["class Ext 1-10", "property Ext.Size 3-3", "method Ext.Go 7-7", "method Ext.Old 9-9"])

    def test_ranges_start_at_the_attributes_and_end_at_the_last_line(self):
        self.assertEqual(
            listed("/// <summary>{</summary>\n[A]\npublic class Box\n{\n  /* { */\n  [B(\n   1)]\n"
                   "  public int\n  Run(\n    int a)\n  {\n  }\n  int Size { get; } =\n    3;\n"
                   "  int One =>\n    1;\n}\n"),
            ["class Box 2-17", "method Box.Run 6-12", "property Box.Size 13-14",
             "property Box.One 15-16"])
        run = parse("class A {\n  [B]\n  int\n  Run(\n    int a)\n  {\n  }\n}\n").symbols[1]
        self.assertEqual((run["line"], run["sig"]), (4, 6))

    def test_hidden(self):
        cf = parse("class A { public class B { } class C { } private class D { class E { } }\n"
                   "protected internal enum F { } private protected delegate void G(); }\n")
        self.assertEqual([s["name"] for s in cf.symbols if s["hidden"]], ["D", "E", "F", "G"])

    def test_branches(self):
        """Every branch of an `#if` is read; only the first ones when the braces need it."""
        self.assertEqual(
            listed("#if X\nclass A {\n#else\nclass B {\n#endif\n  void M() { }\n}\nclass C { }\n"),
            ["class A 2-7", "method A.M 6-6", "class C 8-8"])
        self.assertEqual(
            listed("class A {\n#if X\n  void M() { }\n#elif Y\n  void N() { }\n#endif\n"
                   "#if false // {\n  void No() {\n#endif\n}\n"),
            ["class A 1-10", "method A.M 3-3", "method A.N 5-5"])
        self.assertEqual(  # two heads, one body
            listed("class A {\n#if X\n  void M<T>(int a) where T : class\n#else\n  [B]\n"
                   "  void M(long a)\n#endif\n  {\n  }\n  void N() { }\n}\n"),
            ["class A 1-11", "method A.M 3-9", "method A.M 5-9", "method A.N 10-10"])
        self.assertEqual(
            listed("#if X\n[B]\n#else\n[C]\n#endif\n#if X\nclass A : B\n#elif Y\nclass A : C\n"
                   "#else\npublic class A : D\n#endif\n{\n#if X\n  int Q\n#else\n"
                   "  long Q\n#endif\n  { get; }\n}\n"),
            ["class A 2-20", "class A 9-20", "class A 11-20", "property A.Q 15-19",
             "property A.Q 17-19"])
        self.assertEqual(
            listed("class A\n#if X\n  : B,\n#else\n  :\n#endif\n  C\n{\n  A(int a)\n#if X\n"
                   "    : base(a)\n#else\n    : base()\n#endif\n  { }\n}\n"),
            ["class A 1-16", "constructor A.A 9-15"])

    def test_broken_code(self):
        cf = parse("class A {\n  void M() {\n    if (x) {\n  }\n  void N() { }\n}\n")
        self.assertFalse(cf.clean)
        self.assertEqual(cf.symbols[0]["end"], None)
        cf = parse("class A {\n  int = 3 3;\n  void (;\n  void M(int a { }\n"
                   "  void N() { }\n}\nclass B { void O() { } }\n")
        names = [s["display"] for s in cf.symbols]
        self.assertEqual([n for n in names if n in ("A", "A.N", "B", "B.O")],
                         ["A", "A.N", "B", "B.O"])
        cf = parse("class A { }\n}\nclass B { }\n")
        self.assertEqual(([s["name"] for s in cf.symbols], cf.clean, cf.stopped),
                         (["A", "B"], False, None))
        cf = parse("class A { }\nclass B {\n  void M() {\n")
        self.assertEqual(([s["name"] for s in cf.symbols], cf.stopped), (["A", "B", "M"], 3))
        cf = parse("class A { " * 20000)
        self.assertLess(len(cf.symbols), 100)
        self.assertEqual(cf.stopped, 1)

    def test_layouts(self):
        text = "namespace N;\nclass A\n{\n  void M()\n  {\n  }\n}\n"
        want = ["class A 2-7", "method A.M 4-6"]
        self.assertEqual(listed("\ufeff" + text), want)
        self.assertEqual(listed("class Ünit { void Öffnen() { } }"),
                         ["class Ünit 1-1", "method Ünit.Öffnen 1-1"])
        self.assertEqual(listed(""), [])
        self.assertEqual(listed("@class"), [])
