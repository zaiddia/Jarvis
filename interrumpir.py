"""12.126: cuándo vale la pena interrumpirte. Lógica pura, sin IA.

Solo decide sobre lo que Jarvis cuenta POR SU CUENTA (saludo, pausas, pico y placa…). Lo que pediste, las alarmas, los
medicamentos y las aprobaciones nunca pasan por aquí. Cada tema aprende por separado de lo que haces cuando te avisa:
callarlo o «no me sirve» resta; «me sirve» suma. Tu elección directa («avísame siempre de…») manda sobre lo aprendido.
"""
import json
import os
import re
import threading
import time
import unicodedata

_lock = threading.RLock()
_path = None
# tema: (cómo se dice, palabras para reconocerlo, ¿importante? = solo cambia si tú lo pides)
TEMAS = {
    "saludo": ("el saludo del día", r"salud", False), "pausa": ("las pausas", r"paus|descans", False), "lluvia": ("la lluvia", r"lluvi|llov", False),
    "ofrece": ("ofrecerte rutinas", r"rutina", False), "bateria": ("la batería", r"bater", True), "vacaciones": ("las vacaciones", r"vacacion", True),
    "cierre": ("el cierre del año", r"cierre", True), "placa": ("el pico y placa", r"pico|placa", False), "festivos": ("los festivos y fechas del colegio", r"festiv|calendario escolar|fechas del colegio", False),
    "recuperaciones": ("las recuperaciones", r"recuperacion", False), "mes": ("el resumen del mes", r"resumen del mes", False), "precios": ("los precios que vigilas", r"precio", False),
    "wifi": ("los equipos nuevos en tu wifi", r"wifi|red", True), "oficios": ("los oficios de la casa", r"oficio", False), "evaluaciones": ("las evaluaciones de mañana", r"evaluacion", True),
    "pagos": ("los pagos", r"pago|recibo|factura", True), "reclamos": ("los reclamos", r"reclamo", True),
    "adelantos": ("lo que adelanto por mi cuenta", r"adelant", False)}
MODOS = {"siempre": "decírtelos siempre", "resumen": "dejarlos para el resumen", "nunca": "no decírtelos (quedan en la campana)"}
data = {"temas": {}, "cola": [], "dichos": []}


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def configure(path):
    global _path
    _path = path
    data.update(temas={}, cola=[], dichos=[])
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for k in data:
            if isinstance(d.get(k), type(data[k])):
                data[k] = d[k]
    except (OSError, ValueError, AttributeError):
        pass


def save():
    if not _path:
        return
    with _lock:
        try:
            with open(_path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(_path + ".tmp", _path)
        except OSError:
            pass


def _t(tema):
    return data["temas"].setdefault(tema, {"si": 0.0, "no": 0.0, "modo": "", "avisado": ""})


def aprendido(tema):
    """Lo que dicen tus reacciones: "ya" | "resumen" | "callado". Hacen falta al menos tres para cambiar algo."""
    t = data["temas"].get(tema) or {}
    si, no = t.get("si", 0), t.get("no", 0)
    if TEMAS.get(tema, ("", "", False))[2] or no < 2.7:
        return "ya"
    p = (si + 1) / (si + no + 2)
    return "callado" if no >= 6 and p < 0.15 else "resumen" if p < 0.35 else "ya"


def decidir(tema, texto, ahora=None):
    """→ ("ya" | "resumen" | "callado", por qué)."""
    ahora = ahora or time.time()
    modo = (data["temas"].get(tema) or {}).get("modo", "")
    if modo == "siempre":
        return "ya", "me pediste avisarte siempre"
    if modo:
        return ("resumen" if modo == "resumen" else "callado"), "así lo pediste"
    if TEMAS.get(tema, ("", "", False))[2]:
        return "ya", "es importante"
    n = norm(texto)
    rec = [d for d in data["dichos"] if ahora - d["t"] < 86400]
    if any(d["n"] == n for d in rec):
        return "callado", "ya te lo había dicho hoy"
    a = aprendido(tema)
    if a != "ya":
        return a, "sueles callarlo"
    if sum(1 for d in rec if ahora - d["t"] < 3600) >= 3:
        return "resumen", "ya te interrumpí tres veces en la última hora"
    return "ya", "no hay motivo para esperar"


def dicho(tema, texto, ahora=None):
    with _lock:
        ahora = ahora or time.time()
        data["dichos"] = [d for d in data["dichos"] if ahora - d["t"] < 86400][-60:] + [{"t": ahora, "tema": tema, "n": norm(texto)}]
        save()


def guardar(tema, texto, ahora=None):
    with _lock:
        if not any(norm(c["x"]) == norm(texto) for c in data["cola"]):
            data["cola"] = (data["cola"] + [{"t": ahora or time.time(), "tema": tema, "x": str(texto)[:400]}])[-30:]
            save()


def opinar(tema, sirve, peso=1.0):
    """→ frase si con esto cambió lo que hago con el tema (se dice una sola vez), o ""."""
    with _lock:
        t, antes = _t(tema), aprendido(tema)
        for k in ("si", "no"):                          # lo viejo pesa cada vez menos: puedes cambiar de gusto
            t[k] = round(t[k] * 0.93, 3)
        t["si" if sirve else "no"] = round(t["si" if sirve else "no"] + peso, 3)
        ahora = aprendido(tema)
        save()
    if ahora == antes or t["modo"]:
        return ""
    n = nombre(tema)
    return {"resumen": f"Veo que {n} no te sirve en el momento: lo dejo para el resumen de avisos.", "callado": f"Dejo de decirte {n}; queda en la campana.",
            "ya": f"Vuelvo a avisarte de {n} en el momento."}[ahora]


def nombre(tema):
    return TEMAS.get(tema, (tema,))[0]


def reconocer(t):
    """El tema nombrado en una frase, o ""."""
    return next((k for k, v in TEMAS.items() if re.search(rf"\b(?:{v[1]})", norm(t))), "")


def elegir(tema, modo):
    with _lock:
        t = _t(tema)
        t["modo"] = modo
        if not modo:
            t.update(si=0.0, no=0.0)
        save()


def resumen():
    """Vacía lo guardado y lo cuenta en una frase por tema."""
    with _lock:
        cola, data["cola"] = data["cola"], []
        save()
    if not cola:
        return ""
    xs = [c["x"].rstrip() for c in cola]
    return ("Resumen de avisos: " if len(xs) > 1 else "Un aviso que guardé: ") + " ".join(x if x.endswith((".", "?", "!")) else x + "." for x in xs[:6]) + \
        (f" Y {len(xs) - 6} más en la campana." if len(xs) > 6 else "")


def toca_resumen(ahora, horas, ultimo):
    """¿Ya pasó una de las horas del resumen («12:30, 17:30») sin haberlo dado? → la marca de ese resumen o ""."""
    best = ""
    for h in re.findall(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", str(horas or "")):
        at = ahora.replace(hour=int(h[0]), minute=int(h[1]), second=0, microsecond=0)
        if 0 <= (ahora - at).total_seconds() < 3 * 3600:
            best = max(best, at.isoformat())
    return best if best > (ultimo or "") else ""
