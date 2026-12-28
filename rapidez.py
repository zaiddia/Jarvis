"""¿Cuánto tarda Jarvis en contestar, y dónde se va el tiempo?

Cada turno se mide por etapas:
    transcribir   la 2ª etapa del reconocimiento (Whisper o Gemini), si la hay
    esperar       desde que tiene tu frase hasta que empieza a atenderla (cola)
    pensar        entender la orden y preparar la respuesta (aquí entra la IA)
    voz           generar el audio de la primera frase
    arrancar      empezar a sonar
jarvis.py marca los momentos; este módulo calcula, guarda los últimos turnos y lo cuenta.
"""
import threading
import time
from collections import deque

STAGES = (("transcribir", "t0", "transcripcion"), ("esperar", "transcripcion", "orden"),
          ("pensar", "orden", "respuesta"), ("voz", "respuesta", "voz_lista"), ("arrancar", "voz_lista", "sonando"))
NAMES = {"transcribir": "reconocer tu voz", "esperar": "ponerse a ello", "pensar": "pensar la respuesta",
         "voz": "generar la voz", "arrancar": "empezar a sonar"}
SLOW_TOTAL = 4.0
STALE = 90.0

_lock = threading.Lock()
cur = None
hist = deque(maxlen=60)


def begin(source, now=None):
    global cur
    with _lock:
        cur = {"src": source, "t0": now or time.time()}


def mark(name, now=None):
    """Anota un momento del turno en curso (solo la primera vez)."""
    global cur
    now = now or time.time()
    with _lock:
        if cur is not None and now - cur["t0"] > STALE:
            cur = None                                     # turno abandonado (no hubo respuesta): se descarta
        if cur is not None and name not in cur:
            cur[name] = now
            if name == "sonando":
                return _finish()
    return None


def ai_note(what, cfg, secs, messages=None):
    """12.49: una consulta a la IA dentro del turno: qué (entender la orden / responder), con qué modelo, cuánto tardó
    y cuánto texto le mandé."""
    global cur
    try:
        chars = sum(len(str(m.get("content") or "")) for m in messages or [])
    except Exception:
        chars = 0
    item = {"que": what, "ia": f"{str(cfg.get('model') or '').split('/')[-1]} ({cfg.get('label', '')})", "s": round(secs, 1),
            "palabras": chars // 6}
    with _lock:
        last_ai.append(item)
        del last_ai[:-12]
        if cur is not None:
            cur.setdefault("ia", []).append(item)


last_ai = []
_stuck = deque(maxlen=30)


def stuck(name, secs):
    """12.150: esa IA se quedó sin contestar y hubo que pasar a otra."""
    _stuck.append((time.time(), name, secs))


def stuck_text(now=None):
    """Lo de las últimas 3 horas: «Gemini se quedó sin contestar 2 veces y respondí con otra»."""
    now = now or time.time()
    c = {}
    for t, n, _ in _stuck:
        if now - t < 3 * 3600:
            c[n] = c.get(n, 0) + 1
    return " ".join(f"{n} se quedó sin contestar {k} {'vez' if k == 1 else 'veces'} en las últimas 3 horas; cuando pasa, pruebo con otra." for n, k in c.items())


def finish_without_voice():
    with _lock:
        if cur is not None and "respuesta" in cur and "sonando" not in cur:
            return _finish()
    return None


def _finish():
    global cur
    t = cur
    cur = None
    if "transcripcion" not in t:
        t["transcripcion"] = t["t0"]
    out = {"src": t["src"], "total": round((t.get("sonando") or t.get("respuesta") or t["t0"]) - t["t0"], 2), "ia": t.get("ia", [])}
    for name, a, b in STAGES:
        if a in t and b in t:
            out[name] = round(max(0.0, t[b] - t[a]), 2)
    hist.append(out)
    return out


def line(r):
    parts = [f"{k} {r[k]:.1f} s" for k, _, _ in STAGES if r.get(k)]
    return f"Respondí en {r['total']:.1f} s ({', '.join(parts)})" if parts else f"Respondí en {r['total']:.1f} s"


def summary(n=20):
    """Promedios de los últimos turnos con voz: {"turnos", "total", etapa: segundos, "lenta": etapa}."""
    items = [r for r in list(hist)[-n:] if r.get("total")]
    if not items:
        return None
    avg = {"turnos": len(items), "total": round(sum(r["total"] for r in items) / len(items), 2)}
    for name, _, _ in STAGES:
        vals = [r[name] for r in items if name in r]
        if vals:
            avg[name] = round(sum(vals) / len(vals), 2)
    stages = {k: avg[k] for k, _, _ in STAGES if k in avg}
    avg["lenta"] = max(stages, key=stages.get) if stages else ""
    avg["ia"] = next((r["ia"] for r in reversed(items) if r.get("ia")), [])
    return avg


def ai_detail(calls):
    """12.49: «la IA respondió 2 veces: entender la orden 1.2 s y responder 6.3 s con qwen3.8-27b (IteraCompute)»."""
    if not calls:
        return ""
    parts = [f"{c['que']} {c['s']:.1f} s con {c['ia']}" for c in calls]
    txt = (f"En la última respuesta le pregunté a la IA {len(calls)} veces: " if len(calls) > 1 else "En la última respuesta, la IA tardó: ")
    txt += "; ".join(parts) + "."
    big = max(calls, key=lambda c: c["palabras"])
    if big["palabras"] > 2500:
        txt += f" Le mandé unas {big['palabras']} palabras de instrucciones y contexto."
    return txt


TIPS = {
    "transcribir": "la segunda etapa del reconocimiento: con Whisper prueba un modelo más pequeño, o deja «Gemini» si tienes buena conexión",
    "pensar": "la IA: en la nube usa Gemini (flash) para conversar y deja Kimi o Qwen3.8 para los trabajos pesados; "
              "o di «compara las IA gratis» y escoge la más rápida. Con Ollama, un modelo más pequeño",
    "voz": "generar la voz: Piper (sin internet) es la más rápida; la de Gemini, la más lenta",
    "esperar": "el equipo está ocupado: cierra programas pesados",
    "arrancar": "el audio tarda en empezar: revisa la salida de sonido",
}


def answer():
    """12.150: lo de siempre o, si solo has escrito, al menos lo que tardó la IA."""
    s = summary()
    return spoken(s) if s else " ".join(x for x in (ai_detail(last_ai[-1:]), stuck_text()) if x) or spoken(s)


def spoken(s):
    if not s:
        return "Aún no he medido ninguna respuesta. Pregúntame algo y vuelve a preguntarme."
    txt = f"En mis últimas {s['turnos']} respuestas tardé de media {s['total']:.1f} segundos"
    if s.get("lenta"):
        txt += f", y lo que más tarda es {NAMES[s['lenta']]} ({s[s['lenta']]:.1f} s)"
    txt += "."
    if s.get("ia"):
        txt += " " + ai_detail(s["ia"])
    if s["total"] > SLOW_TOTAL and s.get("lenta") in TIPS:
        txt += " Para ir más rápido: " + TIPS[s["lenta"]] + "."
    if stuck_text():
        txt += " " + stuck_text()
    return txt
