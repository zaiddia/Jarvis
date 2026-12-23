"""12.124: planear el día con el tiempo que de verdad hay. Lógica pura.

Idea tomada de ITACHI (MIT), escrita de nuevo. No decide la IA: es una cuenta con tus pendientes, lo que suele tomarte cada
cosa, tus clases y tus citas. Los mismos datos dan siempre el mismo plan y cada respuesta se puede explicar.
"""
import datetime
import json
import os
import re
import statistics
import threading
import unicodedata

_lock = threading.Lock()
_path = None
data = {"est": {}, "hist": [], "cur": None}
MARGEN = 1.15               # cambiar de tarea, interrupciones
DIAS = 21
# Lo que suele tomar cada cosa mientras Jarvis no sepa lo tuyo.
BASE = ((r"califi|revisar (?:examen|taller|evaluac|trabajo)", 60), (r"reuni[oó]n|comision|comité|comite", 60), (r"planear|preparar|diseñar|elaborar|hacer (?:el|la) (?:guia|taller|examen)", 45),
        (r"informe|proyecto|presentacion", 60), (r"llamar|llamada|enviar|mandar|correo|responder|escribirle|confirmar|avisar", 10), (r"pagar|comprar|recoger|imprimir|llevar", 20))


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def _ws(t):
    return {w[:6] for w in norm(t).split() if len(w) > 3}


def configure(path):
    global _path, data
    _path = path
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        data = {"est": dict(d.get("est") or {}), "hist": list(d.get("hist") or []), "cur": d.get("cur")}
    except (OSError, ValueError, AttributeError):
        data = {"est": {}, "hist": [], "cur": None}


def save():
    if not _path:
        return
    with _lock:
        with open(_path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(_path + ".tmp", _path)


def estimar(tid, texto):
    """→ (minutos, de dónde sale)."""
    if tid in data["est"]:
        return data["est"][tid], "me lo dijiste"
    ws = _ws(texto)
    near = [h["min"] for h in data["hist"] if ws and len(ws & set(h["w"])) >= max(1, round(0.5 * min(len(ws), len(h["w"]))))]
    if near:
        return max(5, round(statistics.median(near[-7:]))), "lo que te tomó antes"
    n = norm(texto)
    return next(((m, "aproximado") for rx, m in BASE if re.search(norm_rx(rx), n)), (30, "aproximado"))


def norm_rx(rx):
    return "".join(c for c in unicodedata.normalize("NFD", rx) if unicodedata.category(c) != "Mn")


def aprender(texto, minutos):
    if 1 <= minutos <= 600:
        data["hist"] = (data["hist"] + [{"w": sorted(_ws(texto)), "min": round(minutos)}])[-300:]
        save()


def _dt(d, hm):
    h, m = (int(x) for x in hm.split(":"))
    return datetime.datetime.combine(d, datetime.time(h, m))


def libres(dia, desde, inicio, fin, ocupado):
    """Los ratos libres de un día (de 10 minutos o más). ocupado: [(inicio, fin)] con fecha y hora."""
    cur, end = max(_dt(dia, inicio), desde), _dt(dia, fin)
    out = []
    for a, b in sorted(ocupado):
        if b <= cur or a >= end:
            continue
        if (a - cur).total_seconds() >= 600:
            out.append((cur, a))
        cur = max(cur, b)
    if (end - cur).total_seconds() >= 600:
        out.append((cur, end))
    return out


def planear(ahora, tareas, ocupado_de, inicio="07:00", fin="18:00", no_antes=None):
    """tareas: [{"id", "texto", "vence" (fecha u ""), "min", "orden"}]. ocupado_de(dia) → [(a, b)]. no_antes: {id: fecha}.
    → {"bloques": [{"id", "texto", "a", "b"}], "tarde": [{"id", "texto", "vence", "termina"}], "sin_lugar": [texto]}."""
    no_antes = no_antes or {}
    ratos = [r for i in range(DIAS) for r in libres(ahora.date() + datetime.timedelta(days=i), ahora, inicio, fin, ocupado_de(ahora.date() + datetime.timedelta(days=i)))]
    ratos = [list(r) for r in ratos]
    bloques, tarde, sin = [], [], []

    def clave(t):
        if not t["vence"]:
            return (1, "", t.get("orden", ""))
        # lo más tarde que se puede empezar: el vencimiento menos lo que toma
        lim = _dt(datetime.date.fromisoformat(t["vence"]), fin) - datetime.timedelta(minutes=t["min"] * MARGEN)
        return (0, lim.isoformat(), t.get("orden", ""))
    for t in sorted(tareas, key=clave):
        falta = max(5, t["min"] * MARGEN)
        ultimo = None
        for r in ratos:
            if falta < 1:
                break
            if t["id"] in no_antes and r[0].date() < no_antes[t["id"]]:
                continue
            hay = (r[1] - r[0]).total_seconds() / 60
            if hay < 5 or (hay < min(falta, 15)):
                continue
            usa = min(falta, hay)
            b = r[0] + datetime.timedelta(minutes=usa)
            bloques.append({"id": t["id"], "texto": t["texto"], "a": r[0], "b": b})
            falta -= usa
            r[0] = ultimo = b
        if falta >= 1:
            sin.append(t["texto"])
            if t["vence"]:
                tarde.append({"id": t["id"], "texto": t["texto"], "vence": t["vence"], "termina": None})
        elif t["vence"] and ultimo.date().isoformat() > t["vence"]:
            tarde.append({"id": t["id"], "texto": t["texto"], "vence": t["vence"], "termina": ultimo})
    bloques.sort(key=lambda b: b["a"])
    return {"bloques": bloques, "tarde": tarde, "sin_lugar": sin}


def hora(d):
    h = d.hour % 12 or 12
    return f"{h}:{d.minute:02d} {'a. m.' if d.hour < 12 else 'p. m.'}" if d.minute else f"{h} {'a. m.' if d.hour < 12 else 'p. m.'}"


def redondo(d):
    m = (d.minute + 2) // 5 * 5
    return d.replace(minute=0, second=0, microsecond=0) + datetime.timedelta(minutes=m)


def dia_txt(iso, hoy):
    d = datetime.date.fromisoformat(iso) if isinstance(iso, str) else iso
    n = (d - hoy).days
    return {0: "hoy", 1: "mañana", -1: "ayer"}.get(n) or ("el " + "lunes martes miércoles jueves viernes sábado domingo".split()[d.weekday()] if 1 < n < 7 else f"el {d.day}/{d.month}")


def hablar(plan, hoy, n=6):
    de_hoy = [b for b in plan["bloques"] if b["a"].date() == hoy]
    out = []
    if de_hoy:
        out.append("Hoy: " + "; ".join(f"{hora(redondo(b['a']))}, {b['texto']}" for b in de_hoy[:n]) + ".")
        if len(de_hoy) > n:
            out.append(f"Y {len(de_hoy) - n} más.")
    else:
        prox = plan["bloques"][:1]
        out.append("Hoy no te queda tiempo libre para pendientes." + (f" Lo próximo: {dia_txt(prox[0]['a'].date(), hoy)}, {prox[0]['texto']}." if prox else ""))
    return " ".join(out + ([riesgos(plan, hoy)] if plan["tarde"] else []))


def riesgos(plan, hoy):
    if not plan["tarde"]:
        return "Sí te alcanza: con el tiempo libre que tienes, todo queda antes de su fecha."
    ps = [f"{x['texto']} (vence {dia_txt(x['vence'], hoy)}" + (f", terminarías {dia_txt(x['termina'].date(), hoy)}" if x["termina"] else "") + ")" for x in plan["tarde"][:4]]
    return f"Ojo, no te alcanza para {'todo' if len(ps) > 1 else 'esto'}: " + "; ".join(ps) + "."


def comparar(antes, despues):
    """Qué cambia: lo que ahora queda tarde y antes no."""
    old = {x["id"] for x in antes["tarde"]}
    return [x for x in despues["tarde"] if x["id"] not in old]
