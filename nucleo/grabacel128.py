"""12.128: lo que grabas con la app del celular (una clase, una reunión) llega al PC y se vuelve texto o acta.

Llega por partes dentro del sobre cifrado; si se corta la wifi, sigue desde donde iba. El celular pregunta después y recibe el resultado.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import os
import re
import threading
import time

import datos
from nucleo import J

gc128 = {"path": None, "items": None}
_gc_lock128 = threading.RLock()
_gc_turno128 = threading.Lock()
MAX_GC128 = 150_000_000


def _gc_items128():
    if gc128["items"] is None:
        gc128["path"] = os.path.join(J.CONFIG_DIR, "celular_grabaciones.json")
        try:
            d = datos.read_json(gc128["path"])
        except Exception:                               # noqa: BLE001
            d = None
        gc128["items"] = d if isinstance(d, dict) else {}
        for x in gc128["items"].values():
            if x.get("estado") == "procesando":         # Jarvis se cerró a mitad: el celular la vuelve a mandar a procesar
                x["estado"] = "completa"
    return gc128["items"]


def _gc_save128():
    its = _gc_items128()
    for k in sorted(its, key=lambda k: its[k]["t"])[:-40]:
        its.pop(k)
    try:
        datos.write_json(gc128["path"], its)
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Grabaciones del celular: no pude guardar el registro ({e}).", "AVISO")


def _gc_file128(uid):
    return os.path.join(J.gr128_dir(), f"celular-{uid}.m4a")


def _gc_pesa128(p):
    try:                                                 # 12.140: sin preguntar antes si existe: al terminar se borra en otro hilo
        return os.path.getsize(p)
    except OSError:
        return 0


def _gc_run128(uid):
    with _gc_turno128:                                  # una a la vez: el texto sale de tr_last
        _gc_uno128(uid)


def _gc_uno128(uid):
    x = _gc_items128()[uid]
    J.tr_last.update(text="", notes="", path="")
    p = _gc_file128(uid)
    fallo = ""
    try:
        dst = J.media_run({"nombre": x["nombre"] + ".m4a", "ruta": p, "tipo": "audio"}, with_minutes=x["modo"] == "acta")
        txt = J.tr_last["notes"] or J.tr_last["text"]
        x.update(estado="lista", texto=txt[:20000], archivo=os.path.basename(dst or ""))
    except Exception as e:                              # noqa: BLE001
        fallo = str(getattr(e, "why", "") or e)[:300]
        x.update(estado="falló", texto=fallo)
        J.notify(f"No pude con la grabación del celular «{x['nombre']}»: {fallo}.", "GRABACIÓN")
    if not fallo or "ninguna voz" in fallo:
        try:
            os.remove(p)
        except OSError:
            pass
    with _gc_lock128:
        _gc_save128()


def gc128_recibe(b):
    """b: {"id", "accion": "parte|estado", …} → {"ok", "estado", "bytes", "texto", "motivo"}."""
    uid = re.sub(r"[^\w-]", "", str(b.get("id") or ""))[:40]
    if not uid:
        return {"ok": False, "motivo": "La grabación llegó sin nombre."}
    if J.alto124["on"]:
        return {"ok": False, "motivo": "Jarvis está en parada de emergencia en el PC."}
    with _gc_lock128:
        its = _gc_items128()
        x = its.get(uid)
        p = _gc_file128(uid)
        hay = _gc_pesa128(p)
        if b.get("accion") == "estado":
            if x is None:
                return {"ok": True, "estado": "nueva", "bytes": 0}
            return {"ok": True, "estado": x["estado"], "bytes": hay, "texto": x.get("texto", ""), "archivo": x.get("archivo", "")}
        try:
            total, desde, raw = int(b["total"]), int(b["desde"]), base64.b64decode(b.get("datos") or "")
        except (KeyError, TypeError, ValueError):
            return {"ok": False, "motivo": "Esa parte llegó dañada."}
        if not 0 < total <= MAX_GC128:
            return {"ok": False, "motivo": "La grabación es demasiado grande."}
        if x and x["estado"] in ("procesando", "lista"):
            return {"ok": True, "estado": x["estado"], "bytes": total}
        if x is None or x["estado"] == "falló" and desde == 0 and hay < total:
            nombre = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(b.get("nombre") or "Grabación del celular")).strip()[:80] or "Grabación del celular"
            x = its[uid] = {"nombre": nombre, "modo": "texto" if b.get("modo") == "texto" else "acta", "estado": "llegando", "t": time.time(), "texto": ""}
        if desde != hay:                                 # se había cortado: que siga desde donde va
            if hay < total:
                return {"ok": True, "estado": "llegando", "bytes": hay}
        elif raw:
            with open(p, "ab") as f:
                f.write(raw[:total - hay])
            hay = os.path.getsize(p)
        if hay < total:
            x["estado"] = "llegando"
            return {"ok": True, "estado": "llegando", "bytes": hay}
        x.update(estado="procesando", texto="")
        _gc_save128()
    J.log_terminal(f"Llegó del celular la grabación «{x['nombre']}» ({total // 1024} KB).", "GRABACIÓN")
    J.start_job(f"Grabación del celular: {x['nombre'][:40]}", lambda: _gc_run128(uid), "grabacion")
    return {"ok": True, "estado": "procesando", "bytes": total}


__all__ = ["gc128", "gc128_recibe"]
