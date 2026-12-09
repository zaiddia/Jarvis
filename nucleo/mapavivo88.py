"""12.88: el mapa de Jarvis en vivo.

«Jarvis, muéstrame el mapa en vivo» abre una página con todas las piezas de Jarvis como burbujas. Mientras la
página está abierta, cada orden que usted da enciende las piezas que trabajan en ella (y el camino entre ellas).
Con la página cerrada no se registra nada: cada punto de control solo mira una hora y sigue.
Todo es local: las rutas solo responden en este equipo (127.0.0.1).
"""
import os
import re
import sys
import threading
import time
from collections import deque

from nucleo import J
import mapavivo as MV

mv88 = {"seen": 0.0, "seq": 0, "order": 0, "events": deque(maxlen=400), "data": None, "known": frozenset(),
        "count": {}, "lock": threading.Lock(), "ui": {"win": None}}

_MV_ACTIVE_S = 12          # la página pregunta cada ~0,7 s; si deja de preguntar 12 s, se considera cerrada


def mv_data():
    """Los datos del mapa: del código si está (versión en proyecto), si no los que vienen con el programa."""
    if mv88["data"] is not None:
        return mv88["data"]
    data = None
    root = os.path.dirname(os.path.abspath(J.__file__)) if getattr(J, "__file__", None) else ""
    if root and os.path.isfile(os.path.join(root, "nucleo", "__init__.py")) and os.path.isfile(os.path.join(root, "jarvis.py")):
        try:
            data = MV.build(root, J.VERSION)
        except Exception as e:                              # noqa: BLE001
            J.note_error("MAPA", e)
            data = None
    if data is None:
        try:
            import json
            with open(J.get_resource_path(os.path.join("static", "mapa", "datos.json")), encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as e:                              # noqa: BLE001
            J.note_error("MAPA", e)
            data = {"areas": [], "modules": [], "edges": [], "stats": {}}
    mv88["data"] = data
    mv88["known"] = frozenset(m["id"] for m in data.get("modules", []))
    return data


def mv_active():
    return time.time() - mv88["seen"] < _MV_ACTIVE_S


def mv_pulse(kind, text=""):
    """Punto de control: si el mapa está abierto, anota qué piezas están trabajando ahora. Si no, no hace nada."""
    if not mv_active():
        return
    try:
        if not mv88["known"]:
            mv_data()
        mods = MV.trace(sys._getframe(1), mv88["known"])
        if not mods:
            return
        with mv88["lock"]:
            if kind == "orden" or time.time() - mv88.get("order_t", 0) > 20:   # algo que Jarvis hace por su cuenta
                mv88["order"] += 1
            if kind == "orden":
                mv88["order_t"] = time.time()
            mv88["seq"] += 1
            for m in mods:
                mv88["count"][m] = mv88["count"].get(m, 0) + 1
            mv88["events"].append({"seq": mv88["seq"], "t": round(time.time(), 2), "kind": kind, "order": mv88["order"],
                                   "mods": mods, "text": re.sub(r"\s+", " ", str(text or ""))[:140]})
    except Exception:                                       # noqa: BLE001  (el mapa nunca debe estorbar a Jarvis)
        pass


def mv_events(since=0):
    mv88["seen"] = time.time()
    with mv88["lock"]:
        evs = [e for e in mv88["events"] if e["seq"] > since]
        return {"seq": mv88["seq"], "events": evs[-120:], "count": dict(mv88["count"])}


def _mv_local():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


@J.app.route("/mapa-vivo")
def mv_page():
    from flask import render_template
    _mv_local()
    mv88["seen"] = time.time()
    return render_template("mapavivo88.html", version=J.VERSION)


@J.app.route("/mapa-vivo/datos")
def mv_api_data():
    from flask import jsonify
    _mv_local()
    mv88["seen"] = time.time()
    return jsonify(mv_data())


@J.app.route("/mapa-vivo/eventos")
def mv_api_events():
    from flask import jsonify, request
    _mv_local()
    try:
        since = int(request.args.get("desde", "0"))
    except ValueError:
        since = 0
    return jsonify(mv_events(since))


_MV_OPEN = re.compile(r"^(?:jarvis\s+)?(?:(?:muestrame|muestra|abre|abreme|ensename|pon|ver|quiero ver)\s+)?(?:el\s+)?mapa\s+"
                      r"(?:en vivo|vivo|de jarvis|de tus piezas|de tus nodos|del asistente)$"
                      r"|^(?:muestrame|muestra|abre|abreme|ensename)\s+el\s+mapa\s+de$"   # «…el mapa de Jarvis»: el nombre ya se quitó
                      r"|^(?:jarvis\s+)?(?:muestrame\s+)?como (?:funcionas|trabajas) por dentro$"
                      r"|^(?:jarvis\s+)?(?:muestrame\s+)?(?:tus nodos|tus piezas) (?:en vivo|trabajando|funcionando)$")


def mv_open():
    mv_data()
    mv88["seen"] = time.time()                              # desde ya, para no perder la primera orden
    J._open_page("/mapa-vivo", "Mapa en vivo", mv88["ui"])


def mapavivo88_voice(text, t):
    if not _MV_OPEN.match(t):
        return False
    mv_open()
    J.reply("Abro el mapa en vivo. Mientras esté abierto, verá encenderse las piezas que trabajan en cada cosa que me pida.")
    return True


__all__ = ["mv88", "mv_data", "mv_active", "mv_pulse", "mv_events", "mv_page", "mv_api_data", "mv_api_events", "mv_open",
           "mapavivo88_voice"]
