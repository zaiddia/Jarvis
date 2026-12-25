"""12.101: modo cine, proyectar la pantalla en la tele, sonidos para concentrarse o dormir y oficios de la casa
(lógica pura en velada.py).

- «Modo cine» (o «noche de película», «modo cine en Disney»): prende la tele, abre la app, pone «no molestar» y para los
  sonidos; «se acabó la película» devuelve todo y cuenta lo que llegó mientras tanto.
- «Proyecta mi pantalla en la tele»: abre el panel «Transmitir» de Windows (usted escoge el televisor); «pon la
  pantalla extendida / duplicada», «deja de proyectar».
- «Pon lluvia por 30 minutos», «ruido blanco», «sonidos para dormir», «pon lluvia en la tele», «baja el sonido».
  Generados aquí mismo (sin internet), se repiten sin cortes y se apagan suavemente.
- «Agrega el oficio lavar la loza para Sofía, Juan y Ana cada día», «¿a quién le toca sacar la basura?», «Sofía ya
  lavó la loza», «¿qué oficios faltan?»; recordatorio diario a la hora de Ajustes y ventana «Oficios».
"""
import datetime
import os
import subprocess
import threading
import time

from nucleo import J
import velada as VL

_VL_O = {"cine": "CINE", "proy": "TELEVISOR", "snd": "SONIDOS", "of": "OFICIOS"}


# ════════════════════════════════════════════════════════════════ 1. MODO CINE
cine101 = {"on": False, "prev_dnd": 0.0, "busy": False}


def cine101_enter(app=None):
    msgs = []
    if cine101["on"]:
        return "Ya está en modo cine."
    cine101.update(on=True, prev_dnd=J.dnd["until"])
    J.dnd["until"] = max(J.dnd["until"], time.time() + 4 * 3600)    # hasta 4 horas: nadie interrumpe la película
    if J.snd101["stream"] is not None:
        J.snd101_stop(fade=1.5)
    if J.tv99_cfg().get("ip"):
        try:
            msgs.append(J.tv99_power_on())
            time.sleep(J.settings.get("cine_wait", 6))
            msgs.append(J._tv99_do("app", app or J.settings.get("cine_app", "netflix")))
        except Exception as e:                                     # noqa: BLE001
            msgs.append(J._tv99_err(e))
    else:
        msgs.append("No tengo conectada la tele; si quiere que la prenda, diga «conecta la tele».")
    return ("Listo, modo cine: no le interrumpo con avisos hasta que diga «se acabó la película». "
            + " ".join(m for m in msgs if m and m != "Listo."))


def cine101_exit():
    if not cine101["on"]:
        return "No estaba en modo cine."
    cine101["on"] = False
    J.dnd["until"] = cine101["prev_dnd"] if cine101["prev_dnd"] > time.time() else 0.0
    off = ""
    if J.settings.get("cine_apagar_tele", True) and J.tv99_cfg().get("ip"):
        try:
            off = J.tv99_power_off()
        except Exception as e:                                     # noqa: BLE001
            off = J._tv99_err(e)
    J.dnd_flush("Mientras veía la película")
    return "Listo, salí del modo cine. " + off


def _cine101_job(op, app):
    try:
        J.reply(J.cine101_enter(app) if op == "entrar" else J.cine101_exit(), _VL_O["cine"])
    finally:
        cine101["busy"] = False


# ════════════════════════════════════════════════════════════════ 2. PROYECTAR LA PANTALLA
def proy101_switch(mode):
    """Modo de la pantalla con la herramienta de Windows (como Win+P): clone, extend, external o internal."""
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "DisplaySwitch.exe")
    subprocess.Popen([exe, f"/{mode}"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def proy101_start():
    note = ""
    cfg = J.tv99_cfg()
    if cfg.get("ip"):
        try:
            info = J.tv99_info(cfg["ip"])
            if not info or not info["encendida"]:
                note = J.tv99_power_on() + " "
        except Exception:                                          # noqa: BLE001
            pass
    os.startfile("ms-settings-connectabledevices:devicediscovery")    # noqa: S606 (el panel «Transmitir» de Windows)
    name = f"«{cfg['nombre']}»" if cfg.get("nombre") else "su televisor"
    return (note + f"Le abrí «Transmitir»: toque {name} en la lista. La primera vez la tele puede preguntar si permite la "
            "conexión. Luego puede decirme «pon la pantalla extendida» o «deja de proyectar».")


# ════════════════════════════════════════════════════════════════ 3. SONIDOS
snd101 = {"stream": None, "buf": None, "pos": 0, "vol": 0.5, "kind": "", "until": 0.0, "gain": 0.0, "target": 1.0, "fade_s": 2.0}
_SND101_SR = 22050
_snd101_lock = threading.Lock()


def _snd101_callback(outdata, frames, time_info, status):
    import numpy as np
    s = snd101
    buf = s["buf"]
    if buf is None:
        outdata[:] = 0
        raise J._snd101_stop_exc()
    n = len(buf)
    idx = (s["pos"] + np.arange(frames)) % n
    s["pos"] = int((s["pos"] + frames) % n)
    if s["until"] and time.time() >= s["until"] and s["target"] > 0:     # se acabó el tiempo: se apaga suave
        s["target"], s["fade_s"] = 0.0, 6.0
    step = frames / (_SND101_SR * max(0.2, s["fade_s"]))
    g0 = s["gain"]
    g1 = min(s["target"], g0 + step) if s["target"] >= g0 else max(s["target"], g0 - step)
    s["gain"] = g1
    duck = 0.3 if J.state.get("mode") == "speaking" else 1.0           # cuando Jarvis habla, el sonido baja
    ramp = np.linspace(g0, g1, frames, dtype=np.float32) * (s["vol"] * duck)
    outdata[:, 0] = buf[idx] * ramp
    if s["target"] == 0 and g1 <= 0:
        raise J._snd101_stop_exc()


def _snd101_stop_exc():
    import sounddevice as sd
    return sd.CallbackStop


def _snd101_finished():
    with _snd101_lock:
        snd101.update(stream=None, buf=None, kind="", until=0.0)


def snd101_play(kind, minutes=0):
    import sounddevice as sd
    buf = VL.synth(kind, 60, _SND101_SR)
    J.snd101_stop(fade=0)
    with _snd101_lock:
        snd101.update(buf=buf, pos=0, kind=kind, gain=0.0, target=1.0, fade_s=2.0,
                      until=time.time() + minutes * 60 if minutes else 0.0)
        st = sd.OutputStream(samplerate=_SND101_SR, channels=1, dtype="float32", callback=_snd101_callback,
                             finished_callback=_snd101_finished, blocksize=2048)
        snd101["stream"] = st
        st.start()


def snd101_stop(fade=3.0):
    st = snd101["stream"]
    if st is None:
        return
    if fade:
        snd101.update(target=0.0, fade_s=fade)
        end = time.time() + fade + 1.5
        while snd101["stream"] is not None and time.time() < end:
            time.sleep(0.1)
    st = snd101["stream"]
    if st is not None:
        try:
            st.stop()
            st.close()
        except Exception:                                          # noqa: BLE001
            pass
    _snd101_finished()


def snd101_to_tv(kind):
    """Diez minutos del sonido (el bucle de un minuto, repetido) a la tele por DLNA."""
    import secrets

    import numpy as np
    loop = VL.synth(kind, 60, _SND101_SR)
    data = VL.wav_bytes(np.tile(loop, 10), _SND101_SR)
    folder = os.path.join(J.CONFIG_DIR, "tele99")
    os.makedirs(folder, exist_ok=True)
    fid = secrets.token_hex(5)
    path = os.path.join(folder, fid + ".wav")
    with open(path, "wb") as f:
        f.write(data)
    J.tv99["media"].append({"id": fid, "nombre": f"Sonido de {VL.SOUND_NAMES[kind]}.wav", "ruta": path, "mime": "audio/wav"})
    J.tv99_show(fid)


def _snd101_job(arg):
    kind, mins = arg["tipo"], arg["minutos"]
    name = VL.SOUND_NAMES[kind]
    try:
        if arg["tele"]:
            if not J.tv99_cfg().get("ip"):
                J.reply("Primero conecte la tele: diga «conecta la tele».", _VL_O["snd"])
                return
            J.snd101_to_tv(kind)
            J.reply(f"Puse {name} en la tele (dura diez minutos).", _VL_O["snd"])
            return
        J.snd101_play(kind, mins)
        J.reply(f"Listo, {name}" + (f" por {mins} minutos; se apaga solo, despacio." if mins else
                                    ". Diga «quita el sonido» para apagarlo o «baja el sonido»."), _VL_O["snd"])
    except Exception as e:                                         # noqa: BLE001
        J.reply(f"No pude poner el sonido: {e}.", _VL_O["snd"])


# ════════════════════════════════════════════════════════════════ 4. OFICIOS DE LA CASA
of101 = {"last_remind": ""}


def of101_load():
    d = J._pu_load("oficios101.json", None)
    return d if isinstance(d, dict) else {"oficios": [], "hechos": {}}


def of101_save(d):
    cut = (datetime.date.today() - datetime.timedelta(days=60)).toordinal()
    d["hechos"] = {k: v for k, v in d["hechos"].items() if v >= cut}     # guarda dos meses
    J._pu_save("oficios101.json", d)


def of101_do(op, arg, raw, today=None):
    """Hace la orden sobre los oficios. → mensaje (o '' si no era para los oficios)."""
    today = today or datetime.date.today()
    d = J.of101_load()
    chores = d["oficios"]
    if op == "agregar":
        name, people_txt, freq = arg
        people = VL.names_from(raw, people_txt)
        if len(people) < 1:
            return "¿Entre quiénes se reparte? Diga, por ejemplo, «agrega el oficio barrer para Sofía y Juan»."
        old = VL.find_chore(chores, name)
        if old and VL._plain(old["nombre"]) == VL._plain(name):
            chores.remove(old)
        chores.append({"nombre": name, "personas": people, "frecuencia": freq, "desfase": 0})
        J.of101_save(d)
        c = chores[-1]
        return (f"Listo: {name}, {'cada día' if freq == 'dia' else 'cada semana'}, por turnos entre {VL._join_es(people)}. "
                f"{'Hoy' if freq == 'dia' else 'Esta semana'} le toca a {VL.whose_turn(c, today)}.")
    if not chores:
        return "" if op == "hecho" else VL.of_summary([], {}, today)
    if op == "quitar":
        c = VL.find_chore(chores, arg)
        if not c:
            return f"No encontré el oficio «{arg}»."
        chores.remove(c)
        J.of101_save(d)
        return f"Listo, quité el oficio «{c['nombre']}»."
    if op == "asignar":
        person, what = arg
        c = VL.find_chore(chores, what)
        who = VL.find_person(c["personas"], person) if c else ""
        if not c or not who:
            return "No encontré ese oficio o esa persona en los turnos."
        VL.set_turn(c, who, today)
        J.of101_save(d)
        return f"Listo: {c['nombre']} le toca a {who} {'hoy' if c['frecuencia'] == 'dia' else 'esta semana'}, y de ahí siguen los turnos."
    if op == "quien":
        c = VL.find_chore(chores, arg)
        if not c:
            return f"No encontré el oficio «{arg}»."
        done = d["hechos"].get(VL.done_key(c, today))
        when = "hoy" if c["frecuencia"] == "dia" else "esta semana"
        nxt = VL.whose_turn(c, today + datetime.timedelta(days=1 if c["frecuencia"] == "dia" else 7))
        return f"{c['nombre'].capitalize()} {when} le toca a {VL.whose_turn(c, today)}{' (ya está hecho)' if done else ''}. Después sigue {nxt}."
    if op == "que":
        everyone = {p for c in chores for p in c["personas"]}
        who = VL.find_person(everyone, arg)
        if not who:
            return f"{arg.capitalize()} no está en los turnos."
        mine = [c for c in chores if VL.whose_turn(c, today) == who]
        if not mine:
            return f"Hoy a {who} no le toca ningún oficio."
        return f"A {who} le toca: " + VL._join_es([f"{c['nombre']}{' (hecho)' if d['hechos'].get(VL.done_key(c, today)) else ''}" for c in mine]) + "."
    if op == "lista":
        return VL.of_summary(chores, d["hechos"], today)
    if op == "hecho":
        person, what = arg
        c = VL.find_chore(chores, what)
        everyone = {p for x in chores for p in x["personas"]}
        if not c or (person and not VL.find_person(everyone, person)):
            return ""                                              # no era sobre los oficios
        d["hechos"][VL.done_key(c, today)] = today.toordinal()
        J.of101_save(d)
        who = VL.whose_turn(c, today)
        return f"Anotado: {c['nombre']} ya está hecho {'hoy' if c['frecuencia'] == 'dia' else 'esta semana'}. Gracias, {VL.find_person(everyone, person) or who}."
    return ""


def of101_tick(now=None):
    """Una vez al día, a la hora de Ajustes: los oficios que faltan."""
    now = now or datetime.datetime.now()
    hhmm = str(J.settings.get("oficios_hora", "18:00"))
    if not J.settings.get("oficios_recordar", True) or now.strftime("%H:%M") < hhmm or of101["last_remind"] == now.date().isoformat():
        return
    of101["last_remind"] = now.date().isoformat()
    d = J.of101_load()
    today = now.date()
    pend = [c for c in d["oficios"] if not d["hechos"].get(VL.done_key(c, today))
            and (c["frecuencia"] == "dia" or today.weekday() >= 4)]          # los de la semana: desde el viernes
    if pend:
        J.av126_notify("oficios", "Oficios que faltan: " + VL._join_es([f"{c['nombre']} ({VL.whose_turn(c, today)})" for c in pend]) + ".", _VL_O["of"])


@J.app.route("/oficios")
def vl101_of_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("oficios101.html")


@J.app.route("/oficios/datos", methods=["GET", "POST"])
def vl101_of_data():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    today = datetime.date.today()
    if request.method == "POST":
        q = request.get_json(silent=True) or {}
        op = q.get("op")
        if op == "agregar" and q.get("nombre") and q.get("personas"):
            freq = "dia" if q.get("frecuencia") == "dia" else "semana"
            people = [p.strip() for p in str(q["personas"]).replace(" y ", ",").split(",") if p.strip()][:12]
            J.of101_do("agregar", (str(q["nombre"])[:60], ", ".join(people), freq), ", ".join(people), today)
        elif op in ("hecho", "quitar") and q.get("nombre"):
            J.of101_do(op, ("", q["nombre"]) if op == "hecho" else q["nombre"], "", today)
        elif op == "deshecho" and q.get("nombre"):
            d = J.of101_load()
            c = VL.find_chore(d["oficios"], q["nombre"])
            if c:
                d["hechos"].pop(VL.done_key(c, today), None)
                J.of101_save(d)
    d = J.of101_load()
    week = [today + datetime.timedelta(days=i) for i in range(7)]
    rows = [{"nombre": c["nombre"], "frecuencia": c["frecuencia"], "personas": c["personas"], "hoy": VL.whose_turn(c, today),
             "hecho": bool(d["hechos"].get(VL.done_key(c, today))),
             "semana": [VL.whose_turn(c, w) for w in week]} for c in d["oficios"]]
    return {"oficios": rows, "dias": [["lun", "mar", "mié", "jue", "vie", "sáb", "dom"][w.weekday()] + f" {w.day}" for w in week],
            "resumen": VL.of_summary(d["oficios"], d["hechos"], today)}


# ════════════════════════════════════════════════════════════════ VOZ Y ARRANQUE
def velada101_voice(text, t):
    cmd = VL.cine_parse(t)
    if cmd:
        if cine101["busy"]:
            J.reply("Un momento, ya lo estoy haciendo.", _VL_O["cine"])
            return True
        cine101["busy"] = True
        J.start_job("Modo cine", lambda: J._cine101_job(*cmd), name="cine")
        return True
    cmd = VL.proy_parse(t)
    if cmd:
        if not J.IS_WIN:
            J.reply("Proyectar la pantalla funciona en Windows.", _VL_O["proy"])
            return True
        op, mode = cmd
        if op == "proyectar":
            J.start_job("Proyectar en la tele", lambda: J.reply(J.proy101_start(), _VL_O["proy"]), name="proyectar")
        elif op == "parar":
            J.proy101_switch("internal")
            J.reply("Listo, dejé la imagen solo en el computador.", _VL_O["proy"])
        else:
            J.proy101_switch(mode)
            J.reply({"clone": "Pantalla duplicada.", "extend": "Pantalla extendida: la tele es otra pantalla al lado.",
                     "external": "Ahora se ve solo en la tele.", "internal": "Ahora se ve solo en el computador."}[mode], _VL_O["proy"])
        return True
    cmd = VL.snd_parse(t)
    if cmd:
        op, arg = cmd
        playing = snd101["stream"] is not None
        if op == "parar":
            if not playing:
                return False                                        # «quita el sonido» sin sonido puesto: es el volumen del PC
            threading.Thread(target=J.snd101_stop, daemon=True).start()
            J.reply("Listo, lo apago despacio.", _VL_O["snd"])
            return True
        if op == "volumen":
            if not playing:
                return False
            snd101["vol"] = min(1.0, max(0.05, snd101["vol"] + 0.15 * arg))
            J.reply("Listo.", _VL_O["snd"])
            return True
        J.start_job("Sonido", lambda: J._snd101_job(arg), name="sonido")
        return True
    cmd = VL.of_parse(t)
    if cmd:
        op, arg = cmd
        if op in ("lista",):
            J.open_window("/oficios", "Oficios de la casa")
        msg = J.of101_do(op, arg, text)
        if not msg:
            return False
        J.reply(msg, _VL_O["of"])
        return True
    return False


vl101 = {"thread": None}


def _vl101_loop():
    while True:
        try:
            J.of101_tick()
        except Exception as e:                                     # noqa: BLE001
            J.log_terminal(f"Oficios: {e}", "SISTEMA")
        time.sleep(60)


def vl101_start():
    if vl101["thread"] is None:
        vl101["thread"] = threading.Thread(target=_vl101_loop, daemon=True, name="velada101")
        vl101["thread"].start()


__all__ = ["cine101", "cine101_enter", "cine101_exit", "proy101_switch", "proy101_start", "snd101", "snd101_play", "snd101_stop",
           "snd101_to_tv", "of101", "of101_load", "of101_save", "of101_do", "of101_tick", "vl101_of_page", "vl101_of_data",
           "velada101_voice", "vl101", "vl101_start", "_cine101_job", "_snd101_callback", "_snd101_stop_exc", "_snd101_finished",
           "_snd101_job"]
