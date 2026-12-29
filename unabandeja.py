"""12.154 (lógica pura): una sola bandeja con correos, mensajes, Classroom, compromisos, pendientes, agenda y lo que está por aprobar, lo urgente arriba."""
import datetime
import os
import re
import shutil
import sqlite3
import tempfile
import unicodedata
import xml.etree.ElementTree as ET

ORDEN = {"aprobar": 0, "agenda": 1, "compromiso": 2, "pendiente": 3, "mensaje": 4, "correo": 5, "classroom": 6, "aviso": 7}
NOMBRE = {"correo": "Correos", "mensaje": "Mensajes", "classroom": "Classroom", "compromiso": "Compromisos", "pendiente": "Pendientes", "agenda": "Agenda", "aprobar": "Por aprobar", "aviso": "Avisos"}
_URGE = re.compile(r"\b(?:urgente|urge|lo antes posible|cuanto antes|para hoy|hoy mismo|ya mismo|inmediat\w+|plazo|vence|ultimo dia|a mas tardar|citacion|emergencia|accidente|hospital|rectoria)\b")
_PIDE = re.compile(r"\?|\b(?:podria\w*|puede\w*|me confirma\w*|confirm\w+|necesit\w+|por favor|favor|quedo atent\w|envi(?:a|e|ar)\w*|responda\w*|avis(?:a|e)me)\b")
# códigos, bancos y claves que llegan por notificación: ni se muestran ni se guardan
_SECRETO = re.compile(r"\b(?:codigo|clave|token|otp|pin|contrasena|password|verification|verificacion)\b.{0,60}\b\d{4,8}\b|\b\d{4,8}\b.{0,40}\b(?:es tu|is your|codigo|clave)\b|\b(?:bancolombia|nequi|daviplata|davivienda|bbva|transferencia|compra por|retiro)\b")
APPS = (("whatsapp", "WhatsApp"), ("telegram", "Telegram"), ("teams", "Teams"), ("messenger", "Messenger"), ("discord", "Discord"), ("slack", "Slack"), ("signal", "Signal"), ("instagram", "Instagram"))


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t).strip()


def urgencia(texto, conocido=False, pide=None):
    """1 = ya, 2 = hoy, 3 = cuando puedas"""
    n = norm(texto)
    p = bool(_PIDE.search(n)) if pide is None else pide
    if _URGE.search(n):
        return 1 if p or conocido else 2
    return 2 if p else 3


def secreto(texto):
    return bool(_SECRETO.search(norm(texto)))


def ordena(items, vistos, ahora):
    """Quita lo que ya marcaste (o pospusiste) y ordena: urgencia, tipo y lo más nuevo. vistos: {clave: hasta cuándo (0 = siempre)}"""
    t = ahora.timestamp()
    out = [x for x in items if x["k"] not in vistos or 0 < vistos[x["k"]] <= t]
    viejo = sorted(out, key=lambda x: str(x.get("cuando") or ""), reverse=True)
    return sorted(viejo, key=lambda x: (x["u"], ORDEN.get(x["f"], 9)))


def resumen(items):
    if not items:
        return "No hay nada pendiente en tu bandeja."
    ya = [x for x in items if x["u"] == 1]
    c = {}
    for x in items:
        c[x["f"]] = c.get(x["f"], 0) + 1
    partes = [f"{n} {({'correo': 'correos', 'mensaje': 'mensajes', 'compromiso': 'compromisos', 'pendiente': 'pendientes', 'agenda': 'de agenda', 'aprobar': 'por aprobar', 'classroom': 'de Classroom', 'aviso': 'avisos'}[f] if n > 1 else {'correo': 'correo', 'mensaje': 'mensaje', 'compromiso': 'compromiso', 'pendiente': 'pendiente', 'agenda': 'de agenda', 'aprobar': 'por aprobar', 'classroom': 'de Classroom', 'aviso': 'aviso'}[f])}" for f, n in sorted(c.items(), key=lambda kv: ORDEN[kv[0]])]
    s = "En tu bandeja hay " + (", ".join(partes[:-1]) + " y " + partes[-1] if len(partes) > 1 else partes[0]) + ". "
    if ya:
        s += "Lo urgente: " + "; ".join(f"{x['quien'] + ': ' if x.get('quien') else ''}{x['titulo'][:80]}" for x in ya[:3]) + "."
    else:
        s += "Nada es urgente."
    return s


# ---------------------------------------------------------------- las notificaciones de Windows (WhatsApp y otros chats)
def ruta_windows():
    p = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Notifications", "wpndatabase.db")
    return p if os.path.isfile(p) else ""


def _app(ident, textos):
    i = norm(ident)
    for k, n in APPS:
        if k in i:
            return n
    if "chrome" in i or "edge" in i or "brave" in i:                  # WhatsApp Web avisa por el navegador
        t = norm(" ".join(textos))
        for k, n in APPS:
            if f"{k}.com" in t or f"web.{k}" in t:
                return n
    return ""


def notificaciones(ruta, desde):
    """→ [{"app", "quien", "texto", "cuando"}] de los chats desde esa hora (más nuevas primero). Solo lee una copia; nunca toca el archivo de Windows."""
    tmp = tempfile.mkdtemp(prefix="jarvis_notif_")
    out = []
    try:
        for s in ("", "-wal"):
            if os.path.isfile(ruta + s):
                shutil.copy2(ruta + s, os.path.join(tmp, "n.db" + s))
        con = sqlite3.connect(os.path.join(tmp, "n.db"), timeout=3)
        try:
            filas = con.execute("SELECT h.PrimaryId, n.Payload, n.ArrivalTime FROM Notification n JOIN NotificationHandler h ON h.RecordId = n.HandlerId "
                                "WHERE n.Type = 'toast' ORDER BY n.ArrivalTime DESC LIMIT 300").fetchall()
        finally:
            con.close()
    except (OSError, sqlite3.Error):
        return []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for ident, carga, llego in filas:
        try:
            t = datetime.datetime.fromtimestamp(int(llego) / 1e7 - 11644473600)
            if t < desde:
                break
            x = carga if isinstance(carga, str) else bytes(carga).decode("utf-8", "replace")
            if len(x) > 60000 or "<!DOCTYPE" in x or "<!ENTITY" in x:
                continue
            tx = [re.sub(r"\s+", " ", (e.text or "")).strip() for e in ET.fromstring(x.strip("\x00 \ufeff")).iter("text")]
        except (ValueError, OSError, OverflowError, ET.ParseError, TypeError):
            continue
        tx = [y for y in tx if y]
        app = _app(ident, tx)
        if not app or len(tx) < 2 or secreto(" ".join(tx)):
            continue
        out.append({"app": app, "quien": tx[0][:80], "texto": " ".join(tx[1:3])[:500], "cuando": t.isoformat(timespec="minutes")})
    return out


def agrupa(nots):
    """Los mensajes seguidos de la misma persona, juntos."""
    g = {}
    for x in nots:
        k = (x["app"], x["quien"])
        if k in g:
            g[k]["n"] += 1
            if x["texto"] not in g[k]["textos"] and len(g[k]["textos"]) < 6:
                g[k]["textos"].append(x["texto"])
        else:
            g[k] = {"app": x["app"], "quien": x["quien"], "cuando": x["cuando"], "n": 1, "textos": [x["texto"]]}
    return list(g.values())


_J = r"^(?:jarvis )?"
_ABRE = re.compile(_J + r"(?:(?:abre|abreme|muestra|muestrame|ver|ensename) (?:la |mi )?(?:bandeja(?: unica| de todo| completa| general)?|una sola bandeja)|(?:mi )?bandeja(?: unica)?)$")
_QUE = re.compile(_J + r"(?:que (?:hay|tengo) en (?:la|mi) bandeja(?: unica)?|(?:que|quien) me (?:ha|han) escrito(?: hoy)?|que mensajes (?:tengo|hay|me llegaron)(?: (?:hoy|nuevos|sin leer))?|(?:lee|dime|resume)(?:me)? (?:mis|los) mensajes(?: (?:nuevos|de hoy|de whatsapp))?|"
                  r"(?:tengo|hay|me llegaron) mensajes(?: nuevos| de whatsapp)?|quien me (?:escribio|ha escrito)(?: (?:al|por) whatsapp)?(?: hoy)?|(?:que|cuales) mensajes de whatsapp (?:tengo|hay))$")
_MSG = re.compile(_J + r"(?:deja que leas|lee|activa|puedes leer) (?:mis |las |los )?(?:notificaciones|mensajes) (?:de (?:windows|whatsapp|los chats))(?: en la bandeja)?$|" + _J + r"activa los mensajes en la bandeja$")
_NOMSG = re.compile(_J + r"(?:no leas|deja de leer|desactiva|apaga) (?:mis |las |los )?(?:notificaciones|mensajes)(?: (?:de (?:windows|whatsapp|los chats)|en la bandeja))$")


def pide(t):
    if _NOMSG.match(t):
        return "msg_off"
    if _ABRE.match(t):
        return "abre"
    if _QUE.match(t):
        return "que"
    return "msg_on" if _MSG.match(t) else None


def prompt_mensaje(quien, app, textos, idea, wrap, perfil=""):
    return (f"Escribe la respuesta que un docente colombiano le daría a {quien} por {app}. Corta, natural y cordial, sin firma.\n"
            f"{('Así escribe: ' + perfil[:600]) if perfil else ''}\n{wrap(chr(10).join(reversed(textos)), 'LO QUE LE ESCRIBIERON')}\n"
            + (f"Lo que quiere contestar: {idea}\n" if idea else "No sabes la decisión: si hace falta un dato o un sí o no, déjalo entre [corchetes].\n")
            + 'Responde SOLO JSON: {"cuerpo": "…"}')
