"""12.139 (lógica pura): reconocer la cara del dueño para el candado de Jarvis. Todo en tu PC.

Guarda solo números que describen tu cara (con ellos no se puede volver a armar una foto), cifrados si tus datos lo están. Las caras de otras personas se
comparan en el momento y no se guardan. No es una cerradura de banco: una foto tuya podría engañarlo; el PIN sigue siendo la llave de verdad.
Modelos: YuNet (MIT) y SFace (Apache 2.0), del OpenCV Model Zoo. La idea del candado con la cara está en Mark LVIII de FatihMakes; este código es propio.
"""
import os
import threading

import numpy as np

import datos

UMBRAL, MUESTRAS, MIN_CARA = 0.45, 12, 70          # el umbral que recomienda SFace es 0,363: aquí se exige más
_m = {}
_est = {"ruta": "", "roto": False}
_lock = threading.RLock()
data = {"huellas": []}


def configure(carpeta):
    with _lock:
        _est.update(ruta=os.path.join(carpeta, "mi_cara.json"), roto=False)
        data["huellas"] = []
        if os.path.exists(_est["ruta"]):
            try:
                data["huellas"] = [np.asarray(h, np.float32) for h in datos.read_json(_est["ruta"])["huellas"] if len(h) == 128]
            except Exception:                              # noqa: BLE001  (dañado o con otra clave: como si no hubiera cara)
                _est["roto"] = True


def guarda(huellas):
    with _lock:
        data["huellas"] = [np.asarray(h, np.float32) for h in huellas]
        _est["roto"] = False
        datos.write_json(_est["ruta"], {"huellas": [[round(float(x), 5) for x in h] for h in data["huellas"]]})


def borra():
    with _lock:
        data["huellas"] = []
        _est["roto"] = False
        try:
            os.remove(_est["ruta"])
            return True
        except OSError:
            return False


def hay():
    return bool(data["huellas"])


def cargar(carpeta):
    if not _m:
        import cv2
        _m.update(det=cv2.FaceDetectorYN.create(os.path.join(carpeta, "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8, 0.3, 50),
                  rec=cv2.FaceRecognizerSF.create(os.path.join(carpeta, "face_recognition_sface_2021dec_int8.onnx"), ""))
    return _m


def caras(img):
    """→ [(huella de 128 números, lado de la cara en píxeles)], de la más grande a la más pequeña."""
    import cv2
    h, w = img.shape[:2]
    if w > 640:
        img = cv2.resize(img, (640, int(h * 640 / w)))
        h, w = img.shape[:2]
    _m["det"].setInputSize((w, h))
    _r, fs = _m["det"].detect(img)
    out = []
    for f in sorted(fs if fs is not None else [], key=lambda f: -f[2] * f[3])[:6]:
        if min(f[2], f[3]) < MIN_CARA * w / 640:
            continue
        v = _m["rec"].feature(_m["rec"].alignCrop(img, f)).reshape(-1).astype(np.float32)
        out.append((v / (np.linalg.norm(v) or 1), float(min(f[2], f[3]))))
    return out


def parecido(v, huellas=None):
    """Del -1 al 1: el promedio de tus tres muestras más parecidas (una sola suerte no alcanza)."""
    hs = data["huellas"] if huellas is None else huellas
    if not len(hs):
        return -1.0
    s = np.sort(np.array([float(np.dot(v, h)) for h in hs]))[::-1]
    return float(s[:3].mean())


def sirve(nueva, juntas):
    """¿Esta muestra es de la misma persona que las anteriores, y no es repetida?"""
    if not juntas:
        return True
    s = [float(np.dot(nueva, h)) for h in juntas]
    return max(s) < 0.995 and sorted(s)[len(s) // 2] > 0.5


class Guardia:
    """Decide con calma: te reconoce con dos miradas seguidas; te echa de menos solo después de un rato entero sin verte."""

    def __init__(self, ausencia=60):
        self.ausencia, self.bien, self.visto = ausencia, 0, None

    def mira(self, es, t):
        """es: ¿se te vio en esta mirada? → "eres" (acaba de confirmarse) | "ausente" (se cumplió el tiempo) | ""."""
        if self.visto is None:
            self.visto = t
        if es:
            self.bien += 1
            self.visto = t
            return "eres" if self.bien == 2 else ""
        self.bien = 0
        if t - self.visto >= self.ausencia:
            self.visto = t
            return "ausente"
        return ""


__all__ = ["UMBRAL", "MUESTRAS", "data", "configure", "guarda", "borra", "hay", "cargar", "caras", "parecido", "sirve", "Guardia"]
