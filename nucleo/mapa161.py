"""12.161: el mapa 3D del celular, ahora en el PC: buscar, comparar rutas y ver el viaje simulado por la ciudad.

El mapa es el mismo de la app (static/mapa3d). Aquí: la ventana, el punto de salida, las consultas a los servidores de mapas
(solo a la lista de abajo), las calles ya vistas y las órdenes. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

from collage import _tal_cual
from nucleo import J

ma161 = {"win": None, "pide": None, "t": 0.0}
_O161ma = "MAPA"
HOSTS161 = {"photon.komoot.io", "nominatim.openstreetmap.org", "valhalla1.openstreetmap.de", "routing.openstreetmap.de", "overpass-api.de", "overpass.private.coffee", "api.mapbox.com"}
ABRE161 = {"www.google.com", "console.mapbox.com"}
TOPE161 = 16 * 1024 * 1024
_CELDA161ma = re.compile(r"^c-?\d{1,7}_-?\d{1,7}$")


def _dir161ma():
    d = os.path.join(J.CONFIG_DIR, "mapa3d")
    os.makedirs(d, exist_ok=True)
    return d


def _lee161ma(nombre):
    try:
        with open(os.path.join(_dir161ma(), nombre), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _escribe161ma(nombre, d):
    p = os.path.join(_dir161ma(), nombre)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


class _Quieto161ma(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, newurl) if permitida161(newurl) else None


def permitida161(url, hosts=HOSTS161):
    u = urllib.parse.urlsplit(str(url))
    return u.scheme == "https" and u.hostname in hosts and u.port in (None, 443) and not u.username


def ma161_http(d):
    """Una consulta a un servidor de mapas. → {"status", "text"}."""
    url = str(d.get("url") or "")
    if not permitida161(url):
        raise ValueError("ese servidor no está en la lista del mapa")
    cuerpo = str(d["body"]).encode() if d.get("body") is not None else None
    tipo = str((d.get("headers") or {}).get("Content-Type") or "application/x-www-form-urlencoded")
    req = urllib.request.Request(url, data=cuerpo, method="POST" if cuerpo is not None else "GET",
                                 headers={"User-Agent": f"Jarvis/{J.VERSION} (+https://github.com/zaiddia/Jarvis)", "Accept": "application/json", "Accept-Language": "es", **({"Content-Type": tipo} if cuerpo is not None else {})})
    op = urllib.request.build_opener(_Quieto161ma, urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    try:
        with op.open(req, timeout=max(3, min(40, int(d.get("espera") or 20)))) as r:
            b = r.read(TOPE161 + 1)
            if len(b) > TOPE161:
                raise ValueError("la respuesta es demasiado grande")
            return {"status": r.status, "text": b.decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "text": ""}


def _guarda_celda161ma(k, txt):
    if not _CELDA161ma.match(k) or len(txt) > TOPE161:
        raise ValueError("no es un pedazo de mapa")
    _escribe161ma(k + ".json", {"t": int(time.time() * 1000), "txt": txt})
    fs = [os.path.join(_dir161ma(), f) for f in os.listdir(_dir161ma()) if f.startswith("c") and f.endswith(".json")]
    if len(fs) > 400:                                        # se van los que llevan más tiempo
        for f in sorted(fs, key=os.path.getmtime)[:len(fs) - 360]:
            os.remove(f)


def _salida161ma():
    try:
        d = json.loads(J.settings["map3d_start"] or "null")
        return d if isinstance(d, dict) and len(d.get("p") or []) == 2 else None
    except ValueError:
        return None


@J.app.route("/mapa3d")
def mapa161_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("mapa3d.html", version=J.VERSION)


@J.socketio.on("mapa161")
def handle_mapa161(data=None):
    d = data if isinstance(data, dict) else {}
    a = str(d.get("a") or "")
    try:
        if a == "inicio":
            ma161["t"] = time.time()
            p, ma161["pide"] = ma161["pide"], None
            return {"ok": True, "prefs": _lee161ma("prefs.json") or {}, "salida": _salida161ma(), "ciudad": J.settings["weather_city"].strip(), "celular": bool(J.telegram_ready() or J.whatsapp_ready()), "pide": p}
        if a == "toma":
            p, ma161["pide"] = ma161["pide"], None
            return {"ok": True, "pide": p}
        if a == "http":
            return {"ok": True, **ma161_http(d)}
        if a == "leeMapa":
            k = str(d.get("k") or "")
            return {"ok": True, "g": _lee161ma(k + ".json") if _CELDA161ma.match(k) else None}
        if a == "guardaMapa":
            _guarda_celda161ma(str(d.get("k") or ""), str(d.get("txt") or ""))
            return {"ok": True}
        if a == "prefs":
            x = d.get("prefs")
            if isinstance(x, dict) and len(json.dumps(x)) < 60000:
                _escribe161ma("prefs.json", x)
            return {"ok": True}
        if a == "salida":
            p = [round(float(x), 6) for x in d.get("p") or []]
            if len(p) != 2 or not (-180 <= p[0] <= 180 and -90 <= p[1] <= 90):
                raise ValueError("ese punto no sirve")
            J.apply_settings({"map3d_start": json.dumps({"n": str(d.get("n") or "")[:80], "p": p}, ensure_ascii=False)})
            return {"ok": True}
        if a == "habla":
            J.speak(str(d.get("texto") or "")[:300])
            return {"ok": True}
        if a == "callar":
            J.stop_speech()
            return {"ok": True}
        if a == "dice":                                      # lo que contesta el mapa a una orden hablada
            J.reply(str(d.get("texto") or "")[:400], _O161ma)
            return {"ok": True}
        if a == "abrirUrl":
            if not permitida161(d.get("url"), ABRE161):
                raise ValueError("ese enlace no es del mapa")
            import webbrowser
            webbrowser.open(str(d["url"]))
            return {"ok": True}
        if a == "celular":
            if not permitida161(d.get("url"), ABRE161):
                raise ValueError("ese enlace no es del mapa")
            ok = J.phone_send(f"Ruta a {str(d.get('n') or 'tu destino')[:80]}: {d['url']}")
            return {"ok": bool(ok), "msg": "Te mandé la ruta al celular: ábrela y te guía con Google Maps." if ok else "No pude mandarla. Revisa Telegram o WhatsApp en Ajustes › Cuentas y mensajes."}
    except (ValueError, TypeError, KeyError, OSError) as e:
        return {"ok": False, "msg": f"{str(getattr(e, 'reason', e))[:120]}"}
    return {"ok": False, "msg": "No conozco esa acción."}


def ma161_pide(p):
    """Le pasa un pedido al mapa; si no está abierto, lo abre."""
    ma161["pide"] = p
    vivo = {"ok": False}
    J.socketio.emit("mapa161_pide", {})
    fin = time.time() + 1.2
    while time.time() < fin and not vivo["ok"]:
        vivo["ok"] = ma161["pide"] is None                   # el mapa abierto lo tomó
        time.sleep(0.05)
    if not vivo["ok"]:
        J._open_page("/mapa3d", "Mapa 3D", ma161)


_J161ma = r"^(?:jarvis )?(?:por favor )?"
_ABRE161ma = re.compile(_J161ma + r"(?:abre|abreme|muestra|muestrame|quiero ver)?(?: en)?(?: el)? ?(?:mapa|gps|navegador)(?: en)? (?:3 ?d|tres d|tridimensional)$")
_RUTA161ma = re.compile(_J161ma + r"(?:(simula|simulame|recorre)(?:r)? (?:el |un )?(?:viaje|recorrido|ruta|trayecto|la ruta)|(?:muestra|muestrame|traza|quiero ver|haz|hazme|abre)?(?: la| una)? ?(?:ruta|camino|viaje)(?: en (?:3 ?d|tres d))?)"
                   r"(?: desde (.+?))? (?:a|al|hasta|hacia|para) (.+?)(?: desde (.+?))?( en (?:3 ?d|tres d)| en el mapa(?: 3 ?d)?)?$")
_SIM161ma = re.compile(_J161ma + r"(?:simula|simulame|arranca la simulacion|empieza la simulacion)(?: (?:el|ese|la|esa) (?:viaje|recorrido|ruta))?$")


def mapa161_voice(text, t):
    if _ABRE161ma.match(t):
        J.reply("Te abro el mapa 3D.", _O161ma)
        ma161_pide({})
        return True
    if _SIM161ma.match(t) and time.time() - ma161["t"] < 6 * 3600 and ma161["t"]:
        ma161_pide({"simula": True})
        return True
    m = _RUTA161ma.match(t)
    if not m or not (m.group(1) or m.group(5) or re.search(r"\b(?:3 ?d|tres d)\b", t)):
        return False                                         # «¿cómo llego a Buga?» sigue contestando como siempre
    a, de = m.group(3).strip(), (m.group(2) or m.group(4) or "").strip()
    a = re.sub(r" en (?:3 ?d|tres d|el mapa)$", "", a)
    sim = bool(m.group(1))
    destino = _tal_cual(text, a)
    J.reply(f"{'Simulo el viaje' if sim else 'Busco la ruta'} a {destino} en el mapa 3D.", _O161ma)
    ma161_pide({"a": destino, "desde": _tal_cual(text, de) if de else "", "simula": sim})
    return True


__all__ = ["ma161", "ma161_http", "ma161_pide", "mapa161_voice", "handle_mapa161"]
