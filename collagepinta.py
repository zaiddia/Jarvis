"""12.140: el taller de los documentales de Jarvis: papel, fotos recortadas con tijera, polaroids, tinta, papel que se rasga y acabado de cine viejo.

Pinta cada toma cuadro por cuadro con OpenCV y la une en un MP4 con la voz, los sonidos de papel y los subtítulos. Lógica pura: sin Jarvis y sin red.
Las reglas de oficio (entradas con peso, nada de fundidos, 10 o 12 cuadros por segundo, cortes con impulso, papel que se rasga con el último cuadro
exacto de la toma anterior) vienen de Documentary Collage Motion Studio, de Paul Dantas (licencia MIT). El código es propio.
"""
import functools
import math
import os
import random
import re
import subprocess
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

import animar

TAM = {"vertical": (720, 1280), "horizontal": (1280, 720)}
LOOKS = {
    "pergamino": {"fps": 12, "papel": (226, 205, 164), "tinta": (44, 30, 20), "acento": (150, 36, 28), "claro": (245, 234, 208), "fondos": ("papel", "madera", "periodico")},
    "archivo": {"fps": 10, "papel": (190, 191, 188), "tinta": (24, 24, 27), "acento": (184, 34, 38), "claro": (238, 237, 232), "fondos": ("papel", "periodico", "oscuro")},
    "plano": {"fps": 10, "papel": (24, 62, 98), "tinta": (238, 245, 250), "acento": (233, 170, 62), "claro": (238, 245, 250), "fondos": ("cuadricula", "papel", "cuadricula")},
    "periodico": {"fps": 10, "papel": (216, 209, 194), "tinta": (22, 21, 19), "acento": (196, 32, 32), "claro": (244, 240, 230), "fondos": ("periodico", "papel", "periodico")},
}
_FUENTES = {
    "serif": ["C:/Windows/Fonts/georgiaz.ttf", "C:/Windows/Fonts/timesbi.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"],
    "impacto": ["C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "maquina": ["C:/Windows/Fonts/courbd.ttf", "C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"],
    "letra": ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}


# ============================================================================ CURVAS (cada movimiento con peso: ninguno lineal salvo la deriva)
def _p(t, a, d):
    return max(0.0, min(1.0, (t - a) / d)) if d > 0 else (1.0 if t >= a else 0.0)


def sale(p):                                                 # llega rápido y asienta largo
    return 1 - (1 - p) ** 4


def cae(p):                                                  # acelera como lo que cae
    return p ** 3


def vaiven(p):
    return 2 * p * p if p < .5 else 1 - (2 - 2 * p) ** 2 / 2


def rebota(p, s=1.7):                                        # se pasa un poquito y vuelve
    q = p - 1
    return 1 + (s + 1) * q ** 3 + s * q * q


# ============================================================================ LETRAS
@functools.lru_cache(maxsize=256)
def fuente(tipo, size):
    for r in _FUENTES[tipo]:
        if os.path.exists(r):
            try:
                return ImageFont.truetype(r, size)
            except OSError:
                continue
    return animar.font("bold", size)


def _ancho(f, s):
    return f.getlength(s)


def parte(texto, f, ancho):
    out, cur = [], ""
    for w in str(texto).split():
        if cur and _ancho(f, cur + " " + w) > ancho:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + [cur] if cur else out


def cabe(texto, tipo, ancho, alto, maximo, minimo=20, lineas=4):
    """La letra más grande con la que el texto cabe entero en la caja. → (fuente, líneas, alto de línea)."""
    s = maximo
    while True:
        f = fuente(tipo, s)
        ls = parte(texto, f, ancho)
        asc, desc = f.getmetrics()
        lh = int((asc + desc) * (.92 if tipo == "impacto" else 1.02))
        if (len(ls) <= lineas and len(ls) * lh <= alto and all(_ancho(f, x) <= ancho for x in ls)) or s <= minimo:
            return f, ls, lh
        s = max(minimo, int(s * .93))


def letrero(texto, tipo, color, ancho, alto, maximo, lineas=4, centro=True, borde=0, cborde=(255, 255, 255)):
    f, ls, lh = cabe(texto, tipo, ancho - 2 * borde, alto, maximo, lineas=lineas)
    aire = 12 + int(lh * .3 if tipo == "serif" else lh * .06)      # la cursiva se sale un poco de su medida
    w = int(max([_ancho(f, x) for x in ls] or [1])) + 2 * borde + aire
    im = Image.new("RGBA", (w, lh * len(ls) + 2 * borde + 12), color + (0,))
    d = ImageDraw.Draw(im)
    for i, x in enumerate(ls):
        d.text((w / 2 if centro else aire / 2 + borde, 6 + borde + i * lh), x, font=f, fill=color + (255,), anchor="ma" if centro else "la", stroke_width=borde, stroke_fill=cborde + (255,))
    return np.array(im)


# ============================================================================ PAPEL
def _ruido(h, w, paso, rng, amp):
    low = rng.normal(0, 1, (max(3, h // paso), max(3, w // paso))).astype(np.float32)
    return cv2.resize(low, (w, h), interpolation=cv2.INTER_CUBIC) * amp


@functools.lru_cache(maxsize=24)
def fondo(clase, look, w, h, seed=1):
    """Una superficie: papel, madera, periodico, cuadricula u oscuro. → RGB uint8."""
    L = LOOKS[look]
    rng = np.random.default_rng(seed)
    base = {"madera": (92, 62, 38), "oscuro": (20, 20, 22)}.get(clase, L["papel"])
    a = np.zeros((h, w, 3), np.float32) + np.array(base, np.float32)
    if clase == "madera":
        y = np.arange(h, dtype=np.float32)[:, None] + _ruido(h, w, 160, rng, 9)
        veta = np.sin(y / 5.5 + _ruido(h, w, 90, rng, 1.6)) * 5 + _ruido(h, w, 60, rng, 5)
        a += veta[..., None] * np.array([1.0, .8, .6], np.float32)
        tabla = h // 5
        for i in range(1, 5):
            cv2.line(a, (0, i * tabla), (w, i * tabla), (38, 24, 14), 3)
            cv2.line(a, (0, i * tabla + 3), (w, i * tabla + 3), (118, 84, 54), 1)
    else:
        a += (_ruido(h, w, 60, rng, 5) + _ruido(h, w, 9, rng, 2.2))[..., None]
        a += rng.normal(0, 3.2, (h, w, 1)).astype(np.float32)
    if clase == "periodico":
        _columnas(a, L, rng, w, h)
    elif clase == "cuadricula":
        for k, g in ((24, .07), (120, .2)):
            for x in range(0, w, k):
                a[:, x] = a[:, x] * (1 - g) + 235 * g
            for y in range(0, h, k):
                a[y] = a[y] * (1 - g) + 235 * g
    elif clase == "papel":
        for _ in range(3):                                   # manchas de agua, casi invisibles
            m = np.zeros((h // 4, w // 4), np.uint8)
            cv2.circle(m, (int(rng.integers(0, w // 4)), int(rng.integers(0, h // 4))), int(rng.integers(w // 14, w // 7)), 255, 3)
            a -= cv2.resize(cv2.GaussianBlur(m, (0, 0), 2), (w, h)).astype(np.float32)[..., None] * .05
    yy, xx = np.ogrid[0:h, 0:w]
    r = ((xx - w / 2) / (w * .72)) ** 2 + ((yy - h / 2) / (h * .72)) ** 2
    a *= np.clip(1.03 - .2 * r, .6, 1.05).astype(np.float32)[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


def _columnas(a, L, rng, w, h):
    """Columnas de periódico: renglones de rayitas, sin texto de mentira."""
    n = 3 if w < h else 5
    cw = w // n
    tinta = np.array(L["tinta"], np.float32)
    for c in range(n):
        y = int(rng.integers(10, 60))
        while y < h - 8:
            if rng.random() < .05:
                bh = int(rng.integers(60, 130))
                a[y:y + bh, c * cw + 12:(c + 1) * cw - 10] = a[y:y + bh, c * cw + 12:(c + 1) * cw - 10] * .8 + tinta * .2
                y += bh + 14
                continue
            x, fin = c * cw + 12, (c + 1) * cw - (10 if rng.random() > .2 else int(rng.integers(20, cw // 2)))
            while x < fin:
                k = int(rng.integers(8, 34))
                seg = a[y:y + 4, x:min(x + k, fin)]
                seg[:] = seg * .72 + tinta * .28
                x += k + 6
            y += 12
        a[:, c * cw] = a[:, c * cw] * .75 + tinta * .25


def _borde_roto(n, rng, amp, paso=7):
    """Una línea quebrada, como papel rasgado: n puntos alrededor de cero."""
    k = max(3, n // 60)
    grande = np.interp(np.arange(n), np.linspace(0, n, k), rng.normal(0, amp, k))
    fino = np.interp(np.arange(n), np.linspace(0, n, max(4, n // paso)), rng.normal(0, amp * .28, max(4, n // paso)))
    return grande + fino


def tira(im, color, seed=1, margen=(26, 14)):
    """Pone un letrero sobre una tira de papel rasgado."""
    rng = np.random.default_rng(seed)
    h, w = im.shape[0] + 2 * margen[1], im.shape[1] + 2 * margen[0]
    out = np.zeros((h, w, 4), np.uint8)
    papel = np.array(color, np.float32) + rng.normal(0, 3, (h, w, 1)).astype(np.float32)
    out[..., :3] = np.clip(papel, 0, 255)
    izq, der = 6 + np.abs(_borde_roto(h, rng, 3, 5)), w - 6 - np.abs(_borde_roto(h, rng, 3, 5))
    arr, aba = 3 + np.abs(_borde_roto(w, rng, 1.2, 9)), h - 3 - np.abs(_borde_roto(w, rng, 1.2, 9))
    xx, yy = np.meshgrid(np.arange(w), np.arange(h))
    out[..., 3] = ((xx > izq[:, None]) & (xx < der[:, None]) & (yy > arr[None]) & (yy < aba[None])) * 255
    y, x = margen[1], margen[0]
    _encima(out, im, x, y)
    return out


def _encima(dst, src, x, y):
    """src RGBA sobre dst RGBA (mismo tamaño o menor, adentro)."""
    h, w = src.shape[:2]
    z = dst[y:y + h, x:x + w]
    src = src[:z.shape[0], :z.shape[1]]
    al = src[..., 3:].astype(np.float32) / 255
    z[..., :3] = (z[..., :3] * (1 - al) + src[..., :3] * al).astype(np.uint8)
    z[..., 3] = np.maximum(z[..., 3], src[..., 3])


# ============================================================================ FOTOS
def abre(ruta, lado=1600):
    """La foto derecha (con su giro) y en RGB, sin pasar de «lado»."""
    with Image.open(ruta) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            f = Image.new("RGBA", im.size, (255, 255, 255, 255))
            im = Image.alpha_composite(f, im)
        im = im.convert("RGB")
        im.thumbnail((lado, lado), Image.LANCZOS)
        return np.array(im)


def cubre(img, w, h, arriba=.42):
    """La foto llenando w×h sin deformarla. Si es más alta, conserva un poco más de la parte de arriba (las cabezas)."""
    H, W = img.shape[:2]
    k = max(w / W, h / H)
    r = cv2.resize(img, (max(w, math.ceil(W * k)), max(h, math.ceil(H * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    y, x = int((r.shape[0] - h) * arriba), (r.shape[1] - w) // 2
    return r[y:y + h, x:x + w].copy()


def gris(img, look):
    """Blanco y negro de archivo (azul en el estilo plano)."""
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    g = cv2.createCLAHE(1.6, (6, 6)).apply(g)
    if look == "plano":
        t = np.arange(256, dtype=np.float32)[:, None] / 255
        lut = (np.array([14, 40, 70], np.float32) * (1 - t) + np.array([226, 240, 250], np.float32) * t).astype(np.uint8)
        return lut[g]
    t = {"pergamino": (1.04, .97, .84)}.get(look, (1.0, 1.0, .98))
    return np.dstack([cv2.LUT(g, np.clip(np.arange(256) * k, 0, 255).astype(np.uint8)) for k in t])


_red = {"net": None}


def carga_tijera(carpeta):
    r = os.path.join(carpeta, "u2netp.onnx")
    if _red["net"] is None and os.path.exists(r):
        with open(r, "rb") as f:                             # por bytes: así sirve también con tildes en la ruta
            _red["net"] = cv2.dnn.readNetFromONNX(np.frombuffer(f.read(), np.uint8))
    return _red["net"] is not None


def silueta(img):
    """Lo principal de la foto (persona, animal, objeto). → máscara 0-255 del tamaño de la foto, o None si no hay algo claro para recortar."""
    net = _red["net"]
    if net is None:
        return None
    x = cv2.resize(img, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
    x = (x / max(1.0, float(x.max())) - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
    net.setInput(np.ascontiguousarray(x.transpose(2, 0, 1)[None]))
    y = net.forward(net.getUnconnectedOutLayersNames()[0])[0, 0]
    if float(y.max()) < .6:
        return None
    m = np.clip((y - y.min()) / (y.max() - y.min() + 1e-6), 0, 1)
    dudoso = float(((m > .25) & (m < .75)).mean()) / max(1e-6, float((m > .5).mean()))
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8), connectivity=8)
    if n < 2:
        return None
    area = st[1:, cv2.CC_STAT_AREA]
    k = 1 + int(area.argmax())
    lleno = area.max() / (320 * 320)
    if not .05 <= lleno <= .8 or dudoso > .3 or area.max() < .75 * area.sum():
        return None                                          # no hay un protagonista claro: la foto va entera, en polaroid
    m = m * cv2.dilate((lab == k).astype(np.uint8), np.ones((9, 9), np.uint8))
    m = cv2.resize(m.astype(np.float32), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)
    m = cv2.GaussianBlur(m, (0, 0), max(1.0, max(img.shape[:2]) / 600))
    return (np.clip((m - .4) / .3, 0, 1) * 255).astype(np.uint8)


def recorta(img, masc, alto, ancho, borde=9, color=(248, 246, 240)):
    """La figura cortada con tijera, con su orilla de papel. → RGBA."""
    ys, xs = np.where(masc > 120)
    a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    k = min(alto / (b - a), ancho / (d - c))
    tam = (max(8, int((d - c) * k)), max(8, int((b - a) * k)))
    it = cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC
    f, m = cv2.resize(img[a:b, c:d], tam, interpolation=it), cv2.resize(masc[a:b, c:d], tam, interpolation=it)
    p = borde + 3
    f = cv2.copyMakeBorder(f, p, p, p, p, cv2.BORDER_REPLICATE)
    m = cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_CONSTANT)
    abajo = b >= img.shape[0] - 3                            # si la foto corta a la persona por abajo, la orilla no la rodea por ahí
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * borde + 1, 2 * borde + 1))
    o = cv2.GaussianBlur(cv2.dilate((m > 110).astype(np.uint8) * 255, el), (0, 0), 2.2)
    o = np.clip((o.astype(np.float32) - 90) * 2.6, 0, 255).astype(np.uint8)
    al = m[..., None].astype(np.float32) / 255
    out = np.dstack([(f * al + np.array(color, np.float32) * (1 - al)).astype(np.uint8), np.maximum(o, m)])
    return out[:-p] if abajo else out


def polaroid(img, pie, w, seed=1, clara=(240, 235, 223)):
    """Una foto instantánea con su pie escrito a mano. → RGBA."""
    rng = np.random.default_rng(seed)
    m, fh = int(w * .06), int(w * .9)
    h = m + fh + int(w * .2)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(np.array(clara, np.float32) + rng.normal(0, 2.6, (h, w, 1)), 0, 255)
    out[..., 3] = 255
    out[m:m + fh, m:w - m, :3] = cubre(img, w - 2 * m, fh)
    cv2.rectangle(out, (m, m), (w - m - 1, m + fh - 1), (70, 62, 52, 255), 1)
    if pie:
        t = letrero(pie, "serif", (52, 44, 40), w - 2 * m, int(w * .17), int(w * .085), lineas=2)
        _encima(out, t, (w - t.shape[1]) // 2, m + fh + max(0, (h - m - fh - t.shape[0]) // 2))
    return out


def lamina(img, w, h, seed=1, borde=12, clara=(242, 238, 228)):
    """Una foto grande impresa con orilla de papel rasgado. → RGBA."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = clara
    xx, yy = np.meshgrid(np.arange(w), np.arange(h))
    iz, de = 4 + np.abs(_borde_roto(h, rng, 3)), w - 4 - np.abs(_borde_roto(h, rng, 3))
    ar, ab = 4 + np.abs(_borde_roto(w, rng, 3)), h - 4 - np.abs(_borde_roto(w, rng, 3))
    out[..., 3] = ((xx > iz[:, None]) & (xx < de[:, None]) & (yy > ar[None]) & (yy < ab[None])) * 255
    out[borde:h - borde, borde:w - borde, :3] = cubre(img, w - 2 * borde, h - 2 * borde)
    return out


def sello(texto, color, w):
    """Un sello de caucho, con la tinta gastada. → RGBA."""
    t = letrero(texto.upper(), "impacto", color, w - 44, int(w * .4), int(w * .3), lineas=2)
    h, tw = t.shape[0] + 34, t.shape[1] + 44
    out = np.zeros((h, tw, 4), np.uint8)
    out[..., :3] = color
    cv2.rectangle(out, (5, 5), (tw - 6, h - 6), color + (255,), 7)
    _encima(out, t, 22, 17)
    rng = np.random.default_rng(len(texto) + 3)
    gasto = np.clip(1.15 + _ruido(h, tw, 7, rng, .28) + rng.normal(0, .12, (h, tw)), .25, 1)
    out[..., 3] = (out[..., 3] * gasto * .93).astype(np.uint8)
    return out


def pluma(w=150):
    """Una pluma fuente dibujada; la punta queda en (0, alto)."""
    k = 3
    im = Image.new("RGBA", (w * k, w * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n = w * k

    def franja(a, b, g1, g2, col):
        x1, y1, x2, y2 = a * n, n - a * n, b * n, n - b * n
        u = .7071 * n
        d.polygon([(x1 - g1 * u, y1 - g1 * u), (x2 - g2 * u, y2 - g2 * u), (x2 + g2 * u, y2 + g2 * u), (x1 + g1 * u, y1 + g1 * u)], fill=col)
    franja(.0, .16, .002, .034, (202, 160, 78, 255))
    franja(.03, .15, .001, .004, (90, 62, 20, 255))
    franja(.16, .3, .036, .046, (28, 26, 30, 255))
    franja(.3, .33, .05, .05, (202, 160, 78, 255))
    franja(.33, .93, .052, .04, (40, 34, 40, 255))
    franja(.36, .9, .012, .008, (96, 86, 98, 255))
    return np.array(im.resize((w, w), Image.LANCZOS))


# ============================================================================ PEGAR (cada recorte con su sombra, giro y perspectiva)
class Pieza:
    """Una imagen RGBA lista para pegar rápido, con su sombra ya hecha."""

    def __init__(self, rgba, sombra=16, fuerza=.5):
        self.h, self.w = rgba.shape[:2]
        self.p = self._pre(rgba)
        self.s = None
        if sombra:
            b = int(sombra * 1.6)
            a = cv2.copyMakeBorder(rgba[..., 3], b, b, b, b, cv2.BORDER_CONSTANT)
            q = cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
            q = cv2.GaussianBlur(q, (0, 0), max(1.0, sombra / 7))
            self.s, self.sb, self.sd = (q.astype(np.float32) * fuerza).astype(np.uint8), b, sombra * .7

    @staticmethod
    def _pre(rgba):
        a = rgba[..., 3]
        rgb = cv2.multiply(rgba[..., :3], cv2.merge([a, a, a]), scale=1 / 255)
        return np.dstack([rgb, a])


def _matriz(w, h, cx, cy, esc, rz, rx, ry, hoja):
    """Lleva la hoja w×h (escala, giro en grados y perspectiva) a su puesto en la pantalla."""
    z, x, y = math.radians(rz), math.radians(rx), math.radians(ry)
    R = (np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
         @ np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
         @ np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]]))
    F = 1500.0
    K = np.array([[F, 0, cx], [0, F, cy], [0, 0, 1]])
    A = np.array([[esc, 0, -esc * w / 2], [0, esc, -esc * h / 2], [0, 0, 0], [0, 0, 1]])
    RT = np.hstack([R, [[0], [0], [F]]])
    return K @ RT @ A @ hoja


_ID = np.eye(3)


def pega(lienzo, pz, cx, cy, esc=1.0, rz=0.0, rx=0.0, ry=0.0, alza=1.0, alfa=1.0):
    if esc <= .01 or alfa <= 0:
        return
    if pz.s is not None:
        hoja = np.array([[4.0, 0, -pz.sb], [0, 4.0, -pz.sb], [0, 0, 1]])
        d = pz.sd * alza
        _pon(lienzo, pz.s, _matriz(pz.w, pz.h, cx + d * .5, cy + d, esc, rz, rx, ry, hoja), alfa, True)
    _pon(lienzo, pz.p, _matriz(pz.w, pz.h, cx, cy, esc, rz, rx, ry, _ID), alfa, False)


def _pon(lienzo, src, M, alfa, es_sombra):
    H, W = lienzo.shape[:2]
    h, w = src.shape[:2]
    q = cv2.perspectiveTransform(np.array([[[0, 0], [w, 0], [w, h], [0, h]]], np.float64), M)[0]
    x0, y0 = max(0, int(math.floor(q[:, 0].min())) - 1), max(0, int(math.floor(q[:, 1].min())) - 1)
    x1, y1 = min(W, int(math.ceil(q[:, 0].max())) + 2), min(H, int(math.ceil(q[:, 1].max())) + 2)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    T = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1]], np.float64)
    r = cv2.warpPerspective(src, T @ M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    if alfa < 1:
        r = cv2.convertScaleAbs(r, alpha=alfa)
    z = lienzo[y0:y1, x0:x1]
    a = r if es_sombra else r[..., 3]
    inv = cv2.bitwise_not(a)
    m = cv2.multiply(z, cv2.merge([inv, inv, inv]), scale=1 / 255)
    z[:] = m if es_sombra else cv2.add(m, r[..., :3])


def trazo(lienzo, pts, p, color, grosor):
    """Tinta que avanza por el camino. → la punta (x, y) o None."""
    pts = np.asarray(pts, np.float32)
    if p <= 0 or len(pts) < 2:
        return None
    d = np.hypot(*np.diff(pts, axis=0).T)
    s = np.concatenate([[0], np.cumsum(d)])
    L = s[-1] * min(1.0, p)
    k = int(np.searchsorted(s, L, side="right"))
    if k < len(pts):
        u = (L - s[k - 1]) / max(1e-6, s[k] - s[k - 1])
        punta = pts[k - 1] * (1 - u) + pts[k] * u
        v = np.vstack([pts[:k], punta])
    else:
        punta, v = pts[-1], pts
    cv2.polylines(lienzo, [np.round(v * 8).astype(np.int32)], False, color, grosor, cv2.LINE_AA, 3)
    return float(punta[0]), float(punta[1])


def circulo_mano(cx, cy, rx, ry, seed=1):
    """Un óvalo hecho a mano: no cierra exacto y tiembla un poco."""
    rng = np.random.default_rng(seed)
    a = np.linspace(-2.2, -2.2 + 2 * math.pi * 1.08, 90)
    k = 1 + np.interp(a, np.linspace(a[0], a[-1], 9), rng.normal(0, .025, 9)) + np.linspace(-.02, .05, 90)
    return np.stack([cx + rx * k * np.cos(a), cy + ry * k * np.sin(a)], 1)


def subraya(x1, x2, y, seed=1):
    rng = np.random.default_rng(seed)
    x = np.linspace(x1, x2, 26)
    return np.stack([x, y + np.interp(x, np.linspace(x1, x2, 6), rng.normal(0, 2.4, 6)) - 5 * np.sin((x - x1) / max(1, x2 - x1) * 3.1)], 1)


# ============================================================================ TOMAS
class Toma:
    """Una escena: el fondo, sus piezas y qué hace cada una. dibuja(t) → RGB. Los sonidos quedan en self.sonidos: [(t, tipo, fuerza)]."""

    def __init__(self, d, i, look, w, h, dur, anterior_fondo=""):
        self.d, self.i, self.look, self.w, self.h, self.dur = d, i, look, w, h, dur
        self.L = LOOKS[look]
        self.v = h > w
        self.rng = random.Random(i * 7 + 3)
        self.sonidos, self.golpes = [], []
        op = [f for f in self.L["fondos"] if f != anterior_fondo and not (f == "periodico" and d["tipo"] in ("creditos", "idea", "mapa", "cifra"))]
        self.clase = (op or [f for f in self.L["fondos"] if f != "periodico"])[(i // 2) % max(1, len(op))]
        self.oscuro = self.clase in ("madera", "oscuro") or look == "plano"
        self.tinta = self.L["claro"] if self.oscuro else self.L["tinta"]
        self.fuerte = self.L["acento"] if not self.oscuro or look == "plano" else self.L["claro"]          # las letras grandes: el rojo no se lee sobre lo oscuro
        self.lapiz = self.tinta if self.fuerte == self.L["acento"] else (222, 74, 58)
        self.fondo = Pieza(np.dstack([fondo(self.clase, look, w + 120, h + 120, i % 5 + 1), np.full((h + 120, w + 120), 255, np.uint8)]), 0)
        self.util = int(h * (.83 if self.v else .8))         # lo de abajo es de los subtítulos
        self.imgs = d.get("_imgs") or []
        self.piezas = {}
        self.tipo = d["tipo"]
        getattr(self, "_arma_" + self.tipo)()
        if d.get("sello") and self.tipo not in ("titulo", "cifra", "idea"):
            self._arma_sello()
        self.ia = self.etiqueta("Recreación con IA", int(min(w, h) * .4), 21, 5) if any(x.get("ia") for x in self.imgs) else None

    # — utilidades
    def suena(self, t, tipo, g=.5):
        self.sonidos.append((t, tipo, g))

    def golpe(self, t):
        self.golpes.append(t)

    def sacude(self, t):
        for g in self.golpes:
            k = int((t - g) * 30)
            if 0 <= k < 4:
                return ((-5, 12), (6, -8), (-2, 4), (1, -1))[k]
        return 0, 0

    def lienzo(self, t):
        c = np.empty((self.h, self.w, 3), np.uint8)
        p = t / max(.1, self.dur)
        dx, dy = self.sacude(t)
        s = 1 if self.i % 2 else -1
        pega(c, self.fondo, self.w / 2 + s * (18 - 36 * p) + dx, self.h / 2 + 12 - 24 * p + dy, 1.0 + .025 * p)
        return c

    def etiqueta(self, texto, ancho, maximo, seed=0, tipo="maquina"):
        col = self.L["claro"] if self.look != "plano" else (238, 245, 250)
        return Pieza(tira(letrero(texto, tipo, (30, 26, 24), ancho, 130, maximo, lineas=2), col, seed + self.i), 9)

    def deriva(self, t, a=.035):
        return 1 + a * t / max(.1, self.dur)

    # — título
    def _arma_titulo(self):
        w = self.w
        alto = int(self.util * (.4 if self.imgs else .6))
        self.piezas["t"] = Pieza(letrero(self.d["texto"], "impacto" if self.look != "pergamino" else "serif", self.tinta, int(w * .86), alto, 150 if self.v else 132, lineas=4), 0)
        if self.d.get("detalle"):
            self.piezas["s"] = self.etiqueta(self.d["detalle"], int(w * .7), 34)
        self.fig = None
        if self.imgs:
            self.fig = self._figura(self.imgs[0], int(self.util - self.piezas["t"].h - 90) if self.v else int(self.util * .9), int(w * (.88 if self.v else .46)))
            self.suena(.05, "soplo", .45)
        self.suena(.32, "golpe", .8)
        self.golpe(.42)
        self.suena(.85, "papel", .4)

    def _figura(self, img, alto, ancho):
        """La foto recortada con tijera si tiene un protagonista claro; si no, impresa. self.piso: hasta dónde baja."""
        m = silueta(img["rgb"])
        self.piso = self.util + 6
        if m is not None:
            self.recortada = True
            if (m[-3:] > 120).any():                         # la foto corta a la persona por abajo: en el video también sale desde abajo
                self.piso = self.h + 14
                alto += self.h - self.util
            return Pieza(recorta(img["rgb"], m, alto, ancho), 20)
        self.recortada = False
        k = min(ancho / img["rgb"].shape[1], alto / img["rgb"].shape[0])
        return Pieza(lamina(gris(img["rgb"], self.look), max(60, int(img["rgb"].shape[1] * k)), max(60, int(img["rgb"].shape[0] * k)), self.i), 18)

    def dibuja_titulo(self, t):
        c = self.lienzo(t)
        w, H = self.w, self.util
        dx, dy = self.sacude(t)
        pz = self.piezas["t"]
        if self.fig is not None:
            e = sale(_p(t, .02, .42))
            if self.v:
                fx, fy, tx, ty = w * .5, self.piso - self.fig.h / 2, w * .5, pz.h / 2 + 48
            else:
                fx, fy, tx, ty = w * .75, self.piso - self.fig.h / 2, w * .28, H * .42
            pega(c, self.fig, fx + dx, fy + (1 - e) * 620 + dy, self.deriva(t), -1.5 + 9 * (1 - e))
        else:
            tx, ty = w * .5, H * .46
        esc = min(1.0, (w * .48 / pz.w) if (self.fig is not None and not self.v) else 1.0)
        q = _p(t, .26, .16)
        if q > 0:
            pega(c, pz, tx + dx, ty + dy, esc * (1.7 - .7 * cae(q)) if q < 1 else esc * (1 + .02 * t / self.dur), -2.0)
        if "s" in self.piezas:
            s = self.piezas["s"]
            u = sale(_p(t, .8, .34))
            if u > 0:
                sy = H - s.h * .7 if self.fig is not None and self.v else ty + pz.h * esc / 2 + s.h / 2 + 12
                pega(c, s, tx + (1 - u) * w * .9, sy, 1, 1.6)
        return c

    # — protagonista recortado, con su nombre en una tira de papel
    def _arma_recorte(self):
        if not self.imgs:
            return self._sin_foto()
        self.fig = self._figura(self.imgs[0], int(self.util * (.78 if self.v else .9)), int(self.w * (.86 if self.v else .46)))
        g = self.d.get("fondo_texto") or self.d.get("texto") or ""
        self.piezas["g"] = Pieza(letrero(g.upper(), "impacto", self.fuerte, int(self.w * (.94 if self.v else .5)), int(self.util * .3), 200, lineas=2), 0) if g else None
        self.piezas["n"] = self.etiqueta(self.d["detalle"], int(self.w * (.74 if self.v else .42)), 34) if self.d.get("detalle") else None
        self.suena(0, "soplo", .5)
        self.suena(.24, "papel", .45)
        self.suena(.62, "papel", .4)

    def dibuja_recorte(self, t):
        c = self.lienzo(t)
        w, H = self.w, self.util
        g, n = self.piezas["g"], self.piezas["n"]
        e = sale(_p(t, 0, .45))
        fx = w * (.5 if self.v else .27)
        fy = self.piso - self.fig.h / 2
        if g is not None:
            q = sale(_p(t, .1, .4))
            gx, gy = (w * .5, max(g.h / 2 + 40, self.piso - self.fig.h - g.h * .2)) if self.v else (w * .74, H * .38)
            pega(c, g, gx - (1 - q) * w, gy, 1 + .02 * t / self.dur, -2)
        pega(c, self.fig, fx, fy + (1 - e) * 700, self.deriva(t, .03), 1.2 + 8 * (1 - e))
        if n is not None:
            u = rebota(_p(t, .6, .3))
            if t > .6:
                nx, ny = (w * .5, H - n.h * .62) if self.v else (w * .74, H * .38 + (g.h / 2 + n.h / 2 + 18 if g is not None else 0))
                pega(c, n, nx, ny, .5 + .5 * u, -2.5)
        return c

    # — letras gigantes detrás del protagonista
    def _arma_detras(self):
        if not self.imgs or not self.d.get("texto"):
            return self._cambia("foto" if self.imgs else "idea")
        base = cubre(self.imgs[0]["rgb"], int(self.w * 1.12), int(self.h * 1.12))
        m = silueta(base)
        if m is None or not .08 < (m > 127).mean() < .7:
            return self._cambia("recorte" if silueta(self.imgs[0]["rgb"]) is not None else "foto")
        self.piezas["f"] = Pieza(np.dstack([gris(base, self.look), np.full(base.shape[:2], 255, np.uint8)]), 0)
        self.piezas["h"] = Pieza(np.dstack([base, m]), 0)
        t = letrero(self.d["texto"].upper(), "impacto", self.L["claro"], int(self.w * .95), int(self.h * .34), 330, lineas=2)
        self.piezas["t"] = Pieza(t, 12, .7)
        dy, dx = (base.shape[0] - self.h) // 2, (base.shape[1] - self.w) // 2
        z = cv2.resize(m[dy:dy + self.h, dx:dx + self.w], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) > 127
        a = cv2.resize(t[..., 3], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) > 127
        x, op = (z.shape[1] - a.shape[1]) // 2, []
        for y in range(8, int(self.util / 4) - a.shape[0], 6):      # un poco tapadas, pero que se lean
            op.append((abs(float((z[y:y + a.shape[0], x:x + a.shape[1]] & a).sum()) / max(1, a.sum()) - .16), y))
        if not op or min(op)[0] > .15:
            return self._cambia("recorte" if silueta(self.imgs[0]["rgb"]) is not None else "foto")
        self.y = min(op)[1] * 4 + t.shape[0] / 2
        self.suena(.12, "golpe", .75)
        self.golpe(.24)
        self.suena(0, "soplo", .4)

    def dibuja_detras(self, t):
        p = t / max(.1, self.dur)
        c = np.empty((self.h, self.w, 3), np.uint8)
        dx, dy = self.sacude(t)
        z = 1.0 - .05 * p
        pega(c, self.piezas["f"], self.w / 2 + dx, self.h / 2 + dy, z)
        q = _p(t, .08, .18)
        if q > 0:
            pega(c, self.piezas["t"], self.w / 2, self.y - (1 - cae(q)) * self.h * .7 if q < 1 else self.y - 6 * p, 1.0 + .02 * p)
        pega(c, self.piezas["h"], self.w / 2 + dx, self.h / 2 + dy, z)
        return c

    # — polaroids que caen sobre la mesa, unidas por un hilo rojo
    def _arma_polaroids(self):
        if not self.imgs:
            return self._sin_foto()
        n = min(3, len(self.imgs))
        w = self.w
        an = int({1: w * .74, 2: w * .56, 3: w * .47}[n]) if self.v else int({1: self.util * .8, 2: self.util * .74, 3: self.util * .62}[n])
        while an * 1.16 * (1 if n < 3 else 1.9 if self.v else 1) > self.util * .97:
            an = int(an * .95)
        H = self.util
        puestos = ({1: [(w * .5, H * .5)], 2: [(w * .34, H * .28), (w * .65, H * .73)], 3: [(w * .29, H * .2), (w * .7, H * .5), (w * .3, H * .8)]} if self.v else
                   {1: [(w * .5, H * .52)], 2: [(w * .3, H * .52), (w * .7, H * .52)], 3: [(w * .2, H * .5), (w * .5, H * .54), (w * .8, H * .5)]})[n]
        giros = [-5.5, 4.2, -3.0]
        self.pol = []
        for k in range(n):
            im = self.imgs[k]
            a = .06 + k * min(.7, self.dur * .24)
            col = im["rgb"] if k == 0 and self.look != "plano" else gris(im["rgb"], self.look)
            self.pol.append((Pieza(polaroid(col, im.get("pie") or (self.d.get("texto") if n == 1 else "") or "", an, k + self.i), 18), puestos[k], giros[k] if n > 1 else -2.5, a))
            self.suena(a, "soplo", .35)
            self.suena(a + .3, "papel", .55)
        self.an = an

    def dibuja_polaroids(self, t):
        c = self.lienzo(t)
        for k, (pz, (x, y), g, a) in enumerate(self.pol):
            q = _p(t, a, .38)
            if q <= 0:
                continue
            e = sale(q)
            s = -1 if k % 2 == 0 else 1
            pega(c, pz, x + s * (1 - e) * self.w * .7, y - (1 - e) * 260, 1 + .5 * (1 - e) + .012 * (t - a) / self.dur, g + s * 24 * (1 - e), 22 * (1 - e), s * 50 * (1 - e), 1 + 2.5 * (1 - e))
        if len(self.pol) > 1:
            a = self.pol[-1][3] + .5
            pin = [(x + (6 if k % 2 else -6), y - self.an * .5) for k, (_, (x, y), g, _) in enumerate(self.pol)]
            linea = []
            for (x1, y1), (x2, y2) in zip(pin, pin[1:]):
                u = np.linspace(0, 1, 20)
                linea += list(zip(x1 + (x2 - x1) * u, y1 + (y2 - y1) * u + np.sin(u * math.pi) * 22))
            q = vaiven(_p(t, a, .6))
            if q > 0:
                trazo(c, np.array(linea) + (3, 6), q, tuple(int(x * .4) for x in self.L["acento"]), 4)
                trazo(c, linea, q, self.L["acento"], 4)
            for k, (x, y) in enumerate(pin):
                if t > self.pol[k][3] + .34:
                    x, y = int(x), int(y)
                    cv2.circle(c, (x + 3, y + 6), 11, (40, 32, 28), -1, cv2.LINE_AA)
                    cv2.circle(c, (x, y), 11, self.L["acento"], -1, cv2.LINE_AA)
                    cv2.circle(c, (x - 3, y - 4), 3, (250, 225, 215), -1, cv2.LINE_AA)
        return c

    # — una foto impresa grande, con acercamiento y pie
    def _arma_foto(self):
        if not self.imgs:
            return self._sin_foto()
        im = self.imgs[0]["rgb"]
        prop = im.shape[1] / im.shape[0]
        W, H = self.w * .92, self.util * .9
        w = min(W, H * max(.62, min(1.9, prop)))
        h = min(H, w / max(.62, min(1.9, prop)))
        if self.v and h < H * .55:                           # una foto apaisada en un video vertical: más grande y con más alto
            h = H * .55
        self.fh = int(h)
        self.piezas["f"] = Pieza(lamina(im if self.look != "plano" else gris(im, "plano"), int(w), int(h), self.i), 20)
        self.piezas["n"] = self.etiqueta(self.d["texto"], int(self.w * .78), 40, 3, "serif") if self.d.get("texto") else None
        self.suena(0, "soplo", .4)
        self.suena(.3, "papel", .5)
        self.suena(.75, "papel", .4)

    def dibuja_foto(self, t):
        c = self.lienzo(t)
        e = sale(_p(t, 0, .42))
        s = 1 if self.i % 2 else -1
        y = self.util * .5 - (self.piezas["n"].h * .2 if self.piezas["n"] is not None else 0)
        pega(c, self.piezas["f"], self.w / 2 + s * (1 - e) * self.w, y, self.deriva(t, .05), s * (1.2 + 10 * (1 - e)), 0, s * 40 * (1 - e))
        n = self.piezas["n"]
        if n is not None and t > .7:
            u = sale(_p(t, .7, .34))
            pega(c, n, self.w * .5 - s * (1 - u) * self.w, min(y + self.fh / 2, self.util - n.h / 2 - 4), 1, -s * 1.8)
        return c

    # — un pedazo de película de archivo
    def _arma_archivo(self):
        fs = self.d.get("_clip") or []
        if not fs:
            return self._cambia("foto" if self.imgs else "idea")
        w, h = int(self.w * .92), int(self.util * (.6 if self.v else .86))
        if not self.v:
            w = min(w, int(h * 1.5))
        self.cw, self.ch = w, h
        self.cuadros = [gris(cubre(f, w - 28, h - 28), self.look) for f in fs]
        self.piezas["n"] = self.etiqueta(self.d["texto"], int(self.w * .78), 38, 3) if self.d.get("texto") else None
        self.suena(0, "proyector", .3)
        self.suena(.7, "papel", .4)

    def dibuja_archivo(self, t):
        c = self.lienzo(t)
        e = sale(_p(t, 0, .4))
        m = np.zeros((self.ch, self.cw, 4), np.uint8)
        m[..., :3], m[..., 3] = 14, 255
        m[14:-14, 14:-14, :3] = self.cuadros[min(len(self.cuadros) - 1, int(t * 10)) if t * 10 < len(self.cuadros) else int(t * 10) % len(self.cuadros)]
        y = self.util * .47
        pega(c, Pieza(m, 18), self.w / 2, y + (1 - e) * self.h * .8, self.deriva(t, .03), .8 + 6 * (1 - e))
        n = self.piezas["n"]
        if n is not None and t > .7:
            u = sale(_p(t, .7, .34))
            pega(c, n, self.w * .5 + (1 - u) * self.w, min(y + self.ch / 2 + 6, self.util - n.h / 2), 1, -1.6)
        return c

    # — una cifra que sube como en un contador viejo
    def _arma_cifra(self):
        self.fin = self.d["cifra"]
        self.dec = self.d.get("decimales", 0)
        self.ini = self.d.get("desde", 0)
        self.anio = self.d.get("anio", False)
        s = max((self._num(x) for x in (self.fin, self.ini)), key=len)
        W, H = int(self.w * .9), int(self.util * .4)
        self.fz = cabe(s, "impacto", W, H, 330 if self.v else 300, lineas=1)[0]
        self.piezas["u"] = Pieza(letrero(self.d["texto"], "serif", self.tinta, int(self.w * .82), int(self.util * .24), 62, lineas=3), 0) if self.d.get("texto") else None
        self.sube = min(1.3, self.dur * .45)
        self.pasos = 13
        for k in range(0, self.pasos, 1):
            self.suena(.1 + self.sube * k / self.pasos, "tecla", .28)
        self.suena(.1 + self.sube, "golpe", .7)
        self.golpe(.1 + self.sube)
        self.suena(.4 + self.sube, "pluma", .4)
        self.cache = {}

    def _num(self, x):
        if self.anio:
            return str(int(round(x)))
        s = f"{x:,.{self.dec}f}"
        return s.replace(",", "·").replace(".", ",").replace("·", ".") + (self.d.get("unidad") or "")

    def dibuja_cifra(self, t):
        c = self.lienzo(t)
        k = min(self.pasos, int(_p(t, .1, self.sube) * self.pasos + 1e-6))
        q = 1 - (1 - k / self.pasos) ** 2
        s = self._num(self.ini + (self.fin - self.ini) * q)
        if s not in self.cache:
            b = Image.new("RGBA", (int(_ancho(self.fz, s)) + 24, sum(self.fz.getmetrics()) + 10), self.fuerte + (0,))
            ImageDraw.Draw(b).text((12, 5), s, font=self.fz, fill=self.fuerte + (255,))
            self.cache = {s: Pieza(np.array(b), 0)}
        pz = self.cache[s]
        dx, dy = self.sacude(t)
        y = self.util * (.42 if self.piezas["u"] is not None else .5)
        entra = sale(_p(t, 0, .25))
        quieto = _p(t, .1 + self.sube, .2)
        pega(c, pz, self.w / 2 + dx, y + dy + (1 - entra) * 300, (1.0 + .09 * (1 - sale(quieto))) if quieto > 0 else 1.0, -1.5)
        u = self.piezas["u"]
        if u is not None:
            z = sale(_p(t, .3, .35))
            if z > 0:
                pega(c, u, self.w / 2 + (1 - z) * self.w, y + pz.h / 2 + u.h / 2 + 14)
        a = .4 + self.sube
        if self.dur > a + .5:
            rx = min(self.w * .47, pz.w * .56)
            trazo(c, circulo_mano(self.w / 2, y + 4, rx, pz.h * .5, self.i), vaiven(_p(t, a, .5)), self.lapiz, 6)
        return c

    # — una idea en pocas palabras, con resaltador
    def _arma_idea(self):
        f, ls, lh = cabe(self.d["texto"], "serif", int(self.w * .82), int(self.util * .7), 104 if self.v else 96, lineas=6)
        self.pal, n = [], 0
        tot = len(self.d["texto"].split())
        paso = min(.26, max(.08, self.dur * .5 / max(1, tot)))
        clave = {re.sub(r"\W", "", x).lower() for x in str(self.d.get("clave") or "").split()}
        y0 = self.util * .5 - lh * len(ls) / 2
        for i, l in enumerate(ls):
            x = (self.w - _ancho(f, l)) / 2
            for w in l.split():
                an = _ancho(f, w)
                marca = re.sub(r"\W", "", w).lower() in clave
                o = 10 + int(lh * .2)
                im = Image.new("RGBA", (int(an) + 2 * o, lh + 8), self.tinta + (0,))
                ImageDraw.Draw(im).text((o, 4), w, font=f, fill=self.tinta + (255,))
                self.pal.append((Pieza(np.array(im), 0), x + an / 2, y0 + i * lh + lh / 2, .08 + n * paso, marca, an, lh))
                self.suena(.08 + n * paso, "tecla", .3)
                x += _ancho(f, w + " ")
                n += 1
        self.a = .2 + n * paso
        if any(p[4] for p in self.pal):
            self.suena(self.a, "marcador", .5)

    def dibuja_idea(self, t):
        c = self.lienzo(t)
        z = 1 + .03 * t / self.dur
        cx, cy = self.w / 2, self.util / 2
        k = 0
        for pz, x, y, a, marca, an, lh in self.pal:
            if marca:
                q = vaiven(_p(t, self.a + k * .16, .3))
                k += 1
                if q > 0:
                    x1, y1 = cx + (x - an / 2 - 8 - cx) * z, cy + (y - lh * .26 - cy) * z
                    x2, y2 = x1 + (an + 16) * z * q, y1 + lh * .62 * z
                    zc = c[int(y1):int(y2), int(max(0, x1)):int(min(self.w, x2))]
                    col = np.array((236, 200, 70) if not self.oscuro else self.L["acento"], np.uint8)
                    if zc.size:
                        zc[:] = cv2.multiply(zc, np.full_like(zc, col), scale=1 / 255) if not self.oscuro else cv2.addWeighted(zc, .35, np.full_like(zc, col), .65, 0)
            q = _p(t, a, .16)
            if q > 0:
                pega(c, pz, cx + (x - cx) * z, cy + (y - cy) * z, z * (.8 + .2 * rebota(q)))
        return c

    # — un mapa que la pluma dibuja
    def _arma_mapa(self):
        m = self.d.get("_mapa")
        if not m:
            return self._cambia("foto" if self.imgs else "idea")
        W, H = self.w * .62, self.util * (.5 if self.v else .7)
        area = lambda a: float(np.prod(a.max(0) - a.min(0)))      # noqa: E731
        lug = [a for r in m["lugares"] for a in r]
        mayor = max(map(area, lug))
        todo = np.vstack([a for a in lug if area(a) > mayor * .04])      # las islitas lejanas no encogen el mapa
        (x0, y0), (x1, y1) = todo.min(0), todo.max(0)
        k = min(W / max(1e-3, x1 - x0), H / max(1e-3, y1 - y0))
        ox, oy = self.w / 2 - k * (x0 + x1) / 2, self.util * .55 - k * (y0 + y1) / 2
        pas = lambda a: a * k + (ox, oy)                      # noqa: E731
        base = np.zeros((self.h, self.w, 4), np.uint8)
        base[..., :3] = self.tinta
        gs = [np.round(np.clip(pas(a), -3000, 4000) * 8).astype(np.int32) for r in m["marco"] for a in r]
        for g in gs:
            cv2.fillPoly(base, [g], self.tinta + (22,), cv2.LINE_AA, 3)
        cv2.polylines(base, gs, True, self.tinta + (170,), 2, cv2.LINE_AA, 3)
        self.piezas["b"] = Pieza(base, 0)
        self.rutas, llena = [], np.zeros((self.h, self.w, 4), np.uint8)
        llena[..., :3] = self.L["acento"]
        for r in m["lugares"]:
            gs = [np.round(pas(a) * 8).astype(np.int32) for a in r]
            cv2.fillPoly(llena, gs, self.L["acento"] + (165,), cv2.LINE_AA, 3)
            self.rutas.append(pas(max(r, key=len)))
        self.piezas["l"] = Pieza(llena, 0)
        self.piezas["p"] = Pieza(pluma(int(min(self.w, self.h) * .3)), 14)
        self.piezas["n"] = self.etiqueta(self.d.get("texto") or m["nombre"], int(self.w * .8), 48, 2, "serif")
        self.tr = min(1.8, self.dur * .5)
        self.suena(.15, "pluma", .5)
        self.suena(.15 + self.tr * .5, "pluma", .45)
        self.suena(.2 + self.tr, "golpe", .5)

    def dibuja_mapa(self, t):
        c = self.lienzo(t)
        pega(c, self.piezas["b"], self.w / 2, self.h / 2)
        q = vaiven(_p(t, .12, self.tr))
        n = len(self.rutas)
        if q >= 1:
            pega(c, self.piezas["l"], self.w / 2, self.h / 2)
        punta = None
        for k, r in enumerate(self.rutas):
            z = max(0.0, min(1.0, q * n - k))
            punta = trazo(c, np.vstack([r, r[:1]]), z, self.L["acento"], 5) or punta
        u = _p(t, .12 + self.tr, .3)
        if punta and u < 1:
            pz = self.piezas["p"]
            pega(c, pz, punta[0] + pz.w / 2 + cae(u) * self.w, punta[1] - pz.h / 2 + cae(u) * 300, 1, math.sin(t * 9) * 3)
        e = sale(_p(t, .3, .36))
        if e > 0:
            pega(c, self.piezas["n"], self.w / 2 - (1 - e) * self.w, self.piezas["n"].h / 2 + self.util * .05, 1, -1.6)
        return c

    # — el cierre: de dónde salió todo
    def _arma_creditos(self):
        self.piezas["t"] = Pieza(letrero(self.d["texto"], "serif", self.tinta, int(self.w * .84), int(self.util * .22), 60, lineas=3), 0)
        ls = self.d.get("lineas") or []
        W, H = int(self.w * .86), int(self.h * .93 - (self.piezas["t"].h + self.h * .1))
        s = 26 if self.v else 22
        while True:
            f = fuente("letra", s)
            out = [y for x in ls for y in parte(x, f, W)]
            lh = int(s * 1.38)
            if len(out) * lh <= H or s <= 11:
                break
            s -= 1
        im = Image.new("RGBA", (W + 8, max(10, lh * len(out) + 8)), self.tinta + (0,))
        d = ImageDraw.Draw(im)
        for i, x in enumerate(out):
            d.text((4, 4 + i * lh), x, font=f, fill=self.tinta + (235,))
        self.piezas["l"] = Pieza(np.array(im), 0)
        self.suena(0, "pagina", .5)

    def dibuja_creditos(self, t):
        c = self.lienzo(t)
        a, b = self.piezas["t"], self.piezas["l"]
        e = sale(_p(t, 0, .4))
        y = self.h * .045 + a.h / 2
        pega(c, a, self.w / 2, y - (1 - e) * 300)
        u = sale(_p(t, .2, .4))
        pega(c, b, self.w / 2, y + a.h / 2 + 16 + b.h / 2 + (1 - u) * self.h)
        return c

    # — el sello que cae encima
    def _arma_sello(self):
        self.piezas["sello"] = Pieza(sello(self.d["sello"], self.L["acento"] if self.look != "plano" else (222, 70, 60), int(min(self.w, self.h) * .56)), 0)
        self.ts = max(1.1, self.dur * .55)
        self.suena(self.ts + .13, "sello", .9)
        self.golpe(self.ts + .14)

    def _sin_foto(self):
        self._cambia("idea")

    def _cambia(self, tipo):
        """Si a la toma le falta con qué, se cuenta de otra forma: nunca un cuadro vacío."""
        self.tipo = tipo
        if tipo == "idea":
            self.d = dict(self.d, texto=self.d.get("texto") or self.d.get("detalle") or animar._txt(self.d.get("narracion"), 60))
        getattr(self, "_arma_" + tipo)()

    def dibuja(self, t):
        c = getattr(self, "dibuja_" + self.tipo)(t)
        if "sello" in self.piezas and t > self.ts:
            q = _p(t, self.ts, .14)
            pega(c, self.piezas["sello"], self.w * .56, self.util * (.36 if self.v else .4), 1.8 - .8 * cae(q), -11, alfa=min(1.0, .4 + q))
        if self.ia is not None:                              # siempre a la vista: nadie debe tomarla por una foto real
            pega(c, self.ia, self.ia.w / 2 + 14, self.ia.h / 2 + 10, 1, -.8)
        return c


# ============================================================================ CORTES
def _barre(img, k):
    k = int(k) | 1
    return cv2.blur(img, (k, 1)) if k > 2 else img


class Rasgado:
    """La toma anterior, tal cual quedó en su último cuadro, se rasga por la mitad y deja ver la siguiente."""
    dura = .5

    def __init__(self, img, i):
        h, w = img.shape[:2]
        rng = np.random.default_rng(i + 11)
        x = w / 2 + _borde_roto(h, rng, w * .03, 5)
        fibra = 9 + np.abs(_borde_roto(h, rng, 4, 4))
        xx = np.arange(w)[None]
        self.p = []
        for lado in (-1, 1):
            a = np.zeros((h, w, 4), np.uint8)
            a[..., :3] = img
            m = xx < x[:, None] if lado < 0 else xx >= x[:, None]
            b = (xx >= x[:, None]) & (xx < (x + fibra)[:, None]) if lado < 0 else (xx < x[:, None]) & (xx >= (x - fibra)[:, None])
            a[b, :3] = (246, 243, 236)
            a[..., 3] = (m | b) * 255
            self.p.append((Pieza(a, 24, .6), lado))

    def pinta(self, c, t):
        q = vaiven(min(1.0, t / self.dura))
        h, w = c.shape[:2]
        for pz, s in self.p:
            pega(c, pz, w / 2 + s * q * w * .85, h / 2, 1 + .08 * q, s * 13 * q)
        return c


class Barrido:
    dura = .32

    def __init__(self, img, i):
        self.img, self.s = img, 1 if i % 4 == 1 else -1

    def pinta(self, c, t):
        q = t / self.dura
        w = c.shape[1]
        x = int(w * vaiven(q))                               # las dos tomas van pegadas, como si la cámara girara de una a la otra
        dos = np.hstack([self.img, c] if self.s > 0 else [c, self.img])
        x = x if self.s > 0 else w - x
        return _barre(dos[:, x:x + w].copy(), 90 * (1 - abs(2 * q - 1)))


class Acercado:
    dura = .34

    def __init__(self, img, i):
        self.img = img

    def pinta(self, c, t):
        q = t / self.dura
        h, w = c.shape[:2]
        if q < .45:
            u = cae(q / .45)
            r = cv2.warpAffine(self.img, cv2.getRotationMatrix2D((w / 2, h / 2), 0, 1 + 1.3 * u), (w, h), borderMode=cv2.BORDER_REPLICATE)
            return cv2.blur(r, (int(16 * u) | 1,) * 2)
        u = 1 - sale((q - .45) / .55)
        r = cv2.warpAffine(c, cv2.getRotationMatrix2D((w / 2, h / 2), 0, 1 + .35 * u), (w, h), borderMode=cv2.BORDER_REPLICATE)
        return cv2.blur(r, (int(16 * u) | 1,) * 2)


CORTES = {"rasgado": (Rasgado, "rasga", .8), "barrido": (Barrido, "soplo", .55), "acercado": (Acercado, "soplo", .5)}


def corte_de(i, n):
    """Cuál corte va antes de la toma i: el papel rasgado se guarda para algunos momentos (y siempre para la última)."""
    return "rasgado" if i % 4 == 2 or i == n - 1 else "barrido" if i % 2 else "acercado"


# ============================================================================ ACABADO DE CINE
class Acabado:
    def __init__(self, look, w, h):
        self.look = look
        yy, xx = np.ogrid[0:h, 0:w]
        r = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
        m = 1 - np.clip(r, 0, 2) ** 1.1 * {"pergamino": .23, "archivo": .05, "plano": .12, "periodico": .07}[look]
        if look != "pergamino":                              # líneas finas de televisor viejo
            m = m * (1 - .1 * .5 * (1 + np.sin(2 * math.pi * np.arange(h)[:, None] / (h / 238.0 if h > w else h / 160.0))))
        self.m = np.dstack([np.clip(m * 255, 0, 255).astype(np.uint8)] * 3)
        rng = np.random.default_rng(7)
        s = 4.5                                              # más grano se ve igual y multiplica el peso del archivo
        self.g = [np.dstack([np.clip(rng.normal(128, s, (h, w)), 0, 255).astype(np.uint8)] * 3) for _ in range(5)]
        x = np.arange(256, dtype=np.float32)
        if look == "pergamino":
            t = [np.clip(((x * k + l) - 128) * 1.06 + 128, 0, 255) for k, l in ((1.05, 6), (.98, 4), (.86, 2))]
            self.lut = np.dstack([v.astype(np.uint8) for v in t]).reshape(1, 256, 3)
        else:
            self.lut = None
        d = max(1, round(w / 720))
        self.d = d

    def pinta(self, f, k):
        if self.lut is not None:
            f = cv2.LUT(f, self.lut)
        else:                                                # el rojo y el azul apenas corridos, y un halo en lo más claro
            r, g, b = cv2.split(f)
            r = cv2.warpAffine(r, np.float32([[1, 0, -self.d], [0, 1, 0]]), (f.shape[1], f.shape[0]), borderMode=cv2.BORDER_REPLICATE)
            b = cv2.warpAffine(b, np.float32([[1, 0, self.d], [0, 1, 0]]), (f.shape[1], f.shape[0]), borderMode=cv2.BORDER_REPLICATE)
            f = cv2.merge([r, g, b])
            q = cv2.resize(f, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
            q = cv2.GaussianBlur(cv2.subtract(q, (190, 190, 190, 0)), (0, 0), 3)
            f = cv2.addWeighted(f, 1, cv2.resize(q, (f.shape[1], f.shape[0])), .5, 0)
        f = cv2.multiply(f, self.m, scale=1 / 255)
        return cv2.addWeighted(f, 1, self.g[k % len(self.g)], 1, -128)


# ============================================================================ SONIDOS DE PAPEL (hechos aquí, sin archivos)
SR = 44100


def _banda(n, lo, hi, seed):
    f = np.fft.rfft(np.random.default_rng(seed).normal(0, 1, n))
    q = np.fft.rfftfreq(n, 1 / SR)
    f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4)
    x = np.fft.irfft(f, n)
    return x / (np.abs(x).max() + 1e-9)


@functools.lru_cache(maxsize=64)
def sonido(tipo, v=0):
    def t(d):
        return np.arange(int(SR * d)) / SR
    if tipo == "soplo":
        x = t(.38)
        u = x / .38
        return (_banda(len(x), 200, 700, v) * (1 - u) + _banda(len(x), 700, 2600, v + 9) * u) * np.sin(np.pi * u) ** 2
    if tipo in ("golpe", "sello"):
        x = t(.32)
        f = 42 + 110 * np.exp(-x * 20)
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 12) + _banda(len(x), 60, 900, v) * np.exp(-x * 60) * .7
        return y + (_banda(len(x), 1500, 6000, v + 1) * np.exp(-x * 120) * .5 if tipo == "sello" else 0)
    if tipo == "tecla":
        x = t(.05)
        return _banda(len(x), 1300, 6000, v) * np.exp(-x * 150)
    if tipo == "papel":
        x = t(.3)
        m = np.interp(x, np.linspace(0, .3, 24), np.abs(np.random.default_rng(v + 3).normal(0, 1, 24)))
        return _banda(len(x), 1300, 7000, v) * m * np.exp(-x * 9) * .8
    if tipo == "rasga":
        x = t(.48)
        m = .55 + .45 * np.interp(x, np.linspace(0, .48, 60), np.random.default_rng(v + 5).random(60))
        return (_banda(len(x), 900, 6500, v) + .5 * _banda(len(x), 200, 700, v + 2)) * m * np.minimum(1, x / .03) * np.exp(-x * 3.6)
    if tipo == "pluma":
        x = t(.5)
        return _banda(len(x), 2600, 8000, v) * (.35 + .65 * np.abs(np.sin(2 * np.pi * 7 * x))) * np.sin(np.pi * x / .5) ** .6 * .5
    if tipo == "marcador":
        x = t(.32)
        return _banda(len(x), 1200, 4200, v) * np.sin(np.pi * x / .32) * .6
    if tipo == "pagina":
        x = t(.26)
        return _banda(len(x), 800, 5200, v) * np.exp(-((x - .09) / .05) ** 2)
    x = t(2.4)                                               # proyector de cine
    return _banda(len(x), 300, 3500, v) * (np.sin(2 * np.pi * 12 * x) > .6) * np.minimum(1, (2.4 - x) / .8) * .6


def colchon(n, cortes, look):
    """Un acompañamiento muy suave: un acorde largo que cambia con las tomas."""
    x = np.zeros(n, np.float32)
    acordes = [(110.0, 164.81, 220.0, 261.63), (87.31, 130.81, 220.0, 261.63), (130.81, 196.0, 261.63, 329.63), (98.0, 146.83, 246.94, 293.66)]
    ini = [c for k, c in enumerate(cortes) if k % 2 == 0] + [n / SR]
    for k, (a, b) in enumerate(zip(ini, ini[1:])):
        i0, i1 = int(a * SR), min(n, int((b + .8) * SR))
        t = np.arange(i1 - i0) / SR
        env = np.minimum(1, t / .7) * np.clip((t[-1] - t) / .8, 0, 1) if len(t) else t
        y = sum(np.sin(2 * np.pi * f * t + j) * (1 + .3 * np.sin(2 * np.pi * (.13 + .05 * j) * t)) / (j + 1.5) for j, f in enumerate(acordes[k % 4]))
        x[i0:i1] += (y * env).astype(np.float32)
    return x


def lee_wav(ruta):
    """→ la voz a 44100 Hz, sin el silencio del principio y del final."""
    with wave.open(ruta, "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            x = x[::2]
    if not len(x):
        return x
    e = np.convolve(np.abs(x), np.ones(441) / 441, "same") > max(.004, np.abs(x).max() * .02)
    k = np.where(e)[0]
    return x[max(0, k[0] - 900):k[-1] + 2600] if len(k) else x[:0]


def mezcla(voces, inicios, eventos, total, look, musica=True):
    """Voz + papel + acompañamiento (que baja cuando habla). → PCM int16."""
    n = int(total * SR) + 1
    v, s = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for x, a in zip(voces, inicios):
        if x is not None and len(x):
            i = int(a * SR)
            x = x[:n - i] / (np.abs(x).max() + 1e-6) * .82
            v[i:i + len(x)] += x
    for k, (t, tipo, g) in enumerate(eventos):
        y = sonido(tipo, k % 5)
        i = int(max(0, t) * SR)
        y = y[:max(0, n - i)]
        s[i:i + len(y)] += (y * g * .34).astype(np.float32)
    out = v + s
    if musica:
        habla = cv2.blur(np.abs(v)[None, ::64].copy(), (301, 1))[0]
        habla = np.interp(np.arange(n), np.arange(len(habla)) * 64, np.clip(habla * 14, 0, 1)).astype(np.float32)
        out = out + colchon(n, inicios, look) * .055 * (1 - .55 * habla)
    return (np.tanh(out * 1.05) * 32000).astype(np.int16)


# ============================================================================ SUBTÍTULOS EN PANTALLA
@functools.lru_cache(maxsize=8)
def _subt(texto, w, h):
    v = h > w
    t = letrero(texto, "letra", (250, 248, 242), int(w * .88), int(h * .1), 38 if v else 32, lineas=2, borde=4, cborde=(16, 14, 14))
    return Pieza(t, 0)


def trozos(texto, dur, palabras=6):
    """Los subtítulos en pedazos cortos, con su tiempo. → [(inicio, fin, texto)]."""
    out, cur = [], []
    for w in str(texto).split():
        cur.append(w)
        if len(cur) >= palabras or (len(cur) >= 3 and re.search(r"[.,;:?!]$", w)):
            k = len(cur)
            while k > 3 and len(cur[k - 1]) <= 3 and cur[k - 1].isalpha():
                k -= 1                                       # un renglón no termina en «y», «de», «que»
            out.append(" ".join(cur[:k]))
            cur = cur[k:]
    if cur:
        if out and len(cur) < 2:
            out[-1] += " " + " ".join(cur)
        else:
            out.append(" ".join(cur))
    tot, t, r = sum(len(x) + 2 for x in out) or 1, 0.0, []
    for x in out:
        d = dur * (len(x) + 2) / tot
        r.append((t, t + d, x))
        t += d
    return r


# ============================================================================ EL DOCUMENTAL COMPLETO
def _revisa(img):
    """¿El cuadro quedó vacío? (la revisión antes de entregar)."""
    g = cv2.cvtColor(cv2.resize(img, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    return float(g.std()) > 9 and float(cv2.Laplacian(g, cv2.CV_32F).std()) > 2.5


def hoja(cuadros, ruta, vertical):
    """Una hoja con el cuadro central de cada toma, numerados, para revisar de un vistazo."""
    if not cuadros:
        return ""
    w, h = (240, 427) if vertical else (400, 225)
    col = 6 if vertical else 4
    fil = math.ceil(len(cuadros) / col)
    s = np.full((fil * (h + 8) + 8, min(col, len(cuadros)) * (w + 8) + 8, 3), 28, np.uint8)
    for i, f in enumerate(cuadros):
        y, x = 8 + i // col * (h + 8), 8 + i % col * (w + 8)
        s[y:y + h, x:x + w] = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
        n = letrero(str(i + 1), "letra", (255, 255, 255), 80, 50, 34, lineas=1, borde=3, cborde=(0, 0, 0))
        a = n[..., 3:].astype(np.float32) / 255
        z = s[y + 4:y + 4 + n.shape[0], x + 4:x + 4 + n.shape[1]]
        z[:] = (z * (1 - a) + n[..., :3] * a).astype(np.uint8)
    Image.fromarray(s).save(ruta, quality=88)
    return ruta


def pinta(guion, salida, synth=None, progreso=None, cancela=None, tmp="", subtitulos=True, musica=True):
    """Hace el MP4, el .srt y la hoja de revisión. guion["tomas"] ya trae sus fotos en «_imgs» ([{"rgb", "pie"}]), «_clip» y «_mapa».
    → {"mp4", "srt", "hoja", "segundos", "tomas", "voz", "avisos"}."""
    ff = animar.ffmpeg_exe()
    if not ff:
        raise RuntimeError("falta el componente de video (imageio-ffmpeg)")
    w, h = TAM[guion["formato"]]
    look = guion["look"]
    fps = LOOKS[look]["fps"]
    tomas = guion["tomas"]
    avisa = progreso or (lambda p, e: None)
    voces, durs = [], []
    for i, d in enumerate(tomas):
        if cancela and cancela():
            raise RuntimeError("cancelado")
        x = None
        if synth and d.get("narracion"):
            try:
                src = synth(d["narracion"], os.path.join(tmp, f"voz{i}"))
                if src and os.path.exists(src):
                    x = lee_wav(animar.to_wav(src, os.path.join(tmp, f"voz{i}_44k.wav"), ff, SR))
            except Exception:                                # noqa: BLE001 (sin voz en esa toma: quedan los subtítulos)
                x = None
        voces.append(x if x is not None and len(x) else None)
        habla = len(voces[-1]) / SR if voces[-1] is not None else len(str(d.get("narracion") or "").split()) / 2.4
        durs.append(max(d.get("minimo", 2.2), habla + (.28 if i < len(tomas) - 1 else 1.2)))
        avisa(.22 * (i + 1) / len(tomas), "voz")
    ini = list(np.cumsum([0] + durs[:-1]))
    total = float(sum(durs))
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    mudo = os.path.join(tmp, "imagen.mp4")
    cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "faster", "-crf", "25", "-maxrate", "3200k", "-bufsize", "6400k",
           "-pix_fmt", "yuv420p", "-r", "30", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", mudo]
    errores = open(os.path.join(tmp, "ffmpeg.txt"), "w+b")   # a un archivo: por una tubería llena se quedaría trabado
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errores, creationflags=animar._no_window())
    acab = Acabado(look, w, h)
    srt, eventos, medios, avisos, usados = [], [], [], [], []
    ultimo, prev_fondo, k = None, "", 0
    try:
        for i, d in enumerate(tomas):
            dur = durs[i]
            tm = Toma(d, i, look, w, h, dur, prev_fondo)
            prev_fondo = tm.clase
            usados.append(tm.tipo)
            corte = None
            if ultimo is not None:
                nom = corte_de(i, len(tomas))
                cls, son, g = CORTES[nom]
                corte = cls(ultimo, i)
                eventos.append((ini[i], son, g))
            eventos += [(ini[i] + a, tp, g) for a, tp, g in tm.sonidos if a < dur]
            habla = len(voces[i]) / SR if voces[i] is not None else dur - .3
            subs = trozos(d["narracion"], habla) if d.get("narracion") else []
            srt += [(ini[i] + a, ini[i] + b, x) for a, b, x in subs]
            fin, medio, f = ini[i] + dur, None, None
            while k / fps < fin - 1e-6:
                if cancela and cancela():
                    raise RuntimeError("cancelado")
                t = max(0.0, k / fps - ini[i])
                limpio = tm.dibuja(t)
                f = corte.pinta(limpio, t) if corte is not None and t < corte.dura else limpio
                ultimo = f
                if medio is None and t >= dur * .72:
                    medio = f.copy()
                    if not _revisa(medio):
                        avisos.append(i + 1)
                s = next((x for a, b, x in subs if a <= t < b), "") if subtitulos else ""
                if s:
                    f = f.copy()
                    pega(f, _subt(s, w, h), w / 2, h * (.905 if h > w else .9))
                proc.stdin.write(acab.pinta(f, k).tobytes())
                k += 1
                if k % 12 == 0:
                    avisa(.22 + .74 * k / max(1, total * fps), "video")
            medios.append(medio if medio is not None else ultimo)
        proc.stdin.close()
        if proc.wait(timeout=900) != 0:
            errores.seek(0)
            raise RuntimeError("no se pudo armar el video (" + errores.read(200).decode("utf-8", "replace").strip() + ")")
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    finally:
        errores.close()
    pcm = os.path.join(tmp, "mezcla.wav")
    with wave.open(pcm, "wb") as o:
        o.setnchannels(1)
        o.setsampwidth(2)
        o.setframerate(SR)
        o.writeframes(mezcla(voces, ini, eventos, total, look, musica).tobytes())
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", mudo, "-i", pcm, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", salida], check=True, capture_output=True, creationflags=animar._no_window(), timeout=600)
    base = os.path.splitext(salida)[0]
    with open(base + ".srt", "w", encoding="utf-8") as fsrt:
        fsrt.write("\n".join(f"{n}\n{animar.srt_time(a)} --> {animar.srt_time(b)}\n{x}\n" for n, (a, b, x) in enumerate(srt, 1)))
    avisa(1.0, "listo")
    return {"mp4": salida, "srt": base + ".srt", "hoja": hoja(medios, base + " (tomas).jpg", h > w), "segundos": round(total, 1), "tomas": len(tomas), "voz": any(x is not None for x in voces), "avisos": avisos,
            "tipos": usados}


__all__ = ["LOOKS", "TAM", "abre", "carga_tijera", "silueta", "pinta", "trozos", "corte_de"]
