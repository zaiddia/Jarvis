"""12.129: reconocer tu voz. Todo en tu PC, con numpy: la voz se vuelve 256 números que la describen y no se puede reconstruir.

Red y pesos: Resemblyzer (Resemble AI, licencia Apache 2.0), reducidos a 16 bits en recursos/vozid.npz.
"""
import numpy as np

SR, CUADROS = 16000, 160
_red = {}
_PUERTAS = np.r_[0:512, 768:1024]
UMBRAL, LIMPIA, MIN_SEG = 0.70, 0.62, 0.8          # medidos con 10 personas, con y sin bulla de fondo (ver tests/test_12129.py)


def cargar(path):
    if not _red:
        with np.load(path) as z:
            _red.update({k: z[k].astype(np.float32) for k in z.files})
        # bancos de filtros mel (escala de Slaney), como los que usó la red al aprender
        def hz(m):
            return np.where(m < 15, m * 200 / 3, 1000 * np.exp(np.log(6.4) / 27 * (m - 15)))
        pts = hz(np.linspace(0, 15 + np.log(8) * 27 / np.log(6.4), 42))
        fr = np.linspace(0, 8000, 201)
        lo, ce, hi = pts[:-2, None], pts[1:-1, None], pts[2:, None]
        _red["mel"] = (np.maximum(0, np.minimum((fr - lo) / (ce - lo), (hi - fr) / (hi - ce))) * 2 / (hi - lo)).astype(np.float32)
        _red["hann"] = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(400) / 400)).astype(np.float32)
    return _red


def limpiar(pcm):
    """El sonido (16 bits) sin los silencios y a volumen parejo."""
    x = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
    n = len(x) // 480
    if n < 3:
        return x[:0]
    b = x[:n * 480].reshape(n, 480)
    e = np.sqrt((b ** 2).mean(1)) + 1e-7
    fondo, alto = np.percentile(e, 10), np.percentile(e, 95)
    si = e > max(fondo * 1.8 if alto > fondo * 6 else 0, alto * 0.08, 0.0015)      # 0.0015: silencio de verdad
    si = np.convolve(si, np.ones(7), "same") > 0              # las pausas cortas dentro de la frase se dejan
    y = b[si].reshape(-1)
    r = np.sqrt((y ** 2).mean()) if len(y) else 0
    return y * (10 ** (-30 / 20) / r) if 0 < r < 10 ** (-30 / 20) else y


def _mel(x):
    p = np.pad(x, 200)
    n = 1 + (len(p) - 400) // 160
    fr = np.lib.stride_tricks.as_strided(p, (n, 400), (p.strides[0] * 160, p.strides[0]))
    return (np.abs(np.fft.rfft(fr * _red["hann"], axis=1)) ** 2).astype(np.float32) @ _red["mel"].T


def _lstm(x, w, u, b):
    """Una capa sobre (trozos, cuadros, entrada)."""
    n, t, _ = x.shape
    h, c = np.zeros((n, 256), np.float32), np.zeros((n, 256), np.float32)
    xw, out = x @ w.T + b, np.empty((n, t, 256), np.float32)
    for k in range(t):
        g = xw[:, k] + h @ u.T
        s = 1 / (1 + np.exp(-np.clip(g[:, _PUERTAS], -40, 40)))
        c = s[:, 256:512] * c + s[:, :256] * np.tanh(g[:, 512:768])
        h = s[:, 512:] * np.tanh(c)
        out[:, k] = h
    return out


def huellas(pcm):
    """→ (la huella de cada trozo de 1,6 s, segundos de voz)."""
    y = limpiar(pcm)
    seg = len(y) / SR
    if seg < 0.5:
        return None, seg
    m = _mel(y)
    if len(m) < CUADROS:
        m = np.pad(m, ((0, CUADROS - len(m)), (0, 0)), mode="wrap") if len(m) > 60 else np.pad(m, ((0, CUADROS - len(m)), (0, 0)))
    ini = list(range(0, len(m) - CUADROS + 1, 80))[:12]
    if len(m) - CUADROS - ini[-1] > 40 and len(ini) < 12:
        ini.append(len(m) - CUADROS)
    x = np.stack([m[i:i + CUADROS] for i in ini])
    for k in range(3):
        x = _lstm(x, _red[f"lstm.weight_ih_l{k}"], _red[f"lstm.weight_hh_l{k}"], _red[f"lstm.bias_ih_l{k}"] + _red[f"lstm.bias_hh_l{k}"])
    e = np.maximum(0, x[:, -1] @ _red["linear.weight"].T + _red["linear.bias"])
    e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
    return e, seg


def huella(pcm):
    """→ (256 números o None si no hay casi voz, segundos de voz)."""
    e, seg = huellas(pcm)
    return (None if e is None else perfil(e)), seg


def perfil(hs):
    v = np.mean(hs, 0)
    return v / np.linalg.norm(v)


def con_bulla(pcm, db=7.0, semilla=0):
    """La misma frase con gente hablando de fondo (hecha con trozos de ella misma): así te reconoce también en un salón."""
    a, rng = np.frombuffer(pcm, dtype="<i2").astype(np.float32), np.random.default_rng(semilla)
    r = np.zeros(len(a), np.float32)
    for k in range(6):
        r += np.roll(a[::-1] if k % 2 else a, int(rng.integers(len(a)))) * (0.6 + 0.8 * rng.random())
    r *= np.sqrt((a ** 2).mean() / ((r ** 2).mean() + 1e-9)) / 10 ** (db / 20)
    return np.clip(a + r, -32768, 32767).astype("<i2").tobytes()


def con_eco(pcm, seg=0.5, semilla=0):
    """12.130: la misma frase dicha lejos del micrófono, en un salón con eco."""
    a = np.frombuffer(pcm, dtype="<i2").astype(np.float32)
    n = int(seg * SR)
    h = np.random.default_rng(semilla).standard_normal(n) * np.exp(-6 * np.arange(n) / n) * 0.12
    h[0] = 1
    m = len(a) + n
    r = np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(h, m), m)[:len(a)]
    return (r * 0.5).clip(-32768, 32767).astype("<i2").tobytes()


def variantes(pcm, semilla=0):
    """→ {"limpia", "bulla", "eco"}: tu frase como suena en cada situación (None donde no alcanzó)."""
    return {"limpia": huella(pcm)[0], "bulla": huella(con_bulla(pcm, 7, semilla))[0], "eco": huella(con_eco(pcm, 0.5, semilla + 7))[0]}


def quien(pcm, perfiles):
    """perfiles: {situación: huella}. → (puntaje: eres tú si llega a UMBRAL, segundos de voz).
    Con la huella limpia basta un parecido de LIMPIA; con lo recién aprendido (el mismo micrófono) se pide un poco más. Mira también cada trozo: antes de ti pudo hablar otro."""
    e, seg = huellas(pcm)
    if e is None:
        return 0.0, seg
    m = perfil(e)
    return max(max(parecido(m, p), float((e @ p).max()) - 0.04) + {"limpia": UMBRAL - LIMPIA, "reciente": -0.05}.get(k, 0) for k, p in perfiles.items()), seg


def parecido(a, b):
    return float(np.dot(a, b))
