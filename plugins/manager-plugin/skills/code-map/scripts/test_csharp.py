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
from test_cpp import RepoCase, write  # noqa: E402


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
                   "    public int Size => 1;\n  }\n  extension\n(int)  {\n    static void Go() { }\n"
                   "  }\n  static void Old(this int a) { }\n}\n"),
            ["class Ext 1-10", "property Ext.Size 3-3", "method Ext.Go 7-7", "method Ext.Old 9-9"])

    def test_an_escaped_keyword_is_a_name(self):
        for word in sorted(codemap.CS_MODIFIERS | {
                "class", "struct", "interface", "enum", "record", "namespace", "operator", "this",
                "extension", "where", "using", "get"}):
            text = ("class A {\n  string @K { get; set; }\n  void @K() { }\n  @K Make() => null;\n"
                    "  string I.@K { get { return null; } }\n  const int B = 1, @K = 2;\n"
                    "  class @K { public @K(int a) { } }\n"
                    "#if X\n  void Two(int a)\n#else\n  @K Two(long a)\n#endif\n  { }\n"
                    "  void Last() { }\n}\nclass End { }").replace("@K", "@" + word)
            self.assertEqual(listed(text), [x.replace("K", word) for x in (
                "class A 1-15", "property A.K 2-2", "method A.K 3-3", "method A.Make 4-4",
                "property A.K 5-5", "const A.B 6-6", "const A.K 6-6", "class A.K 7-7",
                "constructor A.K.K 7-7", "method A.Two 9-13", "method A.Two 11-13",
                "method A.Last 14-14", "class End 16-16")], word)

    def test_a_brace_of_no_declaration_closes_no_type(self):
        self.assertEqual(listed("class A {\n  operator { }\n  { int x; }\n  void M() { }\n}"),
                         ["class A 1-5", "method A.M 4-4"])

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

    def test_a_rest_for_each_branch(self):
        """`#else` after a member that ended in an earlier branch: its other rest, no new one."""
        for member, want in (
                ("T N<T>(T v)\n#if A\n where T : I<T>\n { }\n#else\n where T : struct, C<T>\n { }"
                 "\n#endif", ["method A.N 2-8"]),
                ("int V =>\n#if A\n F();\n#elif B\n (long)Get(1);\n#else\n throw new Bad();\n"
                 "#endif", ["property A.V 2-8"]),
                ("A V =>\n#if A\n new A(1);\n#else\n new A(2) { P = 1 }.Go(x => { y(); });\n#endif",
                 ["property A.V 2-6"]),
                ("A f =\n#if A\n new A(1);\n#else\n new A(2);\n#endif", []),
                ("int P { get; }\n#if A\n = 1;\n#else\n = B(2);\n#endif", ["property A.P 2-6"]),
                ("int P { get; }\n#if A\n#else\n = new A(2);\n#endif", ["property A.P 2-5"]),
                ("int P\n#if A\n => 1;\n#else\n { get { return new A(2); } }\n#endif",
                 ["property A.P 2-6"]),
                ("const int C =\n#if A\n 1;\n#else\n 2;\n#endif", ["const A.C 2-6"]),
                ("int V =>\n#if A\n#if B\n 1;\n#else\n 2;\n#endif\n#else\n#if B\n G(3);\n#else\n"
                 " G(4);\n#endif\n#endif", ["property A.V 2-13"]),
                ("static\n#if A\n int B() { }\n#else\n long C() { }\n#endif",
                 ["method A.B 2-4", "method A.C 6-6"]),
                ("void M()\n#if A\n { }\n#else\n#error no\n#endif", ["method A.M 2-4"]),
                ("void M()\n#if A\n { }\n void X() { }\n#else\n { int y; }\n void Y() { }\n#endif",
                 ["method A.M 2-7", "method A.X 5-5", "method A.Y 8-8"]),
                ("class In\n#if A\n : B\n { void X() { } }\n#else\n : C\n { void Y() { } }\n#endif",
                 ["class A.In 2-8", "method A.In.X 5-5", "method A.In.Y 8-8"])):
            text = "class A {\n" + member + "\nvoid Last() { }\n}\nclass End { }"
            n = member.count("\n") + 3
            want = ["class A 1-%d" % (n + 1)] + want + [
                "method A.Last %d-%d" % (n, n), "class End %d-%d" % (n + 2, n + 2)]
            self.assertEqual((listed(text), parse(text).partial), (want, ""), member)

    def test_a_stray_mark_character(self):
        self.assertEqual(listed("class A {\n\x01\n  void M() { }\n}\n\x01"),
                         ["class A 1-4", "method A.M 3-3"])

    def test_rare_words_and_formats(self):
        text = 'class A {\n  string S() {\n    return $"{x:0\\"} by {x:0\\"}";\n  }\n}'
        self.assertEqual(listed(text), ["class A 1-5", "method A.S 2-4"])
        self.assertEqual(listed("var f = record => record with { X = 1 };\nclass B { }"),
                         ["class B 2-2"])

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

    def test_long_input_is_linear(self):
        """Any run of tokens, in a head, a tail or a body: the time grows with its length."""
        shapes = ("namespace \\_1 ", "static $}}", '"""(', "\n#else\n+where ", "delegate ]~",
                  "operator <(", "x<", "}}\n#else\n", "event $@\"", "$\"{", "$@\"{a:", "# ", "@$",
                  "'", "//\n", "/*", "class A { ", "namespace A { ", "class A\n#if X\n#else\n",
                  "#if X\nvoid M()\n#else\n", "void M(int a)\n#if A\n", "a,b=", "[", "(", ")", "}",
                  "extension ", "where T : ", "int P\n#if A\n#else\n", '"""" """', "=> ", "record ",
                  "int P =>\n#if A\n1;\n#else\n2;\n#endif\n", "#if A\n1;\n#else\n", "1;\n#elif B\n",
                  "#if A\n{ }\n#else\n{ }\n#endif\n", "#if A\n: B { }\n#else\n: C { }\n#endif\n")
        for shape in shapes:
            for place in ("class C { public int %s M(int a) { } }", "%s",
                          "class C { public int M(int a) %s { } }",
                          "class C { public int M(int a) { %s } }", "class C { int P =>\n#if A\n%s",
                          "class C { void M()\n#if A\n%s", "class C { class D\n#if A\n%s"):
                t = time.perf_counter()
                parse(place.replace("%s", shape * (50000 // len(shape))))
                self.assertLess(time.perf_counter() - t, 2.0, (shape, place))


ORDERS = (
    "using System;\n"                                        # 1
    "namespace Shop.Core;\n"                                 # 2
    "public interface IStock { int Count(string name); }\n"  # 3
    "[Serializable]\n"                                       # 4
    "public partial class Orders : IStock\n"                 # 5
    "{\n"                                                    # 6
    "    private int place; // Place is a comment\n"         # 7
    "    public Orders(int first) { place = first; }\n"      # 8
    "    /// <summary>Places one.</summary>\n"               # 9
    "    [Mark(\"Place\")]\n"                                # 10
    "    public int Place(Order order)\n"                    # 11
    "    {\n"                                                # 12
    "        return 1;\n"                                    # 13
    "    }\n"                                                # 14
    "    public class Line { }\n"                            # 15
    "    class Plain { }\n"                                  # 16
    "    private class Secret { public class Deep { } }\n"   # 17
    "}\n"                                                    # 18
    "public class MarkAttribute : Attribute { }\n"           # 19
    "public record Order(int Id);\n")                        # 20


class CommandsTest(RepoCase):
    """What `query`, `explore`, `calls`, `changed`, `impact` and the page say about C#."""

    files = {
        "src/Shop.csproj": "<Project/>\n",
        "src/Orders.cs": ORDERS,
        "src/Orders.More.cs": "namespace Shop.Core;\npartial class Orders { int Count() => 1; }\n",
        "src/Use.cs":
            "class Use {\n  [Mark(\"x\")]\n  void Run(Orders orders) {\n"
            "    var o = new Orders(1); // Orders\n    var p = new Shop.Core.Orders(2);\n"
            "    orders.Place(new Order(1));\n    Place<int>(1);\n    F(nameof(Orders.Place));\n"
            "    Func<int> f = orders.Place;\n    Log($\"Place {Place(2)}\");\n  }\n"
            "  void Place<T>(T a) { }\n}\n",
        "src/Lone.cs": "class Lone { }\n",
        "src/Nested.cs": "static class Host { public class OnlyHere { } }\n",
        "src/NestedUser.cs": "class User { OnlyHere x; }\n",
        "src/Many.cs": "class A1 { public class In { } }\nenum A2 { }\nenum A3 { }\nenum A4 { }\n"
                       "enum A5 { }\nenum A6 { }\nclass A7 { }\n",
        "src/Form.Designer.cs": "class APlace { }\n",
        "src/obj/Gen.cs": "class Generated { }\n", "src/bin/Gen.cs": "class Generated { }\n",
        "tools/bin/Tool.cs": "class Tool { }\n",
        "app/store.py": "def Place():\n    pass\n\n\nPlace()\n",
        "app/store.cpp": "void Place() { }\n",
    }

    def test_an_escaped_name_as_a_term(self):
        write(self.root, "src/Lone.cs", "class Esc {\n  int @class() => 1;\n}\n")
        for term in ("@class", "Esc.@class", "class"):
            self.assertIn("src/Lone.cs:2 Esc.class (method)", self.run_ok("query", term))
            self.assertIn("2\t  int @class() => 1;", self.run_ok("explore", term))
            self.assertIn("src/Lone.cs:2 Esc.class (C# method)", self.run_ok("calls", term))

    def test_query(self):
        self.assertEqual(self.run_ok("query", "Place"), (
            "defined:\n  app/store.cpp:1 Place (function)\n  app/store.py:1 Place\n"
            "  src/Orders.cs:11 Orders.Place (method)\n  src/Use.cs:12 Use.Place (method)\n"
            "  src/Form.Designer.cs:1 APlace (class)\npaths: none\n"))
        out = self.run_ok("query", "orders")  # a member by its own name, exact ones and types first
        self.assertEqual(out[:out.index("paths:")], (
            "defined:\n  src/Orders.More.cs:2 Orders (class)\n  src/Orders.cs:5 Orders (class)\n"
            "  src/Orders.cs:8 Orders.Orders (constructor)\n"))
        self.assertIn("  src/Orders.cs (imports not parsed for C#; impact lists files naming its "
                      "types)\n", out)
        self.assertIn("defined:\n  src/Orders.cs:11 Orders.Place (method)\npaths:",
                      self.run_ok("query", "orders.place"))
        self.assertIn("  src/Orders.cs:17 Orders.Secret.Deep (class)\n",
                      self.run_ok("query", "deep"))
        self.assertTrue(self.run_ok("query", "order", "--budget", "40").startswith(
            "defined:\n  src/Orders.cs:20 Order (record)\n"))
        none = ("C#: fields other than const, enum members, positional record parameters, locals, "
                "local functions and top-level statements are not listed; grep for them\n")
        for budget in ((), ("--budget", "500")):
            self.assertEqual(self.run_ok("query", "zzz", *budget),
                             "defined: none\npaths: none\n" + none)

    def test_explore(self):
        out = self.run_ok("explore", "Orders.Place")
        self.assertIn("src/Orders.cs:10-14 method Orders.Place\n10\t    [Mark(\"Place\")]\n", out)
        self.assertIn("callers: not resolved for C#; grep -n -w Place\n", out)
        out = self.run_ok("explore", "Orders")  # every part of a partial type
        self.assertIn("explore Orders: 2 definitions in 2 files\nsrc/Orders.More.cs:2-2 class ", out)
        self.assertIn("src/Orders.cs:4-18 class Orders\n", out)
        self.assertIn("explore Shop.Core.Orders: 2 definitions",
                      self.run_ok("explore", "Shop.Core.Orders"))
        out = self.run_ok("explore", "Orders", "--budget", "560")
        self.assertIn("  10-14 method Orders.Place\n", out)
        out = self.run_ok("explore", "Plac")
        self.assertIn("C#, C/C++: only mapped symbols searched", out)
        self.assertIn("  src/Orders.cs:11 Orders.Place\n", out)
        write(self.root, "src/Lone.cs", "class Lone {\n  void Run() { }\n")
        self.assertIn("(end approximate: braces do not balance in this file)",
                      self.run_ok("explore", "Lone.Run"))

    def test_calls(self):
        out = self.run_ok("calls", "Place")  # also defined in Python and in C++
        self.assertTrue(out.startswith(
            "calls Place\ndefinitions:\n  app/store.cpp:1 Place (C++ function)\n"
            "  app/store.py:1 Place\n  src/Orders.cs:11 Orders.Place (C# method)\n"
            "  src/Use.cs:12 Use.Place (C# method)\ncallers: not resolved for C#; grep -n -w Place\n"
            "callers:\n  app/store.py:5 in (module level)\npossible:\n  src/Use.cs:6 member call\n"
            "  src/Use.cs:7 call\n  src/Use.cs:8 nameof\n  src/Use.cs:9 reference\n"
            "  src/Use.cs:10 call\ntext: "), out)
        self.assertIn(codemap.CS_COVERAGE, out)
        self.assertIn(codemap.CALLS_COVERAGE, out)
        out = self.run_ok("calls", "Orders")
        self.assertIn("callers: not resolved for C#; grep -n -w Orders\npossible:\n"
                      "  src/Orders.cs:8 other definition\n  src/Use.cs:3 reference\n"
                      "  src/Use.cs:4 new\n  src/Use.cs:5 new\n  src/Use.cs:8 nameof\ntext: ", out)
        self.assertTrue(out.endswith(codemap.CS_COVERAGE + "\n"), out)
        self.assertNotIn(codemap.CALLS_COVERAGE, out)
        self.assertIn("possible:\n  src/Orders.cs:10 attribute\n  src/Use.cs:2 attribute\n",
                      self.run_ok("calls", "MarkAttribute"))
        out = self.run_ok("calls", "nowhere", "Log")  # not defined here: its uses
        self.assertIn("calls nowhere\ndefinitions: none found\ncallers: none found\n", out)
        self.assertIn("calls Log\ndefinitions: none found\ncallers: not resolved for C#; "
                      "grep -n -w Log\npossible:\n  src/Use.cs:10 call\n", out)

    def test_kinds(self):
        for line, kind in (("a[X]", "reference"), ("[A(typeof(X))]", "reference"),
                           ("new X()", "new"), ("F(new N.M.X { })", "new"), ("renew X()", "call"),
                           ("new Y().X()", "member call"), ("a?.X<int>()", "member call"),
                           ("X<int> a", "reference"), ("nameof( A.X )", "nameof"),
                           ("F(nameof(A), X)", "reference")):
            at = re.search(r"\bX\b", line)
            self.assertEqual(codemap.cs_kind(line, at.start(), at.end()), kind, line)
        for code, count in (
                ("[X] class C", 1), ("[A, X(1)] void M()", 1), ("void M([X] int a)", 1),
                ("[A][X] class C", 1), ("[A(1), X] class C", 1),
                ("[A(a[0], (b, c)),\n X] int P", 1),
                ("[A(%s), X] int P" % (" " * 900), 1), ("[A(1)]\n[return: N.M.X(2), X] int M()", 2),
                ("F([X] (a) => a)", 1), ("class C<[X] T>", 1),
                ("[method: global::N.X] record R", 1),
                ("a[X]", 0), ("a[0][X]", 0), ("[A(typeof(X), X)] class C", 0), ("F([X, X]);", 0),
                ("int[] a = [X];", 0), ("new D { [X] = 1, [X] = 2 }", 0), ("[X.A, A(X)] int P", 0),
                ("new int[X] { 1 }", 0)):
            marks = codemap.cs_attributes(code)
            self.assertEqual(sum(m.start() in marks for m in re.finditer(r"\bX\b", code)), count,
                             code)
        write(self.root, "src/Nested.cs", "[Obsolete(\"x\"),\n Mark]\nclass P { }\n")
        self.assertIn("  src/Nested.cs:2 attribute\n", self.run_ok("calls", "MarkAttribute"))
        write(self.root, "src/Lone.cs", "class Lone { void M() {" + " Mark(1);" * 50000 + " } }")
        t = time.perf_counter()
        self.assertIn("  src/Use.cs:2 attribute\n", self.run_ok("calls", "MarkAttribute"))
        self.assertLess(time.perf_counter() - t, 20)  # one long line: 50,000 uses on it

    def test_changed(self):
        self.git("commit", "-qm", "one")

        def change(path, old, new):
            text = self.files[path]
            self.assertIn(old, text)
            write(self.root, path, text.replace(old, new))
        change("src/Orders.cs", "return 1;", "return 2;")
        change("src/Use.cs", "F(nameof(Orders.Place));", "F(0);")
        change("src/Lone.cs", "class Lone { }", "class Lone {\n\n  void Run() { }\n}")
        change("src/Many.cs", "class A7 { }", "class A8 { int x; }")
        self.git("commit", "-qam", "two")
        text = self.files["src/Orders.cs"]
        out = self.run_ok("changed", "--base", "HEAD~1", "--head", "HEAD")
        none = "  imported by: not resolved for C#\n"
        self.assertEqual(out, (
            "changed: 4 files\nM src/Lone.cs\n  definitions: Lone, Lone.Run (new)\n" + none
            + "M src/Many.cs\n  definitions: A8 (new), A7 (removed)\n" + none
            + "M src/Orders.cs\n  definitions: Orders.Place\n" + none
            + "M src/Use.cs\n  definitions: Use.Run\n" + none))
        write(self.root, "src/Orders.cs", text.replace("place;", "place, more;").replace(
            "return 1;", "return 2;").replace("Places one", "Places two").replace("using System;",
                                                                                  "using S;"))
        self.git("commit", "-qam", "three")
        self.assertIn("  definitions: (module level), Orders, Orders.Place\n",
                      self.run_ok("changed", "--base", "HEAD~1", "--head", "HEAD"))
        write(self.root, "src/Orders.cs", text.replace("return 1;", "{ return 3;"))  # unbalanced
        self.git("commit", "-qam", "four")
        out = self.run_ok("changed", "--base", "HEAD~1", "--head", "HEAD")
        self.assertIn("  definitions: (module level), Orders\n", out)

    def test_impact(self):
        out = self.run_ok("impact", "src/Orders.cs", "src/Lone.cs", "src/Nested.cs")
        head = "  imports: not parsed for C#; referenced: is by name only\n"
        self.assertEqual(out[out.index("\n") + 1:], (
            "src/Lone.cs\n" + head
            + "  no other C# file names its types (not proof of none)\n"
            "src/Nested.cs\n" + head + "  referenced: Host.OnlyHere: src/NestedUser.cs\n"
            "src/Orders.cs\n" + head + "  referenced: Orders: src/Orders.More.cs, src/Use.cs\n"
            "  referenced: Order: src/Use.cs\n"))

    def test_page(self):
        self.run_ok("build")
        with open(os.path.join(self.root, "docs", "code-map.md"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertEqual(page.count(
            "\nC#: file dependencies are not resolved (a using names a namespace, not a file); "
            "impact <path> lists files naming its types.\n"), 1)
        self.assertIn("\nNot scanned: `.cs` files in `obj/` and `bin/` beside a `.csproj` "
                      "(2 tracked files).\n", page)
        self.assertIn("- `src/Orders.cs` — IStock, Orders, MarkAttribute, Order, Orders.Line, "
                      "Orders.Plain\n", page)
        self.assertIn("- `src/Many.cs` — A1, A2, A3, A4, A5, A6 (+2 more)\n", page)
        self.assertIn("- `tools/bin/Tool.cs` — Tool\n", page)
        self.assertNotIn("Generated", page.split("\n", 6)[-1])
        self.assertNotIn("Most imported", page)

    def test_a_scan_that_was_not_whole_is_said(self):
        """Every command that names C# symbols or the files of them, in the same words."""
        stopped = ("class Broken {\n  void Before() { }\n  void Open() { if (x) {\n"
                   "  void AfterOpen() { }\n}\nclass Later { void LaterM() { } }\n")
        branch = ("class Two {\n#if A\n  void M() {\n#else\n  int OnlyElse => 1;\n  void M() { {\n"
                  "#endif\n  }\n}\n")
        extra = "class Extra { int Size => 1; } }\n"
        for name, text in (("Stop", stopped), ("Branch", branch), ("Extra", extra)):
            write(self.root, "src/%s.cs" % name, text)
        write(self.root, "src/Deep.cs", "namespace A { " * 70 + "class VeryDeep { }" + " }" * 70)
        self.git("add", "-A")
        self.git("commit", "-qm", "one")
        says = "C# not read whole: %s (%s); definitions may be missing, ranges approximate\n"
        first = "only the first branch of each #if read"
        cases = (("Stop", "AfterOpen", "scan stopped at line 3"), ("Branch", "OnlyElse", first),
                 ("Stop", "LaterM", "scan stopped at line 3"),
                 ("Extra", "Size", "braces do not balance"),
                 ("Deep", "VeryDeep", "scan stopped at line 1"))
        for name, term, why in cases:
            line = says % ("src/%s.cs" % name, why)
            for args in (("query", term), ("query", term, "--budget", "400"), ("calls", term),
                         ("query", "src/" + name)):
                self.assertIn("\n" + line, self.run_ok(*args), args)
            self.assertIn(line.strip(), self.run_ok("explore", term))
            self.assertIn("  " + says % ("this file", why),
                          self.run_ok("impact", "src/%s.cs" % name))
        for name, _, _ in cases:
            write(self.root, "src/%s.cs" % name, "class New { }\n")
        self.git("commit", "-qam", "two")
        out = self.run_ok("changed", "--base", "HEAD~1", "--head", "HEAD")
        for _, _, why in cases:
            self.assertIn("  " + says % ("base version", why), out)
        out = self.run_ok("changed", "--base", "HEAD", "--head", "HEAD~1")  # from the base on
        self.assertNotIn("not read whole", out)
        for args in (("query", "New"), ("calls", "New"), ("explore", "New"), ("build",),
                     ("impact", "src/Stop.cs", "src/Use.cs"), ("query", "zzz")):
            self.assertNotIn("not read whole", self.run_ok(*args))  # every scan is whole again
        write(self.root, "src/Stop.cs", stopped)
        self.assertNotIn("not read whole", self.run_ok("query", "Place"))  # a file without it
        self.run_ok("build")
        with open(os.path.join(self.root, "docs", "code-map.md"), encoding="utf-8") as fh:
            self.assertIn("- `src/Stop.cs` — Broken (" + (
                says % ("this file", "scan stopped at line 3")).strip() + ")\n", fh.read())

    def test_an_assembly_attribute_is_no_part_of_a_type(self):
        cf = parse("[assembly: X(1)]\n[module: Y] [Z]\nclass C { }\n")
        self.assertEqual([(s["name"], s["start"], s["end"]) for s in cf.symbols], [("C", 2, 3)])
        cf = parse("using A;\n[assembly: X]\npublic class C { }\n")
        self.assertEqual([(s["name"], s["start"], s["end"]) for s in cf.symbols], [("C", 3, 3)])

    def test_owned_lines(self):
        """A comment belongs to the first symbol of the line under it, a line to the last one."""
        cf = parse("// c\nclass A { int a() { } }\n\n/* d */\n// e\n[X]\nclass B\n{\n  // f\n"
                   "  int b();\n\n  // g\n}\n// h\n")
        self.assertEqual(codemap.cs_owned(cf), {
            codemap.MODULE_LEVEL: "// h\n", "A": "// c\n", "A.a": "class A { int a() { } }\n",
            "B": "/* d */\n// e\n[X]\nclass B\n{\n  // g\n}\n", "B.b": "  // f\n  int b();\n"})

    def test_every_command_is_linear(self):
        """One generated file in shapes that multiply symbols by symbols or by lines: each command
        in seconds; before, one of them took minutes for most of these."""
        size = 80000
        shapes = {
            "comments above many symbols on a line":
                "interface A {\n" + "//\n" * (size // 6) + "int a();" * (size // 16) + "\n}\n",
            "one range for many names":
                "class A { event X\n" + "a,\n" * (size // 6) + "b;\n}\n",
            "one name, braces open":
                "class A { {\n" + "void a() { }\n" * (size // 26) + "\n" * (size // 2) + "}\n",
            "one name on one line, braces open":
                "class A { { " + "void a() { } " * (size // 13) + "}\n",
            "definitions behind comments, braces open":
                "/**/class a { }\n" * (size // 16) + "class B {\n",
            "a long name around many": "class " + "B" * (size // 2) + " {" + "void a();" * (
                size // 18) + "}\n",
            "a long namespace around many": "namespace " + "A." * (size // 4) + "B {\nclass a { "
                + "void a();" * (size // 18) + "}}\n",
            "a long attribute list": "class A { [" + "a(1), " * (size // 6) + "a] void M() { } }\n",
        }
        for shape, text in shapes.items():
            write(self.root, "src/Lone.cs", text)
            self.git("commit", "-qam", "one")
            write(self.root, "src/Lone.cs", text + "class New { }\n")
            self.git("commit", "-qam", "two")
            for args in (("changed", "--base", "HEAD~1", "--head", "HEAD"), ("query", "a"),
                         ("explore", "a"), ("calls", "a"), ("calls", "aAttribute"),
                         ("impact", "src/Lone.cs")):
                t = time.perf_counter()
                self.run_ok(*args)
                self.assertLess(time.perf_counter() - t, 15, (shape, args))

    def test_many_project_folders(self):
        tracked = ["p%d/x.csproj" % n for n in range(12000)] + [
            "p%d/%s/a.cs" % (n, d) for n in range(12000) for d in ("obj/Debug", "bin", "src")]
        t = time.perf_counter()
        kept, cut = codemap.cs_filter(tracked)
        self.assertLess(time.perf_counter() - t, 2)
        self.assertEqual((cut, kept[-1]), (24000, "p11999/src/a.cs"))

    def test_no_csharp_says_nothing_of_it(self):
        info = {"a.py": {"lang": "Python", "symbols": [], "deps": []}}
        self.assertEqual(codemap.cs_section(info, 0, "files"), [])
        self.assertEqual(codemap.query_unread(self.root, "x", ["a.py"], info, []), [])


if __name__ == "__main__":
    unittest.main()
