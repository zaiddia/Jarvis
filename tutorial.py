"""12.143 (lógica pura): tutoriales que se editan solos. De la grabación de la pantalla y la voz a un video con acercamientos en los clics.

Se graba la pantalla con ffmpeg y la voz aparte; aquí se decide a dónde mira la «cámara» en cada momento y se arma el video final.
"""
import re
import subprocess

import agenteweb as AW
import animar

norm = AW.norm
FPS, MAX_MIN = 20, 30
ZOOM, ANTES, DESPUES = 1.7, .55, 2.3
_INI = re.compile(r"^(?:jarvis )?(?:graba|grabame|empieza a grabar|comienza a grabar|inicia|empecemos) (?:un |el |mi )?(?:video )?tutorial(?:(?: (?:de|sobre|para) (?:como )?)(.+))?$|"
                  r"^(?:jarvis )?(?:graba|empieza a grabar) (?:mi |la )?pantalla(?: (?:con|y) (?:mi )?voz)?$")
_FIN = re.compile(r"^(?:jarvis )?(?:termina|para|deten|finaliza|cierra|acaba|listo con|ya termine) (?:de grabar )?(?:el |la grabacion (?:del |de la )?|la |mi )?(?:video )?(?:tutorial|pantalla)$")
_NO = re.compile(r"^(?:jarvis )?(?:cancela|descarta|borra|bota) (?:el |la grabacion (?:del |de la )?)?(?:tutorial|pantalla)(?: que (?:estas|estoy) grabando)?$")


def orden(t):
    """→ ("graba", tema) · ("termina",) · ("cancela",) · None."""
    n = norm(t)
    m = _INI.match(n)
    if m:
        return "graba", (m.group(1) or "").strip()
    return ("termina",) if _FIN.match(n) else ("cancela",) if _NO.match(n) else None


def comando(ff, w, h, salida):
    """La pantalla principal a un video liviano de grabar. Termina escribiéndole «q»."""
    return [ff, "-y", "-hide_banner", "-loglevel", "error", "-f", "gdigrab", "-framerate", str(FPS), "-draw_mouse", "1", "-offset_x", "0", "-offset_y", "0", "-video_size", f"{w}x{h}", "-i", "desktop",
            "-r", str(FPS), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "18", "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", salida]


def tramos(clics):
    """clics: [(t, x, y)] con x, y de 0 a 1. Junta los que van seguidos. → [(entra, sale, [(t, x, y)])]."""
    out = []
    for c in sorted(clics):
        a, b = max(0.0, c[0] - ANTES), c[0] + DESPUES
        if out and a <= out[-1][1] + .6:
            out[-1] = (out[-1][0], b, out[-1][2] + [c])
        else:
            out.append((a, b, [c]))
    return out


def _suave(p):
    p = max(0.0, min(1.0, p))
    return p * p * p * (p * (6 * p - 15) + 10)


def camara(t, trs, dura=.55):
    """→ (acercamiento, centro x, centro y) en el segundo t."""
    for a, b, cs in trs:
        if a <= t <= b + dura:
            z = 1 + (ZOOM - 1) * min(_suave((t - a) / dura), 1 - _suave((t - b) / dura))
            x, y = cs[0][1:]
            for (t1, x1, y1), (t2, x2, y2) in zip(cs, cs[1:]):       # va de un clic al siguiente antes de que ocurra
                p = _suave((t - max(t1, t2 - .7)) / max(.05, min(.7, t2 - t1)))
                x, y = (x1 + (x2 - x1) * p, y1 + (y2 - y1) * p) if t >= t1 else (x, y)
            return z, x, y
    return 1.0, .5, .5


def recorte(z, x, y, w, h):
    """La parte de la pantalla que se ve, sin salirse. → (izquierda, arriba, ancho, alto)."""
    cw, ch = w / z, h / z
    return min(max(0.0, x * w - cw / 2), w - cw), min(max(0.0, y * h - ch / 2), h - ch), cw, ch


def tam_final(w, h, tope=1600):
    k = min(1.0, tope / max(w, h))
    return int(w * k) // 2 * 2, int(h * k) // 2 * 2


def fin_util(voz, sr, busca=9.0, piso=.02):
    """Dónde cortar el final: la orden «Jarvis, termina el tutorial» quedó grabada después de la última pausa. → segundos."""
    import numpy as np
    n = len(voz)
    if n < sr * 3:
        return n / sr
    x = np.abs(voz[-int(busca * sr):].astype(np.float32))
    k = int(sr * .05)
    e = x[:len(x) // k * k].reshape(-1, k).max(1) > max(piso, float(x.max()) * .08)
    ini = (n - len(x)) / sr
    i = len(e) - 1
    while i >= 0 and not e[i]:                                # el silencio de después de la orden
        i -= 1
    calla = 0
    while i >= 0:
        calla = 0 if e[i] else calla + 1
        if calla >= 9:                                        # casi medio segundo callado
            return max(1.0, ini + (i + calla) * .05)
        i -= 1
    return n / sr


def edita(ff, video, voz, salida, clics, hasta, progreso=None, cancela=None):
    """El video con acercamientos y un aro en cada clic, y la voz limpia. clics en segundos del video."""
    import cv2
    v = cv2.VideoCapture(video)
    fps = v.get(cv2.CAP_PROP_FPS) or FPS
    w, h = int(v.get(cv2.CAP_PROP_FRAME_WIDTH)), int(v.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if not w or not h:
        raise RuntimeError("la grabación de la pantalla quedó vacía")
    W, H = tam_final(w, h)
    trs = tramos(clics)
    cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps:.3f}", "-i", "-"] + (["-i", voz] if voz else []) + \
          ["-map", "0:v"] + (["-map", "1:a", "-af", "highpass=f=80,afftdn=nf=-28,loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac", "-b:a", "128k", "-shortest"] if voz else []) + \
          ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", salida]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=animar._no_window())
    n, tot = 0, max(1, int(hasta * fps))
    try:
        while n < tot:
            ok, f = v.read()
            if not ok:
                break
            if cancela and cancela():
                raise RuntimeError("cancelado")
            t = n / fps
            z, x, y = camara(t, trs)
            l, a, cw, ch = recorte(z, x, y, w, h)
            if z > 1.001 or (W, H) != (w, h):
                M = [[cw / W, 0, l], [0, ch / H, a]]
                f = cv2.warpAffine(f, _np(M), (W, H), flags=(cv2.INTER_AREA if cw / W > 1.3 else cv2.INTER_LINEAR) | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            for t0, cx, cy in clics:
                q = (t - t0) / .55
                if 0 <= q < 1:
                    c = (int((cx * w - l) * W / cw), int((cy * h - a) * H / ch))
                    capa = f.copy()
                    cv2.circle(capa, c, int((10 + 34 * _suave(q)) * W / 1280), (60, 190, 255), max(2, int(5 * W / 1280)), cv2.LINE_AA)
                    f = cv2.addWeighted(capa, 1 - q, f, q, 0)
            p.stdin.write(f.tobytes())
            n += 1
            if progreso and n % 40 == 0:
                progreso(n / tot)
        p.stdin.close()
        if p.wait(timeout=1800) or not n:
            raise RuntimeError("no se pudo armar el video")
    except BaseException:
        p.kill()
        p.wait()
        raise
    finally:
        v.release()
    return n / fps


def _np(M):
    import numpy as np
    return np.float32(M)


def reloj_clic(antes, ahora, t, pos, ult):
    """¿Este es un clic nuevo? (se mira 60 veces por segundo). ult: el anterior o None."""
    return ahora and not antes and pos is not None and (ult is None or t - ult[0] > .12)


def titulo(tema):
    s = re.sub(r"\s+", " ", str(tema or "")).strip(" .")
    return (s[:1].upper() + s[1:])[:70] or "Tutorial"


__all__ = ["orden", "comando", "tramos", "camara", "recorte", "tam_final", "fin_util", "edita", "titulo", "FPS", "MAX_MIN"]
