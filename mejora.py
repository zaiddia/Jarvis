"""12.123: Jarvis se corrige solo. Lógica pura.

Mira los errores guardados (errores.py), agrupa los que se repiten y propone un arreglo de una lista corta de cambios
seguros y reversibles (un ajuste, una frase aprendida). Nada se cambia sin tu «sí». Después vigila: si el error no vuelve,
el arreglo sirvió; si vuelve, propone deshacerlo. Jarvis no reescribe su propio código: para eso prepara un informe.
"""
import datetime
import json
import os
import re
import threading
import uuid

_lock = threading.Lock()
_path = None
data = {"mejoras": [], "vistos": {}}
MIN_VECES = 3
DIAS_PRUEBA = 3

# (qué error, a qué parte, qué pasa, ajuste → valor, cómo se dice)
REMEDIOS = [
    (r"\b429\b|quota|cuota|resource.?exhausted|rate.?limit|sin cuota", r"", "Tu IA se queda sin cuota",
     {"ai_backup_provider": "auto"}, "que otra IA con clave responda cuando la tuya se llene"),
    (r"gemini-4-live|gemini 4", r"vivo|voz", "La voz en vivo nueva está fallando",
     {"live_version": "estable"}, "volver a la voz en vivo estable"),
    (r"live|websocket|1007|1008|1011", r"vivo", "La conversación en vivo se corta",
     {"live_fallback": True}, "usar otro proveedor de voz en vivo cuando uno falle"),
    (r"webview|transparen|layered", r"hud|ventana", "La ventana del HUD da problemas",
     {"hud_transparent": False}, "poner el fondo del HUD sólido"),
]
CONSEJOS = [
    (r"ModuleNotFoundError|No module named", "Falta un componente: ejecuta instalar.bat (o reinstala la última versión)."),
    (r"api key|api_key|unauthenticated|\b401\b|clave inv", "La clave de ese servicio no sirve: revísala en Ajustes."),
    (r"PermissionError|Access is denied|WinError 5\b", "Windows no deja usar ese archivo o carpeta: ciérralo en otros programas o revisa los permisos."),
    (r"No space left|WinError 112", "El disco está lleno: libera espacio (di «limpia los temporales»)."),
    (r"microf|PortAudio|Invalid device|sounddevice", "El micrófono o los parlantes no responden: escógelos otra vez en Ajustes › Micrófono."),
    (r"getaddrinfo|timed out|ConnectionError|Max retries|sin internet", "Parece la conexión a internet, no Jarvis."),
]


def configure(path):
    global _path, data
    _path = path
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        data = {"mejoras": list(d.get("mejoras") or []), "vistos": dict(d.get("vistos") or {})}
    except (OSError, ValueError, AttributeError):
        data = {"mejoras": [], "vistos": {}}


def save():
    if not _path:
        return
    with _lock:
        tmp = _path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _path)


def firma(e):
    """El mismo error con otros números, rutas o nombres entre comillas es el mismo error."""
    m = re.sub(r"https?://\S+|[A-Za-z]:\\\S+|/\S+", "…", str(e.get("error", "")))
    m = re.sub(r"«[^»]*»|'[^']*'|\"[^\"]*\"", "…", m)
    m = re.sub(r"\d{5,}|\b\d+(?:[.,]\d+)?\s?(?:s|ms|seg\w*)\b", "#", m)
    return f"{e.get('origen', '')}|{m[:110].strip().lower()}"


def grupos(errs, dias=7, ahora=None):
    """Los errores repetidos de la semana: [{"firma", "veces", "dias", "ultimo", "origen", "error", "orden", "traza"}], el más frecuente primero."""
    ahora = ahora or datetime.datetime.now()
    cut = (ahora - datetime.timedelta(days=dias)).isoformat()
    by = {}
    for e in errs:
        if str(e.get("t", "")) < cut:
            continue
        g = by.setdefault(firma(e), {"firma": firma(e), "veces": 0, "dias": set(), "ultimo": "", "origen": e.get("origen", "")})
        g["veces"] += 1
        g["dias"].add(e["t"][:10])
        if e["t"] >= g["ultimo"]:
            g.update(ultimo=e["t"], error=e.get("error", ""), orden=e.get("orden", ""), traza=e.get("traza", ""))
    out = [dict(g, dias=len(g["dias"])) for g in by.values() if g["veces"] >= MIN_VECES]
    return sorted(out, key=lambda g: -g["veces"])


def diagnostico(g, ajustes):
    """→ {"tipo": "ajuste"|"consejo"|"informe", "titulo", "cambios", "dice"}."""
    txt = f"{g.get('error', '')} {g.get('traza', '')[-600:]}"
    for rx, donde, titulo, cambios, dice in REMEDIOS:
        if re.search(rx, txt, re.I) and re.search(donde, str(g.get("origen", "")) + " " + txt, re.I):
            falta = {k: v for k, v in cambios.items() if ajustes.get(k) != v}
            if falta:
                return {"tipo": "ajuste", "titulo": titulo, "cambios": falta, "dice": dice}
    for rx, dice in CONSEJOS:
        if re.search(rx, txt, re.I):
            return {"tipo": "consejo", "titulo": "Un error que se repite", "cambios": {}, "dice": dice}
    return {"tipo": "informe", "titulo": "Un error que se repite", "cambios": {}, "dice": "no sé arreglarlo solo: te dejo el informe para quien ayuda con Jarvis"}


def nueva(g, d, antes, ahora=None):
    """Registra un arreglo aplicado (con lo que había antes, para deshacerlo)."""
    m = {"id": uuid.uuid4().hex[:6], "n": max([x["n"] for x in data["mejoras"]] + [0]) + 1, "firma": g["firma"], "titulo": d["titulo"], "dice": d["dice"],
         "tipo": d["tipo"], "cambios": d["cambios"], "antes": antes, "fecha": (ahora or datetime.datetime.now()).isoformat(timespec="seconds"),
         "estado": "a prueba", "veces": g["veces"]}
    data["mejoras"] = (data["mejoras"] + [m])[-60:]
    save()
    return m


def revisar(errs, ahora=None):
    """Los arreglos a prueba: ¿volvió el error? → [(mejora, "sirvió"|"no sirvió")]."""
    ahora = ahora or datetime.datetime.now()
    out = []
    for m in data["mejoras"]:
        if m["estado"] != "a prueba":
            continue
        after = [e for e in errs if firma(e) == m["firma"] and str(e.get("t", "")) > m["fecha"]]
        if len(after) >= 2:
            m["estado"] = "no sirvió"
            out.append((m, "no sirvió"))
        elif ahora - datetime.datetime.fromisoformat(m["fecha"]) >= datetime.timedelta(days=DIAS_PRUEBA):
            m["estado"] = "sirvió"
            out.append((m, "sirvió"))
    if out:
        save()
    return out


def ya_visto(firma_, dias=7, hoy=None):
    """Para no proponer lo mismo todos los días (si dijiste que no, espera una semana)."""
    hoy = hoy or datetime.date.today()
    last = data["vistos"].get(firma_)
    return bool(last) and (hoy - datetime.date.fromisoformat(last)).days < dias


def marcar(firma_, hoy=None):
    data["vistos"][firma_] = (hoy or datetime.date.today()).isoformat()
    data["vistos"] = dict(list(data["vistos"].items())[-200:])
    save()


def buscar(n):
    return next((m for m in data["mejoras"] if m["n"] == n), None)
