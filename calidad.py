"""12.77: control de calidad del material antes de entregarlo. Lógica pura.

  · Cada pregunta de cálculo se resuelve de nuevo con aritmética exacta (fracciones, sin IA): si la clave marca otra
    opción, se corrige; si ninguna opción es correcta, se avisa.
  · Las demás las resuelve una segunda IA por su cuenta (sin ver la clave); si no coinciden, decide un juez.
  · Preguntas repetidas, opciones repetidas, todas las respuestas en la misma letra (se reparten), espacios dobles,
    «¿» sin «?» y palabras repetidas («el el»).
"""
import ast
import difflib
import operator
import random
import re
import unicodedata
from fractions import Fraction

LETTERS = "abcd"
_ASKS = re.compile(r"\b(?:cuanto es|cuanto da|cuanto vale|el resultado de|resultado de|calcula|resuelve|efectua|simplifica|halla|"
                   r"encuentra el valor|el valor de x|valor de x|es igual a|equivale a|cual es el resultado|da como resultado)\b")
_TRICKY = re.compile(r"\b(?:mayor|menor|no es|incorrect|falsa|excepto|aproximad|redonde|cual de las siguientes expresiones|"
                     r"cual expresion|cual operacion|planteamiento|representa|porcentaje de error|estima)\b")


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# ============================================================================ ARITMÉTICA EXACTA
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _ev(node):
    if isinstance(node, ast.Expression):
        return _ev(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return Fraction(str(node.value))
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _ev(node.left), _ev(node.right)
        if isinstance(node.op, ast.Div) and b == 0:
            raise ZeroDivisionError
        return _OPS[type(node.op)](a, b)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
        a, b = _ev(node.left), _ev(node.right)
        if b.denominator != 1 or abs(b) > 12:
            raise ValueError("potencia rara")
        return a ** int(b)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _ev(node.operand)
        return -v if isinstance(node.op, ast.USub) else v
    raise ValueError("no es una cuenta")


def evaluate(expr):
    """Fracción exacta de una cuenta («3/4 + 1/2», «2^3 − 5», «(12 ÷ 4) × 3»), o None."""
    e = str(expr or "").strip()
    e = e.replace("×", "*").replace("·", "*").replace("÷", "/").replace("−", "-").replace("–", "-").replace("^", "**")
    e = re.sub(r"(?<=\d),(?=\d{1,2}\b)", ".", e)                    # 1,5 → 1.5
    e = re.sub(r"(?<=\d)\s*[xX]\s*(?=[\d(])", "*", e)               # 3 x 4 → 3*4 (la x como «por»)
    e = re.sub(r"(\d)\s*\(", r"\1*(", e)
    if not re.fullmatch(r"[\d\s.+\-*/()]+", e) or not re.search(r"\d\s*[-+*/]\s*[\d(]|\)\s*[-+*/]", e):
        return None
    try:
        return _ev(ast.parse(e, mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError, TypeError, OverflowError, RecursionError):
        return None


def _linear(stmt):
    """«2x + 3 = 11» → x exacto (una sola incógnita, primer grado), o None."""
    s = str(stmt).replace("−", "-").replace("×", "*").replace("·", "*")
    m = re.search(r"([\dx\s+\-*/().]+)=([\dx\s+\-*/().]+)", s)
    if not m or "x" not in m.group(0) or m.group(0).count("x") > 4:
        return None
    left, right = m.group(1), m.group(2)

    def f(val):
        def sub(side):
            side = re.sub(r"(\d)\s*x", r"\1*(X)", side)
            side = side.replace("x", "(X)").replace("X", f"({val})")
            return evaluate("(" + side + ")+0") if re.search(r"\d", side) else None
        a, b = sub(left), sub(right)
        return None if a is None or b is None else a - b
    f0, f1 = f(Fraction(0)), f(Fraction(1))
    if f0 is None or f1 is None or f1 == f0:
        return None
    x = -f0 / (f1 - f0)
    f2 = f(Fraction(2))
    if f2 is None or f2 != f0 + 2 * (f1 - f0):              # no es de primer grado
        return None
    return x


def exact_of(enunciado):
    """El valor exacto que pide la pregunta, o None si no es una cuenta clara (o es «¿cuál es mayor…?»)."""
    t = norm(enunciado)
    if _TRICKY.search(t) or not (_ASKS.search(t) or re.search(r"=\s*\?|=\s*_{2,}", t)):
        return None
    if "=" in t and "x" in t:
        return _linear(t)
    spans = [s.strip() for s in re.findall(r"[\d(][\d\s.,+\-−*/×÷:^()]*[\d)]", str(enunciado)) if re.search(r"[-+*/×÷^−]", s)]
    spans = [s for s in spans if evaluate(s) is not None]
    if len(spans) != 1:
        return None
    return evaluate(spans[0])


def value_of(option):
    """El número de una opción («3/4», «1,25», «x = 4», «-2», «1 1/4», «25 %»), o None."""
    o = norm(option).replace("−", "-").strip()
    o = re.sub(r"^(?:x|y|n|el resultado es|resultado|r)\s*[=:]\s*", "", o)
    o = re.sub(r"\s*(?:unidades|cm|m|kg|g|l|ml|%|grados|°)$", "", o).strip()
    m = re.fullmatch(r"(-?\d+)\s+(\d+)/(\d+)", o)
    if m:
        whole, n, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return Fraction(whole) + (Fraction(n, d) if whole >= 0 else -Fraction(n, d)) if d else None
    m = re.fullmatch(r"-?\d+(?:[.,]\d+)?(?:\s*/\s*-?\d+(?:[.,]\d+)?)?", o)
    if not m:
        return None
    try:
        if "/" in o:
            a, b = o.split("/")
            b = Fraction(b.strip().replace(",", "."))
            return Fraction(a.strip().replace(",", ".")) / b if b else None
        return Fraction(o.replace(",", "."))
    except (ValueError, ZeroDivisionError):
        return None


def fmt(v):
    if v.denominator == 1:
        return str(v.numerator)
    return f"{v.numerator}/{v.denominator}"


def check_exact(q):
    """("ok"|"fix"|"none", letra correcta, valor) o None si la pregunta no se puede comprobar con cuentas."""
    v = exact_of(q.get("enunciado", ""))
    if v is None:
        return None
    vals = [value_of(o) for o in q.get("opciones", [])]
    if sum(x is not None for x in vals) < 3:
        return None
    hits = [i for i, x in enumerate(vals) if x is not None and x == v]
    if len(hits) == 1:
        letter = LETTERS[hits[0]]
        return ("ok" if letter == q.get("respuesta") else "fix", letter, v)
    if not hits:
        return ("none", "", v)
    return None                                               # dos opciones iguales: lo avisa otra revisión


# ============================================================================ LO QUE SE VE A SIMPLE VISTA
def tidy(text):
    t = re.sub(r"[ \t]{2,}", " ", str(text or "")).strip()
    t = re.sub(r"\b(\w{2,})\s+\1\b", r"\1", t, flags=re.I)          # «el el» → «el»
    if "¿" in t and "?" not in t:
        t += "?"
    if "?" in t and "¿" not in t and re.match(r"^(?:que|cual|cuanto|cuantos|cuantas|como|donde|cuando|quien|por que)\b", norm(t)):
        t = "¿" + t[0].upper() + t[1:]
    return t


def duplicates(qs):
    """Índices de preguntas casi iguales a una anterior."""
    seen, out = [], []
    for i, q in enumerate(qs):
        n = norm(q.get("enunciado", ""))
        if any(difflib.SequenceMatcher(None, n, s).ratio() > 0.92 for s in seen):
            out.append(i)
        seen.append(n)
    return out


def balance(qs, seed=0):
    """Si casi todas las respuestas caen en la misma letra, reordena las opciones (la clave sigue bien). → cuántas movió."""
    if len(qs) < 5:
        return 0
    counts = {c: sum(1 for q in qs if q.get("respuesta") == c) for c in LETTERS}
    if max(counts.values()) <= max(2, len(qs) * 0.5):
        return 0
    rnd = random.Random(seed or len(qs))
    targets = (list(LETTERS) * (len(qs) // 4 + 1))[:len(qs)]
    rnd.shuffle(targets)
    moved = 0
    for q, tgt in zip(qs, targets):
        cur = LETTERS.index(q["respuesta"])
        if cur == LETTERS.index(tgt) or re.search(r"todas las anteriores|ninguna de las anteriores|ambas|a y b", norm(" ".join(q["opciones"]))):
            continue
        ti = LETTERS.index(tgt)
        q["opciones"][cur], q["opciones"][ti] = q["opciones"][ti], q["opciones"][cur]
        q["respuesta"] = tgt
        moved += 1
    return moved


# ============================================================================ LA SEGUNDA OPINIÓN
def solver_prompt(qs):
    lines = []
    for i, q in enumerate(qs, 1):
        opts = " | ".join(f"{LETTERS[j]}) {o}" for j, o in enumerate(q["opciones"]))
        lines.append(f"{i}. {q.get('contexto', '')[:600]} {q['enunciado']}\n   {opts}")
    return ("Resuelve con cuidado estas preguntas de selección múltiple (eres un docente experto; haz las cuentas paso a paso "
            "por dentro). Responde SOLO JSON: {\"respuestas\": [{\"n\": 1, \"letra\": \"a\"|\"b\"|\"c\"|\"d\", \"seguro\": true|false}]}.\n\n"
            + "\n".join(lines))


def parse_solver(d, n):
    out = {}
    for r in (d.get("respuestas") if isinstance(d, dict) else None) or []:
        try:
            i = int(r.get("n")) - 1
        except (TypeError, ValueError, AttributeError):
            continue
        letter = norm(r.get("letra"))[:1]
        if 0 <= i < n and letter in LETTERS and letter:
            out[i] = (letter, bool(r.get("seguro", True)))
    return out


def judge_prompt(q, a, b):
    opts = "\n".join(f"{LETTERS[j]}) {o}" for j, o in enumerate(q["opciones"]))
    return (f"Dos docentes no se ponen de acuerdo en la respuesta de esta pregunta. Uno dice «{a}», el otro «{b}». Resuélvela con "
            f"cuidado y di cuál es la correcta.\n\n{q.get('contexto', '')[:1200]}\n{q['enunciado']}\n{opts}\n\n"
            "Responde SOLO JSON: {\"letra\": \"a\"|\"b\"|\"c\"|\"d\", \"por_que\": \"una frase\", \"segura\": true|false}.")


__all__ = ["LETTERS", "evaluate", "exact_of", "value_of", "fmt", "check_exact", "tidy", "duplicates", "balance", "solver_prompt",
           "parse_solver", "judge_prompt", "norm"]
