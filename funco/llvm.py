from .classfile import wrap
from .codegen import infer

LT = {"int": "i32", "int[]": "ptr"}
CMPS = {"eq": "eq", "ne": "ne", "lt": "slt", "le": "sle", "gt": "sgt", "ge": "sge"}
BINS = {"add": "add", "sub": "sub", "mul": "mul"}
PRINT = {"int": "fr_print_int", "int[]": "fr_print_arr"}

DECLS = """declare i32 @fr_div(i32, i32)
declare ptr @fr_empty()
declare i32 @fr_len(ptr)
declare i32 @fr_get(ptr, i32)
declare ptr @fr_with(ptr, i32, i32)
declare void @fr_trap()
declare void @fr_usage()
declare i32 @fr_arg_int(ptr, i32)
declare ptr @fr_arg_arr(ptr, i32)
declare void @fr_print_int(i32)
declare void @fr_print_arr(ptr)
declare void @fr_open()
declare void @fr_sep()
declare void @fr_close()
declare void @fr_nl()"""


def lt(t):
    if t not in LT:
        raise ValueError(f"llvm backend: unsupported type {t}")
    return LT[t]


class FuncGen:
    def __init__(self, fn, sigs, declared):
        self.fn = fn
        self.sigs = sigs
        self.ty = infer(fn, sigs, declared)
        self.out = []
        self.nt = 0
        names = [n for n, _ in fn.params]
        for b in fn.blocks:
            for i in b.instrs:
                for v in i.dst + i.uses():
                    if v not in names:
                        names.append(v)
        self.names = names
        self.slot = {n: f"%v{k}" for k, n in enumerate(names)}

    def tmp(self):
        self.nt += 1
        return f"%x{self.nt}"

    def emit(self, s):
        self.out.append("  " + s)

    def tyof(self, a):
        return "int" if isinstance(a, int) else self.ty[a]

    def val(self, a):
        if isinstance(a, int):
            return str(wrap(a))
        t = self.tmp()
        self.emit(f"{t} = load {lt(self.ty[a])}, ptr {self.slot[a]}")
        return t

    def put(self, d, v):
        self.emit(f"store {lt(self.ty[d])} {v}, ptr {self.slot[d]}")

    def call(self, ret, name, args):
        t = self.tmp()
        self.emit(f"{t} = call {ret} @{name}({args})")
        return t

    def instr(self, i):
        o, a, d = i.op, i.args, i.dst
        if o == "mov":
            self.put(d[0], self.val(a[0]))
        elif o == "neg":
            t = self.tmp()
            self.emit(f"{t} = sub i32 0, {self.val(a[0])}")
            self.put(d[0], t)
        elif o in BINS:
            x, y = self.val(a[0]), self.val(a[1])
            t = self.tmp()
            self.emit(f"{t} = {BINS[o]} i32 {x}, {y}")
            self.put(d[0], t)
        elif o == "div":
            x, y = self.val(a[0]), self.val(a[1])
            self.put(d[0], self.call("i32", "fr_div", f"i32 {x}, i32 {y}"))
        elif o in CMPS:
            x, y = self.val(a[0]), self.val(a[1])
            c, z = self.tmp(), self.tmp()
            self.emit(f"{c} = icmp {CMPS[o]} i32 {x}, {y}")
            self.emit(f"{z} = zext i1 {c} to i32")
            self.put(d[0], z)
        elif o == "load":
            x, y = self.val(a[0]), self.val(a[1])
            self.put(d[0], self.call("i32", "fr_get", f"ptr {x}, i32 {y}"))
        elif o == "len":
            self.put(d[0], self.call("i32", "fr_len", f"ptr {self.val(a[0])}"))
        elif o == "aset":
            x, y, z = (self.val(v) for v in a)
            self.put(d[0], self.call("ptr", "fr_with", f"ptr {x}, i32 {y}, i32 {z}"))
        elif o == "call":
            ptypes, rtypes = self.sigs[i.aux]
            args = [f"{lt(t)} {self.val(x)}" for t, x in zip(ptypes, a)]
            if len(rtypes) == 1:
                r = self.call(lt(rtypes[0]), "fn_" + i.aux, ", ".join(args))
                self.put(d[0], r)
            else:
                args += [f"ptr {self.slot[x]}" for x in d]
                self.emit(f"call void @fn_{i.aux}({', '.join(args)})")
        elif o == "jmp":
            self.emit(f"br label %b_{i.aux[0]}")
        elif o == "br":
            c = self.tmp()
            self.emit(f"{c} = icmp ne i32 {self.val(a[0])}, 0")
            self.emit(f"br i1 {c}, label %b_{i.aux[0]}, label %b_{i.aux[1]}")
        elif o == "ret":
            vs = [(lt(self.tyof(x)), self.val(x)) for x in a]
            if len(vs) == 1:
                self.emit(f"ret {vs[0][0]} {vs[0][1]}")
            else:
                for j, (t, v) in enumerate(vs):
                    self.emit(f"store {t} {v}, ptr %o{j}")
                self.emit("ret void")
        elif o == "trap":
            self.emit("call void @fr_trap()")
            self.emit("unreachable")
        else:
            raise ValueError(f"llvm backend: unsupported operation {o}")

    def gen(self):
        fn = self.fn
        n = len(fn.rets)
        ps = [f"{lt(t)} %p{k}" for k, (_, t) in enumerate(fn.params)]
        if n > 1:
            ps += [f"ptr %o{j}" for j in range(n)]
        rt = lt(fn.rets[0][1]) if n == 1 else "void"
        self.out.append("prologue:")
        pnames = {p for p, _ in fn.params}
        for v in self.names:
            if v not in self.ty:
                raise ValueError(f"llvm backend: cannot type {v} in {fn.name}")
            self.emit(f"{self.slot[v]} = alloca {lt(self.ty[v])}")
        for v in self.names:
            if v in pnames:
                continue
            if self.ty[v] == "int":
                self.emit(f"store i32 0, ptr {self.slot[v]}")
            else:
                e = self.call("ptr", "fr_empty", "")
                self.emit(f"store ptr {e}, ptr {self.slot[v]}")
        for k, (v, t) in enumerate(fn.params):
            self.emit(f"store {lt(t)} %p{k}, ptr {self.slot[v]}")
        self.emit(f"br label %b_{fn.blocks[0].name}")
        for b in fn.blocks:
            self.out.append(f"b_{b.name}:")
            for i in b.instrs:
                self.instr(i)
        head = f"define {rt} @fn_{fn.name}({', '.join(ps)}) {{"
        return "\n".join([head] + self.out + ["}"])


def main_ir(name, sig):
    pts, rts = sig
    L = [
        "define i32 @funny_main(i32 %argc, ptr %argv) {",
        "entry:",
        f"  %short = icmp slt i32 %argc, {len(pts) + 1}",
        "  br i1 %short, label %usage, label %run",
        "usage:",
        "  call void @fr_usage()",
        "  ret i32 2",
        "run:",
    ]
    args = []
    for k, t in enumerate(pts):
        f = "fr_arg_int" if t == "int" else "fr_arg_arr"
        L.append(f"  %a{k} = call {lt(t)} @{f}(ptr %argv, i32 {k + 1})")
        args.append(f"{lt(t)} %a{k}")
    if len(rts) == 1:
        L.append(f"  %res = call {lt(rts[0])} @fn_{name}({', '.join(args)})")
        L.append(f"  call void @{PRINT[rts[0]]}({lt(rts[0])} %res)")
    else:
        for j, t in enumerate(rts):
            L.append(f"  %r{j} = alloca {lt(t)}")
        outs = [f"ptr %r{j}" for j in range(len(rts))]
        L.append(f"  call void @fn_{name}({', '.join(args + outs)})")
        L.append("  call void @fr_open()")
        for j, t in enumerate(rts):
            if j:
                L.append("  call void @fr_sep()")
            L.append(f"  %q{j} = load {lt(t)}, ptr %r{j}")
            L.append(f"  call void @{PRINT[t]}({lt(t)} %q{j})")
        L.append("  call void @fr_close()")
    L.append("  call void @fr_nl()")
    L.append("  ret i32 0")
    L.append("}")
    return "\n".join(L)


def compile_llvm(ast, funcs, entry=None):
    fnodes = [n for n in ast.fields["items"] if n.kind == "Function"]
    sigs = {
        n.fields["name"]: (
            [p.fields["type"] for p in n.fields["params"]],
            [r.fields["type"] for r in n.fields["returns"]],
        )
        for n in fnodes
    }
    declared = {
        n.fields["name"]: {
            l.fields["name"]: l.fields["ty"]
            for l in n.fields["locals"]
            if l.fields.get("ty")
        }
        for n in fnodes
    }
    parts = [DECLS]
    for f in funcs:
        parts.append(FuncGen(f, sigs, declared[f.name]).gen())
    if entry is not None:
        if entry not in sigs:
            raise ValueError(f"unknown entry function {entry!r}")
        parts.append(main_ir(entry, sigs[entry]))
    return "\n\n".join(parts) + "\n"
