"""12.103 (lógica pura): stickers y recortables sin fondo, y GIF animados cortos.

Quitar el fondo no depende de un modelo especial: se le pide al generador (cualquiera: Gemini, ChatGPT, FLUX, Qwen o el
del PC) que dibuje sobre un fondo liso, y aquí se borra ese fondo empezando por los bordes de la imagen. Lo blanco que
queda dentro del dibujo (los ojos, una nube) no se borra, porque no toca el borde. Con OpenCV (ya viene con Jarvis).
"""
import io
import re

from PIL import Image

LETTER = (2550, 3300)            # hoja carta a 300 ppp
MARGIN = 150


# ──────────────────────────────────────────────── quitar el fondo
def border_color(rgb):
    """(color del fondo, qué tanto del borde es de ese color: 0 a 1)."""
    import numpy as np
    h, w = rgb.shape[:2]
    k = max(2, min(h, w) // 200)
    edge = np.concatenate([rgb[:k].reshape(-1, 3), rgb[-k:].reshape(-1, 3), rgb[:, :k].reshape(-1, 3), rgb[:, -k:].reshape(-1, 3)])
    bg = np.median(edge, axis=0)
    near = np.abs(edge.astype(int) - bg.astype(int)).max(axis=1) <= 24
    return bg.astype(np.uint8), float(near.mean())


def remove_background(img, tol=26, min_flat=0.6):
    """PIL → PIL RGBA sin fondo, o None si el fondo no es liso (entonces no se puede así).
    Si la imagen ya trae transparencia de verdad, se deja tal cual."""
    import cv2                                     # pesado: solo al usarlo (Jarvis abre rápido)
    import numpy as np
    if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
        a = np.asarray(img.convert("RGBA"))[:, :, 3]
        if (a < 250).mean() > 0.05 and a[0].mean() < 128:
            return img.convert("RGBA")
    rgb = np.asarray(img.convert("RGB"))
    bg, flat = border_color(rgb)
    if flat < min_flat:
        return None
    dist = np.abs(rgb.astype(np.int16) - bg.astype(np.int16)).max(axis=2)
    close = (dist <= tol).astype(np.uint8)
    n, labels = cv2.connectedComponents(close, connectivity=4)
    edge_labels = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    edge_labels = [lb for lb in edge_labels if close[labels == lb].any()]
    background = np.isin(labels, edge_labels)
    alpha = np.where(background, 0, 255).astype(np.uint8)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))       # sin motas sueltas
    # borde suave: los píxeles casi del color del fondo, medio transparentes
    soft = np.clip((dist.astype(np.float32) - tol * 0.5) / (tol * 1.5), 0, 1)
    ring = cv2.dilate(255 - alpha, np.ones((3, 3), np.uint8)) & alpha
    alpha = np.where(ring > 0, (soft * 255).astype(np.uint8), alpha)
    if (alpha > 0).mean() < 0.002:
        return None
    return Image.fromarray(np.dstack([rgb, alpha]), "RGBA")


def split_pieces(rgba, min_frac=0.003, join_frac=0.02, pad=8):
    """Cada figura por separado (una hoja de stickers → un sticker por figura). Las partes cercanas (los anillos de
    Saturno, una etiqueta pegada) se juntan con su figura. → [PIL RGBA recortadas], de arriba a abajo e izquierda a derecha."""
    import cv2                                     # pesado: solo al usarlo (Jarvis abre rápido)
    import numpy as np
    arr = np.asarray(rgba)
    a = arr[:, :, 3]
    h, w = a.shape
    solid = (a > 40).astype(np.uint8)
    r = max(1, int(min(h, w) * join_frac))
    grown = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(grown, connectivity=8)
    out = []
    for i in range(1, n):
        mask = (labels == i) & (solid > 0)
        if mask.sum() < min_frac * h * w:
            continue
        ys, xs = np.nonzero(mask)
        y0, y1, x0, x1 = max(0, ys.min() - pad), min(h, ys.max() + pad + 1), max(0, xs.min() - pad), min(w, xs.max() + pad + 1)
        piece = arr[y0:y1, x0:x1].copy()
        keep = (labels[y0:y1, x0:x1] == i)
        piece[:, :, 3] = np.where(keep, piece[:, :, 3], 0)
        out.append(((y0 // max(1, h // 6), x0), Image.fromarray(piece, "RGBA")))
    out.sort(key=lambda t: t[0])
    return [p for _, p in out]


def cut_sheet(pieces, page=LETTER, margin=MARGIN, gap=90, line=True):
    """Hoja carta para imprimir y recortar: las figuras en filas, todas a una escala parecida, con una línea gris
    punteada alrededor para guiar la tijera. → PIL RGB."""
    import cv2                                     # pesado: solo al usarlo (Jarvis abre rápido)
    import numpy as np
    W, H = page
    sheet = Image.new("RGB", page, "white")
    if not pieces:
        return sheet
    n = len(pieces)
    cols = 1 if n == 1 else 2 if n <= 4 else 3 if n <= 9 else 4
    rows = (n + cols - 1) // cols
    cw, ch = (W - 2 * margin - gap * (cols - 1)) // cols, (H - 2 * margin - gap * (rows - 1)) // rows
    common = min(min(cw / p.width, ch / p.height) for p in pieces)         # una sola escala: guardan su tamaño relativo
    common = min(common, 3.0)                                                # y no se agrandan tanto que se vean borrosas
    for i, p in enumerate(pieces):
        s = common
        q = p.resize((max(1, int(p.width * s)), max(1, int(p.height * s))), Image.LANCZOS)
        cx, cy = margin + (i % cols) * (cw + gap) + (cw - q.width) // 2, margin + (i // cols) * (ch + gap) + (ch - q.height) // 2
        if line:
            a = np.asarray(q)[:, :, 3]
            pad = 24
            big = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad), np.uint8)
            big[pad:-pad, pad:-pad] = (a > 40).astype(np.uint8) * 255
            big = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29)))
            cnts, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            canvas = np.asarray(sheet).copy()
            for c in cnts:
                for j in range(0, len(c), 14):                       # punteada
                    seg = c[j:j + 7].reshape(-1, 2) + [cx - pad, cy - pad]
                    if len(seg) > 1:
                        cv2.polylines(canvas, [seg.astype(np.int32)], False, (150, 150, 150), 3, cv2.LINE_AA)
            sheet = Image.fromarray(canvas)
        sheet.paste(q, (cx, cy), q)
    return sheet


# ──────────────────────────────────────────────── por voz
STICKER_RX = re.compile(r"\b(?:stickers?|stikers?|pegatinas?|calcomanias?|recortables?|figuras? (?:para|de) recortar|"
                        r"(?:imagen(?:es)?|dibujos?|figuras?|png)\s+(?:sin fondo|con fondo transparente|transparentes?))\b|"
                        r"\b(?:sin fondo|con fondo transparente)\b")
_MAKE = re.compile(r"^(?:jarvis[\s,]+)?(?:hazme|haz|creame|crea|dibujame|dibuja|generame|genera|disename|disena|preparame|prepara|quiero|necesito|"
                   r"me haces|me creas|me dibujas|podrias hacer(?:me)?|puedes hacer(?:me)?)\b")
CUTOUT_RX = re.compile(r"^(?:jarvis[\s,]+)?(?:quitale|quita|borrale|borra|eliminale|elimina|sacale|saca)\s+el\s+fondo\b(?!\s+(?:de\s+(?:pantalla|escritorio|la pantalla)|del\s+escritorio))|"
                       r"^(?:jarvis[\s,]+)?(?:recorta|recortame|deja sin fondo|dejame sin fondo)\s+(?:la|esta|esa)\s+(?:foto|imagen|ilustracion|dibujo)\b|"
                       r"^(?:jarvis[\s,]+)?(?:ponle|pon(?:la)? con|dejale|dejala con)\s+(?:el\s+)?fondo\s+transparente\b")


def sticker_request(t):
    """Texto normalizado → (es_pedido, quiere_hoja). «hazme stickers de los planetas», «una imagen del sol sin fondo»."""
    if not (STICKER_RX.search(t) and _MAKE.search(t)):
        return False, False
    return True, bool(re.search(r"\b(?:stickers?|stikers?|pegatinas?|calcomanias?|recortables?|para recortar|hoja)\b", t))


def sticker_subject(text):
    """Lo que hay que dibujar, sin las palabras del pedido."""
    s = re.sub(r"^\s*(?:jarvis[\s,]+)?", "", text.strip(), flags=re.I)
    s = re.sub(r"^(?:hazme|haz|cr[eé]ame|crea|dib[uú]jame|dibuja|g[eé]nerame|genera|dis[eé][ñn]ame|dise[ñn]a|prep[aá]rame|prepara|quiero|"
               r"necesito|me haces|me creas|me dibujas|podr[ií]as hacer(?:me)?|puedes hacer(?:me)?)\s+", "", s, flags=re.I)
    s = re.sub(r"\b(?:unas?|unos|una hoja de|hoja de|\d+|dos|tres|cuatro|cinco|seis|ocho|diez)\s+(?=stickers?|stikers?|pegatinas?|calcoman[ií]as?|"
               r"recortables?|figuras?|im[aá]gen(?:es)?|dibujos?)", "", s, flags=re.I)
    s = re.sub(r"\b(?:stickers?|stikers?|pegatinas?|calcoman[ií]as?|recortables?|figuras? (?:para|de) recortar|png|"
               r"sin fondo|con fondo transparente|transparentes?|para (?:imprimir y )?recortar|para imprimir)\b", " ", s, flags=re.I)
    s = re.sub(r"^\s*(?:una?\s+)?(?:im[aá]gen(?:es)?|dibujos?|figuras?)\s+", "", s.strip(), flags=re.I)
    s = re.sub(r"^\s*(?:de|del|con)\s+", lambda m: "" if m.group(0).strip() == "de" else "el " if "del" in m.group(0) else "",
               s.strip(), flags=re.I)
    return re.sub(r"\s{2,}", " ", s).strip(" .,:;") or ""


def sticker_tema(subject, sheet=True):
    many = (" Si son varios, cada uno por separado y con bastante espacio entre ellos (que no se toquen ni se encimen)."
            if sheet else " Una sola figura, centrada y completa, sin cortarse en los bordes.")
    return (f"{subject}, en estilo sticker: contorno oscuro y grueso alrededor de cada figura, colores planos y vivos.{many} "
            "Fondo blanco liso y uniforme de borde a borde, sin sombras, sin degradados, sin marco, sin suelo ni paisaje, "
            "sin textos extra")


CUTOUT_EDIT = ("Deja la figura o persona principal exactamente igual (forma, colores y detalles) y cambia todo el fondo por blanco "
               "liso y uniforme, sin sombras ni degradados; que la figura no toque los bordes de la imagen.")


# ──────────────────────────────────────────────── GIF animado
GIF_RX = re.compile(r"^(?:jarvis[\s,]+)?(?:hazme|haz|creame|crea|generame|genera|preparame|prepara|quiero|necesito|me haces)\s+"
                    r"(?:un|una)\s+(?:gif|animacion(?:cita)?(?:\s+corta)?|gif animado|imagen animada|dibujo animado corto)\b")
_NUMS = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8}


def gif_request(t):
    """→ (tema, cuadros) o None. «hazme un gif del ciclo del agua en 5 pasos»."""
    m = GIF_RX.match(t)
    if not m:
        return None
    rest = t[m.end():]
    n = 4
    mm = re.search(r"\b(?:en|de|con)\s+(\d|dos|tres|cuatro|cinco|seis|siete|ocho)\s+(?:pasos|cuadros|partes|momentos|imagenes|etapas|fotogramas)\b", rest)
    if mm:
        n = _NUMS.get(mm.group(1)) or int(mm.group(1))
        rest = rest[:mm.start()] + rest[mm.end():]
    rest = re.sub(r"^\s*(?:animado|corto|corta)\b", "", rest).strip()
    rest = re.sub(r"^(?:de|del|sobre|con|que muestre)\s+", lambda x: "el " if x.group(0).startswith("del") else "", rest).strip(" .,")
    return (rest, max(2, min(8, n))) if rest else None


def gif_plan_prompt(tema, n):
    return (f"Vamos a hacer un GIF animado corto para una clase de colegio sobre: «{tema}». Divídelo en exactamente {n} cuadros que "
            "cuenten la secuencia en orden (cada uno es una imagen fija; el mismo dibujo y el mismo encuadre, cambiando solo lo que "
            "avanza). Responde SOLO un JSON: {\"escena\": \"descripción del dibujo base, el estilo y el encuadre\", \"cuadros\": "
            "[\"qué cambia en el cuadro 1\", ...]}. En español, frases cortas.")


def gif_plan_parse(data, n):
    """→ (escena, [cuadros]) válidos, o None."""
    if not isinstance(data, dict):
        return None
    esc = str(data.get("escena") or "").strip()
    cuadros = [str(c).strip() for c in (data.get("cuadros") or []) if str(c).strip()]
    if not esc or len(cuadros) < 2:
        return None
    return esc[:500], [c[:300] for c in cuadros[:n]]


def make_gif(frames, max_side=640, ms=1100, last_ms=2200):
    """[PIL] → bytes GIF que se repite. Todos al tamaño del primero; el último se queda un poco más."""
    if not frames:
        raise ValueError("no hay cuadros")
    w, h = frames[0].size
    s = min(1.0, max_side / max(w, h))
    size = (max(1, int(w * s)), max(1, int(h * s)))
    imgs = []
    for f in frames:
        f = f.convert("RGB")
        if f.size != (w, h):                           # una edición que cambió el tamaño: se recorta al del primero
            fs = max(w / f.width, h / f.height)
            f = f.resize((int(f.width * fs + .5), int(f.height * fs + .5)), Image.LANCZOS)
            left, top = (f.width - w) // 2, (f.height - h) // 2
            f = f.crop((left, top, left + w, top + h))
        imgs.append(f.resize(size, Image.LANCZOS).quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG))
    buf = io.BytesIO()
    imgs[0].save(buf, "GIF", save_all=True, append_images=imgs[1:], loop=0, duration=[ms] * (len(imgs) - 1) + [last_ms],
                 disposal=2, optimize=False)
    return buf.getvalue()
