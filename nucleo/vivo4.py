"""La voz en vivo de Gemini: 12.126 usa Gemini Live 1; cuando se acaba su cuota gratis (unas 20 al día), Gemini 4 Live; y la 3.8 de último respaldo.

  · Ajustes › Micrófono › «Versión de Gemini Live», o por voz: «usa la voz en vivo nueva» / «vuelve a la voz en vivo estable».
  · «Nueva» = Live 1 y luego la 4. La que no conecta o se queda sin cuota descansa; las demás siguen.
  · Comparar: grabas 10 órdenes una vez y el MISMO audio va a las dos versiones. Las órdenes no se ejecutan: la respuesta
    de Jarvis es simulada. Las grabaciones viven en la memoria y se borran al terminar.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import array
import datetime
import re
import threading
import time

import envivo
from nucleo import J

V4_MODEL = "gemini-4-live"
V4_THINK = "HIGH"             # sin pensar falla más al usar herramientas
V4_PAUSE = 900
V1_MODEL = "gemini-live-1"
V1_THINK = "LOW"              # el mínimo que recomienda Google para ejecutar órdenes sin perder rapidez
NUEVAS126 = (V1_MODEL, V4_MODEL)
v4 = {"pausas": {}, "cuotas": {}}


def _pausar126(model, cuota=False):
    """Sin conexión: 15 minutos. Sin cuota: 15 minutos y, si vuelve a pasar el mismo día, hasta que Google la renueva (medianoche del Pacífico)."""
    now = time.time()
    hasta = now + V4_PAUSE
    if cuota:
        t = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-8)))
        dia = t.date().isoformat()
        if v4["cuotas"].get(model) == dia:
            hasta = (datetime.datetime.combine(t.date() + datetime.timedelta(days=1), datetime.time(0, 5), t.tzinfo)).timestamp()
        v4["cuotas"][model] = dia
    v4["pausas"][model] = hasta


def live_nuevas():
    """Las versiones nuevas que toca intentar ahora, en orden."""
    if J.settings.get("live_version") != "nueva":
        return []
    return [m for m in NUEVAS126 if time.time() >= v4["pausas"].get(m, 0)]


def live_pensar(model):
    return {V1_MODEL: V1_THINK, V4_MODEL: V4_THINK}.get(model)

# (lo que lees, lo que debe entender en la orden o en la respuesta, respuesta simulada de Jarvis; "" = no es una orden)
V4_PHRASES = [
    ("¿Qué tengo en la agenda para mañana?", r"agenda|manana", "Mañana tienes una reunión a las 9 de la mañana."),
    ("Recuérdame llamar a la coordinadora a las cuatro", r"coordinadora", "Listo, te lo recuerdo a las 4 de la tarde."),
    ("Gasté veinticinco mil pesos en almuerzo", r"25|veinticinco", "Anotado: 25.000 pesos en almuerzo."),
    ("Pon un temporizador de diez minutos", r"\b10\b|diez", "Temporizador de 10 minutos en marcha."),
    ("¿A cómo está el dólar hoy?", r"dolar", "El dólar está a 4.000 pesos."),
    ("Sube un poco el volumen", r"volumen", "Volumen al 60 por ciento."),
    ("Agrega leche y huevos a la lista del mercado", r"leche.*huevo|huevo.*leche", "Agregué leche y huevos."),
    ("¿Va a llover esta tarde?", r"llov|lluvia|clima|tarde", "Hay 40 por ciento de probabilidad de lluvia."),
    ("¿Qué es un número primo?", r"primo|divi", ""),
    ("Dime un dato curioso sobre los volcanes", r"volcan|lava|magma", ""),
]


# ============================================================================ QUÉ VERSIÓN SE USA
def v4_on():
    """¿Toca intentar la nueva? (elegida y sin una falla hace poco)."""
    return bool(live_nuevas())


def v4_after_open(model):
    """Conectó con otro modelo aunque querías la nueva: no perder tiempo reintentándola en cada conversación."""
    antes = live_nuevas()
    fallaron = antes[:antes.index(model)] if model in antes else antes
    for m in fallaron:
        _pausar126(m)
    if fallaron:
        J.log_terminal(f"{J.modelo_bonito(fallaron[0])} no está disponible ahora: uso {J.modelo_bonito(model)} y la vuelvo a probar en 15 minutos.", "AVISO")


def v4_after_close(model, reason):
    if model in NUEVAS126 and envivo._classify_close(None, reason) == "quota":
        _pausar126(model, cuota=True)
        sigue = (live_nuevas() or ["gemini-3.8-live"])[0]
        J.log_terminal(f"Se acabó por ahora la cuota gratis de {J.modelo_bonito(model)}: la próxima conversación va con {J.modelo_bonito(sigue)}.", "AVISO")


def v4_use(version):
    J.settings["live_version"] = "nueva" if version == "nueva" else "estable"
    v4.update(pausas={}, cuotas={})
    try:
        J.save_settings_file()
    except OSError:
        pass
    J.socketio.emit("settings_updated", J.public_settings())
    return ("Listo: la próxima conversación en vivo va con Gemini Live 1. Si se acaba su cuota gratis, sigo con Gemini 4 y luego con la estable."
            if version == "nueva" else "Listo: vuelvo a la voz en vivo estable.")


_V4_VOICE = re.compile(r"\b(?:usa|activa|pon|prueba|cambia a|vuelve a|regresa a)\s+(?:a\s+)?(?:la\s+)?(?:voz|conversacion)\s+en\s+vivo\s+"
                       r"(nueva|estable|anterior|de siempre)\b")


def vivo4_voice(text, t):
    m = _V4_VOICE.search(t)
    if not m:
        return False
    J.reply(v4_use("nueva" if m.group(1) == "nueva" else "estable"), "EN VIVO")
    return True


# ============================================================================ GRABAR LAS 10 FRASES (desde el micrófono de Jarvis)
cmp4 = {"on": False, "fase": "", "i": 0, "msg": "", "resultados": None, "rec": False, "work": False}
_clips = []
_buf = {"data": bytearray(), "pre": b"", "loud": False, "quiet": 0.0, "t0": 0.0}
_v4_lock = threading.Lock()


def v4_state():
    fr = V4_PHRASES[cmp4["i"]][0] if cmp4["fase"] == "grabando" and cmp4["i"] < len(V4_PHRASES) else ""
    return {"on": cmp4["on"], "fase": cmp4["fase"], "i": cmp4["i"], "total": len(V4_PHRASES), "frase": fr, "msg": cmp4["msg"],
            "resultados": cmp4["resultados"], "version": J.settings.get("live_version", "estable")}


def _v4_emit():
    J.socketio.emit("live4_compare", v4_state())


def _buf_reset():
    _buf.update(data=bytearray(), pre=b"", loud=False, quiet=0.0, t0=time.time())


def v4_recording():
    return cmp4["rec"]


def v4_rec_feed(data, peak, level=0.02):
    """Cada trozo del micrófono mientras se graban las frases: empieza cuando hablas y corta tras 1 segundo de silencio."""
    secs = len(data) / 2 / envivo.IN_RATE
    if peak >= level:
        if not _buf["loud"]:
            _buf["loud"] = True
            _buf["data"] += _buf["pre"]                # el comienzo de la primera palabra
        _buf["quiet"] = 0.0
    elif _buf["loud"]:
        _buf["quiet"] += secs
    if not _buf["loud"]:
        _buf["pre"] = data
        if time.time() - _buf["t0"] > 45:
            v4_cancel("No te oí. Revisa el micrófono y vuelve a empezar.")
        return
    _buf["data"] += data
    total = len(_buf["data"]) / 2 / envivo.IN_RATE
    if _buf["quiet"] < 1.0 and total < 12:
        return
    if total - _buf["quiet"] < 0.7:                    # un golpe o una tos: no cuenta
        _buf_reset()
        return
    _clips.append(bytes(_buf["data"]))
    cmp4["i"] += 1
    _buf_reset()
    if cmp4["i"] >= len(V4_PHRASES):
        cmp4.update(rec=False, fase="comparando", msg="Enviando tus frases a las dos versiones…")
        J.start_job("Comparando la voz en vivo", _v4_work, "voz-en-vivo-4")
    _v4_emit()


def v4_cancel(msg="Comparación cancelada."):
    cmp4.update(on=False, rec=False, fase="", msg=msg)
    _clips.clear()
    _v4_emit()


def v4_start():
    if not J._live_key("gemini"):
        return "Falta la clave de Gemini (Ajustes › Inteligencia artificial)."
    if not J._ws_installed():
        return "Falta un componente (websockets). Ejecuta instalar.bat o actualiza Jarvis."
    if J.live["active"] or J.live["connecting"]:
        return "Hay una conversación en vivo abierta: espera a que termine."
    if not J.settings["mic_enabled"] or J.state.get("mic") != "on":
        return "El micrófono no está activo."
    with _v4_lock:
        if cmp4["on"] or cmp4["work"]:                  # «work»: la que cancelaste todavía está cerrando
            return "La comparación ya está en marcha."
        cmp4.update(on=True, rec=True, fase="grabando", i=0, msg="", resultados=None)
    _clips.clear()
    _buf_reset()
    _v4_emit()
    return ""


# ============================================================================ MEDIR
def v4_trim(pcm, level=0.02, tail=0.2):
    """Quita el silencio del final: el reloj corre desde que terminaste de hablar."""
    s = array.array("h", pcm)
    step = envivo.IN_RATE // 20
    end = len(s)
    while end > step and max((abs(x) for x in s[end - step:end]), default=0) / 32768 < level:
        end -= step
    return s[:min(len(s), end + int(tail * envivo.IN_RATE))].tobytes()


def v4_judge(phrase, r):
    """¿Acertó? → (True|False, motivo). r: {"ordenes": [...], "texto", "audio", "error"}."""
    _, want, sim = phrase
    said = J.normalize(r.get("texto", ""))
    if r.get("error"):
        return False, r["error"]
    if "ejecutar_orden" in r.get("texto", "").lower() or "ejecutar orden" in said:
        return False, "dijo la orden en voz alta en vez de ejecutarla"
    if sim:
        if not r["ordenes"]:
            return False, "no ejecutó la orden"
        if not re.search(want, J.normalize(" ".join(r["ordenes"]))):
            return False, "entendió otra cosa: " + r["ordenes"][0][:60]
    elif not re.search(want, said):
        return False, "no respondió la pregunta" if r["audio"] else "se quedó en silencio"
    if not r["audio"]:
        return False, "no respondió con voz"
    return True, ""


def v4_ask(model, phrase, pcm, key, url=None, connect=None, limit=25.0, pace=0.1):
    """Una frase a una versión, en una sesión nueva y en tiempo real. → medidas."""
    st = {"ordenes": [], "texto": "", "audio": 0, "t": [], "after": False, "tool": False, "busy": False}
    done = threading.Event()
    end = {"t": 0.0, "why": ""}

    def on_audio(_pcm):
        st["audio"] += 1
        st["after"] = True
        st["t"].append(time.time())

    def on_tools(calls):
        out = []
        for c in calls:
            if c.get("name") == "ejecutar_orden":
                st["ordenes"].append(str((c.get("args") or {}).get("orden", "")))
            out.append({"id": c.get("id"), "name": c.get("name"),
                        "response": {"result": phrase[2] or "Eso no es una orden del computador: respóndela tú."}})
        st["tool"], st["after"] = True, False          # falta que lo cuente con voz
        return out

    def on_turn():
        if st["after"] and not st["busy"]:
            done.set()

    def on_closed(why):
        end["why"] = str(why)
        done.set()
    sess = envivo.LiveSession(key, connect=connect, url=url or J.LIVE_URL, on_audio=on_audio, on_tool_calls=on_tools,
                              on_output_text=lambda s: st.__setitem__("texto", st["texto"] + s), on_turn_complete=on_turn,
                              on_status=lambda s: st.__setitem__("busy", s == "IN_PROGRESS"), on_closed=on_closed)
    system = J.settings["system_prompt"] + J.VOICE_RULE + J.LIVE_RULE
    setup = envivo.build_setup(model, J.settings["gemini_tts_voice"], system, [{"functionDeclarations": J.LIVE_FUNCS}], "nested",
                               thinking=live_pensar(model))
    sess.start([(model, "nested", setup)])
    try:
        size = int(envivo.IN_RATE * 0.1) * 2
        for i in range(0, len(pcm), size):
            sess.send_audio(pcm[i:i + size])
            time.sleep(pace)
        t0 = end["t"] = time.time()
        while not done.is_set() and time.time() - t0 < limit:
            sess.send_audio(b"\x00" * size)            # el micrófono sigue abierto, como en la vida real
            done.wait(max(pace, 0.02))
    finally:
        closed_by_server = sess.closed.is_set()
        sess.close("prueba")
    times = [t for t in st["t"] if t >= t0]
    marks = [t0] + times + ([] if st["after"] else [time.time()])
    r = {"ordenes": st["ordenes"], "texto": st["texto"].strip(), "audio": bool(st["audio"]),
         "s": round(times[0] - t0, 2) if times else None,
         "silencio": round(max((b - a for a, b in zip(marks, marks[1:])), default=0.0), 1), "error": ""}
    if closed_by_server and not st["audio"]:
        kind = envivo._classify_close(None, end["why"])
        r["error"] = "sin cuota" if kind == "quota" else f"se cortó ({end['why'][:60]})"
    r["ok"], r["motivo"] = v4_judge(phrase, r)
    return r


def v4_summary(rows):
    ok = [r for r in rows if r["ok"]]
    ts = sorted(r["s"] for r in rows if r["s"] is not None)
    return {"aciertos": len(ok), "total": len(rows), "s": ts[len(ts) // 2] if ts else None,
            "silencio": max((r["silencio"] for r in rows), default=0)}


def v4_verdict(old, new):
    """La nueva solo se recomienda si acierta igual o más y no deja silencios más largos (más de 2 segundos)."""
    f = lambda x: "sin dato" if x is None else f"{x:.1f} s".replace(".", ",")      # noqa: E731
    txt = (f"Estable (3.8): {old['aciertos']} de {old['total']}, responde en {f(old['s'])}. "
           f"Nueva (4): {new['aciertos']} de {new['total']}, responde en {f(new['s'])}. ")
    good = new["aciertos"] >= old["aciertos"] and new["aciertos"] > 0 and new["silencio"] <= old["silencio"] + 2
    if good:
        return True, txt + "La nueva acertó igual o más: vale la pena usarla."
    why = "acertó menos" if new["aciertos"] < old["aciertos"] else "deja silencios más largos" if new["aciertos"] else "no acertó ninguna"
    return False, txt + f"Por ahora conviene la estable: la nueva {why}."


def v4_compare(clips, key, **kw):
    old_model = "gemini-3.8-live"
    rows = {"estable": [], "nueva": []}
    for i, (ph, clip) in enumerate(zip(V4_PHRASES, clips)):
        pcm = v4_trim(clip)
        pair = [("estable", old_model), ("nueva", V4_MODEL)]
        for name, model in (pair if i % 2 == 0 else pair[::-1]):       # se turnan: ninguna va siempre primero
            if not cmp4["on"]:
                return None
            cmp4.update(i=i, msg=f"Frase {i + 1} de {len(clips)} con la {name}…")
            _v4_emit()
            try:
                r = v4_ask(model, ph, pcm, key, **kw)
            except envivo.LiveError as e:
                if e.kind in ("key", "quota", "net", "model"):
                    raise envivo.LiveError(f"la versión {name} no se pudo probar ({e})", e.kind)
                r = {"ordenes": [], "texto": "", "audio": False, "s": None, "silencio": 0.0, "error": str(e), "ok": False, "motivo": str(e)}
            rows[name].append(dict(r, frase=ph[0]))
    old, new = v4_summary(rows["estable"]), v4_summary(rows["nueva"])
    good, txt = v4_verdict(old, new)
    return {"estable": old, "nueva": new, "recomienda": good, "texto": txt,
            "filas": [{"frase": a["frase"], "estable": [a["ok"], a["s"], a["motivo"]], "nueva": [b["ok"], b["s"], b["motivo"]]}
                      for a, b in zip(rows["estable"], rows["nueva"])]}


def _v4_work():
    cmp4["work"] = True
    try:
        res = v4_compare(list(_clips), J._live_key("gemini"))
        if res is None:
            return
        cmp4.update(resultados=res, msg=res["texto"])
    except Exception as e:                              # noqa: BLE001
        extra = " Es el límite gratis: prueba más tarde." if getattr(e, "kind", "") == "quota" else ""
        cmp4["msg"] = f"No pude terminar la comparación: {str(e)[:200]}.{extra}"
        J.log_terminal(cmp4["msg"], "AVISO")
    finally:
        _clips.clear()                                  # tu voz no se guarda
        cmp4.update(on=False, rec=False, fase="", work=False)
        _v4_emit()


@J.socketio.on("live4_compare")
def handle_live4(data=None):
    act = str((data or {}).get("action") or "")
    if act == "empezar":
        err = v4_start()
        return dict(v4_state(), ok=not err, msg=err)
    if act == "cancelar" and cmp4["on"]:
        v4_cancel()
    if act == "usar":
        return dict(v4_state(), ok=True, msg=v4_use(str((data or {}).get("version") or "")))
    return dict(v4_state(), ok=True)


__all__ = ["V1_MODEL", "V1_THINK", "NUEVAS126", "live_nuevas", "live_pensar", "V4_MODEL", "V4_THINK", "V4_PHRASES", "v4", "v4_on", "v4_after_open", "v4_after_close", "v4_use", "vivo4_voice", "cmp4", "v4_state",
           "v4_recording", "v4_rec_feed", "v4_cancel", "v4_start", "v4_trim", "v4_judge", "v4_ask", "v4_summary", "v4_verdict", "v4_compare",
           "handle_live4"]
