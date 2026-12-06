import os
import shutil
import subprocess
import sys
import tempfile

MODULE = "funco"
RT = "funrt"
fails = []

CASES = [
    (
        "calc(a: int, b: int) returns r: int { r = (a + b) * (a - b) / 2 - -a; }",
        "calc",
        ["7", "3"],
        "27",
        True,
    ),
    ("f() returns r: int { r = -7 / 2; }", "f", [], "-3", True),
    ("f() returns r: int { r = 2147483647 + 1; }", "f", [], "-2147483648", True),
    (
        "gcd(x: int, y: int) requires x >= 0 and y >= 0 returns r: int ensures r >= 0 uses a: int, b: int "
        "{ a = x; b = y; while (b != 0) invariant a >= 0 and b >= 0 { r = a; a = b; b = r - (r / b) * b; } r = a; }",
        "gcd",
        ["12", "18"],
        "6",
        True,
    ),
    (
        "sumto(n: int) returns s: int uses i: int { s = 0; i = 1; while (i <= n) { s = s + i; i = i + 1; } }",
        "sumto",
        ["10"],
        "55",
        True,
    ),
    (
        "fact(n: int) returns r: int uses i: int { r = 1; i = 2; while (i <= n) { r = r * i; i = i + 1; } }",
        "fact",
        ["5"],
        "120",
        True,
    ),
    (
        "fib(n: int) returns r: int uses a: int, b: int "
        "{ if (n < 2) r = n; else { a = fib(n - 1); b = fib(n - 2); r = a + b; } }",
        "fib",
        ["10"],
        "55",
        True,
    ),
    (
        "divmod(a: int, b: int) returns q: int, r: int { q = a / b; r = a - q * b; }",
        "divmod",
        ["17", "5"],
        "[3, 2]",
        True,
    ),
    (
        "divmod(a: int, b: int) returns q: int, r: int { q = a / b; r = a - q * b; } "
        "caller(a: int, b: int) returns s: int uses q: int, r: int { q, r = divmod(a, b); s = q * 100 + r; }",
        "caller",
        ["17", "5"],
        "302",
        True,
    ),
    (
        "sign(x: int) returns r: int "
        "{ if (x > 0 and not x == 5 or x == -3) r = 1; else if (x < 0) r = -1; else r = 0; }",
        "sign",
        ["5"],
        "0",
        True,
    ),
    (
        "sign(x: int) returns r: int "
        "{ if (x > 0 and not x == 5 or x == -3) r = 1; else if (x < 0) r = -1; else r = 0; }",
        "sign",
        ["-3"],
        "1",
        True,
    ),
    (
        "sign(x: int) returns r: int "
        "{ if (x > 0 and not x == 5 or x == -3) r = 1; else if (x < 0) r = -1; else r = 0; }",
        "sign",
        ["-4"],
        "-1",
        True,
    ),
    (
        "grow() returns a: int[] { a[0] = 42; a[3] = 17; }",
        "grow",
        [],
        "[42, 0, 0, 17]",
        False,
    ),
    (
        "growlen() returns n: int uses a: int[] { a[0] = 42; a[3] = 17; n = length(a); }",
        "growlen",
        [],
        "4",
        False,
    ),
    ("empty() returns a: int[] { }", "empty", [], "[]", False),
    (
        "copy(a: int[]) returns c: int uses b: int[] { b = a; b[0] = 99; c = a[0] * 1000 + b[0]; }",
        "copy",
        ["[1,2,3]"],
        "1099",
        False,
    ),
    (
        "sumarr(a: int[]) returns s: int uses i: int "
        "{ s = 0; i = 0; while (i < length(a)) { s = s + a[i] * 2 - a[i]; i = i + 1; } }",
        "sumarr",
        ["[1,2,3,4]"],
        "10",
        False,
    ),
    (
        "fill(a: int[], v: int) returns b: int[] uses i: int "
        "{ b = a; i = 0; while (i < length(a)) { b[i] = v + 0; i = i + 1; } }",
        "fill",
        ["[1,2,3]", "7"],
        "[7, 7, 7]",
        False,
    ),
    ("len(a: int[]) returns n: int { n = length(a); }", "len", ["[]"], "0", False),
    (
        "inc(a: int[]) returns b: int[] { b = a; b[0] = a[0] + 1; } "
        "wrap(a: int[]) returns c: int[] uses t: int[] { t = inc(a); c = inc(t); }",
        "wrap",
        ["[5]"],
        "[7]",
        False,
    ),
    (
        "f(a: int, b: int) returns r: int { r = a / b; }",
        "f",
        ["1", "0"],
        ("exc", "java.lang.ArithmeticException"),
        True,
    ),
    (
        "get(a: int[], i: int) returns r: int { r = a[i]; }",
        "get",
        ["[1,2,3]", "5"],
        ("exc", "java.lang.ArrayIndexOutOfBoundsException"),
        False,
    ),
    (
        "get(a: int[], i: int) returns r: int { r = a[i]; }",
        "get",
        ["[1,2,3]", "-1"],
        ("exc", "java.lang.ArrayIndexOutOfBoundsException"),
        False,
    ),
    (
        "put(i: int) returns a: int[] { a[i] = 1; }",
        "put",
        ["-1"],
        ("exc", "java.lang.ArrayIndexOutOfBoundsException"),
        False,
    ),
    (
        "// привет, мир\nf() returns r: int { r = 1; } // ёж",
        "f",
        [],
        "1",
        True,
    ),
    (
        "chk(x: int) returns r: int { assert x > 0; r = x; }",
        "chk",
        ["-1"],
        "-1",
        True,
    ),
]

NEG = [
    ("f() returns r: int { r = ; }", "; }", "expected"),
    ("f() returns r: int { r = x; }", "x;", "unknown name"),
    (
        "f(a: int) returns r: int { a = 1; r = a; }",
        "a = 1",
        "cannot assign to parameter",
    ),
    (
        "f(a: int[]) returns r: int { a[0] = 1; r = 0; }",
        "a[0]",
        "cannot assign to parameter",
    ),
    ("f(a: int[]) returns r: int { r = a; }", "r = a", "cannot assign"),
    (
        "g() returns a: int { a = 1; } f() returns r: int, s: int { r, s = g(); }",
        "r, s",
        "returns 1",
    ),
    (
        "g(a: int) returns b: int { b = a; } f() returns r: int { r = g(1, 2); }",
        "g(1, 2)",
        "expects 1",
    ),
    ("f() returns r: int uses x { r = 1; }", "x {", "cannot infer"),
    ("f() returns r: int { r = 1 # 2; }", "#", "bad character"),
    ("f() returns r: int { r = 1; } я", "я", "bad character"),
]


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")


def expect(label, ok, detail=""):
    if ok:
        print(f"SUCCESS: {label}")
    else:
        print(f"FAIL: {label} {detail}")
        fails.append(label)


def lc(src, i):
    line = src.count("\n", 0, i) + 1
    col = i - (src.rfind("\n", 0, i) + 1) + 1
    return f"{line}:{col}:"


def compile_to(d, name, src, tag, *flags):
    path = os.path.join(d, name + ".funny")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(src)
    out = os.path.join(d, tag + "_" + name)
    os.makedirs(out, exist_ok=True)
    r = sh([sys.executable, "-m", MODULE + ".main", path, "-o", out, *flags])
    return r, out


def judge(stdout, rc, expected, native):
    stdout = stdout.strip()
    if isinstance(expected, tuple):
        prefix = "exception" if native else "exception: " + expected[1]
        return rc == 1 and stdout.startswith(prefix)
    return rc == 0 and stdout == expected


def run_jvm(out, name, fn, args):
    r = sh(["java", "-cp", out + os.pathsep + RT, "Run", name, fn, *args])
    return r.stdout, r.returncode


def test_jvm(d):
    for idx, (src, fn, args, exp, native) in enumerate(CASES):
        name = f"c{idx}"
        for tag, flags in (("o2", ()), ("o0", ("-O0",))):
            label = f"jvm {tag} {fn}{args}"
            r, out = compile_to(d, name, src, tag, *flags)
            if r.returncode != 0:
                expect(label, False, r.stderr)
                continue
            stdout, rc = run_jvm(out, name, fn, args)
            expect(label, judge(stdout, rc, exp, False), f"got {stdout!r} rc={rc}")


def test_asserts(d):
    src = "chk(x: int) returns r: int { assert x > 0; r = x; }"
    r, out = compile_to(d, "ca", src, "rt", "--runtime-asserts")
    expect("runtime-asserts compiles", r.returncode == 0, r.stderr)
    stdout, rc = run_jvm(out, "ca", "chk", ["-1"])
    expect(
        "runtime-asserts violation",
        judge(stdout, rc, ("exc", "java.lang.AssertionError"), False),
        stdout,
    )
    stdout, rc = run_jvm(out, "ca", "chk", ["5"])
    expect("runtime-asserts holds", judge(stdout, rc, "5", False), stdout)
    src = "chk(x: int) returns r: int { assume x > 0; r = x; }"
    r, out = compile_to(d, "cm", src, "rt", "--runtime-asserts")
    expect("runtime assume compiles", r.returncode == 0, r.stderr)
    stdout, rc = run_jvm(out, "cm", "chk", ["-1"])
    expect("runtime assume violation", judge(stdout, rc, ("exc", "java.lang.AssertionError"), False), stdout)
    r, out = compile_to(d, "cm2", src, "plain")
    stdout, rc = run_jvm(out, "cm2", "chk", ["-1"])
    expect("assume ignored without flag", judge(stdout, rc, "-1", False), stdout)


def test_neg(d):
    for idx, (src, marker, msg) in enumerate(NEG):
        r, _ = compile_to(d, f"n{idx}", src, "neg")
        where = lc(src, src.index(marker))
        ok = r.returncode == 1 and where in r.stderr and msg in r.stderr
        expect(f"negative {msg} at {where}", ok, r.stderr)


def test_classfile(d):
    src = "f() returns r: int { r = 1; }"
    r, out = compile_to(d, "cls", src, "fmt")
    files = os.listdir(out)
    expect("single class file", files == ["cls.class"], str(files))
    with open(os.path.join(out, "cls.class"), "rb") as fh:
        head = fh.read(8)
    expect(
        "class magic and version",
        head[:4] == b"\xca\xfe\xba\xbe" and head[7] == 50,
        repr(head),
    )


def test_llvm(d):
    clang = shutil.which("clang")
    if clang is None:
        print("SKIP: clang not found, native execution is not tested")
        return
    rt = os.path.join(d, "rt.o")
    b = sh([clang, "-O2", "-c", RT + "/funny_rt.c", "-o", rt])
    expect("llvm runtime compiles", b.returncode == 0, b.stderr)
    for idx, (src, fn, args, exp, native) in enumerate(CASES):
        name = f"c{idx}"
        label = f"llvm {fn}{args}"
        r, out = compile_to(d, name, src, "ll", "--target", "llvm", "--entry", fn)
        if r.returncode != 0:
            expect(label, False, r.stderr)
            continue
        ll = os.path.join(out, name + ".ll")
        exe = os.path.join(out, name)
        b = sh([clang, "-O1", ll, rt, "-o", exe])
        if b.returncode != 0:
            expect(label + " clang", False, b.stderr)
            continue
        e = sh([exe, *args])
        expect(
            label,
            judge(e.stdout, e.returncode, exp, True),
            f"got {e.stdout!r} rc={e.returncode}",
        )
    r, _ = compile_to(
        d,
        "mat",
        "f(a: int[][]) returns r: int { r = 0; }",
        "ll",
        "--target",
        "llvm",
        "--entry",
        "f",
    )
    expect(
        "llvm rejects int[][]",
        r.returncode == 1 and "unsupported" in r.stderr,
        r.stderr,
    )


def main():
    d = tempfile.mkdtemp()
    try:
        test_jvm(d)
        test_asserts(d)
        test_neg(d)
        test_classfile(d)
        test_llvm(d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    if fails:
        print(f"{len(fails)} failed")
        sys.exit(1)
    print("all tests passed")


main()
