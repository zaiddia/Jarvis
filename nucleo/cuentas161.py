"""12.161: varias cuentas de Google (la del colegio y la personal). El correo y el calendario juntan todas; se responde desde la que recibió.

La lógica está en cuentasgoogle.py. Classroom, Forms y Drive usan la principal; «usa la cuenta personal» la cambia.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import bandeja
import classroom
import correo
import cuentasgoogle as G
import gmail
import gservicios
from nucleo import J

cg161 = {"clientes": {}, "de": {}, "fallas": {}}
_O161cu = "CUENTAS"


def cg161_otras():
    return G.lee(J.settings["google_others"])


def _pon161cu(ajustes):
    """Guarda ajustes que pueden ser secretos: uno vacío borra de verdad el anterior (si no, la clave de una cuenta quedaría con el correo de otra)."""
    d = {}
    for k, v in ajustes.items():
        if k in J.SECRET_FIELDS and not v:
            d[k + "_clear"] = True
        else:
            d[k] = v
    err = J.apply_settings(d)
    J.mail_cache.update(t=0.0, msgs=[], last=None)
    J._gcal["t"] = 0.0
    J.socketio.emit("settings_updated", J.public_settings())
    J.socketio.emit("cuentas161_cambio", {})
    return err


def _guarda161cu(cs):
    return _pon161cu({"google_others": G.texto(cs) if cs else ""})


def _cliente161cu(c):
    """El cliente de Google de otra cuenta, o None si esa cuenta no lo usa."""
    s = J.settings
    if not (c["classroom_refresh"] and s["classroom_client_id"] and s["classroom_client_secret"]):
        return None
    k = s["classroom_client_id"] + c["classroom_refresh"]
    if k not in cg161["clientes"]:
        cg161["clientes"][k] = classroom.Client(s["classroom_client_id"], s["classroom_client_secret"], c["classroom_refresh"])
    return cg161["clientes"][k]


def _falla161cu(c, e):
    if cg161["fallas"].get(c["id"]) != str(e):
        J.log_terminal(f"La cuenta {G.rotulo(c)} no respondió: {str(e)[:140]}", "AVISO")
    cg161["fallas"][c["id"]] = str(e)


def cg161_correos(days):
    """Los correos de las otras cuentas, cada uno con su cuenta. Si una falla, las demás siguen."""
    out = []
    for c in cg161_otras():
        if not G.sirve(c):
            continue
        try:
            cl = _cliente161cu(c)
            if cl and gmail.has_scopes(c["google_scopes"]):
                ms = [bandeja.parse(raw, mid) for mid, raw in gmail.fetch_recent(cl, days)]
            else:
                ms = bandeja.fetch_recent(c["email_address"], J.clean_app_password(c["email_app_password"]), days=days)
            cg161["fallas"].pop(c["id"], None)
        except (classroom.ClassroomError, RuntimeError) as e:
            _falla161cu(c, e)
            continue
        for m in ms:
            m["cuenta"] = G.rotulo(c)
            if m.get("msgid"):
                cg161["de"][m["msgid"]] = c["id"]
        out += ms
    return out


def cg161_envia(to_addr, asunto, cuerpo, in_reply_to):
    """Responde desde la cuenta que recibió el correo. → None si es de la principal."""
    c = next((x for x in cg161_otras() if x["id"] == cg161["de"].get(in_reply_to)), None) if in_reply_to else None
    if not c:
        return None
    nombre = J.settings["email_sender_name"].strip()
    cl = _cliente161cu(c)
    try:
        if cl and "gmail.send" in c["google_scopes"]:
            gmail.send(cl, c["email_address"], to_addr, asunto, cuerpo, nombre, in_reply_to)
            return "gmail"
    except classroom.ClassroomError as e:
        raise RuntimeError(f"la cuenta {G.rotulo(c)} no lo aceptó: {e}") from e
    if not c["email_app_password"]:
        raise RuntimeError(f"la cuenta {G.rotulo(c)} ya no tiene permiso para enviar; vuelve a agregarla")
    return correo.send(c["email_address"], J.clean_app_password(c["email_app_password"]), to_addr, asunto, cuerpo, nombre, in_reply_to=in_reply_to)


def cg161_eventos():
    """Los eventos de las otras cuentas, para el mismo calendario."""
    out = []
    for c in cg161_otras():
        cl = _cliente161cu(c)
        if not cl or not gservicios.has(c["google_scopes"], gservicios.SCOPES[0]):
            continue
        try:
            out += [dict(e, cuenta=G.rotulo(c)) for e in gservicios.list_events(cl)]
        except classroom.ClassroomError as e:
            _falla161cu(c, e)
    return out


def cg161_agrega_google():
    """Abre Google para elegir otra cuenta. → mensaje."""
    if not J.settings["classroom_refresh"] and not J.settings["email_address"].strip():
        return J.classroom_connect()                         # todavía no hay ninguna: esta es la principal
    tok = J.google_permiso("select_account consent")
    if isinstance(tok, str):
        return tok
    s = J.settings
    sc = str(tok.get("scope", ""))[:900]
    cl = classroom.Client(s["classroom_client_id"], s["classroom_client_secret"], tok["refresh_token"])
    try:
        addr = gmail.profile(cl).get("emailAddress", "")
    except classroom.ClassroomError as e:
        return f"Google aceptó la cuenta, pero no pude leer su correo ({str(e)[:120]}). Activa la Gmail API en tu proyecto y vuelve a intentarlo."
    principal = G.principal(s)
    if principal and not principal["email_address"]:
        try:
            principal["email_address"] = gmail.profile(J.classroom_client()).get("emailAddress", "")
        except classroom.ClassroomError:
            pass
    cs, err = G.agrega(cg161_otras(), {"classroom_refresh": tok["refresh_token"], "google_scopes": sc, "email_address": addr}, principal)
    if err:
        return err
    _guarda161cu(cs)
    return f"Agregué {addr or 'la cuenta'}. Su correo y su calendario ya salen junto con los de la principal."


def cg161_agrega_clave(addr, pw):
    """Otra cuenta de correo con contraseña de aplicación (se escribe en Ajustes, nunca en el chat). → (ok, mensaje)."""
    addr, pw = str(addr or "").strip(), J.clean_app_password(pw)
    if not correo.valid_sender(addr):
        return False, "Escribe la dirección de correo."
    if not pw:
        return False, "Escribe la contraseña de aplicación de esa cuenta."
    try:
        bandeja.fetch_recent(addr, pw, days=1, limit=1)
    except RuntimeError as e:
        return False, f"No pude entrar: {e}"
    cs, err = G.agrega(cg161_otras(), {"email_address": addr, "email_app_password": pw}, G.principal(J.settings))
    if err:
        return False, err
    _guarda161cu(cs)
    return True, f"Agregué {addr}. Sus correos ya salen junto con los de la principal."


def cg161_usa(i):
    r = G.cambia(J.settings, cg161_otras(), i)
    if not r:
        return "Esa cuenta ya no está."
    err = _pon161cu(dict(r[0], google_others=G.texto(r[1]) if r[1] else ""))
    p = G.principal(J.settings)
    return f"No pude guardar el cambio: {' '.join(err)}" if err else f"Listo, ahora la principal es {G.rotulo(p)}: con ella van Classroom, Drive y los correos nuevos."


def cg161_quita(i):
    cs = cg161_otras()
    c = next((x for x in cs if x["id"] == i), None)
    if not c:
        return "Esa cuenta ya no está."
    _guarda161cu([x for x in cs if x["id"] != i])
    return f"Quité {G.rotulo(c)} de Jarvis. Para retirar también el permiso en Google, entra a myaccount.google.com/permissions."


def cg161_nombra(i, nombre):
    nombre = str(nombre or "").strip()[:30]
    if i == "p":
        _pon161cu({"google_name": nombre})
    else:
        _guarda161cu([dict(c, nombre=nombre) if c["id"] == i else c for c in cg161_otras()])
    return f"Listo, esa cuenta se llama «{nombre}»." if nombre else "Le quité el nombre."


def cuentas161_voice(text, t):
    o = G.orden(text)
    if not o:
        return False
    k, d = o
    p, otras = G.principal(J.settings), cg161_otras()
    if k == "cuales":
        if not p:
            J.reply("No hay ninguna cuenta conectada. Conéctala en Ajustes › Cuentas y mensajes.", _O161cu)
        else:
            J.reply(f"La principal es {G.rotulo(p)}." + (" También tengo " + ", ".join(G.rotulo(c) for c in otras) + "." if otras else " No hay más. Di «agrega otra cuenta de Google» para sumar otra."), _O161cu)
    elif k == "otra":
        if getattr(J._tl, "remote", False):
            J.reply("Eso se hace en el computador: abre el navegador para que entres a tu cuenta.", _O161cu)
            return True
        if not (J.settings["classroom_client_id"] and J.settings["classroom_client_secret"]):
            J.reply("Para agregarla entra a Ajustes › Cuentas y mensajes › Más cuentas. Ahí puedes ponerla con una contraseña de aplicación.", _O161cu)
            return True
        J.reply("Te abro Google en el navegador: elige la otra cuenta y autoriza a Jarvis.", _O161cu)
        J.start_job("Agregando la cuenta", lambda: J.notify(cg161_agrega_google(), _O161cu), "cuentas161")
    elif k == "nombra":
        if not p:
            return False
        n = d if "@" in d else d[:1].upper() + d[1:]
        J.reply(cg161_nombra("p", n), _O161cu)
    else:
        c = G.busca(otras, d)
        if not c and p and G.busca([p], d):
            J.reply("Esa ya es la principal." if k == "usa" else "Esa es la principal. Para desconectarla, entra a Ajustes › Cuentas y mensajes.", _O161cu)
            return True
        if not c:
            if not otras:
                return False                                 # sin más cuentas, «usa la cuenta…» puede ser otra cosa
            J.reply("No sé cuál es. Tengo: " + ", ".join(G.rotulo(x) for x in otras) + ". Puedes decirme la dirección.", _O161cu)
        elif k == "usa":
            J.reply(cg161_usa(c["id"]), _O161cu)
        else:
            J.request_approval("cuentas", f"Quitar la cuenta {G.rotulo(c)}", "Jarvis deja de leer su correo y su calendario.", on_ok=lambda: J.reply(cg161_quita(c["id"]), _O161cu), on_no=lambda: J.reply("Vale, la dejo.", _O161cu),
                               say=f"¿Quito la cuenta {G.rotulo(c)} de Jarvis? Di «sí» o «no».")
    return True


@J.socketio.on("cuentas161")
def handle_cuentas161(data=None):
    """Lo que usa Ajustes. Nunca manda permisos ni contraseñas a la página."""
    d = data if isinstance(data, dict) else {}
    a, i, msg, ok = str(d.get("a") or ""), str(d.get("id") or ""), "", True
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis tiene el candado puesto.", "cuentas": []}
    if a == "google":
        def work():
            m = cg161_agrega_google()
            J.log_terminal(m, _O161cu)
            J.socketio.emit("cuentas161_cambio", {"msg": m})
        J.start_job("Agregando la cuenta", work, "cuentas161")
        msg = "Se abrió Google en tu navegador: elige la otra cuenta y autoriza a Jarvis."
    elif a == "clave":
        ok, msg = cg161_agrega_clave(d.get("dir"), d.get("pw"))
    elif a == "usa":
        msg = cg161_usa(i)
    elif a == "quita":
        msg = cg161_quita(i)
    elif a == "nombra":
        msg = cg161_nombra(i, d.get("nombre"))
    p = G.principal(J.settings)
    return {"ok": ok, "msg": msg, "max": G.MAX, "puede": bool(J.settings["classroom_client_id"] and J.settings["classroom_client_secret"]),
            "cuentas": [{"id": c["id"], "nombre": c["nombre"], "dir": c["email_address"], "google": bool(c["classroom_refresh"]), "principal": c["id"] == "p", "falla": bool(cg161["fallas"].get(c["id"]))} for c in ([p] if p else []) + cg161_otras()]}


__all__ = ["cg161", "cg161_correos", "cg161_envia", "cg161_eventos", "cg161_otras", "cg161_usa", "cuentas161_voice", "handle_cuentas161"]
