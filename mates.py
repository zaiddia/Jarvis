"""
Matemáticas offline para Jarvis (con SymPy).

resolver(texto) -> cadena para leer en voz alta, o None si no parece algo matemático.
Entiende tanto texto ya simbólico ("2x+3=7") como dictado ("dos equis mas tres igual siete").
No usa la IA: los resultados son exactos y al instante.
"""

import re
import unicodedata

import importlib.util

# 8.4: SymPy tarda en cargar (un tercio del arranque de Jarvis), así que se importa la primera vez que haces una cuenta.
SYMPY_OK = importlib.util.find_spec("sympy") is not None
_loaded = False


def _load():
    global _loaded, SYMPY_OK, sympy, symbols, Eq, solve, diff, integrate, factor, simplify, expand, sqrt, nsimplify, N
    global parse_expr, _TRANSFORM
    if _loaded:
        return SYMPY_OK
    _loaded = True
    try:
        import sympy
        from sympy import symbols, Eq, solve, diff, integrate, factor, simplify, expand, sqrt, nsimplify, N
        from sympy.parsing.sympy_parser import (parse_expr, standard_transformations,
                                                implicit_multiplication_application, convert_xor)
        _TRANSFORM = standard_transformations + (implicit_multiplication_application, convert_xor)
    except Exception:
        SYMPY_OK = False
    return SYMPY_OK


def preload():
    """Para cargar SymPy en segundo plano un rato después de arrancar."""
    _load()


# Palabras habladas -> símbolo (se aplican como texto completo, respetando límites de palabra)
WORDS = [
    (r"\bpor ciento\b", "%"), (r"\bal cuadrado\b", "^2"), (r"\bal cubo\b", "^3"),
    (r"\belevado a la\b", "^"), (r"\belevado a\b", "^"), (r"\braiz cuadrada de\b", "sqrt"),
    (r"\braiz de\b", "sqrt"), (r"\bmas\b", "+"), (r"\bmenos\b", "-"),
    (r"\bmultiplicado por\b", "*"), (r"\bpor\b", "*"), (r"\bdividido entre\b", "/"),
    (r"\bdividido por\b", "/"), (r"\bentre\b", "/"), (r"\bsobre\b", "/"),
    (r"\bigual a\b", "="), (r"\bigual\b", "="), (r"\bmayor que\b", ">"), (r"\bmenor que\b", "<"),
    (r"\babre parentesis\b", "("), (r"\bcierra parentesis\b", ")"),
    (r"\bequis\b", "x"), (r"\bye\b", "y"), (r"\bzeta\b", "z"), (r"\bpi\b", "pi"),
    (r"\bcoma\b", "."), (r"\bpunto\b", "."),
]
NUM_WORDS = {
    "cero": "0", "uno": "1", "una": "1", "un": "1", "dos": "2", "tres": "3", "cuatro": "4",
    "cinco": "5", "seis": "6", "siete": "7", "ocho": "8", "nueve": "9", "diez": "10",
    "once": "11", "doce": "12", "trece": "13", "catorce": "14", "quince": "15",
    "veinte": "20", "treinta": "30", "cuarenta": "40", "cincuenta": "50", "cien": "100",
    "mil": "1000", "medio": "0.5",
}

CMD_RE = r"(?:calcula(?:r)?|cuanto es|cuanto da|cuanto vale|resuelve|resolver|ecuacion|" \
         r"deriva(?:da)?|integra(?:l)?|factoriza(?:r)?|simplifica(?:r)?|desarrolla(?:r)?|" \
         r"expande(?:r)?|evalua(?:r)?|resultado de|a cuanto equivale)"
TRIGGER_RE = re.compile(rf"\b{CMD_RE}\b")


def _strip_accents(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


_MATH_BODY = re.compile(r"\d|[+\-*/^=()<>√π%]|\b[a-z]\b(?!\s+[a-z]{3,}\s+[a-z]{3,})|\b(?:" + "|".join(sorted(set(
    k for k in NUM_WORDS if len(k) > 3))) + r"|raiz|seno|coseno|tangente|logaritmo|log|ln|sen|cos|tan|pi|cuadrado|cubo|mas|menos|"
    r"dividido|multiplicado|elevado|fraccion|porcentaje|derivada|integral|ecuacion|limite|sqrt|exp)\b")


def has_math_body(rest):
    """¿Lo que queda tras «calcula / resuelve / evalúa…» parece una cuenta? (números, signos, x, palabras de mate)."""
    rest = re.sub(r"\b(?:mi|tu|su|una?|el|la|los|las|de|del|que|lo|esto|eso|esta|este)\b", " ", rest)
    return bool(_MATH_BODY.search(rest))


def looks_math(text):
    t = _strip_accents(text)
    if TRIGGER_RE.search(t):
        return has_math_body(TRIGGER_RE.sub(" ", t))      # «evalúa mi idea de negocio» no es una cuenta
    # «15% de 240», «2x+3=7», «3 por 4»
    if re.search(r"\d\s*(?:%|por ciento)\s+de\b", t):
        return True
    return False


_ESCALA = {"mil": 1e3, "millon": 1e6, "millones": 1e6, "billon": 1e12, "billones": 1e12}
_CANT = r"(\d+(?:[.,]\d+)?)\s+(mil(?:\s+millones)?|millon(?:es)?|billon(?:es)?)\b"


def cantidades(t):
    """12.154: «250 mil», «2,5 millones», «3 millones 200 mil», «1.500.000» → el número completo. → (texto, ¿había cantidades?)"""
    o = t
    t = re.sub(r"(?<![\d.,])[1-9]\d{0,2}(?:\.\d{3})+(?![\d.,]*\d)", lambda m: m.group(0).replace(".", "") if m.group(0).count(".") > 1 or m.group(0).endswith("0") else m.group(0), t)
    t = re.sub(r"\bun (millon|billon)\b", r"1 \1", t)

    def uno(m):
        k = 1.0
        for w in m.group(2).split():
            k *= _ESCALA[w]
        v = round(float(m.group(1).replace(",", ".")) * k, 4)
        return str(int(v)) if v == int(v) else str(v)
    # «3 millones 200 mil», «2 mil 500»: las partes seguidas de una misma cantidad se suman
    t = re.sub(rf"(?:{_CANT}\s+(?:y\s+)?)+(?:{_CANT}|\d{{1,3}}(?![\d.,%]|\s*(?:%|por\b|x\b)))",
               lambda m: _junta(m.group(0), uno), t)
    t = re.sub(_CANT, uno, t)
    t = re.sub(r"\b(\d+) (?:pesos|dolares|euros)\b", r"\1", re.sub(r"\bde pesos\b", " ", t))
    return t, t != o


def _junta(s, uno):
    n, partes = 0.0, re.findall(_CANT, s)
    esc = [_ESCALA[p[1].split()[0]] * (1e6 if len(p[1].split()) > 1 else 1) for p in partes]
    if any(b >= a for a, b in zip(esc, esc[1:])):                    # «3 mil 5 mil»: no es una sola cantidad
        return s
    for a, b in partes:
        n += float(uno(re.match(_CANT, f"{a} {b}")))
    cola = re.search(r"(\d{1,3})\s*$", re.sub(_CANT, " ", s))
    n += float(cola.group(1)) if cola else 0
    return (str(int(n)) if n == int(n) else str(n)) + (" " if s.endswith(" ") else "")


_PARTES = [(r"\bla mitad de(?:l)?\b", "0.5*"), (r"\bel doble de(?:l)?\b", "2*"), (r"\bel triple de(?:l)?\b", "3*"), (r"\b(?:la tercera parte|un tercio) de(?:l)?\b", "(1/3)*"),
           (r"\b(?:la cuarta parte|un cuarto) de(?:l)?\b", "0.25*"), (r"\b(?:la quinta parte|un quinto) de(?:l)?\b", "0.2*"), (r"\b(?:la decima parte|un decimo) de(?:l)?\b", "0.1*")]


def _puntos(s):
    """47500 → 47.500, para leer cantidades grandes."""
    return re.sub(r"(?<![\d.,^])\d{4,}(?!\d|\.\d)", lambda m: f"{int(m.group(0)):,}".replace(",", "."), s)


def _to_symbolic(t):
    """Convierte el texto (español o simbólico) en una cadena que SymPy entiende."""
    t = _strip_accents(t)
    t = TRIGGER_RE.sub(" ", t)                       # quita el verbo (calcula, resuelve…)
    for pat, rep in _PARTES:
        t = re.sub(pat, rep, t)
    # 1) operadores y funciones habladas (incluye «raiz de», «elevado a», «por ciento»)
    for pat, rep in WORDS:
        t = re.sub(pat, rep, t)
    # 2) números en palabras -> dígitos
    t = re.sub(r"\b[a-z]+\b", lambda m: NUM_WORDS.get(m.group(0), m.group(0)), t)
    # 3) quita artículos sobrantes (no «a»/«de», que ya se consumieron arriba)
    t = re.sub(r"\b(?:el|la|los|las|del)\b", " ", t)
    t = t.replace("×", "*").replace("÷", "/").replace("−", "-").replace(",", ".")
    t = re.sub(r"\s+", " ", t).strip(" .")
    return t


def _fmt(expr):
    """Formatea un resultado de SymPy para leerlo: exacto y, si aplica, decimal."""
    _load()
    try:
        val = nsimplify(expr) if expr.free_symbols == set() else expr
    except Exception:
        val = expr
    s = str(val).replace("**", "^").replace("*", " por ").replace("sqrt", "raíz de ")
    try:
        if expr.free_symbols == set():
            num = float(N(expr))
            if abs(num - round(num)) < 1e-9:
                return str(int(round(num)))
            dec = round(num, 4)
            if str(val) not in (str(dec), str(int(num)) if num == int(num) else None):
                return f"{s} (aproximadamente {dec})"
            return str(dec)
    except Exception:
        pass
    return s


def _percent(t):
    """Maneja «15% de 240» / «15 por ciento de 240»."""
    m = re.search(r"([\d.]+)\s*(?:%|por ciento)\s+de\s+([\d.]+)", _strip_accents(t))
    if m:
        a, b = float(m.group(1)), float(m.group(2))
        r = a / 100 * b
        r = int(r) if r == int(r) else round(r, 4)
        return f"El {m.group(1)} por ciento de {m.group(2)} es {r}."
    return None


def resolver(text):
    t, hubo = cantidades(_strip_accents(text))                       # 12.154: antes «el 19 % de 250 mil» se hacía con 250
    r = _resolver(t if hubo else text)
    return _puntos(r) if hubo and r else r


def _resolver(text):
    if not _load():
        return "Para hacer cálculos necesito la librería SymPy instalada."
    t = _strip_accents(text)

    pr = _percent(t)
    if pr:
        return pr

    kind = "eval"
    if re.search(r"\bderiva", t):
        kind = "deriv"
    elif re.search(r"\bintegra", t):
        kind = "integ"
    elif re.search(r"\bfactoriza", t):
        kind = "factor"
    elif re.search(r"\b(?:simplifica)", t):
        kind = "simpl"
    elif re.search(r"\b(?:desarrolla|expande)", t):
        kind = "expand"
    elif re.search(r"\b(?:resuelve|resolver|ecuacion)\b", t) or "=" in _to_symbolic(t):
        kind = "solve"

    expr_str = _to_symbolic(t)
    if not expr_str or not re.search(r"[\d x-z]", expr_str):
        return "No entendí la operación. Prueba, por ejemplo: cuánto es 15 por 4."

    x, y, z = symbols("x y z")
    local = {"x": x, "y": y, "z": z, "sqrt": sqrt, "pi": sympy.pi, "e": sympy.E}
    try:
        if kind == "solve":
            if "=" in expr_str:
                izq, der = expr_str.split("=", 1)
                eq = Eq(parse_expr(izq, local, _TRANSFORM), parse_expr(der, local, _TRANSFORM))
            else:
                eq = Eq(parse_expr(expr_str, local, _TRANSFORM), 0)
            inc = sorted(eq.free_symbols, key=lambda s: s.name) or [x]
            sols = solve(eq, inc[0])
            if not sols:
                return "Esa ecuación no tiene solución real."
            nombre = inc[0].name
            partes = ", ".join(_fmt(s) for s in sols)
            if len(sols) == 1:
                return f"{nombre} igual a {partes}."
            return f"{nombre} puede ser {partes}."

        expr = parse_expr(expr_str, local, _TRANSFORM)
        if kind == "deriv":
            return f"La derivada es {_fmt(diff(expr, x))}."
        if kind == "integ":
            return f"La integral es {_fmt(integrate(expr, x))} más una constante."
        if kind == "factor":
            return f"Factorizado queda {_fmt(factor(expr))}."
        if kind == "simpl":
            return f"Simplificado es {_fmt(simplify(expr))}."
        if kind == "expand":
            return f"Desarrollado es {_fmt(expand(expr))}."
        res = _fmt(simplify(expr))
        return f"El resultado es {res}."
    except Exception:
        return "No pude resolver esa operación. Revisa cómo la dijiste."
