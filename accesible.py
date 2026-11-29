"""12.77: revisión de accesibilidad del material. Lógica pura.

Antes de imprimir: letra demasiado pequeña, texto en colores claros (se pierde en fotocopia en blanco y negro), frases
demasiado largas para el grado e imágenes sin descripción. Arregla sola la letra pequeña y los colores claros, y puede
hacer una versión de «lectura fácil» (frases cortas, letra grande, una idea por línea) para estudiantes con PIAR.
"""
import re

MIN_PT = 10.0
LIGHT = 0.62                  # luminosidad desde la que un color se pierde en fotocopia


def max_words(grade):
    """Palabras por frase que se leen bien según el grado (1° a 11°)."""
    m = re.search(r"\d+", str(grade or ""))
    g = int(m.group(0)) if m else 6
    return 12 if g <= 3 else 16 if g <= 5 else 22 if g <= 9 else 28


def luminance(hex6):
    try:
        r, g, b = (int(str(hex6)[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except (ValueError, TypeError):
        return 0.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def sentences(text):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?¿¡:;])\s+(?=[A-ZÁÉÍÓÚÑ¿¡0-9])", t) if len(s.split()) >= 3]


def long_sentences(text, grade):
    lim = max_words(grade)
    return [s for s in sentences(text) if len(s.split()) > lim]


def analyze_docx(path, grade=""):
    """→ dict: letra_min, pequenas (cuántos trozos < 10 pt), claros, largas [frases], imagenes_sin_texto, palabras."""
    from docx import Document
    doc = Document(path)
    base = None
    try:
        base = doc.styles["Normal"].font.size.pt if doc.styles["Normal"].font.size else 11.0
    except (KeyError, AttributeError):
        base = 11.0
    small = light = 0
    sizes = []
    texts = []

    def runs_of(paragraphs):
        for p in paragraphs:
            texts.append(p.text)
            for r in p.runs:
                yield p, r
    paras = list(doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                paras += cell.paragraphs
    for p, r in runs_of(paras):
        if not r.text.strip():
            continue
        sz = r.font.size.pt if r.font.size else (p.style.font.size.pt if p.style is not None and p.style.font.size else base)
        sizes.append(sz)
        if sz < MIN_PT:
            small += 1
        col = r.font.color.rgb if r.font.color is not None and r.font.color.type is not None else None
        if col is not None and luminance(str(col)) > LIGHT:
            light += 1
    imgs = 0
    for shape in doc.inline_shapes:
        try:
            descr = shape._inline.docPr.get("descr") or ""
        except AttributeError:
            descr = ""
        imgs += 0 if descr.strip() else 1
    text = "\n".join(texts)
    return {"letra_min": min(sizes) if sizes else base, "pequenas": small, "claros": light,
            "largas": long_sentences(text, grade)[:8], "imagenes_sin_texto": imgs, "palabras": len(text.split()),
            "grado": str(grade or "")}


def report(a):
    """Lo que encontró, en frases cortas. [] si todo está bien."""
    out = []
    if a["pequenas"]:
        out.append(f"{a['pequenas']} partes con letra menor de {MIN_PT:.0f} puntos (la más pequeña, {a['letra_min']:.0f})")
    if a["claros"]:
        out.append(f"{a['claros']} partes en colores claros que se pierden en fotocopia")
    if a["largas"]:
        out.append(f"{len(a['largas'])} frases largas para {a['grado'] + '°' if a['grado'] else 'el grado'} (más de "
                   f"{max_words(a['grado'])} palabras), por ejemplo: «{a['largas'][0][:90]}…»")
    if a["imagenes_sin_texto"]:
        out.append(f"{a['imagenes_sin_texto']} imágenes sin descripción (un lector de pantalla no sabría qué muestran)")
    return out


def fix_docx(path, out_path):
    """Sube la letra pequeña a 11 y oscurece los colores claros. → cuántos trozos arregló."""
    from docx import Document
    from docx.shared import Pt, RGBColor
    doc = Document(path)
    paras = list(doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                paras += cell.paragraphs
    n = 0
    for p in paras:
        for r in p.runs:
            if not r.text.strip():
                continue
            if r.font.size is not None and r.font.size.pt < MIN_PT:
                r.font.size = Pt(11)
                n += 1
            if r.font.color is not None and r.font.color.type is not None and luminance(str(r.font.color.rgb)) > LIGHT:
                r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                n += 1
    doc.save(out_path)
    return n


def easy_prompt(text, grade=""):
    return ("Reescribe este material en «lectura fácil» para un estudiante" + (f" de {grade}°" if grade else "") +
            " con dificultades de lectura (PIAR): frases cortas (máximo 10 palabras), una idea por línea, palabras sencillas, "
            "instrucciones numeradas de una en una, sin perder ningún contenido, pregunta ni dato. Mantén las preguntas con "
            "sus opciones. Responde SOLO JSON: {\"titulo\": \"...\", \"bloques\": [{\"tipo\": \"titulo\"|\"texto\"|\"paso\"|"
            "\"pregunta\", \"texto\": \"...\", \"opciones\": [\"...\"]}]}.\n\nMaterial:\n" + str(text)[:20000])


def easy_validate(d):
    d = d if isinstance(d, dict) else {}
    out = []
    for b in d.get("bloques") or []:
        if isinstance(b, dict) and str(b.get("texto") or "").strip():
            tipo = b.get("tipo") if b.get("tipo") in ("titulo", "texto", "paso", "pregunta") else "texto"
            out.append({"tipo": tipo, "texto": str(b["texto"]).strip()[:600],
                        "opciones": [str(o).strip()[:200] for o in (b.get("opciones") or []) if str(o).strip()][:6]})
    if not out:
        raise ValueError("la IA no devolvió la versión de lectura fácil")
    return {"titulo": str(d.get("titulo") or "Lectura fácil").strip()[:120], "bloques": out[:200]}


def easy_docx(m, path):
    """La versión de lectura fácil: letra de 14, interlineado amplio, un paso por línea."""
    from docx import Document
    from docx.shared import Pt
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Arial"
    st.font.size = Pt(14)
    st.paragraph_format.line_spacing = 1.5
    st.paragraph_format.space_after = Pt(8)
    h = doc.add_paragraph()
    r = h.add_run(m["titulo"])
    r.bold, r.font.size = True, Pt(18)
    step = 0
    for b in m["bloques"]:
        if b["tipo"] == "titulo":
            p = doc.add_paragraph()
            rr = p.add_run(b["texto"])
            rr.bold, rr.font.size = True, Pt(16)
        elif b["tipo"] == "paso":
            step += 1
            doc.add_paragraph(f"{step}. {b['texto']}")
        elif b["tipo"] == "pregunta":
            p = doc.add_paragraph()
            p.add_run(b["texto"]).bold = True
            for i, o in enumerate(b["opciones"]):
                doc.add_paragraph(f"   {'abcdef'[i]}) {o}")
        else:
            doc.add_paragraph(b["texto"])
    doc.save(path)
    return path


__all__ = ["MIN_PT", "LIGHT", "max_words", "luminance", "sentences", "long_sentences", "analyze_docx", "report", "fix_docx",
           "easy_prompt", "easy_validate", "easy_docx"]
