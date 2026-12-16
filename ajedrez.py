"""12.101 (lógica pura): ajedrez por voz con Jarvis. Motor propio, sin librerías externas.

- Reglas completas: enroques, captura al paso, coronación, jaque, mate, ahogado, tablas por material, por repetición y
  por la regla de las 50 jugadas.
- Jarvis juega con tres niveles (principiante, intermedio, difícil): búsqueda alfa-beta con capturas al final.
- Entiende jugadas dichas en español («caballo a f3», «peón come en d5», «e4», «de e2 a e4», «enroque corto»,
  «corona en dama») y las dice igual.
- Al final explica dónde se equivocó: las jugadas en que perdió más ventaja y qué era mejor.
"""
import random
import re
import time

FILES = "abcdefgh"
VAL = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 0}
NAME = {"p": "peón", "n": "caballo", "b": "alfil", "r": "torre", "q": "dama", "k": "rey"}
MATE = 100000
START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

# Tablas de posición (desde las blancas, fila 8 primero); premian el centro y el desarrollo.
_PST = {
    "p": [0, 0, 0, 0, 0, 0, 0, 0, 50, 50, 50, 50, 50, 50, 50, 50, 10, 10, 20, 30, 30, 20, 10, 10, 5, 5, 10, 25, 25, 10, 5, 5,
          0, 0, 0, 20, 20, 0, 0, 0, 5, -5, -10, 0, 0, -10, -5, 5, 5, 10, 10, -20, -20, 10, 10, 5, 0, 0, 0, 0, 0, 0, 0, 0],
    "n": [-50, -40, -30, -30, -30, -30, -40, -50, -40, -20, 0, 0, 0, 0, -20, -40, -30, 0, 10, 15, 15, 10, 0, -30, -30, 5, 15, 20, 20, 15, 5, -30,
          -30, 0, 15, 20, 20, 15, 0, -30, -30, 5, 10, 15, 15, 10, 5, -30, -40, -20, 0, 5, 5, 0, -20, -40, -50, -40, -30, -30, -30, -30, -40, -50],
    "b": [-20, -10, -10, -10, -10, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 10, 10, 5, 0, -10, -10, 5, 5, 10, 10, 5, 5, -10,
          -10, 0, 10, 10, 10, 10, 0, -10, -10, 10, 10, 10, 10, 10, 10, -10, -10, 5, 0, 0, 0, 0, 5, -10, -20, -10, -10, -10, -10, -10, -10, -20],
    "r": [0, 0, 0, 0, 0, 0, 0, 0, 5, 10, 10, 10, 10, 10, 10, 5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5,
          -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, 0, 0, 0, 5, 5, 0, 0, 0],
    "q": [-20, -10, -10, -5, -5, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 5, 5, 5, 0, -10, -5, 0, 5, 5, 5, 5, 0, -5,
          0, 0, 5, 5, 5, 5, 0, -5, -10, 5, 5, 5, 5, 5, 0, -10, -10, 0, 5, 0, 0, 0, 0, -10, -20, -10, -10, -5, -5, -10, -10, -20],
    "k": [-30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30,
          -30, -40, -40, -50, -50, -40, -40, -30, -20, -30, -30, -40, -40, -30, -30, -20, -10, -20, -20, -20, -20, -20, -20, -10,
          20, 20, 0, 0, 0, 0, 20, 20, 20, 30, 10, 0, 0, 10, 30, 20],
}
_N_OFF = (17, 15, 10, 6, -6, -10, -15, -17)
_K_OFF = (1, -1, 8, -8, 9, 7, -7, -9)
_DIAG = (9, 7, -7, -9)
_ORTH = (1, -1, 8, -8)


def sq(name):
    return FILES.index(name[0]) + 8 * (int(name[1]) - 1)


def sq_name(i):
    return FILES[i % 8] + str(i // 8 + 1)


def _step_ok(a, b):
    """El paso de a a b no da la vuelta por el borde del tablero."""
    return 0 <= b < 64 and abs(a % 8 - b % 8) <= 2


def _pst(p, i):
    t = p.lower()
    return _PST[t][(7 - i // 8) * 8 + i % 8] if p.isupper() else _PST[t][(i // 8) * 8 + i % 8]


class Position:
    def __init__(self, fen=START):
        parts = fen.split()
        rows = parts[0].split("/")
        self.b = ["."] * 64
        for r, row in enumerate(rows):
            f = 0
            for ch in row:
                if ch.isdigit():
                    f += int(ch)
                else:
                    self.b[(7 - r) * 8 + f] = ch
                    f += 1
        self.turn = parts[1]
        self.castle = "" if parts[2] == "-" else parts[2]
        self.ep = -1 if parts[3] == "-" else sq(parts[3])
        self.half = int(parts[4]) if len(parts) > 4 else 0
        self.full = int(parts[5]) if len(parts) > 5 else 1
        self.stack = []
        self.seen = {}
        self.moves = []
        self._count()

    # ── representación
    def key(self):
        return "".join(self.b) + self.turn + self.castle + str(self.ep)

    def _count(self):
        k = self.key()
        self.seen[k] = self.seen.get(k, 0) + 1

    def fen(self):
        rows = []
        for r in range(7, -1, -1):
            row, e = "", 0
            for f in range(8):
                p = self.b[r * 8 + f]
                if p == ".":
                    e += 1
                else:
                    row += (str(e) if e else "") + p
                    e = 0
            rows.append(row + (str(e) if e else ""))
        return f"{'/'.join(rows)} {self.turn} {self.castle or '-'} {sq_name(self.ep) if self.ep >= 0 else '-'} {self.half} {self.full}"

    def own(self, p, color):
        return p != "." and (p.isupper() == (color == "w"))

    # ── ataques y jugadas
    def attacked(self, i, by):
        b = self.b
        pawn = "P" if by == "w" else "p"
        for d in ((-7, -9) if by == "w" else (7, 9)):
            j = i + d
            if _step_ok(i, j) and abs(i % 8 - j % 8) == 1 and b[j] == pawn:
                return True
        kn, kg = ("N", "K") if by == "w" else ("n", "k")
        for d in _N_OFF:
            j = i + d
            if _step_ok(i, j) and b[j] == kn:
                return True
        for d in _K_OFF:
            j = i + d
            if 0 <= j < 64 and abs(i % 8 - j % 8) <= 1 and b[j] == kg:
                return True
        for dirs, pieces in ((_DIAG, "BQ"), (_ORTH, "RQ")):
            pcs = pieces if by == "w" else pieces.lower()
            for d in dirs:
                j = i
                while True:
                    n = j + d
                    if not (0 <= n < 64) or abs(n % 8 - j % 8) > 1:
                        break
                    j = n
                    if b[j] != ".":
                        if b[j] in pcs:
                            return True
                        break
        return False

    def king(self, color):
        return self.b.index("K" if color == "w" else "k")

    def in_check(self, color=None):
        color = color or self.turn
        return self.attacked(self.king(color), "b" if color == "w" else "w")

    def pseudo(self, captures_only=False):
        b, c, out = self.b, self.turn, []
        opp = "b" if c == "w" else "w"
        for i, p in enumerate(b):
            if not self.own(p, c):
                continue
            t = p.lower()
            if t == "p":
                fwd = 8 if c == "w" else -8
                last = 7 if c == "w" else 0
                start = 1 if c == "w" else 6
                j = i + fwd
                if not captures_only and 0 <= j < 64 and b[j] == ".":
                    if j // 8 == last:
                        out += [(i, j, x) for x in "qrbn"]
                    else:
                        out.append((i, j, ""))
                        if i // 8 == start and b[j + fwd] == ".":
                            out.append((i, j + fwd, ""))
                for d in ((7, 9) if c == "w" else (-7, -9)):
                    j = i + d
                    if 0 <= j < 64 and abs(i % 8 - j % 8) == 1 and (self.own(b[j], opp) or j == self.ep):
                        if j // 8 == last:
                            out += [(i, j, x) for x in "qrbn"]
                        else:
                            out.append((i, j, ""))
            elif t in "nk":
                for d in (_N_OFF if t == "n" else _K_OFF):
                    j = i + d
                    if 0 <= j < 64 and abs(i % 8 - j % 8) <= (2 if t == "n" else 1) and not self.own(b[j], c):
                        if not captures_only or b[j] != ".":
                            out.append((i, j, ""))
                if t == "k" and not captures_only:
                    out += self._castles(i, c)
            else:
                dirs = _DIAG if t == "b" else _ORTH if t == "r" else _DIAG + _ORTH
                for d in dirs:
                    j = i
                    while True:
                        n = j + d
                        if not (0 <= n < 64) or abs(n % 8 - j % 8) > 1:
                            break
                        j = n
                        if b[j] == ".":
                            if not captures_only:
                                out.append((i, j, ""))
                            continue
                        if not self.own(b[j], c):
                            out.append((i, j, ""))
                        break
        return out

    def _castles(self, i, c):
        out, b = [], self.b
        opp = "b" if c == "w" else "w"
        home = 4 if c == "w" else 60
        if i != home or self.attacked(i, opp):
            return out
        k, q = ("K", "Q") if c == "w" else ("k", "q")
        if k in self.castle and b[i + 1] == b[i + 2] == "." and not self.attacked(i + 1, opp) and not self.attacked(i + 2, opp):
            out.append((i, i + 2, ""))
        if q in self.castle and b[i - 1] == b[i - 2] == b[i - 3] == "." and not self.attacked(i - 1, opp) and not self.attacked(i - 2, opp):
            out.append((i, i - 2, ""))
        return out

    def legal(self, captures_only=False):
        out = []
        c = self.turn
        for m in self.pseudo(captures_only):
            self.push(m, record=False)
            if not self.in_check(c):
                out.append(m)
            self.pop(record=False)
        return out

    # ── hacer y deshacer
    def push(self, m, record=True):
        a, z, promo = m
        b = self.b
        p, cap = b[a], b[z]
        self.stack.append((a, z, promo, p, cap, self.castle, self.ep, self.half, self.full))
        b[z], b[a] = p, "."
        t = p.lower()
        if t == "p" and z == self.ep:                                   # captura al paso
            cap_i = z - 8 if p == "P" else z + 8
            self.stack[-1] = self.stack[-1][:4] + ((b[cap_i], cap_i),) + self.stack[-1][5:]
            b[cap_i] = "."
        if promo:
            b[z] = promo.upper() if p.isupper() else promo
        if t == "k" and abs(z - a) == 2:                               # enroque: mueve la torre
            if z > a:
                b[a + 1], b[a + 3] = b[a + 3], "."
            else:
                b[a - 1], b[a - 4] = b[a - 4], "."
        for s, rights in ((0, "Q"), (7, "K"), (56, "q"), (63, "k"), (4, "KQ"), (60, "kq")):
            if a == s or z == s:
                self.castle = "".join(ch for ch in self.castle if ch not in rights)
        self.ep = (a + z) // 2 if t == "p" and abs(z - a) == 16 else -1
        self.half = 0 if t == "p" or cap != "." else self.half + 1
        if self.turn == "b":
            self.full += 1
        self.turn = "b" if self.turn == "w" else "w"
        if record:
            self.moves.append(m)
            self._count()

    def pop(self, record=True):
        if record:
            k = self.key()
            self.seen[k] -= 1
            if not self.seen[k]:
                del self.seen[k]
            self.moves.pop()
        a, z, promo, p, cap, self.castle, self.ep, self.half, self.full = self.stack.pop()
        b = self.b
        self.turn = "b" if self.turn == "w" else "w"
        b[a] = p
        if isinstance(cap, tuple):                                     # al paso
            b[z] = "."
            b[cap[1]] = cap[0]
        else:
            b[z] = cap
        if p.lower() == "k" and abs(z - a) == 2:
            if z > a:
                b[a + 3], b[a + 1] = b[a + 1], "."
            else:
                b[a - 4], b[a - 1] = b[a - 1], "."

    # ── final de la partida
    def insufficient(self):
        pcs = [p.lower() for p in self.b if p not in ".kK"]
        return not pcs or pcs in (["n"], ["b"])

    def result(self):
        """'' si sigue; si no: 'mate', 'ahogado', 'material', 'repeticion', '50'."""
        if not self.legal():
            return "mate" if self.in_check() else "ahogado"
        if self.insufficient():
            return "material"
        if self.seen.get(self.key(), 0) >= 3:
            return "repeticion"
        if self.half >= 100:
            return "50"
        return ""

    # ── evaluación
    def evaluate(self):
        s = 0
        for i, p in enumerate(self.b):
            if p == ".":
                continue
            v = VAL[p.lower()] + _pst(p, i)
            s += v if p.isupper() else -v
        return s if self.turn == "w" else -s


# ════════════════════════════════════════════════════════════════ búsqueda
class _Timeout(Exception):
    pass


def _order(pos, moves):
    def score(m):
        cap = pos.b[m[1]]
        return (VAL[cap.lower()] * 10 - VAL[pos.b[m[0]].lower()] if cap != "." else 0) + (800 if m[2] == "q" else 0)
    return sorted(moves, key=score, reverse=True)


def _quiesce(pos, alpha, beta, depth, ctx):
    ctx["nodes"] += 1
    stand = pos.evaluate()
    if stand >= beta:
        return beta
    alpha = max(alpha, stand)
    if depth <= 0:
        return alpha
    for m in _order(pos, pos.legal(captures_only=True)):
        pos.push(m, record=False)
        s = -_quiesce(pos, -beta, -alpha, depth - 1, ctx)
        pos.pop(record=False)
        if s >= beta:
            return beta
        alpha = max(alpha, s)
    return alpha


def _negamax(pos, depth, alpha, beta, ply, ctx):
    ctx["nodes"] += 1
    if ctx["nodes"] & 255 == 0 and time.time() > ctx["deadline"]:
        raise _Timeout
    moves = pos.legal()
    if not moves:
        return -MATE + ply if pos.in_check() else 0
    if depth <= 0:
        return _quiesce(pos, alpha, beta, ctx["qdepth"], ctx)
    best = -MATE * 2
    for m in _order(pos, moves):
        pos.push(m, record=False)
        s = -_negamax(pos, depth - 1, -beta, -alpha, ply + 1, ctx)
        pos.pop(record=False)
        if s > best:
            best = s
        alpha = max(alpha, s)
        if alpha >= beta:
            break
    return best


def search(pos, depth, deadline=None, qdepth=4):
    """→ [(puntaje, jugada)] de todas las jugadas, de la mejor a la peor (desde el que mueve)."""
    ctx = {"nodes": 0, "deadline": deadline or time.time() + 3600, "qdepth": qdepth}
    out = []
    for m in _order(pos, pos.legal()):
        pos.push(m, record=False)
        try:
            s = -_negamax(pos, depth - 1, -MATE * 2, MATE * 2, 1, ctx)
        finally:
            pos.pop(record=False)
        out.append((s, m))
    out.sort(key=lambda x: -x[0])
    return out


LEVELS = {"principiante": (1, 0.0, 180), "intermedio": (2, 1.5, 0), "dificil": (4, 4.0, 0)}


def best_move(pos, level="intermedio", rng=None):
    """La jugada de Jarvis. El principiante a veces escoge una jugada algo peor, a propósito."""
    rng = rng or random.Random()
    depth, secs, slack = LEVELS.get(level, LEVELS["intermedio"])
    if depth == 1:
        scored = search(pos, 1, qdepth=2)
        ok = [m for s, m in scored if s >= scored[0][0] - slack]
        return rng.choice(ok)
    deadline = time.time() + secs
    best = search(pos, 1, qdepth=2)
    for d in range(2, depth + 1):
        try:
            best = search(pos, d, deadline=deadline)
        except _Timeout:
            break
        if time.time() > deadline or abs(best[0][0]) > MATE // 2:
            break
    return best[0][1]


# ════════════════════════════════════════════════════════════════ en español
def say_move(pos, m):
    """La jugada (antes de hacerla) dicha en español: «caballo a f3», «peón come en d5, jaque»."""
    a, z, promo = m
    p = pos.b[a].lower()
    if p == "k" and abs(z - a) == 2:
        txt = "enroque corto" if z > a else "enroque largo"
    else:
        cap = pos.b[z] != "." or (p == "p" and z == pos.ep)
        same = [x for x in pos.legal() if x[1] == z and x[0] != a and pos.b[x[0]].lower() == p and p != "p"]
        origin = ""
        if same:
            origin = f" de {sq_name(a)}" if any(x[0] % 8 == a % 8 for x in same) else f" de la {FILES[a % 8]}"
        if p == "p" and cap:
            origin = f" de la {FILES[a % 8]}"
        txt = f"{NAME[p]}{origin} {'come en' if cap else 'a'} {sq_name(z)}"
        if promo:
            txt += f" y corona {NAME[promo]}"
    pos.push(m, record=False)
    try:
        if not pos.legal():
            txt += ", jaque mate" if pos.in_check() else ", ahogado"
        elif pos.in_check():
            txt += ", jaque"
    finally:
        pos.pop(record=False)
    return txt


_LET = {"a": "a", "be": "b", "b": "b", "ce": "c", "c": "c", "de": "d", "d": "d", "e": "e", "efe": "f", "f": "f", "ge": "g", "g": "g",
        "hache": "h", "ache": "h", "h": "h"}
_NUM = {"uno": "1", "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7", "ocho": "8"}
_PIECE = {"peon": "p", "caballo": "n", "alfil": "b", "torre": "r", "dama": "q", "reina": "q", "rey": "k"}
_SQ = re.compile(r"\b(a|be|b|ce|c|de|d|e|efe|f|ge|g|hache|ache|h)\s*([1-8]|uno|dos|tres|cuatro|cinco|seis|siete|ocho)\b")


def squares_in(t):
    """Texto normalizado → (texto con las casillas en forma «e4», [casillas])."""
    found = []

    def rep(m):
        s = _LET[m.group(1)] + _NUM.get(m.group(2), m.group(2))
        found.append(s)
        return f" {s} "
    t2 = _SQ.sub(rep, t)
    return re.sub(r"\s+", " ", t2).strip(), found


def parse_move(t, pos):
    """Frase normalizada (sin tildes, minúsculas) → (jugada, '') o (None, explicación)."""
    t = " " + t + " "
    legal = pos.legal()
    if re.search(r"\benroque (?:corto|del lado del rey)\b|\benroco corto\b|\bo o\b(?! o)", t):
        ms = [m for m in legal if pos.b[m[0]].lower() == "k" and m[1] - m[0] == 2]
        return (ms[0], "") if ms else (None, "Ahora no puede enrocar corto.")
    if re.search(r"\benroque (?:largo|del lado de la dama)\b|\benroco largo\b|\bo o o\b", t):
        ms = [m for m in legal if pos.b[m[0]].lower() == "k" and m[0] - m[1] == 2]
        return (ms[0], "") if ms else (None, "Ahora no puede enrocar largo.")
    t2, sqs = squares_in(t)
    promo = ""
    mp = re.search(r"\bcorona\w*\s+(?:en\s+|a\s+|con\s+)?(?:una\s+)?(dama|reina|torre|alfil|caballo)\b", t2)
    if mp:
        promo = _PIECE[mp.group(1)]
        t2 = t2[:mp.start()] + t2[mp.end():]
    piece = None
    for w, p in _PIECE.items():
        if re.search(rf"\b{w}\b", t2):
            piece = p
            break
    if not sqs:
        return None, "No entendí la casilla. Diga, por ejemplo, «caballo a efe tres» o «e cuatro»."
    if len(sqs) >= 2:
        a, z = sq(sqs[-2]), sq(sqs[-1])
        cand = [m for m in legal if m[0] == a and m[1] == z]
    else:
        z = sq(sqs[0])
        cand = [m for m in legal if m[1] == z and pos.b[m[0]].lower() == (piece or "p")]
        if piece is None and not cand:                                 # «f3» sin pieza: si solo una pieza puede ir
            cand = [m for m in legal if m[1] == z]
        mf = re.search(r"\bde (?:la )?([a-h])\b", t2)
        if mf and len({m[0] for m in cand}) > 1:
            cand = [m for m in cand if FILES[m[0] % 8] == mf.group(1)]
    if promo:
        cand = [m for m in cand if m[2] == promo]
    elif any(m[2] for m in cand):
        cand = [m for m in cand if m[2] == "q"]                         # sin decirlo, corona dama
    origins = sorted({m[0] for m in cand})
    if not cand:
        who = NAME[piece] if piece else "ninguna pieza"
        return None, f"Esa jugada no se puede: {who} no puede ir a {sqs[-1]}."
    if len(origins) > 1:
        return None, ("Hay dos que pueden ir: " + " o ".join(f"el de {sq_name(o)}" for o in origins)
                      + f". Diga, por ejemplo, «{NAME[pos.b[origins[0]].lower()]} de {sq_name(origins[0])} a {sqs[-1]}».")
    return cand[0], ""


def parse_uci(text, pos):
    m = re.fullmatch(r"([a-h][1-8])([a-h][1-8])([qrbn]?)", str(text or "").strip().lower())
    if not m:
        return None
    mv = (sq(m.group(1)), sq(m.group(2)), m.group(3))
    legal = pos.legal()
    if mv in legal:
        return mv
    if not mv[2] and (mv[0], mv[1], "q") in legal:
        return (mv[0], mv[1], "q")
    return None


def uci(m):
    return sq_name(m[0]) + sq_name(m[1]) + m[2]


RESULT_TXT = {"ahogado": "Tablas por ahogado.", "material": "Tablas: no queda material para dar mate.",
              "repeticion": "Tablas por repetición.", "50": "Tablas por la regla de las 50 jugadas."}


def material_balance(pos, color):
    s = sum((VAL[p.lower()] if p.isupper() else -VAL[p.lower()]) for p in pos.b if p != ".")
    return s if color == "w" else -s


def analyze(moves, user_color, fen=START, deadline_s=45.0, min_loss=150, top=3):
    """Revisa las jugadas del usuario: → [{"n", "jugo", "mejor", "perdio"}] con sus errores más grandes."""
    pos = Position(fen)
    out = []
    end = time.time() + deadline_s
    for m in moves:
        if pos.turn == user_color and time.time() < end:
            scored = search(pos, 2, qdepth=3)
            best_s, best_m = scored[0]
            played = next((s for s, mm in scored if mm == m), best_s)
            loss = best_s - played
            if loss >= min_loss and best_m != m:
                out.append({"n": pos.full, "jugo": say_move(pos, m), "mejor": say_move(pos, best_m), "perdio": loss})
        pos.push(m)
    out.sort(key=lambda x: -x["perdio"])
    return out[:top]


def loss_words(cp):
    if cp >= MATE // 2:
        return "le dejaba mate"
    if cp >= 800:
        return "perdió la dama o algo parecido"
    if cp >= 400:
        return "perdió una torre o algo parecido"
    if cp >= 250:
        return "perdió una pieza"
    return "perdió ventaja"


def review_text(mistakes):
    if not mistakes:
        return "Jugó muy bien: no encontré errores grandes en sus jugadas."
    parts = [f"En la jugada {x['n']} jugó {x['jugo']} y {loss_words(x['perdio'])}; era mejor {x['mejor']}." for x in mistakes]
    return "Estos fueron sus errores más grandes. " + " ".join(parts)


CH_START = re.compile(r"\b(?:juguemos|jugar|juega conmigo|echemos|una partida de|nueva partida de|empecemos)\s+(?:una partida de\s+)?(?:al\s+)?ajedrez\b|"
                      r"\bnueva partida\b|\bajedrez\b.*\b(?:nivel|con (?:blancas|negras))\b")
CH_END = re.compile(r"\b(?:me rindo|abandono la partida|cierra el ajedrez|terminemos la partida|ya no juego)\b")
CH_REVIEW = re.compile(r"\bdonde me equivoque\b|\bque hice mal\b|\banaliza la partida\b|\brevisa la partida\b")
CH_BACK = re.compile(r"\bretrocede (?:la )?jugada\b|\bdevuelve (?:la )?jugada\b|\bme equivoque de jugada\b")
CH_HOW = re.compile(r"\bcomo voy\b|\bquien va ganando\b|\bcomo va la partida\b")
CH_LAST = re.compile(r"\bque jugaste\b|\bcual fue tu jugada\b|\brepite tu jugada\b")


def ch_level(t):
    if re.search(r"\bdificil\b|\bdura\b|\bexperto\b|\bavanzad", t):
        return "dificil"
    if re.search(r"\bprincipiante\b|\bfacil\b|\bsuave\b|\bnovato\b", t):
        return "principiante"
    return "intermedio"


def ch_color(t):
    return "b" if re.search(r"\bcon (?:las )?negras\b|\bjuego con negras\b|\byo negras\b", t) else "w"
