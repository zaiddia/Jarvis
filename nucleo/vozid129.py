"""12.129: «solo hazme caso a mí»: Jarvis aprende tu voz y no obedece otras (un estudiante, el televisor).

Todo pasa en tu PC: guarda cifrados unos números que describen tu voz, no la grabación. Escribir siempre funciona, y cualquiera puede
callarlo. No es una cerradura: una grabación tuya podría engañarlo. La red está en vozid.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import threading
import time

import numpy as np

import datos
import vozid as V
from nucleo import J

vz129 = {"path": None, "d": None, "aprende": None, "buf": bytearray(), "si": 0.0, "lock": threading.Lock(), "rechazos": [], "ultimo": 0.0}
FRASES129 = ("Buenos días a todos, hoy vamos a empezar la clase con un repaso de lo que vimos la semana pasada.",
             "Jarvis, abre la presentación, sube un poco el volumen y dime qué tengo pendiente para mañana.",
             "Por favor saquen el cuaderno, escriban la fecha y copien el ejercicio que está en el tablero.",
             "La reunión con los padres de familia quedó para el viernes a las siete de la mañana en el salón de actos.",
             "Cuando terminen el taller me lo entregan, y si tienen preguntas levantan la mano y las resolvemos juntos.")
_VZ_LEARN = re.compile(r"^(?:jarvis )?(?:aprende(?:te)?|registra|memoriza|graba) (?:a reconocer )?mi voz$")
_VZ_ON = re.compile(r"^(?:jarvis )?(?:solo|unicamente) (?:hazme caso a mi|obedece(?:me)? (?:a mi|mi voz)|mi voz|escucha(?:me)? (?:a mi|mi voz))$|^(?:jarvis )?(?:activa|pon) solo mi voz$|^(?:jarvis )?no (?:le )?(?:hagas caso|obedezcas) a nadie mas$")
_VZ_OFF = re.compile(r"^(?:jarvis )?(?:(?:hazle caso|obedece|escucha) a todos|quita solo mi voz|desactiva solo mi voz|apaga solo mi voz)$")
_VZ_DEL = re.compile(r"^(?:jarvis )?(?:borra|olvida|elimina) mi voz$")
_VZ_ASK = re.compile(r"^(?:jarvis )?(?:(?:me )?reconoces mi voz|sabes quien (?:te )?habla|conoces mi voz)$")


def vz129_load():
    if vz129["d"] is None:
        vz129["path"] = os.path.join(J.CONFIG_DIR, "mi_voz.json")
        try:
            d = datos.read_json(vz129["path"])
        except Exception:                               # noqa: BLE001
            d = None
        vz129["d"] = d if isinstance(d, dict) and d.get("limpia") else {}
    return vz129["d"]


def _vz_red129():
    V.cargar(J.get_resource_path(os.path.join("recursos", "vozid.npz")))


def _vz_perfiles129():
    d = vz129_load()
    return {k: V.perfil(np.array(d[k], np.float32)) for k in ("limpia", "bulla", "eco", "reciente") if d.get(k)}


def vz129_sumar(pcm):
    """12.130: una frase que sí era tuya: así se acostumbra a tu micrófono, a tu salón y a tu voz de hoy."""
    e, seg = V.huella((pcm or b"")[-V.SR * 2 * 6:])
    if e is None or seg < 1.0:
        return False
    d = vz129_load()
    d["reciente"] = (d.get("reciente") or [])[-11:] + [[round(float(x), 5) for x in e]]
    datos.write_json(vz129["path"], d)
    return True


def vz129_check(pcm):
    """→ True (eres tú) · False (es otra persona) · None (muy poca voz para saber)."""
    ps = _vz_perfiles129()
    if not ps or not pcm:
        return None
    _vz_red129()
    s, seg = V.quien(pcm[-V.SR * 2 * 6:], ps)
    if seg < V.MIN_SEG:
        return None
    vz129["ultimo"] = round(s, 3)
    if s >= V.UMBRAL:
        vz129["si"] = time.time()
        if s >= V.UMBRAL + 0.06 and seg >= 2 and time.time() - vz129.get("sumada", 0) > 600:
            vz129["sumada"] = time.time()
            vz129_sumar(pcm)
        return True
    return False


def vz129_on():
    return bool(J.settings.get("voice_only") and vz129_load())


def vz129_block(raw, text):
    """Lo llama la escucha con una frase dirigida a Jarvis. True: no hacerle caso."""
    if not vz129_on():
        return False
    corto = J.normalize(J._match_wake(text) or text)
    if corto in J._STOP_ALONE or J.is_stop_command(corto) or corto in ("parada de emergencia", "para todo"):
        return False                                    # callarlo o frenarlo puede cualquiera
    try:
        r = vz129_check(raw)
    except Exception as e:                              # noqa: BLE001  (si la red falla, Jarvis no se queda sordo)
        J.note_error("VOZ", e)
        return False
    if r or (r is None and (J._match_wake(text) == "" or time.time() - vz129["si"] < 20)):
        return False                                    # «Jarvis» a secas es muy corto para saber: se comprueba con la orden
    J.log_terminal(f"No le hice caso a «{text}»: " + ("no es tu voz." if r is False else "fue muy corto para saber si eras tú. Dilo un poco más largo."), "VOZ")
    if r is False:                                      # 12.130: nunca en silencio: se ve en el HUD y se corrige con un clic
        now = time.time()
        vz129["rechazos"] = [x for x in vz129["rechazos"] if now - x[0] < 900][-4:] + [(now, text, bytes(raw or b"")[-V.SR * 2 * 6:])]
    J.socketio.emit("otra_voz", {"text": text[:80], "corto": r is None})
    return True


@J.socketio.on("era_yo")
def handle_era_yo(data=None):
    """El botón «Era yo» del aviso: aprende de esa frase y la atiende. {"todos": true}: le hace caso a cualquiera."""
    if (data or {}).get("todos"):
        J.apply_settings({"voice_only": False})
        J.reply("Listo, le hago caso a cualquiera que me hable.", "VOZ")
        return {"ok": True}
    if not vz129["rechazos"]:
        return {"ok": False}
    _, text, raw = vz129["rechazos"].pop()
    _vz_red129()
    vz129_sumar(raw)
    vz129["si"] = time.time()
    orden = J._match_wake(text)
    J.log_terminal("Eras tú: ya aprendí de esa frase.", "VOZ")
    if orden or orden is None:
        J.submit_command(orden or text, "voz")
    return {"ok": True}


def vz129_feed(data):
    """Los últimos segundos del micrófono durante la conversación en vivo."""
    if vz129_on():
        b = vz129["buf"]
        b += data
        if len(b) > V.SR * 2 * 8:
            del b[:len(b) - V.SR * 2 * 8]


def vz129_live_block():
    """Antes de que la conversación en vivo ejecute algo: ¿quien acaba de hablar eres tú? True: no."""
    if not vz129_on():
        return False
    try:
        r = vz129_check(bytes(vz129["buf"]))
    except Exception as e:                              # noqa: BLE001
        J.note_error("VOZ", e)
        return False
    return r is False or (r is None and time.time() - vz129["si"] > 60)


# ============================================================================ APRENDERLA
def _vz_leyo129(text, frase):
    """¿Lo que se oyó es la frase que había que leer?"""
    q, f = set(J.normalize(text).split()), {w for w in J.normalize(frase).split() if len(w) > 3}
    return len(q & f) >= 2


def vz129_learning(raw, text=None):
    """Mientras aprende, cada frase que se oye es una muestra. → True si la usó."""
    a = vz129["aprende"]
    if not a:
        return False
    if text is not None and not _vz_leyo129(text, FRASES129[len(a["limpia"])]):      # 12.130: lo que no es la frase no se traga
        if J._match_wake(text) is None and time.time() - a["t"] <= 90:
            return False
        vz129["aprende"] = None
        J.log_terminal("Dejé de aprender tu voz: sigo escuchando órdenes. Di «aprende mi voz» para retomarlo.", "VOZ")
        return False
    if time.time() - a["t"] > 180:
        vz129["aprende"] = None
        J.reply("Dejé de aprender tu voz porque pasó mucho tiempo. Di «aprende mi voz» para volver a empezar.", "VOZ")
        return True
    a["t"] = time.time()
    _vz_red129()
    e, seg = V.huella(raw or b"")
    if e is None or seg < 2.0:
        J.reply("Muy corto. Lee la frase completa: " + FRASES129[len(a["limpia"])], "VOZ")
        return True
    if a["limpia"] and V.parecido(e, V.perfil(a["limpia"])) < V.UMBRAL:
        a["raras"] += 1
        if a["raras"] >= 3:
            vz129["aprende"] = None
            J.reply("Las frases suenan a personas distintas. Vuelve a intentarlo en un sitio más callado, tú solo.", "VOZ")
            return True
        J.reply("Esa sonó distinta; puede que se oyera a otra persona. Léela otra vez: " + FRASES129[len(a["limpia"])], "VOZ")
        return True
    for k, h in V.variantes(raw, len(a["limpia"])).items():
        if h is not None:
            a.setdefault(k, []).append(h)
    if len(a["limpia"]) < len(FRASES129):
        J.reply("Bien. Ahora: " + FRASES129[len(a["limpia"])], "VOZ")
        return True
    vz129["d"] = {**{k: [[round(float(x), 5) for x in v] for v in a[k]] for k in ("limpia", "bulla", "eco") if a.get(k)}, "fecha": time.strftime("%Y-%m-%d")}
    vz129.update(aprende=None, si=time.time())
    datos.write_json(vz129["path"], vz129["d"])
    J.apply_settings({"voice_only": True})
    J.reply("Listo, ya reconozco tu voz y desde ahora solo te hago caso a ti. Escribir siempre funciona. Si quieres que cualquiera me hable, di «hazle caso a todos».", "VOZ")
    return True


def vozid129_voice(text, t):
    lejos = getattr(J._tl, "remote", False) or getattr(J._tl, "via", None) or getattr(J._tl, "encargo", None) is not None
    if _VZ_LEARN.match(t):
        if lejos:
            J.reply("Para aprender tu voz tienes que estar frente al computador.", "VOZ")
            return True
        if not J.settings["mic_enabled"]:
            J.reply("El micrófono está apagado. Enciéndelo y di «aprende mi voz».", "VOZ")
            return True
        if J.live.get("active"):
            J.live_stop("para aprender tu voz")
        vz129_load()
        vz129["aprende"] = {"limpia": [], "bulla": [], "t": time.time(), "raras": 0}
        J.reply("Voy a aprender tu voz con cinco frases. Que no hable nadie más. Lee la primera: " + FRASES129[0], "VOZ")
        return True
    if vz129["aprende"] and re.match(r"^(?:jarvis )?(?:cancela|para|ya no|deja asi)$", t):
        vz129["aprende"] = None
        J.reply("Vale, no aprendí tu voz.", "VOZ")
        return True
    if _VZ_ON.match(t):
        if not vz129_load():
            J.reply("Primero tengo que conocer tu voz. Di «aprende mi voz»; son cinco frases.", "VOZ")
        else:
            J.apply_settings({"voice_only": True})
            J.reply("Listo, solo te hago caso a ti. Cualquiera puede callarme, y escribir siempre funciona.", "VOZ")
        return True
    if _VZ_OFF.match(t):
        J.apply_settings({"voice_only": False})
        J.reply("Listo, le hago caso a cualquiera que me hable.", "VOZ")
        return True
    if _VZ_DEL.match(t):
        vz129_load()
        vz129["d"] = {}
        try:
            os.remove(vz129["path"])
        except OSError:
            pass
        J.apply_settings({"voice_only": False})
        J.reply("Borré tu voz de este PC. Ahora le hago caso a cualquiera.", "VOZ")
        return True
    if _VZ_ASK.match(t):
        d = vz129_load()
        J.reply("Todavía no conozco tu voz. Di «aprende mi voz»." if not d else
                f"Sí, la aprendí el {d.get('fecha', '')}. " + ("Solo te hago caso a ti." if J.settings.get("voice_only") else "Pero ahora le hago caso a todos; di «solo hazme caso a mí» para cambiarlo."), "VOZ")
        return True
    return False


__all__ = ["vz129", "vz129_load", "vz129_check", "vz129_on", "vz129_block", "vz129_feed", "vz129_live_block", "vz129_learning", "vz129_sumar", "handle_era_yo", "vozid129_voice"]
