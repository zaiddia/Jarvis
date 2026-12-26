"""12.128: historietas para clase. Lógica pura: el guion, lo que se le pide al dibujante y la página armada.

Los textos los escribe Jarvis encima del dibujo (los generadores de imágenes escriben mal), así salen sin errores y se pueden corregir
sin volver a dibujar. Sin generador de imágenes, las viñetas salen en blanco para que las dibujen los estudiantes.
"""
import os
import re
import unicodedata

MIN_V, MAX_V = 3, 8
ESTILO = ("Estilo: historieta escolar latinoamericana, contornos definidos, colores planos y vivos, expresiones claras, apta para niños y adolescentes. SIN NINGÚN texto, letra, número, "
          "letrero ni globo de diálogo en el dibujo. Los personajes van en la mitad de abajo; el tercio de arriba queda despejado (cielo, pared o fondo liso).")
_NUM = {"tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8}
_PIDE = re.compile(r"^(?:jarvis )?(?:haz(?:me|les)?|crea(?:me)?|dibuja(?:me)?|genera(?:me)?|arma(?:me)?|prepara(?:me)?|quiero|necesito) (?:una? |el )?(?:nuev[ao] )?(?:historieta|comic|tira comica|tebeo)\b(.*)$")
_FINAL = re.compile(r"\b(?:historieta|c[oó]mic|tira c[oó]mica|tebeo)\b(.*)$", re.I | re.S)


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def pedido(text):
    """«haz una historieta de 6 viñetas sobre fracciones para 7A» → {"tema", "n", "curso", "blanco"} o None."""
    t = norm(text)
    if not _PIDE.match(t):
        return None
    r = _FINAL.search(str(text)).group(1)
    m = re.search(r"\b(\d{1,2}|tres|cuatro|cinco|seis|siete|ocho)\s+(?:vi[ñn]etas|cuadros|escenas|paneles)\b", r, re.I)
    n = (int(m.group(1)) if m.group(1).isdigit() else _NUM[m.group(1).lower()]) if m else 6
    if m:
        r = r.replace(m.group(0), " ")
    blanco = bool(re.search(r"\b(?:para (?:que (?:l[aeo]s? |los estudiantes )?)?(?:dibuj\w+|complet\w+|colore\w+)|en blanco|sin dibujos)\b", norm(r)))
    r = re.sub(r"\b(?:para\s+(?:que\s+(?:l[aeo]s?\s+|los\s+estudiantes\s+)?)?(?:dibuj\w+|complet\w+|colore\w+)(?:\s+los\s+estudiantes)?|en\s+blanco|sin\s+dibujos)\b", " ", r, flags=re.I)
    c = re.search(r"\b(?:para|de|con)\s+(?:(?:el|los\s+de)\s+)?(?:grado\s+)?(\d{1,2}(?:\s*[-°]?\s*[A-Fa-f]\b|\s*°)?|transici[oó]n|primaria|bachillerato)\s*$", r.strip(" .!?"), re.I)
    curso = ""
    if c:
        curso, r = c.group(1).strip(), r.strip(" .!?")[:c.start()]
    r = re.sub(r"^(?:\s|,|:|\bcon\b|\bde\b|\bsobre\b|\bacerca de\b|\bpara explicar\b|\bque explique\b|\bpara ense[ñn]ar\b)+", "", r.strip(" .,:"), flags=re.I).strip(" .,:")
    return {"tema": r, "n": max(MIN_V, min(MAX_V, n)), "curso": curso, "blanco": blanco}


def guion_prompt(tema, n, curso=""):
    return f"""Eres guionista de historietas educativas para colegios de Colombia. Escribe una de exactamente {n} viñetas sobre: «{tema}»{f' para {curso}' if curso else ''}.
Que tenga una historia pequeña (un problema, un intento con el error típico de los estudiantes, el descubrimiento y un cierre con una pregunta para el lector), humor sano y el contenido correcto: \
resuelve tú cada cuenta y revisa cada dato antes de escribirlo.
Responde SOLO JSON:
{{"titulo": "corto", "personajes": [{{"nombre": "Luna", "aspecto": "niña de 12 años, piel morena, trenzas negras, saco verde y tenis rojos"}}],
"vinetas": [{{"escena": "lo que se ve: lugar, quién está y qué hace (sin letras)", "cartela": "narración corta o vacío", "globos": [{{"quien": "Luna", "texto": "lo que dice", "piensa": false}}]}}],
"idea": "la idea clave en una frase", "pregunta": "una pregunta para el lector", "respuesta": "la respuesta"}}
Reglas: 2 o 3 personajes inventados, con aspecto detallado que no cambia; nada de marcas ni personajes conocidos ni personas reales. Máximo 2 globos por viñeta y 90 letras por globo; \
cartela de máximo 80 letras. Las fracciones y fórmulas en texto simple: 3/4, x², H₂O."""


def _t(s, n):
    s = re.sub(r"\s+", " ", re.sub(r"[*_`#$]", "", str(s or ""))).strip()
    return s if len(s) <= n else s[:n - 1].rsplit(" ", 1)[0] + "…"


def limpiar(d, n, tema=""):
    """El guion revisado, o None si no sirve."""
    if not isinstance(d, dict) or not isinstance(d.get("vinetas"), list):
        return None
    per = [{"nombre": _t(p.get("nombre"), 30), "aspecto": _t(p.get("aspecto"), 260)} for p in d.get("personajes") or [] if isinstance(p, dict) and p.get("nombre")][:4]
    vs = []
    for v in d["vinetas"][:n]:
        if not isinstance(v, dict):
            continue
        gs = [{"quien": _t(g.get("quien"), 30), "texto": _t(g.get("texto"), 130), "piensa": g.get("piensa") is True} for g in v.get("globos") or [] if isinstance(g, dict) and str(g.get("texto") or "").strip()][:2]
        if v.get("escena") or gs:
            vs.append({"escena": _t(v.get("escena"), 500), "cartela": _t(v.get("cartela"), 120), "globos": gs, "img": ""})
    if len(vs) < min(n, MIN_V):
        return None
    return {"titulo": _t(d.get("titulo") or tema, 70), "tema": tema, "personajes": per, "vinetas": vs, "idea": _t(d.get("idea"), 220), "pregunta": _t(d.get("pregunta"), 220), "respuesta": _t(d.get("respuesta"), 220)}


def dibujo_prompt(h, i):
    v = h["vinetas"][i]
    t = norm(v["escena"] + " " + " ".join(g["quien"] for g in v["globos"]))
    per = [p for p in h["personajes"] if set(norm(p["nombre"]).split()) & set(t.split())] or h["personajes"][:2]
    return (f"Una sola viñeta de historieta (un único cuadro, sin divisiones). Escena: {v['escena']} Personajes, siempre con este mismo aspecto: " +
            "; ".join(f"{p['nombre']}: {p['aspecto']}" for p in per) + f". {ESTILO}")


# ============================================================================ LA PÁGINA
_FUENTES = {"negrita": ("comicbd.ttf", "segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"), "normal": ("comic.ttf", "segoeui.ttf", "arial.ttf", "DejaVuSans.ttf")}
AN, AL, MARGEN, HUECO = 1275, 1650, 60, 22                      # carta a 150 puntos por pulgada


def fuente(tam, cual="normal"):
    from PIL import ImageFont
    for d in ("C:/Windows/Fonts/", "/usr/share/fonts/truetype/dejavu/", ""):
        for n in _FUENTES[cual]:
            try:
                return ImageFont.truetype(d + n, tam)
            except OSError:
                continue
    return ImageFont.load_default(tam)


def renglones(d, texto, f, ancho):
    out, linea = [], ""
    for w in str(texto).split():
        while d.textlength(w, font=f) > ancho and len(w) > 4:    # una palabra más ancha que el globo
            k = max(3, int(len(w) * ancho / d.textlength(w, font=f)) - 1)
            out += [x for x in (linea,) if x] + [w[:k] + "-"]
            linea, w = "", w[k:]
        p = f"{linea} {w}".strip()
        if linea and d.textlength(p, font=f) > ancho:
            out.append(linea)
            linea = w
        else:
            linea = p
    return out + [linea] if linea else out


def _ajusta(d, texto, ancho, alto, cual="normal", desde=25, hasta=15):
    """El tamaño de letra más grande que cabe. → (fuente, renglones, alto de renglón)"""
    for tam in range(desde, hasta - 1, -1):
        f = fuente(tam, cual)
        ls, h = renglones(d, texto, f, ancho), int(tam * 1.28)
        if len(ls) * h <= alto:
            break
    return f, ls, h


def _recorta(im, w, h):
    from PIL import Image
    k = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
    x = (im.width - w) // 2                                      # se recorta por abajo: arriba está el espacio para los globos
    return im.crop((x, 0, x + w, h))


def _globo(d, caja, texto, quien, lado, piensa, alto_max):
    """Un globo arriba de la viñeta, con la cola hacia quien habla. → dónde termina"""
    x0, y0, x1 = caja
    f, ls, h = _ajusta(d, texto, x1 - x0 - 34, alto_max - 44)
    fq = fuente(14, "negrita")
    alto = len(ls) * h + 22 + (17 if quien else 0)
    an = max([d.textlength(s, font=f) for s in ls] + [d.textlength(quien, font=fq)]) + 34
    if lado == 0:
        x1 = min(x1, int(x0 + an))
    else:
        x0 = max(x0, int(x1 - an))
    y1 = y0 + alto
    cx = x0 + (x1 - x0) * (0.3 if lado == 0 else 0.7)
    if piensa:
        d.rounded_rectangle((x0, y0, x1, y1), 24, fill="white", outline="black", width=3)
        for k, r in ((8, 7), (22, 5)):
            d.ellipse((cx - r + k / 2, y1 + k - r, cx + r + k / 2, y1 + k + r), fill="white", outline="black", width=2)
    else:
        q = [(cx - 11, y1 - 2), (cx + 11, y1 - 2), (cx + (16 if lado else -16), y1 + 26)]
        d.polygon(q, fill="white", outline="black", width=3)
        d.rounded_rectangle((x0, y0, x1, y1), 18, fill="white", outline="black", width=3)
        d.polygon([(q[0][0] + 3, y1 - 4), (q[1][0] - 3, y1 - 4), (cx + (2 if lado else -2), y1 + 5)], fill="white")
    y = y0 + 10
    if quien:
        d.text(((x0 + x1) / 2, y + 7), quien, font=fq, fill="#8a3b00", anchor="mm")
        y += 17
    for s in ls:
        d.text(((x0 + x1) / 2, y + h / 2), s, font=f, fill="black", anchor="mm")
        y += h
    return y1 + 28


def vineta(v, w, h, n):
    """Una viñeta terminada (imagen PIL)."""
    from PIL import Image, ImageDraw
    ok = bool(v.get("img")) and os.path.isfile(v["img"])
    base = Image.new("RGB", (w, h), "white")
    if ok:
        with Image.open(v["img"]) as im:
            base = _recorta(im.convert("RGB"), w, h)
    d = ImageDraw.Draw(base)
    y = 0
    if v["cartela"]:
        f, ls, lh = _ajusta(d, v["cartela"], w - 28, 74, "normal", 21, 14)
        y = len(ls) * lh + 14
        d.rectangle((0, 0, w, y), fill="#fff3b0", outline="black", width=3)
        for i, s in enumerate(ls):
            d.text((14, 7 + i * lh), s, font=f, fill="black")
    y += 14
    tope = h * 0.62 - y
    for i, g in enumerate(v["globos"]):
        lado = i % 2
        caja = (14, y, w - 60) if lado == 0 else (60, y, w - 14)
        y = _globo(d, caja, g["texto"], g["quien"], lado, g["piensa"], max(80, tope / len(v["globos"])))
    if not ok and v["escena"]:                                    # para dibujar: la escena, en pequeño y abajo
        f, ls, lh = _ajusta(d, "Dibuja: " + v["escena"], w - 90, 92, "normal", 16, 12)
        for i, s in enumerate(ls[:6]):
            d.text((20, h - 12 - (len(ls[:6]) - i) * lh), s, font=f, fill="#6b6b6b")
    d.rectangle((0, 0, w - 1, h - 1), outline="black", width=4)
    d.ellipse((w - 36, h - 36, w - 8, h - 8), fill="white", outline="black", width=2)
    d.text((w - 22, h - 22), str(n), font=fuente(15, "negrita"), fill="black", anchor="mm")
    return base


def paginas(h):
    """La historieta en hojas tamaño carta (máximo 6 viñetas por hoja). → [imágenes PIL]"""
    from PIL import Image, ImageDraw
    vs = h["vinetas"]
    grupos = [vs] if len(vs) <= 6 else [vs[:4], vs[4:]]
    out, n = [], 0
    for p, g in enumerate(grupos):
        ultima = p == len(grupos) - 1
        im = Image.new("RGB", (AN, AL), "white")
        d = ImageDraw.Draw(im)
        y0 = MARGEN
        if p == 0:
            f, ls, lh = _ajusta(d, h["titulo"], AN - 2 * MARGEN, 110, "negrita", 50, 30)
            for i, s in enumerate(ls):
                d.text((AN / 2, y0 + lh / 2 + i * lh), s, font=f, fill="#1b2a49", anchor="mm")
            y0 += len(ls) * lh + 14
        pie = []
        if ultima:
            for k, t in (("Idea clave", h["idea"]), ("Para pensar", h["pregunta"])):
                if t:
                    pie += renglones(d, f"{k}: {t}", fuente(23), AN - 2 * MARGEN - 40)
        y1 = AL - MARGEN - (len(pie) * 31 + 40 if pie else 0)
        filas = [g[i:i + 2] for i in range(0, len(g), 2)]
        alto = (y1 - y0 - HUECO * (len(filas) - 1)) // len(filas)
        alto = min(alto, 640)
        for r, fila in enumerate(filas):
            an = (AN - 2 * MARGEN - HUECO * (len(fila) - 1)) // len(fila)
            for c, v in enumerate(fila):
                n += 1
                im.paste(vineta(v, an, alto, n), (MARGEN + c * (an + HUECO), y0 + r * (alto + HUECO)))
        if pie:
            yp = y0 + len(filas) * (alto + HUECO)
            d.rounded_rectangle((MARGEN, yp, AN - MARGEN, yp + len(pie) * 31 + 22), 14, fill="#eef4ff", outline="#1b2a49", width=2)
            for i, s in enumerate(pie):
                d.text((MARGEN + 20, yp + 11 + i * 31), s, font=fuente(23), fill="black")
        out.append(im)
    return out


def guardar(h, carpeta):
    """→ (pdf, [png])"""
    ps = paginas(h)
    os.makedirs(carpeta, exist_ok=True)
    base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", h["titulo"]).strip(" .")[:60] or "Historieta"
    if not h.get("base"):
        k, i = f"Historieta - {base}", 2
        while os.path.exists(os.path.join(carpeta, k + ".pdf")):
            k, i = f"Historieta - {base} ({i})", i + 1
        h["base"] = k
    pdf = os.path.join(carpeta, h["base"] + ".pdf")
    ps[0].save(pdf, "PDF", resolution=150, save_all=True, append_images=ps[1:])
    pngs = []
    for i, p in enumerate(ps):
        q = os.path.join(carpeta, h["base"] + (f" hoja {i + 1}" if len(ps) > 1 else "") + ".png")
        p.save(q)
        pngs.append(q)
    return pdf, pngs


# ============================================================================ CORREGIRLA
_V = r"(?:la\s+)?(?:vi[ñn]eta|cuadro|escena)\s+(?:n[uú]mero\s+)?(\d{1,2}|uno|una|dos|tres|cuatro|cinco|seis|siete|ocho)"
_TXT = re.compile(rf"^\W*(?:jarvis\W+)?(?:cambia|corrige|pon)(?:le)?\s+(?:el\s+)?(?:texto|di[aá]logo|globo)\s*(?:(1|2|uno|dos)\s+)?(?:de|en|a)\s+{_V}\s*(?::|,|\bpor\b|\ba\b|\bque\s+diga\b)+\s*(.+)$", re.I)
_DICE = re.compile(rf"^\W*(?:jarvis\W+)?(?:que\s+)?(?:en\s+)?{_V}\s*,?\s*(?:que\s+)?diga(?:n)?\s*:?\s+(.+)$", re.I)
_DIB = re.compile(rf"^\W*(?:jarvis\W+)?(?:cambia|repite|vuelve\s+a\s+(?:dibujar|hacer)|rehaz|redibuja)\s+(?:el\s+dibujo\s+(?:de|en)\s+)?{_V}\s*(?::|,|\bcon\b|\bque\b)*\s*(.*)$", re.I)
_UN = {"uno": 1, "una": 1, "dos": 2, **_NUM}


def _n(x):
    return int(x) if str(x).isdigit() else _UN.get(str(x).lower(), 0)


def correccion(text):
    """→ ("texto", viñeta, globo, nuevo) · ("dibujo", viñeta, indicación) · None."""
    s = str(text or "").strip()
    m = _TXT.match(s)
    if m:
        return "texto", _n(m.group(2)), _n(m.group(1) or 1), m.group(3).strip(" «»\"")
    m = _DICE.match(s)
    if m:
        return "texto", _n(m.group(1)), 1, m.group(2).strip(" «»\"")
    m = _DIB.match(s)
    if m:
        return "dibujo", _n(m.group(1)), m.group(2).strip(" .")
    return None
