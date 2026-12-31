"""12.160 (lógica pura): Jarvis explica en la pizarra dibujando mientras habla. La IA escribe los pasos (lo que se dice y lo que se dibuja, en un lienzo
de 1600×900); aquí se vuelven trazos, se acomodan para que nada quede encima de otra cosa y se revisa que las cuentas y las figuras coincidan.
Las fracciones, las rectas y las gráficas se dibujan con cálculo, no a ojo."""
import json
import math
import re

import manos as MN
import pizarra as PZ

W, H = 1600, 900
MAX_PASOS, MAX_OPS = 9, 12
OPS = ("texto", "linea", "flecha", "caja", "circulo", "trazo", "barra", "pastel", "recta", "plano", "poligono", "encierra")
_FIG = ("barra", "pastel", "recta", "plano", "poligono")

FORMATO = """Dibujas en un lienzo de 1600 de ancho por 900 de alto (x hacia la derecha, y hacia abajo). Cada paso trae lo que dices en voz alta y lo que dibujas mientras lo dices:
{"pasos": [{"di": "una o dos frases cortas, como hablaría un buen profesor", "dibuja": [ … ]}]}
Lo que puedes dibujar (color: blanco, amarillo, azul, verde, rojo o rosa):
{"op":"texto","x":80,"y":60,"t":"1/2 + 1/4","tam":56,"color":"amarillo"}  (tam 30 a 72; máximo 45 letras; x,y es la esquina de arriba a la izquierda)
{"op":"linea","x1":..,"y1":..,"x2":..,"y2":..} y {"op":"flecha", …igual}
{"op":"caja","x":..,"y":..,"w":..,"h":..} · {"op":"circulo","x":centro,"y":centro,"r":..} · {"op":"poligono","x":centro,"y":centro,"r":..,"lados":6} · {"op":"trazo","p":[[x,y],…]}
{"op":"barra","x":..,"y":..,"w":600,"h":80,"partes":4,"llenas":3} una barra partida en partes iguales con las llenas pintadas (para fracciones)
{"op":"pastel","x":centro,"y":centro,"r":120,"partes":4,"llenas":3} lo mismo en círculo
{"op":"recta","x":..,"y":..,"w":1000,"desde":-3,"hasta":3,"marcas":[2]} recta numérica con puntos en las marcas
{"op":"plano","x":..,"y":..,"w":560,"h":400,"f":"x**2 - 4","desde":-4,"hasta":4} plano cartesiano con la gráfica de f
{"op":"encierra","x":..,"y":..,"w":..,"h":..} un óvalo para resaltar algo que ya está"""


def prompt(tema, nivel=""):
    return (f"Eres un profesor que explica en una pizarra, en español de Colombia. Explica: «{tema}»" + (f", para {nivel}" if nivel else "") + ".\n" + FORMATO +
            "\nReglas: de 4 a 7 pasos; primero algo concreto que se vea, después la idea, después un ejemplo resuelto y al final una frase que lo resuma. "
            "Usa barra, pastel, recta o plano siempre que sirvan: se dibujan exactos. Deja espacio: nada encima de otra cosa y todo dentro del lienzo. "
            "Lo que dices y lo que dibujas tienen que coincidir. Revisa cada cuenta. No uses LaTeX ni Markdown. Responde SOLO el JSON.")


def prompt_pregunta(tema, pregunta, hay, libre):
    return (f"Eres un profesor que está explicando «{tema}» en una pizarra, en español de Colombia. Un estudiante interrumpe: «{pregunta}»\n"
            f"Lo que ya está dibujado: {json.dumps(hay, ensure_ascii=False)[:4000]}\n{FORMATO}\n"
            f"Responde a su pregunta en 1 a 3 pasos, sobre el MISMO dibujo: puedes encerrar o señalar con flechas lo que ya está, y escribir solo en el espacio libre: {libre}. "
            "No repitas la explicación ni tapes lo que hay. Si no tiene que ver con el tema, contéstala en una frase, sin dibujar. Responde SOLO el JSON.")


def prompt_revisa(tema, pasos, fallas):
    return (f"Revisa esta explicación de pizarra sobre «{tema}» antes de mostrarla a estudiantes:\n{json.dumps({'pasos': pasos}, ensure_ascii=False)}\n"
            + ("Ya encontré esto: " + "; ".join(fallas) + ".\n" if fallas else "") +
            "Busca solo errores de verdad: una cuenta o un dato falso, o un dibujo que no coincide con lo que se dice. Si todo está bien responde {\"ok\": true}. "
            "Si hay errores responde {\"cambios\": [{\"paso\": número desde 1, \"di\": \"…\", \"dibuja\": [todo el dibujo corregido de ese paso]}]}. Responde SOLO el JSON.")


def _n(v, lo, hi, d=0.0):
    try:
        v = float(v)
        return max(lo, min(hi, v)) if math.isfinite(v) else d
    except (TypeError, ValueError):
        return d


def _op(o):
    """Una figura limpia, o None."""
    if not isinstance(o, dict) or o.get("op") not in OPS:
        return None
    k = o["op"]
    r = {"op": k, "color": o.get("color") if o.get("color") in PZ.COLORS else {"texto": "blanco", "encierra": "rojo", "flecha": "amarillo"}.get(k, "azul")}
    for c, tope in (("x", W), ("x1", W), ("x2", W), ("w", W), ("y", H), ("y1", H), ("y2", H), ("h", H), ("r", H / 2)):
        if c in o:
            r[c] = round(_n(o[c], 0, tope))
    need = {"texto": "x y", "linea": "x1 y1 x2 y2", "flecha": "x1 y1 x2 y2", "caja": "x y w h", "circulo": "x y r", "barra": "x y w h", "pastel": "x y r", "recta": "x y w", "plano": "x y w h", "poligono": "x y r",
            "encierra": "x y w h", "trazo": ""}[k].split()
    if any(c not in r for c in need) or any(r.get(c, 1) < 8 for c in ("w", "h", "r") if c in need):
        return None
    if k == "texto":
        t = re.sub(r"\s+", " ", re.sub(r"[$\\]|\*\*", "", str(o.get("t") or ""))).strip()[:60]
        if not t:
            return None
        r.update(t=t, tam=round(_n(o.get("tam"), 28, 76, 44)))
    elif k == "trazo":
        p = [[round(_n(q[0], 0, W)), round(_n(q[1], 0, H))] for q in (o.get("p") or [])[:80] if isinstance(q, (list, tuple)) and len(q) > 1]
        if len(p) < 2:
            return None
        r["p"] = p
    elif k in ("barra", "pastel"):
        n = int(_n(o.get("partes"), 0, 40, 0))
        if not n:
            return None
        r.update(partes=n, llenas=int(_n(o.get("llenas"), 0, 400)))
    elif k == "recta":
        a, b = int(_n(o.get("desde"), -1000, 1000)), int(_n(o.get("hasta"), -1000, 1000, 10))
        if not 1 <= b - a <= 40:
            return None
        r.update(desde=a, hasta=b, marcas=[_n(m, a, b) for m in (o.get("marcas") or [])[:12] if isinstance(m, (int, float)) and a <= m <= b])
    elif k == "plano":
        a, b = _n(o.get("desde"), -100, 100, -6), _n(o.get("hasta"), -100, 100, 6)
        r.update(f=str(o.get("f") or "")[:80], desde=a, hasta=b if b > a else a + 10)
    elif k == "poligono":
        r["lados"] = int(_n(o.get("lados"), 3, 14, 5))
    return r


def lee(d, max_pasos=MAX_PASOS):
    out = []
    for p in ((d or {}).get("pasos") if isinstance(d, dict) else None) or []:
        if not isinstance(p, dict):
            continue
        di = re.sub(r"\s+", " ", re.sub(r"[*_#$\\]", "", str(p.get("di") or ""))).strip()[:420]
        ops = [x for x in map(_op, (p.get("dibuja") or [])[:MAX_OPS]) if x]
        if di or ops:
            out.append({"di": di, "dibuja": ops})
    return out[:max_pasos]


def cambia(pasos, d):
    """Aplica lo que corrigió la revisión. → (pasos, cuántos cambió)"""
    n, out = 0, [dict(p) for p in pasos]
    for c in (d.get("cambios") if isinstance(d, dict) else None) or []:
        i = int(_n(c.get("paso"), 0, 99)) - 1 if isinstance(c, dict) else -1
        q = lee({"pasos": [c]})
        if 0 <= i < len(out) and q:
            out[i] = {"di": q[0]["di"] or out[i]["di"], "dibuja": q[0]["dibuja"] or out[i]["dibuja"]}
            n += 1
    return out, n


def ancho(t, tam):
    return len(t) * tam * 0.56


def zona(o):
    """(x1, y1, x2, y2) de una figura."""
    k = o["op"]
    if k == "texto":
        return o["x"], o["y"], o["x"] + ancho(o["t"], o["tam"]), o["y"] + o["tam"] * 1.25
    if k in ("circulo", "pastel", "poligono"):
        return o["x"] - o["r"], o["y"] - o["r"], o["x"] + o["r"], o["y"] + o["r"]
    if k in ("linea", "flecha"):
        return min(o["x1"], o["x2"]), min(o["y1"], o["y2"]), max(o["x1"], o["x2"]), max(o["y1"], o["y2"])
    if k == "trazo":
        return min(p[0] for p in o["p"]), min(p[1] for p in o["p"]), max(p[0] for p in o["p"]), max(p[1] for p in o["p"])
    if k == "recta":
        return o["x"], o["y"] - 26, o["x"] + o["w"], o["y"] + 56
    return o["x"], o["y"], o["x"] + o["w"], o["y"] + o["h"]


def _choca(a, b):
    x, y = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return x > 4 and y > 4 and x * y > 0.08 * min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))


def _adentro(o):
    """Que quepa en el lienzo: se encoge y se corre."""
    if o["op"] == "texto":
        while o["tam"] > 24 and ancho(o["t"], o["tam"]) > W - 60:
            o["tam"] -= 2
    for a, b, tope in (("x", "w", W), ("y", "h", H)):
        if b in o and o[a] + o[b] > tope - 15:
            o[a] = max(15, tope - 15 - o[b])
            o[b] = min(o[b], tope - 30)
    if o["op"] in ("pastel", "circulo", "poligono"):
        o["r"] = min(o["r"], 420)
        o["x"], o["y"] = min(max(o["x"], o["r"] + 10), W - o["r"] - 10), min(max(o["y"], o["r"] + 10), H - o["r"] - 10)
    if o["op"] == "recta":
        o["y"] = min(max(o["y"], 40), H - 70)
    if o["op"] == "texto":
        x1, y1, x2, y2 = zona(o)
        o["x"], o["y"] = round(max(20, o["x"] - max(0, x2 - (W - 20)))), round(max(12, o["y"] - max(0, y2 - (H - 12))))


def acomoda(pasos, hay=()):
    """Mete todo en el lienzo y separa los textos y las figuras que quedaron encima de otros. hay: lo que ya estaba dibujado."""
    firmes = [(o["op"], zona(o)) for o in hay if o["op"] == "texto" or o["op"] in _FIG]
    out = []
    for p in pasos:
        ops = []
        for o in p["dibuja"]:
            o = json.loads(json.dumps(o))
            _adentro(o)
            if o["op"] == "texto" or o["op"] in _FIG:
                def libre(z, o=o):
                    return not any(_choca(z, f) for k, f in firmes if not (o["op"] == "texto" and k in ("plano", "poligono")))
                if not libre(zona(o)):
                    x0, y0, mejor = o["x"], o["y"], None
                    for dy in range(-880, 881, 20):
                        for dx in (0, 120, -120, 260, -260, 420, -420, 640, -640, 900, -900):
                            q = {**o, "x": x0 + dx, "y": y0 + dy}
                            z = zona(q)
                            if z[0] >= 12 and z[1] >= 8 and z[2] <= W - 8 and z[3] <= H - 8 and (mejor is None or abs(dx) + abs(dy) * 1.3 < mejor[0]) and libre(z):
                                mejor = (abs(dx) + abs(dy) * 1.3, x0 + dx, y0 + dy)
                    if mejor:
                        o["x"], o["y"] = mejor[1], mejor[2]
                firmes.append((o["op"], zona(o)))
            ops.append(o)
        out.append({"di": p["di"], "dibuja": ops})
    return out


def espacio(hay):
    """El rectángulo libre más grande, en palabras para la IA; "" si ya no cabe nada."""
    zs, mejor = [zona(o) for o in hay], (0, None)
    xs, ys = range(0, W + 1, 100), range(0, H + 1, 75)
    for x1 in xs:
        for y1 in ys:
            for x2 in range(x1 + 400, W + 1, 200):
                for y2 in range(y1 + 150, H + 1, 75):
                    a = (x2 - x1) * (y2 - y1)
                    if a > mejor[0] and not any(min(x2, z[2]) > max(x1, z[0]) and min(y2, z[3]) > max(y1, z[1]) for z in zs):
                        mejor = (a, (x1, y1, x2, y2))
    z = mejor[1]
    return f"x de {z[0] + 20} a {z[2] - 20}, y de {z[1] + 15} a {z[3] - 15}" if z else ""


_FR = re.compile(r"(?<![\d/])(\d{1,3})\s*/\s*(\d{1,3})(?![\d/])")


def fallas(pasos):
    """Lo que se puede comprobar sin la IA: cuentas falsas y fracciones dibujadas que no son las que se nombran."""
    out = []
    for i, p in enumerate(pasos, 1):
        textos = [o["t"] for o in p["dibuja"] if o["op"] == "texto"]
        fr = [(int(a), int(b)) for t in [p["di"], *textos] for a, b in _FR.findall(t) if int(b)]
        for o in p["dibuja"]:
            if o["op"] in ("barra", "pastel"):
                k, n = o["llenas"], o["partes"]
                if k > n:
                    out.append(f"paso {i}: una figura de {n} partes no puede tener {k} pintadas")
                elif fr and not any(k * b == a * n or (k in (0, n) and (b == n or a == n)) or (k == 1 and b == n) for a, b in fr):
                    out.append(f"paso {i}: el dibujo muestra {k}/{n}, pero se habla de " + ", ".join(f"{a}/{b}" for a, b in fr[:3]))
            elif o["op"] == "plano" and o["f"]:
                try:
                    if not any(y is not None for _x, y in PZ.sample(o["f"], o["desde"], o["hasta"], 40)):
                        raise ValueError
                except Exception:                          # noqa: BLE001
                    out.append(f"paso {i}: no se puede graficar «{o['f']}»")
        for t in textos:
            s = t.replace("×", "*").replace("·", "*").replace("÷", "/").replace("−", "-").replace(",", ".")
            if s.count("=") >= 1 and re.fullmatch(r"[\d\s+\-*/().=^]+", s):
                ps = [x.strip() for x in s.split("=")]
                for a, b in zip(ps, ps[1:]):
                    if a and b and PZ.verify({"tipo": "igualdad", "plano": f"{a} = {b}"})["ok"] is False:
                        out.append(f"paso {i}: «{t}» no es cierto")
                        break
    return out


# ---------------------------------------------------------------- de figuras a trazos
def _circ(x, y, rx, ry=None, a=0.0, b=2 * math.pi, n=44):
    ry = rx if ry is None else ry
    return [[x + rx * math.cos(a + (b - a) * i / n), y + ry * math.sin(a + (b - a) * i / n)] for i in range(n + 1)]


def _rect(x, y, w, h):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h], [x, y]]


def _tx(t, x, y, tam, c):
    return {"c": c, "w": 3, "p": [[x, y]], "t": str(t), "s": tam}


def trazos(o):
    """→ [{"c", "w", "p" (en 1600×900), "t" y "s" si es texto}]"""
    c, k, y2 = PZ.COLORS[o["color"]], o["op"], PZ.COLORS["amarillo"]
    bl = PZ.COLORS["blanco"]

    def L(p, w=4, col=c):
        return {"c": col, "w": w, "p": p}
    if k == "texto":
        return [_tx(o["t"], o["x"], o["y"], o["tam"], c)]
    if k == "linea":
        return [L([[o["x1"], o["y1"]], [(o["x1"] + o["x2"]) / 2, (o["y1"] + o["y2"]) / 2], [o["x2"], o["y2"]]])]
    if k == "flecha":
        a = math.atan2(o["y2"] - o["y1"], o["x2"] - o["x1"])
        pt = [[o["x2"] - 26 * math.cos(a + s), o["y2"] - 26 * math.sin(a + s)] for s in (0.5, -0.5)]
        return [L([[o["x1"], o["y1"]], [o["x2"], o["y2"]]]), L([pt[0], [o["x2"], o["y2"]], pt[1]])]
    if k == "caja":
        return [L(_rect(o["x"], o["y"], o["w"], o["h"]))]
    if k == "circulo":
        return [L(_circ(o["x"], o["y"], o["r"]))]
    if k == "encierra":
        return [L(_circ(o["x"] + o["w"] / 2, o["y"] + o["h"] / 2, o["w"] / 2 + 14, o["h"] / 2 + 12, -2.2, 4.3), 5)]
    if k == "trazo":
        return [L(o["p"])]
    if k == "poligono":
        return [L([[o["x"] + o["r"] * math.sin(2 * math.pi * i / o["lados"]), o["y"] - o["r"] * math.cos(2 * math.pi * i / o["lados"])] for i in range(o["lados"] + 1)])]
    if k == "barra":
        n, m = o["partes"], min(o["llenas"], o["partes"])
        q = o["w"] / n
        out = []
        for i in range(m):                                 # relleno: rayas a mano, dentro de cada parte
            x, p, s = o["x"] + i * q, [], max(9, q / 14)
            for j in range(int(q / s) + 1):
                xx = min(x + q - 5, x + 5 + j * s)
                p += [[xx, o["y"] + (6 if j % 2 else o["h"] - 6)], [xx, o["y"] + (o["h"] - 6 if j % 2 else 6)]]
            out.append(L(p, 5))
        return out + [L(_rect(o["x"], o["y"], o["w"], o["h"]), 4, bl)] + [L([[o["x"] + i * q, o["y"]], [o["x"] + i * q, o["y"] + o["h"]]], 3, bl) for i in range(1, n)]
    if k == "pastel":
        n, m, a0 = o["partes"], min(o["llenas"], o["partes"]), -math.pi / 2
        out = []
        for i in range(m):
            p, r = [], 12
            while r < o["r"] - 5:
                arco = _circ(o["x"], o["y"], r, None, a0 + 2 * math.pi * i / n + min(.25, 6 / r), a0 + 2 * math.pi * (i + 1) / n - min(.25, 6 / r), 12)
                p += arco if (len(p) // 13) % 2 == 0 else arco[::-1]
                r += 9
            out.append(L(p, 5))
        rayos = [L([[o["x"], o["y"]], [o["x"] + o["r"] * math.cos(a0 + 2 * math.pi * i / n), o["y"] + o["r"] * math.sin(a0 + 2 * math.pi * i / n)]], 3, bl) for i in range(n if n > 1 else 0)]
        return out + [L(_circ(o["x"], o["y"], o["r"]), 4, bl)] + rayos
    if k == "recta":
        a, b, q = o["desde"], o["hasta"], o["w"] / (o["hasta"] - o["desde"])
        out = [L([[o["x"], o["y"]], [o["x"] + o["w"], o["y"]]], 4, bl)]
        paso = max(1, math.ceil((b - a) * 46 / o["w"]))
        for i in range(a, b + 1):
            x = o["x"] + (i - a) * q
            out.append(L([[x, o["y"] - 10], [x, o["y"] + 10]], 3, bl))
            if (i - a) % paso == 0:
                out.append(_tx(i, x - len(str(i)) * 8, o["y"] + 16, 28, bl))
        return out + [L(_circ(o["x"] + (m - a) * q, o["y"], 9, None, 0, 4 * math.pi, 30), 8, y2) for m in o["marcas"]]
    # plano cartesiano: los ejes pasan por el cero si se ve
    a, b, out = o["desde"], o["hasta"], []
    try:
        pts = PZ.sample(o["f"], a, b, 120) if o["f"] else []
    except Exception:                                      # noqa: BLE001
        pts = []
    ys = [y for _x, y in pts if y is not None and abs(y) < 200]
    lo, hi = min([0, *ys]), max([0, *ys])
    if hi - lo < 1:
        lo, hi = lo - 5, hi + 5
    hi, lo = hi + (hi - lo) * .08, lo - (hi - lo) * .08

    def X(v):
        return o["x"] + (v - a) / (b - a) * o["w"]

    def Y(v):
        return o["y"] + o["h"] - (v - lo) / (hi - lo) * o["h"]
    out += [L([[o["x"], Y(0)], [o["x"] + o["w"], Y(0)]], 3, bl), L([[X(max(a, min(b, 0))), o["y"]], [X(max(a, min(b, 0))), o["y"] + o["h"]]], 3, bl)]
    s = max(1, math.ceil((b - a) * 48 / o["w"]))
    for i in range(math.ceil(a), math.floor(b) + 1):
        if i and i % s == 0:
            out += [L([[X(i), Y(0) - 6], [X(i), Y(0) + 6]], 2, bl), _tx(i, X(i) - len(str(i)) * 6, min(Y(0) + 8, o["y"] + o["h"] - 26), 22, bl)]
    tr = []
    for x, y in [*pts, (0, None)]:
        if y is not None and lo <= y <= hi:
            tr.append([X(x), Y(y)])
        else:
            if len(tr) > 1:
                out.append(L(tr, 5, c))
            tr = []
    return out


def normal(t):
    """Un trazo en 1600×900 → en proporción de 0 a 1, que es lo que guarda la pizarra."""
    return {**t, "p": [[round(p[0] / W, 4), round(p[1] / H, 4)] for p in t["p"]]}


# ---------------------------------------------------------------- lo que se dice
_J = r"^(?:jarvis )?(?:por favor )?"
_V = r"(?:explica|explicame|explicanos|explicales|ensena|ensename|ensenanos|ensenales|muestra|muestrame|muestranos|muestrales|dibuja|dibujame|dibujanos|dibujales|resuelve|resuelveme|resuelvenos|demuestra|demuestrame)"
_P1 = re.compile(_J + rf"{_V} (?P<x>.{{3,160}}?) (?:en|usando|con) (?:la |mi )?pizarra(?P<y> (?:para|a) .{{3,60}})?$")
_P2 = re.compile(_J + rf"(?:{_V} (?:en|usando|con) (?:la |mi )?pizarra|usa la pizarra para (?:explicar(?:me|nos|les)?|ensenar(?:me|nos|les)?|mostrar(?:me|nos|les)?|resolver)|(?:explica|explicame|explicanos|explicales) (?:dibujando|mientras dibujas)) (?P<x>.{{3,200}})$")
_NIV = re.compile(r"^(?P<x>.+?) (?:para|a) (?P<n>(?:(?:mis |los |las |unos )?(?:estudiantes|ninos|ninas|alumnos) (?:de|del) .+|(?:grado |el grado )?(?:primero|segundo|tercero|cuarto|quinto|sexto|septimo|octavo|noveno|decimo|once|undecimo|preescolar|transicion|\d{1,2}(?: ?[a-f])?)|un nino.*|una nina.*|principiantes|primaria|bachillerato|secundaria))$")
_NO = re.compile(r"^(?:la|lo que (?:escribi|dibuje)|lo escrito|el qr|a los estudiantes)$")


def pide(texto):
    """«explícame las fracciones en la pizarra para séptimo» → (tema, nivel) o None"""
    n = MN.norm(re.sub(r"[¿?¡!]", " ", str(texto)))
    m = _P1.match(n) or _P2.match(n)
    if not m or _NO.match(m.group("x").strip()):
        return None
    x = (m.group("x") + (m.groupdict().get("y") or "")).strip()
    v = _NIV.match(x)
    tema, nivel = (v.group("x"), v.group("n")) if v else (x, "")
    return _original(texto, tema), nivel


def _original(texto, n):
    ws = re.sub(r"[¿?¡!]", " ", str(texto)).split()
    for i in range(len(ws)):
        for j in range(len(ws), i, -1):
            if MN.norm(" ".join(ws[i:j])) == n:
                return " ".join(ws[i:j]).strip(" .,;:«»\"")
    return n


_CTL = (("para", re.compile(_J + r"(?:para|deten|termina|cierra|cancela|quita) la (?:explicacion|leccion)$|" + _J + r"(?:ya no expliques mas|deja de explicar)$")),
        ("sigue", re.compile(_J + r"(?:sigue|continua|prosigue|dale)(?: (?:explicando|con la explicacion|la explicacion|con la leccion))?$")),
        ("pausa", re.compile(_J + r"(?:pausa|espera|un momento|pon pausa|pausa la explicacion|espera un momento)$")),
        ("repite", re.compile(_J + r"(?:repite|repiteme|vuelve a explicar|explica otra vez)(?: (?:eso|ese paso|el paso|el ultimo paso|lo ultimo))?$")),
        ("lento", re.compile(_J + r"(?:mas despacio|mas lento|ve mas despacio|habla mas despacio)$")))
_PREG = re.compile(r"^\s*(?:jarvis[, ]+)?(?:(?:tengo |hay )?(?:una? )?(?:pregunta|duda))\s*[:,.]?\s*(.{4,300})$", re.I)
_DUDA = re.compile(_J + r"(?:no (?:entendi|entiendo|comprendo|me quedo claro)\b.*|(?:me )?(?:puedes|das|da|muestrame) (?:poner |dar )?otro ejemplo.*|otro ejemplo.*)$")
_SUELTA = re.compile(_J + r"(?:y )?(?:por que|porque|como|que pasa si|que pasaria si|de donde|cual|cuales|cuanto|cuantos|cuando|para que|y si|que es|que significa|que son|eso)\b.{3,}")


def en_leccion(texto, explicando):
    """Mientras se explica: → ("para" | "sigue" | "pausa" | "repite" | "lento", "") · ("pregunta", texto) · None"""
    n = MN.norm(re.sub(r"[¿?¡!]", " ", str(texto)))
    for k, rx in _CTL:
        if rx.match(n):
            return (k, "") if explicando else None
    m = _PREG.match(str(texto))
    if m:
        return "pregunta", m.group(1).strip()
    if re.search(r"\b(?:clima|hora es|dolar|volumen|agenda|correo|mensajes?|temperatura|noticias)\b", n):
        return None                                         # eso es para Jarvis, no para el profesor
    if _DUDA.match(n) or explicando and _SUELTA.match(n) and len(n.split()) >= 3:
        return "pregunta", str(texto).strip()
    return None


__all__ = ["W", "H", "prompt", "prompt_pregunta", "prompt_revisa", "lee", "cambia", "acomoda", "espacio", "fallas", "trazos", "normal", "zona", "pide", "en_leccion"]
