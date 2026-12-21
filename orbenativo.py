"""12.114: el orbe flotante dibujado por Jarvis mismo, píxel a píxel y con transparencia real.

Así lo hacen los asistentes y widgets de escritorio en Windows (ventanas «layered» con un canal alfa por píxel): lo que
no es orbe es 100 % transparente, no se ve ningún recuadro y los clics pasan a la ventana de atrás. La página web del
orbe (12.89) no podía: la ventana de pywebview 6 en Windows siempre es un rectángulo opaco.

Lógica pura (sin ventanas): aquí solo se pinta cada cuadro. numpy se importa dentro de las funciones.
Cada cuadro sale en BGRA con alfa premultiplicado, que es lo que pide UpdateLayeredWindow.
"""
import math
import re

FPS_ACTIVE = 30
FPS_IDLE = 15
SPHERE = .60          # radio de la esfera (1 = borde de la ventana)
MODES = ("idle", "listening", "awaiting", "thinking", "speaking")


def hex_rgb(h):
    h = str(h).lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def env_at(env, t0, fps, now):
    """El valor del ritmo de la voz (0..1) en este instante; 0 si no hay o ya terminó."""
    if not env or t0 is None:
        return 0.0
    i = int((now - t0) * (fps or 30))
    if i < 0 or i >= len(env):
        return 0.0
    try:
        return max(0.0, min(1.0, float(env[i])))
    except (TypeError, ValueError):
        return 0.0


def intensity(mode, level=0.0, beat=0.0):
    """Qué tan encendido está el orbe según lo que hace Jarvis."""
    level, beat = max(0.0, min(1.0, level)), max(0.0, min(1.0, beat))
    if mode in ("listening", "awaiting"):
        return .82 + .35 * level
    if mode == "thinking":
        return .85
    if mode == "speaking":
        return .8 + .4 * beat
    return .58


def spin(mode):
    return {"thinking": 2.6, "speaking": 1.3, "listening": 1.1, "awaiting": 1.1}.get(mode, .55)


def fps_for(mode, flash=0.0):
    return FPS_ACTIVE if mode in ("listening", "awaiting", "thinking", "speaking") or flash > 0 else FPS_IDLE


# ───────────────────────── 12.116: lo que el orbe muestra además de su estado ─────────────────────────
SHAPE_POINTS = 900               # partículas para formar números e íconos
SHAPE_IN, SHAPE_HOLD, SHAPE_OUT = .7, 5.0, .8
WARN = (1.0, .72, .25)
RED = (1.0, .26, .32)
GREEN = (.25, 1.0, .55)
_OK = re.compile(r"^(?:listo|hecho|ya (?:est|qued|lo)|perfecto|claro, ya|abr[ií]|puse|guard[eé]|envi[eé]|agend[eé]|anot[eé]|cre[eé]|"
                 r"program[eé]|activ[eé]|desactiv[eé]|cerr[eé]|subo|baj[eé]|sub[ií])\b", re.I)
_ERR = re.compile(r"^(?:no pude|no se pudo|no logr[eé]|hubo un (?:error|problema)|error|fall[oó]|lo siento, no|"
                  r"no encontr[eé]|no tengo acceso|ahora no (?:hay|puedo))\b", re.I)


def result_kind(msg):
    """¿La respuesta dice que algo salió bien («Listo…») o mal («No pude…»)? → "ok", "err" o None."""
    m = str(msg or "").strip().lstrip("¡¿✅❌⚠️ ").strip()
    if _ERR.match(m):
        return "err"
    if _OK.match(m):
        return "ok"
    return None


def weather_icon(text):
    """El ícono del clima según la frase del clima. → sol, luna, nube, lluvia o tormenta."""
    t = str(text or "").lower()
    if re.search(r"tormenta|el[eé]ctric|rayo", t):
        return "tormenta"
    if re.search(r"lluvi|llovizn|chubasc|aguacero", t):
        return "lluvia"
    if re.search(r"nublad|nubes|cubierto|niebla|bruma", t):
        return "nube"
    return "sol"


def weather_temp(text):
    m = re.search(r"(-?\d+)\s*(?:grados|°)", str(text or ""))
    return f"{m.group(1)}°" if m else ""


def _font(size):
    from PIL import ImageFont
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size)
    except TypeError:                                                           # Pillow viejo
        return ImageFont.load_default()


def shape_mask(kind, value, S=200):
    """Dibuja en blanco (sobre negro) un texto corto o un ícono, para que las partículas lo formen."""
    from PIL import Image, ImageDraw
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    if kind == "text":
        txt = str(value)[:6]
        size = int(S * (.46 if len(txt) <= 3 else .36 if len(txt) <= 5 else .3))
        f = _font(size)
        box = d.textbbox((0, 0), txt, font=f)
        w, h = box[2] - box[0], box[3] - box[1]
        d.text(((S - w) / 2 - box[0], (S - h) / 2 - box[1]), txt, fill=255, font=f)
        return im
    c, w = S / 2, max(3, S // 22)
    cloud = [(.30, .58, .17), (.47, .46, .22), (.66, .56, .17), (.50, .62, .16)]
    if value == "sol":
        d.ellipse((c - S * .2, c - S * .2, c + S * .2, c + S * .2), fill=255)
        for k in range(8):
            a = k * math.pi / 4
            d.line((c + math.cos(a) * S * .28, c + math.sin(a) * S * .28, c + math.cos(a) * S * .4, c + math.sin(a) * S * .4),
                   fill=255, width=w)
    elif value == "luna":
        d.ellipse((c - S * .26, c - S * .26, c + S * .26, c + S * .26), fill=255)
        d.ellipse((c - S * .12, c - S * .34, c + S * .34, c + S * .14), fill=0)
    else:
        dy = -S * .08 if value in ("lluvia", "tormenta") else 0
        for x, y, r in cloud:
            d.ellipse((S * (x - r), S * (y - r) + dy, S * (x + r), S * (y + r) + dy), fill=255)
        if value == "lluvia":
            for x in (.32, .5, .68):
                d.line((S * x, S * .7, S * (x - .05), S * .86), fill=255, width=w)
        elif value == "tormenta":
            d.polygon([(S * .52, S * .62), (S * .4, S * .8), (S * .5, S * .8), (S * .44, S * .95), (S * .62, S * .74),
                       (S * .52, S * .74), (S * .58, S * .62)], fill=255)
    return im


def shape_points(mask, n=SHAPE_POINTS, seed=7):
    """Reparte n puntos sobre lo blanco de la máscara. → arreglo (n, 2) entre -1 y 1, o None si está vacía."""
    import numpy as np
    a = np.asarray(mask, np.uint8)
    ys, xs = np.nonzero(a > 127)
    if len(xs) == 0:
        return None
    pick = np.random.default_rng(seed).choice(len(xs), n, replace=len(xs) < n)
    S = a.shape[0]
    jitter = np.random.default_rng(seed + 1).random((n, 2)) - .5
    return (np.stack([xs[pick], ys[pick]], 1) + jitter) / (S / 2) - 1


def shape_mix(age):
    """Cuánto está formada la figura (0..1) según los segundos desde que se pidió; None = ya terminó."""
    if age < 0 or age > SHAPE_IN + SHAPE_HOLD + SHAPE_OUT:
        return None
    if age < SHAPE_IN:
        x = age / SHAPE_IN
    elif age < SHAPE_IN + SHAPE_HOLD:
        x = 1.0
    else:
        x = 1 - (age - SHAPE_IN - SHAPE_HOLD) / SHAPE_OUT
    return x * x * (3 - 2 * x)                                                  # entra y sale suave


def timer_color(frac):
    return RED if frac < .08 else WARN if frac < .2 else None


MENU = (("panel", "Panel"), ("mic", "Micrófono"), ("captura", "Captura"), ("hora", "Hora"), ("clima", "Clima"),
        ("quitar", "Quitar"))
MENU_GAP, MENU_BTN = 40, 21      # píxeles lógicos: del borde del orbe al centro de cada botón, y radio del botón


def menu_layout(n, s, k=len(MENU)):
    """El menú radial (clic derecho): tamaño de la ventana M y el centro y radio de cada botón (píxeles físicos)."""
    rb = MENU_BTN * s
    rr = n / 2 + MENU_GAP * s
    M = int(round(2 * (rr + rb + 16 * s)))
    c = M / 2
    out = []
    for i in range(k):
        a = -math.pi / 2 + 2 * math.pi * i / k
        out.append((c + math.cos(a) * rr, c + math.sin(a) * rr, rb))
    return M, out


def menu_hit(layout, x, y):
    """¿Qué botón quedó bajo el clic? → índice o None."""
    for i, (cx, cy, rb) in enumerate(layout[1]):
        if (x - cx) ** 2 + (y - cy) ** 2 <= (rb * 1.15) ** 2:
            return i
    return None


def _icon(d, name, cx, cy, r, col, w):
    """Íconos sencillos de línea, dibujados (sin imágenes)."""
    if name == "panel":
        d.rounded_rectangle((cx - r * .62, cy - r * .5, cx + r * .62, cy + r * .5), radius=r * .15, outline=col, width=w)
        d.line((cx - r * .62, cy - r * .22, cx + r * .62, cy - r * .22), fill=col, width=w)
    elif name == "mic":
        d.rounded_rectangle((cx - r * .22, cy - r * .62, cx + r * .22, cy + r * .12), radius=r * .22, outline=col, width=w)
        d.arc((cx - r * .42, cy - r * .42, cx + r * .42, cy + r * .32), 0, 180, fill=col, width=w)
        d.line((cx, cy + r * .32, cx, cy + r * .6), fill=col, width=w)
    elif name == "captura":
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            x0, y0 = cx + sx * r * .58, cy + sy * r * .48
            d.line((x0, y0, x0 - sx * r * .3, y0), fill=col, width=w)
            d.line((x0, y0, x0, y0 - sy * r * .3), fill=col, width=w)
        d.ellipse((cx - r * .16, cy - r * .16, cx + r * .16, cy + r * .16), outline=col, width=w)
    elif name == "hora":
        d.ellipse((cx - r * .58, cy - r * .58, cx + r * .58, cy + r * .58), outline=col, width=w)
        d.line((cx, cy, cx, cy - r * .38), fill=col, width=w)
        d.line((cx, cy, cx + r * .28, cy + r * .1), fill=col, width=w)
    elif name == "clima":
        d.ellipse((cx - r * .5, cy - r * .1, cx - r * .05, cy + r * .35), outline=col, width=w)
        d.ellipse((cx - r * .22, cy - r * .42, cx + r * .32, cy + r * .12), outline=col, width=w)
        d.ellipse((cx + r * .05, cy - r * .08, cx + r * .55, cy + r * .35), outline=col, width=w)
    elif name == "quitar":
        d.line((cx - r * .4, cy - r * .4, cx + r * .4, cy + r * .4), fill=col, width=w)
        d.line((cx - r * .4, cy + r * .4, cx + r * .4, cy - r * .4), fill=col, width=w)


def menu_layer(M, layout, s, colors, hover=None, mic_on=True, grow=1.0):
    """Dibuja el fondo y los botones del menú radial. → arreglo (M, M, 4) float premultiplicado (RGB, A), 0..1."""
    import numpy as np
    from PIL import Image, ImageDraw
    pal = [tuple(int(255 * v) for v in hex_rgb(h)) for h in colors]
    up = 2                                                                      # se dibuja al doble y se reduce: bordes suaves
    im = Image.new("RGBA", (M * up, M * up), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = M * up / 2
    rr = c - 2
    d.ellipse((c - rr, c - rr, c + rr, c + rr), fill=(6, 9, 22, int(205 * grow)))          # cristal oscuro: recibe los clics
    d.ellipse((c - rr, c - rr, c + rr, c + rr), outline=pal[0] + (int(90 * grow),), width=max(1, int(1.2 * s * up)))
    f = _font(max(9, int(10.5 * s * up)))
    w = max(2, int(2.0 * s * up))
    for i, (cx, cy, rb) in enumerate(layout):
        name, label = MENU[i]
        cx, cy = c + (cx - M / 2) * up * grow, c + (cy - M / 2) * up * grow
        rb = rb * up
        hot = i == hover
        ring = (255, 90, 110) if name == "quitar" else pal[0]
        d.ellipse((cx - rb, cy - rb, cx + rb, cy + rb), fill=(14, 20, 44, 235) if not hot else ring[:3] + (90,),
                  outline=ring + (255,), width=w)
        col = (255, 255, 255, 255) if hot else (225, 238, 255, 255)
        if name == "mic" and not mic_on:
            col = (150, 160, 180, 255)
        _icon(d, name, cx, cy - rb * .08, rb * .78, col, w)
        box = d.textbbox((0, 0), label, font=f)
        tw = box[2] - box[0]
        d.text((cx - tw / 2, cy + rb + 2 * up), label, font=f, fill=(235, 242, 255, 255),
               stroke_width=max(1, up), stroke_fill=(4, 6, 16, 255))
    im = im.resize((M, M), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    rgb = a[..., :3] * a[..., 3:4]
    return np.concatenate([rgb, a[..., 3:4]], -1)


def compose_menu(orb_bgra, n, menu_rgba):
    """Pone el orbe (bytes BGRA premultiplicados de n×n) en el centro del menú. → bytes BGRA premultiplicados de M×M."""
    import numpy as np
    M = menu_rgba.shape[0]
    base = menu_rgba.copy()
    o = np.frombuffer(orb_bgra, np.uint8).reshape(n, n, 4).astype(np.float32) / 255
    orb = np.concatenate([o[..., [2, 1, 0]], o[..., 3:4]], -1)
    x0 = (M - n) // 2
    reg = base[x0:x0 + n, x0:x0 + n]
    base[x0:x0 + n, x0:x0 + n] = orb + reg * (1 - orb[..., 3:4])
    out = np.empty((M, M, 4), np.uint8)
    out[..., 0] = (base[..., 2] * 255 + .5).astype(np.uint8)
    out[..., 1] = (base[..., 1] * 255 + .5).astype(np.uint8)
    out[..., 2] = (base[..., 0] * 255 + .5).astype(np.uint8)
    out[..., 3] = (base[..., 3] * 255 + .5).astype(np.uint8)
    return out.tobytes()


def fib_sphere(n):
    """n puntos repartidos parejo sobre una esfera (para el orbe 3D)."""
    import numpy as np
    i = np.arange(n) + .5
    phi = np.arccos(1 - 2 * i / n)
    th = math.pi * (1 + 5 ** .5) * i
    return np.stack([np.cos(th) * np.sin(phi), np.cos(phi), np.sin(th) * np.sin(phi)], 1)


class Painter:
    """Pinta el orbe de un tamaño (en píxeles físicos). style3d: esfera de partículas con anillos (12.110)."""

    def __init__(self, size, colors, style3d=False, points=420):
        import numpy as np
        self.np = np
        self.n = n = max(24, int(size))
        c = (n - 1) / 2
        y, x = np.mgrid[0:n, 0:n].astype(np.float32)
        self.dx, self.dy = (x - c) / (n / 2), (y - c) / (n / 2)
        self.r = np.hypot(self.dx, self.dy)
        self.ang = np.arctan2(self.dy, self.dx)
        self.aa = 1.6 / (n / 2)                              # el ancho del borde suave (≈1,5 píxeles)
        self.pal = [np.array(hex_rgb(h), np.float32) for h in colors]
        self.style3d = bool(style3d)
        self.pts = fib_sphere(points).astype(np.float32) if style3d else None
        self.outside = self.r > .985                         # las esquinas: siempre 100 % transparentes

    # ── piezas ──
    def _splat(self, img, xs, ys, cols, ws):
        """Pone puntos de luz con suavizado (repartidos entre los 4 píxeles vecinos)."""
        np, n = self.np, self.n
        x0, y0 = np.floor(xs).astype(np.int32), np.floor(ys).astype(np.int32)
        fx, fy = xs - x0, ys - y0
        for ox, oy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            xi, yi = x0 + ox, y0 + oy
            ok = (xi >= 0) & (xi < n) & (yi >= 0) & (yi < n)
            ww = (w * ws)[ok]
            for ch in range(3):
                np.add.at(img[..., ch], (yi[ok], xi[ok]), ww * cols[ok, ch])

    def _soft(self, img):
        """Un brillo suave alrededor de cada punto (desenfoque barato de 3×3)."""
        p = self.np.pad(img, ((1, 1), (1, 1), (0, 0)))
        return (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 4 * p[1:-1, 1:-1]) / 8

    def frame(self, t, mode="idle", level=0.0, beat=0.0, flash=0.0, extras=None):
        """→ bytes BGRA premultiplicados de n×n. extras (12.116): notices, timer, mic, net_off, battery_low, dim,
        result (("ok"|"err", fuerza)), shape ((puntos, mezcla))."""
        np, pal, r, ang = self.np, self.pal, self.r, self.ang
        ex = extras or {}
        inten = intensity(mode, level, beat) + .5 * max(0.0, flash)
        if ex.get("dim"):
            inten *= .45                                                        # no molestar: tenue
        R = SPHERE * (1 + .07 * beat + .05 * (level if mode in ("listening", "awaiting") else 0)
                      + .015 * math.sin(t * 1.6))
        sp = spin(mode)
        hot = pal[1] if mode == "thinking" else pal[0]

        # halo de luz alrededor (se desvanece antes del borde de la ventana)
        out = np.clip((r - R) / (1 - R), 0, 1)
        halo = np.where(r > R, (1 - out) ** 2.4, 0) * (.42 * inten)
        swirl = .5 + .5 * np.sin(ang * 2 + t * sp * .8)
        hcol = hot[None, None, :] * (1 - swirl[..., None]) + pal[2][None, None, :] * swirl[..., None]
        light = hcol * halo[..., None]

        # anillo que gira (un arco de luz)
        Rr = R * 1.3
        arc = np.exp(-((r - Rr) / .018) ** 2) * (.5 + .5 * np.cos(ang - t * sp * 1.4)) ** 4 * (.9 * inten)
        arc2 = np.exp(-((r - Rr * 1.08) / .012) ** 2) * (.5 + .5 * np.cos(ang + t * sp * .9 + 2)) ** 6 * (.6 * inten)
        light += pal[0][None, None, :] * arc[..., None] + pal[2][None, None, :] * arc2[..., None]

        if ex.get("battery_low"):                                               # batería baja: el halo late en ámbar
            pulse = (.5 + .5 * math.sin(t * 3)) * .7
            light += np.array(WARN, np.float32)[None, None, :] * (halo * pulse)[..., None] * 1.6
            light += np.array(WARN, np.float32)[None, None, :] * self._ring(R * 1.06, .03, pulse * 1.1)[..., None]
        light += self._extras_light(t, R, ex)

        inside = np.clip((R - r) / self.aa + .5, 0, 1)
        shp = ex.get("shape")
        morph = 0.0 if not shp else float(shp[1])
        if self.style3d:
            sphere_c, sphere_a = self._sphere3d(t, R, sp, inten * (1 - morph), hot)
        else:
            sphere_c, sphere_a = self._sphere2d(t, R, sp, inten, hot)
        sphere_a = sphere_a * inside * (1 - .93 * morph)
        if morph > 0:                                                           # las partículas forman la figura
            light = light * (1 - .55 * morph) + self._morph(t, R, sp, shp[0], morph, hot)

        # luz (aditiva) → alfa = su canal más fuerte; luego la esfera encima
        la = np.clip(light.max(-1), 0, 1)
        lc = np.minimum(light, la[..., None])
        a = sphere_a + la * (1 - sphere_a)
        c = sphere_c * sphere_a[..., None] + lc * (1 - sphere_a[..., None])
        if flash > 0:                                        # destello (avisos, respuesta nueva)
            ring = np.exp(-((r - (R + (1 - R) * (1 - flash))) / .05) ** 2) * flash * .8
            add = np.array((1.0, .83, .43), np.float32) if flash > .9 else hot
            c = c + add[None, None, :] * ring[..., None]
            a = np.clip(a + ring, 0, 1)
        if morph > 0:                                                           # un cristal oscuro detrás: la figura se lee en cualquier fondo
            disc = np.clip((.97 - r) / self.aa + .5, 0, 1) * (.82 * morph)
            deep = np.array((.02, .03, .09), np.float32)
            c = c + deep[None, None, :] * (disc * (1 - a))[..., None]
            a = a + disc * (1 - a)
        mic = ex.get("mic")
        if mic == "off":                                                        # micrófono en pausa: gris y tenue
            g = c.mean(-1, keepdims=True)
            c, a = (c * .25 + g * .75) * .7, a * .7
        elif mic == "err":                                                      # micrófono con falla: rojo
            c = c * .45 + np.array(RED, np.float32)[None, None, :] * a[..., None] * .55
        a[self.outside] = 0
        a[a < 2 / 255] = 0                                   # lo casi invisible es invisible (y no recibe clics)
        c = np.minimum(np.clip(c, 0, 1), a[..., None])
        bgra = np.empty((self.n, self.n, 4), np.uint8)
        bgra[..., 0] = (c[..., 2] * 255 + .5).astype(np.uint8)
        bgra[..., 1] = (c[..., 1] * 255 + .5).astype(np.uint8)
        bgra[..., 2] = (c[..., 0] * 255 + .5).astype(np.uint8)
        bgra[..., 3] = (a * 255 + .5).astype(np.uint8)
        return bgra.tobytes()

    def _ring(self, radius, width, weight):
        return self.np.exp(-((self.r - radius) / width) ** 2) * weight

    def _extras_light(self, t, R, ex):
        """Luz aditiva de los avisos en órbita, el anillo del temporizador, sin internet y el destello del resultado."""
        np, r, ang = self.np, self.r, self.ang
        out = np.zeros(r.shape + (3,), np.float32)
        k = min(8, int(ex.get("notices") or 0))
        if k:                                                                   # avisos: puntos que giran en órbita
            orb_r = min(.93, R * 1.5)
            for i in range(k):
                a = t * .9 + 2 * math.pi * i / k
                x, y = math.cos(a) * orb_r, math.sin(a) * orb_r
                d2 = (self.dx - x) ** 2 + (self.dy - y) ** 2
                g = np.exp(-d2 / .0016) * 1.4 + np.exp(-d2 / .008) * .35                # el punto y su brillo
                out += np.array(WARN, np.float32)[None, None, :] * g[..., None]
        frac = ex.get("timer")
        if frac is not None:                                                    # temporizador: un anillo que se vacía
            frac = max(0.0, min(1.0, float(frac)))
            rr = min(.9, R * 1.62)
            top = np.mod(ang + math.pi / 2, 2 * math.pi)                        # 0 arriba, crece en sentido del reloj
            edge = np.clip((frac * 2 * math.pi - top) / .06 + .5, 0, 1)
            col = timer_color(frac) or tuple(self.pal[0])
            out += np.array(col, np.float32)[None, None, :] * (self._ring(rr, .02, 1.2) * edge)[..., None]
            out += self.pal[2][None, None, :] * self._ring(rr, .012, .18)[..., None]   # el riel, apenas
        if ex.get("net_off"):                                                   # sin internet: parpadeo rojo
            blink = max(0.0, math.sin(t * 5)) ** 2
            out += np.array(RED, np.float32)[None, None, :] * self._ring(R * 1.1, .025, .9 * blink)[..., None]
        res = ex.get("result")
        if res and res[1] > 0:                                                  # salió bien (verde) o mal (rojo)
            st = float(res[1])
            col = GREEN if res[0] == "ok" else RED
            out += np.array(col, np.float32)[None, None, :] * self._ring(R + (1 - R) * (1 - st) * .9, .05, st * 1.1)[..., None]
        return out

    def _morph(self, t, R, sp, targets, mix, hot):
        """Las partículas salen de la esfera y forman los números o el ícono (la hora, el clima)."""
        np, n = self.np, self.n
        if getattr(self, "_mpts", None) is None:
            self._mpts = fib_sphere(SHAPE_POINTS).astype(np.float32)
        p = self._mpts
        a = t * sp * .45
        x = p[:, 0] * math.cos(a) + p[:, 2] * math.sin(a)
        z = -p[:, 0] * math.sin(a) + p[:, 2] * math.cos(a)
        src = np.stack([x * R, p[:, 1] * R], 1)
        tg = np.asarray(targets, np.float32)[: len(p)] * .9
        if len(tg) < len(p):
            tg = np.concatenate([tg, tg[: len(p) - len(tg)]])
        wob = np.stack([np.sin(t * 2 + p[:, 0] * 9), np.cos(t * 2.3 + p[:, 1] * 9)], 1) * .006
        pos = src * (1 - mix) + (tg + wob) * mix
        half = n / 2
        depth = (z + 1) / 2
        cols = self.pal[1][None, :] * (1 - mix) * (1 - depth[:, None]) + hot[None, :] * (1 - (1 - mix) * (1 - depth[:, None]))
        cols = cols * (1 - .35 * mix) + np.array((1, 1, 1), np.float32)[None, :] * .35 * mix
        img = np.zeros((n, n, 3), np.float32)
        self._splat(img, (n - 1) / 2 + pos[:, 0] * half, (n - 1) / 2 + pos[:, 1] * half, cols,
                    np.full(len(p), 1.0 + .6 * mix, np.float32))
        return self._soft(self._soft(img)) * (1.6 + .6 * mix)

    def _sphere2d(self, t, R, sp, inten, hot):
        """La esfera de cristal con luz por dentro (como el orbe del HUD)."""
        np, pal, r, ang = self.np, self.pal, self.r, self.ang
        q = np.clip(r / R, 0, 1)
        s = .5 + .5 * np.sin(ang * 2 + t * sp + q * 4) * np.clip(q * 1.6, 0, 1)   # sin remolino duro en el centro
        col = hot[None, None, :] * (1 - s[..., None]) + pal[1][None, None, :] * s[..., None]
        core = np.exp(-(q ** 2) * 2.4)
        deep = np.array((.03, .04, .12), np.float32)
        body = deep[None, None, :] * (1 - core[..., None]) + col * (.25 + .9 * core[..., None] * inten)
        rim = np.exp(-((q - 1) / .09) ** 2) * .9
        body = body + pal[2][None, None, :] * rim[..., None] * inten
        hx, hy = self.dx + R * .32, self.dy + R * .38                       # el brillo de arriba a la izquierda
        spec = np.exp(-((hx / (R * .34)) ** 2 + (hy / (R * .22)) ** 2)) * .75
        body = body + spec[..., None]
        return np.clip(body, 0, 1), np.full(r.shape, .97, np.float32)

    def _sphere3d(self, t, R, sp, inten, hot):
        """La esfera de partículas: puntos que giran en 3D, con un núcleo que brilla y dos anillos inclinados."""
        np, pal, n = self.np, self.pal, self.n
        half = n / 2
        a = t * sp * .45
        ca, sa, tilt = math.cos(a), math.sin(a), .42
        p = self.pts
        x = p[:, 0] * ca + p[:, 2] * sa
        z = -p[:, 0] * sa + p[:, 2] * ca
        y = p[:, 1] * math.cos(tilt) - z * math.sin(tilt)
        z = p[:, 1] * math.sin(tilt) + z * math.cos(tilt)
        depth = (z + 1) / 2                                  # 1 = adelante
        xs, ys = (n - 1) / 2 + x * R * half, (n - 1) / 2 + y * R * half
        cols = pal[1][None, :] * (1 - depth[:, None]) + hot[None, :] * depth[:, None]
        img = np.zeros((n, n, 3), np.float32)
        self._splat(img, xs, ys, cols, (.3 + 1.1 * depth ** 1.5) * inten * 2.2)
        for k, (inc, spd, col) in enumerate(((1.1, 1.0, pal[0]), (-.7, -.7, pal[2]))):   # anillos
            u = np.linspace(0, 2 * math.pi, 150, endpoint=False, dtype=np.float32) + t * sp * spd
            rx, ry = np.cos(u) * 1.18, np.sin(u) * 1.18
            ry2, rz = ry * math.cos(inc), ry * math.sin(inc)
            d = (rz / 1.18 + 1) / 2
            self._splat(img, (n - 1) / 2 + rx * R * half, (n - 1) / 2 + ry2 * R * half,
                        np.repeat(col[None, :], len(u), 0), (.35 + .65 * d) * inten * 1.4)
        img = self._soft(img)
        q = np.clip(self.r / R, 0, 1)
        core = np.exp(-(q ** 2) * 9) * (.9 * inten)
        img = img + hot[None, None, :] * core[..., None] + np.array((1, 1, 1), np.float32)[None, None, :] * core[..., None] * .35
        glass = np.exp(-((q - 1) / .06) ** 2) * .6 * inten                # el borde de la esfera, apenas
        img = img + pal[0][None, None, :] * glass[..., None]
        la = np.clip(img.max(-1), 0, 1)
        tint = .78                                                           # cristal oscuro por dentro (nunca gris)
        deep = np.array((.015, .025, .08), np.float32)
        alpha = np.clip(la + tint * (1 - la), 0, 1)
        col = (np.minimum(img, 1) + deep[None, None, :] * tint * (1 - la[..., None])) / np.maximum(alpha, 1e-4)[..., None]
        return np.clip(col, 0, 1), alpha


def preview(colors, style3d, size=240, t=1.3, mode="speaking", beat=.6):
    """Para las pruebas y las capturas: un cuadro como imagen RGBA de PIL."""
    from PIL import Image
    import numpy as np
    pa = Painter(size, colors, style3d)
    raw = np.frombuffer(pa.frame(t, mode, .4, beat), np.uint8).reshape(pa.n, pa.n, 4).astype(np.float32)
    a = raw[..., 3:4] / 255
    rgb = np.where(a > 0, raw[..., [2, 1, 0]] / np.maximum(a, 1e-4), 0)
    out = np.concatenate([np.clip(rgb, 0, 255), raw[..., 3:4]], -1).astype(np.uint8)
    return Image.fromarray(out, "RGBA")
