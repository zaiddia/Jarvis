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
TYPES = ("barras", "linea_tiempo", "pasos")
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
