"""Textos no HUD do próprio jogo, executados na thread do jogo: objetivo, feed e indicador de espera.

Build e95020b2...: 0xbb8c275af34a2e1e (SET do objetivo em cache) chama 0x1504870(gerente, utf-8),
que copia até 511 bytes para gerente+0x130; _UILOG_PRINT_CACHED_OBJECTIVE chama
0x1503450(gerente, ms), que exibe. O gerente vem de 0x5809fc0. O SET de script só aceita texto do
próprio jogo; aqui a função interna recebe texto livre. Como nos handlers, tudo roda com o mutex
0xaad44e0 travado (0x4b40 / 0x4d9dab0).

Feed (docs/reverse-engineering.md, "Feed do HUD"): como as natives 0x44c1670 a 0x44c1d30, aloca o item
(0x4f97130), chama o construtor do tipo, preenche os textos (0xc1b970, cópia do jogo) e entrega a
0x1ca1cd0(feed, tipo, item), que passa a ser dono dele e devolve um id. O jogo cuida da fila e do tempo.
"""
from __future__ import annotations

import struct
import threading

from game_calls import STOP_IF_NULL, GameCalls, Ref

MUTEX, LOCK, UNLOCK = 0xAAD44E0, 0x4B40, 0x4D9DAB0
MANAGER, SET_TEXT, PRINT = 0x5809FC0, 0x1504870, 0x1503450
MAX_BYTES, FRAME, FRAMES, TEXT_AT, MAX_MS = 511, 0x200, 8, 0x100, 60_000

ALLOC, SET_STRING, POST, FEED = 0x4F97130, 0xC1B970, 0x1CA1CD0, 0x1390610
SPINNER_ON, SPINNER_OFF, SPINNER_BYTES = 0x44F8020, 0x44F8070, 127
FEED_FRAME, FEED_FRAMES, FEED_AT, FEED_TEXT_AT = 0x800, 8, 0x1000, 0x100
E_STYLE, E_SOUND, E_SECONDS = 0x34, 0x3C, 0x4C           # campos comuns do item
CANCEL, CLEAR_OBJECTIVE, O_OBJECTIVE = 0x225D290, 0x1A309E0, 0x130
MAX_RAW, T_ICON = 1700, 0x58
TOAST_SOUND = 0x13F721ACA7389CF6                          # HUD_Toast_Soundset e o som que a engine usa com ele
# estilo: (tipo, tamanho, construtor, {campo: deslocamento do texto}, [(deslocamento, u32)])
STYLES = {"toast": (12, 0xC8, 0x237F0E0, {"title": 0x98, "text": 0xA8}, []),
          "ticker": (11, 0x68, 0x5A7A130, {"text": 0x60}, []),
          "help": (4, 0x68, 0x237EA50, {"text": 0x60}, []),
          "big": (1, 0x70, 0x237E6E0, {"title": 0x68, "text": 0x60, "detail": 0x58}, []),
          "badge": (0, 0xD8, 0x587B1A0, {"text": 0xD0}, []),
          "alert": (3, 0x80, 0x237F7D0, {"text": 0x60}, [(0x68, 0x6ED20DB5)]),   # gameupdate_stylenegative; sem estilo o texto some
          "notice": (3, 0x80, 0x237F7D0, {"text": 0x60}, [(0x68, 0x2762700F)]),  # gameupdate_styleprimary
          "score": (8, 0x88, 0x237E7D0, {"text": 0x58, "detail": 0x60}, []),     # +0x80 quantidade, +0x84 mostrar
          "corner": (6, 0x70, 0x237F6F0, {"text": 0x60}, []),
          "panel": (7, 0xF8, 0x237F610, {"title": 0x60, "text": 0x70}, [])}
TOAST_TEXT_ONLY = 0xFDECCF42                              # estilo do jogo para toast sem título

# args do stub: +0x10 descritor {u64 tamanho, u64 construtor, u32 tipo, u32 n, n x {u32 campo, u32 forma, u64 valor}};
# forma 0 = u32, 1 = texto, 2 = u64. ret: id do item, 0 se o jogo recusou.
FEED_CODE = ("535657415441554883ec20488b19488b710848c70600000000488b7b1048b9{mutex}48b8{lock}ffd048b8{mgr}ffd0"
             "4989c54885c0747b488b0f48b8{alloc}ffd04889c34885c074644889c1ff57084531e4443b6714733b4489e048c1e004"
             "488d4407188b084801d9488b500883780401740f8378040274048911eb11488911eb0c48b8{setstr}ffd041ffc4ebbf"
             "4c89e98b57104989d848b8{post}ffd089c148890e48b9{mutex}48b8{unlock}ffd04883c420415d415c5f5e5bc3")


def joaat(text: str) -> int:
    h = 0
    for c in text.lower().encode():
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF


def mm3(text: str) -> int:
    """Murmur3 x64 128 (metade baixa) do nome em minúsculas: modelos e texturas do jogo."""
    m, c1, c2 = 2**64 - 1, 0x87C37B91114253D5, 0x4CF5AD432745937F
    d, h1, h2 = text.lower().encode(), 0, 0

    def rot(x, r):
        return ((x << r) | (x >> (64 - r))) & m

    def mix(k):
        k = (k ^ k >> 33) * 0xFF51AFD7ED558CCD & m
        k = (k ^ k >> 33) * 0xC4CEB9FE1A85EC53 & m
        return k ^ k >> 33
    n = len(d) // 16 * 16
    for i in range(0, n, 16):
        k1, k2 = struct.unpack_from("<2Q", d, i)
        h1 ^= rot(k1 * c1 & m, 31) * c2 & m
        h1 = ((rot(h1, 27) + h2) * 5 + 0x52DCE729) & m
        h2 ^= rot(k2 * c2 & m, 33) * c1 & m
        h2 = ((rot(h2, 31) + h1) * 5 + 0x38495AB5) & m
    k1, k2 = struct.unpack("<2Q", d[n:].ljust(16, b"\0"))
    h2 ^= rot(k2 * c2 & m, 33) * c1 & m
    h1 ^= rot(k1 * c1 & m, 31) * c2 & m
    h1, h2 = h1 ^ len(d), h2 ^ len(d)
    h1 = (h1 + h2) & m
    h2 = (h2 + h1) & m
    return (mix(h1) + mix(h2)) & m


def feed_code(base: int) -> bytes:
    rvas = {"mutex": MUTEX, "lock": LOCK, "mgr": FEED, "alloc": ALLOC, "setstr": SET_STRING, "post": POST, "unlock": UNLOCK}
    return bytes.fromhex(FEED_CODE.format(**{k: struct.pack("<Q", base + v).hex() for k, v in rvas.items()}))


def simple_code(base: int, rva: int) -> bytes:
    """rva(args[+0x10]) com o mutex."""
    def imm(r):
        return struct.pack("<Q", base + r).hex()
    return bytes.fromhex("534883ec20488b1948b9" + imm(MUTEX) + "48b8" + imm(LOCK) + "ffd0" "488b4b1048b8" + imm(rva) + "ffd0"
                         "48b9" + imm(MUTEX) + "48b8" + imm(UNLOCK) + "ffd04883c4205bc3")


# args do stub: +0x10 texto, +0x18 ms. ret: 1 se havia gerente.
# push rbx; push rsi; sub rsp,28h; mov rbx,[rcx]; mov rsi,[rcx+8]; and qword [rsi],0
# lock; mgr=MANAGER(); se nulo, sai; SET_TEXT(mgr,texto); PRINT(mgr,ms); [rsi]=1; unlock
_CALL = "48b8{}ffd0"


def code(base: int) -> bytes:
    def imm(rva):
        return struct.pack("<Q", base + rva).hex()

    def call(rva):
        return _CALL.format(imm(rva))
    lock = "48b9" + imm(MUTEX) + call(LOCK)
    unlock = "48b9" + imm(MUTEX) + call(UNLOCK)
    work = ("488bc8" "488b5310" + call(SET_TEXT)
            + call(MANAGER) + "488bc8" "8b5318" + call(PRINT)
            + "48c70601000000")
    size = len(work) // 2
    return bytes.fromhex("53564883ec28" "488b19" "488b7108" "48832600" + lock + call(MANAGER)
                         + "4885c0" + "74" + f"{size:02x}" + work + unlock + "4883c4285e5bc3")


def clip(text: str, lines=False) -> bytes:
    """UTF-8 no limite do jogo, sem cortar caractere. '~', '<' e '>' são marcação nos textos do jogo."""
    text = ("\n".join(" ".join(x.split()) for x in text.split("\n")) if lines else " ".join(text.split())).translate(str.maketrans("~<>", "-()"))
    return text.encode("utf-8")[:MAX_BYTES].decode("utf-8", "ignore").encode("utf-8")


class GameHud:
    def __init__(self, engine):
        self.engine, self.block, self.frame, self.lock = engine, None, 0, threading.Lock()
        self.feed_at, self.spinning, self.last_id = None, False, 0
        self.calls = GameCalls(engine)
        self.objective, self.timer = b"", None

    def install(self):
        if self.block is None:
            p = self.engine.p
            block = p.alloc(0x2000)
            p.write(block, code(p.g.base))
            self.block = block

    def message(self, text: str, seconds: float, timeout=5.0):
        """True exibido, False recusado pelo jogo, None sem resposta (pode rodar depois)."""
        data = clip(text)
        if not data:
            return False
        with self.lock:
            self.install()
            # Um pedido atrasado ainda lê o quadro dele: os quadros se revezam.
            self.frame = (self.frame + 1) % FRAMES
            at = self.block + TEXT_AT + FRAME * self.frame
            p = self.engine.p
            p.write(at, data + b"\0")
            ms = min(int(seconds * 1000), MAX_MS)
            r = self.run(self.block, struct.pack("<QQ", at, ms), timeout)
            if r == 1:
                self.expire(data, ms / 1000 + 0.5)
            return None if r is None else r == 1

    def expire(self, data, seconds):
        """O jogo só esconde o objetivo: o texto continua em cache e aparece no mapa. Limpa no fim."""
        if self.timer:
            self.timer.cancel()
        self.objective = data
        self.timer = threading.Timer(seconds, self.clear_objective)
        self.timer.daemon = True
        self.timer.start()

    def clear_objective(self, timeout=5.0):
        """Limpa o texto em cache, se ainda é o nosso."""
        try:
            with self.calls.lock:
                f, p = self.calls.frame(), self.engine.p
                mgr = f.slot()
                f.call(MANAGER, to=mgr)
                if not self.calls.run(f, timeout):
                    return
                at = p.q(mgr)
                if not self.objective or not at or p.g.read(at + O_OBJECTIVE, MAX_BYTES + 1).split(b"\0")[0] != self.objective:
                    return
                f = self.calls.frame()
                f.call(CLEAR_OBJECTIVE, at)
                self.calls.run(f, timeout)
                self.objective = b""
        except (OSError, BlockingIOError, struct.error):
            pass  # jogo fechando ou fila cheia: o texto fica até o próximo aviso

    def cancel(self, style, ident, timeout=5.0):
        """Retira um item do feed pelo id devolvido na publicação."""
        with self.calls.lock:
            f = self.calls.frame()
            mgr = f.slot()
            f.call(FEED, to=mgr)
            f.call(STOP_IF_NULL, Ref(mgr))
            f.call(CANCEL, Ref(mgr), STYLES[style][0], ident)
            return self.calls.run(f, timeout)

    def run(self, func, args, timeout):
        """Retorno u64 da chamada, ou None sem resposta."""
        p = self.engine.p
        t = self.engine.post(p.ped(), 1, func, bytes(16) + args, 0, 2 + len(args) // 8)
        if t is None:
            raise BlockingIOError  # fila do jogo cheia
        return p.q(t[0] + 0x70) if self.engine.wait(t, timeout) else None

    def feed(self, style: str, texts: dict, seconds: float, timeout=5.0, raw=False, icon=None, color=None, amount=None):
        """Publica um item do feed; o id fica em last_id. True aceito, False recusado, None sem resposta."""
        kind, size, ctor, fields, ints = STYLES[style]
        with self.lock:
            p = self.engine.p
            self.install_feed()
            self.frame = (self.frame + 1) % FEED_FRAMES
            at = self.feed_at + FEED_AT + FEED_FRAME * self.frame
            entries = [(E_SECONDS, 0, struct.unpack("<I", struct.pack("<f", seconds))[0])]
            entries += [(o, 0, v) for o, v in ints]
            if style == "toast":
                entries.append((E_SOUND, 2, TOAST_SOUND))
                if not texts.get("title"):
                    entries.append((E_STYLE, 0, TOAST_TEXT_ONLY))
                if icon:
                    entries.append((T_ICON, 2, mm3(icon)))
            if amount is not None:
                entries += [(0x80, 0, amount & 0xFFFFFFFF), (0x84, 0, 1)]
            data = b""
            for field, offset in fields.items():
                value = texts.get(field) or ""
                if raw:
                    value = value.encode("utf-8")[:MAX_RAW].decode("utf-8", "ignore").encode("utf-8")
                else:
                    value = clip(value, style in ("help", "panel") and field == "text")
                    if color and field == "text" and value:
                        value = f'<font color="{color}">'.encode() + value + b"</font>"
                if value:
                    entries.append((offset, 1, at + FEED_TEXT_AT + len(data)))
                    data += value + b"\0"
            p.write(at + FEED_TEXT_AT, data)
            p.write(at, struct.pack("<QQII", size, p.g.base + ctor, kind, len(entries))
                    + b"".join(struct.pack("<IIQ", *e) for e in entries))
            r = self.run(self.feed_at, struct.pack("<Q", at), timeout)
            self.last_id = r or 0
            return None if r is None else r != 0

    def install_feed(self):
        if self.feed_at is None:
            p = self.engine.p
            block = p.alloc(FEED_AT + FEED_FRAME * FEED_FRAMES)
            p.write(block, feed_code(p.g.base))
            p.write(block + 0x200, simple_code(p.g.base, SPINNER_ON))
            p.write(block + 0x300, simple_code(p.g.base, SPINNER_OFF))
            self.feed_at = block

    def spinner(self, text, timeout=5.0):
        """Indicador de espera com texto (até 127 bytes); texto vazio desliga. True feito, None sem resposta."""
        with self.lock:
            self.install_feed()
            at = 0
            if text:
                self.frame = (self.frame + 1) % FEED_FRAMES
                at = self.feed_at + FEED_AT + FEED_FRAME * self.frame
                self.engine.p.write(at, clip(text)[:SPINNER_BYTES].decode("utf-8", "ignore").encode("utf-8") + b"\0")
            r = self.run(self.feed_at + (0x200 if text else 0x300), struct.pack("<Q", at), timeout)
            self.spinning = bool(text)
            return None if r is None else True
