"""12.89: el orbe flotante.

«Jarvis, modo orbe» deja en la pantalla una esfera de luz que flota encima de las demás ventanas, brilla cuando Jarvis
escucha, piensa y habla, y muestra la respuesta en un panel pequeño a su lado. Tres modos: te sigue a una distancia corta
(«sígueme»), queda quieto donde lo dejes («orbe quieto») o espera asomado en el borde derecho («orbe al borde»).

Jarvis solo LEE dónde está el puntero (GetCursorPos) y mueve SU PROPIA ventana. Nunca mueve el ratón ni hace clic.
Para hablarle se mantiene presionado el orbe: es el mismo «mantén para hablar» del HUD (no hay otra grabación).
"""
import threading
import time

from nucleo import J
import orbeflot as OF

OF_TITLE = "Jarvis · Orbe"
of89 = {"win": None, "hwnd": 0, "thread": None, "stop": threading.Event(), "side": "der", "panel": False, "panel_h": 120,
        "center": None, "drag": None, "lock": threading.Lock(), "last_pos": None, "why": "", "native": None}


def _of_native():
    """12.114: el orbe nativo (transparencia real por píxel) si es el que está abierto; si no, None."""
    return of89.get("native")


# ── ajustes ───────────────────────────────────────────────────────────────────────────────────────────────────
def _of_set(**kv):
    with J.settings_lock:
        J.settings.update(kv)
        try:
            J.save_settings_file()
        except Exception:                                    # noqa: BLE001
            pass
    J.socketio.emit("settings_updated", J.public_settings())


def of_available():
    """¿Se puede abrir el orbe? Necesita la ventana de Jarvis (no funciona con Jarvis en el navegador)."""
    if J.webview is None or J.hud.get("window") is None:
        return False
    return True


# ── Windows: la ventana, su forma y dónde está el puntero ─────────────────────────────────────────────────────
def _of_hwnd():
    if not J.IS_WIN:
        return 0
    if _of_native() is not None:
        return _of_native().hwnd
    if not of89["hwnd"]:
        import ctypes
        of89["hwnd"] = ctypes.windll.user32.FindWindowW(None, OF_TITLE) or _of_native_hwnd()
    return of89["hwnd"]


def _of_native_hwnd():
    """12.113: el número de la ventana del orbe sacado de la propia ventana de pywebview (por si el título no la encuentra)."""
    try:
        h = of89["win"].native.Handle
        return int(h.ToInt64() if hasattr(h, "ToInt64") else h) or 0
    except Exception:                                                           # noqa: BLE001
        return 0


def _of_has_shape(hwnd):
    """¿La ventana tiene puesta su forma (el círculo)? Sin ella se ve el recuadro gris completo."""
    try:
        import ctypes
        gdi = ctypes.windll.gdi32
        tmp = gdi.CreateRectRgn(0, 0, 0, 0)
        kind = ctypes.windll.user32.GetWindowRgn(hwnd, tmp)                    # 0 = ERROR: no tiene región
        gdi.DeleteObject(tmp)
        return kind != 0
    except Exception:                                                           # noqa: BLE001
        return True


def _of_rect(hwnd):
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    if not ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    return r.left, r.top, r.right, r.bottom


def _of_scale(hwnd):
    """Píxeles de la ventana por cada píxel de la página. Se mide con el ancho real de la ventana (como la píldora):
    así sirve igual si Windows escala la ventana o no, y si pasa a un monitor con otra escala."""
    if _of_native() is not None:
        return _of_native().scale or 1.0
    try:
        r = _of_rect(hwnd)
        if r and r[2] - r[0] > 20:
            return (r[2] - r[0]) / OF.WIN_W
    except Exception:                                        # noqa: BLE001
        pass
    return 1.0


def _of_cursor():
    import ctypes
    from ctypes import wintypes
    p = wintypes.POINT()
    if not ctypes.windll.user32.GetCursorPos(ctypes.byref(p)):
        return None
    return p.x, p.y


def _of_area(pt):
    """Área útil (sin barra de tareas) del monitor donde está ese punto, en píxeles físicos."""
    import ctypes
    from ctypes import wintypes

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
    u = ctypes.windll.user32
    u.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    u.MonitorFromPoint.restype = ctypes.c_void_p
    mon = u.MonitorFromPoint(wintypes.POINT(int(pt[0]), int(pt[1])), 2)     # MONITOR_DEFAULTTONEAREST
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not mon or not u.GetMonitorInfoW(ctypes.c_void_p(mon), ctypes.byref(mi)):
        return None
    r = mi.rcWork
    return r.left, r.top, r.right, r.bottom


def _of_shape():
    """Recorta la ventana: el círculo del orbe y, si hay respuesta, el panel. Lo demás no existe (ni tapa ni recibe clics)."""
    hwnd = _of_hwnd()
    if not hwnd or _of_native() is not None:                                   # el nativo ya es solo el orbe
        return
    try:
        import ctypes
        gdi, user32 = ctypes.windll.gdi32, ctypes.windll.user32
        s = _of_scale(hwnd)
        dest = gdi.CreateRectRgn(0, 0, 0, 0)
        for kind, l, t, r, b, rad in OF.regions(of89["side"], of89["panel_h"], of89["panel"], s):
            part = gdi.CreateEllipticRgn(l, t, r + 1, b + 1) if kind == "elipse" else gdi.CreateRoundRectRgn(l, t, r + 1, b + 1, rad, rad)
            gdi.CombineRgn(dest, dest, part, 2)                                 # RGN_OR
            gdi.DeleteObject(part)
        user32.SetWindowRgn(hwnd, dest, True)                                   # Windows se queda con la región
    except Exception as e:                                                      # noqa: BLE001
        J.log_terminal(f"No se pudo dar forma al orbe: {e}", "AVISO")


def _of_style():
    """Fuera de la barra de tareas y de Alt+Tab, siempre encima y sin robar el foco a lo que usted está escribiendo."""
    hwnd = _of_hwnd()
    if not hwnd or _of_native() is not None:                                   # 12.114: el nativo nace con su estilo
        return
    try:
        import ctypes
        u = ctypes.windll.user32
        ex = u.GetWindowLongW(hwnd, -20)
        u.SetWindowLongW(hwnd, -20, ex | 0x08000000)                            # NOACTIVATE: no le quita el foco
        J.set_no_taskbar(hwnd, True)                                            # 12.92: sin botón en la barra de tareas
        u.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010 | 0x0020)  # TOPMOST
    except Exception as e:                                                      # noqa: BLE001
        J.log_terminal(f"Orbe: {e}", "AVISO")


def _of_move(x, y):
    import ctypes
    flags = 0x0001 | 0x0004 | 0x0010 | (0x4000 if _of_native() is not None else 0)   # NOSIZE|NOZORDER|NOACTIVATE (+ASYNC)
    ctypes.windll.user32.SetWindowPos(_of_hwnd(), 0, int(x), int(y), 0, 0, flags)


def _of_win_pos(center, side, s):
    """Dónde va la ventana para que el centro del orbe quede en `center`. El nativo (12.114) es solo el orbe."""
    if _of_native() is not None:
        half = _of_native().half()                                             # 12.116: su tamaño real (orbe o menú)
        return round(center[0] - half), round(center[1] - half)
    return OF.win_pos(center[0], center[1], side, s)


def of_active():
    return J.state.get("mode") in ("listening", "awaiting", "thinking", "speaking")


def _of_loop():
    """~30 veces por segundo: mira el puntero y acerca el orbe con suavidad. Solo en Windows."""
    stop = of89["stop"]
    tick = 0
    while not stop.wait(1 / 30):
        try:
            hwnd = _of_hwnd()
            if not hwnd or of89["drag"]:
                continue
            nat = _of_native()
            if nat is not None and (nat.menu or nat.hold_still()):               # 12.116: menú abierto o no molestar
                continue
            tick += 1
            if tick % 30 == 1 and _of_native() is None and not _of_has_shape(hwnd):                     # 12.113: sin su forma se ve un recuadro gris
                _of_style()
                _of_shape()
            cur = _of_cursor()
            if cur is None:
                continue
            s = _of_scale(hwnd)
            if abs(s - of89.get("scale", s)) > .01:                             # pasó a un monitor con otra escala
                of89["scale"] = s
                _of_shape()
            of89["scale"] = s
            saved = OF.parse_pos(J.settings.get("orb_pos"))
            center = of89["center"]
            mode = J.settings.get("orb_mode", "sigue")
            area = _of_area(OF.area_anchor(mode, cur, center, saved, s)) or _of_area(cur)
            if not area:
                continue
            if center is None:
                center = OF.start_center(area, s, saved)
            center, of89["chase"] = OF.next_center(center, cur, area, s, mode, of_active(), of89["panel"], saved,
                                                   of89.get("chase", False))
            of89["center"] = center
            home = _of_area(OF.area_anchor("fijo", cur, center, None, s)) or area    # el panel cabe en el monitor del orbe
            side = OF.choose_side(center[0], home, s, of89["side"])
            if side != of89["side"]:
                of89["side"] = side
                J.socketio.emit("orb_side", {"side": side})
                _of_shape()
            pos = _of_win_pos(center, side, s)
            if pos != of89["last_pos"]:
                of89["last_pos"] = pos
                _of_move(*pos)
        except Exception as e:                                                  # noqa: BLE001  (el orbe nunca tumba a Jarvis)
            J.note_error("ORBE", e)
            stop.wait(2)


# ── abrir y cerrar ──────────────────────────────────────────────────────────────────────────────────────────
def _of_shown():
    of89["hwnd"] = _of_native().hwnd if _of_native() is not None else 0
    _of_style()
    _of_shape()
    if J.IS_WIN and (of89["thread"] is None or not of89["thread"].is_alive()):
        of89["stop"].clear()
        of89["thread"] = threading.Thread(target=_of_loop, daemon=True, name="orbe")
        of89["thread"].start()


def _of_watch(win):
    """12.113: a veces la ventana nueva no avisa que ya se ve (el evento «shown»). Sin ese aviso el orbe quedaba en su
    recuadro gris, sin forma y quieto. Aquí se espera a que la ventana exista y se le da su forma igual."""
    for _ in range(40):
        time.sleep(.25)
        if of89["win"] is not win:
            return
        if of89["thread"] is not None and of89["thread"].is_alive():
            return                                                              # «shown» llegó: ya está
        of89["hwnd"] = 0
        if _of_hwnd():
            _of_shown()
            return


def _of_closed():
    of89["stop"].set()
    of89.update(win=None, hwnd=0, thread=None, panel=False, last_pos=None, native=None)


def _of_native_closed(orb):
    """El orbe nativo se cerró (o no pudo pintarse): se olvida, solo si sigue siendo el abierto."""
    if of89.get("native") is orb:
        _of_closed()


def _of_open_native(x, y):
    """12.114: primero el orbe nativo (sin ningún recuadro). → True si quedó abierto."""
    if not J.on114_supported():
        return False
    try:
        orb = J.on114_open(x, y, _of_native_closed)
    except Exception as e:                                                      # noqa: BLE001
        J.note_error("ORBE", e)
        orb = None
    if orb is None:
        return False
    of89.update(win=orb, native=orb, hwnd=orb.hwnd, center=None, side="der", panel=False, last_pos=None, why="")
    _of_shown()
    return True


def of_start():
    """Abre el orbe. → True si quedó abierto (o ya lo estaba)."""
    with of89["lock"]:
        if of89["win"] is not None:
            return True
        if not of_available():
            of89["why"] = "navegador"
            return False
        solid = not (J.settings.get("hud_transparent", True) and J.hud_transparency_supported())
        ax, ay, aw, ah = J._work_area()
        x, y = int(ax + aw - OF.WIN_W - 30), int(ay + ah - OF.WIN_H - 30)
        if _of_open_native(int(ax + aw - OF.ORB - 40), int(ay + ah - OF.ORB - 40)):
            return True
        try:
            win = J.webview.create_window(
                OF_TITLE, f"{J.URL}/orbe{'?solid=1' if solid else ''}", width=OF.WIN_W, height=OF.WIN_H, x=x, y=y,
                frameless=True, easy_drag=False, transparent=not solid, resizable=False, on_top=True, shadow=False,
                focus=False, background_color=J.HUD_SOLID_BG if solid else "#000000")
        except Exception as e:                                                  # noqa: BLE001
            J.note_error("ORBE", e)
            of89["why"] = "error"
            return False
        win.events.shown += _of_shown
        win.events.closed += _of_closed
        of89.update(win=win, center=None, side="der", panel=False, last_pos=None, why="")
        if J.IS_WIN:
            threading.Thread(target=_of_watch, args=(win,), daemon=True, name="orbe-forma").start()
        return True


def _of_bring():
    """12.112: si el orbe ya estaba abierto pero escondido o minimizado, lo trae al frente."""
    win = of89["win"]
    if win is None or not of89.get("hwnd"):
        return
    for name in ("restore", "show"):
        try:
            getattr(win, name)()
        except Exception:                                                       # noqa: BLE001
            pass


def of_close():
    with of89["lock"]:
        win = of89["win"]
        of89["stop"].set()
        if win is not None:
            try:
                win.destroy()
            except Exception:                                                   # noqa: BLE001
                pass
        _of_closed()


def of_apply():
    """Abre o cierra el orbe según Ajustes (también al arrancar Jarvis)."""
    if J.settings.get("orb_float"):
        return of_start()
    of_close()
    return True


def of_boot():
    """Al arrancar: si el orbe está encendido, aparece él y el HUD se guarda (si el orbe no pudo abrir, queda el HUD)."""
    if J.settings.get("orb_float") and of_start():
        J.hud_hide()


def hud_attention():
    """Para los avisos que Jarvis da por su cuenta (alarmas, temporizadores, calendario, notas, mensajes proactivos):
    con el orbe abierto, el orbe destella y muestra el aviso en su panel; sin orbe, se abre el HUD como siempre."""
    if of89["win"] is not None:
        if _of_native() is not None:
            _of_native().attention()
        J.socketio.emit("orb_attention", {})
        return
    J.hud_show()


# ── la página del orbe ──────────────────────────────────────────────────────────────────────────────────────
def _of_local():
    from flask import abort, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)


@J.app.route("/orbe")
def of_page():
    from flask import render_template, request
    _of_local()
    color = J.settings.get("orb_color", "aurora")
    return render_template("orbe89.html", version=J.VERSION, side=of89["side"], solid=request.args.get("solid") == "1",
                           colors=OF.COLORS, color=color if color in OF.COLORS else "aurora", panel_w=OF.PANEL_W, orb=OF.ORB,
                           gap=OF.GAP, win_h=OF.WIN_H, last=OF.bubble_text(_of_last_reply()),
                           orb3d=bool(J.settings.get("orb_3d")), beat=bool(J.settings.get("orb_beat")),      # 12.110
                           auto=bool(J.settings.get("orb_panel_auto")))                                      # 12.113


def _of_last_reply():
    for m in reversed(list(getattr(J, "chat_buffer", []) or [])):
        if m.get("role") != "user" and m.get("text"):
            return m["text"]
    return ""


@J.socketio.on("orb_panel")
def of_on_panel(data=None):
    d = data or {}
    try:
        h = int(float(d.get("h", 120)))
    except (TypeError, ValueError):
        h = 120
    of89.update(panel=bool(d.get("show")), panel_h=h)
    _of_shape()
    return {"side": of89["side"]}


@J.socketio.on("orb_do")
def of_on_do(data=None):
    op = str((data or {}).get("op", ""))
    if op == "hud":
        J.hud_show()
    elif op == "stop":
        J.stop_speech()
    elif op == "text":
        return {"text": OF.bubble_text(_of_last_reply())}
    return {"ok": True}


@J.socketio.on("orb_drag")
def of_on_drag(data=None):
    """Arrastrar el orbe (como el HUD): la página dice dónde va el ratón y Jarvis mueve la ventana del orbe."""
    d = data or {}
    try:
        phase, x, y = str(d.get("phase")), float(d.get("x", 0)), float(d.get("y", 0))
    except (TypeError, ValueError):
        return
    hwnd = _of_hwnd()
    if not hwnd:
        return
    if phase == "start":
        r = _of_rect(hwnd)
        if not r:
            return
        of89["drag"] = {"sx": x, "sy": y, "pos": (r[0], r[1]), "k": _of_scale(hwnd)}
        return
    g = of89["drag"]
    if not g:
        return
    nx = int(g["pos"][0] + round((x - g["sx"]) * g["k"]))       # screenX va en píxeles de página
    ny = int(g["pos"][1] + round((y - g["sy"]) * g["k"]))
    _of_move(nx, ny)
    of89["last_pos"] = (nx, ny)
    if phase == "end":
        s = _of_scale(hwnd)
        if _of_native() is not None:
            cx, cy = nx + _of_native().half(), ny + _of_native().half()
        else:
            ox, oy = OF.orb_local(of89["side"])
            cx, cy = nx + (ox + OF.ORB / 2) * s, ny + (oy + OF.ORB / 2) * s
        of89.update(center=(cx, cy), chase=False)               # donde lo soltó: no sale detrás del puntero
        _of_set(orb_pos=f"{int(cx)},{int(cy)}")                 # «fijo» lo deja aquí; «borde» usa la altura
        of89["drag"] = None


# ── por voz ───────────────────────────────────────────────────────────────────────────────────────────────────
def _of_problem():
    if not of_available():
        return ("Para el orbe flotante necesito la ventana de Jarvis, y ahora estoy abierto en el navegador. "
                "Cuando abra Jarvis normal, el orbe aparecerá solo.")
    return None


def orbe89_voice(text, t):
    cmd = OF.parse(t, bool(J.settings.get("orb_float")))
    if not cmd:
        return False
    kind = cmd[0]
    if kind == "off":
        _of_set(orb_float=False)
        of_close()
        J.hud_show()
        J.reply("Listo, quité el orbe. Vuelvo al panel de siempre.")
        return True
    if kind == "tamano":                                # 12.116
        new = OF.next_size(J.settings.get("orb_size", 1.0), cmd[1])
        _of_set(orb_size=new)
        word = "normal" if cmd[1] == 0 else "más grande" if cmd[1] > 0 else "más pequeño"
        edge = new in (OF.SIZE_MIN, OF.SIZE_MAX) and cmd[1] != 0
        J.reply(f"Listo, el orbe {word}." + (" Ese es el límite." if edge else "")
                + ("" if _of_native() is not None or not J.settings.get("orb_float") else " El tamaño se nota en el orbe transparente (Ajustes)."))
        return True
    if kind == "figura":                                # 12.116: las partículas forman la hora o el clima
        if _of_native() is None:
            if not J.settings.get("orb_float"):
                J.reply("Primero dígame «muéstrame el orbe» y luego se lo muestro ahí.")
            else:
                J.reply("Eso lo hace el orbe con transparencia real; actívelo en Ajustes, Apariencia, sección del orbe.")
            return True
        if cmd[1] == "hora":
            txt = J.on116_show_time()
            h, m = txt.split(":")
            J.reply(f"Son las {int(h)}{'' if m == '00' else ':' + m}.")
        else:
            J.reply(J.on116_show_weather())
        return True
    if kind == "panel":                                 # 12.113
        _of_set(orb_panel_auto=cmd[1])
        J.reply("Listo: mis respuestas saldrán junto al orbe." if cmd[1] else
                "Listo: solo el orbe, sin el recuadro de texto. Tóquelo cuando quiera leer mi última respuesta.")
        return True
    if kind == "color":
        _of_set(orb_color=cmd[1])
        J.reply(f"Listo, el orbe ahora es {cmd[1]}." + ("" if J.settings.get("orb_float") else " Diga «modo orbe» para verlo."))
        return True
    if kind == "modo":
        _of_set(orb_mode=cmd[1], orb_float=True)
    elif kind == "on3d":
        _of_set(orb_float=True, orb_3d=True, orb_beat=True)
        kind = "on"
    else:
        _of_set(orb_float=True)
    problem = _of_problem()
    if problem:
        J.reply(problem)
        return True
    if not of_start():                                  # 12.112: si la ventana no abrió, el HUD se queda y lo digo
        J.hud_show()
        J.reply("No pude abrir la ventana del orbe, profesor. Sigo aquí en el panel; si vuelve a fallar, "
                "cierre y abra Jarvis y dígame «muéstrame el orbe» otra vez.")
        return True
    _of_bring()
    mode = J.settings.get("orb_mode", "sigue")
    if kind == "on":
        J.hud_hide()
        J.reply(f"Listo, profesor. Ahí está el orbe: {OF.MODE_TEXT[mode]}. Manténgalo presionado para hablarme, "
                + ("tóquelo y le abro el panel con la respuesta. " if _of_native() is not None else
                 "tóquelo para ver mi última respuesta y con doble clic abro el panel completo. ") + "«Quita el orbe» lo apaga.")
    else:
        J.reply(f"Listo: el orbe {OF.MODE_TEXT[mode]}.")
    return True


__all__ = ["OF_TITLE", "of89", "of_available", "of_active", "of_start", "of_close", "of_apply", "of_boot", "hud_attention", "of_page", "of_on_panel",
           "of_on_do", "of_on_drag", "orbe89_voice"]
