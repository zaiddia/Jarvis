"""12.76: la guía visual: «¿dónde le doy clic para…?». Lógica pura.

Jarvis mira una captura (solo cuando se lo pides), le pregunta a la IA con visión DÓNDE está lo que buscas y lo marca
con un círculo y una flecha sobre la captura. El clic lo haces tú: Jarvis nunca mueve el ratón ni escribe.
"""
import json
import re


def prompt(goal):
    return ("Esta es una captura de la pantalla de un computador con Windows. El usuario quiere: «" + str(goal)[:300] + "». "
            "Encuentra el botón, menú, enlace o campo donde debe hacer clic PRIMERO para lograrlo. Responde SOLO JSON: "
            "{\"encontrado\": true|false, \"punto\": [y, x] (centro del elemento, de 0 a 1000 desde arriba a la izquierda), "
            "\"que\": \"nombre corto del elemento, como se ve\", \"pasos\": [\"qué hacer después, máximo 4 pasos cortos\"], "
            "\"nota\": \"si no está en pantalla: qué abrir primero\"}.")


def parse(raw):
    """→ dict con encontrado, x, y (0..1), que, pasos, nota. Nunca lanza."""
    d = {}
    if isinstance(raw, dict):
        d = raw
    else:
        m = re.search(r"\{.*\}", str(raw or ""), re.S)
        if m:
            try:
                d = json.loads(m.group(0))
            except ValueError:
                d = {}
    pt = d.get("punto") or d.get("point") or []
    x = y = None
    if isinstance(pt, (list, tuple)) and len(pt) == 2:
        try:
            y, x = float(pt[0]) / 1000.0, float(pt[1]) / 1000.0
        except (TypeError, ValueError):
            x = y = None
    ok = bool(d.get("encontrado", True)) and x is not None and 0 <= x <= 1 and 0 <= y <= 1
    return {"encontrado": ok, "x": x if ok else None, "y": y if ok else None, "que": str(d.get("que") or "")[:80],
            "pasos": [str(p)[:120] for p in (d.get("pasos") or []) if str(p).strip()][:4], "nota": str(d.get("nota") or "")[:200]}


def draw(img, x, y, label=""):
    """Marca el punto (x, y de 0 a 1) en la imagen (Pillow) con un círculo, una flecha y el nombre. → imagen nueva."""
    from PIL import ImageDraw
    from graficas import _font
    im = img.convert("RGB").copy()
    w, h = im.size
    px, py = int(x * w), int(y * h)
    d = ImageDraw.Draw(im)
    r = max(18, w // 60)
    for k, col in ((6, "#ffffff"), (3, "#e53935")):
        d.ellipse([px - r - k, py - r - k, px + r + k, py + r + k], outline=col, width=4)
    sx = px - r * 4 if px > w * 0.3 else px + r * 4
    sy = py - r * 3 if py > h * 0.25 else py + r * 3
    d.line([(sx, sy), (px - (r if sx < px else -r) * 0.9, py - (r if sy < py else -r) * 0.9)], fill="#e53935", width=6)
    if label:
        f = _font(max(16, w // 70), bold=True)
        tw = d.textlength(label, font=f)
        tx = min(max(8, sx - tw / 2), w - tw - 8)
        ty = sy - 34 if sy < py else sy + 8
        d.rectangle([tx - 6, ty - 4, tx + tw + 6, ty + 28], fill="#e53935")
        d.text((tx, ty), label, fill="white", font=f)
    return im


__all__ = ["prompt", "parse", "draw"]
