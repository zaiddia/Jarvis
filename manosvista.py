"""12.139 (lógica pura): ver la mano en la cámara y entender el gesto. Todo en tu PC: ninguna imagen se guarda ni sale.

Modelos: MediaPipe Hands de Google en la versión del OpenCV Model Zoo (Apache 2.0). La preparación de la imagen y la lectura de los resultados siguen
sus ejemplos mp_palmdet.py y mp_handpose.py (Apache 2.0), reescritos y resumidos aquí. La idea de los gestos está en Mark LVIII de FatihMakes (CC BY-NC),
que no publica ese código.
"""
import math
import os

import numpy as np

_red = {}


def _anclas():
    """Los 2016 centros que usa el detector de palmas: dos por celda en una cuadrícula de 24 y seis por celda en una de 12."""
    out = []
    for n, k in ((24, 2), (12, 6)):
        c = (np.arange(n) + 0.5) / n
        x, y = np.meshgrid(c, c)
        out.append(np.repeat(np.stack([x.ravel(), y.ravel()], 1), k, axis=0))
    return np.concatenate(out).astype(np.float32)


def cargar(carpeta):
    if not _red:
        import cv2
        red = {k: cv2.dnn.readNet(os.path.join(carpeta, f)) for k, f in (("palma", "palm_detection_mediapipe_2023feb.onnx"), ("mano", "handpose_estimation_mediapipe_2023feb.onnx"))}
        red.update(anclas=_anclas(), sal={k: red[k].getUnconnectedOutLayersNames() for k in ("palma", "mano")})
        _red.update(red)
    return _red


def _salidas(k, blob):
    r = _red
    r[k].setInput(blob)
    return r[k].forward(r["sal"][k])


def palma(img, umbral=0.55):
    """La palma más grande: (caja [x0, y0, x1, y1], 7 puntos) en píxeles, o None."""
    import cv2
    h, w = img.shape[:2]
    e = 192 / max(h, w)
    nh, nw = int(h * e), int(w * e)
    top, left = (192 - nh) // 2, (192 - nw) // 2
    lienzo = np.zeros((192, 192, 3), np.uint8)
    lienzo[top:top + nh, left:left + nw] = cv2.resize(img, (nw, nh))
    blob = cv2.cvtColor(lienzo, cv2.COLOR_BGR2RGB)[None].astype(np.float32) / 255
    sal = _salidas("palma", blob)
    cajas, puntaje = sorted(sal, key=lambda a: -a.shape[-1])[:2]
    p = 1 / (1 + np.exp(-np.clip(puntaje.reshape(-1), -50, 50)))
    ok = np.flatnonzero(p >= umbral)
    if not len(ok):
        return None
    d, a = cajas.reshape(-1, 18)[ok], _red["anclas"][ok]
    lado = d[:, 2:4].max(1)
    i = int(np.argmax(lado * p[ok]))                       # la más cercana a la cámara, y clara
    pts = np.concatenate([d[i, :2][None], d[i, 4:].reshape(7, 2)]) / 192 + a[i]
    pts = (pts * 192 - (left, top)) / e
    m = d[i, 2:4] / 2 / e
    return np.concatenate([pts[0] - m, pts[0] + m]), pts[1:]


def _recorte(img, caja, agranda, corre=(0.0, 0.0), diagonal=False):
    """El pedazo cuadrado alrededor de la caja, con bordes negros. → (imagen, caja usada, esquina del recorte en la original)."""
    import cv2
    caja = caja.reshape(2, 2).astype(np.float64)
    wh = caja[1] - caja[0]
    c = (caja[0] + caja[1]) / 2 + wh * corre
    m = wh * agranda / 2
    q = np.array([c - m, c + m]).astype(np.int32)
    q[:, 0] = np.clip(q[:, 0], 0, img.shape[1])
    q[:, 1] = np.clip(q[:, 1], 0, img.shape[0])
    r = img[q[0, 1]:q[1, 1], q[0, 0]:q[1, 0]]
    if r.size == 0:
        return None, q, None
    lado = int(np.linalg.norm(r.shape[:2]) if diagonal else max(r.shape[:2]))
    dx, dy = (lado - r.shape[1]) // 2, (lado - r.shape[0]) // 2
    r = cv2.copyMakeBorder(r, dy, lado - r.shape[0] - dy, dx, lado - r.shape[1] - dx, cv2.BORDER_CONSTANT, None, (0, 0, 0))
    return r, q, q[0] - (dx, dy)


def mano(img, pal, umbral=0.75):
    """Los 21 puntos de la mano en píxeles (21, 2), o None."""
    import cv2
    caja, pts = pal
    r, q, b = _recorte(img, caja, 4, diagonal=True)
    if r is None:
        return None
    r = cv2.cvtColor(r, cv2.COLOR_BGR2RGB)
    q, pts = q - b, pts - b
    a, z = pts[0], pts[2]                                   # de la muñeca a la base del dedo medio: hacia dónde apunta la mano
    ang = math.degrees(math.pi / 2 - math.atan2(-(z[1] - a[1]), z[0] - a[0]))
    centro = tuple(float(v) for v in (q[0] + q[1]) / 2)
    M = cv2.getRotationMatrix2D(centro, ang, 1.0)
    rot = cv2.warpAffine(r, M, (r.shape[1], r.shape[0]))
    rp = np.c_[pts, np.ones(len(pts))] @ M.T
    rec, q2, _b = _recorte(rot, np.concatenate([rp.min(0), rp.max(0)]), 3, (0, -0.4))
    if rec is None:
        return None
    blob = cv2.resize(rec, (224, 224), interpolation=cv2.INTER_AREA).astype(np.float32)[None] / 255
    sal = _salidas("mano", blob)
    puntos, conf = sal[0], float(sal[1].reshape(-1)[0])
    if conf < umbral:
        return None
    e = float((q2[1] - q2[0]).max()) / 224
    xy = (puntos.reshape(-1, 3)[:, :2] - 112) * e + (q2[0] + q2[1]) / 2
    return (np.c_[xy, np.ones(21)] @ cv2.invertAffineTransform(M).T) + b


def mira(img, umbral=0.55, previa=None):
    """→ los 21 puntos de la mano más grande, de 0 a 1 sobre el ANCHO de la imagen (así las distancias valen en las dos direcciones), o None.
    previa: los puntos del cuadro anterior. Con ellos se sigue la misma mano: el detector solo reconoce bien la palma abierta, y así también se ve el puño."""
    m = None
    if previa is not None:
        q = previa[[0, 5, 9, 13, 17, 1, 2]] * img.shape[1]
        m = mano(img, (np.concatenate([q.min(0), q.max(0)]), q))
        if m is not None and np.linalg.norm(m[0] - m[9]) < 0.5 * np.linalg.norm(q[0] - q[2]):
            m = None                                        # se encogió de golpe: perdió la mano
    if m is None:
        p = palma(img, umbral)
        m = mano(img, p) if p is not None else None
    return None if m is None else m / img.shape[1]


# ---------------------------------------------------------------- qué gesto es
_DEDOS = ((8, 6, 5), (12, 10, 9), (16, 14, 13), (20, 18, 17))       # punta, nudillo del medio, base


def pose(m):
    """"abierta" | "puno" | "dos" | "arriba" | "abajo" | "" (cualquier otra cosa no hace nada)."""
    d = lambda a, b: float(np.linalg.norm(m[a] - m[b]))      # noqa: E731
    talla = d(0, 9)
    if talla < 0.045:                                        # una mano lejana (o de otra persona al fondo) no cuenta
        return ""
    r = [d(pu, 0) / max(d(nu, 0), 1e-6) for pu, nu, _b in _DEDOS]
    est, dob = [x > 1.12 for x in r], [x < 1.02 for x in r]
    pulgar = d(4, 9) > 0.95 * talla and d(4, 5) > 0.62 * talla
    if all(est) and d(4, 9) > 0.7 * talla:
        return "abierta"
    if est[0] and est[1] and dob[2] and dob[3] and d(8, 12) > 0.3 * talla:
        return "dos"
    if all(dob):
        v = m[4] - m[2]
        if pulgar and abs(v[1]) > 1.6 * abs(v[0]) and abs(v[1]) > 0.35 * talla:
            fuera = m[4][1] < min(m[i][1] for i in (5, 9, 13, 17)) if v[1] < 0 else m[4][1] > max(m[i][1] for i in (5, 9, 13, 17))
            return ("arriba" if v[1] < 0 else "abajo") if fuera else ""
        return "puno" if not pulgar else ""
    return ""


QUIETO, PAUSA, BARRIDO, SEG_BARRIDO = 0.9, 1.3, 0.20, 0.55
ORDENES = {"izquierda": "siguiente diapositiva", "derecha": "diapositiva anterior", "abierta": "callar o pausar", "puno": "pantalla en negro", "dos": "escuchar", "arriba": "subir el volumen", "abajo": "bajar el volumen"}


class Lector:
    """Le llegan las manos vistas y dice cuándo un gesto es de verdad. Un gesto se sostiene casi un segundo o es un barrido decidido; después hay que soltarlo."""

    def __init__(self):
        self.tray, self.pos, self.desde, self.hasta, self.hecho, self.visto = [], "", 0.0, 0.0, "", 0.0

    def ve(self, m, t):
        """m: los 21 puntos o None; t: segundos. → "izquierda" | "derecha" (hacia dónde la moviste tú) | una pose | ""."""
        if m is None:
            if t - self.visto > 0.35:
                self.tray, self.pos, self.hecho = [], "", ""
            return ""
        self.visto = t
        p, c = pose(m), m[[0, 5, 9, 13, 17]].mean(0)
        talla = float(np.linalg.norm(m[0] - m[9]))
        if p != self.pos:
            self.pos, self.desde = p, t
            if p != self.hecho:
                self.hecho = "" if p else self.hecho
        self.tray = [x for x in self.tray if t - x[0] <= SEG_BARRIDO] + [(t, float(c[0]), float(c[1]), p == "abierta")]
        if t < self.hasta:
            return ""
        g = self._barrido(talla)
        if g:
            self.hasta, self.tray, self.hecho, self.desde = t + PAUSA, [], "abierta", t      # al terminar el barrido la mano sigue abierta: eso no es «callar»
            return g
        if not p or self.hecho == p:
            if p in ("arriba", "abajo") and self.hecho == p and t - self.desde > QUIETO:      # el volumen sigue mientras lo sostienes
                self.hasta = t + 0.45
                return p
            return ""
        if t - self.desde >= QUIETO and self._quieta(talla):
            self.hecho, self.hasta = p, t + (0.45 if p in ("arriba", "abajo") else PAUSA)
            return p
        return ""

    def _quieta(self, talla):
        xs, ys = [x[1] for x in self.tray], [x[2] for x in self.tray]
        return max(xs) - min(xs) < 0.6 * talla and max(ys) - min(ys) < 0.6 * talla

    def _barrido(self, talla):
        r = self.tray
        if len(r) < 3 or sum(x[3] for x in r) < 0.6 * len(r):
            return ""
        i = min(range(len(r)), key=lambda k: r[k][1])
        j = max(range(len(r)), key=lambda k: r[k][1])
        dx, dy = r[j][1] - r[i][1], abs(r[j][2] - r[i][2])
        if dx < max(BARRIDO, 1.5 * talla) or dy > 0.45 * dx or max(i, j) != len(r) - 1:
            return ""
        return "izquierda" if j > i else "derecha"          # la cámara te ve de frente: tu izquierda es la derecha de la imagen


__all__ = ["cargar", "palma", "mano", "mira", "pose", "Lector", "ORDENES", "QUIETO", "PAUSA"]
