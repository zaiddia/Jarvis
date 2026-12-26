"""12.131: «pon subtítulos en vivo»: lo que dices sale en grande en el proyector y, con un QR, en el celular de cada estudiante.

Se transcribe en tu PC: la voz no sale a internet. El texto vive en la memoria y se borra dos horas después de terminar, a menos que lo
guardes. «Haz un quiz de esta clase» y «resume la clase» sí usan la IA que tengas, con ese texto.
La lógica está en clasevoz.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import queue
import secrets
import threading
import time

import clasevoz as CV
import dictado as DI
from nucleo import J
from nucleo.salonplus import _qr_png

sv131 = {"on": False, "lineas": [], "parcial": "", "v": 0, "code": "", "t0": 0.0, "fin": 0.0, "oido": 0.0, "modelo": None, "q": None, "hacer": None}
_sv_lock131 = threading.RLock()
MAX_SV131, SILENCIO_SV131, GUARDA_SV131 = 3 * 3600, 25 * 60, 2 * 3600


def sv131_texto():
    with _sv_lock131:
        return " ".join(x["t"] for x in sv131["lineas"])


def _sv_pon131(txt, n=None):
    """Una línea nueva, o mejor escrita (n). → su número"""
    with _sv_lock131:
        sv131["v"] += 1
        if n is not None:
            x = next((x for x in sv131["lineas"] if x["n"] == n), None)
            if x:
                x.update(t=txt, v=sv131["v"])
            return n
        n = sv131["lineas"][-1]["n"] + 1 if sv131["lineas"] else 1
        sv131["lineas"].append({"n": n, "t": txt, "v": sv131["v"]})
        sv131["parcial"] = ""
        return n


def sv131_datos(desde=0):
    """Lo que cambió desde la versión «desde» (las páginas preguntan cada segundo)."""
    with _sv_lock131:
        ls = [{"n": x["n"], "t": x["t"]} for x in sv131["lineas"] if x["v"] > desde]
        return {"on": sv131["on"], "clase": int(sv131["t0"] * 1000), "v": sv131["v"], "lineas": ls if desde else ls[-60:], "parcial": sv131["parcial"], "qr": bool(sv131["code"] and J.settings["mobile_enabled"])}


def sv131_feed(data):
    """Lo llama la escucha con cada trozo del micrófono. Nunca la frena: otro hilo transcribe."""
    if not sv131["on"] or (J.tts_playing.is_set() and not J.tts_prompt.is_set()):
        return                                          # lo que dice Jarvis no es la clase
    try:
        sv131["q"].put_nowait(data)
    except queue.Full:
        pass


def _sv_rec131():
    """Un reconocedor aparte, con el mismo modelo que ya está cargado."""
    if sv131["hacer"]:
        return sv131["hacer"]()
    if sv131["modelo"] is None:
        p = J.get_resource_path("model_es")
        if J.Model is None or not os.path.isdir(p):
            raise RuntimeError("falta el modelo de voz de Vosk")
        sv131["modelo"] = J.Model(p)
    return J.KaldiRecognizer(sv131["modelo"], 16000)


def _sv_fino131(cola):
    """Si tienes Parakeet, vuelve a escribir cada frase mejor, unos segundos después. También en tu PC."""
    while True:
        it = cola.get()
        if it is None:
            return
        n, raw = it
        try:
            s = J._parakeet_transcribe(raw)
        except Exception:                               # noqa: BLE001
            s = None
        if s and s.strip():
            _sv_pon131(CV.frase(DI.aplicar(s, J.dk129_dic())), n)


def _sv_work131(q, rec):
    fino = queue.Queue() if J.parakeet_ready() else None
    if fino is not None:
        threading.Thread(target=_sv_fino131, args=(fino,), daemon=True, name="subtitulos-fino").start()
    raw = bytearray()

    def final(txt):
        txt = (txt or "").strip()
        if txt and J._match_wake(txt) is None:          # «Jarvis, siguiente diapositiva» no es parte de la clase
            n = _sv_pon131(CV.frase(DI.aplicar(txt, J.dk129_dic())))
            sv131["oido"] = time.time()
            if fino is not None and len(raw) > 16000:
                fino.put((n, bytes(raw)))
        else:
            sv131["parcial"] = ""
        raw.clear()
    while True:
        try:
            data = q.get(timeout=1.0)
        except queue.Empty:
            data = b""
        if data is None:
            break
        now = time.time()
        if sv131["on"] and sv131["q"] is q and (now - sv131["t0"] > MAX_SV131 or now - sv131["oido"] > SILENCIO_SV131):
            J.notify("Quité los subtítulos porque " + ("llevaban tres horas." if now - sv131["t0"] > MAX_SV131 else "hace rato no hablas."), "SUBTÍTULOS")
            sv131_stop()
            continue
        if not data:
            continue
        raw += data
        if len(raw) > 16000 * 2 * 30:
            del raw[:len(raw) - 16000 * 2 * 30]
        if rec.AcceptWaveform(data):
            final(json.loads(rec.Result()).get("text"))
        else:
            p = json.loads(rec.PartialResult()).get("partial", "").strip()
            if p and J._match_wake(p) is not None:
                p = ""                                  # una orden a Jarvis no se proyecta
            if p != sv131["parcial"]:
                sv131["parcial"] = p
    final(json.loads(rec.FinalResult()).get("text"))
    if fino is not None:
        fino.put(None)


def sv131_start():
    """→ "" o por qué no se pudo."""
    if sv131["on"]:
        return ""
    if not J.settings["mic_enabled"]:
        return "el micrófono está apagado"
    try:
        rec = _sv_rec131()
    except Exception as e:                              # noqa: BLE001
        return str(e)
    now = time.time()
    with _sv_lock131:
        sv131.update(on=True, lineas=[], parcial="", v=sv131["v"] + 1, code=secrets.token_hex(3), t0=now, oido=now, fin=0.0, q=queue.Queue(maxsize=240))
    threading.Thread(target=_sv_work131, args=(sv131["q"], rec), daemon=True, name="subtitulos").start()
    J._emit_jobs()
    return ""


def sv131_stop():
    if not sv131["on"]:
        return False
    sv131.update(on=False, fin=time.time(), code="")
    sv131["q"].put(None)
    J._emit_jobs()
    tm = threading.Timer(GUARDA_SV131, _sv_vence131, args=(sv131["fin"],))
    tm.daemon = True
    tm.start()
    return True


def _sv_vence131(fin):
    if sv131["fin"] == fin and not sv131["on"]:
        sv131_borra()


def sv131_borra():
    with _sv_lock131:
        sv131.update(lineas=[], parcial="", v=sv131["v"] + 1)


def sv131_jobs():
    return [{"t": "Subtítulos en vivo", "s": int(time.time() - sv131["t0"]), "parar": "Quitar", "ev": "subtitulos_parar", "paso": "Se transcribe en este PC"}] if sv131["on"] else []


@J.socketio.on("subtitulos_parar")
def handle_subtitulos_parar(data=None):
    return {"ok": sv131_stop()}


# ============================================================================ PÁGINAS
def _sv_d131():
    from flask import request
    try:
        return sv131_datos(max(0, int(request.args.get("v") or 0)))
    except ValueError:
        return sv131_datos(0)


@J.app.route("/subtitulos")
def subtitulos131_page():
    from flask import render_template
    return render_template("subtitulos131.html", look=J.settings.get("look", "clasico"), datos="/subtitulos/datos", movil=False)


@J.app.route("/subtitulos/datos")
def subtitulos131_data():
    return _sv_d131()


@J.app.route("/subtitulos-qr.png")
def subtitulos131_qr():
    from flask import abort
    if not sv131["code"] or not J.settings["mobile_enabled"]:
        abort(404)
    return _qr_png(f"http://{J.lan_ip()}:{J.settings['mobile_port']}/s/{sv131['code']}")


@J.mobile_app.route("/s/<code>", methods=["GET"])
def subtitulos131_movil(code):
    from flask import abort, render_template
    if not sv131["code"] or not secrets.compare_digest(code, sv131["code"]):
        abort(404)
    return render_template("subtitulos131.html", datos=f"/s/{sv131['code']}/datos", movil=True)


@J.mobile_app.route("/s/<code>/datos", methods=["GET"])
def subtitulos131_movil_data(code):
    if not sv131["code"] or not secrets.compare_digest(code, sv131["code"]):
        return {"on": False, "clase": 0, "v": 0, "lineas": [], "parcial": ""}
    return _sv_d131()


# ============================================================================ CON EL TEXTO DE LA CLASE
def sv131_clase():
    """→ (texto, de dónde): lo de los subtítulos o, si no hay, la última grabación transcrita."""
    s = sv131_texto()
    if len(s.split()) >= 60:
        return s, "lo que explicaste"
    g = str(J.tr_last.get("text") or "")
    if len(g.split()) >= 60 and J.tr_last.get("kind") in ("acta", "transcribir"):
        return g, "la última grabación"
    return "", s


def clasevoz131_voice(text, t):
    o = CV.orden(t)
    if not o:
        return False
    if getattr(J._tl, "via", None) in ("enlace", "mcp"):
        return False
    if o[0] == "pon":
        if sv131["on"]:
            J.open_window("/subtitulos", "Subtítulos")
            J.reply("Ya están puestos. Te abro la ventana otra vez.", "SUBTÍTULOS")
            return True
        why = sv131_start()
        if why:
            J.reply(f"No pude poner los subtítulos: {why}.", "SUBTÍTULOS")
            return True
        J.open_window("/subtitulos", "Subtítulos")
        J.reply("Subtítulos puestos. Pasa la ventana al proyector. " + ("Con el QR los ven en el celular, en la misma wifi. " if J.settings["mobile_enabled"] else "") + "Para terminar di «quita los subtítulos».", "SUBTÍTULOS")
        return True
    if o[0] == "quita":
        if not sv131["on"]:
            return False                                # puede ser los subtítulos de un video
        sv131_stop()
        n = len(sv131_texto().split())
        J.reply("Quité los subtítulos." + (" El texto se borra en dos horas. Antes puedes decir «haz un quiz de esta clase», «resume la clase» o «guarda el texto de la clase»." if n >= 60 else ""), "SUBTÍTULOS")
        return True
    if o[0] == "borra":
        sv131_borra()
        J.reply("Borré el texto de la clase.", "SUBTÍTULOS")
        return True
    txt, de = sv131_clase()
    if not txt:
        J.reply("Todavía no tengo " + ("suficiente texto de la clase: apenas " + str(len(de.split())) + " palabras." if de else "el texto de la clase. Di «pon subtítulos en vivo» al empezar, o graba la clase con el celular."), "CLASE")
        return True
    if o[0] == "guarda":
        dst = J._save_text(time.strftime("Clase %Y-%m-%d %H.%M"), "texto", "Lo que se explicó en clase", [("", "Transcrito en este PC. Puede tener palabras mal oídas."), ("", txt.replace(". ", ".\n"))])
        J.generated_files.add(dst)
        J.reply(f"Quedó en Transcripciones: {os.path.basename(dst)}.", "CLASE")
        return True
    corto = CV.recorte(txt, 9000 if J._is_local_ai(J._ai_cfg()) else 30000)
    if o[0] == "quiz":
        J.log_terminal(f"Uso {de}: {len(txt.split())} palabras.", "CLASE")
        J.generate_material(f"{o[1]} de {o[2]} preguntas SOLO sobre lo que el docente explicó en esta clase. Es una transcripción automática: si una palabra no tiene sentido, entiéndela por el contexto, "
                            f"y no preguntes nada que no se haya explicado:\n{corto}", o[1], o[2], topic="lo explicado en clase")
        return True
    J.reply("Leo lo que explicaste…", "CLASE")

    def work():
        r = J.ai_chat([{"role": "user", "content": "Esta es la transcripción automática de una clase (puede tener palabras mal oídas):\n\n" + corto + "\n\nResúmela para los estudiantes que faltaron, en español claro y sin asteriscos: "
                                                   "el tema, las ideas clave en 4 a 7 frases, los ejemplos que se usaron y las tareas que se dejaron, si las hubo. No agregues nada que no se haya dicho."}], max_tokens=900)
        J.notify(r.strip(), "CLASE")
    J.start_job("Resumiendo la clase", work, "clase")
    return True


__all__ = ["sv131", "sv131_texto", "sv131_datos", "sv131_feed", "sv131_start", "sv131_stop", "sv131_borra", "sv131_jobs", "handle_subtitulos_parar", "subtitulos131_page", "subtitulos131_data", "subtitulos131_qr",
           "subtitulos131_movil", "subtitulos131_movil_data", "sv131_clase", "clasevoz131_voice"]
