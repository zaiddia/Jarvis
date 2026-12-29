"""12.154: «abre mi bandeja»: correos, mensajes de WhatsApp y otros chats, Classroom, compromisos, pendientes, agenda y lo que está por aprobar, en una
sola pantalla con lo urgente arriba y la respuesta en borrador. Nada sale sin que tú pulses «Enviar».

Los mensajes de los chats se leen de las notificaciones de Windows y solo si lo activas. La lógica está en unabandeja.py.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time
import urllib.parse
import webbrowser

import aprobaciones
import bandeja
import calendario
import classroom
import compromisos
import confianza
import datos
import estilo
import notas
import skills
import unabandeja as UB
from nucleo import J

ba154 = {"t": 0.0, "correo_t": 0.0, "aula_t": 0.0, "aula": [], "error": "", "vistos": None, "leyendo": False}
_ba_lock154 = threading.Lock()


def _ba_vistos154():
    if ba154["vistos"] is None:
        try:
            d = datos.read_json(os.path.join(J.CONFIG_DIR, "bandeja_vistos.json"))
        except Exception:                               # noqa: BLE001
            d = None
        ba154["vistos"] = {str(k): float(v) for k, v in d.items()} if isinstance(d, dict) else {}
    return ba154["vistos"]


def ba154_marca(k, hasta=0.0):
    with _ba_lock154:
        v = _ba_vistos154()
        v[k] = hasta
        for x in list(v)[:-800]:
            v.pop(x)
        datos.write_json(os.path.join(J.CONFIG_DIR, "bandeja_vistos.json"), v)


def _ba_aula154():
    """Entregas de Classroom que todavía no has calificado (se consulta como mucho cada 30 minutos)."""
    if time.time() - ba154["aula_t"] < 1800 or not J.classroom_client():
        return ba154["aula"]
    out, cl = [], J.classroom_client()
    corte = (datetime.datetime.now() - datetime.timedelta(days=45)).isoformat()
    for c in J.classroom_courses()[:12]:
        tareas = [w for w in cl.coursework(c["id"]) if str(w.get("updateTime", "")) >= corte]
        for w in sorted(tareas, key=lambda w: w.get("updateTime", ""), reverse=True)[:4]:
            n = sum(1 for s in cl.submissions(c["id"], w["id"]) if s.get("state") == "TURNED_IN" and s.get("assignedGrade") is None)
            if n:
                d = classroom.due_of(w)
                out.append({"k": f"cr:{w['id']}:{n}", "f": "classroom", "u": 2 if d and d < datetime.datetime.now() else 3, "quien": c.get("name", ""),
                            "titulo": f"{n} {'entrega' if n == 1 else 'entregas'} sin calificar: {w.get('title', '')}", "texto": "", "cuando": "", "url": w.get("alternateLink", "")})
    ba154.update(aula=out, aula_t=time.time())
    return out


def _ba_mensajes154(ahora):
    if not J.settings.get("inbox_chats"):
        return []
    ruta = UB.ruta_windows()
    if not ruta:
        return []
    out = []
    for g in UB.agrupa(UB.notificaciones(ruta, ahora - datetime.timedelta(days=2))):
        txt = " · ".join(g["textos"])
        out.append({"k": f"msg:{g['app']}:{g['quien']}:{g['cuando']}", "f": "mensaje", "u": UB.urgencia(txt), "quien": g["quien"], "titulo": g["textos"][0][:160],
                    "texto": "\n".join(reversed(g["textos"])), "cuando": g["cuando"], "app": g["app"], "n": g["n"], "responder": True})
    return out[:40]


def ba154_items(ahora=None, traer=False):
    """Todo junto y ordenado. traer: va por correos y Classroom nuevos; si no, usa lo último que se trajo."""
    ahora = ahora or datetime.datetime.now()
    hoy, out, fallo = ahora.date(), [], []

    def suma(nombre, fn):
        try:
            out.extend(fn())
        except Exception as e:                          # noqa: BLE001  (una fuente caída no tumba las otras)
            fallo.append(f"{nombre}: {str(getattr(e, 'why', e))[:100]}")

    def correos():
        if not (J.settings["email_read"] and J.mail_method()):
            return []
        msgs = J._mail_fetch(force=traer) if traer else (J.mail_cache.get("msgs") or [])
        book = {addr.lower() for _, addr in J._mail_book().values()}
        toca = {id(m) for m in compromisos.to_answer(msgs, J.settings["email_address"])}
        ya = set(compromisos.data["respondidos"]) | set(compromisos.data["descartados"])
        L = []
        for m in msgs:
            if m["masivo"] or (m.get("msgid") or f"{m.get('de')}|{m.get('asunto')}") in ya or UB.secreto(m["asunto"]):
                continue
            L.append({"k": "mail:" + (m.get("msgid") or m["uid"]), "f": "correo", "u": UB.urgencia(m["asunto"] + " " + m["texto"][:600], m["de"] in book, id(m) in toca), "quien": m["de_nombre"],
                      "titulo": m["asunto"], "texto": m["texto"][:1500], "cuando": m["fecha"], "responder": True})
        return L[:30]

    def aprobar():
        return [{"k": f"ap:{a['id']}:{int(a['creada'])}", "f": "aprobar", "u": 1, "quien": "", "titulo": a["titulo"], "texto": a["detalle"][:1500], "id": a["id"],
                 "cuando": datetime.datetime.fromtimestamp(a["creada"]).isoformat(timespec="minutes")} for a in aprobaciones.pending()]

    def compro():
        L = []
        for x in compromisos.pending():
            st = compromisos.status(x, hoy)
            if st in ("vencido", "hoy", "mañana", "pronto"):
                L.append({"k": f"co:{x['id']}", "f": "compromiso", "u": {"vencido": 1, "hoy": 1, "mañana": 2}.get(st, 3), "quien": "", "titulo": x["texto"], "texto": "", "cuando": x["fecha"],
                          "nota": {"vencido": "Se venció", "hoy": "Hoy", "mañana": "Mañana"}.get(st, ""), "id": x["id"]})
        return L

    def pendi():
        L = []
        for n in notas.pending():
            f = n.get("fecha") or ""
            if f and f <= (hoy + datetime.timedelta(days=1)).isoformat():
                L.append({"k": f"no:{n['id']}", "f": "pendiente", "u": 1 if f < hoy.isoformat() else 2, "quien": "", "titulo": notas.what(n), "texto": "", "cuando": f + (f"T{n['hora']}" if n.get("hora") else ""),
                          "nota": "Atrasado" if f < hoy.isoformat() else "Hoy" if f == hoy.isoformat() else "Mañana", "id": n["id"]})
        return L

    def agenda():
        L = []
        for e in calendario.upcoming(limit=8):
            ini = datetime.datetime.fromisoformat(e["inicio"]).replace(tzinfo=None)
            if (ini - ahora).total_seconds() < 36 * 3600:
                L.append({"k": f"ev:{e.get('uid')}:{e['inicio']}", "f": "agenda", "u": 1 if (ini - ahora).total_seconds() < 3600 else 2 if ini.date() == hoy else 3, "quien": "", "titulo": e["titulo"],
                          "texto": e.get("lugar") or "", "cuando": ini.isoformat(timespec="minutes")})
        return L
    suma("Correo", correos)
    suma("Por aprobar", aprobar)
    suma("Compromisos", compro)
    suma("Pendientes", pendi)
    suma("Agenda", agenda)
    suma("Mensajes", lambda: _ba_mensajes154(ahora))
    suma("Classroom", _ba_aula154 if traer else lambda: ba154["aula"])
    ba154["error"] = " ".join(fallo)
    if traer:
        ba154["t"] = time.time()
    return UB.ordena(out, _ba_vistos154(), ahora)


def ba154_borrador(x, idea=""):
    """La respuesta que propone la IA, con tu forma de escribir. No envía nada."""
    if x["f"] == "correo":
        m = {"de_nombre": x["quien"], "asunto": x["titulo"], "texto": confianza.wrap(x["texto"], "EL CORREO")}
        p = bandeja.reply_prompt(m, idea or "lo que corresponda; si falta un dato o una decisión mía, déjalo entre [corchetes]", J.settings["email_sender_name"]) + J.style_ctx()
    else:
        p = UB.prompt_mensaje(x["quien"], x.get("app", "chat"), x["texto"].split("\n"), idea, confianza.wrap, estilo.data.get("perfil", ""))
    return str(J._extract_json(J.ai_chat([{"role": "user", "content": p}], json_mode=True, max_tokens=900)).get("cuerpo", "")).strip()


def _ba_correo154(k):
    return next((m for m in J.mail_cache.get("msgs") or [] if "mail:" + (m.get("msgid") or m["uid"]) == k), None)


def _ba_numero154(quien):
    """El número de esa persona en tus contactos de Jarvis, o ''."""
    n = UB.norm(quien)
    for ln in str(J.settings.get("contacts", "")).splitlines():
        a, _, b = ln.partition("=")
        if UB.norm(a) and UB.norm(a) == n:
            return re.sub(r"\D", "", b)
    return ""


def ba154_chat(x, texto):
    """Deja la respuesta escrita (o copiada) en el chat; el Enter es tuyo. → lo que se dice"""
    try:
        skills.pyperclip.copy(texto)
    except Exception:                                   # noqa: BLE001
        pass
    if x.get("app") == "WhatsApp":
        num = _ba_numero154(x["quien"])
        q = f"phone={num}&text={urllib.parse.quote(texto)}" if num else ""
        if J.IS_WIN and skills._whatsapp_desktop_installed():
            os.startfile("whatsapp://send?" + q if q else "whatsapp://")
        else:
            webbrowser.open("https://web.whatsapp.com/" + ("send?" + q if q else ""))
        return "Te dejé la respuesta escrita en el chat: revísala y pulsa Enter." if num else f"Abrí WhatsApp y copié la respuesta: entra al chat de {x['quien']} y pégala con Ctrl+V."
    return f"Copié la respuesta. Pégala en {x.get('app', 'el chat')} con Ctrl+V."


def bandeja154_voice(text, t):
    p = UB.pide(t)
    if not p:
        return False
    if getattr(J._tl, "via", None) in ("enlace", "mcp"):
        J.reply("Tu bandeja solo te la leo a ti.", "BANDEJA")
        return True
    if p in ("msg_on", "msg_off"):
        J.settings["inbox_chats"] = p == "msg_on"
        J.save_settings_file()
        J.reply("Listo: en tu bandeja saldrán los mensajes de WhatsApp y otros chats que te lleguen como notificación de Windows. Se leen en este equipo, y solo van a tu IA si me pides un borrador. "
                "Para eso necesitas WhatsApp de escritorio con sus notificaciones encendidas." if p == "msg_on" else "Ya no leo los mensajes de los chats.", "BANDEJA")
        return True
    if p == "abre" and not getattr(J._tl, "remote", False):
        J.open_window("/bandeja", "Bandeja")
        J.reply(UB.resumen(ba154_items()), "BANDEJA")
        return True
    if re.search(r"mensajes|escri", t) and not J.settings.get("inbox_chats") and not J.mail_method():
        J.reply("Todavía no puedo leer tus mensajes. Di «lee los mensajes de WhatsApp» para activarlo, o conecta tu correo con «conecta el correo».", "BANDEJA")
        return True

    def work():
        L = ba154_items(traer=True)
        if re.search(r"mensajes|escri", t):
            L = [x for x in L if x["f"] in ("mensaje", "correo")]
            if "whatsapp" in t:
                L = [x for x in L if x.get("app") == "WhatsApp"]
            s = "Te escribieron: " + "; ".join(f"{x['quien']} ({x.get('app') or 'correo'}), {x['titulo'][:90]}" for x in L[:5]) + (f"; y {len(L) - 5} más" if len(L) > 5 else "") + "." if L else "No tienes mensajes nuevos."
            if not J.settings.get("inbox_chats"):
                s += " Eso es solo del correo: para los chats di «lee los mensajes de WhatsApp»."
        else:
            s = UB.resumen(L)
        J.reply(s, "BANDEJA")
    if getattr(J._tl, "capture", None) is not None:
        work()
    else:
        J.start_job("Reviso tu bandeja", work, "bandeja")
    return True


@J.app.route("/bandeja")
def bandeja154_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("bandeja154.html", version=J.VERSION)


@J.socketio.on("bandeja154")
def handle_bandeja154(data=None):
    d, msg = data or {}, ""
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis está bloqueado: escribe tu PIN."}
    a, k = str(d.get("accion") or ""), str(d.get("k") or "")
    items = ba154_items(traer=a == "traer")
    x = next((i for i in items if i["k"] == k), None)
    if a in ("borrador", "enviar", "listo", "luego", "aprobar", "rechazar", "abrir") and not x:
        return {"ok": False, "msg": "Eso ya no está en la bandeja.", "items": items, "nombres": UB.NOMBRE}
    if a == "borrador":
        if J.state.get("ai") != "ok":
            return {"ok": False, "msg": "Para el borrador necesito la IA conectada."}
        try:
            return {"ok": True, "msg": "", "cuerpo": ba154_borrador(x, str(d.get("idea") or "")[:500])}
        except Exception as e:                          # noqa: BLE001
            return {"ok": False, "msg": f"No pude hacer el borrador: {getattr(e, 'why', e)}"}
    if a == "enviar":
        cuerpo = str(d.get("cuerpo") or "").strip()
        if not cuerpo or re.search(r"\[[^\]]{2,}\]", cuerpo):
            return {"ok": False, "msg": "Completa lo que está entre [corchetes] antes de enviar." if cuerpo else "La respuesta está vacía."}
        if x["f"] == "correo":
            m = _ba_correo154(k)
            if not m:
                return {"ok": False, "msg": "Ese correo ya no está cargado: actualiza la bandeja."}
            asunto = m["asunto"] if m["asunto"].lower().startswith(("re:", "re ")) else "Re: " + m["asunto"]
            try:
                J.mail_send(m["de"], asunto, cuerpo, in_reply_to=m.get("msgid", ""))
            except RuntimeError as e:
                return {"ok": False, "msg": f"No pude enviarlo: {e}"}
            compromisos.mark_answered(m)
            J.learn_style(cuerpo, "respuesta")
            msg = f"Enviado a {x['quien']}."
        else:
            msg = ba154_chat(x, cuerpo)
        ba154_marca(k)
    elif a == "listo":
        if x["f"] == "compromiso":
            compromisos.done(x["id"])
        elif x["f"] == "pendiente":
            notas.set_done(x["id"])
        elif x["f"] == "correo" and _ba_correo154(k):
            compromisos.mark_answered(_ba_correo154(k), discard=True)
        ba154_marca(k)
    elif a == "luego":
        ba154_marca(k, time.time() + 3 * 3600)
        msg = "Te lo vuelvo a mostrar en 3 horas."
    elif a in ("aprobar", "rechazar"):
        msg = ("Aprobado." if a == "aprobar" else "Rechazado.") if J.resolve_approval(x["id"], a == "aprobar", "bandeja") else "Eso ya no estaba por aprobar."
    elif a == "abrir" and str(x.get("url", "")).startswith("https://"):
        webbrowser.open(x["url"])
    elif a == "chats":
        J.apply_settings({"inbox_chats": bool(d.get("on"))})
    if a not in ("", "traer"):
        items = ba154_items()
    return {"ok": True, "msg": msg, "items": items, "nombres": UB.NOMBRE, "chats": bool(J.settings.get("inbox_chats")), "correo": bool(J.mail_method()), "error": ba154["error"],
            "t": time.strftime("%H:%M", time.localtime(ba154["t"])) if ba154["t"] else ""}


__all__ = ["ba154", "ba154_marca", "ba154_items", "ba154_borrador", "ba154_chat", "bandeja154_voice", "bandeja154_page", "handle_bandeja154"]
