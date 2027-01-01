"""12.161: conversaciones separadas. Cada tema en su chat; «nueva conversación» ya no borra la anterior.

La lógica está en chats.py. Aquí: el chat en curso, guardar con calma, cambiar de uno a otro, las órdenes y lo que usa el HUD.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import threading
import time

import chats as C
import recuerdos
from nucleo import J

ch161 = {"cur": C.nuevo(), "timer": None, "listo": False}
_lk161ch = threading.RLock()
_O161ch = "CHATS"
SIGUE161 = 12 * 3600                                          # al abrir Jarvis se retoma el último chat si es de hoy


def _actual161ch():
    return os.path.join(J.CONFIG_DIR, "chats", "actual.txt")


def ch161_inicio():
    """Al arrancar: retoma el último chat si es reciente. La primera vez, lo que Jarvis ya recordaba pasa a ser el primer chat."""
    C.configure(J.CONFIG_DIR)
    C.caduca(J.settings["history_days"])
    try:
        with open(_actual161ch(), encoding="utf-8") as f:
            i = f.read().strip()
    except OSError:
        i = None
    with _lk161ch:
        ch161["listo"] = True
        if i is None and J.chat_history:                    # viene de una versión anterior
            c = C.nuevo()
            for m in J.chat_history:
                C.anota(c, {"role": "user" if m.get("role") == "user" else "jarvis", "text": str(m.get("content") or "")})
            c["hist"] = list(J.chat_history)
            ch161["cur"] = c
            C.guarda(c)
        else:
            c = C.lee(i) if i else None
            if c and time.time() - c["t"] < SIGUE161:
                ch161["cur"] = c
                J.chat_history[:] = c["hist"]
            else:
                ch161["cur"] = C.nuevo()
                J.chat_history.clear()
        J.chat_buffer.clear()
        J.chat_buffer.extend(ch161["cur"]["msgs"][-120:])
    _mem161ch()


def _mem161ch():
    recuerdos.paused = bool(J.private_on() or not ch161["cur"]["memoria"])


def ch161_mem():
    """¿Este chat puede usar lo que Jarvis sabe de ti?"""
    return ch161["cur"]["memoria"]


def ch161_oye(item):
    """Cada mensaje que sale en el chat. En privado no se guarda nada."""
    if not ch161["listo"] or J.private_on() or not J.settings["history_enabled"]:
        return
    with _lk161ch:
        c = ch161["cur"]
        antes = c["titulo"]
        C.anota(c, item)
        if ch161["timer"] is None:
            ch161["timer"] = threading.Timer(2.0, ch161_guarda)
            ch161["timer"].daemon = True
            ch161["timer"].start()
    if c["titulo"] != antes:
        J.socketio.emit("chat161", _quien161ch())


def ch161_guarda():
    with _lk161ch:
        if ch161["timer"]:
            ch161["timer"].cancel()
        ch161["timer"] = None
        c = ch161["cur"]
        if not ch161["listo"] or not J.settings["history_enabled"]:
            return
        if not J.private_on():
            c["hist"] = list(J.chat_history)
        try:
            if C.guarda(c):
                with open(_actual161ch(), "w", encoding="utf-8") as f:
                    f.write(c["id"])
        except OSError as e:
            J.log_terminal(f"No pude guardar el chat: {e}", "AVISO")


def _quien161ch():
    c = ch161["cur"]
    return {"id": c["id"], "titulo": c["titulo"], "memoria": c["memoria"], "fijado": c["fijado"], "privado": J.private_on()}


def _pone161ch(c):
    """Cambia al chat c. → mensaje de error o ""."""
    if J.thinking > 0:
        return "Espera a que termine esta respuesta y cambiamos de chat."
    if J.private_on():
        J.private_set(False)
    ch161_guarda()
    with _lk161ch:
        ch161["cur"] = c
        J.chat_history[:] = list(c["hist"])
        J.chat_buffer.clear()
        J.chat_buffer.extend(c["msgs"][-120:])
        try:
            os.makedirs(os.path.dirname(_actual161ch()), exist_ok=True)
            with open(_actual161ch(), "w", encoding="utf-8") as f:
                f.write(c["id"])
        except OSError:
            pass
    J.save_memory()
    _mem161ch()
    J.socketio.emit("chat_load", dict(_quien161ch(), msgs=list(J.chat_buffer)))
    return ""


def ch161_nuevo(titulo="", memoria=True):
    return _pone161ch(C.nuevo(titulo, memoria))


def ch161_abre(i):
    if i == ch161["cur"]["id"]:
        return ""
    c = C.lee(i)
    return _pone161ch(c) if c else "Ese chat ya no está."


def ch161_borra(i):
    """Borra un chat. Si es el que está abierto, empieza otro."""
    with _lk161ch:
        if i == ch161["cur"]["id"]:
            if J.thinking > 0:
                return "Espera a que termine esta respuesta."
            if ch161["timer"]:
                ch161["timer"].cancel()
                ch161["timer"] = None
            c = C.nuevo()
            ch161["cur"] = c
            J.chat_history.clear()
            J.chat_buffer.clear()
            J.save_memory()
        else:
            c = None
        C.borra(i)
    if c:
        _mem161ch()
        J.socketio.emit("chat_load", dict(_quien161ch(), msgs=[]))
    return ""


def ch161_todo():
    """Borra todos los chats guardados y empieza uno limpio."""
    for x in C.lista("", 10000):
        if x["id"] != ch161["cur"]["id"]:
            C.borra(x["id"])
    ch161_borra(ch161["cur"]["id"])


def _cambia161ch(i, **kw):
    """Renombra, fija o quita la memoria de un chat (abierto o guardado)."""
    with _lk161ch:
        c = ch161["cur"] if i == ch161["cur"]["id"] else C.lee(i)
        if not c:
            return "Ese chat ya no está."
        c.update(kw)
        try:
            C.guarda(c)
        except OSError as e:
            return f"No pude guardarlo: {e}"
    if c is ch161["cur"]:
        _mem161ch()
        J.socketio.emit("chat161", _quien161ch())
    return ""


# ------------------------------------------------------------------ lo que se dice
def chats161_voice(text, t):
    if re.search(r"^(?:jarvis )?(?:olvida (?:la|esta) conversacion|borra (?:el |este )?historial)$", t):
        J.reply(ch161_borra(ch161["cur"]["id"]) or "Listo, borré esta conversación. Empezamos de cero.", _O161ch)
        return True
    if re.search(r"^(?:jarvis )?(?:borra|elimina) (?:todos (?:los|mis) chats|todas (?:las|mis) conversaciones)$", t):
        n = len(C.idx)
        J.request_approval("chats", f"Borrar tus {n} chats guardados", "No se pueden recuperar.", on_ok=lambda: (ch161_todo(), J.reply("Listo, borré todos los chats.", _O161ch)),
                           on_no=lambda: J.reply("Vale, los dejo.", _O161ch), say=f"¿Borro los {n} chats guardados? No se pueden recuperar. Di «sí» o «no».")
        return True
    o = C.orden_de(text)
    if not o:
        return False
    k, d = o
    cur = ch161["cur"]
    if J.lk_locked() and k in ("lista", "abre", "borra"):
        J.reply("Jarvis tiene el candado puesto. Quítalo y te muestro tus chats.", _O161ch)
        return True
    if k == "nuevo":
        tit = C.tal_cual(text, d)
        J.reply(ch161_nuevo(tit[:1].upper() + tit[1:] if tit else "") or (f"Chat nuevo: «{tit}». ¿Por dónde empezamos?" if tit else "Chat nuevo. El anterior quedó guardado en tus chats."), _O161ch)
    elif k == "lista":
        xs = C.lista("", 5)
        J.socketio.emit("chats161_abre", {})
        J.reply("Aún no tienes chats guardados." if not xs else f"Tienes {len(C.idx)} chats. Los últimos: " + "; ".join(f"«{x['titulo']}»" for x in xs) + ". Dime «abre el chat de…».", _O161ch)
    elif k == "nombra":
        tit = C.tal_cual(text, d)[:60].strip(" «»\"'")
        J.reply(_cambia161ch(cur["id"], titulo=tit[:1].upper() + tit[1:], puesto=True) or f"Este chat ahora se llama «{tit}».", _O161ch)
    elif k in ("sin", "con"):
        if cur["memoria"] == (k == "con"):
            J.reply("Este chat ya usa lo que sé de ti." if k == "con" else "Este chat ya no usa lo que sé de ti.", _O161ch)
        else:
            J.reply(_cambia161ch(cur["id"], memoria=k == "con") or ("Listo, en este chat vuelvo a usar lo que sé de ti." if k == "con" else
                    "Listo: en este chat no uso lo que sé de ti ni aprendo nada nuevo. El chat sí queda guardado; si no quieres ni eso, di «modo privado»."), _O161ch)
    else:
        x = C.busca(d) if d else dict(cur)
        if not x:
            if k == "abre" and re.search(r"\b(?:whatsapp|telegram|messenger|gemini|meta|chatgpt|gpt|claude|copilot|teams|discord|grok|qwen|agnes)\b", d):
                return False                                 # «abre el chat de WhatsApp» es otra cosa
            J.reply(f"No encuentro un chat sobre «{C.tal_cual(text, d)}». Di «mis chats» para ver la lista.", _O161ch)
        elif k == "abre":
            J.reply(ch161_abre(x["id"]) or f"Aquí está «{x['titulo']}». Seguimos donde íbamos.", _O161ch)
        elif k in ("fija", "suelta"):
            J.reply(_cambia161ch(x["id"], fijado=k == "fija") or (f"Fijé «{x['titulo'] or 'este chat'}»: queda de primero y no se borra con el tiempo." if k == "fija" else f"Solté «{x['titulo'] or 'este chat'}»."), _O161ch)
        else:
            tit = x["titulo"] or "este chat"
            J.request_approval("chats", f"Borrar el chat «{tit}»", "No se puede recuperar.", on_ok=lambda: J.reply(ch161_borra(x["id"]) or "Listo, lo borré.", _O161ch),
                               on_no=lambda: J.reply("Vale, lo dejo.", _O161ch), say=f"¿Borro el chat «{tit}»? No se puede recuperar. Di «sí» o «no».")
    return True


# ------------------------------------------------------------------ lo que usa el HUD
@J.socketio.on("chats161")
def handle_chats161(data=None):
    d = data if isinstance(data, dict) else {}
    a, i, err = str(d.get("a") or ""), str(d.get("id") or ""), ""
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis tiene el candado puesto.", "chats": [], "cur": {"id": "", "titulo": "", "memoria": True, "fijado": False, "privado": False}}
    if a == "nuevo":
        err = ch161_nuevo()
    elif a == "privado":
        err = ch161_nuevo()
        if not err:
            J.private_set(True)
            J.socketio.emit("chat161", _quien161ch())
    elif a == "abre":
        err = ch161_abre(i)
    elif a == "borra":
        err = ch161_borra(i)
    elif a == "nombra":
        n = re.sub(r"\s+", " ", str(d.get("titulo") or "")).strip()[:60]
        err = _cambia161ch(i, titulo=n, puesto=True) if n else ""
    elif a == "fija":
        err = _cambia161ch(i, fijado=bool(d.get("on")))
    elif a == "memoria":
        err = _cambia161ch(i, memoria=bool(d.get("on")))
    return {"ok": not err, "msg": err, "chats": C.lista(str(d.get("q") or "")[:80]), "cur": _quien161ch()}


__all__ = ["ch161", "ch161_abre", "ch161_borra", "ch161_guarda", "ch161_inicio", "ch161_mem", "ch161_nuevo", "ch161_oye", "ch161_todo", "chats161_voice", "handle_chats161"]
