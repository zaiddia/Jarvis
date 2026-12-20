"""12.110 (lógica pura): el ritmo de la voz de Jarvis, para que el orbe palpite con lo que dice.

Cada frase se genera como un archivo de audio antes de sonar. De ese archivo se saca su «envolvente»: qué tan fuerte
suena cada 1/30 de segundo (0 = silencio, 1 = lo más fuerte de la frase). El HUD recibe la lista justo cuando la frase
empieza a sonar y anima el orbe con ella: late en cada sílaba y se calma en las pausas. No usa el micrófono para nada.
"""
import re

FPS = 30
MAX_SECONDS = 90


def envelope(samples, rate, fps=FPS):
    """samples: arreglo (n,) o (n, canales) de enteros o decimales; rate: muestras por segundo. → [0..1] por cuadro."""
    import numpy as np                                  # 12.115: solo al usarlo (no frena el arranque)
    a = np.asarray(samples)
    if a.size == 0 or rate <= 0:
        return []
    if a.ndim > 1:
        a = a.astype(np.float32).mean(axis=1)
    else:
        a = a.astype(np.float32)
    a = a[: int(rate * MAX_SECONDS)]
    hop = max(1, int(round(rate / fps)))
    n = len(a) // hop
    if n == 0:
        return []
    frames = a[: n * hop].reshape(n, hop)
    rms = np.sqrt(np.mean(frames * frames, axis=1))
    loud = rms[rms > 0]
    if loud.size == 0:
        return [0.0] * n
    ref = float(np.percentile(loud, 95)) or float(loud.max())
    floor = ref * .06                                   # el ruido de fondo no mueve el orbe
    v = np.clip((rms - floor) / max(ref - floor, 1e-9), 0, 1) ** .7
    out, cur = [], 0.0
    for x in v:                                         # sube rápido (sílaba) y baja más despacio (se ve natural)
        cur = x if x > cur else cur * .62 + x * .38
        out.append(round(float(cur), 2))
    return out


def from_wav_bytes(data):
    """Lee un WAV PCM en memoria (sin pygame). → (muestras, rate) o None."""
    import io
    import wave
    import numpy as np
    try:
        with wave.open(io.BytesIO(data)) as w:
            ch, sw, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            raw = w.readframes(min(n, rate * MAX_SECONDS))
    except (wave.Error, EOFError):
        return None
    dt = {1: np.uint8, 2: np.int16, 4: np.int32}.get(sw)
    if dt is None:
        return None
    a = np.frombuffer(raw, dtype=dt)
    if sw == 1:
        a = a.astype(np.int16) - 128
    return (a.reshape(-1, ch) if ch > 1 else a), rate


# ──────────────────────────────────────────────── por voz
_ON = re.compile(r"^(?:jarvis[\s,]+)?(?:activa|pon(?:me)?|usa|enciende|quiero)\s+(?:el\s+)?orbe\s+(?:en\s+)?3\s*d\b|"
                 r"^(?:jarvis[\s,]+)?(?:activa|pon(?:me)?|usa)\s+(?:el\s+)?orbe\s+tridimensional\b")
_OFF = re.compile(r"^(?:jarvis[\s,]+)?(?:quita|desactiva|apaga)\s+(?:el\s+)?orbe\s+(?:en\s+)?3\s*d\b|"
                  r"^(?:jarvis[\s,]+)?(?:vuelve|regresa)\s+al\s+orbe\s+(?:normal|clasico|plano|de antes)\b|"
                  r"^(?:jarvis[\s,]+)?(?:pon|usa)\s+(?:el\s+)?orbe\s+(?:normal|clasico|plano)\b")
_BEAT_ON = re.compile(r"^(?:jarvis[\s,]+)?(?:que\s+)?el\s+orbe\s+(?:palpite|lata|se mueva|baile|vibre)\b|"
                      r"^(?:jarvis[\s,]+)?activa\s+(?:el\s+)?(?:latido|ritmo|pulso)\s+del\s+orbe\b")
_BEAT_OFF = re.compile(r"^(?:jarvis[\s,]+)?(?:que\s+)?el\s+orbe\s+(?:no\s+(?:palpite|lata|se mueva|baile|vibre)|se quede quieto)\b|"
                       r"^(?:jarvis[\s,]+)?(?:desactiva|quita|apaga)\s+(?:el\s+)?(?:latido|ritmo|pulso)\s+del\s+orbe\b|"
                       r"^(?:jarvis[\s,]+)?orbe\s+quieto\b")


def voice(t):
    """Texto normalizado → "3d_on" | "3d_off" | "beat_on" | "beat_off" | None."""
    for rx, k in ((_OFF, "3d_off"), (_ON, "3d_on"), (_BEAT_OFF, "beat_off"), (_BEAT_ON, "beat_on")):
        if rx.search(t):
            return k
    return None
