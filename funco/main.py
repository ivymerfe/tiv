import argparse
import os
import sys

from hw01.dfa import dfa_from_csv
from hw02.parser import Node, parse
from hw03.checker import Checker, format_error
from hw04.ir import build_cfg, gen_module
from hw04.opt import optimize

from .codegen import compile_module
from .llvm import compile_llvm


def prep(n, runtime):
    k, f = n.kind, n.fields
    if k in ("Assert", "Assume"):
        if not runtime:
            return Node("Block", n.pos, body=[])
        n.kind = "Assert"
        return n
    if k in ("Block", "Seq"):
        f["body"] = [prep(s, runtime) for s in f["body"]]
    elif k == "If":
        f["then"] = prep(f["then"], runtime)
        if f["else_"] is not None:
            f["else_"] = prep(f["else_"], runtime)
    elif k == "While":
        f["body"] = prep(f["body"], runtime)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("-o", dest="out", default=".")
    ap.add_argument("-O0", dest="o0", action="store_true")
    ap.add_argument("--runtime-asserts", action="store_true")
    ap.add_argument("--target", choices=["jvm", "llvm"], default="jvm")
    ap.add_argument("--entry")
    ap.add_argument("--dfa", default="dfa.csv")
    a = ap.parse_args()

    cls = os.path.splitext(os.path.basename(a.file))[0]

    text = open(a.file, encoding="utf-8").read()
    dfa = dfa_from_csv(a.dfa)
    ast, errs = parse(text, dfa)
    if ast is not None and not errs:
        c = Checker()
        c.check(ast)
        errs = sorted(set(c.errors))
    for pos, msg in errs:
        print(format_error(text, pos, msg), file=sys.stderr)
    if errs or ast is None:
        sys.exit(1)

    for n in ast.fields["items"]:
        if n.kind == "Function":
            n.fields["body"] = prep(n.fields["body"], a.runtime_asserts)

    funcs = gen_module(ast)
    passes = set() if a.o0 else {"cprop", "algebra", "dce"}
    for f in funcs:
        build_cfg(f)
        optimize(f, passes)

    os.makedirs(a.out, exist_ok=True)
    try:
        if a.target == "jvm":
            data = compile_module(cls, ast, funcs)
            with open(os.path.join(a.out, cls + ".class"), "wb") as fh:
                fh.write(data)
        else:
            data = compile_llvm(ast, funcs, a.entry)
            with open(os.path.join(a.out, cls + ".ll"), "w", encoding="utf-8") as fh:
                fh.write(data)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)


main()
