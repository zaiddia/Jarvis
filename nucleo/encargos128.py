"""12.128: varias tareas a la vez: «encárgate de preparar el quiz de 8B, buscar un video de células y resumir la circular».

Cada una corre aparte y Jarvis sigue conversando. En el HUD se ve cómo va cada una, con su botón para cancelarla. Se pueden cambiar
a mitad de camino («la tarea 2 que sea para 9A», «mejor para 9A»). Lo que envía, borra o no se deshace sigue pidiendo tu «sí».
La lógica está en encargos.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import threading
import time

import encargos as EN
from nucleo import J

en128 = {"items": [], "n": 0}
_en_lock128 = threading.RLock()
_en_turno128 = threading.BoundedSemaphore(3)            # como mucho tres trabajando; las demás esperan su turno
EN_VER128 = 120                                         # segundos que una tarea terminada sigue a la vista


class EncargoCancelado(Exception):
    pass


def en128_vivos():
    return [i for i in en128["items"] if i["estado"] in ("en espera", "haciendo")]


def en128_get(n):
    return next((i for i in reversed(en128["items"]) if i["n"] == n), None)


def en128_check():
    """Se llama antes de cada consulta a la IA o a internet: si la cancelaste, ese trabajo termina ahí."""
    it = getattr(J._tl, "encargo", None)
    if it is not None and it["cancel"]:
        raise EncargoCancelado("tarea cancelada")


def en128_take(text):
    """Lo que dice una tarea se guarda para contarlo al final (así no hablan varias a la vez). → True si era de una tarea."""
    it = getattr(J._tl, "encargo", None)
    if it is None or getattr(J._tl, "capture", None) is not None:
        return False
    if not it["cancel"] and str(text).strip():
        it["dicho"].append(str(text).strip())
        it["paso"] = EN.corto(text, 70)
        J._emit_jobs()
    return True


def en128_child(label, delta):
    """Un trabajo que la tarea dejó andando (crear una imagen, investigar…): la tarea no termina hasta que él termine."""
    it = getattr(J._tl, "encargo", None)
    if it is None:
        return
    with _en_lock128:
        it["hijos"] += delta
        if delta > 0:
            it["paso"] = EN.corto(label, 70)
        fin = it["listo"] and it["hijos"] <= 0
    J._emit_jobs()
    if fin:
        _en_end128(it)


def en128_jobs():
    """Las filas del HUD."""
    now, out = time.time(), []
    for i in en128["items"]:
        if i["estado"] in ("en espera", "haciendo"):
            out.append({"t": f"{i['n']}. {EN.corto(i['orden'])}", "s": int(now - i["t"]), "n": i["n"], "paso": "Esperando turno" if i["estado"] == "en espera" else i["paso"], "estado": "va"})
        elif now - i["fin"] < EN_VER128 and i["estado"] != "cambiada":
            out.append({"t": f"{i['n']}. {EN.corto(i['orden'])}", "s": -1, "n": i["n"], "paso": {"lista": "Lista", "cancelada": "Cancelada"}.get(i["estado"], "No se pudo"), "estado": i["estado"]})
    return out


def _en_end128(it):
    with _en_lock128:
        if it["estado"] != "haciendo":
            return
        it["estado"] = "cancelada" if it["cancel"] else "falló" if it["error"] else "lista"
        it["fin"] = time.time()
    J._emit_jobs()
    tm = threading.Timer(EN_VER128 + 1, J._emit_jobs)
    tm.daemon = True
    tm.start()
    if it["cancel"]:
        return
    dicho = list(dict.fromkeys(it["dicho"]))
    dicho = [d for d in dicho if not d.endswith("…")] or dicho       # «Creo la imagen…» sobra si ya está
    J.notice_add(f"Tarea {it['n']} {'lista' if not it['error'] else 'sin terminar'}: {EN.corto(it['orden'])}", "trabajo", "TAREAS")

    def cuenta():
        J.notify((f"Tarea {it['n']} lista: {EN.corto(it['orden'])}. " + ("\n".join(dicho) or "Quedó hecha.")) if not it["error"] else
                 f"No pude con la tarea {it['n']}, {EN.corto(it['orden'])}: {it['error']}", "TAREAS")
    threading.Thread(target=cuenta, daemon=True, name="tarea-lista").start()          # en un hilo limpio: ya no es parte de la tarea


def _en_run128(it):
    with _en_turno128:
        if it["cancel"]:
            it["estado"], it["fin"] = "cancelada", time.time()
            J._emit_jobs()
            return
        it.update(estado="haciendo", paso="Empezando")
        J._emit_jobs()
        J._tl.encargo, J._tl.in_job = it, True
        J._tl.capture, J._tl.remote = [], True           # como desde el celular: nada peligroso se cuela
        try:
            J.process_command(it["orden"])
            it["dicho"] = [str(x).strip() for x in J._tl.capture if str(x).strip()] + it["dicho"]
        except EncargoCancelado:
            pass
        except Exception as e:                          # noqa: BLE001
            it["error"] = str(getattr(e, "why", "") or e)[:200]
            J.note_error("TAREAS", e)
        finally:
            J._tl.capture, J._tl.remote = None, False
        while it["hijos"] > 0 and not it["cancel"] and time.time() - it["t"] < 3600:      # conserva el turno mientras lo suyo trabaja
            time.sleep(0.2)
        with _en_lock128:
            it["listo"] = True
        J._tl.encargo = None
        _en_end128(it)


def en128_add(orden, n=0):
    """→ el encargo, ya andando. n: conserva ese número (una tarea que cambió)."""
    with _en_lock128:
        if not n and not en128_vivos():
            en128["n"] = 0                               # sin tareas andando se vuelve a contar desde 1
            en128["items"] = [i for i in en128["items"] if i["estado"] not in ("en espera", "haciendo")][-10:]
            for i in en128["items"]:
                i["fin"] = min(i["fin"], time.time() - EN_VER128)
        en128["n"] += 0 if n else 1
        it = {"n": n or en128["n"], "orden": orden, "estado": "en espera", "t": time.time(), "fin": 0.0, "paso": "", "dicho": [], "hijos": 0, "cancel": False, "listo": False, "error": ""}
        en128["items"] = (en128["items"] + [it])[-20:]
    threading.Thread(target=_en_run128, args=(it,), daemon=True, name=f"tarea-{it['n']}").start()
    J._emit_jobs()
    return it


def en128_cancel(n, estado="cancelada"):
    it = en128_get(n)
    if not it or it not in en128_vivos():
        return False
    with _en_lock128:
        it.update(cancel=True, estado=estado, fin=time.time())
    J._emit_jobs()
    return True


def en128_stop():
    for i in en128_vivos():
        en128_cancel(i["n"])


def en128_encargar(ordenes):
    """→ lo que se responde."""
    libres = EN.MAX - len(en128_vivos())
    if libres <= 0:
        return f"Ya tengo {EN.MAX} tareas andando. Cancela una o espera a que termine."
    its = [en128_add(o) for o in ordenes[:libres]]
    lista = "; ".join(f"{i['n']}, {EN.corto(i['orden'], 50)}" for i in its)
    return ((f"Listo, me encargo de {len(its)} tareas: {lista}." if len(its) > 1 else f"Listo, me encargo: {EN.corto(its[0]['orden'], 70)}.") +
            " Te aviso con cada una y puedes seguir hablándome." + (f" Las otras {len(ordenes) - len(its)} pídemelas después: hago hasta {EN.MAX} a la vez." if len(ordenes) > len(its) else ""))


def en128_cambiar(n, cambio):
    it = en128_get(n)
    if not it or it not in en128_vivos():
        return f"La tarea {n} ya no está andando. Pídemela de nuevo con el cambio."
    dicho = ""
    try:
        if J.state.get("ai") == "ok":
            dicho = J.ai_chat([{"role": "user", "content": EN.unir_prompt(it["orden"], cambio)}], max_tokens=200)
    except Exception as e:                              # noqa: BLE001  (sin IA se juntan las dos frases)
        J.log_terminal(f"Tareas: {getattr(e, 'why', e)}", "AVISO")
    en128_cancel(n, "cambiada")
    nuevo = en128_add(EN.unir(it["orden"], cambio, dicho), n)
    return f"Cambié la tarea {n}: {EN.corto(nuevo['orden'], 90)}."


def en128_estado(n=None):
    if n:
        i = en128_get(n)
        return f"La tarea {n} ({EN.corto(i['orden'], 50)}) está {i['estado']}." if i else f"No tengo la tarea {n}."
    viv = en128_vivos()
    if not viv:
        return "No tengo tareas andando."
    return "; ".join(f"Tarea {i['n']}, {EN.corto(i['orden'], 40)}: {i['paso'].rstrip('. …').lower() if i['paso'] and i['estado'] == 'haciendo' else i['estado']}" for i in viv) + "."


def encargos128_voice(text, t):
    if getattr(J._tl, "encargo", None) is not None or getattr(J._tl, "in_job", False) or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    ords = EN.pedido(text)
    if ords:
        J.reply(en128_encargar(ords), "TAREAS")
        return True
    c = EN.control(text, [i["n"] for i in en128_vivos()])
    if not c:
        return False
    if c[0] == "estado":
        J.reply(en128_estado(c[1]), "TAREAS")
    elif c[0] == "todas":
        en128_stop()
        J.reply("Cancelé todas las tareas. Lo que ya estaba guardado queda.", "TAREAS")
    elif c[0] == "cual":
        J.reply(f"¿Cuál quieres {c[1]}? " + en128_estado(), "TAREAS")
    elif c[0] == "cancela":
        J.reply(f"Cancelé la tarea {c[1]}. Si ya había guardado algo, queda." if en128_cancel(c[1]) else f"La tarea {c[1]} no está andando.", "TAREAS")
    else:
        J.reply(en128_cambiar(c[1], c[2]), "TAREAS")
    return True


@J.socketio.on("encargo_cancelar")
def handle_encargo_cancelar(data=None):
    try:
        return {"ok": en128_cancel(int((data or {}).get("n")))}
    except (TypeError, ValueError):
        return {"ok": False}


def en128_live(args):
    """La herramienta de la conversación en vivo: «encargar_tareas»."""
    ords = EN.partir(str(args.get("tareas") or "")[:1500])
    return {"result": en128_encargar(ords)} if ords else {"error": "No llegó ninguna tarea."}


__all__ = ["en128", "EncargoCancelado", "en128_vivos", "en128_check", "en128_take", "en128_child", "en128_jobs", "en128_add", "en128_cancel", "en128_stop", "en128_encargar", "en128_cambiar",
           "en128_estado", "encargos128_voice", "handle_encargo_cancelar", "en128_live"]
