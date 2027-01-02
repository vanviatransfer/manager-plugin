"""Tests for codemap.py on C, C++ and Unreal Engine code (`references/cpp.md`).
The parser's pattern lists these tests pin: `docs/cpp-parser.md` at the repository root.

python3 -m unittest discover -s <this folder>
"""
import errno
import os
import re
import struct
import subprocess
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
import portability  # noqa: E402  (in the plugin folder)
import codemap  # noqa: E402
from test_codemap import run  # noqa: E402

CLIB_H = (
    "#ifndef CLIB_H\n"                                       # 1
    "#define CLIB_H\n"                                       # 2
    "#include <stddef.h>\n"                                  # 3
    "#define CLIB_MAX(a, b) ((a) > (b) ? (a) : (b))\n"       # 4
    "#define CLIB_VERSION 3\n"                               # 5
    "typedef struct clib_ctx {\n"                            # 6
    "    int refs;\n"                                        # 7
    "} clib_ctx;\n"                                          # 8
    "typedef int (*clib_cb)(void *user, int code);\n"        # 9
    "#ifdef __cplusplus\n"                                   # 10
    "extern \"C\" {\n"                                       # 11
    "#endif\n"                                               # 12
    "int clib_open(clib_ctx *ctx,\n"                         # 13
    "              const char *name);\n"                     # 14
    "void clib_close(clib_ctx *ctx);\n"                      # 15
    "#ifdef __cplusplus\n"                                   # 16
    "}\n"                                                    # 17
    "#endif\n"                                               # 18
    "#if 0\n"                                                # 19
    "int clib_dead(void);\n"                                 # 20
    "#endif\n"                                               # 21
    "#endif\n")                                              # 22

CLIB_C = (
    "#include \"clib.h\"\n"                                  # 1
    "#include <string.h>\n"                                  # 2
    "#include \"missing/config.h\"\n"                        # 3
    "static int helper(int x);\n"                            # 4
    "/* int fake_comment(void) { } */\n"                     # 5
    "int clib_open(clib_ctx *ctx, const char *name)\n"       # 6
    "{\n"                                                    # 7
    "    const char *s = \"}{ clib_close(\";\n"              # 8
    "    char c = '}';\n"                                    # 9
    "    return helper((int)strlen(name));\n"                # 10
    "}\n"                                                    # 11
    "void clib_close(clib_ctx *ctx) { ctx->refs--; }\n"      # 12
    "#if 0\n"                                                # 13
    "int fake_dead(void) { return clib_close(0); }\n"        # 14
    "#endif\n"                                               # 15
    "static int helper(int x) { return x; }\n")              # 16

GEO_HPP = (
    "#pragma once\n"                                         # 1
    "#include <vector>\n"                                    # 2
    "namespace geo { namespace detail {\n"                   # 3
    "template <typename T>\n"                                # 4
    "struct Holder { T value; };\n"                          # 5
    "} }\n"                                                  # 6
    "namespace geo {\n"                                      # 7
    "enum class Kind : int { Circle, Square };\n"            # 8
    "class Shape\n"                                          # 9
    "{\n"                                                    # 10
    "public:\n"                                              # 11
    "    explicit Shape(Kind k) : kind_{k} {}\n"             # 12
    "    virtual ~Shape() = default;\n"                      # 13
    "    [[nodiscard]] virtual double area() const;\n"       # 14
    "    template <class U>\n"                               # 15
    "    static constexpr U scale(const U& u,\n"             # 16
    "                             double by) noexcept;\n"    # 17
    "private:\n"                                             # 18
    "    Kind kind_;\n"                                      # 19
    "};\n"                                                   # 20
    "using ShapeList = std::vector<Shape>;\n"                # 21
    "inline int twice(int x) { return 2 * x; }\n"            # 22
    "}\n"                                                    # 23
    "namespace geo::io {\n"                                  # 24
    "struct Writer { int fd; };\n"                           # 25
    "}\n")                                                   # 26

GEO_CPP = (
    "#include \"geo.hpp\"\n"                                 # 1
    "\n"                                                     # 2
    "namespace geo {\n"                                      # 3
    "\n"                                                     # 4
    "double Shape::area() const\n"                           # 5
    "{\n"                                                    # 6
    "    return twice(2) * 1.5;\n"                           # 7
    "}\n"                                                    # 8
    "\n"                                                     # 9
    "}  // namespace geo\n"                                  # 10
    "\n"                                                     # 11
    "static double total(const geo::ShapeList& shapes,\n"    # 12
    "                    double start)\n"                    # 13
    "{\n"                                                    # 14
    "    double sum = start;\n"                              # 15
    "    for (const auto& s : shapes) { sum += s.area(); }\n"  # 16
    "    return sum;\n"                                      # 17
    "}\n")                                                   # 18

USE_CPP = (
    "#include <geo/shapes.h>\n"     # under modern/include: followed
    "#include <geo.hpp>\n"          # modern/geo.hpp is not under an include folder: not followed
    "#include <cstdio>\n"
    "int use() { return area(); }\n")

NET_H = (
    "#pragma once\n"                                                         # 1
    "#include \"CoreMinimal.h\"\n"                                           # 2
    "#include \"MyNet.generated.h\"\n"                                       # 3
    "DECLARE_DELEGATE_RetVal_OneParam(bool, FCanFire, int32);\n"             # 4
    "DECLARE_DYNAMIC_DELEGATE_RetVal(int32, FGetAmmo);\n"                    # 5
    "UCLASS()\n"                                                             # 6
    "class MYGAME_API UMyNet : public UObject\n"                             # 7
    "{\n"                                                                    # 8
    "\tGENERATED_BODY()\n"                                                   # 9
    "public:\n"                                                              # 10
    "\tUFUNCTION(Server, Reliable, WithValidation)\n"                        # 11
    "\tvoid ServerFire(int32 Shots);\n"                                      # 12
    "\tUFUNCTION(BlueprintNativeEvent)\n"                                    # 13
    "\tvoid OnReady();\n"                                                    # 14
    "\tUMyNet() = default;\n"                                                # 15
    "\tUMyNet(const UMyNet&) = delete;\n"                                    # 16
    "\toperator bool() const { return true; }\n"                             # 17
    "};\n")                                                                  # 18

NET_CPP = (
    "#include \"MyNet.h\"\n"                                                 # 1
    "void UMyNet::ServerFire_Implementation(int32 Shots) {}\n"               # 2
    "bool UMyNet::ServerFire_Validate(int32 Shots) { return Shots > 0; }\n"  # 3
    "void UMyNet::OnReady_Implementation() {}\n"                             # 4
    "UMyNet::UMyNet(const UMyNet& Other) {}\n")                              # 5

CASCADE = (  # each line once made the lines after it vanish
    "auto name() -> std::string { return {}; }\n"                                    # 1
    "int after1() { return 1; }\n"                                                   # 2
    "auto loc() const -> const std::locale& { return l; }\n"                         # 3
    "int after2() { return 2; }\n"                                                   # 4
    "template <class T> auto get(T t) -> decltype(std::declval<T>()) { return t; }\n"  # 5
    "struct Cfg { int v; };\n"                                                       # 6
    "template <class T> void swap2(T& a) noexcept(noexcept(T(a))) { }\n"             # 7
    "int after3() { return 3; }\n"                                                   # 8
    "int *(pick)(void) { return 0; }\n"                                              # 9
    "int after4() { return 4; }\n"                                                   # 10
    "template <typename T, typename = std::enable_if_t<(sizeof(T) > 4)>>\n"          # 11
    "void big(T t) {}\n"                                                             # 12
    "int after5() { return 5; }\n"                                                   # 13
    "MYLIB_EXPORT template <typename T> class Box { T v; };\n"                       # 14
    "int after6() { return 6; }\n"                                                   # 15
    "void (*get_cb(void))(int) { return 0; }\n"                                      # 16
    "int after7() { return 7; }\n"                                                   # 17
    "decltype(auto) ref(Foo& f) { return f.x; }\n"                                   # 18
    "SOME_MACRO(x) weird thing() junk { }\n"                                         # 19
    "int after8() { return 8; }\n"                                                   # 20
    "class K {\n"                                                                    # 21
    " public:\n"                                                                     # 22
    "  auto size() const -> std::size_t { return 0; }\n"                             # 23
    "  void reset() {}\n"                                                            # 24
    "  operator bool() const { return true; }\n"                                     # 25
    "  int count() const { return 1; }\n"                                            # 26
    "};\n")                                                                          # 27

BUILD_CS = (
    "using UnrealBuildTool;\n"
    "\n"
    "public class MyGame : ModuleRules\n"
    "{\n"
    "\tpublic MyGame(ReadOnlyTargetRules Target) : base(Target)\n"
    "\t{\n"
    "\t\tPublicDependencyModuleNames.AddRange(new string[] {\n"
    "\t\t\t\"Core\", \"CoreUObject\", \"Engine\", // the basics\n"
    "\t\t\t\"MyTools\" });\n"
    "\t\tPrivateDependencyModuleNames.Add(\"Slate\");\n"
    "\t\t// PrivateDependencyModuleNames.Add(\"Commented\");\n"
    "\t}\n"
    "}\n")

ACTOR_H = (
    "#pragma once\n"                                                     # 1
    "\n"                                                                 # 2
    "#include \"CoreMinimal.h\"\n"                                       # 3
    "#include \"GameFramework/Actor.h\"\n"                               # 4
    "#include \"MyTypes.h\"\n"                                           # 5
    "#include \"MyActor.generated.h\"\n"                                 # 6
    "\n"                                                                 # 7
    "DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnHit, float, Damage);\n"  # 8
    "\n"                                                                 # 9
    "UCLASS(Blueprintable)\n"                                            # 10
    "class MYGAME_API AMyActor : public AActor\n"                        # 11
    "{\n"                                                                # 12
    "\tGENERATED_BODY()\n"                                               # 13
    "\n"                                                                 # 14
    "public:\n"                                                          # 15
    "\tAMyActor();\n"                                                    # 16
    "\n"                                                                 # 17
    "\tUFUNCTION(BlueprintCallable, Category = \"Combat\")\n"            # 18
    "\tvoid Fire(float Power);\n"                                        # 19
    "\n"                                                                 # 20
    "\tUPROPERTY(BlueprintAssignable)\n"                                 # 21
    "\tFOnHit OnHit;\n"                                                  # 22
    "\n"                                                                 # 23
    "\tint32 GetAmmo() const { return Ammo; }\n"                         # 24
    "\n"                                                                 # 25
    "protected:\n"                                                       # 26
    "\tvirtual void BeginPlay() override;\n"                             # 27
    "\n"                                                                 # 28
    "\tUFUNCTION()\n"                                                    # 29
    "\tvoid HandleHit(float Damage);\n"                                  # 30
    "\n"                                                                 # 31
    "private:\n"                                                         # 32
    "\tUPROPERTY(EditAnywhere)\n"                                        # 33
    "\tint32 Ammo = 3;\n"                                                # 34
    "};\n")                                                              # 35

ACTOR_CPP = (
    "#include \"MyActor.h\"\n"                                           # 1
    "#include \"ToolLib.h\"\n"                                           # 2
    "#include \"Kismet/GameplayStatics.h\"\n"                            # 3
    "\n"                                                                 # 4
    "AMyActor::AMyActor()\n"                                             # 5
    "{\n"                                                                # 6
    "\tPrimaryActorTick.bCanEverTick = false;\n"                         # 7
    "}\n"                                                                # 8
    "\n"                                                                 # 9
    "void AMyActor::Fire(float Power)\n"                                 # 10
    "{\n"                                                                # 11
    "\tif (Power > 0) { OnHit.Broadcast(Power); }\n"                     # 12
    "\tUE_LOG(LogMyGame, Log, TEXT(\"Fire %f\"), Power);\n"              # 13
    "}\n"                                                                # 14
    "\n"                                                                 # 15
    "void AMyActor::BeginPlay()\n"                                       # 16
    "{\n"                                                                # 17
    "\tSuper::BeginPlay();\n"                                            # 18
    "\tOnHit.AddDynamic(this, &AMyActor::HandleHit);\n"                  # 19
    "\tFTimerHandle Handle;\n"                                           # 20
    "\tGetWorldTimerManager().SetTimer(Handle, this, &AMyActor::Fire, 1.0f);\n"  # 21
    "\tFTimerDelegate Later;\n"                                          # 22
    "\tLater.BindUFunction(this, FName(\"Fire\"));\n"                    # 23
    "\tUToolLib::Help(this);\n"                                          # 24
    "}\n"                                                                # 25
    "\n"                                                                 # 26
    "void AMyActor::HandleHit(float Damage)\n"                           # 27
    "{\n"                                                                # 28
    "\tFire(Damage);\n"                                                  # 29
    "}\n")                                                               # 30

TYPES_H = (
    "#pragma once\n"
    "#include \"CoreMinimal.h\"\n"
    "#include \"MyTypes.generated.h\"\n"
    "\n"
    "DECLARE_LOG_CATEGORY_EXTERN(LogMyGame, Log, All);\n"
    "\n"
    "UENUM(BlueprintType)\n"
    "enum class EWeapon : uint8\n"
    "{\n"
    "\tSword UMETA(DisplayName = \"Sword\"),\n"
    "\tBow\n"
    "};\n"
    "\n"
    "USTRUCT(BlueprintType)\n"
    "struct FWeaponData\n"
    "{\n"
    "\tGENERATED_BODY()\n"
    "\n"
    "\tUPROPERTY(EditAnywhere, BlueprintReadWrite)\n"
    "\tint32 Rounds = 0;\n"
    "};\n")

GAME_CPP = (
    "#include \"MyTypes.h\"\n"
    "#include \"Modules/ModuleManager.h\"\n"
    "\n"
    "DEFINE_LOG_CATEGORY(LogMyGame);\n"
    "IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, MyGame, \"MyGame\");\n")

TOOL_H = (
    "#pragma once\n"
    "#include \"CoreMinimal.h\"\n"
    "#include \"Kismet/BlueprintFunctionLibrary.h\"\n"
    "#include \"ToolLib.generated.h\"\n"
    "\n"
    "UCLASS()\n"
    "class MYTOOLS_API UToolLib : public UBlueprintFunctionLibrary\n"
    "{\n"
    "\tGENERATED_BODY()\n"
    "public:\n"
    "\tUFUNCTION(BlueprintPure, Category = \"Tools\")\n"
    "\tstatic int32 Help(UObject* Context);\n"
    "};\n")

TOOL_CPP = (
    "#include \"ToolLib.h\"\n"
    "\n"
    "int32 UToolLib::Help(UObject* Context)\n"
    "{\n"
    "\treturn Context ? 1 : 0;\n"
    "}\n")


def write(root, rel, data):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def make_fixture(root):
    """A plain C library, modern C++ and a small Unreal project with a plugin, in one git
    repository (nothing committed; the files are added to the index)."""
    for rel, data in (
            ("clib/include/clib.h", CLIB_H), ("clib/src/clib.c", CLIB_C),
            ("modern/geo.hpp", GEO_HPP), ("modern/geo.cpp", GEO_CPP),
            ("MyGame.uproject", '{"FileVersion": 3, "Modules": [{"Name": "MyGame"}]}\n'),
            ("Source/MyGame/MyGame.Build.cs", BUILD_CS),
            ("Source/MyGame/Public/MyActor.h", ACTOR_H),
            ("Source/MyGame/Private/MyActor.cpp", ACTOR_CPP),
            ("Source/MyGame/Public/MyTypes.h", TYPES_H),
            ("Source/MyGame/Private/MyGame.cpp", GAME_CPP),
            ("Source/MyGame/Public/MyNet.h", NET_H), ("Source/MyGame/Private/MyNet.cpp", NET_CPP),
            ("modern/use.cpp", USE_CPP),
            ("modern/include/geo/shapes.h", "#pragma once\nint area();\n"),
            ("Plugins/MyTools/MyTools.uplugin", '{"FileVersion": 3}\n'),
            ("Plugins/MyTools/Source/MyTools/MyTools.Build.cs",
             BUILD_CS.replace("MyGame", "MyTools").replace('"MyTools" });', '"Core" });')),
            ("Plugins/MyTools/Source/MyTools/Public/ToolLib.h", TOOL_H),
            ("Plugins/MyTools/Source/MyTools/Private/ToolLib.cpp", TOOL_CPP),
            ("Intermediate/Build/Win64/MyActor.generated.h", "void generated_only();\n"),
            ("Binaries/Win64/Game.h", "void binary_only();\n"),
            ("Plugins/MyTools/Intermediate/Gen.h", "void plugin_generated();\n"),
            ("Saved/Logs/x.cpp", "void saved_only() {}\n"),
            ("Content/BP_Actor.uasset", b"\x00\x01binary AMyActor Fire\x00"),
            ("Content/Main.umap", b"\x00\x02binary\x00")):
        write(root, rel, data)
    subprocess.run(["git", "init", "-q", root], check=True)
    subprocess.run(["git", "-C", root, "add", "-A"], check=True)


class CppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = portability.temp_dir()
        self.root = self.tmp.name
        make_fixture(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_ok(self, *args):
        code, out = run(*args, "--root", self.root)
        self.assertEqual(code, 0, out)
        return out

    def page(self):
        self.run_ok("build")
        with open(os.path.join(self.root, "docs", "code-map.md"), encoding="utf-8") as fh:
            return fh.read()

    def entry_line(self, page, path):
        lines = [x for x in page.split("\n") if x.startswith("- `%s` —" % path)
                 and "imported by" not in x]
        self.assertEqual(len(lines), 1, page)
        return lines[0]

    def test_symbols_on_the_page(self):
        page = self.page()
        self.assertEqual(self.entry_line(page, "clib/include/clib.h"),
                         "- `clib/include/clib.h` — clib_ctx, clib_cb, clib_open, clib_close, "
                         "CLIB_MAX, CLIB_VERSION")  # no clib_dead (`#if 0`), no guard; macros last
        self.assertEqual(self.entry_line(page, "clib/src/clib.c"),
                         "- `clib/src/clib.c` — clib_open, clib_close, helper")
        self.assertEqual(self.entry_line(page, "modern/geo.cpp"),
                         "- `modern/geo.cpp` — Shape::area, total, geo")
        self.assertIn("- `Source/MyGame/Public/MyActor.h` — FOnHit, AMyActor [UCLASS "
                      "Blueprintable], AMyActor::Fire [UFUNCTION BlueprintCallable], "
                      "AMyActor::OnHit [UPROPERTY BlueprintAssignable], AMyActor::HandleHit "
                      "[UFUNCTION]\n", page)
        self.assertIn("- `Source/MyGame/Public/MyTypes.h` — LogMyGame, EWeapon [UENUM "
                      "BlueprintType], FWeaponData [USTRUCT BlueprintType], FWeaponData::Rounds "
                      "[UPROPERTY BlueprintReadWrite]\n", page)
        self.assertIn("- `Source/MyGame/Private/MyGame.cpp` — LogMyGame\n", page)
        for gone in ("generated_only", "binary_only", "plugin_generated", "saved_only",
                     "Intermediate", "fake_comment", "fake_dead", "clib_dead"):
            self.assertNotIn(gone, page.split("## Unreal Engine")[0] + page.split(
                "Binary assets")[1])

    def test_modern_symbols(self):
        with open(os.path.join(self.root, "modern", "geo.hpp"), encoding="utf-8") as fh:
            cf = codemap.CppFile("modern/geo.hpp", fh.read())
        got = [("::".join(s["qual"]), s["kind"], s["line"], s["start"], s["end"])
               for s in cf.symbols]
        self.assertTrue(cf.clean)
        self.assertEqual(got, [
            ("geo", "namespace", 3, 3, 6), ("geo::detail", "namespace", 3, 3, 6),
            ("geo::detail::Holder", "struct", 5, 4, 5), ("geo", "namespace", 7, 7, 23),
            ("geo::Kind", "enum class", 8, 8, 8), ("geo::Shape", "class", 9, 9, 20),
            ("geo::Shape::Shape", "method", 12, 12, 12),
            ("geo::Shape::~Shape", "defaulted method", 13, 13, 13),
            ("geo::Shape::area", "method declaration", 14, 14, 14),
            ("geo::Shape::scale", "method declaration", 16, 15, 17),
            ("geo::ShapeList", "using", 21, 21, 21), ("geo::twice", "function", 22, 22, 22),
            ("geo::io", "namespace", 24, 24, 26), ("geo::io::Writer", "struct", 25, 25, 25)])

    def test_query_kinds_and_declarations(self):
        out = self.run_ok("query", "clib_open")
        self.assertIn("  clib/include/clib.h:13 clib_open (function declaration)\n", out)
        self.assertIn("  clib/src/clib.c:6 clib_open (function)\n", out)
        out = self.run_ok("query", "Fire")
        self.assertIn("MyActor.cpp:10 AMyActor::Fire (method; UFUNCTION BlueprintCallable)", out)

    def test_pairing_direction_scope_and_overloads(self):
        h = codemap.CppFile("p.h", "namespace a { void f(); }\nvoid g(int x);\n"
                                   "void g(int x, int y);\nvoid k(int x);\n"
                                   "namespace a { void h(); }\nvoid h();\n")
        c = codemap.CppFile("p.cpp", "void f() {}\nvoid g(int x, int y) {}\nvoid k() {}\n"
                                     "void g() {}\nnamespace a { void h() {} }\n")
        codemap.cpp_link({"p.h": h, "p.cpp": c})
        got = {(s["name"], s["line"]): [(d["path"], d["line"]) for d in s.get("declared", ())]
               for s in c.symbols if not s["decl"]}
        self.assertEqual(got, {
            ("f", 1): [],                  # top level: not the `a::f` declaration
            ("g", 2): [("p.h", 3)],        # the overload with two parameters
            ("k", 3): [("p.h", 4)],        # the only candidate, whatever its parameters
            ("g", 4): [],                  # two overloads, neither without parameters
            ("a", 5): [], ("h", 5): [("p.h", 5)]})  # `a::h`, not the top-level `h`

    def test_default_arguments_requires_and_lowercase_tails(self):
        cf = codemap.CppFile("d.cpp", "void f1(int a = 0) __THROW { }\nvoid f2() { }\n"
                                      "static void f4(int b = 1) __wur { }\n"
                                      "int f6(int c = 2) const_fn { return 0; }\nvoid f7() { }\n"
                                      "void z(int a = 0) __nonnull((1)) _NOEXCEPT { }\n"
                                      "template <class T>\nrequires std::integral<T> && "
                                      "(sizeof(T) > 2)\nT twice(T x) { return x; }\n"
                                      "template <class T> requires Small<T>\nstruct Box { };\n"
                                      "int after() { return 0; }\n")
        self.assertEqual([(s["name"], s["line"], s["start"]) for s in cf.symbols], [
            ("f1", 1, 1), ("f2", 2, 2), ("f4", 3, 3), ("f7", 5, 5), ("z", 6, 6),
            ("twice", 9, 7), ("Box", 11, 10), ("after", 12, 12)])  # `const_fn`: unclassified

    def test_brace_initializer_chain_is_linear(self):
        for n in (4000, 16000):
            text = "int a0{1}" + "".join(", a%d{1}" % i for i in range(1, n)) + ";\nint z() {}\n"
            t = time.perf_counter()
            cf = codemap.CppFile("b.cpp", text)
            self.assertLess(time.perf_counter() - t, 1.0, n)
            self.assertEqual([s["name"] for s in cf.symbols], ["z"])

    def test_destructor_and_operator_names(self):
        write(self.root, "modern/ops.hpp", "struct V {\n  bool operator==(const V& o) const;\n"
                                           "  ~V();\n};\n")
        write(self.root, "modern/ops.cpp", "#include \"ops.hpp\"\n"
                                           "bool V::operator==(const V& o) const { return true; }\n"
                                           "V::~V() {}\n")
        subprocess.run(["git", "-C", self.root, "add", "-A"], check=True)
        for name, head in (("~V", "modern/ops.cpp:3-3 method V::~V"),
                           ("V::~V", "modern/ops.cpp:3-3 method V::~V"),
                           ("~ V", "modern/ops.cpp:3-3 method V::~V"),
                           ("operator==", "modern/ops.cpp:2-2 method V::operator=="),
                           ("V::operator ==", "modern/ops.cpp:2-2 method V::operator==")):
            out = self.run_ok("explore", name)
            self.assertIn(head, out)
            out = self.run_ok("calls", name)
            self.assertIn("definitions:\n  %s %s (C++ method)" % (
                head.split()[0].split("-")[0], head.split()[2]), out)

    def test_calls_wording_for_cpp_only_names(self):
        out = self.run_ok("calls", "Fire")
        self.assertIn("\ncoverage: C/C++ calls are not resolved: ", out)
        self.assertNotIn("static Python calls", out)
        self.assertNotIn("not parsed as Python", out)

    def test_definition_in_a_class_body_pairs_only_with_its_own_class(self):
        h = codemap.CppFile("n.h", "struct Node { ~Node(); void f(); };\n")
        c = codemap.CppFile("c.h", "namespace c { struct Node { ~Node() {} void f() {} }; }\n"
                                   "Node::~Node() {}\n")
        codemap.cpp_link({"n.h": h, "c.h": c})
        got = {("::".join(s["qual"]), s["line"]): len(s.get("declared", ()))
               for s in c.symbols if s["kind"] == "method"}
        self.assertEqual(got, {("c::Node::~Node", 1): 0, ("c::Node::f", 1): 0,
                               ("Node::~Node", 2): 1})

    def test_rpc_declaration_names_its_bodies(self):
        out = self.run_ok("explore", "ServerFire")
        self.assertIn("MyNet.h:11-12 method declaration UMyNet::ServerFire [UFUNCTION Server] "
                      "(bodies: ServerFire_Implementation, ServerFire_Validate)\n", out)

    def test_hidden_friend_is_a_namespace_function(self):
        h = codemap.CppFile("k.h", "namespace n {\nstruct FKey {\n  int A;\n"
                                   "  friend unsigned GetTypeHash(const FKey& K) { return K.A; }\n"
                                   "  bool Same(const FKey& K) const { return true; }\n};\n"
                                   "unsigned GetTypeHash(const FKey& K);\n}\n")
        codemap.cpp_link({"k.h": h})
        got = {("::".join(s["qual"]), s["kind"], s["parent"] is None): len(s.get("declared", ()))
               for s in h.symbols if s["name"] in ("GetTypeHash", "Same")}
        self.assertEqual(got, {("n::GetTypeHash", "function", True): 1,
                               ("n::GetTypeHash", "function declaration", True): 0,
                               ("n::FKey::Same", "method", False): 0})

    def test_asm_label_and_sal_annotation_tails(self):
        cf = codemap.CppFile("asm.h", "int MD5(const char*) __asm__(\"x\");\n"
                                      "int SHA1(const char*) asm(\"y\");\n"
                                      "int SHA2(const char*) __asm(\"z\");\n"
                                      "HRESULT DOIT(int) _Requires_lock_held_(cs);\n"
                                      "HRESULT DONE(_In_ int a) _Acquires_lock_(cs) "
                                      "_Check_return_;\n"
                                      "int RUN(int) _Success_(return == 0) { return 0; }\n")
        self.assertEqual([(s["name"], s["kind"]) for s in cf.symbols], [
            ("MD5", "function declaration"), ("SHA1", "function declaration"),
            ("SHA2", "function declaration"), ("DOIT", "function declaration"),
            ("DONE", "function declaration"), ("RUN", "function")])

    def test_specifiers_before_friend(self):
        h = codemap.CppFile("f.h", "namespace n {\nstruct W {\n"
                                   "  inline friend bool operator==(W, W) { return true; }\n"
                                   "  constexpr friend bool operator<(W, W) { return true; }\n"
                                   "  constexpr inline friend int g(W) { return 1; }\n"
                                   "  inline friend int h(W);\n"
                                   "  inline int k() { return 0; }\n};\n}\n")
        self.assertEqual([("::".join(s["qual"]), s["kind"], s["parent"] is None)
                          for s in h.symbols], [
            ("n", "namespace", True), ("n::W", "struct", True),
            ("n::operator==", "function", True), ("n::operator<", "function", True),
            ("n::g", "function", True), ("n::W::k", "method", False)])

    def test_operator_name_is_not_a_longer_operator(self):
        write(self.root, "modern/eq.hpp", "struct Widget {\n"
                                          "  Widget& operator=(const Widget& o);\n"
                                          "  bool operator==(const Widget& o) const;\n"
                                          "  bool operator<(const Widget& o) const;\n};\n")
        write(self.root, "modern/eq.cpp", "#include \"eq.hpp\"\n"
                                          "void f(Widget a, Widget b) {\n"
                                          "  a.operator=(b);\n"
                                          "  a.operator==(b);\n"
                                          "  a.operator<=(b);\n"
                                          "  a.operator<<(b);\n}\n")
        subprocess.run(["git", "-C", self.root, "add", "-A"], check=True)
        out = self.run_ok("calls", "Widget::operator=")
        self.assertIn("  modern/eq.cpp:3 member call\n", out)
        self.assertNotIn("modern/eq.cpp:4", out)
        self.assertNotIn("modern/eq.hpp:3", out)
        out = self.run_ok("calls", "Widget::operator<")
        self.assertIn("possible: none found", out)
        self.assertEqual(codemap.name_word("operator==").findall("operator==(x) f::operator==<T>"
                                                                 "() operator==x"),
                         ["operator==", "operator=="])  # template arguments: the same name
        self.assertEqual(codemap.name_word("operator<").findall(
            "operator<<(a) operator<=(a) operator<=>(a) operator<(a)"), ["operator<"])
        self.assertEqual(codemap.name_word("operator-").findall(
            "operator--() operator->() operator-=(a) operator-(a)"), ["operator-"])
        self.assertEqual(codemap.name_word("f").pattern, r"(?<!\w)f(?!\w)")
        # 0.9.30: `operator new` and `operator new[]` (also `delete`) are two operators.
        self.assertEqual(codemap.name_word("operator new").findall(
            "operator new(n) operator new[](n) operator new [](n) operator newer"),
            ["operator new"])
        self.assertEqual(codemap.name_word("operator delete[]").findall(
            "operator delete(p) operator delete[](p)"), ["operator delete[]"])

    def test_macro_call_before_the_name(self):
        cf = codemap.CppFile("hb.c", "static inline void HB_PRINTF_FUNC(7, 8)\n"
                                     "_hb_debug_msg(const char *what, int level)\n{\n}\n"
                                     "void UE_DEPRECATED(5.1, \"x\") Old(int a);\n")
        self.assertEqual([(s["name"], s["kind"]) for s in cf.symbols],
                         [("_hb_debug_msg", "function"), ("Old", "function declaration")])

    def test_comment_inside_a_define_keeps_it_going(self):
        cf = codemap.CppFile("m.c", "#define BEGIN(x) \\\n  do { /* open a \\\n"
                                    "  scope */ \\\n    x; \\\n  } while (0)\n"
                                    "int after_macro(void) { return 1; }\n")
        self.assertEqual([(s["name"], s["kind"]) for s in cf.symbols],
                         [("BEGIN", "macro"), ("after_macro", "function")])
        self.assertTrue(cf.clean)

    def test_stopped_scan_named_by_explore_and_calls(self):
        write(self.root, "modern/stop.c", "int good(void) { return 1; }\nint broken(void) {\n"
                                          "  if (x) {\n  return 0;\n}\n"
                                          "int lost(void) { return good(); }\n")
        subprocess.run(["git", "-C", self.root, "add", "-A"], check=True)
        note = ("scan stopped in modern/stop.c (line 2), before a line naming it (a bracket "
                "never closes; definitions after that line are not read)")
        self.assertIn("; %s); near matches:" % note, self.run_ok("explore", "lost"))
        self.assertIn("\n%s\n" % note, self.run_ok("calls", "lost"))
        self.assertNotIn("scan stopped", self.run_ok("calls", "clib_open"))

    def test_implicit_calls_and_shell_safe_hints(self):
        write(self.root, "modern/ops.hpp", "struct V {\n  V();\n  ~V();\n"
                                           "  explicit operator bool() const;\n};\n")
        write(self.root, "modern/ops.cpp", "#include \"ops.hpp\"\nV::V() {}\nV::~V() {}\n"
                                           "V::operator bool() const { return true; }\n")
        subprocess.run(["git", "-C", self.root, "add", "-A"], check=True)
        for name, why in (("~V", "destructors run implicitly"),
                          ("operator  bool", "operators are mostly called implicitly"),
                          ("V::V", "constructors run implicitly")):
            out = self.run_ok("calls", name)
            self.assertIn("; %s" % why, out.split("\ntext: ")[1].split("\n")[0])
            if "\npossible: none found" in out:
                self.assertIn("\npossible: none found (%s" % why, out)
        out = self.run_ok("explore", "operator  bool")
        self.assertIn("modern/ops.cpp:4-4 method V::operator bool", out)
        self.assertIn("run calls 'operator bool' (text occurrences) or grep -n -F -w "
                      "'operator bool'\n", out)
        self.assertIn("run calls '~V' (text occurrences) or grep -n -F -w '~V'\n",
                      self.run_ok("explore", "~V"))
        self.assertIn("; named without a call at ", self.run_ok("calls", "V::V"))
        self.assertNotIn("passed or stored", self.run_ok("calls", "V::V"))

    def test_includes_counted_and_resolved(self):
        page = self.page()
        self.assertIn("9 `#include` lines resolved to tracked files (`\"...\"`, and `<...>` under "
                      "the project's include folders). Not followed, only counted: 4 `<...>` "
                      "includes not found there, 13 `\"...\"` includes not found among the "
                      "tracked files (engine, system or generated headers), 0 computed "
                      "(`#include MACRO`). Not found most often: `*.generated.h` (4), "
                      "`CoreMinimal.h` (4)", page)
        self.assertIn(" 1 more name a path that ends a tracked file's path but is under no "
                      "include folder this tool reads", page)  # `<geo.hpp>`
        self.assertIn("- `Plugins/MyTools/Source/MyTools/Public/ToolLib.h` — imported by 2 files",
                      page)  # from its own module and, through the module roots, from MyGame
        self.assertIn("## Most imported (Python, JavaScript and TypeScript local imports, C and "
                      "C++ `#include`s)", page)
        out = self.run_ok("query", "MyActor.h")
        self.assertIn("  Source/MyGame/Public/MyActor.h (imported by 1 local files; 3 of its "
                      "includes not followed)\n    <- Source/MyGame/Private/MyActor.cpp\n", out)

    def test_angle_includes(self):
        out = self.run_ok("impact", "modern/include/geo/shapes.h")
        self.assertIn("  imported by: modern/use.cpp\n", out)
        out = self.run_ok("impact", "modern/geo.hpp")
        self.assertIn("  imported by: modern/geo.cpp\n", out)
        self.assertIn("  not followed: possibly imported by modern/use.cpp (an `#include` path "
                      "found under no include folder read, ending only this file's path)\n", out)
        out = self.run_ok("query", "geo.hpp")
        self.assertIn("  modern/geo.hpp (imported by 1 local files; 1 of its includes not "
                      "followed)\n    <- modern/geo.cpp\n"
                      "    possibly imported by modern/use.cpp (not followed: an unresolved "
                      "`#include` ends this path)\n", out)

    def test_unbalanced_keeps_the_scan_that_read_further(self):
        text = ("#if X\nint g() {}\n#else\nint g(x, {\n#endif\nint c() {}\n"
                "namespace n {\nint d() {}\n")  # every branch: stops at 4; the first: to the end
        cf = codemap.CppFile("u.cpp", text)
        self.assertEqual((cf.clean, cf.stopped), (False, None))
        self.assertEqual([s["name"] for s in cf.symbols], ["g", "c", "n", "d"])
        cf = codemap.CppFile("v.cpp", "int a() {}\nint g(x, {\nint c() {}\n")
        self.assertEqual((cf.clean, cf.stopped, [s["name"] for s in cf.symbols]),
                         (False, 2, ["a"]))
        self.assertIn("(end approximate: braces do not balance in this file; scan stopped at "
                      "line 2)", codemap.cpp_entry(cf, cf.symbols[0])["note"])
        info = {"v.cpp": {"symbols": [("a", 1)], "stopped": 2}}
        self.assertEqual(codemap.file_lines(info, ["v.cpp"], "codemap.py"),
                         ["- `v.cpp` — a (scan stopped at line 2: a bracket never closes)"])

    def test_tails_never_backtrack(self):
        """Macro words, `__attribute__((...))` and `__declspec(...)` after a parameter list:
        matched or refused at once, each word whole."""
        tails = (" ABSL_MUST_USE_RESULT_AND_LIFETIME_BOUND_ATTRIBUTE_X" * 6 + " x",
                 ' ENGINE_DEPRECATED(5.1, "Use the other one") CONST_QUALIFIED_THING' * 6 + " +",
                 " __attribute__((nonnull(1, 2))) __declspec(dllexport)" * 8 + " ?")
        for tail in tails:
            for rx in (codemap.C_TAIL_DEF, codemap.C_TAIL_DECL):
                t = time.perf_counter()
                self.assertIsNone(rx.match(tail.lstrip()))
                self.assertLess(time.perf_counter() - t, 1.0, tail)
        for text in ("A<B>::" * 25 + "x y z(int a) {}\n",
                     "int f(int a)" + tails[0] + ";\nint g() {}\n",
                     "template <class T> struct S" + "<T" * 30 + " {};\nint h() {}\n",
                     "void " + "A<(b) c>::" * 200 + "f(int) {}\n",
                     "class " + "N<x>::" * 500 + "M<y> : public B {};\n"):
            t = time.perf_counter()
            codemap.CppFile("p.cpp", text)
            self.assertLess(time.perf_counter() - t, 1.0, text)
        cf = codemap.CppFile("p.cpp", 'void F() const ENGINE_DEPRECATED(5.1, "Use G") '
                                      "ABSL_ATTRIBUTE_LIFETIME_BOUND __attribute__((pure)) {}\n"
                                      "int G(int a) __declspec(noinline) noexcept;\n")
        self.assertEqual([(s["name"], s["kind"]) for s in cf.symbols],
                         [("F", "function"), ("G", "function declaration")])

    def test_deep_template_specialisations(self):
        cf = codemap.CppFile("r.h", "template <typename R>\nstruct formatter<\n    R, char,\n"
                                    "    enable_if_t<bool_constant<kind<R, char>::value != 0 &&\n"
                                    "        is_fmt<wrap<R>>::value>::value>> {\n"
                                    "  void parse(int x) {}\n};\n")
        self.assertEqual([(s["qual"], s["line"]) for s in cf.symbols],
                         [(["formatter"], 2), (["formatter", "parse"], 6)])

    def test_names_never_hold_line_breaks(self):
        cf = codemap.CppFile("t.cpp", "template <>\nvoid Box<int,\n  std::map<int, int>>::"
                                      "put(int a) {}\ntemplate <typename T>\nstruct Spec<T,\n"
                                      "  int> { int z; };\nvoid Outer<A<B>>::Inner<C>::go() {}\n")
        self.assertEqual([(s["qual"], s["kind"]) for s in cf.symbols], [
            (["Box", "put"], "function"), (["Spec"], "struct"),
            (["Outer", "Inner", "go"], "function")])

    def test_cascade_triggers_hide_nothing(self):
        cf = codemap.CppFile("c.cpp", CASCADE)
        self.assertTrue(cf.clean)
        got = {"::".join(s["qual"]): s["line"] for s in cf.symbols}
        for name, n in (("name", 1), ("after1", 2), ("loc", 3), ("after2", 4), ("get", 5),
                        ("Cfg", 6), ("swap2", 7), ("after3", 8), ("pick", 9), ("after4", 10),
                        ("big", 12), ("after5", 13), ("Box", 14), ("after6", 15),
                        ("get_cb", 16), ("after7", 17), ("ref", 18), ("after8", 20),
                        ("K", 21), ("K::size", 23), ("K::reset", 24), ("K::operator bool", 25),
                        ("K::count", 26)):
            self.assertEqual(got.get(name), n, (name, got))
        k = [s for s in cf.symbols if s["name"] == "K"][0]
        e = codemap.cpp_entry(cf, k)
        self.assertEqual([m["name"] for m in e["members"]],
                         ["K::size", "K::reset", "K::operator bool", "K::count"])
        self.assertEqual([(s["start"], s["end"]) for s in cf.symbols if s["name"] == "big"],
                         [(11, 12)])

    def test_unreal_rpc_retval_and_special_members(self):
        with open(os.path.join(self.root, "Source/MyGame/Public/MyNet.h"), encoding="utf-8") as fh:
            cf = codemap.CppFile("Source/MyGame/Public/MyNet.h", fh.read())
        kinds = {"::".join(s["qual"]): s["kind"] for s in cf.symbols}
        self.assertEqual(kinds["FCanFire"], "delegate")
        self.assertEqual(kinds["FGetAmmo"], "dynamic delegate")
        self.assertNotIn("bool", kinds)
        self.assertEqual(kinds["UMyNet::UMyNet"], "deleted method")
        self.assertEqual(kinds["UMyNet::operator bool"], "method")
        out = self.run_ok("explore", "ServerFire")
        self.assertIn("explore ServerFire: 3 definitions in 2 files\n", out)
        self.assertIn("Source/MyGame/Private/MyNet.cpp:2-2 method "
                      "UMyNet::ServerFire_Implementation [UFUNCTION Server] (declared "
                      "Source/MyGame/Public/MyNet.h:12)", out)
        self.assertIn("Source/MyGame/Private/MyNet.cpp:3-3 method UMyNet::ServerFire_Validate", out)
        out = self.run_ok("explore", "OnReady")
        self.assertIn("MyNet.cpp:4-4 method UMyNet::OnReady_Implementation [UFUNCTION "
                      "BlueprintNativeEvent]", out)
        out = self.run_ok("explore", "UMyNet::UMyNet")  # not paired with `= delete`
        self.assertIn("Source/MyGame/Private/MyNet.cpp:5-5 method UMyNet::UMyNet\n", out)
        self.assertIn("Source/MyGame/Public/MyNet.h:16-16 deleted method UMyNet::UMyNet\n", out)
        self.assertNotIn("no definition", out)

    def test_impact(self):
        out = self.run_ok("impact", "Source/MyGame/Public/MyTypes.h")
        self.assertIn("  imported by: Source/MyGame/Private/MyGame.cpp, "
                      "Source/MyGame/Public/MyActor.h\n", out)
        self.assertIn("  depth 2: Source/MyGame/Private/MyActor.cpp\n", out)
        out = self.run_ok("impact", "clib/include/clib.h")
        self.assertIn("  imported by: clib/src/clib.c\n", out)

    def test_changed_definitions(self):
        git = ["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(git + ["commit", "-qm", "one"], check=True)
        path = os.path.join(self.root, "Plugins/MyTools/Source/MyTools/Private/ToolLib.cpp")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        write(self.root, "Plugins/MyTools/Source/MyTools/Private/ToolLib.cpp",
              text.replace("1 : 0", "2 : 0"))
        subprocess.run(git + ["commit", "-qam", "two"], check=True)
        out = self.run_ok("changed", "--base", "HEAD~1", "--head", "HEAD")
        self.assertIn("M Plugins/MyTools/Source/MyTools/Private/ToolLib.cpp\n"
                      "  definitions: UToolLib::Help\n", out)

    def test_export_macros(self):
        cf = codemap.CppFile("lib.h", "class MYLIB_EXPORT Node : public Base { int f(); };\n"
                                      "MYLIB_PUBLIC(const char *) lib_version(void);\n"
                                      "TEST(Suite, Case) { lib_version(); }\n")
        self.assertEqual([("::".join(s["qual"]), s["kind"]) for s in cf.symbols],
                         [("Node", "class"), ("Node::f", "method declaration"),
                          ("lib_version", "function declaration")])

    def test_unreal_section(self):
        page = self.page()
        self.assertIn("projects: `MyGame.uproject`; plugins: `Plugins/MyTools/MyTools.uplugin`.",
                      page)
        self.assertIn("- `MyGame` (`Source/MyGame`) → public: Core, CoreUObject, Engine, MyTools; "
                      "private: Slate\n", page)
        self.assertIn("- `MyTools` (`Plugins/MyTools/Source/MyTools`) → public: Core, "
                      "CoreUObject, Engine; private: Slate\n", page)
        self.assertNotIn("Commented", page)
        self.assertIn("of the project and its plugins (4 tracked files).", page)
        self.assertIn("Binary assets (`.uasset`, `.umap`: 2 tracked files) are not read for this "
                      "map: `calls <name>` lists the Blueprints and levels whose saved references "
                      "name that C++ name.", page)
        self.assertNotIn("Intermediate/Build", self.run_ok("query", "generated_only"))

    def test_no_unreal_without_project_files(self):
        out = codemap.unreal_filter(["Intermediate/a.h", "src/b.c"])
        self.assertEqual(out, (["Intermediate/a.h", "src/b.c"], 0))

    def test_explore_exact_ranges(self):
        out = self.run_ok("explore", "AMyActor::Fire")
        self.assertIn("Source/MyGame/Private/MyActor.cpp:10-14 method AMyActor::Fire [UFUNCTION "
                      "BlueprintCallable] (declared Source/MyGame/Public/MyActor.h:19)\n", out)
        self.assertIn("explore AMyActor::Fire: 1 definition in 1 file\n", out)  # as typed
        self.assertIn("callers: not resolved for C/C++; run calls AMyActor::Fire (text "
                      "occurrences) or grep -n -w Fire\n", out)
        out = self.run_ok("explore", "clib_open")
        self.assertIn("clib/src/clib.c:6-11 function clib_open (declared clib/include/clib.h:13)\n"
                      " 6\tint clib_open(", out)  # braces in strings and chars skipped
        out = self.run_ok("explore", "total")
        self.assertIn("modern/geo.cpp:12-18 function total\n", out)
        out = self.run_ok("explore", "AMyActor")  # the class, not its constructor
        self.assertIn("explore AMyActor: 1 definition in 1 file\n"
                      "Source/MyGame/Public/MyActor.h:10-35 class AMyActor [UCLASS Blueprintable]",
                      out)

    def test_explore_no_source_no_closing_line(self):
        out = self.run_ok("explore", "AMyActor", "--budget", "300")
        self.assertIn("body not shown: read Source/MyGame/Public/MyActor.h:10-35\n", out)
        self.assertNotIn("the source above", out)

    def test_explore_class_members(self):
        text = "class Big {\npublic:\n" + "".join(
            "    int f%d() {\n%s    }\n" % (i, "        x++;\n" * 8) for i in range(3)) + "};\n"
        text += "int Big::g() { return 1; }\n"
        cf = codemap.CppFile("big.h", text)
        big = [s for s in cf.symbols if s["name"] == "Big"][0]
        e = codemap.cpp_entry(cf, big)
        lines = codemap.explore_fit(e, 400)
        self.assertEqual(lines[:5], ["big.h:1-33 class Big", " 1\tclass Big {",
                                     "  3-12 method Big::f0", "  13-22 method Big::f1",
                                     "  23-32 method Big::f2"])

    def test_explore_fallback_range(self):
        text = ("int ok(void) { return 1; }\nvoid broken(int x)\n{\n    if (x) {\n"
                "        x++;\n}\n\nint later(void) { return 2; }\n")
        cf = codemap.CppFile("b.c", text)
        self.assertFalse(cf.clean)
        heads = [codemap.explore_header(codemap.cpp_entry(cf, s)) for s in cf.symbols]
        self.assertEqual(heads, [
            "b.c:1-1 function ok (end approximate: braces do not balance in this file; scan "
            "stopped at line 3)",
            "b.c:2-8 function broken (end approximate: braces do not balance in this file; "
            "scan stopped at line 3)"])

    def test_ifdef_branches_first_branch(self):
        text = ("#ifdef A\nvoid f(int x) {\n#else\nvoid f(long x) {\n#endif\n    g();\n}\n"
                "void h(void) {}\n")
        cf = codemap.CppFile("b.c", text)
        self.assertTrue(cf.clean)
        self.assertEqual([(s["name"], s["start"], s["end"]) for s in cf.symbols],
                         [("f", 2, 7), ("h", 8, 8)])

    def test_calls_reasons(self):
        out = self.run_ok("calls", "Fire")
        self.assertIn("definitions:\n  Source/MyGame/Private/MyActor.cpp:10 AMyActor::Fire (C++ "
                      "method) [UFUNCTION BlueprintCallable] (declared "
                      "Source/MyGame/Public/MyActor.h:19)\n", out)
        self.assertIn("callers: not resolved for C/C++ (possible: lists its text occurrences)\n",
                      out)
        for line in ("MyActor.cpp:21 delegate binding (SetTimer)",
                     "MyActor.cpp:23 delegate binding by name (BindUFunction)",
                     "MyActor.cpp:29 call", "MyActor.cpp:13 string"):
            self.assertIn(line, out)
        text = [x for x in out.split("\n") if x.startswith("text: ")][0]
        for part in ("C/C++ not resolved: overloads, templates, macros, virtual dispatch, "
                     "function pointers and delegates",
                     "bound to a delegate or timer at 2 places (called through it)",
                     "UFUNCTION: may be called by reflection or from Blueprints (blueprints: lists "
                     "saved references)", "; grep the rest"):
            self.assertIn(part, text)
        self.assertIn("\nblueprints: no reference found\nblueprint files: 0 read, 2 not readable "
                      "(not an Unreal asset)\ntext: ", out)
        self.assertIn("\ncoverage: ", out)
        out = self.run_ok("calls", "HandleHit")
        self.assertIn("MyActor.cpp:19 delegate binding (AddDynamic)", out)
        out = self.run_ok("calls", "clib_close")
        self.assertIn("1 line in `#if 0` blocks, not listed", out)
        self.assertIn("clib/src/clib.c:8 string", out)
        out = self.run_ok("calls", "UToolLib::Help")
        self.assertIn("Plugins/MyTools/Source/MyTools/Private/ToolLib.cpp:3 UToolLib::Help (C++ "
                      "method) [UFUNCTION BlueprintPure]", out)
        self.assertIn("MyActor.cpp:24 qualified call", out)


GOLDEN = {  # a Python, JavaScript and TypeScript project; its output under 0.9.26
    "app/main.py": "from app import util\nfrom app.util import Helper\n\n\ndef run():\n"
                   "    return Helper().go(util.VALUE)\n",
    "app/util.py": "VALUE = 1\n\n\nclass Helper:\n    def go(self, x):\n        return x\n",
    "web/index.ts": "import { x } from './lib';\nexport function start(): number { return x; }\n",
    "web/lib.ts": "export const x = 1;\nexport class Box {}\n",
    "web/app.js": "const lib = require('./util');\nfunction boot() { return lib.y; }\n"
                  "module.exports = { boot };\n",
    "web/util.js": "exports.y = 2;\n",
    "tools/run.sh": "#!/bin/sh\necho hi\n",
    "tests/test_util.py": "from app.util import Helper\n\n\ndef test_go():\n"
                          "    assert Helper().go(1) == 1\n",
}
GOLDEN_SHA256 = "01867c31d39d8215adc2a51a362fc8487d6d8137b4f7074d0206ea5c7ce80fe4"


class RepoCase(unittest.TestCase):
    """A git repository of `self.files`, each text written and added."""

    files = {}

    def setUp(self):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        for rel, data in self.files.items():
            write(self.root, rel, data)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        self.git("add", "-A")

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c",
                        "user.email=t@example.com"] + list(args), check=True, capture_output=True)

    def run_ok(self, *args):
        code, out = run(*args, "--root", self.root)
        self.assertEqual(code, 0, out)
        return out


def asset(v5, paths=(), nodes=(), words=(), pad=0, v4=522, flags=0, magic=b"\xc1\x83\x2a\x9e"):
    """The bytes of an Unreal asset: made up, in the layout of UE5 format `v5` (0: UE4). `paths`:
    the imports, each with its outers, `nodes`: (the parent's path or None, member, a GUID?, on
    itself?), `words`: more names, `pad`: kilobytes of names before the import table."""
    names = ["MemberParent", "ObjectProperty", "MemberName", "NameProperty", "MemberGuid",
             "StructProperty", "Guid", "bSelfContext", "BoolProperty"]

    def name(text):  # as Unreal stores it: `Weapon_2` is `Weapon`, number 3
        m = re.match(r"(.+)_(0|[1-9]\d*)$", text)
        text, number = (m.group(1), int(m.group(2)) + 1) if m else (text, 0)
        if text not in names:
            names.append(text)
        return struct.pack("<2i", names.index(text), number)

    def text(x):
        wide = not x.isascii()
        x = (x + "\0").encode("utf-16-le" if wide else "ascii")
        return struct.pack("<i", -len(x) // 2 if wide else len(x)) + x

    def tag(member, kind, size):
        return name(member) + name(kind) + struct.pack("<2i", size, 0) + b"\0" * (
            1 + (v5 == 1011))
    index, imports = {}, b""
    for path in [*paths, *(n[0] for n in nodes if n[0])]:
        for i in range(1, len(path) + 1):
            if path[:i] not in index:
                imports += name("/Script/CoreUObject") + name("Object") + struct.pack(
                    "<i", index.get(path[:i - 1], 0)) + name(path[i - 1]) + b"\0" * (
                        12 if v5 >= 1003 else 8)
                index[path[:i]] = -len(index) - 1
    body = b""
    for parent, member, guid, own in nodes:
        if parent:
            body += tag("MemberParent", "ObjectProperty", 4) + struct.pack("<i", index[parent])
        body += tag("MemberName", "NameProperty", 8) + name(member)
        if guid:
            body += tag("MemberGuid", "StructProperty", 16)[:24] + name("Guid") + b"\0" * (
                17 + (v5 == 1011)) + b"\7" * 16
        if own:
            body += tag("bSelfContext", "BoolProperty", 0)[:24] + b"\1\0" + b"\0" * (v5 == 1011)
        body += name("None") + name("None")
    for word in words:
        name(word)
    names += ["%s%d" % ("x" * 1000, i) for i in range(pad)]
    table = b"".join(text(x) + b"\0" * 4 for x in names)

    def header(name_at, import_at):
        size = b"\0" * 24 if v5 >= 1016 else b""
        legacy = -9 if v5 >= 1016 else -8 if v5 else -7
        return magic + struct.pack("<3i", legacy, 864, v4) + (
            struct.pack("<i", v5) if v5 else b"") + b"\0" * 4 + size + struct.pack(
            "<i", 1) + b"\5" * 20 + (b"" if size else b"\0" * 4) + text("/Game/Any") + \
            struct.pack("<I2i", flags, len(names), name_at) + b"\0" * (8 if v5 >= 1008 else 0) + \
            text("") + b"\0" * 16 + struct.pack("<2i", len(index), import_at)
    at = len(header(0, 0))
    return header(at, at + len(table)) + table + imports + body + magic


GUN = ("/Script/MyGame", "Gun")


class BlueprintCallsTest(RepoCase):
    """`calls` lists the Unreal assets whose saved references name a C++ name."""

    files = {
        "MyGame.uproject": "{}\n",
        "Source/MyGame/MyGame.Build.cs": "public class MyGame : ModuleRules {}\n",
        "Source/MyGame/Public/Gun.h":
            "DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnEmpty);\n"
            "UCLASS()\nclass MYGAME_API AGun : public AActor\n{\npublic:\n"
            "\tDECLARE_DYNAMIC_DELEGATE(FOnJam);\n"
            "\tUFUNCTION(BlueprintCallable)\n\tvoid Fire();\n"
            "\tUFUNCTION(Server, Reliable)\n\tvoid Reload();\n"
            "\tUPROPERTY(BlueprintReadOnly)\n\tint32 Rounds;\n"
            "\tUPROPERTY()\n\tint32 Weapon_2;\n"
            "\tUPROPERTY()\n\tint32 Weapon;\n"
            "\tvoid Plain();\n};\n"
            "USTRUCT()\nstruct FShot\n{\n\tint32 A;\n};\n"
            "UENUM()\nenum class EMode : uint8\n{\n\tOne\n};\n",
        "Source/MyGame/Private/Gun.cpp":
            "#include \"Gun.h\"\nvoid AGun::Fire() {}\nvoid AGun::Plain() {}\n"
            "void AGun::Reload_Implementation() {}\n",
    }

    def put(self, **assets):
        """Write and add `Content/<name>.uasset` files (`Name_umap`: a level)."""
        for name, data in assets.items():
            name = name.replace("_umap", ".umap") if name.endswith("_umap") else name + ".uasset"
            write(self.root, "Content/" + name, data)
        self.git("add", "-A")

    def blueprints(self, *args):
        """The `blueprints` lines of `calls`, up to the `text:` line."""
        out = self.run_ok("calls", *args)
        self.assertNotIn("unused", out)
        return out[out.index("\nblueprints") + 1:out.index("\ntext: ")].split("\n")

    def test_every_format_version(self):
        for v5 in (0, 1004, 1008, 1011, 1012, 1017, 1018):
            self.put(**{"V%d" % v5: asset(v5, [GUN + ("Fire",)], [
                (GUN, "Rounds", False, False), (None, "Made", True, True),
                (None, "Reload", False, True)])})
        found = ["  Content/V%d.uasset " % v for v in (0, 1004, 1008, 1011, 1012, 1017, 1018)]
        head = "blueprints (saved references, not calls proven to run):"
        end = "blueprint files: 7 read"
        self.assertEqual(self.blueprints("AGun::Fire"), [
            head, *(x + "refers to MyGame.Gun.Fire" for x in found), end])
        self.assertEqual(self.blueprints("Rounds"), [
            head, *(x + "refers to MyGame.Gun.Rounds" for x in found), end])
        itself = "names Reload on itself: inherited, or its own component or member"
        for name in ("Reload", "Reload_Implementation"):
            self.assertEqual(self.blueprints(name), [head, *(x + itself for x in found), end])

    def test_what_is_not_listed(self):
        self.put(Engine=asset(1012, [("/Script/Engine", "Gun", "Fire")]),
                 Class=asset(1012, [("/Script/MyGame", "Bow", "Fire")],
                             [(("/Script/MyGame", "Bow"), "Fire", False, False)]),
                 Made=asset(1012, [], [(None, "Fire", True, True)]),
                 Word=asset(1012, [GUN], words=["Fire"]), Other=asset(1012, [GUN]))
        self.assertEqual(self.blueprints("Fire"), [
            "blueprints: no reference found",
            "blueprint files: 5 read; the bare name is in 4 more"])
        self.assertIn("none found is no proof that a name has no use",
                      self.run_ok("calls", "Fire"))

    def test_every_kind_of_name(self):
        module = GUN[:1]
        self.put(A=asset(1013, [GUN, module + ("Shot",), module + ("EMode",),
                                module + ("OnEmpty__DelegateSignature",),
                                GUN + ("OnJam__DelegateSignature",)]),
                 Level_umap=asset(1013, [GUN], words=["Any"]),
                 Far=asset(1013, [GUN], pad=80))  # its tables end past the first read
        for name, stored, files in (
                ("AGun", "Gun", ("A.uasset", "Far.uasset", "Level.umap")),
                ("FShot", "Shot", ("A.uasset",)), ("EMode", "EMode", ("A.uasset",)),
                ("FOnEmpty", "OnEmpty__DelegateSignature", ("A.uasset",)),
                ("FOnJam", "Gun.OnJam__DelegateSignature", ("A.uasset",))):
            self.assertEqual(self.blueprints(name)[1:-1], [
                "  Content/%s refers to MyGame.%s" % (f, stored) for f in files], name)

    def test_a_lower_case_name_after_the_prefix(self):
        write(self.root, "Source/MyGame/Public/my.h",
              "UCLASS()\nclass Amy_gameMode : public AActor\n{\n"
              "\tUFUNCTION()\n\tvoid Shoot();\n};\n"
              "USTRUCT()\nstruct FmyShot\n{\n\tint32 A;\n};\n"
              "DECLARE_DYNAMIC_DELEGATE(FmyEvent);\n")
        mode, old = ("/Script/MyGame", "my_gameMode"), ("/Script/MyGame", "my_old")
        self.put(A=asset(1012, [mode + ("Shoot",), ("/Script/MyGame", "myShot"), old + ("Draw",),
                                ("/Script/MyGame", "myEvent__DelegateSignature")]))
        for name, stored in (
                ("Amy_gameMode", "my_gameMode"), ("Amy_gameMode::Shoot", "my_gameMode.Shoot"),
                ("FmyShot", "myShot"), ("FmyEvent", "myEvent__DelegateSignature"),
                ("Amy_old", "my_old"), ("Amy_old::Draw", "my_old.Draw"),
                ("my_old", "my_old"), ("my_old::Draw", "my_old.Draw")):
            self.assertEqual(self.blueprints(name)[1:-1], [
                "  Content/A.uasset refers to MyGame." + stored], name)

    def test_utf16_name(self):
        data = asset(1012, [("/Script/MyGame", "Şut"), GUN + ("Fire",)])
        self.assertIn("Şut", codemap.ue_header(data)[1])
        self.put(W=data)
        self.assertEqual(self.blueprints("Fire")[1], "  Content/W.uasset refers to MyGame.Gun.Fire")

    def test_numbered_names(self):
        self.put(Two=asset(1012, [], [(GUN, "Weapon_2", False, False)]),
                 One=asset(1012, [], [(GUN, "Weapon", False, False)]))
        self.assertEqual(self.blueprints("Weapon_2")[1:], [
            "  Content/Two.uasset refers to MyGame.Gun.Weapon_2",
            "blueprint files: 2 read; the bare name is in 1 more"])
        self.assertEqual(self.blueprints("Weapon")[1:], [
            "  Content/One.uasset refers to MyGame.Gun.Weapon",
            "blueprint files: 2 read; the bare name is in 1 more"])

    def test_names_with_no_definition_left(self):
        self.put(Old=asset(1012, [("/Script/MyGame", "Bow")],
                           [(("/Script/MyGame", "Bow"), "Draw", False, False)]),
                 Engine=asset(1012, [("/Script/Engine", "Bow", "Draw")]))
        head = ("blueprints (no C++ definition found; saved references to this project's "
                "modules):")
        end = "blueprint files: 2 read; the bare name is in 1 more"
        for name in ("Draw", "ABow::Draw"):
            self.assertEqual(self.blueprints(name), [
                head, "  Content/Old.uasset refers to MyGame.Bow.Draw", end])
        self.assertEqual(self.blueprints("ABow"), [
            head, "  Content/Old.uasset refers to MyGame.Bow", end])
        self.assertEqual(self.blueprints("AGun::Draw")[0], "blueprints: no reference found")

    def test_removed_names_as_typed(self):
        module = "/Script/MyGame"
        self.put(B=asset(1012, [(module, "Item", "Use"), (module, "AmmoGone__DelegateSignature"),
                                (module, "Gun", "AmmoOut__DelegateSignature")]),
                 A=asset(1012, [(module, "Item", "Use")], words=["light"]))
        for name in ("Item::Use", "UItem::Use"):  # the owner as stored, and as in C++
            self.assertEqual(self.blueprints(name)[1:-1], [
                "  Content/%s.uasset refers to MyGame.Item.Use" % f for f in "AB"], name)
        for name in ("AmmoGone", "FAmmoGone"):
            self.assertEqual(self.blueprints(name)[1:-1], [
                "  Content/B.uasset refers to MyGame.AmmoGone__DelegateSignature"], name)
        self.assertEqual(self.blueprints("AGun::AmmoOut")[1:-1], [
            "  Content/B.uasset refers to MyGame.Gun.AmmoOut__DelegateSignature"])
        self.assertIn("in 1 more", self.blueprints("Flight")[-1])  # a class `light`
        self.assertEqual(self.blueprints("AGun::Flight")[-1], "blueprint files: 2 read")
        with mock.patch.object(codemap, "CALLS_LIMIT", 1):  # the kept lines are the first
            self.assertEqual(self.blueprints("Item::Use")[1:3], [
                "  Content/A.uasset refers to MyGame.Item.Use", "  … 1 more (rerun with --all)"])
            ask = codemap.ue_ask("Item.Use", [], False, {"Source/MyGame": module})
            files = ["Content/B.uasset", "Content/A.uasset"]  # in any order
            self.assertIn("Content/A.uasset", codemap.ue_blueprints(
                self.root, files, [ask], False)[0][1])

    def test_files_that_are_not_read(self):
        good = asset(1012, [GUN + ("Fire",)], [(GUN, "Fire", False, False)])
        self.put(Good=good, Gone=good, Cut=good[:-30],
                 Lfs=b"version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 9\n",
                 New=asset(1019, [GUN]), Plain=asset(0, [GUN], v4=0), Text=b"none\n",
                 Cooked=asset(1012, [GUN], flags=0x80000000), Ue4=asset(0, [GUN], v4=519),
                 Tail=good[:-4] + b"\0" * 4, Index=good.replace(struct.pack("<i", -1), struct.pack("<i", -99)))
        os.remove(os.path.join(self.root, "Content", "Gone.uasset"))
        lines = self.blueprints("Fire")
        self.assertEqual(lines[-1], (
            "blueprint files: 1 read, 1 git-LFS pointer, 1 not on disk, 8 not readable (1 cooked, "
            "1 newer format 1019, 1 not an Unreal asset, 1 older format 519, 1 unversioned, "
            "3 damaged)"))
        self.assertIn("  Content/Good.uasset refers to MyGame.Gun.Fire", lines)
        with mock.patch.object(codemap, "UE_READ", (64 << 10, 8 << 20, 100)):
            self.assertIn("3 over 100 MB", self.blueprints("Fire")[-1])
        with mock.patch.object(codemap, "is_link", lambda path: path.endswith("Content")), \
                self.assertRaisesRegex(codemap.Unread, "symlink"):  # a linked folder on the way
            codemap.ue_asset(self.root, "Content/Good.uasset", [], [])
        self.put(Far=asset(1012, [GUN + ("Fire",)], pad=80))
        with mock.patch.object(codemap, "UE_READ", (100, 200, 100 << 20)):
            self.assertIn("damaged or tables past 8 MB", self.blueprints("Fire")[-1])

    def test_damaged_bytes(self):
        good = asset(1012, [GUN + ("Fire",)], [(GUN, "Fire", True, True), (None, "Fire", 0, 1)])
        read = 0
        for end in range(len(good)):  # cut at every byte; then every integer made huge or negative
            for data in (good[:end], good[:end] + b"\xff\xff\xff\x7f" + good[end + 4:],
                         good[:end] + b"\xff" * 4 + good[end + 4:]):
                try:
                    head = codemap.ue_header(data)
                    found = list(codemap.ue_references(data, *head))
                except (codemap.Unread, struct.error, IndexError, ValueError):
                    continue  # what `calls` counts as not readable
                read += 1
                self.assertLessEqual(len(found), 2)
        self.assertGreater(read, 100)

    def test_a_ring_of_outers_and_a_flood_of_lines_end(self):
        names, ring = ["/Script/MyGame", "Fire"], [(-2, 1, 0), (-1, 1, 0)]
        self.assertEqual(codemap.ue_path(names, ring, -1), ("Fire",) * 4)
        for index in (-1, 2):
            self.assertRaises(codemap.Unread, codemap.ue_name, names, index, 0)
        many = asset(1012, [("/Script/MyGame", "C%d" % i, "Draw") for i in range(1001)])
        self.put(Many=many)
        lines = self.blueprints("Draw")
        self.assertEqual(lines[-2:], ["  … 961 more (rerun with --all)",
                                      "blueprint files: 0 read, 1 not readable (damaged)"])
        self.assertEqual(len(self.blueprints("Draw", "--all")), 1 + 1001 + 1)
        self.put(Again=many)  # only the lines to print are kept, of all files together
        self.assertEqual(self.blueprints("Draw")[-2], "  … 1962 more (rerun with --all)")
        self.assertIn("  Content/Again.uasset refers to MyGame.C0.Draw", self.blueprints("Draw"))
        with mock.patch.object(codemap, "UE_LINES", 1500):
            lines = self.blueprints("Draw", "--all")
        self.assertEqual((len(lines), lines[-2]), (1 + 1500 + 2, "  … 502 more"))

    def test_only_calls_of_an_unreal_name_opens_an_asset(self):
        self.put(A=asset(1012, [GUN + ("Fire",)]))
        self.git("commit", "-qm", "one")
        write(self.root, "Source/MyGame/Private/Gun.cpp",
              "#include \"Gun.h\"\nvoid AGun::Fire() { }\n")
        write(self.root, "Source/MyGame/Private/util.cpp", "int util() { return 1; }\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "two")
        pointer = ("\nBlueprint references are not read here: run calls <name> for a changed "
                   "Unreal name\n")
        opened, real = [], open

        def spy(path, *args, **kwargs):
            opened.append(str(path))
            return real(path, *args, **kwargs)
        revs = ("--base", "HEAD~1", "--head", "HEAD")
        with mock.patch("builtins.open", spy):
            self.run_ok("build")
            self.run_ok("check")
            self.assertNotIn("\nblueprint", self.run_ok("query", "Fire").lower())
            for args in (("changed",) + revs, ("impact", "Source/MyGame/Public/Gun.h")):
                out = self.run_ok(*args)  # line 2, where the line cap cannot cut it
                self.assertEqual(out.split("\n")[1], pointer.strip(), out)
            self.assertNotIn(pointer, self.run_ok("impact", "Source/MyGame/Private/util.cpp"))
            for name in ("Plain", "util"):
                self.assertNotIn("\nblueprint", self.run_ok("calls", name))
            self.assertEqual([x for x in opened if x.endswith("uasset")], [])
            self.blueprints("Fire")
        self.assertEqual(len([x for x in opened if x.endswith("uasset")]), 1)
        self.put(A=b"other bytes")
        self.assertIn("current: ", self.run_ok("check"))

    def test_pointer_for_a_removed_name(self):
        self.put(A=asset(1012, [GUN]))
        write(self.root, "Source/MyGame/Private/util.cpp", "int util() { return 1; }\nint b;\n")
        write(self.root, "tool.py", "def f():\n    pass\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "one")
        revs = ("--base", "HEAD~1", "--head", "HEAD")
        for path, data, pointed in (
                ("tool.py", "x = 1\n", False),
                ("Source/MyGame/Private/util.cpp", "int util() { return 2; }\nint b;\n", False),
                ("Source/MyGame/Private/util.cpp", "int b;\n", True)):
            write(self.root, path, data)
            self.git("add", "-A")
            self.git("commit", "-qm", "next")
            out = self.run_ok("changed", *revs)
            self.assertEqual("Blueprint references are not read here" in out, pointed, out)

    def test_no_assets_no_new_line(self):
        out = self.run_ok("calls", "Fire") + self.run_ok("calls", "Gone") + self.run_ok(
            "impact", "Source/MyGame/Public/Gun.h")
        self.assertIn("from Blueprints (assets are not read); ", out)
        self.assertNotIn("\nblueprint", out.lower())
        self.assertNotIn("coverage of blueprints", out)


class MakerMacroTest(RepoCase):
    """`MACRO(name) {` is the function `name` when the project's own `#define` says so."""

    files = {
        "tests/harness.hpp":
            "#pragma once\n#define UNIT_TEST(name)                    \\\n"
            "    static void name();                     \\\n"
            "    static const Entry name##_entry(#name, &name); \\\n    static void name()\n",
        "tests/alpha.cpp":
            "#include \"harness.hpp\"\nnamespace suite {\nUNIT_TEST(wakes_up) {\n  check(1);\n}\n"
            "UNIT_TEST(\n    falls_asleep)\n{\n  check(2);\n}\n}\nvoid plain() {}\n",
    }

    @staticmethod
    def made(define, use="MAKE(alpha, beta) {\n}\n", *more):
        """The functions of a file using the macros that other files define."""
        cfiles = {"use.cpp": codemap.CppFile("use.cpp", use)}
        for n, text in enumerate((define,) + more):
            cfiles["m%d.h" % n] = codemap.CppFile("m%d.h" % n, text)
        codemap.cpp_link(cfiles)
        return [("::".join(s["qual"]), s["line"], s["end"]) for s in cfiles["use.cpp"].symbols
                if s["kind"] == "function"]

    def test_defined_in_another_file(self):
        out = self.run_ok("query", "wakes_up")
        self.assertIn("  tests/alpha.cpp:3 wakes_up (function; UNIT_TEST)\n", out)
        out = self.run_ok("explore", "suite::falls_asleep")
        self.assertIn("tests/alpha.cpp:6-10 function suite::falls_asleep [UNIT_TEST]", out)
        out = self.run_ok("calls", "wakes_up")
        self.assertIn("tests/alpha.cpp:3 suite::wakes_up (C++ function) [UNIT_TEST]", out)
        cfiles = codemap.cpp_parse(self.root, list(self.files))[0]
        symbols, tags = codemap.cpp_page(cfiles["tests/alpha.cpp"])[:2]
        self.assertEqual([n for n, _ in symbols], ["wakes_up", "falls_asleep", "plain", "suite"])
        self.assertEqual(tags, {})  # a macro starting with U is no Unreal tag

    def test_changed_names_only_the_edited_one(self):
        self.git("commit", "-qm", "one")
        write(self.root, "tests/alpha.cpp",
              self.files["tests/alpha.cpp"].replace("check(2)", "check(3)"))
        self.git("commit", "-qam", "two")
        out = self.run_ok("changed", "--base", "HEAD~1", "--head", "HEAD")
        self.assertIn("M tests/alpha.cpp\n  definitions: falls_asleep\n", out)

    def test_which_macros_make_a_function(self):
        second = "#define MAKE(kind, name) int kind##_id; static void name(int a)\n"
        self.assertEqual(self.made(second), [("beta", 1, 2)])
        self.assertEqual(self.made(second, "MAKE(alpha, beta) {\n}\n", second), [("beta", 1, 2)])
        for other in ("#define MAKE(name, kind) void name()\n",):  # another parameter: unknown
            self.assertEqual(self.made(second, "MAKE(alpha, beta) {\n}\n", other), [])
            self.assertEqual(self.made(second + other), [])
        for define in ("#define MAKE(a, b) void run()\n",             # no parameter's name
                       "#define MAKE(a, b) void a##b()\n",            # pasted
                       "#define MAKE(a, b) void X_##a::b()\n",
                       "#define MAKE(a, b) void Host::a()\n",         # a member of a fixed class
                       "#define MAKE(a, b) void Host:: a()\n",
                       "#define MAKE(a, b) void Host::\\\na()\n",
                       "#define MAKE(a, b) a(b)\n",                   # no return type
                       "#define MAKE(a, b) INNER_(a, b, Base)\n",
                       "#define MAKE(a, b) return a()\n",
                       "#define MAKE(a, b) int x = a()\n",
                       "#define MAKE(a, b) void a() && b()\n",
                       "#define MAKE(a, b) void a();\n",              # complete before the body
                       "#define MAKE (a, b) void a()\n"):             # object-like
            self.assertEqual(self.made(define), [], define)

    def test_every_form_of_a_function_head(self):
        for head in ("extern \"C\" void b()", "static void b() __attribute__((unused))",
                     "static void b() MAYBE_UNUSED", "void b() noexcept(true)", "auto b() -> int",
                     "void (b)()", "MYLIB_API(int) b()", "[[maybe_unused]] static void b()",
                     "std::vector<int> *b(void (*done)(int))"):
            self.assertEqual(self.made("#define MAKE(a, b) %s\n" % head), [("beta", 1, 2)], head)

    def test_which_uses_count(self):
        define = "#define MAKE(name) void name()\n"
        self.assertEqual(self.made(define, "extern \"C\" {\nMAKE(a) {}\n}\n"), [("a", 2, 2)])
        for use in ("MAKE(a);\n", "struct S {\n  MAKE(a) {}\n};\n", "MAKE(\"a b\") {}\n",
                    "MAKE(a::b) {}\n", "MAKE() {}\n", "OTHER(a) {}\n", "TEST(Suite, Case) {}\n"):
            self.assertEqual(self.made(define, use), [], use)

    def test_a_macro_of_the_same_name_that_makes_none(self):
        own, use = "#define TEST(name) static void name()\n", "TEST(a) {}\nTEST(Suite, Case) {}\n"
        self.assertEqual(self.made(own, use), [("a", 1, 1)])  # a framework's, defined elsewhere
        pasted = "#define TEST(s, c) static void s##_##c()\n"
        self.assertEqual(self.made(own, pasted + use), [("a", 2, 2)])
        self.assertEqual(self.made(own, use, pasted), [("a", 1, 1)])
        other = "#undef TEST\n#define TEST(n) namespace n\n"  # one parameter too: unknown
        for made in (self.made(own + other, use), self.made(other + own, use),
                     self.made(own, other + use), self.made(own, use, other)):
            self.assertEqual(made, [])
        for plain in ("#define TEST BENCH\n", "#define TEST\n", "#define TEST (a) b\n",
                      "#ifndef TEST\n#define TEST\n#endif\n",
                      "#if 0\n#elifdef Y\n#define TEST BENCH\n#endif\n"):  # an alias or none
            for made in (self.made(own, plain + use), self.made(own, use, plain),
                         self.made(own + plain, use), self.made(plain + own, use)):
                self.assertEqual(made, [], plain)
        for stub in ("#define TEST()\n", "#define TEST( ) void run()\n"):  # a count of its own
            self.assertEqual(self.made(own, stub + use), [("a", 2, 2)], stub)
            self.assertEqual(self.made(stub + own, use), [("a", 1, 1)], stub)
        for rest in ("...", "args...", "b, ..."):
            define = "#define MAKE(a, %s) void a()\n" % rest
            self.assertEqual(self.made(define), [("alpha", 1, 2)], rest)
            self.assertEqual(self.made(define, "MAKE(x) {}\n"),
                             [] if rest == "b, ..." else [("x", 1, 1)], rest)

    def test_long_input_is_linear(self):
        t = time.perf_counter()
        codemap.CppFile("m.h", "".join("#define M%d(a) void a()\n" % n for n in range(20000)))
        for body in ("a" * 1000000, "a " * 500000, "a<" * 500000, "f(" * 500000, "a::" * 333333):
            codemap.CppFile("m.h", "#define MAKE(a) %s a()\n" % body)
        for body in ("a::" * 90 + " a()", "f(a)" + " && HAS_X" * 28 + " && g(a)",
                     ":: a " * 45 + " a()", "void a()" + " && X" * 40 + " ?",
                     "void a()" + " &&" * 90 + " ?"):
            codemap.CppFile("m.h", ("#define MAKE(a) %s\n" % body) * 500)
            codemap.CppFile("m.cpp", "%s {}\n" % body)
        uses = "".join("MAKE(t%d) {}\n" % n for n in range(20000))
        self.assertEqual(len(self.made("#define MAKE(name) void name()\n", uses)), 20000)
        self.assertLess(time.perf_counter() - t, 30.0)


class ClassHeadTest(unittest.TestCase):
    """`C_CLASS` reads each attribute in one way: time grows with the text, not doubling."""

    def test_many_attributes(self):
        for part in ("__attribute__((x)) ", "[[x]] ", "__declspec(x) ", "alignas(8) ", "MY_API ",
                     "__attribute__((aligned(4))) ", "[[a::b(c[0])]]", " "):
            t = time.perf_counter()
            for n in (20, 400):
                self.assertEqual(codemap.CppFile("a.h", "struct %s? {\n};\n" % (part * n)).symbols,
                                 [], part)
            self.assertLess(time.perf_counter() - t, 1.0, part)
            found = codemap.CppFile("a.h", "struct %sBox final : Base {\n};\n" % (part * 9)).symbols
            self.assertEqual([(s["name"], s["end"]) for s in found], [("Box", 2)], part)


def vcxproj(*lists):
    return "<Project>\n%s</Project>\n" % "".join(
        "<ClCompile><AdditionalIncludeDirectories>%s</AdditionalIncludeDirectories></ClCompile>\n"
        % x for x in lists)


class ProjectFoldersTest(RepoCase):
    """A `"..."` include nothing else finds is looked up in the `.vcxproj` include folders."""

    files = {
        "prog/Prog.vcxproj": vcxproj(
            "$(MSBuildThisFileDirectory)own;$(RepoRoot)lib\\core;%(AdditionalIncludeDirectories)"),
        "prog/unit/t.cpp": "#include \"core.h\"\n#include \"own.h\"\n",
        "prog/unit/test_twice.cpp": "#include \"core.h\"\n#include \"../../lib/core/core.h\"\n",
        "prog/own/own.h": "#pragma once\n",
        "prog/unit/again.cpp": "#include \"t.cpp\"\n",
        "lib/core/core.h": "#pragma once\nint core();\n",
        "app/main.cpp": "#include \"core.h\"\n",  # in no project
    }

    def test_entries(self):
        def folders(*lists, **extra):
            return codemap.vcx_folders(vcxproj(*lists) + extra.get("more", ""), "app/gui")
        for name in ("MSBuildThisFileDirectory", "MSBuildProjectDirectory", "ProjectDir",
                     "PROJECTDIR"):
            self.assertEqual(folders("$(%s);$(%s)inc;$(%s)\\..\\Lib" % (name, name, name)),
                             {"app/gui": False, "app/gui/inc": False, "app/lib": False}, name)
        self.assertEqual(folders("inc;.;..\\..\\ext"),
                         {"app/gui/inc": False, "app/gui": False, "ext": False})
        self.assertEqual(folders("$(SolutionDir)src;$(Other)\\Include\\"),
                         {"src": True, "include": True})
        self.assertEqual(folders(
            "$(SolutionDir);$(IntDir);%(AdditionalIncludeDirectories);@(Dirs);C:\\sdk;"
            "\\\\share\\x;/opt;$(A)$(B)x;a\\$(Cfg);$(A.Trim())x; ;"), {})
        self.assertEqual(folders("$(SolutionDir)app/gui/inc", "inc"), {"app/gui/inc": False})
        self.assertEqual(folders(more="<!-- %s --><AdditionalIncludeDirectories Condition=\""
                                      "'$(V)'>'3'\">\n  a;\n  b\n</AdditionalIncludeDirectories>"
                                      % vcxproj("gone")),
                         {"app/gui/a": False, "app/gui/b": False})

    def test_a_guess_is_marked(self):
        mark = " (include folder guessed)"
        out = self.run_ok("query", "lib/core/core.h")
        self.assertIn("  lib/core/core.h (imported by 2 local files)\n    <- prog/unit/t.cpp"
                      + mark + "\n    <- prog/unit/test_twice.cpp\n"  # also included for sure
                      "    possibly imported by app/main.cpp", out)
        out = self.run_ok("impact", "lib/core/core.h")
        self.assertIn("  imported by: prog/unit/t.cpp%s\n" % mark, out)
        self.assertIn("  depth 2: prog/unit/again.cpp%s\n" % mark, out)
        self.assertIn("  tests: prog/unit/test_twice.cpp\n", out)
        self.assertNotIn(mark, self.run_ok("query", "prog/own/own.h"))  # the project's folder
        self.run_ok("build")
        with open(os.path.join(self.root, "docs", "code-map.md"), encoding="utf-8") as fh:
            self.assertIn(" 2 of the resolved lines were found only by a guess: ", fh.read())

    def test_a_deleted_header_in_changed(self):
        self.git("commit", "-qm", "one")
        self.git("rm", "-q", "lib/core/core.h")
        self.git("commit", "-qm", "two")
        out = self.run_ok("changed", "--base", "HEAD~1", "--head", "HEAD")
        self.assertIn("  imported by: prog/unit/t.cpp (include folder guessed)\n"
                      "  tests: prog/unit/test_twice.cpp\n", out)

    def resolve(self, files, path, kind, spec):
        root = os.path.join(self.root, "other")
        for rel, data in files.items():
            write(root, rel, data)
        return codemap.CppIncludes(sorted(files), root).resolve(path, kind, spec)

    def test_lookup(self):
        files = {"p/a.vcxproj": vcxproj("$(Top)DEEP\\one"), "p/b.vcxproj": vcxproj("..\\deep\\two"),
                 "p/q/x.cpp": "", "deep/One/h.h": "", "deep/two/both.h": "", "deep/One/both.h": "",
                 "deep/two/src/near.h": "", "p/q/r/c.vcxproj": vcxproj("none"), "p/q/r/y.cpp": "",
                 "deep/two/near.h": "", "z/w.cpp": ""}
        path = "p/q/x.cpp"
        self.assertEqual(self.resolve(files, path, '"', "h.h"), "deep/One/h.h")  # ignoring case
        self.assertIsNone(self.resolve(files, path, '"', "both.h"))              # two files
        self.assertIsNone(self.resolve(files, path, "<", "h.h"))
        self.assertIsNone(self.resolve(files, "p/q/r/y.cpp", '"', "h.h"))  # the nearest project's
        self.assertIsNone(self.resolve(files, "z/w.cpp", '"', "h.h"))
        # resolved before the project is asked (`src` is an include root): the target stays
        self.assertEqual(self.resolve(files, path, '"', "near.h"), "deep/two/src/near.h")
        files["DEEP/one/other.h"] = ""  # two folders so named
        self.assertIsNone(codemap.CppIncludes(sorted(files), os.path.join(self.root, "other"))
                          .resolve(path, '"', "h.h"))

    def test_many_folders_are_matched_once(self):
        files = {"p/a.vcxproj": vcxproj(";".join("none%d" % n for n in range(40000)), "inc"),
                 "p/x.cpp": "", "p/inc/h.h": ""}
        for rel, data in files.items():
            write(self.root, "many/" + rel, data)
        incs = codemap.CppIncludes(sorted(files), os.path.join(self.root, "many"))
        t = time.perf_counter()
        for n in range(1000):
            self.assertIsNone(incs.resolve("p/x.cpp", '"', "gone%d.h" % n))
        self.assertLess(time.perf_counter() - t, 5.0)

    def test_a_project_file_is_map_input(self):
        for path, needed in (("prog/Prog.vcxproj", True), ("build/Common.props", False)):
            self.assertEqual(codemap.needs_build([("M", path)], None, "docs/code-map.md"), needed)

    def test_long_input_is_linear(self):
        t = time.perf_counter()
        for text in ("<!--" * 120000, "<AdditionalIncludeDirectories " * 17000,
                     "<AdditionalIncludeDirectories \"" * 17000,
                     "<AdditionalIncludeDirectories " + "'\"" * 240000,
                     "<AdditionalIncludeDirectories>" + "a;" * 240000):
            codemap.vcx_folders(text, "")
        self.assertLess(time.perf_counter() - t, 10.0)


class UnrealTextsTest(RepoCase):
    """Gameplay tags are symbols; their texts and automation tests' are found by `query`."""

    files = {
        "Source/Game/Tags.h":
            "#pragma once\nnamespace GameTags {\n"
            "GAME_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Ability_Jump);\n"
            "UE_DECLARE_GAMEPLAY_TAG_EXTERN(Ability_Fire);\nvoid Ability_Fly();\n}\n",
        "Source/Game/Tags.cpp":
            "#include \"Tags.h\"\nnamespace GameTags {\n"
            "UE_DEFINE_GAMEPLAY_TAG(Ability_Jump, \"Ability.Jump\");\n"
            "UE_DEFINE_GAMEPLAY_TAG_COMMENT(\n    Ability_Fire,\n"
            "    TEXT( \"Ability.Fire.Hot\" ),\n    \"A, comment\");\n"
            "UE_DEFINE_GAMEPLAY_TAG_STATIC(Ability_Fly, MakeText(\"Ability.Fly\"));\n}\n",
        "Source/Game/SaveTest.cpp":
            "IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSaveTest, \"Game.Saving.Round/*Trip\",\n"
            "    EFlags::A | EFlags::B)\n\n"
            "bool FSaveTest::RunTest(const FString& P)\n{\n    return true;\n}\n"
            "namespace Inner {\nIMPLEMENT_COMPLEX_AUTOMATION_TEST(\n    FLoadTest, // a \"note\"\n"
            "    TEXT(\"Game.Loading\"), 1);\n"
            "void FLoadTest::GetTests(TArray<FString>& N) const {}\n"
            "bool FLoadTest::RunTest(const FString& P) { return true; }\n}\n"
            "bool FOther::RunTest(const FString& P) { return true; }\n",
    }

    def found(self, *args):
        """The `defined:` lines of `query`, the same with and without `--budget`."""
        plain = self.run_ok("query", *args).split("paths:")[0]
        ranked = self.run_ok("query", *args, "--budget", "4000").split("paths:")[0]
        self.assertEqual(sorted(plain.split("\n")), sorted(ranked.split("\n")))
        return plain.split("\n")[1:-1]

    def test_tags_and_their_declarations(self):
        cfiles = codemap.cpp_parse(self.root, list(self.files))[0]
        tags = [("::".join(s["qual"]), s["line"], s["end"], s.get("text"),
                 [d["line"] for d in s.get("declared", ())])
                for s in cfiles["Source/Game/Tags.cpp"].symbols if s["kind"] == "gameplay tag"]
        self.assertEqual(tags, [
            ("GameTags::Ability_Jump", 3, 3, "Ability.Jump", [3]),
            ("GameTags::Ability_Fire", 5, 7, "Ability.Fire.Hot", [4]),
            ("GameTags::Ability_Fly", 8, 8, None, [])])  # not with the function of that name
        self.assertEqual([n for n, _ in codemap.cpp_page(cfiles["Source/Game/Tags.h"])[0]],
                         ["Ability_Fly", "Ability_Jump", "Ability_Fire", "GameTags"])

    def test_query_by_text(self):
        fire = "  Source/Game/Tags.cpp:5 Ability_Fire (gameplay tag; \"Ability.Fire.Hot\")"
        save = ("  Source/Game/SaveTest.cpp:4 FSaveTest::RunTest (function; "
                "\"Game.Saving.Round/*Trip\")")
        self.assertEqual(self.found("ability.fire"), [fire])
        self.assertEqual(self.found("Saving.Round"), [save])
        self.assertEqual(self.found("Hot"), [fire])        # no name holds it
        self.assertEqual(self.found("saving"), [save])
        self.assertEqual(self.found("Game.Loading"), [
            "  Source/Game/SaveTest.cpp:13 FLoadTest::RunTest (function; \"Game.Loading\")"])
        self.assertEqual([x.split()[1] for x in self.found("game")],
                         ["GameTags", "GameTags"])         # names hold it: no text is added
        self.assertEqual(self.found("note"), [])
        self.assertEqual(self.found("FOther"), [
            "  Source/Game/SaveTest.cpp:15 FOther::RunTest (function)"])

    def test_exact_text_first_in_a_budget(self):
        write(self.root, "Source/Game/A.cpp",
              "UE_DEFINE_GAMEPLAY_TAG(A_B, \"Ability.Jump.Far\");\n")
        self.git("add", "-A")
        out = self.run_ok("query", "Ability.Jump", "--budget", "4000")
        self.assertLess(out.index("Tags.cpp:3 "), out.index("A.cpp:1 "))

    def test_tagged_namespace_and_class_pointer_property(self):
        cf = codemap.CppFile("a.h", "UENUM(BlueprintType)\nnamespace EState\n{\n"
                             "  enum Type { One };\n}\nUCLASS()\nclass AShip : public AActor {\n"
                             "  UPROPERTY(BlueprintReadOnly)\n  class AStation* Station;\n"
                             "  UPROPERTY()\n  struct FPart Part;\n  class AStation* Hidden;\n"
                             "  class AForward;\n};\n")
        self.assertEqual([(s["name"], s["kind"], s["tag"]) for s in cf.symbols], [
            ("EState", "namespace", "UENUM BlueprintType"), ("Type", "enum", ""),
            ("AShip", "class", "UCLASS"), ("Station", "property", "UPROPERTY BlueprintReadOnly"),
            ("Part", "property", "UPROPERTY")])
        self.assertIn((("EState", 2), " [UENUM BlueprintType]"),
                      codemap.cpp_page(cf)[1].items())

    def test_long_input_is_linear(self):
        t = time.perf_counter()
        for end in (";\n", "\n"):
            tags = "".join("UE_DEFINE_GAMEPLAY_TAG(T%d, \"A.B%d\")%s" % (n, n, end)
                           for n in range(20000))
            self.assertEqual(len(codemap.CppFile("t.cpp", tags + ";").symbols), 20000)
        for arg in ("\"" * 1000000, " " * 1000000, "TEXT(" * 200000, "\"" + "a" * 1000000 + "\""):
            codemap.CppFile("t.cpp", "UE_DEFINE_GAMEPLAY_TAG(T, %s);\n" % arg)
        self.assertLess(time.perf_counter() - t, 30.0)


class IncludeRootsTest(unittest.TestCase):
    """A module's own folder, its parent and its `Build.cs` include paths are include roots;
    an include found under none of them that ends one tracked file's path is a possible
    importer, never an importer and never an engine header."""

    def setUp(self):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        fx = "Plugins/Fx/Source/FxCore/"
        for rel, data in (
                ("Game.uproject", '{"FileVersion": 3}\n'),
                ("Source/Shooter/Shooter.Build.cs",
                 "public class Shooter : ModuleRules { public Shooter(ReadOnlyTargetRules T) : "
                 "base(T) {\n  PublicIncludePaths.AddRange(new string[] { \"Shooter\", "
                 "\"Shooter/Variant_Combat\" });\n  PrivateIncludePaths.Add("
                 "Path.Combine(ModuleDirectory, \"Variant_Combat\", \"Menu\"));\n"
                 "  PublicDependencyModuleNames.AddRange(new string[] { \"Core\" }); } }\n"),
                ("Source/Shooter/ShooterCharacter.h",
                 "#pragma once\nclass AShooterCharacter {};\n"),
                ("Source/Shooter/AI/ShooterAI.h",
                 "#pragma once\n#include \"ShooterCharacter.h\"\n"
                 "#include \"Shooter/ShooterCharacter.h\"\n#include \"CombatHUD.h\"\n"
                 "#include \"CombatGame.h\"\n#include \"MenuWidget.h\"\n"
                 "#include \"Fx/FxSpawner.h\"\n"),
                ("Source/Shooter/Variant_Combat/CombatGame.h", "#pragma once\nint Combat();\n"),
                ("Source/Shooter/Variant_Combat/UI/CombatHUD.h", "#pragma once\nint Hud();\n"),
                ("Source/Shooter/Variant_Combat/Menu/MenuWidget.h", "#pragma once\nint Menu();\n"),
                (fx + "FxCore.Build.cs", "public class FxCore : ModuleRules {}\n"),
                (fx + "Public/Fx/FxSpawner.h", "#pragma once\nint Spawn();\n"),
                (fx + "Private/FxSpawner.cpp",
                 "#include \"Fx/FxSpawner.h\"\n#include \"FxSpawner.h\"\n"
                 "int Spawn() { return 1; }\n"),
                ("test/gtest/gtest/gtest.h", "#pragma once\nint Gtest();\n"),
                ("test/format-test.cc", "#include \"gtest/gtest.h\"\n#include \"gtest.h\"\n"),
                ("test/other/gtest.h", "#pragma once\n")):
            write(self.root, rel, data)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        subprocess.run(["git", "-C", self.root, "add", "-A"], check=True)

    def run_ok(self, *args):
        code, out = run(*args, "--root", self.root)
        self.assertEqual(code, 0, out)
        return out

    def test_module_roots_and_build_paths(self):
        out = self.run_ok("impact", "Source/Shooter/ShooterCharacter.h")
        self.assertIn("  imported by: Source/Shooter/AI/ShooterAI.h\n", out)
        for header in ("Source/Shooter/Variant_Combat/CombatGame.h",
                       "Source/Shooter/Variant_Combat/Menu/MenuWidget.h",
                       "Plugins/Fx/Source/FxCore/Public/Fx/FxSpawner.h"):
            out = self.run_ok("impact", header)
            self.assertIn("Source/Shooter/AI/ShooterAI.h", out.split("  imported by: ")[1])
            self.assertNotIn("possibly", out)

    def test_suffix_matches_are_possible_importers(self):
        out = self.run_ok("impact", "Source/Shooter/Variant_Combat/UI/CombatHUD.h")
        self.assertNotIn("  imported by:", out)
        self.assertIn("  not followed: possibly imported by Source/Shooter/AI/ShooterAI.h (", out)
        out = self.run_ok("query", "gtest/gtest.h")
        self.assertIn("  test/gtest/gtest/gtest.h (imported by 0 local files)\n"
                      "    possibly imported by test/format-test.cc (not followed: ", out)
        out = self.run_ok("query", "other/gtest.h")  # `gtest.h` ends two paths: no guess
        self.assertNotIn("possibly", out)
        out = self.run_ok("impact", "Plugins/Fx/Source/FxCore/Public/Fx/FxSpawner.h")
        self.assertIn("  imported by: Plugins/Fx/Source/FxCore/Private/FxSpawner.cpp, "
                      "Source/Shooter/AI/ShooterAI.h\n", out)  # also a resolved importer: once
        self.assertNotIn("possibly", out)
        self.run_ok("build")
        with open(os.path.join(self.root, "docs", "code-map.md"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertIn("0 `\"...\"` includes not found among the tracked files (engine, system or "
                      "generated headers)", page)
        self.assertIn(" 4 more name a path that ends a tracked file's path", page)


class ResolveTest(unittest.TestCase):
    def test_nearest_root_wins_and_ties_stay_unresolved(self):
        files = ["libs/alpha/include/util.h", "libs/alpha/src/util.cpp",
                 "libs/beta/include/util.h", "libs/beta/src/util.cpp", "libs/beta/src/main.cpp",
                 "app/main.cpp", "Phys/Phys.h", "Phys/Core/Core.h", "Samples/demo.cpp"]
        incs = codemap.CppIncludes(files)
        self.assertEqual(incs.resolve("libs/beta/src/util.cpp", '"', "util.h"),
                         "libs/beta/include/util.h")
        self.assertEqual(incs.resolve("libs/beta/src/main.cpp", "<", "util.h"),
                         "libs/beta/include/util.h")
        self.assertEqual(incs.resolve("libs/alpha/src/util.cpp", '"', "util.h"),
                         "libs/alpha/include/util.h")
        self.assertIsNone(incs.resolve("app/main.cpp", '"', "util.h"))  # equally near: none
        # `<Lib/x.h>` from the repository root: `Phys/` is a top-level folder with headers
        self.assertEqual(incs.resolve("Samples/demo.cpp", "<", "Phys/Core/Core.h"),
                         "Phys/Core/Core.h")
        self.assertIsNone(incs.resolve("Samples/demo.cpp", "<", "Core.h"))


class VendoredTest(unittest.TestCase):
    """Vendored folders (`third_party`, `ThirdParty`, ...) are not scanned; the map page says
    how many tracked files that leaves out, and where."""

    def build(self, files):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        for rel, data in files:
            write(tmp.name, rel, data)
        subprocess.run(["git", "init", "-q", tmp.name], check=True)
        subprocess.run(["git", "-C", tmp.name, "add", "-A"], check=True)
        code, out = run("build", "--root", tmp.name)
        self.assertEqual(code, 0, out)
        with open(os.path.join(tmp.name, "docs", "code-map.md"), encoding="utf-8") as fh:
            return fh.read()

    def test_exact_names_only(self):
        for path in ("thirdparty/a.c", "src/ThirdParty/a.h", "3rdparty/x/a.c",
                     "third_party/a.c"):
            self.assertTrue(codemap.skipped(path, "docs/code-map.md"), path)
        for path in ("THIRDPARTY/a.c", "Third_Party/a.c", "thirdparty.c", "src/3rdParty/a.c"):
            self.assertFalse(codemap.skipped(path, "docs/code-map.md"), path)

    def test_unreal_page_line(self):
        page = self.build((
            ("Game.uproject", "{}\n"),
            ("Source/Game/Game.Build.cs", "public class Game : ModuleRules {}\n"),
            ("Source/Game/Game.cpp", '#include "zlib.h"\nint Run() { return 0; }\n'),
            ("Source/ThirdParty/zlib/zlib.Build.cs", "public class zlib : ModuleRules {}\n"),
            ("Source/ThirdParty/zlib/include/zlib.h", "int inflate();\n"),
            ("thirdparty/a/x.c", "int x;\n"), ("3rdparty/y.c", "int y;\n"),
            ("lib/vendor/z.c", "int z;\n")))
        self.assertIn("(0 tracked files).\nNot scanned: vendored folders (5 tracked files: "
                      "`3rdparty/`, `Source/ThirdParty/`, `lib/vendor/`, `thirdparty/`).\n"
                      "Binary assets", page)
        self.assertNotIn("`zlib`", page)  # its module is not listed
        self.assertIn("1 `\"...\"` includes not found among the tracked files", page)

    def test_other_repo_page_line(self):
        page = self.build((("app/main.py", "import os\n"),
                           ("vendor/lib/x.py", "def x():\n    pass\n")))
        self.assertIn("- `app/main.py`\n\nNot scanned: vendored folders (1 tracked files: "
                      "`vendor/`).\n\n## `app`", page)
        page = self.build((("app/main.py", "import os\n"),))
        self.assertNotIn("vendored", page)


    def test_outside_git_the_files_are_not_tracked(self):
        """0.9.30: outside git the vendored and Unreal counts say `files`, not `tracked
        files` (counted on disk)."""
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        for rel in ("vendor/a.c", "vendor/b/c.c"):
            write(root, rel, "int x;\n")
        found = codemap.vendored_info([], (root, ["vendor"]))
        self.assertEqual(found, (2, ["vendor"], "files"))
        self.assertEqual(codemap.vendored_line(found),
                         "Not scanned: vendored folders (2 files: `vendor/`).")
        unreal = {"projects": ["G.uproject"], "plugins": [], "modules": [], "assets": 3,
                  "excluded": 4}
        lines = codemap.cpp_sections({}, unreal, found)
        self.assertIn("Not scanned: `Binaries/`, `Intermediate/`, `Saved/`, "
                      "`DerivedDataCache/`, `.vs/` of the project and its plugins (4 files).",
                      lines)
        self.assertIn("Binary assets (`.uasset`, `.umap`: 3 files) are not read for this map: "
                      "`calls <name>` lists the Blueprints and levels whose saved references name "
                      "that C++ name.", lines)
        self.assertNotIn("tracked", " ".join(codemap.cpp_sections({}, unreal, found)))
        self.assertIn("(4 tracked files)", " ".join(codemap.cpp_sections({}, unreal, (0, []))))

    def test_nested_in_a_skipped_folder(self):
        page = self.build((("app/main.py", "import os\n"), ("dist/vendor/x.js", "var x;\n"),
                           ("lib/vendor/y.c", "int y;\n")))
        self.assertIn("Not scanned: vendored folders (1 tracked files: `lib/vendor/`).", page)
        self.assertNotIn("dist/", page)
        self.assertEqual(codemap.vendored_info(["dist/vendor/a.js", ".venv/x/vendor/b.py",
                                                "a/node_modules/vendor/c.js"]),
                         (1, ["a/node_modules"]))

    def test_outside_git(self):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        for rel in ("app/main.py", "vendor/lib/x.py", "vendor/lib/deep/y.py", "app/vendor/z.c",
                    "dist/vendor/w.js", "third_party/README"):
            write(tmp.name, rel, "x = 1\n")
        code, out = run("build", "--root", tmp.name)
        self.assertEqual(code, 0, out)
        with open(os.path.join(tmp.name, "docs", "code-map.md"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertIn("Not scanned: vendored folders (4 files: `app/vendor/`, "
                      "`third_party/`, `vendor/`).", page)  # on disk: none tracked (0.9.30)


class ScaleTest(unittest.TestCase):
    """Linking declarations and definitions and resolving includes stay about linear."""

    @staticmethod
    def project(n, modules):
        files = {}
        for i in range(n):
            m = "Source/M%d" % (i % modules)
            files["%s/M%d.Build.cs" % (m, i % modules)] = ""
            files["%s/Public/A%d.h" % (m, i)] = (
                "#pragma once\n#include \"CoreMinimal.h\"\n#include \"A%d.h\"\n"
                "UCLASS()\nclass A%d : public AActor {\n  GENERATED_BODY()\npublic:\n"
                "  virtual void BeginPlay() override;\n  virtual void Tick(float D) override;\n"
                "  UFUNCTION(Server, Reliable)\n  void Fire(int32 N);\n};\n"
                % ((i + 1) % n, i))
            files["%s/Private/A%d.cpp" % (m, i)] = (
                "#include \"A%d.h\"\n#include \"A%d.h\"\n#include <vector>\n"
                "void A%d::BeginPlay() { Super::BeginPlay(); }\n"
                "void A%d::Tick(float D) { Super::Tick(D); }\n"
                "void A%d::Fire_Implementation(int32 N) {}\n" % (i, (i * 7) % n, i, i, i))
        return files

    def timed(self, n, modules):
        files = self.project(n, modules)
        t = time.perf_counter()
        incs = codemap.CppIncludes(sorted(files))
        cfiles = {p: codemap.CppFile(p, text) for p, text in files.items()
                  if p.endswith((".h", ".cpp"))}
        resolved = sum(incs.resolve(p, kind, spec) is not None
                       for p, cf in cfiles.items() for _, kind, spec in cf.includes)
        codemap.cpp_link(cfiles)
        elapsed = time.perf_counter() - t
        self.assertEqual(resolved, 3 * n)  # not `CoreMinimal.h`, `<vector>`
        fire = [s for s in cfiles["Source/M0/Private/A0.cpp"].symbols if s["name"] ==
                "Fire_Implementation"][0]
        self.assertEqual([d["path"] for d in fire["declared"]], ["Source/M0/Public/A0.h"])
        return elapsed

    def ratio(self, run, small, large):
        """The fastest of three runs of `run(*small)` and of `run(*large)`, compared."""
        small, large = (min(run(*args) for _ in range(3)) for args in (small, large))
        self.assertLess(large, 30.0)
        self.assertLess(large / max(small, 1e-3), 4 * 3, (small, large))

    def test_classes_scale_linearly(self):
        self.ratio(self.timed, (250, 10), (1000, 10))

    def test_many_modules_include_heavy(self):
        self.ratio(self.timed, (300, 30), (1200, 120))

    def relative(self, modules, wide):
        """`"../Public/Base.h"` from every module, and (`wide`) one deleted header asked for
        from every file, as `changed` does after a diff that deletes it."""
        files = []
        for m in range(modules):
            b = "Source/M%d" % m
            files += [b + "/M%d.Build.cs" % m, b + "/Public/Base%d.h" % m]
            files += ["%s/Private/Sub/A%d_%d.cpp" % (b, m, j) for j in range(10)]
        t = time.perf_counter()
        incs = codemap.CppIncludes(sorted(files))
        if wide:
            incs.deleted(["Source/M0/Public/Gone.h"])
        hits = 0
        for f in files:
            if f.endswith(".cpp"):
                m = int(f.split("/")[1][1:])
                spec = "../Public/Base%d.h" % ((m + 1) % modules)
                hits += incs.resolve(f, '"', spec) is not None
                if wide:
                    hits += incs.resolve(f, '"', "Gone.h", True) == "Source/M0/Public/Gone.h"
        elapsed = time.perf_counter() - t
        self.assertEqual(hits, 10 * modules * (2 if wide else 1))
        return elapsed

    def test_parent_relative_includes_many_modules(self):
        self.ratio(self.relative, (100, False), (400, False))

    def test_deleted_header_many_modules(self):
        self.ratio(self.relative, (100, True), (400, True))


class UnchangedTest(unittest.TestCase):
    def test_python_js_ts_output_as_before(self):
        """build, query, calls, explore and impact print what 0.9.26 printed, byte for byte
        (since 1.0.15 with explore's JavaScript and TypeScript possible-only callers block, since
        1.0.42 with `submodules` in the `calls` coverage line, taken out before the hash)."""
        import hashlib
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        for rel, data in GOLDEN.items():
            write(tmp.name, rel, data)
        subprocess.run(["git", "init", "-q", tmp.name], check=True)
        subprocess.run(["git", "-C", tmp.name, "add", "-A"], check=True)
        out = []
        for argv in (["build"], ["query", "Helper"], ["query", "lib"], ["calls", "go"],
                     ["explore", "Helper"], ["explore", "start"], ["impact", "app/util.py"],
                     ["impact", "web/lib.ts"]):
            code, text = run(*argv, "--root", tmp.name)
            out.append("== %s %s\n%s" % (" ".join(argv), code, text))
        with open(os.path.join(tmp.name, "docs", "code-map.md"), encoding="utf-8",
                  newline="") as fh:
            out.append(fh.read())
        got = "".join(out)
        self.assertNotIn("C/C++", got)
        self.assertEqual(got.count("untracked files, submodules, "), 1)
        got = got.replace("untracked files, submodules, ", "untracked files, ")
        self.assertEqual(hashlib.sha256(got.encode("utf-8")).hexdigest(), GOLDEN_SHA256, got)


class WarningTest(unittest.TestCase):
    def test_python_syntax_warnings_silenced(self):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        write(tmp.name, "pkg/esc.py", 'import re\n\n\ndef digits(s):\n'
                                      '    return re.findall("\\d+", s) is not 1\n')
        subprocess.run(["git", "init", "-q", tmp.name], check=True)
        subprocess.run(["git", "-C", tmp.name, "add", "-A"], check=True)
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "codemap.py")
        for action in (["calls", "digits"], ["explore", "digits"]):
            p = subprocess.run([sys.executable, "-W", "default", script] + action
                               + ["--root", tmp.name], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (0, ""), action)
            self.assertIn("pkg/esc.py:4", p.stdout)


class PipeTest(unittest.TestCase):
    def test_closed_pipe_exits_quietly(self):
        tmp = portability.temp_dir()
        self.addCleanup(tmp.cleanup)
        make_fixture(tmp.name)
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "codemap.py")
        for action in (["calls", "Fire"], ["query", "AMyActor"], ["explore", "AMyActor"],
                       ["build"]):
            p = subprocess.Popen([sys.executable, script] + action + ["--root", tmp.name],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            p.stdout.close()  # the reader is gone before anything is written
            err = p.stderr.read()
            p.stderr.close()
            self.assertEqual((p.wait(), err), (0, b""), action)

    def test_einval_on_a_closed_pipe_exits_quietly(self):
        # Windows reports a write to a pipe its reader closed as EINVAL, not EPIPE.
        out = ClosedStdout(errno.EINVAL)
        with mock.patch.object(sys, "stdout", out), \
                mock.patch.object(codemap, "run_action", side_effect=print_a_line), \
                mock.patch.object(codemap.os, "open", return_value=99) as fdopen, \
                mock.patch.object(codemap.os, "dup2") as dup2:
            self.assertEqual(codemap.main(["query", "x"]), 0)
            self.assertIs(sys.stdout, out)  # restored
        self.assertTrue(out.written)
        fdopen.assert_called_once_with(os.devnull, os.O_WRONLY)
        dup2.assert_called_once_with(99, 1)

    def test_einval_only_on_the_final_flush_exits_quietly(self):
        # The Windows failure: every write succeeded, the flush after the action raised EINVAL.
        out = ClosedStdout(errno.EINVAL, write_ok=True)
        with mock.patch.object(sys, "stdout", out), \
                mock.patch.object(codemap, "run_action", side_effect=print_a_line), \
                mock.patch.object(codemap.os, "open", return_value=99), \
                mock.patch.object(codemap.os, "dup2") as dup2:
            self.assertEqual(codemap.main(["query", "x"]), 0)
            self.assertIs(sys.stdout, out)
        self.assertTrue(out.written)
        dup2.assert_called_once_with(99, 1)

    def test_no_stdout_is_left_alone(self):
        # pythonw, or fd 1 closed at start: sys.stdout is None and stays None.
        with mock.patch.object(sys, "stdout", None), \
                mock.patch.object(codemap, "run_action", return_value=0):
            self.assertEqual(codemap.main(["query", "x"]), 0)
            self.assertIsNone(sys.stdout)

    def test_broken_pipe_with_no_stdout_exits_quietly(self):
        # stdout None at start (nothing wrapped), then the action itself hits a closed pipe:
        # there is no descriptor to point at the null device, and no AttributeError escapes.
        with mock.patch.object(sys, "stdout", None), \
                mock.patch.object(codemap, "run_action", side_effect=BrokenPipeError()), \
                mock.patch.object(codemap.os, "open", return_value=99), \
                mock.patch.object(codemap.os, "dup2") as dup2:
            self.assertEqual(codemap.main(["query", "x"]), 0)
            self.assertIsNone(sys.stdout)
        self.assertFalse(dup2.called)

    def test_einval_not_from_stdout_still_propagates(self):
        fail = OSError(errno.EINVAL, "Invalid argument")
        with mock.patch.object(codemap, "run_action", side_effect=fail), \
                mock.patch.object(codemap.os, "dup2") as dup2:
            with self.assertRaises(OSError) as ctx:
                codemap.main(["query", "x"])
        self.assertEqual(ctx.exception.errno, errno.EINVAL)
        self.assertNotIsInstance(ctx.exception, BrokenPipeError)
        self.assertFalse(dup2.called)

    def test_an_unrelated_os_error_on_stdout_still_propagates(self):
        out = ClosedStdout(errno.ENOSPC)
        with mock.patch.object(sys, "stdout", out), \
                mock.patch.object(codemap, "run_action", side_effect=print_a_line), \
                mock.patch.object(codemap.os, "dup2") as dup2:
            with self.assertRaises(OSError) as ctx:
                codemap.main(["query", "x"])
            self.assertIs(sys.stdout, out)
        self.assertEqual(ctx.exception.errno, errno.ENOSPC)
        self.assertFalse(dup2.called)


def print_a_line(argv):
    print("pkg/a.py:1 x")
    return 0


class ClosedStdout:
    """A stdout whose every write (unless `write_ok`) and flush fails with one errno."""

    def __init__(self, code, write_ok=False):
        self.code, self.written, self.write_ok = code, False, write_ok

    def write(self, text):
        self.written = True
        if self.write_ok:
            return len(text)
        raise OSError(self.code, os.strerror(self.code))

    def flush(self):
        raise OSError(self.code, os.strerror(self.code))

    def fileno(self):
        return 1

if __name__ == "__main__":
    unittest.main()
