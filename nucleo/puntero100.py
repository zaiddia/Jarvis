"""12.100: el puntero que mira (lógica pura en puntero.py).

Usted pone el mouse sobre algo y dice «Jarvis, ¿qué es esto?», «explícame esto», «tradúceme esto», «resume esto»,
«corrige esto», «qué dice aquí», «hazme una gráfica con esta tabla» o «¿cuánto es esto en pesos?». También con
Ctrl+Alt+P: Jarvis mira en ese instante y escucha la pregunta (si no dice nada, explica qué es). El atajo se puede poner
en un botón del mouse con el programa del mouse.

Jarvis solo MIRA: lee dónde está el puntero y toma la imagen de ese pedazo de pantalla. Nunca mueve el mouse, no hace
clic ni escribe. No mira ventanas privadas (contraseñas, bancos, pagos).
"""
import os
import secrets
import tempfile
import threading
import time
import uuid

import adjuntos
from nucleo import J
import puntero as PT

_PT_O = "PUNTERO"
pt100 = {"pending": None, "charts": {}, "busy": False}


# ──────────────────────────────────────────────── mirar alrededor del puntero (Windows)
def _pt_cursor():
    import ctypes
    from ctypes import wintypes
    p = wintypes.POINT()
    u = ctypes.windll.user32
    fn = getattr(u, "GetPhysicalCursorPos", None) or u.GetCursorPos      # en píxeles reales, como la captura
    if not fn(ctypes.byref(p)):
        raise OSError("no pude leer dónde está el puntero")
    return p.x, p.y


def _pt_virtual():
    import ctypes
    m = ctypes.windll.user32.GetSystemMetrics
    return m(76), m(77), m(78) or m(0), m(79) or m(1)        # escritorio con todos los monitores


def _pt_title_at(x, y):
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    pt = wintypes.POINT(x, y)
    fn = getattr(u, "WindowFromPhysicalPoint", None) or u.WindowFromPoint
    hwnd = fn(pt)
    if not hwnd:
        return ""
    root = u.GetAncestor(hwnd, 2) or hwnd                     # GA_ROOT: la ventana principal
    buf = ctypes.create_unicode_buffer(512)
    u.GetWindowTextW(root, buf, 512)
    return buf.value


def _pt_hide_overlays(hidden):
    """El HUD y el orbe flotante (que sigue al puntero) no deben salir en la imagen."""
    J._temp_hide(hidden)
    hwnd = (J.of89 or {}).get("hwnd") if hasattr(J, "of89") else 0
    if hwnd and J.IS_WIN:
        import ctypes
        ctypes.windll.user32.ShowWindow(hwnd, 0 if hidden else 8)          # SW_HIDE / SW_SHOWNA


def pt_capture():
    """→ {"ruta", "x", "y", "titulo", "t"}. Lanza PermissionError si la ventana señalada es privada."""
    if not J.IS_WIN:
        raise RuntimeError("el puntero que mira funciona en Windows")
    from PIL import ImageDraw, ImageGrab
    cx, cy = J._pt_cursor()
    title = J._pt_title_at(cx, cy)
    for tt in (title, J._foreground_title()):
        if tt and J.SENSITIVE_TITLES.search(tt):
            raise PermissionError("ventana privada")
    vx, vy, vw, vh = J._pt_virtual()
    box = PT.crop_box(cx, cy, vx, vy, vw, vh)
    J._pt_hide_overlays(True)
    time.sleep(0.3)
    try:
        img = J.pa158_tapa(ImageGrab.grab(bbox=box, all_screens=True).convert("RGB"), box[0], box[1])
    finally:
        J._pt_hide_overlays(False)
    px, py = cx - box[0], cy - box[1]
    d = ImageDraw.Draw(img)
    for r, w in ((30, 5), (31, 1)):
        d.ellipse((px - r, py - r, px + r, py + r), outline=(255, 30, 30), width=w)
    d.polygon([(px, py), (px + 4, py + 18), (px + 8, py + 11), (px + 16, py + 15)], fill=(255, 30, 30))
    path = os.path.join(tempfile.gettempdir(), f"jarvis_puntero_{uuid.uuid4().hex}.png")
    img.save(path)
    return {"ruta": path, "x": cx, "y": cy, "titulo": title, "t": time.time()}


# ──────────────────────────────────────────────── responder
def _pt_ask(cfg, prompt, path, speak):
    """Le pregunta a la IA con visión. Si «speak», va diciendo la respuesta por frases. → texto completo."""
    full, buf = "", ""
    for chunk in J._vision_chunks(cfg, prompt, path):
        full += chunk
        if not speak:
            continue
        buf += chunk
        m = J._SENT_END.search(buf)
        while m:
            sent = buf[:m.end()].strip()
            buf = buf[m.end():]
            if len(sent) > 1:
                J.speak(J._clean_for_speech(sent))
            m = J._SENT_END.search(buf)
    if speak and buf.strip():
        J.speak(J._clean_for_speech(buf))
    return full.strip()


def _pt_money(info, target):
    tgt = {"pesos": "COP", "dolares": "USD", "euros": "EUR"}.get(target or "pesos", "COP")
    what = f" ({info['que']})" if info.get("que") else ""
    if info["moneda"] == tgt:
        return f"Eso ya está en {({'COP': 'pesos', 'USD': 'dólares', 'EUR': 'euros'})[tgt]}: {PT.money(info['monto'], tgt)}{what}."
    trm, fx, _c = J.fx_rates()
    v = PT.convert(info["monto"], info["moneda"], tgt, (trm or [0])[0] if trm else 0, fx)
    if v is None:
        return f"Vi {PT.money(info['monto'], info['moneda'])}{what}, pero no tengo la tasa para convertirlo ahora."
    return f"{PT.money(info['monto'], info['moneda'])}{what} son unos {PT.money(v, tgt)}, con la tasa de hoy."


def pt_answer(cap, intent, arg=None):
    try:
        cfg, err = J._vision_cfg()
        if not cfg:
            J.reply(err, _PT_O)
            return
        spoken = intent not in ("grafica", "pesos", "que_dice")
        J.thinking += 1
        J.refresh_mode()
        try:
            pr = PT.pt_prompt(intent, arg)
            full = J._pt_ask(cfg, PT.encerrado(pr) if cap.get("encerrado") else pr, cap["ruta"], spoken)
        finally:
            J.thinking -= 1
            J.refresh_mode()
        if intent == "grafica":
            chart = PT.parse_chart(full)
            if not chart:
                J.reply("No encontré una tabla con números donde está el puntero. Póngalo encima de la tabla y vuelva a pedírmelo.", _PT_O)
                return
            cid = secrets.token_hex(4)
            pt100["charts"][cid] = chart
            J.open_window(f"/puntero/grafica/{cid}", chart["titulo"])
            J.reply(f"Le armé la gráfica «{chart['titulo']}». Revise que los números coincidan con la tabla original.", _PT_O)
            return
        if intent == "pesos":
            info = PT.parse_amount(full)
            J.reply(J._pt_money(info, arg) if info else "No vi ningún precio ni monto donde está el puntero.", _PT_O)
            return
        if intent == "que_dice":
            J.reply(full or "No distinguí texto donde está el puntero.", _PT_O)
            return
        full = full or "No distinguí nada claro donde está el puntero."
        J.log_terminal(full, _PT_O)
        J.push_chat("jarvis", full, _PT_O)
        keep = J.settings["history_turns"] * 2                 # como «¿qué hay en la pantalla?»: se puede seguir preguntando
        J.chat_history.extend([{"role": "user", "content": f"(señalé con el puntero{': ' + cap['titulo'] if cap.get('titulo') else ''}) {arg or intent}"},
                               {"role": "assistant", "content": full}])
        del J.chat_history[:-max(keep, 2)]
    except Exception as e:                                     # noqa: BLE001
        J.log_terminal(f"Puntero: {e}", "ERROR")
        J.reply(J.ai_error_reply(e) if isinstance(e, J.AIError) else "No pude mirar lo que señala el puntero.", _PT_O)
    finally:
        pt100["busy"] = False
        try:
            os.remove(cap["ruta"])
        except OSError:
            pass


def _pt_start(cap, intent, arg):
    pt100["busy"] = True
    J.start_job("Mirando lo que señala", lambda: J.pt_answer(cap, intent, arg), name="puntero")


def _pt_capture_or_say():
    try:
        return J.pt_capture()
    except PermissionError:
        J.reply("Esa ventana parece privada (contraseñas, banco o pagos), así que no la miro.", _PT_O)
    except Exception as e:                                     # noqa: BLE001
        J.reply(f"No pude mirar la pantalla: {e}.", _PT_O)
    return None


# ──────────────────────────────────────────────── atajo Ctrl+Alt+P y voz
def pt_hotkey():
    """Mira YA (donde está el puntero al oprimir) y escucha la pregunta. Si no dice nada, explica qué es."""
    if pt100["busy"]:
        return
    cap = J._pt_capture_or_say()
    if cap:
        J._pt_wait(cap)


def _pt_wait(cap):
    """Ya miró: escucha la pregunta y, si no llega ninguna, explica qué es."""
    old = pt100["pending"]
    if old:
        try:
            os.remove(old["ruta"])
        except OSError:
            pass
    pt100["pending"] = cap
    J.activate_listening(allow_live=False)
    wait = float(J.settings.get("wake_window", 8)) + 2.5

    def default():
        if pt100["pending"] is cap and not pt100["busy"]:
            pt100["pending"] = None
            J._pt_start(cap, "que_es", None)
    threading.Timer(wait, default).start()


def puntero100_voice(text, t):
    pend = pt100["pending"]
    pending = bool(pend) and time.time() - pend["t"] < 25
    if not pending:
        if ":" in text:                                        # «traduce esto: …»: el texto viene en la frase
            return False
        try:
            if adjuntos.recent(300):                           # «¿qué es esto?» justo después de subir un archivo: es el archivo
                return False
        except Exception:                                      # noqa: BLE001
            pass
    elif t in ("cancela", "cancelalo", "nada", "olvidalo", "dejalo", "no"):
        pt100["pending"] = None
        J.reply("Listo.", _PT_O)
        return True
    cmd = PT.pt_parse(t, pending)
    if not cmd:
        return False
    if not J.IS_WIN:
        J.reply("El puntero que mira funciona en Windows.", _PT_O)
        return True
    if pt100["busy"]:
        J.reply("Un momento, todavía estoy mirando.", _PT_O)
        return True
    if pending:
        cap, pt100["pending"] = pend, None
    else:
        cap = J._pt_capture_or_say()
        if not cap:
            return True
    J._pt_start(cap, *cmd)
    return True


# ──────────────────────────────────────────────── ventana de la gráfica
@J.app.route("/puntero/grafica/<cid>")
def pt100_chart_page(cid):
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    chart = pt100["charts"].get(cid)
    if not chart:
        abort(404)
    return render_template("puntero100_grafica.html", chart=chart)


__all__ = ["pt100", "pt_capture", "pt_answer", "pt_hotkey", "puntero100_voice", "pt100_chart_page", "_pt_cursor", "_pt_virtual",
           "_pt_title_at", "_pt_hide_overlays", "_pt_ask", "_pt_money", "_pt_start", "_pt_capture_or_say", "_pt_wait"]
