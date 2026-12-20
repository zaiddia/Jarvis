"""12.114: el orbe flotante dibujado por Jarvis mismo, píxel a píxel y con transparencia real.

Así lo hacen los asistentes y widgets de escritorio en Windows (ventanas «layered» con un canal alfa por píxel): lo que
no es orbe es 100 % transparente, no se ve ningún recuadro y los clics pasan a la ventana de atrás. La página web del
orbe (12.89) no podía: la ventana de pywebview 6 en Windows siempre es un rectángulo opaco.

Lógica pura (sin ventanas): aquí solo se pinta cada cuadro. numpy se importa dentro de las funciones.
Cada cuadro sale en BGRA con alfa premultiplicado, que es lo que pide UpdateLayeredWindow.
"""
import math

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

    def frame(self, t, mode="idle", level=0.0, beat=0.0, flash=0.0):
        """→ bytes BGRA premultiplicados de n×n."""
        np, pal, r, ang = self.np, self.pal, self.r, self.ang
        inten = intensity(mode, level, beat) + .5 * max(0.0, flash)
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

        inside = np.clip((R - r) / self.aa + .5, 0, 1)
        if self.style3d:
            sphere_c, sphere_a = self._sphere3d(t, R, sp, inten, hot)
        else:
            sphere_c, sphere_a = self._sphere2d(t, R, sp, inten, hot)
        sphere_a = sphere_a * inside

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
        a[self.outside] = 0
        a[a < 2 / 255] = 0                                   # lo casi invisible es invisible (y no recibe clics)
        c = np.minimum(np.clip(c, 0, 1), a[..., None])
        bgra = np.empty((self.n, self.n, 4), np.uint8)
        bgra[..., 0] = (c[..., 2] * 255 + .5).astype(np.uint8)
        bgra[..., 1] = (c[..., 1] * 255 + .5).astype(np.uint8)
        bgra[..., 2] = (c[..., 0] * 255 + .5).astype(np.uint8)
        bgra[..., 3] = (a * 255 + .5).astype(np.uint8)
        return bgra.tobytes()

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
