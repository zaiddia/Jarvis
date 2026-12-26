"""12.132: buscar dentro de tus archivos: «¿en qué documento hablé de la salida al museo?».

Solo en las carpetas que autorices, sin internet y sin IA: el índice queda en este equipo y se actualiza con lo que cambió. «¿En qué carpetas
buscas?», «deja de buscar en la carpeta X» y «borra el índice» lo manejan. La lógica está en indice.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import json
import os
import threading
import time

import adjuntos
import indice as IX
from nucleo import J

ix132 = {"on": False, "t": 0.0, "faltan": 0, "stop": False}
_ix_lock132 = threading.Lock()


def _ix_cfg132():
    return os.path.join(J.CONFIG_DIR, "indice.json")


def ix132_db():
    return os.path.join(J.CONFIG_DIR, "indice.db")


def ix132_folders():
    try:
        with open(_ix_cfg132(), encoding="utf-8") as f:
            return [c for c in json.load(f).get("carpetas", []) if isinstance(c, str) and os.path.isdir(c)]
    except (OSError, ValueError, AttributeError):
        return []


def _ix_save132(cs):
    os.makedirs(J.CONFIG_DIR, exist_ok=True)
    with open(_ix_cfg132(), "w", encoding="utf-8") as f:
        json.dump({"carpetas": cs}, f, ensure_ascii=False)


def _ix_leer132(p):
    return adjuntos.text_of({"ruta": p, "tipo": adjuntos.kind_of(p), "nombre": os.path.basename(p)}, IX.MAX_TEXTO)


def ix132_update(seg=0):
    """→ el resultado, o None si ya se está actualizando."""
    if not _ix_lock132.acquire(blocking=False):
        return None
    ix132.update(on=True, stop=False)
    try:
        r = IX.actualizar(ix132_db(), ix132_folders(), _ix_leer132, para=lambda: ix132["stop"] or J.alto124["on"], seg=seg)
        ix132.update(t=time.time(), faltan=r["faltan"])
        return r
    finally:
        ix132["on"] = False
        _ix_lock132.release()


def ix132_refresh():
    """Al rato de arrancar y cuando buscas: al día, sin estorbar."""
    if ix132_folders() and not ix132["on"]:
        threading.Thread(target=ix132_update, daemon=True, name="indice").start()


def ix132_search(q, limite=5):
    if time.time() - ix132["t"] > 120:
        ix132_update(seg=3)
        if ix132["faltan"]:
            ix132_refresh()
    return IX.buscar(ix132_db(), q, ix132_folders(), limite)


def _ix_dir132(nombre):
    if os.path.isabs(nombre) and os.path.isdir(nombre):
        return nombre
    n = IX.norm(nombre)
    if n in ("descargas", "escritorio"):
        return J.or131_folder(n)
    if n in ("documentos", "mis documentos"):
        return next((f for f in J.ar124_folders() if IX.norm(os.path.basename(f)) in ("documents", "documentos")), "")
    return J.pr132_dir(nombre)


def _ix_autorizar132(carpetas, despues=None):
    """Pide el permiso y, con tu «sí», lee la carpeta en segundo plano."""
    noms = " y ".join(os.path.basename(c.rstrip("\\/")) or c for c in carpetas)

    def ok():
        _ix_save132([c for c in ix132_folders() if not IX.dentro(c, carpetas)] + list(carpetas))
        J.reply(f"Leo {noms} una vez y te aviso cuando pueda buscar ahí.", "ARCHIVOS")

        def work():
            r = ix132_update()
            while r is None:                            # había otra actualización andando
                time.sleep(0.3)
                r = ix132_update()
            J.notify(f"Listo: ya puedo buscar dentro de {r['total']} documentos de {noms}." + (f" {despues()}" if despues else ""), "ARCHIVOS")
        J.start_job(f"Leyendo {noms} para buscar", work, "indice")
    J.request_approval("indice", f"Leer por dentro los documentos de {noms} para poder buscar en ellos", "\n".join(carpetas) + "\nEl texto queda en un índice en este equipo; no sale a internet.",
                       on_ok=ok, on_no=lambda: J.reply("Vale, no los leo.", "ARCHIVOS"), ttl=900,
                       say=f"Para eso tengo que leer por dentro los documentos de {noms}. El índice queda en este equipo y no sale a internet. ¿Lo hago? Di «sí» o «no».")


def _ix_responder132(q):
    hs = ix132_search(q)
    if not hs:
        return f"No encontré nada sobre «{q}» dentro de tus documentos." + (f" Todavía me faltan {ix132['faltan']} por leer." if ix132["faltan"] else "")
    J.ar124.update(hits=[h["path"] for h in hs], t=time.time())      # «abre el segundo»
    f = lambda h: datetime.date.fromtimestamp(h["t"]).strftime("%d/%m/%Y")      # noqa: E731
    J.show("\n".join(f"{i}. **{h['nombre']}** · {f(h)} · {os.path.basename(os.path.dirname(h['path']))}\n   {h['trozo']}" for i, h in enumerate(hs, 1)), "ARCHIVOS")
    return (f"Está en «{hs[0]['nombre']}»" + (f" y en {len(hs) - 1} más" if len(hs) > 1 else "") + ". Te dejé " + ("la lista" if len(hs) > 1 else "el pedazo") + " en el chat; di «abre el primero» para verlo." +
            (f" Aún me faltan {ix132['faltan']} documentos por leer." if ix132["faltan"] else ""))


def indice132_voice(text, t):
    o = IX.orden(text)
    if not o or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    if o[0] == "busca":
        if ix132_folders():
            J.reply(_ix_responder132(o[1]), "ARCHIVOS")
            return True
        d = _ix_dir132("documentos")
        if not d:
            return False
        _ix_autorizar132([d], lambda: _ix_responder132(o[1]))
    elif o[0] == "autoriza":
        d = _ix_dir132(o[1])
        if not d:
            J.reply(f"No encuentro la carpeta «{o[1]}».", "ARCHIVOS")
        elif IX.dentro(d, ix132_folders()):
            J.reply("Esa carpeta ya la tenía.", "ARCHIVOS")
        else:
            _ix_autorizar132([d])
    elif o[0] == "cuales":
        cs = ix132_folders()
        J.reply(f"Busco dentro de {IX.cuantos(ix132_db())} documentos de " + ", ".join(os.path.basename(c) for c in cs) + "." + (f" Me faltan {ix132['faltan']} por leer." if ix132["faltan"] else "") if cs else
                "En ninguna todavía. Di «autoriza la carpeta Documentos para buscar».", "ARCHIVOS")
    elif o[0] == "quita":
        cs = ix132_folders()
        quedan = [c for c in cs if IX.norm(os.path.basename(c)) != o[1] and c != _ix_dir132(o[1])]
        if len(quedan) == len(cs):
            J.reply("Esa carpeta no la tenía autorizada.", "ARCHIVOS")
        else:
            ix132["stop"] = True
            _ix_save132(quedan)
            with _ix_lock132:
                IX.quitar(ix132_db(), quedan)
            J.reply("Listo: olvidé lo que leí de esa carpeta y no busco más ahí.", "ARCHIVOS")
    else:
        ix132["stop"] = True
        with _ix_lock132:
            _ix_save132([])
            for x in ("", "-journal", "-wal", "-shm"):
                try:
                    os.remove(ix132_db() + x)
                except OSError:
                    pass
        J.reply("Borré el índice y ya no busco dentro de ninguna carpeta. Tus archivos siguen igual.", "ARCHIVOS")
    return True


__all__ = ["ix132", "ix132_db", "ix132_folders", "ix132_update", "ix132_refresh", "ix132_search", "indice132_voice"]
