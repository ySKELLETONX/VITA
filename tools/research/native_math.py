"""Identifica natives puras de matemática executando o handler fora do jogo (Windows, build e95020b2...).

Uso: python -I -B tools/research/native_math.py <game_scarlett_master.exe> <saida.json>

Copia as seções do executável para memória deste processo (um processo por native, com prazo) e chama o
handler com argumentos conhecidos. Só entram handlers do bloco 0x4d01ee0..0x4d02bc0 cujos argumentos são
float ou 16 bytes. O resultado é comparado com fórmulas; só vale o que bate em todas as entradas de teste.
Nada do jogo é iniciado; nenhuma importação é resolvida, e o que precisar dela cai no processo filho.
"""
import ctypes
import json
import math
import os
import random
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..")]
FIRST, LAST = 0x4D01EE0, 0x4D02BC0
KINDS = {"v": 2, "E": 2, "A": 2, "W": 1, "f": 1, "i": 1, "q": 1}


def child(exe, rva, sig, ret, inputs):
    from build_native_reference import Image
    img = Image(exe)
    size = max(a + vs for vs, a, _, _ in img.secs) + 0x1000
    k = ctypes.WinDLL("kernel32")
    k.VirtualAlloc.restype = ctypes.c_void_p
    k.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
    base = k.VirtualAlloc(None, size, 0x3000, 0x40)
    for vs, a, rs, raw in img.secs:
        ctypes.memmove(base + a, img.d[raw:raw + min(vs, rs)], min(vs, rs))
    out = []
    for values in inputs:
        raw = b""
        for t, v in zip(sig, values):
            raw += struct.pack("<4f", *v) if t in "vEA" else struct.pack("<fI", v, 0) if t == "f" else struct.pack("<q", 0)
        args = ctypes.create_string_buffer(raw.ljust(0x100, b"\0"), 0x110)
        ret_at = ctypes.create_string_buffer(0x40)
        ctx = ctypes.create_string_buffer(struct.pack("<2Q2I", ctypes.addressof(args), ctypes.addressof(ret_at), len(raw) // 8, 2), 0x20)
        ctypes.CFUNCTYPE(None, ctypes.c_void_p)(base + rva)(ctypes.addressof(ctx))
        out.append(list(struct.unpack("<4f", ret_at.raw[:16])) if ret not in "bi" else [ret_at.raw[0] if ret == "b" else struct.unpack("<i", ret_at.raw[:4])[0]])
    print(json.dumps(out))


def vec(v):
    return v[:3]


def dot(a, b):
    return sum(x * y for x, y in zip(a[:3], b[:3]))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = length(a)
    return [x / n for x in a[:3]]


def sub(a, b):
    return [x - y for x, y in zip(a[:3], b[:3])]


def mul(a, k):
    return [x * k for x in a[:3]]


def qmul(a, b):
    (ax, ay, az, aw), (bx, by, bz, bw) = a, b
    return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz]


def conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def rotate(q, v):
    return qmul(qmul(q, [*v[:3], 0]), conj(q))[:3]


def slerp(t, a, b):
    d = sum(x * y for x, y in zip(a, b))
    b = [-x for x in b] if d < 0 else b
    w = math.acos(max(-1, min(1, abs(d))))
    if w < 1e-6:
        return a
    return [(math.sin((1 - t) * w) * x + math.sin(t * w) * y) / math.sin(w) for x, y in zip(a, b)]


def nlerp(t, a, b):
    d = sum(x * y for x, y in zip(a, b))
    b = [-x for x in b] if d < 0 else b
    q = [x + t * (y - x) for x, y in zip(a, b)]
    n = math.sqrt(sum(x * x for x in q))
    return [x / n for x in q]


def add(a, b):
    return [x + y for x, y in zip(a[:3], b[:3])]


class Inverse(list):
    """O resultado, passado de volta por from_euler, tem de dar a entrada."""

    def __init__(self, q, order):
        super().__init__(q)
        self.order = order


def axis(i, ang):
    q = [0, 0, 0, math.cos(ang / 2)]
    q[i] = math.sin(ang / 2)
    return q


def from_euler(v, order, scale=1.0):
    q = [0, 0, 0, 1]
    for i in order:
        q = qmul(q, axis(i, v[i] * scale))
    return q


FORMULAS = {
    "v:f": {"length": lambda a: length(a), "squared length": lambda a: dot(a, a), "length in xy": lambda a: math.hypot(a[0], a[1]),
            "heading (atan2(-x, y))": lambda a: math.atan2(-a[0], a[1]), "atan2(x, y)": lambda a: math.atan2(a[0], a[1]), "atan2(y, x)": lambda a: math.atan2(a[1], a[0]),
            "pitch": lambda a: math.atan2(a[2], math.hypot(a[0], a[1])), "pitch, negated": lambda a: -math.atan2(a[2], math.hypot(a[0], a[1])),
            "quaternion length": lambda a: math.sqrt(sum(x * x for x in a))},
    "f:f": {"degrees to radians": lambda a: math.radians(a), "radians to degrees": lambda a: math.degrees(a), "wrap to -pi..pi": lambda a: math.atan2(math.sin(a), math.cos(a)),
            "wrap to 0..2pi": lambda a: a % (2 * math.pi), "wrap to -180..180": lambda a: (a + 180) % 360 - 180, "sqrt": lambda a: math.sqrt(abs(a)), "absolute value": abs,
            "sin": math.sin, "cos": math.cos, "acos": lambda a: math.acos(max(-1, min(1, a))), "asin": lambda a: math.asin(max(-1, min(1, a)))},
    "vv:f": {"dot product": dot, "distance": lambda a, b: length(sub(a, b)), "squared distance": lambda a, b: dot(sub(a, b), sub(a, b)),
             "distance in xy": lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]), "angle between (radians)": lambda a, b: math.acos(max(-1, min(1, dot(unit(a), unit(b))))),
             "angle between (degrees)": lambda a, b: math.degrees(math.acos(max(-1, min(1, dot(unit(a), unit(b)))))), "four-component dot": lambda a, b: sum(x * y for x, y in zip(a, b)),
             "angle between quaternions": lambda a, b: 2 * math.acos(max(-1, min(1, abs(sum(x * y for x, y in zip(a, b)))))),
             "heading from first to second": lambda a, b: math.atan2(-(b[0] - a[0]), b[1] - a[1]), "dot in xy": lambda a, b: a[0] * b[0] + a[1] * b[1]},
    "v:v": {"normalize": unit, "normalize in xy": lambda a: [a[0] / math.hypot(a[0], a[1]), a[1] / math.hypot(a[0], a[1]), 0], "negate": lambda a: mul(a, -1), "absolute value": lambda a: [abs(x) for x in a[:3]],
            "quaternion conjugate": conj, "quaternion normalize": lambda a: [x / math.sqrt(sum(y * y for y in a)) for x in a], "square": lambda a: [x * x for x in a[:3]],
            "heading vector": lambda a: [-math.sin(a[2]), math.cos(a[2]), 0], "degrees to radians": lambda a: [math.radians(x) for x in a[:3]], "radians to degrees": lambda a: [math.degrees(x) for x in a[:3]],
            "forward of quaternion": lambda a: rotate(a, [0, 1, 0]), "right of quaternion": lambda a: rotate(a, [1, 0, 0]), "up of quaternion": lambda a: rotate(a, [0, 0, 1]),
            **{f"quaternion from Euler radians, order {''.join('xyz'[i] for i in o)}": (lambda a, o=o: from_euler(a, o)) for o in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0))},
            **{f"quaternion from Euler degrees, order {''.join('xyz'[i] for i in o)}": (lambda a, o=o: from_euler(a, o, math.pi / 180)) for o in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0))}},
    "vv:v": {"cross product": cross, "sum": lambda a, b: [x + y for x, y in zip(a[:3], b[:3])], "first minus second": sub, "second minus first": lambda a, b: sub(b, a), "componentwise product": lambda a, b: [x * y for x, y in zip(a[:3], b[:3])],
             "quaternion product a*b": qmul, "quaternion product b*a": lambda a, b: qmul(b, a), "rotate second by quaternion first": rotate, "rotate first by quaternion second": lambda a, b: rotate(b, a),
             "rotate second by inverse of first": lambda a, b: rotate(conj(a), b), "rotate first by inverse of second": lambda a, b: rotate(conj(b), a), "minimum": lambda a, b: [min(x, y) for x, y in zip(a[:3], b[:3])],
             "maximum": lambda a, b: [max(x, y) for x, y in zip(a[:3], b[:3])], "project first on second": lambda a, b: mul(b, dot(a, b) / dot(b, b)), "project second on first": lambda a, b: mul(a, dot(a, b) / dot(a, a)),
             "unit direction first to second": lambda a, b: unit(sub(b, a)), "unit direction second to first": lambda a, b: unit(sub(a, b)), "reject first from second": lambda a, b: sub(a, mul(b, dot(a, b) / dot(b, b))),
             "reflect first on second": lambda a, b: sub(a, mul(b, 2 * dot(a, b))), "midpoint": lambda a, b: [(x + y) / 2 for x, y in zip(a[:3], b[:3])], "quaternion a * conj(b)": lambda a, b: qmul(a, conj(b)), "quaternion conj(a) * b": lambda a, b: qmul(conj(a), b),
             "quaternion conj(b) * a": lambda a, b: qmul(conj(b), a), "quaternion b * conj(a)": lambda a, b: qmul(b, conj(a)), "shortest rotation from first to second": lambda a, b: between(a, b), "shortest rotation from second to first": lambda a, b: between(b, a)},
    "vf:v": {"scale": lambda a, k: mul(a, k), "divide": lambda a, k: mul(a, 1 / k), "clamp length": lambda a, k: mul(a, min(1, k / length(a))), "set length": lambda a, k: mul(unit(a), k), "quaternion from axis and angle": lambda a, k: [*mul(unit(a), math.sin(k / 2)), math.cos(k / 2)],
             "quaternion from axis (unnormalized) and angle": lambda a, k: [*mul(a, math.sin(k / 2)), math.cos(k / 2)], "rotate about z by angle": lambda a, k: rotate(axis(2, k), a), "rotate about z by -angle": lambda a, k: rotate(axis(2, -k), a),
             "rotate about x by angle": lambda a, k: rotate(axis(0, k), a), "rotate about y by angle": lambda a, k: rotate(axis(1, k), a)},
    "fvv:v": {"lerp": lambda t, a, b: [x + t * (y - x) for x, y in zip(a[:3], b[:3])], "quaternion slerp": slerp, "quaternion nlerp": nlerp, "slerp without shortest arc": lambda t, a, b: slerp(t, a, b)},
    "vvf:b": {"equal within tolerance": lambda a, b, k: all(abs(x - y) <= k for x, y in zip(a[:3], b[:3]))},
    "vvvv:v": {}, "vvv:v": {}, ":f": {}
}
for _o in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
    FORMULAS["v:v"]["Euler radians from quaternion, order " + "".join("xyz"[i] for i in _o)] = lambda a, o=_o: Inverse(a, o)
FORMULAS["vv:v"]["quaternion conjugate of first"] = lambda a, b: conj(a)
for _i, _j, _k in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
    _n = ("first", "second", "third", "fourth")
    FORMULAS["vvv:v"][f"point to world: {_n[_i]} + {_n[_k]} rotated by quaternion {_n[_j]}"] = lambda *a, i=_i, j=_j, k=_k: add(a[i], rotate(a[j], a[k]))
    FORMULAS["vvv:v"][f"point to local: ({_n[_k]} - {_n[_i]}) rotated by inverse of quaternion {_n[_j]}"] = lambda *a, i=_i, j=_j, k=_k: rotate(conj(a[j]), sub(a[k], a[i]))
for _i in range(4):
    for _j in range(4):
        if _i != _j:
            _n = ("first", "second", "third", "fourth")
            FORMULAS["vvvv:v"][f"quaternion {_n[_i]} * {_n[_j]}"] = lambda *a, i=_i, j=_j: qmul(a[i], a[j])
            FORMULAS["vvvv:v"][f"quaternion inverse of {_n[_i]} * {_n[_j]}"] = lambda *a, i=_i, j=_j: qmul(conj(a[i]), a[j])
            FORMULAS["vvvv:v"][f"quaternion {_n[_i]} * inverse of {_n[_j]}"] = lambda *a, i=_i, j=_j: qmul(a[i], conj(a[j]))
            for _k in range(4):
                if _k not in (_i, _j):
                    FORMULAS["vvvv:v"][f"point to world: {_n[_i]} + {_n[_k]} rotated by quaternion {_n[_j]}"] = lambda *a, i=_i, j=_j, k=_k: add(a[i], rotate(a[j], a[k]))
                    FORMULAS["vvvv:v"][f"point to local: ({_n[_k]} - {_n[_i]}) rotated by inverse of quaternion {_n[_j]}"] = lambda *a, i=_i, j=_j, k=_k: rotate(conj(a[j]), sub(a[k], a[i]))


def between(a, b):
    a, b = unit(a), unit(b)
    c = cross(a, b)
    q = [*c, 1 + dot(a, b)]
    n = math.sqrt(sum(x * x for x in q))
    return [x / n for x in q]


def same(got, want):
    if isinstance(want, Inverse):
        return same(from_euler(got, want.order), list(want))
    want = list(want) if isinstance(want, (list, tuple)) else [want]
    if isinstance(want[0], bool):
        return bool(got[0]) == want[0]
    n = len(want)
    close = lambda s: all(math.isfinite(g) and abs(g - s * w) <= 2e-3 * max(1, abs(w)) for g, w in zip(got, want))  # noqa: E731
    return close(1) or (n == 4 and close(-1))  # q e -q são a mesma rotação


def tests(sig):
    r = random.Random(7)
    out = []
    for i in range(6):
        row = []
        for t in sig:
            if t in "vEA":
                v = [r.uniform(-2, 2) for _ in range(4)]
                if i % 2:  # metade com quaternions unitários
                    n = math.sqrt(sum(x * x for x in v))
                    v = [x / n for x in v]
                row.append([struct.unpack("<f", struct.pack("<f", x))[0] for x in v])
            elif t == "f":
                row.append(round(r.uniform(0.1, 0.9), 3))
            else:
                row.append(0)
        out.append(row)
    return out


def main():
    if sys.argv[1] == "--child":
        a = json.loads(sys.argv[2])
        return child(a["exe"], a["rva"], a["sig"], a["ret"], a["inputs"])
    with open(os.path.join(HERE, "..", "native_catalog_e95020b2.json"), encoding="utf-8") as f:
        cat = json.load(f)["natives"]
    found, failed = {}, {}
    for h, e in cat.items():
        rva, sig, ret = int(e[0], 16), e[4], e[5]
        if not FIRST <= rva <= LAST or not set(sig) <= set("vEAf") or ret not in "fvbE":
            continue
        inputs = tests(sig)
        shape = re.sub("[EA]", "v", sig) + ":" + ("v" if ret == "E" else ret)
        job = json.dumps({"exe": sys.argv[1], "rva": rva, "sig": sig, "ret": ret, "inputs": inputs})
        p = subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), "--child", job], capture_output=True, text=True, timeout=60)
        if p.returncode:
            failed[h] = f"{shape} exit {p.returncode:#x}"
            continue
        got = json.loads(p.stdout)
        hit = []
        for name, f in FORMULAS.get(shape, {}).items():
            # fórmulas de quaternion só valem nas entradas unitárias; as demais, em todas
            rows = [i for i in range(6) if i % 2] if "quaternion" in name or "slerp" in name or "rotat" in name else range(6)
            try:
                if all(same(got[i], f(*inputs[i])) for i in rows):
                    hit.append(name)
            except (ValueError, ZeroDivisionError, TypeError):
                continue
        (found if hit else failed)[h] = hit[0] if hit else f"{shape} {[round(x, 4) for x in got[1]]} <- {inputs[1]}"
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(found, f, indent=1)
    print(len(found), found)
    for h, x in failed.items():
        print("?", h, cat[h][0], x[:260])


if __name__ == "__main__":
    main()
