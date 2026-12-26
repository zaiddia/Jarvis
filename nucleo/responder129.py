"""12.129: «¿cómo le respondo?» con el mensaje seleccionado, copiado o dictado tras dos puntos.

Dice qué quiere la persona, qué tan delicado es y propone tres respuestas. «Usa la 2» la deja escrita en el chat, sin enviarla.
La lógica está en responder.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import time

import confianza
import estilo
import responder as RE129
import skills
from nucleo import J

re129 = {"msg": "", "d": None, "t": 0.0}


def re129_leer():
    """Lo que seleccionaste en la otra ventana o, si no hay, lo último que copiaste."""
    clip = skills.pyperclip
    if clip is None:
        return ""
    try:
        antes = clip.paste()
    except Exception:                                   # noqa: BLE001
        antes = ""
    if J.IS_WIN and skills.pyautogui is not None:
        try:
            h = skills.target_window()
            if not J.SENSITIVE_TITLES.search(skills._title_of(h)):
                skills.focus_window(h)
                time.sleep(0.2)
                skills.pyautogui.hotkey("ctrl", "c")
                time.sleep(0.3)
        except Exception:                               # noqa: BLE001  (sin ventana: queda lo copiado)
            pass
    try:
        return clip.paste() or antes
    except Exception:                                   # noqa: BLE001
        return antes


def re129_make(msg, como=""):
    prev = [r["texto"] for r in re129["d"]["respuestas"]] if como and re129["d"] else ()
    peligro = RE129.alerta(msg)
    try:
        d = RE129.limpiar(J._extract_json(J.ai_chat([{"role": "user", "content": RE129.prompt(msg, confianza.wrap, estilo.data.get("perfil", ""), como, prev)}], json_mode=True, max_tokens=1400)))
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Responder: {getattr(e, 'why', e)}", "AVISO")
        d = None
    if not d:
        J.notify((RE129.AVISO_ALERTA + " " if peligro else "") + "No pude preparar las respuestas. Revisa que la IA esté conectada y vuelve a pedirlas.", "RESPONDER")
        return
    re129.update(msg=msg, d=d, t=time.time())
    J.show(RE129.mostrar(d, msg, peligro), "RESPONDER")
    J.speak(RE129.AVISO_ALERTA if peligro else f"{d['quiere'].rstrip('.')}. Riesgo {d['riesgo']}. Te dejé tres respuestas en el chat; di cuál uso.")


def responder129_voice(text, t):
    if re129["d"] and time.time() - re129["t"] < 600:
        e = RE129.eleccion(t)
        if e and e[0] == "otras":
            J.reply("Las cambio…", "RESPONDER")
            J.start_job("Preparando otras respuestas", lambda: re129_make(re129["msg"], e[1]), "responder")
            return True
        if e and e[1] <= len(re129["d"]["respuestas"]):
            r = re129["d"]["respuestas"][e[1] - 1]["texto"]
            falta = " Ojo: tiene datos entre corchetes que debes completar." if "[" in r else ""
            if getattr(J._tl, "remote", False):
                J.reply(r + ("\n\n" + falta.strip() if falta else ""), "RESPONDER")
                return True
            try:
                skills.focus_window(skills.target_window())
                time.sleep(0.25)
                skills._paste_type(r)
                J.reply("La dejé escrita, sin enviarla. Revísala y envíala tú." + falta, "RESPONDER")
            except Exception:                           # noqa: BLE001  (sin ventana de destino: al portapapeles)
                try:
                    skills.pyperclip.copy(r)
                    J.reply("La copié. Pégala en el chat con Ctrl+V." + falta, "RESPONDER")
                except Exception:                       # noqa: BLE001
                    J.reply(r + falta, "RESPONDER")
            return True
    p = RE129.pedido(text)
    if p is None:
        return False
    if not p:
        if getattr(J._tl, "remote", False):
            J.reply("Mándame el mensaje así: «¿cómo le respondo?: …» y lo pegas después de los dos puntos.", "RESPONDER")
            return True
        p = str(re129_leer() or "").strip()
        if len(p) < 4:
            J.reply("Selecciona o copia el mensaje y vuelve a preguntarme «¿cómo le respondo?».", "RESPONDER")
            return True
        if RE129.secreto(p):
            J.reply("Lo que hay copiado parece una clave o una tarjeta, así que no lo leo. Selecciona el mensaje y vuelve a pedirlo.", "RESPONDER")
            return True
    J.reply("Leo el mensaje y te propongo respuestas…", "RESPONDER")
    J.start_job("Preparando respuestas", lambda: re129_make(p), "responder")
    return True


__all__ = ["re129", "re129_leer", "re129_make", "responder129_voice"]
