"""12.81: respuestas con dibujo. Lógica pura.

Cuando la respuesta compara cantidades, recorre fechas o explica pasos, la IA puede añadir AL FINAL un bloque
```visual con datos en JSON. Jarvis no ejecuta nada de la IA: el HUD y el proyector dibujan las barras, la línea de
tiempo o las tarjetas con su propia plantilla (static/js/mdmath.js), y todo el texto se escapa.
"""
import json
import math
import re

RULE = (" Si la respuesta compara cantidades (de 3 a 12 datos), recorre fechas o explica pasos en orden, AL FINAL puedes "
        "añadir UN bloque ```visual con JSON (sin nada más dentro): "
        "{\"tipo\":\"barras\",\"titulo\":\"…\",\"unidad\":\"km\",\"datos\":[[\"Magdalena\",1528],[\"Cauca\",965]]} o "
        "{\"tipo\":\"linea_tiempo\",\"titulo\":\"…\",\"eventos\":[[\"1810\",\"Grito de Independencia\"]]} o "
        "{\"tipo\":\"pasos\",\"titulo\":\"…\",\"pasos\":[\"…\",\"…\"]}. Solo con datos de los que estés seguro; el texto "
        "dice lo principal sin depender del bloque. No lo pongas en respuestas cortas, saludos ni conversación.")
TYPES = ("barras", "linea_tiempo", "pasos", "clima", "divisas", "partido", "ruta")   # 12.117: tarjetas (las pone Jarvis, no la IA)
_ICONS = ("sol", "parcial", "nube", "niebla", "lluvia", "tormenta", "nieve", "noche", "")


def _num(x):
    try:
        v = float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None
    return round(v, 2) if math.isfinite(v) else None


def _card(tipo, d, out):
    """12.117: las tarjetas de clima, divisas, partido y ruta, limpias."""
    if tipo == "clima":
        out.update({k: _num(d.get(k)) for k in ("temp", "sensacion", "humedad", "viento", "max", "min", "lluvia")})
        out["icono"] = d.get("icono") if d.get("icono") in _ICONS else ""
        out["estado"] = _s(d.get("estado"), 40)
        hrs = []
        for h in (d.get("horas") or [])[:8]:
            if isinstance(h, dict):
                hrs.append({"h": _s(h.get("h"), 8), "t": _num(h.get("t")), "ll": _num(h.get("ll")),
                            "i": h.get("i") if h.get("i") in _ICONS else ""})
        out["horas"] = hrs
        return out if out["temp"] is not None or out["max"] is not None else None
    if tipo == "divisas":
        out["valor"] = _num(d.get("valor"))
        if out["valor"] is None:
            return None
        for k in ("cambio", "pct", "euro"):
            out[k] = _num(d.get(k))
        serie = [v for v in (_num(x) for x in (d.get("serie") or [])[:12]) if v is not None]
        out["serie"] = serie if len(serie) >= 3 else []
        return out
    if tipo == "partido":
        out.update(local=_s(d.get("local"), 30), visitante=_s(d.get("visitante"), 30), detalle=_s(d.get("detalle"), 30),
                   cuando=_s(d.get("cuando"), 30), gl=_s(d.get("gl"), 3), gv=_s(d.get("gv"), 3))
        out["estado"] = d.get("estado") if d.get("estado") in ("pre", "in", "post") else "pre"
        for k in ("logo_l", "logo_v"):
            u = str(d.get(k) or "")
            out[k] = u if re.match(r"^https://a\.espncdn\.com/[\w./%-]+$", u) else ""
        return out if out["local"] and out["visitante"] else None
    if tipo == "ruta":
        out["destino"] = _s(d.get("destino"), 60)
        out["origen"] = _s(d.get("origen"), 60)
        u = str(d.get("enlace") or "")
        out["enlace"] = u if u.startswith("https://www.google.com/maps/dir/?") and len(u) < 400 else ""
        out["km"], out["min"] = _num(d.get("km")), _num(d.get("min"))
        out["dur"] = _s(d.get("dur"), 30)
        out["recta"] = bool(d.get("recta"))
        return out if out["destino"] and out["enlace"] else None
    return None
FENCE = re.compile(r"```visual\s*(.*?)```", re.S | re.I)
OPEN_FENCE = re.compile(r"```visual\b.*\Z", re.S | re.I)      # un bloque que quedó sin cerrar


def _s(x, n):
    return re.sub(r"\s+", " ", str(x if x is not None else "")).strip()[:n]


def validate(d):
    """→ el dibujo limpio, o None si no sirve."""
    if not isinstance(d, dict):
        return None
    tipo = _s(d.get("tipo"), 20).lower().replace(" ", "_").replace("línea", "linea")
    out = {"tipo": tipo, "titulo": _s(d.get("titulo"), 80)}
    if tipo == "barras":
        datos = []
        for it in d.get("datos") or []:
            if isinstance(it, dict):
                it = [it.get("nombre") or it.get("etiqueta"), it.get("valor")]
            if not isinstance(it, (list, tuple)) or len(it) < 2:
                continue
            label = _s(it[0], 40)
            try:
                val = float(str(it[1]).replace(",", "."))
            except (TypeError, ValueError):
                continue
            if label and math.isfinite(val):
                datos.append([label, int(val) if val == int(val) and abs(val) < 1e15 else round(val, 4)])
        if not 2 <= len(datos) <= 12:
            return None
        out.update(unidad=_s(d.get("unidad"), 14), datos=datos)
        return out
    if tipo == "linea_tiempo":
        ev = []
        for it in d.get("eventos") or []:
            if isinstance(it, dict):
                it = [it.get("fecha"), it.get("texto") or it.get("evento")]
            if isinstance(it, (list, tuple)) and len(it) >= 2 and _s(it[0], 24) and _s(it[1], 140):
                ev.append([_s(it[0], 24), _s(it[1], 140)])
        if not 2 <= len(ev) <= 12:
            return None
        out["eventos"] = ev
        return out
    if tipo in ("clima", "divisas", "partido", "ruta"):
        return _card(tipo, d, out)
    if tipo == "pasos":
        pasos = [_s(p, 180) for p in d.get("pasos") or [] if isinstance(p, (str, int, float)) and _s(p, 180)]
        if not 2 <= len(pasos) <= 8:
            return None
        out["pasos"] = pasos
        return out
    return None


def parse(body):
    try:
        return validate(json.loads(str(body).strip()))
    except (ValueError, TypeError):
        return None


def specs(text):
    return [v for v in (parse(m.group(1)) for m in FENCE.finditer(str(text or ""))) if v]


def as_text(v):
    """El dibujo dicho en líneas de texto (para el celular, Telegram o la conversación en vivo)."""
    head = [v["titulo"]] if v.get("titulo") else []
    if v["tipo"] == "barras":
        u = f" {v['unidad']}" if v.get("unidad") else ""
        return "\n".join(head + [f"• {a}: {b}{u}" for a, b in v["datos"]])
    if v["tipo"] == "linea_tiempo":
        return "\n".join(head + [f"• {a}: {b}" for a, b in v["eventos"]])
    if v["tipo"] == "clima":
        now = f"{v['temp']:g} °C, {v['estado']}" if v.get("temp") is not None else v.get("estado", "")
        rng = f" · máx {v['max']:g} / mín {v['min']:g}" if v.get("max") is not None and v.get("min") is not None else ""
        return "\n".join(head + [now + rng] + [f"• {h['h']}: {h['t']:g} °C" for h in v["horas"] if h.get("t") is not None])
    if v["tipo"] == "divisas":
        return "\n".join(head + [f"US$1 = ${v['valor']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")])
    if v["tipo"] == "partido":
        sc = f" {v['gl']} - {v['gv']} " if v["estado"] != "pre" else " vs "
        return "\n".join(head + [v["local"] + sc + v["visitante"] + (f" ({v['detalle'] or v['cuando']})" if v["detalle"] or v["cuando"] else "")])
    if v["tipo"] == "ruta":
        extra = f" · {v['km']:g} km" if v.get("km") is not None else ""
        return "\n".join(head + [v["destino"] + extra + (f" · {v['dur']}" if v.get("dur") else ""), v["enlace"]])
    return "\n".join(head + [f"{i}. {p}" for i, p in enumerate(v["pasos"], 1)])


def strip(text, readable=False):
    """Quita los bloques ```visual (o los cambia por texto si readable). También uno sin cerrar."""
    def rep(m):
        v = parse(m.group(1))
        return ("\n" + as_text(v) + "\n") if (readable and v) else ""
    s = FENCE.sub(rep, str(text or ""))
    s = OPEN_FENCE.sub("", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def speakable(sent, st):
    """Para la voz mientras llega la respuesta: lo que va antes de un ``` se dice; desde ahí, nada (st['mute'])."""
    if st.get("mute"):
        return ""
    i = sent.find("```")
    if i >= 0:
        st["mute"] = True
        return sent[:i]
    return sent


__all__ = ["RULE", "TYPES", "FENCE", "validate", "parse", "specs", "as_text", "strip", "speakable"]
