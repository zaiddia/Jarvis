"""12.129: qué cambió entre dos documentos (o dos hojas de Excel). Lógica pura, sin IA: no se le escapa ni se inventa nada."""
import difflib
import re
import unicodedata

_NUM = re.compile(r"\d")


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def pide(t):
    return bool(re.match(r"^(?:jarvis )?(?:compara(?:me|los|las)?(?: (?:estos|esos|los|las|estas))?(?: (?:dos|2))?(?: (?:ultimos|ultimas))?(?: (?:documentos|archivos|versiones|hojas|pdf|words?|exceles))?|"
                         r"(?:que|dime que|en que) (?:cambio|cambia|se diferencian|diferencias? hay)(?: (?:entre|en|de))? (?:estos|esos|los|las|estas)? ?(?:dos|2) (?:documentos|archivos|versiones|hojas))$", t))


def parrafos(txt):
    return [re.sub(r"\s+", " ", p).strip() for p in str(txt).split("\n") if p.strip()]


def palabras(a, b):
    """→ [("igual"|"quita"|"pone", texto)]"""
    x, y = re.findall(r"\S+", a), re.findall(r"\S+", b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(("igual", " ".join(x[i1:i2])))
        else:
            if i2 > i1:
                out.append(("quita", " ".join(x[i1:i2])))
            if j2 > j1:
                out.append(("pone", " ".join(y[j1:j2])))
    return out


def comparar(a, b):
    """a, b: textos. → [{"tipo": "cambió"|"nuevo"|"quitado"|"movido", "partes": […], "dato": bool}] en orden."""
    pa, pb = parrafos(a), parrafos(b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, pa, pb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        x, y = pa[i1:i2], pb[j1:j2]
        usados = set()
        for p in x:                                     # cada párrafo con el más parecido del otro lado
            c = max(((difflib.SequenceMatcher(None, p.split(), q.split(), autojunk=False).ratio(), k) for k, q in enumerate(y) if k not in usados), default=(0, -1))
            if c[0] >= 0.5:
                usados.add(c[1])
                pr = palabras(p, y[c[1]])
                out.append({"tipo": "cambió", "partes": pr, "dato": any(k != "igual" and _NUM.search(s) for k, s in pr), "_k": (j1 + c[1], 0)})
            else:
                out.append({"tipo": "quitado", "partes": [("quita", p)], "dato": bool(_NUM.search(p)), "_k": (j1, -1)})
        out += [{"tipo": "nuevo", "partes": [("pone", q)], "dato": bool(_NUM.search(q)), "_k": (j1 + k, 1)} for k, q in enumerate(y) if k not in usados]
    fuera, dentro = {}, {}
    for c in out:
        (fuera if c["tipo"] == "quitado" else dentro if c["tipo"] == "nuevo" else {}).setdefault(norm(c["partes"][0][1]), c)
    for k in set(fuera) & set(dentro):
        dentro[k]["tipo"], dentro[k]["partes"], dentro[k]["dato"] = "movido", [("igual", dentro[k]["partes"][0][1])], False
        out.remove(fuera[k])
    out.sort(key=lambda c: c["_k"])
    for c in out:
        c.pop("_k")
    return out


def hojas(a, b, limite=400):
    """a, b: {hoja: filas}. → [(hoja, celda o fila, antes, ahora)]"""
    def letra(n):
        s = ""
        n += 1
        while n:
            n, r = divmod(n - 1, 26)
            s = chr(65 + r) + s
        return s

    def v(x):
        return "" if x is None else str(int(x)) if isinstance(x, float) and x.is_integer() else str(x)
    out = [(h, "", "", "hoja nueva") for h in b if h not in a] + [(h, "", "hoja quitada", "") for h in a if h not in b]
    for h in a:
        if h not in b:
            continue
        fa, fb = [[v(x) for x in f] for f in a[h]], [[v(x) for x in f] for f in b[h]]
        for f in fa + fb:
            while f and not f[-1]:
                f.pop()
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [tuple(f) for f in fa], [tuple(f) for f in fb], autojunk=False).get_opcodes():
            if op == "equal":
                continue
            for k in range(max(i2 - i1, j2 - j1)):
                x = fa[i1 + k] if i1 + k < i2 else None
                y = fb[j1 + k] if j1 + k < j2 else None
                if x is None or y is None:
                    if any(x or y or []):
                        out.append((h, f"fila {(j1 if x is None else i1) + k + 1}", " | ".join(x or [])[:200], " | ".join(y or [])[:200]))
                    continue
                for c in range(max(len(x), len(y))):
                    p, q = x[c] if c < len(x) else "", y[c] if c < len(y) else ""
                    if p != q:
                        out.append((h, f"{letra(c)}{j1 + k + 1}", p[:200], q[:200]))
        if len(out) > limite:
            break
    return out[:limite]


def resumen(cs):
    n = {k: sum(c["tipo"] == k for c in cs) for k in ("cambió", "nuevo", "quitado", "movido")}
    d = sum(c["dato"] for c in cs)
    noms = {"cambió": ("párrafo cambiado", "párrafos cambiados"), "nuevo": ("nuevo", "nuevos"), "quitado": ("quitado", "quitados"), "movido": ("cambiado de lugar", "cambiados de lugar")}
    return ", ".join(f"{v} {noms[k][v != 1]}" for k, v in n.items() if v) + (f". En {d} cambian números o fechas" if d else "")
