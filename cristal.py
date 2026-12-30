"""12.159 (lógica pura): el fondo de escritorio, difuminado y oscurecido, para que las ventanas de Jarvis parezcan de vidrio."""
import re

import manos as MN

ANCHO = 960


def acomoda(im, pw, ph, estilo="10", color=(8, 12, 31)):
    """El fondo tal como lo pone Windows en una pantalla pw×ph (10 y 22 rellenar, 6 ajustar, 2 estirar, 0 centrar), en pequeño. → RGB"""
    from PIL import Image
    w, h = ANCHO, max(1, round(ANCHO * ph / pw))
    im = im.convert("RGB")
    if estilo == "2":
        return im.resize((w, h))
    if estilo == "0":
        k = w / pw
    else:
        k = (min if estilo == "6" else max)(w / im.width, h / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))))
    out = Image.new("RGB", (w, h), color)
    out.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return out


def vidrio(im, brillo=0.3):
    """Difumina, aviva los colores y baja la luz hasta que un texto blanco se lea encima (aunque el fondo sea una foto de nieve)."""
    from PIL import Image, ImageEnhance, ImageFilter, ImageStat
    im = im.filter(ImageFilter.GaussianBlur(10))
    im = ImageEnhance.Color(im).enhance(1.6)
    m = ImageStat.Stat(im.convert("L")).mean[0] / 255
    if m > brillo:
        im = ImageEnhance.Brightness(im).enhance(brillo / m)
    im = im.point(lambda v: v if v < 120 else 120 + (v - 120) * 0.4)      # los claros que queden no encandilan
    return Image.blend(im, Image.new("RGB", im.size, (22, 24, 84)), 0.5)      # hacia el azul noche: un naranja oscurecido sin esto queda café


_J = r"^(?:jarvis )?(?:por favor )?"
_Q = r"(?:pon|deja|haz|quiero|cambia)"
_MAS = re.compile(_J + rf"(?:{_Q} )?(?:el |las |la )?(?:cristal|vidrio|ventanas?|interfaz)(?: de jarvis)? (?P<m>mas|menos) (?:transparentes?|translucid[oa]s?|cristalin[oa]s?|opac[oa]s?|solid[oa]s?)$")
_ESC = re.compile(_J + r"(?P<v>pon|activa|usa|muestra|deja ver|quita|desactiva|no uses|no muestres|esconde) (?:mi |el )?fondo de (?:escritorio|pantalla) (?:en|del|detras del?|a traves del?) (?:el |las )?(?:cristal|vidrio|ventanas|jarvis)$")


def orden(texto):
    """→ ("nivel", +20 | -20) · ("escritorio", True | False) · None"""
    n = MN.norm(texto)
    m = _MAS.match(n)
    if m:
        return "nivel", (20 if m.group("m") == "mas" else -20) * (-1 if re.search(r"opac|solid", n) else 1)
    m = _ESC.match(n)
    return ("escritorio", m.group("v") in ("pon", "activa", "usa", "muestra", "deja ver")) if m else None


__all__ = ["acomoda", "vidrio", "orden", "ANCHO"]
