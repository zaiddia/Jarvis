"""12.161: vigilante de los errores de Windows. Lee el Visor de eventos (solo lectura, sin administrador) y avisa lo que de verdad importa.

La lógica está en visorwin.py. No arregla nada solo: abre la herramienta de Windows o copia la orden, y tú decides.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import json
import os
import subprocess
import threading
import time

import visorwin as V
from nucleo import J

vi161 = {"grupos": [], "t": 0.0, "horas": 0, "error": ""}
_O161vi = "ERRORES DE WINDOWS"
_lk161vi = threading.Lock()


def vi161_lee(horas=168, fuerza=False):
    """Los errores agrupados de las últimas horas. RuntimeError si no se pudo leer."""
    if not J.IS_WIN:
        raise RuntimeError("esto solo funciona en Windows")
    with _lk161vi:
        if not fuerza and vi161["horas"] == horas and time.time() - vi161["t"] < 600:
            return vi161["grupos"]
        code, out = J._pc_ps(V.script(horas), 90)
        txt = next((x for x in reversed(str(out).strip().splitlines()) if x.startswith(("[", "{"))), "")
        try:
            g = V.junta(json.loads(txt or "[]"))
        except ValueError:
            g = None
        if g is None or (code != 0 and not txt):
            raise RuntimeError("Windows no me dejó leer el Visor de eventos")
        vi161.update(grupos=g, t=time.time(), horas=horas)
        return g


def _vistos161vi(nuevo=None):
    p = os.path.join(J.CONFIG_DIR, "visor.json")
    if nuevo is not None:
        try:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(nuevo, f, ensure_ascii=False)
        except OSError:
            pass
        return nuevo
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def vi161_tick():
    """Una pasada: avisa lo nuevo y lo anota. La primera vez solo toma nota, para no soltar errores viejos."""
    if not J.settings["win_errors"] or not J.IS_WIN:
        return []
    g = vi161_lee(72, True)
    v = _vistos161vi()
    nuevos = [] if v is None else V.nuevos(g, v)
    v = {k: x for k, x in (v or {}).items() if x > (datetime.datetime.now() - datetime.timedelta(days=60)).isoformat()}
    v.update({y["k"]: y["ultimo"] for y in g if y["peso"] >= 2})
    _vistos161vi(v)
    for y in nuevos[:3]:
        txt = f"Windows anotó un error: {y['titulo']} ({V.cuando(y['ultimo'])}). {y['haz']}"
        if y["peso"] == 3:
            J.notify(txt + " Di «revisa los errores de Windows» para ver el detalle.", _O161vi)
        else:
            J.notice_add(txt, "aviso", _O161vi)
    return nuevos


def vi161_inicio():
    if not J.IS_WIN or os.environ.get("JARVIS_PRUEBAS"):
        return

    def bucle():
        time.sleep(300)
        while True:
            try:
                vi161_tick()
            except Exception as e:                           # noqa: BLE001  (se intenta en la próxima vuelta)
                J.log_terminal(f"Errores de Windows: {str(e)[:120]}", "AVISO")
            time.sleep(6 * 3600)
    threading.Thread(target=bucle, daemon=True, name="visor161").start()


def visor161_voice(text, t):
    o = V.orden(text)
    if not o:
        return False
    k, d = o
    if k == "vigila":
        J.apply_settings({"win_errors": d})
        J.socketio.emit("settings_updated", J.public_settings())
        J.reply("Listo: reviso los errores de Windows cada seis horas y te aviso solo de los importantes." if d else "Listo, ya no te aviso de los errores de Windows. Cuando quieras, pídeme que los revise.", _O161vi)
        return True
    if not J.IS_WIN:
        J.reply("Los errores de Windows solo los puedo leer en Windows.", _O161vi)
        return True
    if k == "explica":
        imp = [y for y in vi161["grupos"] if y["peso"] >= 1]
        if not imp:
            J.reply("Primero dime «revisa los errores de Windows» y luego te explico el que quieras.", _O161vi)
        elif not 1 <= d <= len(imp):
            J.reply(f"Solo tengo {len(imp)}. Dime un número de esos.", _O161vi)
        else:
            vi161_explica(imp[d - 1])
        return True
    J.reply("Leo lo que Windows anotó…", _O161vi)

    def work():
        try:
            g = vi161_lee(d, True)
        except RuntimeError as e:
            J.notify(f"No pude: {e}.", _O161vi)
            return
        J.notify(V.cuenta(g, d) + (" Di «explícame el error 1» para saber más." if any(y["peso"] >= 2 for y in g) else ""), _O161vi)
        if any(y["peso"] >= 2 for y in g):
            J.open_pc_page()
    J.start_job("Revisando los errores de Windows", work, "visor161")
    return True


def vi161_explica(y):
    def work():
        txt = ""
        if J.state.get("ai") == "ok":
            try:
                txt = J.ai_chat([{"role": "user", "content": V.prompt(y)}], max_tokens=500).strip()
            except J.AIError as e:
                J.log_terminal(f"Errores de Windows: {e}", "AVISO")
        J.notify(f"**{y['titulo']}**. " + (txt or f"{y['que']} {y['haz']}"), _O161vi)
    J.start_job("Explicando el error", work, "visor161-ia")


@J.socketio.on("visor161")
def handle_visor161(data=None):
    """Lo que usa el Médico del PC."""
    d = data if isinstance(data, dict) else {}
    if J.lk_locked():
        return {"ok": False, "msg": "Jarvis tiene el candado puesto.", "grupos": []}
    a = str(d.get("a") or "")
    y = next((x for x in vi161["grupos"] if x["k"] == d.get("k")), None)
    if a == "explica" and y:
        vi161_explica(y)
        return {"ok": True, "msg": "Te lo explico en el chat."}
    if a == "chkdsk":
        return {"ok": True, "copia": "chkdsk C: /scan", "msg": "Copié «chkdsk C: /scan». Abre «Símbolo del sistema» como administrador, pégala y pulsa Entrar: revisa el disco sin reiniciar."}
    if a == "memoria" and J.IS_WIN:
        try:
            subprocess.Popen([os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "mdsched.exe")])      # Windows pregunta si reinicia
            return {"ok": True, "msg": "Te abrí el Diagnóstico de memoria de Windows. Guarda tu trabajo antes de reiniciar."}
        except OSError as e:
            return {"ok": False, "msg": f"No pude abrirlo: {e}"}
    if a == "copia":
        try:
            return {"ok": True, "msg": f"Guardé una copia de los datos de Jarvis: {J.make_backup('manual')['name']}. Tus demás archivos cópialos a una USB o a la nube."}
        except Exception as e:                               # noqa: BLE001
            return {"ok": False, "msg": f"No pude guardar la copia: {e}"}
    if a:
        return {"ok": False, "msg": "Eso no lo puedo hacer desde aquí."}
    try:
        g = vi161_lee(168, bool(d.get("fuerza")))
    except RuntimeError as e:
        return {"ok": False, "msg": str(e)[:1].upper() + str(e)[1:] + ".", "grupos": []}
    return {"ok": True, "grupos": [dict(x, cuando=V.cuando(x["ultimo"])) for x in g if x["peso"] >= 1][:20], "otros": sum(x["veces"] for x in g if x["peso"] == 0), "vigila": J.settings["win_errors"]}


__all__ = ["vi161", "vi161_inicio", "vi161_lee", "vi161_tick", "visor161_voice", "handle_visor161"]
