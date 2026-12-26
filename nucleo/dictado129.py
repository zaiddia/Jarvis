"""12.129: mantén Ctrl+Alt+D, habla y suelta: lo que dijiste queda escrito donde está el cursor, en cualquier programa.

Un toque corto deja el dictado abierto hasta que lo tocas otra vez. Lo transcribe el mismo reconocedor de tus órdenes, limpio y con tu
diccionario. La lógica está en dictado.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import threading
import time

import datos
import dictado as DI
import dictadolimpio as DL
import skills
from nucleo import J

dk129 = {"on": False, "fin": False, "raw": bytearray(), "txt": [], "listo": threading.Event(), "dic": None, "ultimo": "", "libre": False, "t": 0.0, "voz": 0.0}
MAX_DK129 = 16000 * 2 * 180


def dk129_dic():
    if dk129["dic"] is None:
        try:
            d = datos.read_json(os.path.join(J.CONFIG_DIR, "diccionario_dictado.json"))
        except Exception:                               # noqa: BLE001
            d = None
        dk129["dic"] = d if isinstance(d, dict) else {}
    return dk129["dic"]


def dk129_feed(engine, data, peak):
    """Lo llama la escucha con cada trozo del micrófono mientras dictas."""
    dk129["raw"] += data
    if peak > 0.02:
        dk129["voz"] = time.time()
    if dk129["libre"] and not dk129["fin"] and time.time() - max(dk129["voz"], dk129["t"]) > 12:
        dk129["libre"], dk129["fin"] = False, True       # 12.130: un toque sin querer no deja a Jarvis sordo: tras 12 s callado se cierra
        threading.Thread(target=dk129_stop, daemon=True, name="dictar-cierra").start()
    t = engine.feed(data, max(peak, 1.0))
    if t:
        dk129["txt"].append(t)
    if dk129["fin"] or len(dk129["raw"]) > MAX_DK129:
        for _ in range(8):                              # un poco de silencio para que suelte la última frase
            t = engine.feed(b"\0" * len(data), 1.0)
            if t:
                dk129["txt"].append(t)
                break
        engine.reset()
        dk129["on"] = False
        dk129["listo"].set()


def dk129_start():
    if dk129["on"]:
        return False
    if not J.settings["mic_enabled"] or J.state.get("mic") != "on":
        J.reply("Para dictar enciende primero el micrófono.", "DICTADO")
        return False
    J.stop_speech(log=False)
    dk129.update(fin=False, libre=False, voz=0.0, raw=bytearray(), txt=[], t=time.time())
    dk129["listo"].clear()
    dk129["on"] = True
    J.socketio.emit("dictation", {"on": True})
    return True


def dk129_texto(raw, crudo):
    out = J.refine_speech(raw, crudo) or ""
    s, _ = DL.clean(out, True) if J.settings.get("dictation_clean", True) else (out, False)
    return DI.aplicar(s.strip(), dk129_dic())


def dk129_stop(pegar=None):
    """Transcribe lo dictado y lo escribe donde está el cursor. → el texto"""
    if not dk129["on"] and not dk129["raw"]:
        return ""
    dk129["fin"] = True
    dk129["listo"].wait(4)
    dk129["on"] = False
    J.socketio.emit("dictation", {"on": False})
    raw, crudo = bytes(dk129["raw"]), " ".join(dk129["txt"])
    dk129["raw"] = bytearray()
    if len(raw) < 16000:
        return ""
    s = dk129_texto(raw, crudo)
    if not s:
        J.log_terminal("No oí nada para dictar.", "DICTADO")
        return ""
    dk129["ultimo"] = s
    (pegar or skills._paste_type)(s + " ")
    J.log_terminal(f"Dictado: {len(s.split())} palabras.", "DICTADO")
    return s


def dk129_key(abajo=None):
    """Ctrl+Alt+D. abajo(): ¿sigue apretada la D? (en Windows, GetAsyncKeyState)."""
    if abajo is None:
        import ctypes
        u = ctypes.windll.user32
        abajo = lambda k=0x44: bool(u.GetAsyncKeyState(k) & 0x8000)      # noqa: E731
    if dk129["on"]:
        dk129["libre"] = False                          # segundo toque: termina
    else:
        if not dk129_start():
            return
        while abajo() and dk129["on"]:
            time.sleep(0.03)
        dk129["libre"] = time.time() - dk129["t"] < 0.4
        if dk129["libre"]:
            return                                      # toque corto: sigue abierto hasta el próximo
        time.sleep(0.2)                                 # el final de la última palabra
    end = time.time() + 1.5
    while time.time() < end and (abajo(0x11) or abajo(0x12)):       # con Ctrl o Alt todavía abajo, pegar sería otro atajo
        time.sleep(0.03)
    dk129_stop()


def dictado129_voice(text, t):
    o = DI.orden(text, t)
    if not o:
        return False
    d = dk129_dic()
    if o[0] == "lista":
        J.reply(("En tu diccionario: " + "; ".join(f"«{k}» → «{v}»" for k, v in list(d.items())[:20]) + ".") if d else
                "Tu diccionario está vacío. Di, por ejemplo, «cuando dicte mi correo escribe profesor@colegio.edu.co».", "DICTADO")
        return True
    if o[0] == "pega":
        if not dk129["ultimo"]:
            J.reply("No has dictado nada todavía.", "DICTADO")
        elif getattr(J._tl, "remote", False):
            J.reply(dk129["ultimo"], "DICTADO")
        else:
            try:
                skills.focus_window(skills.target_window())
                time.sleep(0.2)
                skills._paste_type(dk129["ultimo"])
            except Exception:                           # noqa: BLE001  (no hay ventana donde escribir)
                J.reply(dk129["ultimo"], "DICTADO")
        return True
    if o[0] == "pon":
        d[DI.norm(o[1])] = o[2]
        msg = f"Anotado: cuando dictes «{o[1]}» escribo «{o[2]}»."
    else:
        msg = f"Quité «{o[1]}» de tu diccionario." if d.pop(DI.norm(o[1]), None) else f"«{o[1]}» no está en tu diccionario."
    datos.write_json(os.path.join(J.CONFIG_DIR, "diccionario_dictado.json"), d)
    J.reply(msg, "DICTADO")
    return True


__all__ = ["dk129", "dk129_dic", "dk129_feed", "dk129_start", "dk129_texto", "dk129_stop", "dk129_key", "dictado129_voice"]
