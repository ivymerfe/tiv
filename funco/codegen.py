from .classfile import Code, Pool, build_class
from .opcodes import *

ARR = "LImmutableIntArray;"
OWNER = "ImmutableIntArray"
BIN = {"add": IADD, "sub": ISUB, "mul": IMUL, "div": IDIV}
CMP = {
    "eq": IF_ICMPEQ,
    "ne": IF_ICMPNE,
    "lt": IF_ICMPLT,
    "ge": IF_ICMPGE,
    "gt": IF_ICMPGT,
    "le": IF_ICMPLE,
}
INT_OPS = set(BIN) | set(CMP) | {"neg", "len", "load"}


def jt(t):
    if t == "int":
        return "I"
    if t == "int[]":
        return ARR
    raise ValueError(f"unsupported type {t}")


def ret_desc(rets):
    if len(rets) == 1:
        return jt(rets[0])
    if any(t != "int" for t in rets):
        raise ValueError("tuple returns support only int values")
    return "[I"


def sig_desc(ptypes, rets):
    return "(" + "".join(map(jt, ptypes)) + ")" + ret_desc(rets)


def infer(fn, sigs, declared):
    ty = dict(fn.params)
    ty.update(fn.rets)
    ty.update(declared)
    changed = True
    while changed:
        changed = False
        for b in fn.blocks:
            for i in b.instrs:
                new = []
                if i.op in INT_OPS:
                    new = [(i.dst[0], "int")]
                elif i.op == "aset":
                    new = [(i.dst[0], "int[]")]
                elif i.op == "call":
                    new = list(zip(i.dst, sigs[i.aux][1]))
                elif i.op == "mov":
                    a = i.args[0]
                    t = "int" if isinstance(a, int) else ty.get(a)
                    if t:
                        new = [(i.dst[0], t)]
                for d, t in new:
                    if d not in ty:
                        ty[d] = t
                        changed = True
    return ty


def gen_method(pool, cls, fn, sigs, declared):
    ty = infer(fn, sigs, declared)
    pnames = [n for n, _ in fn.params]
    names = list(pnames)
    for b in fn.blocks:
        for i in b.instrs:
            for v in i.dst + i.uses():
                if v not in names:
                    names.append(v)
    slot = {n: k for k, n in enumerate(names)}
    scratch = len(names)
    code = Code(pool)

    def push(a):
        if isinstance(a, int):
            code.iconst(a)
        else:
            code.var(ILOAD if ty[a] == "int" else ALOAD, slot[a])

    def store(d):
        code.var(ISTORE if ty[d] == "int" else ASTORE, slot[d])

    def vcall(op, name, desc):
        code.with_idx(op, pool.method(OWNER, name, desc))

    def empty_array():
        code.iconst(0)
        code.raw(NEWARRAY, T_INT)
        vcall(INVOKESTATIC, "of", "([I)" + ARR)

    for n in names:
        if n in pnames:
            continue
        if n not in ty:
            raise ValueError(f"cannot type {n} in {fn.name}")
        if ty[n] == "int":
            code.iconst(0)
        else:
            empty_array()
        store(n)

    cnt = 0
    blocks = fn.blocks
    for k, b in enumerate(blocks):
        nxt = blocks[k + 1].name if k + 1 < len(blocks) else None
        code.label(b.name)
        for i in b.instrs:
            o, a, d = i.op, i.args, i.dst
            if o == "mov":
                push(a[0])
                store(d[0])
            elif o == "neg":
                push(a[0])
                code.raw(INEG)
                store(d[0])
            elif o in BIN:
                push(a[0])
                push(a[1])
                code.raw(BIN[o])
                store(d[0])
            elif o in CMP:
                cnt += 1
                push(a[0])
                push(a[1])
                code.jump(CMP[o], f"@T{cnt}")
                code.iconst(0)
                code.jump(GOTO, f"@E{cnt}")
                code.label(f"@T{cnt}")
                code.iconst(1)
                code.label(f"@E{cnt}")
                store(d[0])
            elif o == "load":
                push(a[0])
                push(a[1])
                code.with_idx(INVOKEVIRTUAL, pool.method(OWNER, "get", "(I)I"))
                store(d[0])
            elif o == "len":
                push(a[0])
                code.with_idx(INVOKEVIRTUAL, pool.method(OWNER, "length", "()I"))
                store(d[0])
            elif o == "aset":
                for x in a:
                    push(x)
                code.with_idx(INVOKEVIRTUAL, pool.method(OWNER, "with", "(II)" + ARR))
                store(d[0])
            elif o == "call":
                for x in a:
                    push(x)
                ptypes, rtypes = sigs[i.aux]
                code.with_idx(INVOKESTATIC, pool.method(cls, i.aux, sig_desc(ptypes, rtypes)))
                if len(d) == 1:
                    store(d[0])
                else:
                    code.var(ASTORE, scratch)
                    for j, x in enumerate(d):
                        code.var(ALOAD, scratch)
                        code.iconst(j)
                        code.raw(IALOAD)
                        store(x)
            elif o == "jmp":
                if i.aux[0] != nxt:
                    code.jump(GOTO, i.aux[0])
            elif o == "br":
                t, f = i.aux
                push(a[0])
                if t == nxt:
                    code.jump(IFEQ, f)
                elif f == nxt:
                    code.jump(IFNE, t)
                else:
                    code.jump(IFNE, t)
                    code.jump(GOTO, f)
            elif o == "ret":
                if len(fn.rets) == 1:
                    push(a[0])
                    code.raw(IRETURN if fn.rets[0][1] == "int" else ARETURN)
                else:
                    code.iconst(len(a))
                    code.raw(NEWARRAY, 10)
                    for j, x in enumerate(a):
                        code.raw(DUP)
                        code.iconst(j)
                        push(x)
                        code.raw(IASTORE)
                    code.raw(ARETURN)
            elif o == "trap":
                code.with_idx(NEW, pool.cls("java/lang/AssertionError"))
                code.raw(DUP)
                code.with_idx(
                    INVOKESPECIAL,
                    pool.method("java/lang/AssertionError", "<init>", "()V"),
                )
                code.raw(ATHROW)
            else:
                raise ValueError(f"unknown op {o}")

    maxargs = max((len(i.args) for b in blocks for i in b.instrs), default=0)
    ptypes, rtypes = sigs[fn.name]
    return fn.name, sig_desc(ptypes, rtypes), code.assemble(), maxargs + 6, scratch + 1


def compile_module(cls, ast, funcs):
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
    pool = Pool()
    methods = [gen_method(pool, cls, f, sigs, declared[f.name]) for f in funcs]
    return build_class(cls, methods, pool)
