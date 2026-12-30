"""12.159: cristal translúcido de verdad: detrás de cada ventana de Jarvis se ve tu fondo de escritorio, difuminado, y se queda quieto cuando la mueves
(como el material de Windows 11). La imagen se hace aquí, solo la ve este equipo y no sale a internet. La lógica está en cristal.py; lo que se
mueve, en static/js/cristal.js y static/css/cristal.css.
"""
import io
import os
import threading

import cristal as CR
from nucleo import J

cr159 = {"k": None, "jpg": b"", "err": ""}
_cr_lock159 = threading.Lock()


def _cr_lee159():
    """(ruta del fondo, estilo, color de detrás, (ancho, alto) de la pantalla) o None."""
    if not J.IS_WIN:
        return None
    ruta = J._wall96_get_current()
    if not ruta or not os.path.isfile(ruta):
        return None
    import ctypes
    import winreg
    u, estilo, color = ctypes.windll.user32, "10", (8, 12, 31)
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as k:
            estilo = str(winreg.QueryValueEx(k, "WallpaperStyle")[0])
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Colors") as k:
            color = tuple(int(x) for x in str(winreg.QueryValueEx(k, "Background")[0]).split()[:3])
    except (OSError, ValueError):
        pass
    return ruta, estilo, color if len(color) == 3 else (8, 12, 31), (u.GetSystemMetrics(0) or 1920, u.GetSystemMetrics(1) or 1080)


def cr159_marca():
    """Cambia cuando cambias el fondo. "" si no hay o está apagado."""
    if J.settings.get("look") != "stark" or not J.settings.get("glass_desktop", True):
        return ""
    try:
        d = J._cr_lee159()
        return f"{abs(hash((d, os.path.getmtime(d[0]))))}" if d else ""
    except OSError:
        return ""


def cr159_jpg():
    k = cr159_marca()
    if not k:
        return b""
    with _cr_lock159:
        if cr159["k"] != k:
            from PIL import Image
            cr159.update(k=k, jpg=b"")
            try:
                ruta, estilo, color, (pw, ph) = J._cr_lee159()
                with Image.open(ruta) as im:
                    im.draft("RGB", (1920, 1920))
                    out = CR.vidrio(CR.acomoda(im, pw, ph, estilo, color))
                b = io.BytesIO()
                out.save(b, "JPEG", quality=88)
                cr159["jpg"] = b.getvalue()
            except Exception as e:                          # noqa: BLE001  (un formato que no se puede leer: quedan las luces de siempre)
                cr159["err"] = str(e)[:120]
                J.log_terminal(f"No pude usar tu fondo de escritorio en el cristal: {cr159['err']}", "AVISO")
        return cr159["jpg"]


def _cr_local159():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


@J.app.route("/cristal159")
def cr159_info():
    _cr_local159()
    return {"fondo": cr159_marca(), "nivel": int(J.settings.get("glass_level", 60)), "fx": J.settings.get("glass_fx", "auto"), "look": J.settings.get("look", "")}


@J.app.route("/cristal159/fondo.jpg")
def cr159_fondo():
    from flask import Response, abort
    _cr_local159()
    b = cr159_jpg()
    if not b:
        abort(404)
    return Response(b, mimetype="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


def cristal159_voice(text, t):
    o = CR.orden(text)
    if not o:
        return False
    if o[0] == "nivel":
        n = max(0, min(100, int(J.settings.get("glass_level", 60)) + o[1]))
        J.apply_settings({"glass_level": n, **({"look": "stark"} if o[1] > 0 else {})})
        msg = f"Listo, el cristal quedó en {n} de 100." + (" No da más." if n in (0, 100) else "")
    else:
        J.apply_settings({"glass_desktop": o[1]})
        msg = "Listo, se ve tu fondo de escritorio detrás del cristal." if o[1] else "Listo, el cristal queda con las luces de color, sin tu fondo de escritorio."
    J.socketio.emit("settings_updated", J.public_settings())
    J.reply(msg, "ESTILO")
    return True


__all__ = ["cr159", "_cr_lee159", "cr159_marca", "cr159_jpg", "cr159_info", "cr159_fondo", "cristal159_voice"]
