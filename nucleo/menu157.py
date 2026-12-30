"""12.157: copiar y pegar con el clic derecho en las ventanas de Jarvis (la ventana propia no trae ese menú).

El menú lo dibuja static/js/menu157.js; aquí solo se lee o se escribe el portapapeles, y únicamente para las ventanas de Jarvis en
este equipo. No se guarda ni se registra lo que tenga. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import io

import skills
from nucleo import J

MAX_TXT157 = 200000


def _de_jarvis157(request):
    """Solo una ventana de Jarvis en este equipo: ni otra página web, ni el celular, ni con el candado puesto."""
    aqui = {f"127.0.0.1:{J.PORT}", f"localhost:{J.PORT}"}
    org = request.headers.get("Origin", "")
    return (request.remote_addr in ("127.0.0.1", "::1") and request.host in aqui and request.headers.get("X-Jarvis") == "1"
            and (not org or org.split("://", 1)[-1] in aqui) and not J.lk_locked())


def _imagen157():
    """Una captura copiada → data URL, o ""."""
    try:
        from PIL import ImageGrab
        im = ImageGrab.grabclipboard()
        if im is None or isinstance(im, list):
            return ""
        im.thumbnail((2400, 2400))
        b = io.BytesIO()
        im.convert("RGB").save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    except Exception:                                   # noqa: BLE001
        return ""


@J.app.route("/portapapeles", methods=["POST"])
def menu157_clip():
    from flask import abort, request
    if not _de_jarvis157(request):
        abort(403)
    d = request.get_json(silent=True) or {}
    if skills.pyperclip is None:
        return {"ok": False, "msg": "No puedo usar el portapapeles en este equipo."}
    try:
        if "copiar" in d:
            skills.pyperclip.copy(str(d["copiar"])[:MAX_TXT157])
            return {"ok": True}
        t = str(skills.pyperclip.paste() or "")[:MAX_TXT157]
    except Exception:                                   # noqa: BLE001
        return {"ok": False, "msg": "Windows no me dejó leer el portapapeles. Prueba con Ctrl+V."}
    return {"ok": True, "texto": t, "imagen": "" if t or not d.get("imagen") else _imagen157()}


__all__ = ["menu157_clip"]
