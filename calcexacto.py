"""12.104 (lógica pura): cuentas exactas con código.

Los modelos de lenguaje razonan bien pero calculan mal. Para una pregunta con cuentas que Jarvis no sabe hacer de
fábrica (primos, estadística, interés compuesto, ecuaciones, probabilidad…), la IA escribe un programa corto en Python,
Jarvis lo revisa y lo ejecuta en un proceso aparte, y la respuesta usa el resultado exacto.

Seguridad (el programa lo escribe una IA: se trata como algo de afuera):
  · Se revisa antes de correr: solo instrucciones de cálculo (nada de clases, «with», «global», borrar…); ningún
    nombre ni atributo que empiece por «_»; nada de open, eval, exec, getattr…; solo se importan math, cmath,
    statistics, fractions, decimal, itertools, functools y una lista cerrada de funciones de SymPy.
  · Corre en OTRO proceso, con un tiempo máximo (se mata si se pasa), sin poder leer ni escribir archivos y con
    SymPy sin su lector de texto (que por dentro usa eval).
"""
import ast
import io
import json
import re
import sys
import unicodedata

TIMEOUT = 12
MAX_CODE = 4000
MAX_OUT = 3000
MODULES = ("math", "cmath", "statistics", "fractions", "decimal", "itertools", "functools", "sympy")
SYMPY_OK = (
    "symbols Symbol Eq Ne Lt Le Gt Ge solve solveset linsolve nsolve nonlinsolve roots real_roots Poly factor expand simplify "
    "nsimplify cancel apart together trigsimp expand_trig powsimp radsimp ratsimp collect diff integrate limit series summation "
    "product Sum Product Integral Derivative Limit sqrt cbrt root Rational Integer Float pi E oo zoo I nan sin cos tan cot sec csc "
    "asin acos atan atan2 acot sinh cosh tanh log ln exp Abs sign floor ceiling frac Mod Min Max Piecewise re im arg conjugate "
    "Matrix eye zeros ones det N isprime primerange primepi prime nextprime prevprime factorint divisors divisor_count totient "
    "gcd lcm igcd ilcm mod_inverse binomial factorial factorial2 fibonacci lucas catalan harmonic Interval Union Intersection "
    "FiniteSet S_true S_false true false latex degree LC expand_log logcombine dsolve Function checksol solve_univariate_inequality "
    "reduce_inequalities And Or Not perfect_power multiplicity continued_fraction_periodic npartitions").split()
_BAD_NAMES = {"open", "exec", "eval", "compile", "globals", "locals", "vars", "getattr", "setattr", "delattr", "input", "help",
              "breakpoint", "exit", "quit", "memoryview", "dir", "type", "object", "super", "classmethod", "staticmethod", "property",
              "sympify", "parse_expr", "lambdify", "preview", "plot", "var", "S", "init_printing", "os", "sys", "subprocess"}
_BAD_ATTRS = {"gi_frame", "gi_code", "f_globals", "f_locals", "f_back", "tb_frame", "tb_next", "cr_frame", "ag_frame", "mro",
              "func_globals", "sympify", "parse_expr", "lambdify", "preview", "load", "loads", "dump", "dumps", "system", "popen",
              "write", "read", "remove", "unlink", "rmdir", "mkdir", "open", "save", "exec", "eval"}
_ALLOWED_NODES = (
    ast.Module, ast.Expr, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.For, ast.While, ast.If, ast.Break, ast.Continue, ast.Pass,
    ast.FunctionDef, ast.Return, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.comprehension,
    ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.Call, ast.Name, ast.Load, ast.Store, ast.Constant, ast.List, ast.Tuple,
    ast.Set, ast.Dict, ast.Subscript, ast.Slice, ast.IfExp, ast.JoinedStr, ast.FormattedValue, ast.Attribute, ast.keyword,
    ast.arguments, ast.arg, ast.Import, ast.ImportFrom, ast.alias, ast.Starred, ast.Try, ast.ExceptHandler, ast.Assert,
    ast.NamedExpr, ast.operator, ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context)


def norm(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


# ──────────────────────────────────────────────── ¿hace falta?
_CALC_WORDS = re.compile(
    r"\b(?:calcul\w*|resuelve|resolver|cuant[oa]s?|desviacion|varianza|promedio|media|mediana|moda|interes\w*|primos?|factorial|"
    r"raiz|raices|derivada|deriva|integral|integra|limite|probabilidad|combinaciones|permutaciones|mcm|mcd|maximo comun|"
    r"minimo comun|ecuacion\w*|sistema de ecuaciones|porcentaje|cuota\w*|logaritmo|seno|coseno|tangente|hipotenusa|area|volumen|"
    r"perimetro|simplifica\w*|factoriza\w*|binario|hexadecimal|divisores|multiplos|fibonacci|regresion|correlacion|percentil|"
    r"cuartil\w*|amortiza\w*|inflacion|capital|tasa|anualidad|exponencial|potencia|cifras|digitos|redondea)\b")
_NUM = re.compile(r"\d|\b(?:uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|cien|mil|millon\w*)\b")
_NOT_CALC = re.compile(r"\b(?:que es|que significa|quien|historia|explica(?:me)? (?:que|como funciona)|definicion|para que sirve)\b")
_X_EQ = re.compile(r"[a-z]\s*(?:\^|\*\*|²|³)\s*\d|\d\s*[a-z]\s*[-+=]|=\s*-?\d")


def calc_needed(text):
    t = norm(text)
    if len(t) < 6 or len(t) > 600 or not _NUM.search(t):
        return False
    if _NOT_CALC.search(t) and not _X_EQ.search(t):
        return False
    return bool(_CALC_WORDS.search(t) or _X_EQ.search(t))


def code_prompt(question):
    return ("Escribe un programa corto en Python 3 que calcule EXACTAMENTE lo que pide esta pregunta e imprima el resultado con "
            "print(), con una etiqueta corta en español (por ejemplo: print('Desviación estándar (muestral):', valor)). Si la "
            "pregunta es ambigua (muestral o poblacional, interés simple o compuesto…), calcula las dos opciones y rotúlalas.\n"
            f"Solo puedes importar: {', '.join(MODULES)} (de sympy, solo funciones de cálculo: symbols, solve, diff, integrate…). "
            "Nada de archivos, internet, input(), clases ni nombres que empiecen por «_». Redondea a lo razonable al imprimir, "
            "pero calcula exacto.\n"
            "Responde SOLO un JSON: {\"codigo\": \"...\", \"que_calcula\": \"frase corta\"}.\n"
            f"Pregunta: {str(question)[:1500]}")


def fix_prompt(question, code, error):
    return (code_prompt(question) + f"\n\nTu programa anterior falló.\nPrograma:\n{code[:2500]}\nError: {str(error)[:500]}\n"
            "Corrígelo (mismas reglas).")


def parse_code(data):
    """→ (código, qué calcula) o ("", "")."""
    if not isinstance(data, dict):
        return "", ""
    code = str(data.get("codigo") or data.get("code") or "").strip()
    code = re.sub(r"^```(?:python)?\s*|\s*```$", "", code)
    return code[:MAX_CODE], str(data.get("que_calcula") or "").strip()[:200]


# ──────────────────────────────────────────────── revisar
def check(code):
    """Lanza ValueError si el programa hace algo que no es una cuenta."""
    if not code or len(code) > MAX_CODE:
        raise ValueError("programa vacío o demasiado largo")
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise ValueError(f"error de sintaxis: {e.msg} (línea {e.lineno})")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise ValueError(f"instrucción no permitida: {type(node).__name__}")
        if isinstance(node, ast.Name) and (node.id.startswith("_") or node.id in _BAD_NAMES):
            raise ValueError(f"nombre no permitido: {node.id}")
        if isinstance(node, ast.Attribute) and (node.attr.startswith("_") or node.attr in _BAD_ATTRS):
            raise ValueError(f"atributo no permitido: {node.attr}")
        if isinstance(node, ast.Attribute) and (node.attr == "format_map" or node.attr == "format" and not (      # 12.132: «{0.algo}».format(x) mira por dentro
                isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and not re.search(r"\{[^{}:!]*[.\[]|\{[^{}]*\{", node.value.value.replace("{{", "")))):
            raise ValueError("usa f-strings en vez de .format()")
        if isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Load):
            raise ValueError(f"no se puede cambiar {node.attr} (solo leer)")
        if isinstance(node, (ast.FunctionDef, ast.arg)) and getattr(node, "name", getattr(node, "arg", "")).startswith("_"):
            raise ValueError("nombre no permitido")
        if isinstance(node, ast.FunctionDef) and node.decorator_list:
            raise ValueError("decoradores no permitidos")
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name not in MODULES or (a.asname or "").startswith("_"):
                    raise ValueError(f"no se puede importar {a.name}")
        if isinstance(node, ast.ImportFrom):
            if node.module not in MODULES or node.level:
                raise ValueError(f"no se puede importar {node.module}")
            for a in node.names:
                if a.name == "*" or a.name.startswith("_") or (node.module == "sympy" and a.name not in SYMPY_OK):
                    raise ValueError(f"no se puede importar {a.name}")
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Pow, ast.LShift)) and isinstance(node.right, ast.Constant) \
                and isinstance(node.right.value, (int, float)) and abs(node.right.value) > 100000:
            raise ValueError("potencia demasiado grande")
    if "print" not in code:
        raise ValueError("el programa no imprime el resultado")
    return True


# ──────────────────────────────────────────────── correr (en el proceso aparte)
def _namespace(mod, allow=None):
    import types
    ns = types.SimpleNamespace()
    for name in (allow or dir(mod)):
        if name.startswith("_") or name in _BAD_NAMES or name in _BAD_ATTRS:
            continue
        val = getattr(mod, name, None)
        if val is None or isinstance(val, types.ModuleType):
            continue
        setattr(ns, name, val)
    return ns


def _safe_env():
    import builtins
    import cmath
    import decimal
    import fractions
    import functools
    import itertools
    import math
    import statistics
    mods = {"math": _namespace(math), "cmath": _namespace(cmath), "statistics": _namespace(statistics),
            "fractions": _namespace(fractions), "decimal": _namespace(decimal), "itertools": _namespace(itertools),
            "functools": _namespace(functools)}
    try:
        import sympy
        import sympy.parsing.sympy_parser as spp

        def _no_text(*a, **k):
            raise ValueError("SymPy no lee texto aquí: usa symbols('x') y escribe la expresión en Python")
        spp.parse_expr = _no_text                       # sympify("…") por dentro usa eval: apagado
        mods["sympy"] = _namespace(sympy, SYMPY_OK)
    except ImportError:
        pass

    def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level or name not in mods:
            raise ImportError(f"no se puede importar {name}")
        return mods[name]
    ok = ("abs all any bin bool chr complex dict divmod enumerate filter float format frozenset hex int isinstance len list "
          "map max min next oct ord pow print range repr reversed round set slice sorted str sum tuple zip ValueError "
          "ZeroDivisionError ArithmeticError OverflowError Exception StopIteration True False None").split()
    b = {k: getattr(builtins, k) for k in ok if hasattr(builtins, k)}
    b["__import__"] = safe_import
    return {"__builtins__": b, "__name__": "calculo"}


def run_here(code):
    """Corre el programa YA revisado en este proceso (solo se llama en el proceso aparte). → (salida, error)."""
    check(code)
    env = _safe_env()
    out = io.StringIO()
    env["__builtins__"]["print"] = lambda *a, **k: print(*a, **{kk: v for kk, v in k.items() if kk in ("sep", "end")}, file=out)
    try:
        exec(compile(code, "<calculo>", "exec"), env)           # noqa: S102 (revisado arriba y en un proceso aparte)
    except Exception as e:                                      # noqa: BLE001
        return out.getvalue()[:MAX_OUT], f"{type(e).__name__}: {e}"[:500]
    return out.getvalue()[:MAX_OUT], ""


def child_main(path):
    """Punto de entrada del proceso aparte: lee el programa de un archivo y deja la salida en JSON por stdout."""
    try:
        with open(path, encoding="utf-8") as f:
            code = json.load(f)["codigo"]
        res, err = run_here(code)
    except Exception as e:                                      # noqa: BLE001
        res, err = "", f"{type(e).__name__}: {e}"[:500]
    data = json.dumps({"salida": res, "error": err}, ensure_ascii=False)
    with open(path + ".salida", "w", encoding="utf-8") as f:    # en un archivo: el .exe de Windows no tiene consola
        f.write(data)
    if sys.stdout is not None:
        sys.stdout.write(data)
        sys.stdout.flush()
    return 0


def serve(port, key_hex):
    """12.107: el proceso de cálculo que se queda abierto (con SymPy ya cargado) y atiende un programa tras otro.
    Se conecta a Jarvis por 127.0.0.1 con una clave de un solo uso; solo viajan textos JSON (nada de pickle)."""
    import decimal
    from multiprocessing.connection import Client
    _safe_env()                                         # carga SymPy y lo demás ANTES de avisar que está listo
    conn = Client(("127.0.0.1", int(port)), authkey=bytes.fromhex(key_hex))
    while True:
        try:
            raw = conn.recv_bytes()
        except (EOFError, OSError):
            break
        try:
            code = json.loads(raw.decode("utf-8"))["codigo"]
            decimal.setcontext(decimal.Context())       # cada cuenta empieza limpia
            res, err = run_here(code)
        except Exception as e:                          # noqa: BLE001
            res, err = "", f"{type(e).__name__}: {e}"[:500]
        try:
            conn.send_bytes(json.dumps({"salida": res, "error": err}, ensure_ascii=False).encode("utf-8"))
        except (EOFError, OSError):
            break
    return 0


def fact_line(what, output):
    out = output.strip()
    return f"Calculado con un programa (resultado exacto{': ' + what if what else ''}):\n{out}" if out else ""


SHOW_RX = re.compile(r"^(?:jarvis[\s,]+)?(?:muestrame|ensename|dame|pasame|ver)\s+(?:el\s+)?(?:codigo|programa)\s+(?:del?|que usaste|con que|"
                     r"de esa|de la)\b|^(?:jarvis[\s,]+)?(?:como lo calculaste|con que programa lo calculaste|que programa usaste)\b")


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--run":
    sys.exit(child_main(sys.argv[2]))
if __name__ == "__main__" and len(sys.argv) > 3 and sys.argv[1] == "--serve":
    sys.exit(serve(sys.argv[2], sys.argv[3]))
