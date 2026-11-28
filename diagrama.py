"""12.75: diagramas de flujo a partir de un programa. Lógica pura (sin red ni archivos de Jarvis).

  · Python: se lee con el analizador de Python (ast), sin ejecutar nada y sin IA: siempre igual al código.
  · Otros lenguajes (o pseudocódigo): la IA describe los pasos como una estructura (JSON) y aquí se revisa; nunca se
    ejecuta código escrito por la IA: solo se dibuja la estructura.
  · Se dibuja con Pillow: inicio y fin (óvalos), procesos (rectángulos), entradas y salidas (paralelogramos), decisiones
    (rombos con Sí/No) y ciclos (con su flecha de regreso). Una hoja blanca, lista para proyectar o imprimir.

Estructura de un paso: {"t": "proc"|"in"|"out"|"si"|"mientras", "x": "texto", "a": [pasos], "b": [pasos]}
(«a» es la rama Sí / el cuerpo del ciclo; «b» la rama No).
"""
import ast
import re
import textwrap

KINDS = ("proc", "in", "out", "si", "mientras")
MAX_STEPS = 90
MAX_DEPTH = 7
MAX_TEXT = 70


# ============================================================================ PYTHON → PASOS
def _src(node):
    try:
        s = ast.unparse(node)
    except Exception:
        s = "…"
    return _short(s)


def _short(s, n=MAX_TEXT):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def _is_input(v):
    """input(...), int(input(...)), float(input(...))."""
    if isinstance(v, ast.Call) and isinstance(v.func, ast.Name):
        if v.func.id == "input":
            return True
        if v.func.id in ("int", "float", "str", "eval") and v.args and _is_input(v.args[0]):
            return True
    return False


def _call_name(v):
    return v.func.id if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) else ""


def _py_seq(stmts, depth=0):
    out = []
    for st in stmts:
        out += _py_stmt(st, depth)
    return out


def _py_stmt(st, depth):
    if depth > MAX_DEPTH:
        return [{"t": "proc", "x": "…"}]
    if isinstance(st, (ast.Import, ast.ImportFrom, ast.Pass, ast.FunctionDef, ast.AsyncFunctionDef, ast.Global, ast.Nonlocal)):
        return []
    if isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant) and isinstance(st.value.value, str):
        return []                                      # comentarios de documentación
    if isinstance(st, ast.Assign) and _is_input(st.value):
        return [{"t": "in", "x": "Leer " + ", ".join(_src(t) for t in st.targets)}]
    if isinstance(st, ast.Assign) and isinstance(st.value, ast.Tuple) and all(_is_input(e) for e in st.value.elts):
        return [{"t": "in", "x": "Leer " + ", ".join(_src(t) for t in st.targets)}]
    if isinstance(st, ast.Expr) and _call_name(st.value) == "print":
        args = ", ".join(_src(a) for a in st.value.args)
        return [{"t": "out", "x": _short("Mostrar " + args if args else "Mostrar línea en blanco")}]
    if isinstance(st, ast.Expr) and _is_input(st.value):
        return [{"t": "in", "x": "Esperar Enter"}]
    if isinstance(st, ast.If):
        return [{"t": "si", "x": _src(st.test) + "?", "a": _py_seq(st.body, depth + 1), "b": _py_seq(st.orelse, depth + 1)}]
    if isinstance(st, ast.While):
        cond = "Repetir siempre" if isinstance(st.test, ast.Constant) and st.test.value is True else _src(st.test) + "?"
        return [{"t": "mientras", "x": cond, "a": _py_seq(st.body, depth + 1)}]
    if isinstance(st, (ast.For, ast.AsyncFor)):
        return [{"t": "mientras", "x": f"Para {_src(st.target)} en {_src(st.iter)}", "a": _py_seq(st.body, depth + 1)}]
    if isinstance(st, (ast.With, ast.AsyncWith)):
        return _py_seq(st.body, depth)
    if isinstance(st, ast.Try):
        steps = _py_seq(st.body, depth)
        handler = []
        for h in st.handlers:
            handler += _py_seq(h.body, depth + 1)
        if handler:
            steps.append({"t": "si", "x": "¿Hubo un error?", "a": handler, "b": []})
        return steps + _py_seq(st.finalbody, depth)
    if isinstance(st, ast.Return):
        return [{"t": "proc", "x": "Devolver " + _src(st.value) if st.value is not None else "Terminar la función"}]
    if isinstance(st, ast.Break):
        return [{"t": "proc", "x": "Salir del ciclo"}]
    if isinstance(st, ast.Continue):
        return [{"t": "proc", "x": "Pasar a la siguiente vuelta"}]
    if isinstance(st, ast.ClassDef):
        return [{"t": "proc", "x": f"Definir la clase {st.name}"}]
    return [{"t": "proc", "x": _src(st)}]


def from_python(code):
    """[(título, pasos)]: el programa principal y una hoja por cada función. Lanza SyntaxError si no es Python válido."""
    tree = ast.parse(str(code or ""))
    out = []
    main = _py_seq(tree.body)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = ", ".join(a.arg for a in node.args.args)
            out.append((f"Función {node.name}({args})", _py_seq(node.body, 1) or [{"t": "proc", "x": "(no hace nada)"}]))
    if main or not out:
        out.insert(0, ("Programa principal", main or [{"t": "proc", "x": "(no hace nada)"}]))
    return out


# ============================================================================ LO QUE DESCRIBE LA IA (otros lenguajes)
def ai_prompt(code, lang):
    return ("Describe el flujo de este programa " + str(lang) + " como un diagrama de flujo, en español sencillo para estudiantes. "
            "Responde SOLO JSON: {\"diagramas\": [{\"titulo\": \"Programa principal\" (o «Función x»), \"pasos\": [...]}]}. "
            "Cada paso es {\"t\": \"proc\"|\"in\"|\"out\"|\"si\"|\"mientras\", \"x\": \"texto corto\"}; «in» es leer un dato, «out» "
            "mostrar algo, «si» una decisión con \"a\" (pasos si se cumple) y \"b\" (si no), «mientras» un ciclo con \"a\" (su cuerpo). "
            "Textos de máximo 8 palabras; las condiciones terminan en «?».\n\nCódigo:\n" + str(code)[:16000])


def validate(d):
    """La estructura que mandó la IA, revisada: [(título, pasos)]. Descarta lo que no sea un paso válido."""
    budget = [MAX_STEPS]

    def seq(items, depth):
        out = []
        for it in (items if isinstance(items, list) else []):
            if budget[0] <= 0 or depth > MAX_DEPTH or not isinstance(it, dict):
                break
            t = str(it.get("t") or it.get("tipo") or "").lower()
            t = {"proceso": "proc", "entrada": "in", "salida": "out", "decision": "si", "ciclo": "mientras", "para": "mientras"}.get(t, t)
            if t not in KINDS:
                continue
            budget[0] -= 1
            step = {"t": t, "x": _short(it.get("x") or it.get("texto") or "…")}
            if t == "si":
                step["a"], step["b"] = seq(it.get("a") or it.get("si"), depth + 1), seq(it.get("b") or it.get("no"), depth + 1)
            elif t == "mientras":
                step["a"] = seq(it.get("a") or it.get("cuerpo"), depth + 1)
            out.append(step)
        return out
    raw = d.get("diagramas") if isinstance(d, dict) else d
    out = []
    for g in (raw if isinstance(raw, list) else [])[:6]:
        if isinstance(g, dict):
            steps = seq(g.get("pasos"), 0)
            if steps:
                out.append((_short(g.get("titulo") or "Programa", 50), steps))
    return out


def count(steps):
    return sum(1 + count(s.get("a", [])) + count(s.get("b", [])) for s in steps)


# ============================================================================ DIBUJAR
PAD, LH, GAP, WRAP, FS = 10, 19, 26, 24, 15
COLORS = {"term": "#c8e6c9", "proc": "#bbdefb", "in": "#fff3b0", "out": "#ffe0b2", "si": "#f8bbd0", "mientras": "#e1bee7"}
INK = "#263238"


def _lines(text):
    return textwrap.wrap(str(text), WRAP) or [""]


def _box(step_or_text, kind):
    lines = _lines(step_or_text)
    tw = max(len(ln) for ln in lines) * FS * 0.56
    th = len(lines) * LH
    if kind in ("si", "mientras"):
        return tw * 1.45 + 34, th * 1.6 + 30, lines
    if kind in ("in", "out"):
        return tw + 2 * PAD + 30, th + 2 * PAD, lines
    return tw + 2 * PAD + 8, th + 2 * PAD, lines


def measure(steps):
    """(izquierda, derecha, alto) de una secuencia, alrededor de su eje."""
    L = R = H = 0
    for i, s in enumerate(steps):
        l, r, h = _measure_one(s)
        L, R, H = max(L, l), max(R, r), H + h + (GAP if i else 0)
    return L, R, H


def _measure_one(s):
    t = s["t"]
    w, h, _ = _box(s["x"], t)
    if t == "si":
        aL, aR, aH = measure(s.get("a", []))
        bL, bR, bH = measure(s.get("b", []))
        offA, offB = max(w / 2 + 16, aL + 22), max(w / 2 + 16, bR + 22)
        return max(w / 2, offB + bL + 4), max(w / 2, offA + aR + 4), h + GAP + max(aH, bH) + GAP + 6
    if t == "mientras":
        aL, aR, aH = measure(s.get("a", []))
        side = max(w / 2, aL, aR) + 30
        return side + 4, side + 4, h + GAP + aH + GAP + GAP
    return w / 2, w / 2, h


class _Pen:
    def __init__(self, draw, font, small):
        self.d, self.f, self.small = draw, font, small

    def text(self, cx, cy, lines):
        y = cy - len(lines) * LH / 2
        for ln in lines:
            tw = self.d.textlength(ln, font=self.f)
            self.d.text((cx - tw / 2, y + 1), ln, fill=INK, font=self.f)
            y += LH

    def line(self, pts, arrow=False):
        self.d.line(pts, fill=INK, width=2)
        if arrow:
            (x0, y0), (x1, y1) = pts[-2], pts[-1]
            if abs(y1 - y0) >= abs(x1 - x0):
                s = 1 if y1 > y0 else -1
                self.d.polygon([(x1, y1), (x1 - 5, y1 - 9 * s), (x1 + 5, y1 - 9 * s)], fill=INK)
            else:
                s = 1 if x1 > x0 else -1
                self.d.polygon([(x1, y1), (x1 - 9 * s, y1 - 5), (x1 - 9 * s, y1 + 5)], fill=INK)

    def label(self, x, y, text):
        self.d.text((x, y), text, fill="#455a64", font=self.small)

    def shape(self, kind, cx, y, w, h, lines):
        x0, x1, cy = cx - w / 2, cx + w / 2, y + h / 2
        fill = COLORS.get(kind, "#eeeeee")
        if kind == "term":
            self.d.rounded_rectangle([x0, y, x1, y + h], radius=h / 2, fill=fill, outline=INK, width=2)
        elif kind in ("in", "out"):
            k = 14
            self.d.polygon([(x0 + k, y), (x1, y), (x1 - k, y + h), (x0, y + h)], fill=fill, outline=INK)
            self.d.line([(x0 + k, y), (x1, y), (x1 - k, y + h), (x0, y + h), (x0 + k, y)], fill=INK, width=2)
        elif kind in ("si", "mientras"):
            pts = [(cx, y), (x1, cy), (cx, y + h), (x0, cy)]
            self.d.polygon(pts, fill=fill)
            self.d.line(pts + [pts[0]], fill=INK, width=2)
        else:
            self.d.rectangle([x0, y, x1, y + h], fill=fill, outline=INK, width=2)
        self.text(cx, cy, lines)


def _draw_seq(pen, steps, cx, y):
    for i, s in enumerate(steps):
        if i:
            pen.line([(cx, y), (cx, y + GAP)], arrow=True)
            y += GAP
        y = _draw_one(pen, s, cx, y)
    return y


def _draw_one(pen, s, cx, y):
    t = s["t"]
    w, h, lines = _box(s["x"], t)
    pen.shape(t, cx, y, w, h, lines)
    if t == "si":
        aL, aR, aH = measure(s.get("a", []))
        bL, bR, bH = measure(s.get("b", []))
        offA, offB = max(w / 2 + 16, aL + 22), max(w / 2 + 16, bR + 22)
        cy, top = y + h / 2, y + h + GAP
        bottom = top + max(aH, bH) + GAP
        for off, sub, H, word, side in ((offA, s.get("a", []), aH, "Sí", 1), (offB, s.get("b", []), bH, "No", -1)):
            bx = cx + side * off
            pen.line([(cx + side * w / 2, cy), (bx, cy), (bx, top)], arrow=bool(sub))
            pen.label(cx + side * w / 2 + (4 if side > 0 else -22), cy - 18, word)
            end = _draw_seq(pen, sub, bx, top) if sub else top
            pen.line([(bx, end if sub else cy), (bx, bottom), (cx, bottom)])
        pen.d.ellipse([cx - 4, bottom - 4, cx + 4, bottom + 4], fill=INK)
        return bottom + 6
    if t == "mientras":
        aL, aR, aH = measure(s.get("a", []))
        side = max(w / 2, aL, aR) + 30
        cy, top = y + h / 2, y + h + GAP
        pen.line([(cx, y + h), (cx, top)], arrow=True)
        pen.label(cx + 6, y + h + 2, "Sí" if not s["x"].startswith(("Para ", "Repetir")) else "")
        end = _draw_seq(pen, s.get("a", []), cx, top) if s.get("a") else top
        back = end + GAP / 2
        pen.line([(cx, end), (cx, back), (cx - side, back), (cx - side, cy), (cx - w / 2, cy)], arrow=True)
        out = back + GAP + GAP / 2
        pen.line([(cx + w / 2, cy), (cx + side, cy), (cx + side, out - 8), (cx, out - 8)])
        pen.label(cx + w / 2 + 4, cy - 18, "Fin" if s["x"].startswith("Para ") else "Al salir" if s["x"].startswith("Repetir") else "No")
        return out - 8
    return y + h


def render(diagrams, path, title=""):
    """Dibuja [(título, pasos)] uno al lado del otro en un PNG blanco. → (ancho, alto)."""
    from PIL import Image, ImageDraw

    from graficas import _font
    font, small, big = _font(FS), _font(13), _font(20, bold=True)
    tw, th, _ = _box("Inicio", "term")
    cols = []
    for name, steps in diagrams:
        L, R, H = measure(steps)
        L, R = max(L, tw / 2, 90), max(R, tw / 2, 90)
        cols.append((name, steps, L, R, H + 2 * (th + GAP) + 40))
    margin, top = 40, (70 if title else 30)
    W = int(sum(L + R for _, _, L, R, _ in cols) + margin * (len(cols) + 1))
    Hh = int(max(h for *_, h in cols) + top + margin)
    W, Hh = min(max(W, 420), 12000), min(max(Hh, 300), 16000)
    img = Image.new("RGB", (W, Hh), "white")
    d = ImageDraw.Draw(img)
    pen = _Pen(d, font, small)
    if title:
        d.text((margin, 22), _short(title, 90), fill=INK, font=big)
    x = margin
    for name, steps, L, R, _h in cols:
        cx, y = x + L, top
        d.text((cx - d.textlength(name, font=small) / 2, y), name, fill="#546e7a", font=small)
        y += 26
        pen.shape("term", cx, y, tw, th, ["Inicio"])
        y += th
        pen.line([(cx, y), (cx, y + GAP)], arrow=True)
        y = _draw_seq(pen, steps, cx, y + GAP)
        pen.line([(cx, y), (cx, y + GAP)], arrow=True)
        pen.shape("term", cx, y + GAP, tw, th, ["Fin"])
        x += L + R + margin
    img.save(path)
    return W, Hh


__all__ = ["KINDS", "MAX_STEPS", "from_python", "ai_prompt", "validate", "count", "measure", "render"]
