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
                ('$$"""{{{a}}}"""', "a"), ('$$"""\n  {\n  """', ""), ('$"\\{a}"', "a"),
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
