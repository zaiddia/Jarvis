"""12.138: Jarvis trabaja por su cuenta entre conversaciones: «trabaja por tu cuenta», «¿qué me adelantaste?», «encárgate siempre de las
reuniones con padres».

Cada tres horas, mientras no lo estás usando, mira lo que viene y deja preparado a lo sumo dos cosas. Solo lee: nunca envía, borra, paga ni anota
notas; un correo adelantado sale solo si tú lo mandas y dices «sí». Apagado hasta que lo aceptes. La lógica está en iniciativa.py.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time

import aula
import bandeja
import bitacora
import calendario
import compromisos
import confianza
import iniciativa as IN
import notas
import seguimiento
from nucleo import J

_OI = "INICIATIVA"
in138 = {"busy": False, "ofrecido": False}
_DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def _cuando138(fecha, hora="", hoy=None):
    hoy = hoy or datetime.date.today()
    d = datetime.date.fromisoformat(str(fecha)[:10])
    n = (d - hoy).days
    s = {0: "hoy", 1: "mañana", 2: "pasado mañana"}.get(n, f"el {_DIAS[d.weekday()]} {d.day}")
    return s + (f" a las {hora}" if hora else "")


# ============================================================================ MIRAR (solo lectura)
def in138_senales(ahora=None):
    ahora = ahora or datetime.datetime.now()
    hoy, out = ahora.date(), []

    def pon(k, clase, que, cuando="", vence="", **x):
        out.append({"k": k, "clase": clase, "que": re.sub(r"\s+", " ", str(que)).strip()[:400], "cuando": cuando, "vence": vence, **x})

    def reunion():
        for e in calendario.cache["events"]:
            f, et = str(e["inicio"])[:10], IN.etapa(e["inicio"], hoy)
            if et and IN.es_reunion(e["titulo"]) and (e["todo_el_dia"] or datetime.datetime.fromisoformat(e["inicio"]).replace(tzinfo=None) > ahora):
                pon(f"ev:{e.get('uid') or e['titulo']}:{f}|{et}", "reunion", calendario.what(e), _cuando138(f, "" if e["todo_el_dia"] else str(e["inicio"])[11:16], hoy), f, titulo=e["titulo"])

    def compromiso():
        for x in compromisos.pending():
            et = IN.etapa(x.get("fecha"), hoy)
            if et and IN.adelantable(x["texto"]):
                pon(f"co:{x['id']}|{et}", "compromiso", x["texto"], _cuando138(x["fecha"], x.get("hora") or "", hoy), x["fecha"])

    def pendiente():
        for x in notas.pending():
            et = IN.etapa(x.get("fecha"), hoy)
            if et and IN.adelantable(x["texto"]):
                pon(f"no:{x.get('id')}|{et}", "pendiente", notas.what(x), _cuando138(x["fecha"], x.get("hora") or "", hoy), x["fecha"])

    def correo():
        if not (J.settings["email_read"] and J.mail_method()) or J.state.get("ai") != "ok" or "correo" in IN.data["no"]:
            return
        esperan = {a["titulo"] for a in J.aprobaciones.pending()}
        for m in compromisos.to_answer(J._mail_fetch(), J.settings["email_address"])[:8]:
            if any(t.startswith(f"Responder a {m['de_nombre']} ") for t in esperan):
                continue                                   # los borradores de la mañana ya lo tienen
            pon(f"ma:{m.get('msgid') or m['de'] + m['asunto']}|", "correo", f"Correo sin responder de {m['de_nombre']}: «{m['asunto']}»", "", "", correo=m)

    def atraso():
        for a in J.plan_attention():
            pon(f"at:{a['k']}|{hoy.isocalendar()[1]}", "atraso", a["t"])

    def alerta():
        if J.settings.get("night_shift") and J.settings.get("night_parents", True):
            return                                         # el turno de noche ya redacta esos mensajes
        for a in J.early_alerts(hoy):
            if a["tipo"] != "mejora":
                pon(f"al:{a['k']}|", "alerta", f"{a['estudiante']} ({a['curso']}) {a['detalle']}", quien=f"{a['estudiante']} de {a['curso'].split(' · ')[0]}")
    for fn in (reunion, compromiso, pendiente, correo, atraso, alerta):
        try:
            fn()
        except Exception as e:                             # noqa: BLE001  (sin calendario o sin correo: con lo demás)
            J.log_terminal(f"Iniciativa, {fn.__name__}: {str(e)[:100]}", "AVISO")
    return out


# ============================================================================ PREPARAR
def _in_ia138(pr, json_mode=False, n=900):
    IN.gasta(datetime.date.today())
    return J.ai_chat([{"role": "user", "content": pr}], json_mode=json_mode, max_tokens=n)


def _in_quien138(e):
    """Lo que Jarvis ya sabe de la persona de esa reunión o alerta. → (ficha, datos) o (None, [])."""
    q = e["s"].get("quien") or IN.con_quien(e["s"].get("titulo") or "")
    r = J.mem123_resolve(q) if q else None
    return (r, J.mem123_items(r)) if r and r.get("titulo") else (None, [])


def _in_nombres138(texto):
    """¿Nombra a un estudiante? Entonces no sale a buscar en internet."""
    n = f" {IN.norm(texto)} "
    for c in set(aula.data.get("cursos", {})) | set(seguimiento.data):
        for x in set(aula.students(c)) | set(seguimiento.data.get(c, {})):
            if any(len(w) > 3 and f" {w} " in n for w in IN.norm(x).split()):
                return True
    return False


def in138_prepara(e, ahora):
    """Hace una de las cosas escogidas. → la pieza guardada, o None si no salió nada útil."""
    s = e["s"]
    if e["que"] == "correo":
        m = s["correo"]
        d = J._extract_json(_in_ia138(bandeja.reply_prompt(dict(m, texto=confianza.scan(m["texto"])[0]), J._DRAFT_HINT, J.settings["email_sender_name"]) + confianza.RULE + J.style_ctx(), True))
        cuerpo = str(d.get("cuerpo") or "").strip()
        return IN.guarda(e, cuerpo, ahora, {k: m.get(k, "") for k in ("de", "de_nombre", "asunto", "msgid")}) if cuerpo else None
    if e["que"] == "reunion":
        r, items = _in_quien138(e)
        if not items:                                      # nadie conocido: al menos los puntos de esa reunión
            e = dict(e, que="lista", pedido=e["pedido"] or "los puntos por tratar y lo que conviene llevar")
        else:
            IN.gasta(datetime.date.today())
            pts = J.mem123_plan(r, items, s["que"])
            txt = "Lo que sé:\n" + "\n".join(f"- {x['texto'].rstrip('.')} ({x['fuente']})" for x in items[:8]) + "\n\nPara hablar:\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(pts, 1))
            return IN.guarda(e, txt, ahora)
    ctx = ""
    if e["que"] == "averigua":
        q = f"{e['titulo']} {e['pedido']}"[:160]
        if _in_nombres138(q + " " + s["que"]):
            e = dict(e, que="lista")
        else:
            fs = J.ws118_search(q, 5)
            if not fs:
                return None
            ctx = "\n".join(confianza.wrap(confianza.scan(f"{f['titulo']}: {f['resumen']}")[0][:700], f["fuente"]) for f in fs) + confianza.RULE
            txt = _in_ia138(IN.prompt_pieza(e, ctx))
            return IN.guarda(e, txt.strip() + "\n\nFuentes:\n" + "\n".join(f"- {f['titulo'][:90]}: {f['url']}" for f in fs), ahora) if txt.strip() else None
    if s["clase"] == "alerta":
        _r, items = _in_quien138(e)
        ctx = confianza.wrap("; ".join(x["texto"] for x in items[:8]), "LO QUE SE SABE") if items else ""
    txt = _in_ia138(IN.prompt_pieza(e, ctx) + J.style_ctx() * (e["que"] == "borrador")).strip()
    return IN.guarda(e, txt, ahora) if len(txt) > 30 else None


# ============================================================================ LA RONDA
def _in_puede138(ahora=None):
    """"" si puede trabajar ahora; si no, por qué no."""
    ahora = ahora or datetime.datetime.now()
    for no, por in ((J.settings.get("initiative") != "on", "no está encendido"), (J.alto124["on"], "estás en parada de emergencia"), (J.priv["on"], "estás en modo privado"), (J.lk_locked(), "Jarvis está bloqueado"),
                    (J.state.get("ai") != "ok", "la IA no está conectada"), (J.sa132["on"], "el superagente está trabajando"), (J.live.get("active"), "estás conversando"), (J.is_offline(), "no hay internet"),
                    (J.in_quiet_hours(ahora), "son tus horas de silencio")):
        if no:
            return por
    return ""


def in138_ronda(ahora=None, pedida=False):
    """Mira, escoge y prepara. → las piezas nuevas."""
    ahora = ahora or datetime.datetime.now()
    if in138["busy"]:
        return []
    in138["busy"] = True
    tope = int(J.settings.get("initiative_max", IN.TOPE_DIA))
    try:
        IN.limpia(ahora.date())
        IN.data["ronda"] = ahora.isoformat(timespec="minutes")
        ss = IN.nuevas(in138_senales(ahora), ahora.date())
        if not ss:
            IN.save()
            return []                                      # nada nuevo: no gasta ninguna consulta
        cupo = IN.queda(ahora.date(), tope) - 1
        if cupo < 1:
            return []
        eleg = IN.lee(J._extract_json(_in_ia138(IN.prompt(ss, ahora, cupo), True, 600)), ss, cupo)
        IN.marca(ss, ahora.date())
        IN.save()
        out = []
        for e in eleg:
            if not pedida and _in_puede138(ahora) or IN.queda(ahora.date(), tope) < 1:
                break
            try:
                p = in138_prepara(e, ahora)
            except J.AIError:
                raise
            except Exception as x:                         # noqa: BLE001
                J.log_terminal(f"Iniciativa, {e['titulo']}: {str(x)[:120]}", "AVISO")
                continue
            if p:
                out.append(p)
                bitacora.add(f"Adelanté por mi cuenta: {p['titulo']}", "iniciativa")
        return out
    except J.AIError as e:
        J.log_terminal(f"Iniciativa: la IA no respondió ({e.why}); lo intento en la próxima ronda.", "AVISO")
        return []
    finally:
        in138["busy"] = False


def in138_tick(ahora=None):
    """Cada diez minutos: ¿es buen momento? Trabaja solo cuando no estás usando el equipo."""
    ahora = ahora or datetime.datetime.now()
    if J.settings.get("initiative", "") == "":
        return _in_ofrece138()
    if _in_puede138(ahora) or not IN.toca(ahora, int(J.settings.get("initiative_max", IN.TOPE_DIA))) or J._idle_seconds() < 180 and J.IS_WIN:
        return []
    ps = in138_ronda(ahora)
    if ps:
        J.av126_notify("adelantos", IN.frase(ps), _OI)
    return ps


def _in_ofrece138():
    """Una sola vez: explica qué haría, qué ve y qué gasta, y pregunta."""
    if in138["ofrecido"] or J.state.get("ai") != "ok" or J.dnd_reason() or J.in_quiet_hours() or J.lk_locked() or J._idle_seconds() > 300:
        return []
    in138["ofrecido"] = True

    def pon(v, dicho):
        J.apply_settings({"initiative": v})
        J.reply(dicho, _OI)
    J.request_approval("iniciativa", "Trabajar por mi cuenta entre conversaciones", "Miro tu calendario, compromisos, pendientes, correos sin responder y alertas de estudiantes, y te dejo cosas adelantadas para revisar.\n"
                       f"Lo que uso para prepararlas va a tu IA, incluidos nombres de estudiantes y el texto de los correos. Gasta hasta {J.settings.get('initiative_max', IN.TOPE_DIA)} consultas al día.\nNunca envío, borro, pago ni anoto notas por mi cuenta.",
                       on_ok=lambda: pon("on", "Listo. Trabajo cuando no estés usando el equipo y te aviso solo si adelanté algo que valga la pena. Para apagarlo, di «no trabajes por tu cuenta»."),
                       on_no=lambda: pon("off", "Vale, no lo hago. Si cambias de opinión, di «trabaja por tu cuenta»."), ttl=6 * 3600,
                       say=f"Puedo trabajar por mi cuenta entre conversaciones: preparar tus reuniones, respuestas y pendientes, para que tú los revises. Gasta hasta {J.settings.get('initiative_max', IN.TOPE_DIA)} consultas de tu IA al día, y a ella van los datos que necesite. ¿Lo enciendo? Di «sí» o «no».")
    return []


def _in_worker138():
    time.sleep(240)
    while True:
        try:
            in138_tick()
        except Exception as e:                             # noqa: BLE001
            J.note_error(_OI, e)
        time.sleep(600)


# ============================================================================ LO QUE SE DICE
def _in_muestra138(p):
    p["estado"] = "visto"
    IN.save()
    J.show(f"Adelanto {p['n']}: {p['titulo']}" + (f" ({p['cuando']})" if p["cuando"] else "") + (f"\nPara {p['correo']['de_nombre']}, asunto «{p['correo']['asunto']}»" if p.get("correo") else "") + "\n\n" + p["texto"], _OI)


def _in_envia138(p):
    m = p.get("correo")
    if not m:
        J.reply("Ese adelanto no es un correo. Di «pasa el adelanto a Word» si lo quieres en un archivo.", _OI)
        return
    if re.search(r"\[[^\]]{2,}\]", p["texto"]):
        _in_muestra138(p)
        J.reply("Le falta un dato que dejé entre corchetes. Dímelo así: «cambia el adelanto: la reunión es el jueves a las 7».", _OI)
        return
    asunto = m["asunto"] if m["asunto"].lower().startswith(("re:", "re ")) else "Re: " + m["asunto"]

    def ok():
        J._draft_send(m, asunto, p["texto"])
        IN.opina(p, True)
    J.request_approval("correo", f"Responder a {m['de_nombre']} («{asunto[:60]}»)", p["texto"], on_ok=ok, on_no=lambda: J.reply("Vale, no lo envío. El borrador sigue ahí.", _OI), ttl=3600)


def _in_word138(p):
    if J.Document is None:
        J.reply("Falta el componente de Word: ejecuta instalar.bat o reinstala la última versión.", _OI)
        return
    d = J.Document()
    d.add_heading(p["titulo"], 1)
    for ln in p["texto"].split("\n"):
        if ln.strip():
            d.add_paragraph(re.sub(r"^\s*[-•]\s+", "", ln), style="List Bullet" if re.match(r"^\s*[-•]\s", ln) else None)
    carpeta = os.path.join(J.settings["output_dir"], "Adelantos")
    os.makedirs(carpeta, exist_ok=True)
    base = re.sub(r"[^\w \-]", "", p["titulo"]).strip()[:70] or f"Adelanto {p['n']}"
    path, k = os.path.join(carpeta, base + ".docx"), 2
    while os.path.exists(path):
        path, k = os.path.join(carpeta, f"{base} ({k}).docx"), k + 1
    d.save(path)
    J.generated_files.add(path)
    IN.opina(p, True)
    J.ar124.update(hits=[path], t=time.time())
    J.reply(f"Quedó en Word: «{os.path.basename(path)}», en Adelantos. Di «ábrelo».", _OI)


def _in_cambia138(p, tx):
    def work():
        try:
            t = J.ai_chat([{"role": "user", "content": f"Cambia este texto como lo pide su dueño: «{tx[:300]}». Conserva lo demás. Devuelve solo el texto completo.\n{confianza.wrap(p['texto'], 'TEXTO')}"}], max_tokens=1200).strip()
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), _OI)
            return
        t = re.sub(r"^<<<INICIO[^\n]*\n|\n<<<FIN[^\n]*$", "", t).strip()
        if len(t) < 20:
            J.notify("No me quedó bien el cambio, así que lo dejé como estaba.", _OI)
            return
        p["texto"] = t[:8000]
        _in_muestra138(p)
        J.notify(f"Listo, cambié el adelanto {p['n']}. Te lo dejé en el chat.", _OI)
    J.start_job("Cambiando el adelanto", work, "iniciativa")


def iniciativa138_voice(text, t):
    o = IN.orden(text)
    if not o or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea") or getattr(J._tl, "sa132", False):
        return False
    k, n, tx = o
    if k in ("on", "off"):
        J.apply_settings({"initiative": k})
        J.reply(f"Listo, trabajo por mi cuenta cuando no estés usando el equipo: hasta {J.settings.get('initiative_max', IN.TOPE_DIA)} consultas al día de tu IA, a la que van los datos que necesite. No envío ni borro nada sin tu «sí»." if k == "on" else
                "Listo, ya no trabajo por mi cuenta. Lo que adelanté sigue ahí: di «¿qué me adelantaste?».", _OI)
        return True
    if J.lk_locked():
        J.reply("Jarvis está bloqueado: eso te lo muestro cuando pongas tu PIN.", _OI)
        return True
    if k == "ya":
        if J.state.get("ai") != "ok":
            J.reply("Para eso necesito la IA conectada.", _OI)
            return True
        if in138["busy"]:
            J.reply("Justo estoy en eso. Te aviso al terminar.", _OI)
            return True
        if IN.queda(datetime.date.today(), int(J.settings.get("initiative_max", IN.TOPE_DIA))) < 2:
            J.reply("Ya usé las consultas de hoy para adelantar trabajo. Mañana sigo.", _OI)
            return True

        def work():
            ps = in138_ronda(pedida=True)
            J.notify(IN.frase(ps) if ps else "Miré tus próximos días y no vi nada nuevo que valga la pena adelantar.", _OI)
        J.reply("Miro lo que viene y te aviso.", _OI)
        J.start_job("Adelantando trabajo", work, "iniciativa")
        return True
    if k == "lista":
        v = IN.vivas()
        if not v:
            J.reply("Por ahora no tengo nada adelantado." + ("" if J.settings.get("initiative") == "on" else " Si quieres que trabaje entre conversaciones, di «trabaja por tu cuenta»."), _OI)
        elif len(v) == 1:
            _in_muestra138(v[0])
            J.reply(f"Una cosa: {v[0]['titulo']}. Te la dejé en el chat." + (" Di «envía el adelanto» si está bien, y te pido confirmar." if v[0].get("correo") else ""), _OI)
        else:
            J.show("Adelantos:\n" + "\n".join(f"{p['n']}. {p['titulo']}" + (f" ({p['cuando']})" if p["cuando"] else "") for p in v), _OI)
            J.reply(f"Tengo {len(v)}: " + "; ".join(f"{p['n']}, {p['titulo']}" for p in v[-5:]) + ". Di «muéstrame el adelanto…» con el número.", _OI)
        return True
    if k == "fijos":
        J.reply("Me encargo siempre de: " + "; ".join(IN.data["fijos"]) + "." if IN.data["fijos"] else "Todavía de nada fijo. Di, por ejemplo, «encárgate siempre de las reuniones con padres».", _OI)
        return True
    if k == "fijo":
        if len(IN.data["fijos"]) >= 10:
            J.reply("Ya me encargo de diez cosas. Quita una con «ya no te encargues de…».", _OI)
            return True
        x = confianza.scan(tx)[0].strip()
        if x and x not in IN.data["fijos"]:
            IN.data["fijos"].append(x)
            IN.save()
        J.reply(f"Anotado: me encargo siempre de {x}. Te lo dejo preparado cuando aparezca en tu calendario, compromisos, pendientes o correos." + ("" if J.settings.get("initiative") == "on" else " Para que empiece, di «trabaja por tu cuenta»."), _OI)
        return True
    if k == "fijo_no":
        IN.data["fijos"] = [x for x in IN.data["fijos"] if not (tx in IN.norm(x) or IN.norm(x) in tx)]
        IN.save()
        J.reply("Listo, eso ya no.", _OI)
        return True
    if k in ("clase_off", "clase_on"):
        if k == "clase_off" and tx not in IN.data["no"]:
            IN.data["no"].append(tx)
        elif k == "clase_on" and tx in IN.data["no"]:
            IN.data["no"].remove(tx)
        IN.save()
        J.reply(f"Listo, {'ya no te adelanto' if k == 'clase_off' else 'vuelvo a adelantarte'} {IN.CLASES[tx]}.", _OI)
        return True
    p = IN.pieza(n)
    if not p:
        J.reply(f"No tengo un adelanto {n}." if n else "No tengo nada adelantado ahora.", _OI)
    elif k == "ver":
        _in_muestra138(p)
        J.reply(f"El adelanto {p['n']}, {p['titulo']}, está en el chat.", _OI)
    elif k == "porque":
        J.reply(f"Porque vi esto: {p['origen'].rstrip('.')}{', ' + p['cuando'] if p['cuando'] else ''}." + (f" {p['porque'][:1].upper()}{p['porque'][1:]}." if p["porque"] else ""), _OI)
    elif k == "sirve":
        IN.opina(p, True)
        J.reply("Qué bueno. Lo tengo en cuenta para lo que adelante después.", _OI)
    elif k == "nosirve":
        J.reply(IN.opina(p, False) or "Listo, lo descarté. Lo tengo en cuenta para la próxima.", _OI)
    elif k == "envia":
        _in_envia138(p)
    elif k == "word":
        _in_word138(p)
    elif k == "cambia":
        if J.state.get("ai") != "ok":
            J.reply("Para cambiarlo necesito la IA conectada.", _OI)
        else:
            J.reply("Lo cambio.", _OI)
            _in_cambia138(p, tx)
    return True


def iniciativa138_start():
    IN.configure(J.CONFIG_DIR)
    threading.Thread(target=_in_worker138, daemon=True, name="iniciativa").start()


__all__ = ["in138", "in138_senales", "in138_prepara", "in138_ronda", "in138_tick", "iniciativa138_voice", "iniciativa138_start"]
