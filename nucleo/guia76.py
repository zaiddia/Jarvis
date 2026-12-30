"""12.76: la guía visual. «¿Dónde le doy clic para …?» · «muéstrame dónde está …» · «señálame dónde …».

Jarvis toma UNA captura en ese momento (nunca de una ventana privada: contraseñas, bancos, pagos), la IA con visión
dice dónde está lo que buscas, y Jarvis lo marca con un círculo y una flecha en una ventana aparte, con los pasos que
siguen. El clic lo haces tú: Jarvis nunca mueve el ratón ni escribe.
La lógica pura está en guiavisual.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import tempfile
import uuid

import guiavisual as GV
from nucleo import J

gv76 = {"last": None}

_GV = re.compile(r"^(?:jarvis\s+)?(?:(?:en )?donde (?:le )?(?:doy|hago|debo dar|tengo que dar|debo hacer|tengo que hacer) (?:clic|click|clik)"
                 r"(?: para| si quiero)?|(?:muestrame|ensename|senalame|marcame) (?:en (?:la )?pantalla )?(?:donde|en donde) "
                 r"(?:esta|queda|se (?:hace|pone|cambia|encuentra|abre)|(?:le )?(?:doy|hago) clic(?: para)?)|como (?:llego|encuentro)"
                 r" (?:a|el|la) .{2,40} en (?:la )?pantalla)\s*(.{2,200}?)\??$")


def gv_find(goal):
    """Captura, pregunta a la IA y dibuja la marca. → dict con imagen (ruta), encontrado, que, pasos, nota."""
    if J.skills.pyautogui is None:
        raise ValueError("para ver la pantalla necesito la librería pyautogui")
    cfg, err = J._vision_cfg()
    if not cfg:
        raise ValueError(err)
    title = J._foreground_title()
    if title and J.SENSITIVE_TITLES.search(title):
        raise ValueError("esa ventana parece privada (contraseñas, banco o pagos), así que no la voy a capturar")
    path, img = J._capture_screen(hide_hud=True, max_w=1600)
    try:
        raw = "".join(J._vision_chunks(cfg, GV.prompt(goal), path))
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    r = GV.parse(raw)
    out = os.path.join(tempfile.gettempdir(), f"jarvis_guia_{uuid.uuid4().hex[:8]}.png")
    (GV.draw(img, r["x"], r["y"], r["que"]) if r["encontrado"] else img.convert("RGB")).save(out)
    r["imagen"] = out
    r["meta"] = goal
    gv76["last"] = r
    return r


def gv_text(r):
    if r["encontrado"]:
        msg = f"Te lo marqué en rojo: {r['que'] or 'ahí'}. El clic lo das tú."
        if r["pasos"]:
            msg += " Después: " + "; ".join(r["pasos"][:3]) + "."
        return msg
    return "No lo veo en la pantalla ahora mismo." + (f" {r['nota']}" if r["nota"] else " Abre primero el programa o la ventana donde está y pregúntame otra vez.")


@J.app.route("/guia76")
def gv_page():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    r = gv76["last"]
    if not r:
        abort(404)
    from html import escape
    steps = "".join(f"<li>{escape(p)}</li>" for p in r["pasos"])
    return (f"<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><title>Guía visual</title><style>body{{margin:0;background:#111;"
            f"color:#eee;font:16px system-ui}}header{{padding:10px 16px}}img{{max-width:100%;display:block;margin:auto}}</style></head><body>"
            f"<header><b>Para: {escape(r['meta'])}</b> — {escape(gv_text(r))}<ol>{steps}</ol></header>"
            f"<img src='/guia76/img?{uuid.uuid4().hex[:6]}' alt='captura con la marca'></body></html>")


@J.app.route("/guia76/img")
def gv_img():
    from flask import abort, request, send_file
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    r = gv76["last"]
    if not r or not os.path.exists(r["imagen"]):
        abort(404)
    return send_file(r["imagen"], mimetype="image/png")


def guia76_voice(text, t):
    m = _GV.match(t)
    if not m:
        return False
    goal = (m.group(1) or "").strip()
    if len(goal) < 2:
        J.reply("¿Qué quieres hacer? Por ejemplo: «¿dónde le doy clic para guardar como PDF?».", "GUÍA")
        return True
    if J.donde158(goal):                              # 12.158: el círculo sale sobre tu propia pantalla
        return True
    J.reply("Miro tu pantalla y te lo marco…", "GUÍA")

    def work():
        try:
            r = J.gv_find(goal)
            J.open_window("/guia76", "Guía visual")
            msg = J.gv_text(r)
        except J.AIError as e:
            msg = J.ai_error_reply(e)
        except Exception as e:
            msg = f"No pude: {str(e)[:160]}"
        J.notify(msg, "GUÍA")
    J.start_job("Buscando dónde hacer clic", work, "guia")
    return True


__all__ = ["gv76", "gv_find", "gv_img", "gv_page", "gv_text", "guia76_voice", "_GV"]
