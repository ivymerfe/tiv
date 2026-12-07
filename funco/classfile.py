import struct
from .opcodes import *


def wrap(v):
    return (v + 2**31) % 2**32 - 2**31


class Pool:
    def __init__(self):
        self.items = []
        self.index = {}

    def add(self, key, data):
        if key not in self.index:
            self.items.append(data)
            self.index[key] = len(self.items)
        return self.index[key]

    def utf8(self, s):
        b = s.encode("utf-8")
        return self.add(("u", s), bytes([CONST_UTF8]) + struct.pack(">H", len(b)) + b)

    def integer(self, v):
        return self.add(("i", v), bytes([CONST_INTEGER]) + struct.pack(">i", v))

    def cls(self, name):
        return self.add(("c", name), bytes([CONST_CLASS]) + struct.pack(">H", self.utf8(name)))

    def nat(self, name, desc):
        return self.add(
            ("n", name, desc),
            bytes([CONST_NAMEANDTYPE]) + struct.pack(">HH", self.utf8(name), self.utf8(desc)),
        )

    def method(self, owner, name, desc):
        return self.add(
            ("m", owner, name, desc),
            bytes([CONST_METHODREF]) + struct.pack(">HH", self.cls(owner), self.nat(name, desc)),
        )


class Code:
    def __init__(self, pool):
        self.pool = pool
        self.items = []

    def raw(self, *bs):
        self.items.append(("b", bytes(bs)))

    def label(self, name):
        self.items.append(("l", name))

    def jump(self, op, name):
        self.items.append(("j", op, name))

    def with_idx(self, op, idx):
        self.items.append(("b", bytes([op]) + struct.pack(">H", idx)))

    def iconst(self, v):
        v = wrap(v)
        if -1 <= v <= 5:
            self.raw(ICONST_0 + v)
        elif -128 <= v <= 127:
            self.raw(BIPUSH, v & 0xFF)
        elif -32768 <= v <= 32767:
            self.items.append(("b", bytes([SIPUSH]) + struct.pack(">h", v)))
        else:
            i = self.pool.integer(v)
            if i < 256:
                self.raw(LDC, i)
            else:
                self.with_idx(LDC_W, i)

    def var(self, op, slot):
        if slot < 256:
            self.raw(op, slot)
        else:
            self.items.append(("b", bytes([WIDE, op]) + struct.pack(">H", slot)))

    def assemble(self):
        pos = {}
        p = 0
        for it in self.items:
            if it[0] == "l":
                pos[it[1]] = p
            else:
                p += len(it[1]) if it[0] == "b" else 3
        out = bytearray()
        for it in self.items:
            if it[0] == "b":
                out += it[1]
            elif it[0] == "j":
                out += bytes([it[1]]) + struct.pack(">h", pos[it[2]] - len(out))
        return bytes(out)


def build_class(name, methods, pool):
    body = b""
    for mname, desc, code, max_stack, max_locals in methods:
        attr = struct.pack(">HHI", max_stack, max_locals, len(code)) + code
        attr += struct.pack(">HH", 0, 0)
        body += struct.pack(
            ">HHHH", ACC_PUBLIC | ACC_STATIC, pool.utf8(mname), pool.utf8(desc), 1
        )
        body += struct.pack(">HI", pool.utf8("Code"), len(attr)) + attr
    this_idx = pool.cls(name)
    super_idx = pool.cls("java/lang/Object")
    head = b"\xca\xfe\xba\xbe" + struct.pack(">HHH", 0, CLASS_VERSION, len(pool.items) + 1)
    head += b"".join(pool.items)
    flags = ACC_PUBLIC | ACC_FINAL | ACC_SUPER
    head += struct.pack(">HHHHHH", flags, this_idx, super_idx, 0, 0, len(methods))
    return head + body + struct.pack(">H", 0)
