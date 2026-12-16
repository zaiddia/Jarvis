"""12.99 (lógica pura): control de un televisor Samsung con Tizen por la wifi de la casa.

- Control remoto: la API local del televisor (WebSocket en el puerto 8001, o 8002 cifrado con un permiso que el
  televisor pide aceptar en pantalla la primera vez).
- Prender: «Wake-on-LAN» (un paquete especial a la dirección física del televisor; el televisor debe tener activado
  «Encender con dispositivo móvil»).
- Fotos y videos: DLNA (UPnP AVTransport), el mismo sistema con el que los celulares «proyectan» al televisor.
Lo que toca la red está en nucleo/tele99.py.
"""
import base64
import html
import json
import re
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET

APP_NAME = "Jarvis"
YOUTUBE_ID = "111299001912"
KNOWN_APPS = {"youtube": "111299001912", "netflix": "3201907018807", "prime video": "3201910019365",
              "disney+": "3201901017640", "spotify": "3201606009684"}
_APP_ALIASES = {"amazon prime": "prime video", "prime": "prime video", "disney": "disney+", "disney plus": "disney+",
                "hbo max": "max", "hbo": "max", "star": "star+", "star plus": "star+", "paramount": "paramount+",
                "paramount plus": "paramount+", "apple": "apple tv", "vix": "vix", "plex": "plex", "twitch": "twitch"}


def _n(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+ ]", " ", s)).strip()


# ──────────────────────────────────────────────── protocolo del control remoto
def ws_url(host, port=8002, token="", name=APP_NAME):
    b64 = base64.b64encode(name.encode()).decode()
    scheme = "wss" if int(port) == 8002 else "ws"
    url = f"{scheme}://{host}:{port}/api/v2/channels/samsung.remote.control?name={urllib.parse.quote(b64)}"
    return url + (f"&token={urllib.parse.quote(str(token))}" if token else "")


def key_msg(key, cmd="Click"):
    return json.dumps({"method": "ms.remote.control", "params": {"Cmd": cmd, "DataOfCmd": key, "Option": "false",
                                                                  "TypeOfRemote": "SendRemoteKey"}})


def app_msg(app_id, meta=""):
    return json.dumps({"method": "ms.channel.emit", "params": {"event": "ed.apps.launch", "to": "host", "data": {
        "appId": str(app_id), "action_type": "DEEP_LINK" if meta or str(app_id).isdigit() else "NATIVE_LAUNCH", "metaTag": meta}}})


def apps_msg():
    return json.dumps({"method": "ms.channel.emit", "params": {"event": "ed.installedApp.get", "to": "host"}})


def parse_event(raw):
    """Mensaje del televisor → (evento, datos)."""
    try:
        m = json.loads(raw)
    except (TypeError, ValueError):
        return "", {}
    return str(m.get("event", "")), m.get("data") if isinstance(m.get("data"), (dict, list)) else {}


def parse_apps(data):
    """Respuesta de «ed.installedApp.get» → [{"id", "nombre"}]."""
    items = data.get("data") if isinstance(data, dict) else data
    out = []
    for a in items or []:
        if isinstance(a, dict) and a.get("appId") and a.get("name"):
            out.append({"id": str(a["appId"]), "nombre": str(a["name"])})
    return out


def match_app(name, apps):
    """«netflix» → el id de la app instalada que más se parece (o uno conocido)."""
    want = _n(name)
    want = _APP_ALIASES.get(want, want)
    for a in apps or []:
        if _n(a["nombre"]) == want:
            return a["id"], a["nombre"]
    for a in apps or []:
        if want and (want in _n(a["nombre"]) or _n(a["nombre"]) in want):
            return a["id"], a["nombre"]
    if want in KNOWN_APPS:
        return KNOWN_APPS[want], want.title() if want != "youtube" else "YouTube"
    return "", ""


def parse_info(data):
    """GET http://tele:8001/api/v2/ → datos útiles (o None si no es un televisor Samsung)."""
    d = (data or {}).get("device") or {}
    kind = str(d.get("type", "")) + " " + str((data or {}).get("type", ""))
    if "tv" not in kind.lower() and "Samsung" not in str(d.get("OS", "")) + str(d.get("modelName", "")) + kind:
        if not d.get("modelName"):
            return None
    return {"nombre": html.unescape(str(d.get("name") or (data or {}).get("name") or "Televisor Samsung")),
            "modelo": str(d.get("modelName", "")), "mac": norm_mac(d.get("wifiMac", "")),
            "encendida": str(d.get("PowerState", "on")).lower() == "on", "token": str(d.get("TokenAuthSupport", "")).lower() == "true",
            "red": str(d.get("networkType", "")), "ip": str(d.get("ip", ""))}


def norm_mac(mac):
    h = re.sub(r"[^0-9a-fA-F]", "", str(mac or "")).upper()
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)) if len(h) == 12 else ""


def magic_packet(mac):
    m = norm_mac(mac)
    if not m:
        raise ValueError("sin dirección física")
    return b"\xff" * 6 + bytes.fromhex(m.replace(":", "")) * 16


def volume_steps(word):
    if not word:
        return 3
    if word.isdigit():
        return max(1, min(30, int(word)))
    return {"un poco": 2, "poquito": 1, "un poquito": 1, "mucho": 8, "harto": 8}.get(word, 3)


def youtube_id(text):
    m = re.search(r"(?:youtu\.be/|youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|live/|embed/))([\w-]{11})", str(text or ""))
    return m.group(1) if m else ""


# ──────────────────────────────────────────────── frases
_TV = r"(?:la |el |mi )?(?:tele|televisor|tv|smart tv)"
TV_PAIR = re.compile(rf"\b(?:conecta\w*|empareja\w*|busca\w*|configura\w*|vincula\w*|encuentra\w*)\s+{_TV}\b")
TV_FORGET = re.compile(rf"\b(?:olvida|desconecta|desvincula)\w*\s+{_TV}\b")
TV_ON = re.compile(rf"\b(?:prende|enciende|prendeme|enciendeme|prendele)\s+{_TV}\b")
TV_OFF = re.compile(rf"\b(?:apaga|apagame|apagale)\s+{_TV}\b")
TV_VOL = re.compile(rf"\b(sube|subele|baja|bajale)\s+(?:el\s+)?(?:volumen|sonido)\s+(?:a |de |del |en )?{_TV}"
                    r"(?:\s+(\d{1,2}|un poco|un poquito|poquito|mucho|harto))?\b|"
                    rf"\b(sube|subele|baja|bajale)\s+(?:a\s+)?{_TV}(?:\s+(\d{{1,2}}|un poco|un poquito|poquito|mucho|harto))?\b")
TV_MUTE = re.compile(rf"\b(?:silencia|mutea|quita el sonido (?:a |de )?|quitale el sonido (?:a )?)\s*{_TV}\b|\bdevuelve el sonido (?:a |de )?{_TV}\b")
TV_CH = re.compile(rf"\b(?:pon|ponme|cambia a|cambia al|sintoniza)\s+(?:el\s+)?canal\s+(\d{{1,4}})(?:\s+(?:en|de)\s+{_TV})?\b")
TV_CHSTEP = re.compile(rf"\bcanal\s+(siguiente|anterior)(?:\s+(?:en|de)\s+{_TV})?\b|\b(sube|baja)\s+(?:de\s+)?canal(?:\s+(?:en|de)\s+{_TV})?\b")
TV_PAUSE = re.compile(rf"\b(pausa|pausale|reanuda|continua|dale play)\s+(?:a |en )?{_TV}\b")
TV_APPS = r"(youtube|netflix|prime video|amazon prime|prime|disney plus|disney\+?|hbo max|max|spotify|star plus|star\+?|paramount plus|paramount\+?|vix|plex|twitch|apple tv)"
TV_APP = re.compile(rf"\b(?:abre|abreme|pon|ponme|entra a|entra en)\s+{TV_APPS}\s+(?:en|de)\s+{_TV}\b")
TV_PLAY = re.compile(rf"^(?:jarvis\s+)?(?:pon|ponme|reproduce|reproduceme|muestra|muestrame|busca|proyecta)\s+(?:el |un |una |la )?"
                     rf"(?:video|cancion|musica|pelicula)?\s*(?:de |del |sobre |que explica )?(.+?)\s+en\s+{_TV}$")
TV_REMOTE = re.compile(rf"\b(?:abre|muestra|muestrame|pon)\s+(?:el\s+)?control(?:\s+remoto)?\s+(?:de|del)\s+{_TV}\b|\bcontrol remoto\b")
TV_PHOTOS = re.compile(rf"\b(?:pasa|pon|muestra|manda|proyecta|envia)\w*\s+(?:las |unas |mis |los |unos )?(?:fotos|imagenes|videos)\s+"
                       rf"(?:a|en|al)\s+{_TV}\b")


def tv_parse(t):
    """→ (operación, dato) o None. t ya normalizado (sin tildes, minúsculas)."""
    if TV_FORGET.search(t):
        return ("olvidar", None)
    if TV_PAIR.search(t):
        return ("buscar", None)
    if TV_ON.search(t):
        return ("prender", None)
    if TV_OFF.search(t):
        return ("apagar", None)
    m = TV_VOL.search(t)
    if m:
        verb, amount = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        return ("volumen", ("KEY_VOLUP" if verb.startswith("sub") else "KEY_VOLDOWN", volume_steps(amount)))
    if TV_MUTE.search(t):
        return ("tecla", ["KEY_MUTE"])
    m = TV_CH.search(t)
    if m and "radio" not in t and "emisora" not in t:
        return ("tecla", [f"KEY_{d}" for d in m.group(1)] + ["KEY_ENTER"])
    m = TV_CHSTEP.search(t)
    if m:
        up = (m.group(1) or "") == "siguiente" or (m.group(2) or "") == "sube"
        return ("tecla", ["KEY_CHUP" if up else "KEY_CHDOWN"])
    m = TV_PAUSE.search(t)
    if m:
        return ("tecla", ["KEY_PAUSE" if m.group(1).startswith("paus") else "KEY_PLAY"])
    m = TV_APP.search(t)
    if m:
        return ("app", m.group(1))
    if TV_PHOTOS.search(t):
        return ("fotos", None)
    if TV_REMOTE.search(t):
        return ("control", None)
    m = TV_PLAY.search(t)
    if m and not re.search(r"\bpantalla\b", t):                  # «proyecta mi pantalla en la tele» es otra cosa
        q = m.group(1).strip()
        if q in ("youtube", "netflix") or not q:
            return ("app", q or "youtube")
        return ("youtube", q)
    return None


# ──────────────────────────────────────────────── DLNA (fotos y videos)
SSDP_ADDR = ("239.255.255.250", 1900)
ST_SAMSUNG = "urn:samsung.com:device:RemoteControlReceiver:1"
ST_AVT = "urn:schemas-upnp-org:service:AVTransport:1"


def ssdp_search(st, mx=2):
    return ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\n"
            f"MX: {mx}\r\nST: {st}\r\n\r\n").encode()


def parse_ssdp(raw):
    """Respuesta SSDP → {"location", "st", "ip"}."""
    txt = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else str(raw)
    head = {}
    for line in txt.split("\r\n")[1:]:
        k, _, v = line.partition(":")
        if k.strip():
            head[k.strip().lower()] = v.strip()
    loc = head.get("location", "")
    return {"location": loc, "st": head.get("st", ""), "ip": urllib.parse.urlparse(loc).hostname or ""}


def avt_control_url(xml_text, location):
    """Descripción UPnP del televisor → URL de control del servicio AVTransport (o '')."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return ""
    for svc in root.iter():
        if not svc.tag.endswith("service"):
            continue
        st = ctl = ""
        for c in svc:
            if c.tag.endswith("serviceType"):
                st = (c.text or "").strip()
            elif c.tag.endswith("controlURL"):
                ctl = (c.text or "").strip()
        if "AVTransport" in st and ctl:
            return urllib.parse.urljoin(location, ctl)
    return ""


MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".bmp": "image/bmp",
        ".webp": "image/webp", ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".mkv": "video/x-matroska",
        ".avi": "video/x-msvideo", ".webm": "video/webm", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav"}


def mime_of(name):
    ext = ("." + str(name).rsplit(".", 1)[-1].lower()) if "." in str(name) else ""
    return MIME.get(ext, "")


def didl(url, title, mime):
    cls = "object.item.imageItem.photo" if mime.startswith("image/") else ("object.item.audioItem.musicTrack"
                                                                            if mime.startswith("audio/") else "object.item.videoItem")
    flags = "DLNA.ORG_OP=01;DLNA.ORG_FLAGS=01700000000000000000000000000000"
    return ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
            f'<item id="1" parentID="0" restricted="1"><dc:title>{html.escape(title)}</dc:title><upnp:class>{cls}</upnp:class>'
            f'<res protocolInfo="http-get:*:{mime}:{flags}">{html.escape(url)}</res></item></DIDL-Lite>')


def soap(action, args):
    inner = "".join(f"<{k}>{v}</{k}>" for k, v in args)
    body = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
            f'<u:{action} xmlns:u="{ST_AVT}">{inner}</u:{action}></s:Body></s:Envelope>')
    return body.encode("utf-8"), {"Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": f'"{ST_AVT}#{action}"'}


def soap_set_uri(url, title, mime):
    return soap("SetAVTransportURI", [("InstanceID", "0"), ("CurrentURI", html.escape(url)),
                                      ("CurrentURIMetaData", html.escape(didl(url, title, mime)))])


def soap_play():
    return soap("Play", [("InstanceID", "0"), ("Speed", "1")])


def soap_stop():
    return soap("Stop", [("InstanceID", "0")])
