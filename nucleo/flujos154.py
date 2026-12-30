"""12.154: automatizaciones que se ven. «Cuando llegue un correo de la coordinadora, guárdalo, resúmelo y avísame»: Jarvis la dibuja en bloques, tú la
revisas y la activas.

Lo que llega de fuera (un correo, un archivo) nunca se vuelve una orden: solo se guarda, se resume o se nombra en un aviso, y lo que se envía o borra
sigue pidiendo tu «sí». La lógica está en flujos.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import shutil
import threading
import time

import aprobaciones
import automaticos
import bandeja
import calendario
import confianza
import equipo
import flujos as FL
import horario
import notas
import rutinas
import tareas
import vidadiaria
from nucleo import J

fl154 = {"on": False, "th": None, "correo_t": 0.0, "procs": None, "cargador": None, "ssid": None, "corre": set(), "tam": {}}


def fl154_carpeta(nombre, crea=False):
    """«Descargas», «Talleres» o una ruta completa → la carpeta. Un nombre suelto va dentro de Documentos › Jarvis."""
    n = str(nombre or "").strip().strip('"')
    casa = os.path.expanduser("~")
    con = {"descargas": "Downloads", "downloads": "Downloads", "escritorio": "Desktop", "documentos": "Documents", "imagenes": "Pictures", "videos": "Videos"}.get(FL.norm(n))
    if con:
        p = os.path.join(casa, con)
    elif os.path.isabs(n):
        p = os.path.normpath(n)
    else:
        limpio = re.sub(r'[<>:"|?*\\/]+|\.\.+', " ", n).strip(" .") or "Automatizaciones"
        p = os.path.join(J.settings["output_dir"], limpio)
        for base in ("Desktop", "Documents"):           # si ya tienes una carpeta con ese nombre, esa
            if n and os.path.isdir(os.path.join(casa, base, limpio)):
                p = os.path.join(casa, base, limpio)
                break
    if crea:
        os.makedirs(p, exist_ok=True)
    return p


def _fl_libre154(carpeta, nombre):
    b, e = os.path.splitext(re.sub(r'[<>:"|?*\\/\r\n\t]+', " ", nombre).strip(" .")[:120] or "archivo")
    p, n = os.path.join(carpeta, b + e), 1
    while os.path.exists(p):
        n += 1
        p = os.path.join(carpeta, f"{b} ({n}){e}")
    return p


def _fl_avisa154(txt, donde):
    if donde in ("pc", "ambos"):
        J.notify(txt, "AUTOMATIZACIÓN")
    if donde in ("celular", "ambos") and not (J.phone_send("⚙️ " + txt) if J.telegram_ready() or J.whatsapp_ready() else False) and donde == "celular":
        J.notify(txt + " (No pude mandarlo al celular: conecta Telegram en Ajustes.)", "AUTOMATIZACIÓN")


def _fl_accion154(a, x, ctx):
    """Hace un bloque. → lo que pasó (y completa ctx con lo que usarán los siguientes)"""
    t = a["tipo"]
    if t == "esperar":
        fin = time.time() + 60 * a["min"]
        while time.time() < fin and fl154["on"] and not J.alto124["on"]:
            time.sleep(1)
        return f"esperé {a['min']} min"
    if t == "resumir":
        cuerpo = ctx.get("texto") or ""
        if ctx.get("ruta") and not cuerpo:
            cuerpo = J.fl154_texto(ctx["ruta"])
        if not cuerpo.strip():
            raise ValueError("no había texto para resumir")
        ctx["resumen"] = J.ai_chat([{"role": "user", "content": "Resume en dos frases, para decirlo en voz alta, sin saludar. Di qué piden y para cuándo, si lo dice.\n"
                                     + confianza.wrap(cuerpo[:8000], ctx.get("titulo", "TEXTO"))}], max_tokens=300).strip()
        return "lo resumí"
    if t == "guardar":
        d = fl154_carpeta(a["carpeta"], True)
        if ctx.get("ruta"):
            p = _fl_libre154(d, os.path.basename(ctx["ruta"]))
            if os.path.normcase(os.path.dirname(ctx["ruta"])) == os.path.normcase(d):
                return "ya estaba en esa carpeta"
            (shutil.copy2 if a["como"] == "copiar" else shutil.move)(ctx["ruta"], p)
            ctx["ruta"] = p
        elif ctx.get("texto"):
            p = _fl_libre154(d, f"{datetime.date.today().isoformat()} {ctx.get('de', '')} {ctx.get('asunto', '')}.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write(f"De: {ctx.get('de', '')}\nAsunto: {ctx.get('asunto', '')}\nFecha: {ctx.get('fecha', '')}\n\n{ctx['texto']}\n" + (f"\nResumen: {ctx['resumen']}\n" if ctx.get("resumen") else ""))
        else:
            return "no había nada que guardar"
        ctx["guardado"] = p
        J.generated_files.add(p)
        return f"lo guardé en {os.path.basename(d)}"
    if t == "borrador":
        m = ctx.get("correo")
        if not m:
            return "no había un correo para responder"
        J.fl154_borrador(m, a["idea"])
        return "dejé la respuesta por aprobar"
    if t == "pendiente":
        notas.add(FL.rellena(a["texto"], ctx)[:300])
        return "lo anoté en pendientes"
    if t == "avisar":
        s = FL.rellena(a["texto"], ctx) or (f"Correo de {ctx['de']}: «{ctx['asunto']}»." if ctx.get("correo") or ctx.get("asunto") else f"Llegó {ctx['archivo']}." if ctx.get("archivo") else
                                             f"{ctx.get('titulo') or x['nombre']}.")
        if ctx.get("resumen") and not a["texto"]:
            s += " " + ctx["resumen"]
        if ctx.get("guardado") and not a["texto"]:
            s += f" Lo guardé en {os.path.basename(os.path.dirname(ctx['guardado']))}."
        ctx["dicho"] = s
        if not J.rv156_filtra("f:" + x["id"], a.get("filtro", ""), s if a.get("filtro") == "cambia" else f"{s} {ctx.get('asunto', '')} {ctx.get('texto', '')}"):      # 12.156
            return "no te avisé: " + ("no es urgente" if a["filtro"] == "urgente" else "dice lo mismo")
        ctx["aviso"] = a["donde"]
        _fl_avisa154(s, a["donde"])
        return "te avisé"
    for p in FL._trozos(a["texto"]) or [a["texto"]]:   # una orden que escribiste tú; nunca lleva texto de un correo
        J._tl.via, antes = "tarea", getattr(J._tl, "via", None)
        try:
            J.process_command(p)
        finally:
            J._tl.via = antes
    return f"hice «{a['texto'][:60]}»"


def fl154_texto(ruta):
    """El texto de un archivo, con el lector de adjuntos de siempre."""
    import adjuntos
    try:
        return str(adjuntos.text_of({"ruta": ruta, "tipo": adjuntos.kind_of(ruta), "ext": os.path.splitext(ruta)[1].lower()}, 20000) or "")
    except Exception:                                   # noqa: BLE001
        return ""


def fl154_borrador(m, idea=""):
    raw = J.ai_chat([{"role": "user", "content": bandeja.reply_prompt(dict(m, texto=confianza.wrap(m["texto"][:2500], "EL CORREO")), idea or "lo que corresponda; si falta un dato o una decisión mía, déjalo entre [corchetes]",
                                                                      J.settings["email_sender_name"]) + J.style_ctx()}], json_mode=True, max_tokens=900)
    cuerpo = str(J._extract_json(raw).get("cuerpo", "")).strip()
    if not cuerpo:
        raise ValueError("la IA no devolvió la respuesta")
    asunto = m["asunto"] if m["asunto"].lower().startswith(("re:", "re ")) else "Re: " + m["asunto"]
    J.request_approval("correo", f"Responder a {m['de_nombre']} («{asunto[:60]}»)", cuerpo, on_ok=lambda: J._draft_send(m, asunto, cuerpo), on_no=lambda: None, ttl=16 * 3600, quiet=True)


def fl154_corre(x, ctx, prueba=False):
    """Hace los bloques en orden; si uno falla, sigue con los que no dependen de él y lo cuenta. prueba: no toca nada, solo dice qué haría. → [(ok, texto)]"""
    out = []
    if prueba:
        ctx = dict(FL.ejemplo(x["si"]), resumen="(aquí va el resumen)", **ctx)
        for a in x["haz"]:
            s = FL.dice_haz(a, x["si"])
            if a["tipo"] in ("avisar", "pendiente") and a["texto"]:
                s = s.replace(a["texto"], FL.rellena(a["texto"], ctx))
            if a["tipo"] == "guardar":
                s += f" ({fl154_carpeta(a['carpeta'])})"
            out.append((True, s))
        return out
    if x["id"] in fl154["corre"]:
        return out
    fl154["corre"].add(x["id"])
    try:
        for a in x["haz"]:
            if J.alto124["on"]:
                out.append((False, "parada de emergencia"))
                break
            try:
                out.append((True, _fl_accion154(a, x, ctx)))
            except Exception as e:                      # noqa: BLE001
                out.append((False, f"{FL.HAZ[a['tipo']].lower()}: {str(getattr(e, 'why', e))[:120]}"))
        mal = [s for ok, s in out if not ok]
        J.rv156_corrio("f:" + x["id"], not mal, ctx.get("dicho") or (mal[0] if mal else ""), ctx.get("dicho", "") if ctx.get("aviso") in ("pc", "ambos") else "")      # 12.156
        FL.nota(x, not mal, f"{ctx.get('titulo') or FL.dice_si(x['si'])}: " + ", ".join(s for _o, s in out))
        J.log_terminal(f"Automatización «{x['nombre']}»: " + ", ".join(s for _o, s in out), "AUTOMATIZACIÓN")
        if mal:
            J.notice_add(f"La automatización «{x['nombre']}» falló en un paso: {mal[0]}.", "aviso", "AUTOMATIZACIÓN")
        J.socketio.emit("flujos154_cambio", {})
    finally:
        fl154["corre"].discard(x["id"])
    return out


def _fl_lanza154(x, ctx):
    threading.Thread(target=fl154_corre, args=(x, ctx), daemon=True, name="automatizacion").start()


# ============================================================================ LO QUE LAS DESPIERTA
def _fl_archivos154(x):
    """Archivos nuevos en la carpeta que ya terminaron de bajar (el tamaño no cambia entre dos miradas)."""
    d = fl154_carpeta(x["si"]["carpeta"])
    try:
        nombres = [f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f)) and FL.casa_archivo(x["si"], f)]
    except OSError:
        return []
    nuevo = x["id"] not in FL.data["vistos"]
    out = []
    for f in nombres:
        p = os.path.join(d, f)
        try:
            st = os.stat(p)
        except OSError:
            continue
        k = f"{f}|{int(st.st_mtime)}"
        if nuevo:
            FL.visto(x["id"], k)                        # lo que ya estaba al activarla no cuenta
            continue
        if k in FL.data["vistos"][x["id"]]:
            continue
        if fl154["tam"].get(p) != st.st_size:
            fl154["tam"][p] = st.st_size
            continue
        fl154["tam"].pop(p, None)
        FL.visto(x["id"], k)
        out.append({"archivo": f, "ruta": p, "titulo": f})
    if nuevo:
        FL.data["vistos"].setdefault(x["id"], [])
    return out[:20]


def fl154_tick(ahora=None):
    """Una vuelta (cada 20 s): mira qué pasó y lanza las que tocan. → [(flujo, ctx)]"""
    ahora = ahora or datetime.datetime.now()
    vivos = [x for x in FL.data["flujos"] if x["on"]]
    por = {}
    for x in vivos:
        por.setdefault(x["si"]["tipo"], []).append(x)
    sale = []
    if por.get("correo") and time.time() - fl154["correo_t"] > 180 and J.settings["email_read"] and J.mail_method():
        fl154["correo_t"] = time.time()
        for m in reversed(J.mail_fetch_recent(days=1)):
            for x in por["correo"]:
                nuevo = x["id"] not in FL.data["vistos"]
                if nuevo:
                    FL.data["vistos"][x["id"]] = []
                    x["_semilla"] = True
                if FL.casa_correo(x["si"], m) and not FL.visto(x["id"], m.get("msgid") or m["uid"]) and not x.get("_semilla"):
                    sale.append((x, {"correo": m, "de": m["de_nombre"], "asunto": m["asunto"], "texto": m["texto"], "fecha": m["fecha"], "titulo": f"correo de {m['de_nombre']}"}))
        for x in por["correo"]:
            x.pop("_semilla", None)
            FL.data["vistos"].setdefault(x["id"], [])
    for x in por.get("archivo", []):
        sale += [(x, c) for c in _fl_archivos154(x)]
    for x in por.get("hora", []):
        if FL.toca_hora(x["si"], ahora) and not FL.visto(x["id"], ahora.date().isoformat()):
            sale.append((x, {"titulo": FL.dice_si(x["si"])}))
    if por.get("clase"):
        nx, dia = horario.next_class(ahora)
        if nx and dia == ahora.date():
            falta = (datetime.datetime.combine(dia, datetime.time(*map(int, nx["inicio"].split(":")))) - ahora).total_seconds() / 60
            for x in por["clase"]:
                if 0 < falta <= x["si"]["min"] and FL.norm(x["si"]["curso"]) in FL.norm(f"{nx['curso']} {nx.get('materia', '')}") and not FL.visto(x["id"], f"{dia}{nx['inicio']}"):
                    sale.append((x, {"titulo": f"En {round(falta)} minutos tienes {horario.label(nx)}"}))
    if por.get("evento"):
        for e in calendario.upcoming(limit=6):
            falta = (datetime.datetime.fromisoformat(e["inicio"]).replace(tzinfo=None) - ahora).total_seconds() / 60
            for x in por["evento"]:
                if 0 < falta <= x["si"]["min"] and all(w in FL.norm(e["titulo"]) for w in FL.norm(x["si"]["contiene"]).split()) and not FL.visto(x["id"], f"{e.get('uid')}{e['inicio']}"):
                    sale.append((x, {"titulo": f"En {round(falta)} minutos: {e['titulo']}", "texto": e.get("lugar") or ""}))
    if por.get("app"):
        ps = J._proc_names()
        nuevos = ps - fl154["procs"] if fl154["procs"] is not None else set()
        fl154["procs"] = ps
        for p in nuevos:
            quien = FL.norm(equipo.friendly(p) + " " + p)
            sale += [(x, {"titulo": f"Se abrió {x['si']['nombre']}"}) for x in por["app"] if FL.norm(x["si"]["nombre"]) in quien]
    if por.get("cargador") and J.psutil is not None:
        try:
            b = J.psutil.sensors_battery()
        except Exception:                               # noqa: BLE001
            b = None
        if b is not None:
            if fl154["cargador"] is not None and bool(b.power_plugged) != fl154["cargador"]:
                sale += [(x, {"titulo": FL.dice_si(x["si"])}) for x in por["cargador"] if (x["si"]["como"] == "on") == bool(b.power_plugged)]
            fl154["cargador"] = bool(b.power_plugged)
    if por.get("wifi"):
        s = J.wifi_now(max_age=25)
        if s and fl154["ssid"] is not None and s != fl154["ssid"]:
            sale += [(x, {"titulo": FL.dice_si(x["si"])}) for x in por["wifi"] if FL.norm(x["si"]["red"]) in FL.norm(s)]
        fl154["ssid"] = s
    FL.save()
    sale = [(x, c) for x, c in sale if FL.permitido(x, ahora)]
    return sale


def _fl_ciclo154():
    time.sleep(25)
    for x in [x for x in FL.data["flujos"] if x["on"] and x["si"]["tipo"] == "encender" and FL.permitido(x, datetime.datetime.now())]:
        _fl_lanza154(x, {"titulo": "Se encendió Jarvis"})
    while fl154["on"]:
        try:
            for x, c in fl154_tick():
                _fl_lanza154(x, c)
        except Exception as e:                          # noqa: BLE001
            J.note_error("AUTOMATIZACIÓN", e)
        time.sleep(20)


# ============================================================================ VOZ
def fl154_falta(x):
    """Lo que hace falta conectar para que funcione, en una frase, o ''."""
    t = x["si"]["tipo"]
    if t == "correo" and not (J.settings["email_read"] and J.mail_method()):
        return "Para eso conecta primero tu correo: di «conecta el correo»."
    if t == "clase" and not horario.items:
        return "Para eso pon tu horario en Ajustes, sección Aula."
    if t == "evento" and not J.cal_configured():
        return "Para eso conecta tu calendario en Ajustes, sección Cuentas."
    if any(a["tipo"] == "avisar" and a["donde"] != "pc" for a in x["haz"]) and not (J.telegram_ready() or J.whatsapp_ready()):
        return "Para avisarte al celular conecta Telegram: hasta entonces te aviso aquí."
    return ""


def fl154_activa(x, on=True):
    x["on"] = bool(on)
    if on:
        FL.data["vistos"].pop(x["id"], None)            # lo que ya estaba no cuenta: empieza desde ahora
        fl154["correo_t"] = 0.0
    FL.save()
    J.socketio.emit("flujos154_cambio", {})


def _fl_propone154(x):
    x = FL.pon(dict(x, on=False))
    if not getattr(J._tl, "remote", False):
        J.open_window(f"/automatizaciones?f={x['id']}", "Automatizaciones")
    falta = fl154_falta(x)
    J.request_approval("automatizacion", f"Activar «{x['nombre']}»", FL.describe(x), on_ok=lambda: (fl154_activa(x), J.reply("Activada. Di «abre mis automatizaciones» para verla o cambiarla.", "AUTOMATIZACIÓN")),
                       on_no=lambda: J.reply("Vale, la dejo apagada. Está en «abre mis automatizaciones».", "AUTOMATIZACIÓN"), ttl=1800,
                       say=f"{FL.describe(x)}. {falta + ' ' if falta else ''}Te la dibujé en bloques. ¿La activo? Di «sí» o «no».")


def flujos154_voice(text, t):
    p = FL.pide(t)
    if p and p[0] == "abre":
        J.open_window("/automatizaciones", "Automatizaciones")
        n = len(FL.data["flujos"])
        J.reply(f"Te abro tus automatizaciones: {n} en bloques, {sum(1 for x in FL.data['flujos'] if x['on'])} encendidas." if n else
                "Te abro la pantalla. Todavía no tienes ninguna en bloques; di, por ejemplo: «cuando llegue un correo de la coordinadora, guárdalo y avísame».", "AUTOMATIZACIÓN")
        return True
    ajeno = getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea")
    if p:
        x = FL.busca(p[1]) if p[1] else (FL.data["flujos"][-1] if FL.data["flujos"] else None)
        if not x:
            return False                                # quizá es un disparador de los de antes
        if ajeno:
            return False
        if p[0] in ("on", "off"):
            fl154_activa(x, p[0] == "on")
            J.reply(f"{'Activé' if p[0] == 'on' else 'Pausé'} «{x['nombre']}»." + (" " + fl154_falta(x) if p[0] == "on" else ""), "AUTOMATIZACIÓN")
        elif p[0] == "quita":
            FL.quita(x["id"])
            J.socketio.emit("flujos154_cambio", {})
            J.reply(f"Borré la automatización «{x['nombre']}».", "AUTOMATIZACIÓN")
        else:
            J.reply("Si pasara ahora: " + "; ".join(s for _o, s in fl154_corre(x, {}, prueba=True)) + ". No hice nada de eso, solo lo probé.", "AUTOMATIZACIÓN")
        return True
    x, pedido = FL.entiende(text)
    if ajeno:
        return False
    if FL.me_toca(x, pedido):
        _fl_propone154(x)
        return True
    if not pedido:
        return False
    if len(t.split()) <= 5 and not x:
        J.open_window("/automatizaciones?nueva=1", "Automatizaciones")
        J.reply("¿Qué quieres automatizar? Dímelo con «cuando pase esto, haz aquello», o ármala en la pantalla que te abrí.", "AUTOMATIZACIÓN")
        return True
    if J.state.get("ai") != "ok":
        J.reply("No entendí cuándo debe empezar. Dímelo así: «cuando llegue un correo de Ana, guárdalo y avísame».", "AUTOMATIZACIÓN")
        return True

    def work():
        try:
            d = J._extract_json(J.ai_chat([{"role": "user", "content": FL.prompt(text)}], json_mode=True, max_tokens=900))
        except Exception as e:                          # noqa: BLE001
            J.reply(f"No pude armarla: {getattr(e, 'why', e)}.", "AUTOMATIZACIÓN")
            return
        y = FL.valida(d)
        if y:
            _fl_propone154(y)
        else:
            J.reply("Me falta algo para armarla: " + str((d or {}).get("no") or "dime cuándo empieza y qué hago").rstrip(".") + ".", "AUTOMATIZACIÓN")
    J.reply("La armo y te la muestro.", "AUTOMATIZACIÓN")
    J.start_job("Armando la automatización", work, "automatizacion")
    return True


# ============================================================================ LA PANTALLA
def _fl_viejas154():
    """Las reglas que ya tenías por voz (disparadores, avisos, tareas y rutinas con hora), para verlas en el mismo sitio."""
    out = []
    for i, x in enumerate(vidadiaria.data["disparadores"], 1):
        out.append({"id": f"d:{x['id']}", "n": i, "si": vidadiaria.describe(x).split(":")[0], "haz": x["accion"], "de": "Disparador"})
    for r in automaticos.data["reglas"]:
        out.append({"id": f"r:{r['id']}", "si": automaticos.describe(r).split(", te aviso")[0], "haz": "Avisarte" + (" también al celular" if r.get("celular") else ""), "de": "Aviso"})
    for r in automaticos.data["recurrentes"]:
        out.append({"id": f"p:{r['id']}", "si": automaticos.when_text(r).capitalize(), "haz": r["pedido"], "de": "Proyecto que se repite"})
    for x in tareas.tasks:
        out.append({"id": f"t:{x['id']}", "si": tareas.when_text(x["cuando"]).capitalize(), "haz": x["orden"], "de": "Tarea programada"})
    for r in rutinas.routines:
        if r.get("cuando"):
            out.append({"id": "", "si": r["cuando"].capitalize(), "haz": f"Rutina «{r['nombre']}»: " + ", ".join(r["pasos"][:5]), "de": "Rutina"})
    return out


@J.app.route("/automatizaciones")
def flujos154_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("flujos154.html", version=J.VERSION)


def _fl_estado154():
    return {"flujos": [dict(x, dice=FL.describe(x), falta=fl154_falta(x), si_txt=FL.dice_si(x["si"]), haz_txt=[FL.dice_haz(a, x["si"]) for a in x["haz"]]) for x in FL.data["flujos"]],
            "viejas": _fl_viejas154(), "SI": FL.SI, "HAZ": FL.HAZ, "CSI": FL.CAMPOS_SI, "CHAZ": FL.CAMPOS_HAZ}


@J.socketio.on("flujos154")
def handle_flujos154(data=None):
    d, msg, fid = data or {}, "", ""
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis está bloqueado: escribe tu PIN."}
    a = str(d.get("accion") or "")
    x = FL.busca(str(d.get("id") or "")) if d.get("id") else None
    if a == "guardar":
        era = x["on"] if x else False
        y = FL.pon(dict(d.get("flujo") or {}, on=era))
        if not y:
            return {"ok": False, "msg": "Le falta algo: revisa la hora, el nombre del programa o que haya al menos una acción completa."}
        fid = y["id"]
        if era:
            fl154_activa(y)
        msg = "Guardada." + ("" if y["on"] else " Está apagada: actívala cuando quieras.")
    elif a in ("on", "off") and x:
        fl154_activa(x, a == "on")
        for p in aprobaciones.pending():                # la pregunta de voz ya quedó contestada aquí
            if p["tipo"] == "automatizacion" and p["titulo"] == f"Activar «{x['nombre']}»":
                aprobaciones.resolve(p["id"], a == "on", "pantalla")
        msg = ("Activada. " + fl154_falta(x)).strip() if a == "on" else "Pausada."
    elif a == "quitar" and x:
        FL.quita(x["id"])
        msg = "Borrada."
    elif a == "probar":
        y = FL.valida(d.get("flujo") or {})
        return {"ok": bool(y), "msg": "" if y else "Complétala antes de probarla.", "pasos": [s for _o, s in fl154_corre(y, {}, prueba=True)] if y else []}
    elif a == "entender":
        y, _p = FL.entiende(str(d.get("texto") or "")[:600])
        if not y and J.state.get("ai") == "ok":
            try:
                r = J._extract_json(J.ai_chat([{"role": "user", "content": FL.prompt(str(d.get("texto") or ""))}], json_mode=True, max_tokens=900))
                y = FL.valida(r)
                msg = "" if y else str((r or {}).get("no") or "")
            except Exception as e:                      # noqa: BLE001
                msg = f"La IA no respondió: {getattr(e, 'why', e)}"
        return {"ok": bool(y), "flujo": y and dict(y, on=False), "msg": msg or ("" if y else "No entendí cuándo empieza. Ejemplo: «cuando llegue un correo de Ana, guárdalo y avísame».")}
    elif a == "quitar_vieja":
        k, _, n = str(d.get("id") or "").partition(":")
        if k == "d":
            i = next((i for i, y in enumerate(vidadiaria.data["disparadores"], 1) if y["id"] == n), 0)
            vidadiaria.remove_trigger(str(i)) if i else None
        elif k == "r":
            automaticos.remove_rule(n)
        elif k == "p":
            hit = next((y for y in automaticos.data["recurrentes"] if str(y["id"]) == n), None)
            if hit:
                automaticos.data["recurrentes"].remove(hit)
                automaticos.save()
        elif k == "t":
            tareas.remove(n)
        msg = "Quitada."
    return dict(_fl_estado154(), ok=True, msg=msg, id=fid)


def flujos154_start():
    FL.configure(os.path.join(J.CONFIG_DIR, "automatizaciones.json"))
    fl154.update(on=True, th=threading.Thread(target=_fl_ciclo154, daemon=True, name="automatizaciones"))
    fl154["th"].start()


__all__ = ["fl154", "fl154_carpeta", "fl154_texto", "fl154_borrador", "fl154_corre", "fl154_tick", "fl154_falta", "fl154_activa", "flujos154_voice", "flujos154_page", "handle_flujos154",
           "flujos154_start"]
