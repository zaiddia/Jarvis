"""12.139: Jarvis te ve, si tú quieres: «activa los gestos» (pasar diapositivas, callar, volumen con la mano), «aprende mi cara» y «bloquéate cuando
no me veas» para el candado.

Un solo hilo usa la cámara para las dos cosas y la suelta cuando otra parte de Jarvis la necesita. Las imágenes se miran en la memoria: no se guardan ni
salen del PC. La lógica está en manosvista.py y caraid.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import threading
import time

import caraid as CI
import manosvista as MV
from agenteweb import norm
from nucleo import J

_OG, _OC = "GESTOS", "CANDADO"
GESTOS_MAX = 3 * 3600                 # se apagan solos: nadie quiere una cámara olvidada
vs139 = {"gestos": False, "desde": 0.0, "guardia": False, "th": None, "pausa": 0.0, "libre": None, "quiere": 0.0, "mio": False, "falla": False, "abre": None}
_lock139 = threading.RLock()


def _abre139():
    import cv2
    idx = J.settings["camera_index"]
    cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if J.IS_WIN else cv2.VideoCapture(idx)
    if not cap.isOpened():
        cap.release()
        return None
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def _modelos139(cual):
    d = os.path.dirname(J.get_resource_path(os.path.join("recursos", "vision", "LICENCIAS.txt")))
    (MV if cual == "manos" else CI).cargar(d)


def vs139_cede(seg=8):
    """Otra parte de Jarvis va a usar la cámara: se suelta y se retoma después."""
    vs139["pausa"] = time.time() + seg
    libre = vs139["libre"]
    if libre is not None and threading.current_thread() is not vs139["th"]:
        libre.wait(2.5)


def _hay139():
    return vs139["gestos"] or vs139["guardia"]


def _arranca139():
    with _lock139:
        if vs139["th"] is None or not vs139["th"].is_alive():
            vs139["th"] = threading.Thread(target=_corre139, daemon=True, name="camara-139")
            vs139["th"].start()


def _corre139():
    cap, lector, guardia, prev, t_cara, dicho = None, MV.Lector(), CI.Guardia(int(J.settings.get("face_away", 60))), None, 0.0, False
    libre = vs139["libre"] = threading.Event()
    libre.set()

    def suelta():
        nonlocal cap, prev
        if cap is not None:
            cap.release()
        cap, prev = None, None
        libre.set()
    try:
        while _hay139():
            t = time.time()
            if vs139["gestos"] and t - vs139["desde"] > GESTOS_MAX:
                vs139["gestos"] = False
                J.notify("Apagué los gestos: llevaban tres horas encendidos.", _OG)
                continue
            if t < vs139["pausa"] or J.live_view["cap"] is not None:
                if cap is not None:
                    suelta()
                    guardia = CI.Guardia(guardia.ausencia)      # el rato sin mirar no cuenta como que te fuiste
                time.sleep(0.15)
                continue
            if cap is None:
                libre.clear()
                cap = (vs139["abre"] or _abre139)()
                if cap is None:
                    libre.set()
                    vs139["falla"] = True
                    if not dicho:
                        dicho = True
                        J.notify("No pude abrir la cámara: puede que la esté usando otro programa, como Zoom o Teams. Lo sigo intentando cada minuto.", _OG if vs139["gestos"] else _OC)
                    fin = time.time() + 60
                    while _hay139() and time.time() < fin:
                        time.sleep(0.25)
                    guardia = CI.Guardia(guardia.ausencia)
                    continue
                vs139["falla"] = dicho = False
            ok, img = cap.read()
            if not ok or img is None:
                suelta()
                time.sleep(0.5)
                continue
            if vs139["gestos"]:
                prev = MV.mira(img, previa=prev)
                g = lector.ve(prev, time.time())
                if g:
                    vs139_gesto(g)
            if vs139["guardia"] and time.time() - t_cara >= 2.0:
                t_cara = time.time()
                q = guardia.mira(_eres139(img), t_cara)
                if q:
                    vs139_presencia(q)
            time.sleep(max(0.0, (0.07 if vs139["gestos"] else 0.4) - (time.time() - t)))
    except Exception as e:                                 # noqa: BLE001
        J.note_error(_OG, e)
        vs139.update(gestos=False)
        J.notify(f"Apagué la cámara de los gestos por un error: {str(e)[:120]}.", _OG)
    finally:
        suelta()


# ============================================================================ GESTOS
def vs139_gesto(g):
    if J.alto124["on"]:
        return
    try:
        if g in ("izquierda", "derecha"):
            J.skills.REGISTRY["presentacion"].run({"accion": "siguiente" if g == "izquierda" else "anterior"})
        elif g == "abierta":
            if J.tts_playing.is_set():
                J.stop_speech()
            else:
                J.skills.REGISTRY["multimedia"].run({"accion": "pausar"})
        elif g == "puno":
            J.skills.REGISTRY["presentacion"].run({"accion": "negro"})
        elif g == "dos":
            J.activate_listening()
        else:
            J.skills.REGISTRY["volumen"].run({"accion": "subir" if g == "arriba" else "bajar"})
    except Exception as e:                                 # noqa: BLE001
        J.log_terminal(f"Gesto {g}: {str(e)[:100]}", "AVISO")
        return
    J.log_terminal(f"Gesto: {MV.ORDENES[g]}.", _OG)
    if g not in ("arriba", "abajo"):
        J.card("aviso", MV.ORDENES[g][:1].upper() + MV.ORDENES[g][1:], "", "✋", secs=2)


def _gestos139(on):
    if on:
        _modelos139("manos")
        vs139.update(gestos=True, desde=time.time())
        _arranca139()
    else:
        vs139["gestos"] = False


# ============================================================================ TU CARA
def _eres139(img):
    return any(CI.parecido(v) >= CI.UMBRAL for v, _t in CI.caras(img))


def vs139_presencia(q):
    """Lo que hace el candado cuando te ve llegar o cuando ya no estás."""
    if q == "ausente":
        if not J.lk_locked() and J.settings.get("lock_pin_hash"):
            vs139["mio"] = True
            J.lk_set(True, "no te veo")
            J.notice_add("Bloqueé lo privado porque no te veo. Se abre solo cuando vuelvas, o con tu PIN.", "aviso", _OC)
    elif J.lk_locked() and vs139["mio"]:                   # solo abre lo que él mismo cerró: si lo cerraste tú o el proyector, no
        vs139["mio"] = False
        J.lk_set(False)
        J.log_terminal("Te reconocí: abrí el candado.", _OC)
        J.card("aviso", "Te reconocí", "Abrí el candado.", "🔓", secs=3)


def _con_camara139(fn, seg):
    """Usa la cámara un momento: fn(imagen) → True para terminar. → si terminó antes del tiempo."""
    vs139_cede(seg + 4)
    cap = (vs139["abre"] or _abre139)()
    if cap is None:
        raise ValueError("No pude abrir la cámara: revisa que no la use otro programa y que Windows le dé permiso.")
    try:
        fin = time.time() + seg
        while time.time() < fin:
            ok, img = cap.read()
            if ok and img is not None and fn(img):
                return True
            time.sleep(0.05)
        return False
    finally:
        cap.release()
        vs139["pausa"] = time.time() + 0.5


def vs139_te_ve(seg=4):
    """¿Eres tú quien está frente a la cámara? Dos miradas seguidas."""
    _modelos139("cara")
    bien = [0]

    def ve(img):
        bien[0] = bien[0] + 1 if _eres139(img) else 0
        return bien[0] >= 2
    return _con_camara139(ve, seg)


def vs139_aprende(seg=15):
    _modelos139("cara")
    hs, otras = [], [0]

    def ve(img):
        cs = CI.caras(img)
        if len(cs) > 1 and cs[1][1] > 0.5 * cs[0][1]:
            otras[0] += 1
        elif cs and CI.sirve(cs[0][0], hs):
            hs.append(cs[0][0])
            time.sleep(0.35)
        return len(hs) >= CI.MUESTRAS
    _con_camara139(ve, seg)
    if len(hs) < 6:
        return "Había más de una cara. Quédate solo frente a la cámara y di otra vez «aprende mi cara»." if otras[0] > 5 else "No alcancé a verte bien. Busca más luz, ponte de frente y di otra vez «aprende mi cara»."
    CI.guarda(hs)
    return "Listo, ya reconozco tu cara. Con «desbloquea Jarvis» te miro antes de pedirte el PIN. Si quieres que me bloquee solo cuando te vayas, di «bloquéate cuando no me veas»."


def vs139_pin():
    """Acabas de poner bien el PIN: si era para aprender tu cara, empieza."""
    vs139["mio"] = False
    if time.time() - vs139["quiere"] > 180:
        return
    vs139["quiere"] = 0.0

    def work():
        try:
            J.notify("Eres tú. Mira a la cámara y mueve despacio la cabeza a los lados.", _OC)
            J.notify(vs139_aprende(), _OC)
        except Exception as e:                             # noqa: BLE001
            J.notify(f"No pude aprender tu cara: {str(e)[:160]}", _OC)
    threading.Thread(target=work, daemon=True, name="mi-cara").start()


# ============================================================================ LO QUE SE DICE
_J = r"^(?:jarvis )?"
_G_ON = re.compile(_J + r"(?:activa|enciende|prende|usa) (?:los |el control (?:por|con) |el modo )?gestos(?: (?:con|de) la mano)?$|" + _J + r"(?:controla|control)(?:ar)? (?:con|por) (?:la mano|gestos)$")
_G_OFF = re.compile(_J + r"(?:apaga|desactiva|quita|para) (?:los |el control (?:por|con) |el modo )?gestos(?: (?:con|de) la mano)?$")
_G_CUALES = re.compile(_J + r"(?:que|cuales) gestos (?:hay|entiendes|conoces|sabes|puedo hacer)$")
_C_APRENDE = re.compile(_J + r"(?:aprende|aprendete|registra|memoriza|reconoce) mi (?:cara|rostro)$")
_C_BORRA = re.compile(_J + r"(?:borra|olvida|elimina) mi (?:cara|rostro)$")
_C_ON = re.compile(_J + r"(?:bloqueate|ponte el candado) (?:solo )?(?:cuando|si) (?:no me veas|me vaya|no este|no estoy)$|" + _J + r"activa el candado (?:con|por) (?:la |mi )?cara$")
_C_OFF = re.compile(_J + r"(?:no te bloquees|deja de bloquearte)(?: mas)? (?:solo|cuando (?:no me veas|me vaya|no este))$|" + _J + r"(?:apaga|desactiva|quita) el candado (?:con|por) (?:la |mi )?cara$")
_ABRE = re.compile(_J + r"(?:desbloquea(?:te)?|quita(?:le)? el candado(?: a)?|abre el candado(?: de)?)(?: a)?(?: jarvis)?$")


def _falta139():
    try:
        import cv2
        if hasattr(cv2, "FaceDetectorYN") and os.path.exists(J.get_resource_path(os.path.join("recursos", "vision", "palm_detection_mediapipe_2023feb.onnx"))):
            return ""
    except ImportError:
        pass
    return "Falta un componente de visión: reinstala la última versión de Jarvis."


def vision139_voice(text, t):
    n = norm(text)
    ks = [k for k, rx in (("g_on", _G_ON), ("g_off", _G_OFF), ("g_que", _G_CUALES), ("c_on", _C_ON), ("c_off", _C_OFF), ("c_aprende", _C_APRENDE), ("c_borra", _C_BORRA), ("abre", _ABRE)) if rx.match(n)]
    if not ks:
        return False
    k, lejos = ks[0], bool(getattr(J._tl, "remote", False) or getattr(J._tl, "via", None))
    if k == "g_que":
        J.reply("Mano abierta que se mueve hacia tu izquierda: siguiente diapositiva; hacia tu derecha: la anterior. Mano abierta quieta: me callo o pauso lo que suena. Después de mostrar la mano, ciérrala: pantalla en negro. "
                "Dos dedos: te escucho. Pulgar arriba o abajo: volumen.", _OG)
        return True
    if k == "g_off":
        J.reply("Listo, apagué los gestos." if vs139["gestos"] else "Los gestos no estaban encendidos.", _OG)
        _gestos139(False)
        return True
    if k == "abre":
        if lejos or not J.lk_locked() or not CI.hay() or _falta139():
            return False                                   # como siempre: con el PIN

        def mira():
            try:
                ok = vs139_te_ve()
            except Exception as e:                         # noqa: BLE001
                J.log_terminal(f"Candado con la cara: {str(e)[:100]}", "AVISO")
                ok = False
            if ok and J.lk_locked():
                vs139["mio"] = False
                J.lk_set(False)
                J.notify("Te reconocí: quedó desbloqueado.", _OC)
            elif not ok:
                J.open_window("/candado", "Desbloquear Jarvis")
                J.notify("No te reconocí. Escribe tu PIN en la ventana que abrí.", _OC)
        J.reply("Mírame un momento.", _OC)
        threading.Thread(target=mira, daemon=True, name="te-veo").start()
        return True
    if lejos:
        J.reply("Eso se hace frente al computador.", _OC if k.startswith("c_") else _OG)
        return True
    if J.lk_locked() and k.startswith("c_"):
        J.reply("Primero desbloquea Jarvis con tu PIN.", _OC)
        return True
    if k == "c_off":
        J.apply_settings({"face_guard": False})
        vs139["guardia"] = False
        J.reply("Listo, ya no me bloqueo solo.", _OC)
        return True
    if k == "c_borra":
        J.apply_settings({"face_guard": False})
        vs139["guardia"] = False
        J.reply("Listo, borré lo que sabía de tu cara." if CI.borra() else "No tenía guardada tu cara.", _OC)
        return True
    falta = _falta139()
    if falta:
        J.reply(falta, _OG)
        return True
    if k == "g_on":
        if vs139["gestos"]:
            J.reply("Ya están encendidos.", _OG)
            return True
        _gestos139(True)
        J.reply("Gestos encendidos. Con la mano abierta: hacia tu izquierda paso la diapositiva, hacia tu derecha la devuelvo, y quieta me callo. Di «¿qué gestos entiendes?» para los demás, y «apaga los gestos» al terminar.", _OG)
        return True
    if not J.settings.get("lock_pin_hash"):
        J.open_window("/candado?nuevo=1", "PIN de Jarvis")
        J.reply("Primero crea tu PIN en la ventana que abrí: es la llave si no te reconozco. Después repítemelo.", _OC)
        return True
    if k == "c_aprende":
        vs139["quiere"] = time.time()
        J.lk_set(True, "para confirmar que eres tú")
        J.open_window("/candado", "Confirma que eres tú")
        J.reply("Escribe tu PIN en la ventana para confirmar que eres tú, y quédate frente a la cámara. Guardo solo números que describen tu cara, en este PC. Una foto tuya podría engañarme, así que el PIN sigue siendo la llave de verdad.", _OC)
        return True
    if not CI.hay():
        J.reply("Primero necesito conocerte: di «aprende mi cara».", _OC)
        return True
    J.apply_settings({"face_guard": True})
    vs139["guardia"] = True
    _modelos139("cara")
    _arranca139()
    J.reply(f"Listo. Si paso {J.settings.get('face_away', 60)} segundos sin verte, bloqueo lo privado, y lo abro cuando vuelvas. La cámara queda encendida mientras tanto.", _OC)
    return True


def vision139_start():
    CI.configure(J.CONFIG_DIR)
    if J.settings.get("face_guard") and CI.hay() and J.settings.get("lock_pin_hash") and not _falta139():
        try:
            _modelos139("cara")
            vs139["guardia"] = True
            _arranca139()
        except Exception as e:                             # noqa: BLE001
            J.note_error(_OC, e)


__all__ = ["vs139", "vs139_cede", "vs139_gesto", "vs139_presencia", "vs139_te_ve", "vs139_aprende", "vs139_pin", "vision139_voice", "vision139_start"]
