"""12.143: «toma el control»: en la conversación en vivo Jarvis mueve el ratón y escribe mientras le hablas. Las reglas están en copiloto.py.

Se enciende solo con tu «sí», dura 15 minutos, se frena si mueves el ratón y se apaga con «suelta el control» o la parada de emergencia.
Lo que envía, borra o instala vuelve a pedir permiso; pagos y claves son tuyos. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re
import threading
import time

import copiloto as CP3
import manos as MN
import skills
from nucleo import J
from nucleo import manos124 as MA

cp143 = {"on": False, "hasta": 0.0, "mio": 0.0, "tuyo": 0.0, "pos": None, "hechos": 0, "espera": None, "vez": 0}
_cp_lock143 = threading.Lock()
_O143 = "COPILOTO"


class Raton143:
    """El ratón y el teclado de verdad (Windows)."""

    def pos(self):
        return tuple(skills.pyautogui.position())

    def mueve(self, x, y):
        skills.pyautogui.moveTo(x, y, duration=0.18)

    def clic(self, x, y, boton="left", n=1):
        skills.pyautogui.click(x, y, clicks=n, interval=0.08, button=boton)

    def rueda(self, n):
        skills.pyautogui.scroll(n)

    def foco(self):
        """El campo donde está el cursor: (nombre, ¿es clave?, ¿se puede escribir?)."""
        import uiautomation as auto
        c = auto.GetFocusedControl()
        return ((c.Name or "").strip()[:80], bool(c.IsPassword), c.ControlTypeName in MA.Uia124.CAMPOS or bool(c.GetPattern(auto.PatternId.ValuePattern))) if c else ("", False, False)

    def escribe(self, h, texto):
        skills.type_text(texto)


def _raton143():
    if cp143.get("raton") is None:
        cp143["raton"] = Raton143()
    return cp143["raton"]


def _vigila143():
    """Sabe cuándo el ratón lo movió la persona y no Jarvis."""
    r, vez = _raton143(), cp143["vez"]
    while cp143["on"] and cp143["vez"] == vez:               # 12.153: apagar y encender rápido dejaba dos vigilantes a la vez
        try:
            p = r.pos()
        except Exception:                                    # noqa: BLE001  (la pantalla se bloqueó)
            p = None
        a, cp143["pos"] = cp143["pos"], p
        if a and p and abs(a[0] - p[0]) + abs(a[1] - p[1]) > 6 and time.time() - cp143["mio"] > 0.35:
            cp143["tuyo"] = time.time()
        if time.time() > cp143["hasta"]:
            cp143_off("se cumplieron los 15 minutos")
            return
        if J.alto124["on"]:
            cp143_off("")
            return
        time.sleep(0.1)


def cp143_on():
    with _cp_lock143:
        ya = cp143["on"]
        cp143.update(on=True, hasta=time.time() + CP3.MINUTOS * 60, tuyo=0.0, pos=None, hechos=0)
    if not ya:
        cp143.update(vez=cp143["vez"] + 1, pos=None, tuyo=0.0)
        threading.Thread(target=_vigila143, daemon=True, name="copiloto").start()
    J.log_terminal("Copiloto encendido: manejo el ratón y el teclado mientras hablamos (15 minutos).", _O143)
    J.socketio.emit("copiloto", {"on": True})


def cp143_off(why=""):
    if not cp143["on"]:
        return False
    cp143["on"] = False
    J.socketio.emit("copiloto", {"on": False})
    J.log_terminal("Copiloto apagado" + (f": {why}" if why else "") + f". Hice {cp143['hechos']} acciones.", _O143)
    if why:
        J.notify(f"Solté el control: {why}.", _O143)
    return True


def cp143_jobs():
    return [{"t": "Tengo el control del ratón", "s": -1, "paso": "Di «suelta el control» para quitármelo"}] if cp143["on"] else []


_SI143 = re.compile(r"^(?:jarvis )?(?:si|dale|hazlo|claro|adelante|de acuerdo|ok|okay|apruebo|aprobado|listo)(?: (?:si|dale|hazlo|claro|por favor|jarvis|toma(?: el)? control))*$")
_NO143 = re.compile(r"^(?:jarvis )?(?:no|cancela|mejor no|no lo hagas|dejalo)(?: (?:no|jarvis|gracias|asi|lo hagas))*$")
_YA143 = re.compile(r"^(?:jarvis )?(?:para|pare|parate|quieto|alto|detente|no sigas|deja de (?:mover|tocar)(?: .+)?)(?: (?:para|ya|ahi|jarvis))*$")


def cp143_dicho(said):
    """Lo que de verdad dijo tu voz en la conversación en vivo (la transcripción, no la IA): tu «sí» o tu «para»."""
    t = CP3.norm(said)
    if cp143["on"] and (_YA143.match(t) or CP3.orden(t) == "off"):
        cp143_off("me dijiste que parara")
        return
    e = cp143["espera"]
    if not e or time.time() > e[1] or J.vz129_live_block():
        return
    if _SI143.match(t) or _NO143.match(t):
        cp143["espera"] = None
        J.resolve_approval(e[0], bool(_SI143.match(t)), "voz")


def _permiso143(*a, **k):
    i = J.request_approval(*a, **k)
    cp143["espera"] = (i["id"], time.time() + k.get("ttl", 120)) if isinstance(i, dict) else None


def _pide143(titulo, fn):
    def ok():
        try:
            if not cp143["on"] or J.alto124["on"]:
                J.notify("Ya había soltado el control, así que no lo hice.", _O143)
                return
            J.notify(MA._run124(fn), _O143)
        except Exception as e:                              # noqa: BLE001
            J.notify(f"No lo hice: {str(e)[:160]}.", _O143)
    _permiso143("manos", titulo[:160], "Puede llegar a otras personas o no poderse deshacer.", on_ok=ok, on_no=lambda: J.reply("Vale, no lo hago.", _O143), ttl=180)
    return "Eso espera el permiso del usuario: pídele que diga «sí» o «no». No lo repitas."


def _hace143(a, que, texto):
    """Corre en el hilo de UI Automation. → lo que pasó, o (título, función) si hay que pedir permiso."""
    b, r = MA._back124(), _raton143()
    if a == "ventana":
        h, t = b.ventana(que)
        if not h:
            return f"No hay una ventana abierta que se llame «{que}». Abiertas: " + ", ".join(w[:40] for w in b.abiertas()[:8] if not J.SENSITIVE_TITLES.search(w)) + "."
        why = CP3.ventana_ok(b.exe(h), t, bool(J.SENSITIVE_TITLES.search(t))) or b.protegida(h)
        if why:
            raise RuntimeError(why)
        skills.focus_window(h)
        return f"Pasé a «{t[:60]}»."
    h, t = b.ventana()
    if not h:
        return "No veo ninguna ventana abierta."
    exe = b.exe(h)
    why = CP3.ventana_ok(exe, t, bool(t and J.SENSITIVE_TITLES.search(t))) or b.protegida(h)
    if why:
        raise RuntimeError(why)
    U = MA.Uia124
    if a == "ver":
        return CP3.cuenta(t, b.escanear(h, U.BOTONES + U.CAMPOS, 900, 2.5))
    if a in ("bajar", "subir"):
        r.rueda(-600 if a == "bajar" else 600)
        return "Listo, bajé." if a == "bajar" else "Listo, subí."
    if a == "tecla":
        k = CP3.tecla(texto or que)
        if not k:
            return f"Esa tecla no la uso. Puedo con: {', '.join(CP3.TECLAS)}."
        if J.pa158_pregunta(h, t):
            return f"Pulsar {texto or que} en {t[:60]}", lambda: (b.tecla(h, k), f"Pulsé {texto or que} en {t[:40]}.")[1]
        if k == ["enter"] and (CP3.enter_envia(t, exe) or any(i["activo"] and MN.permiso(i) != "ok" for i in b.escanear(h, U.BOTONES, 400, 1.2))):
            return f"Pulsar Enter en {t[:60]}", lambda: (b.tecla(h, k), f"Pulsé Enter en {t[:40]}.")[1]
        b.tecla(h, k)
        return f"Pulsé {texto or que}."
    if a == "escribir" and not que:
        n, clave, puede = r.foco()
        if clave or MN.AW.es_secreto({"texto": n}):
            raise RuntimeError("ese campo es de una clave o una tarjeta: lo llena el usuario")
        if not puede:
            return "El cursor no está en un campo donde se pueda escribir: primero pulsa el campo."
        if J.pa158_pregunta(h, t):
            return f"Escribir «{texto[:40]}» en {t[:50]}", lambda: (skills.focus_window(h), r.escribe(h, texto), f"Escribí «{texto[:60]}».")[2]
        r.escribe(h, texto)
        return f"Escribí «{texto[:60]}»."
    items = b.escanear(h, U.CAMPOS if a == "escribir" else U.BOTONES + U.CAMPOS)
    c, it = MN.escoger([i for i in items if i["nombre"]], que)
    if c == "varios":
        return f"Hay {len(it)} que se llaman así: di cuál con «el primer {que}» o «el segundo {que}»."
    if c == "nada":
        return None
    if not it["activo"]:
        return f"«{it['nombre']}» está apagado en este momento."
    if a == "escribir":
        if it.get("clave") or MN.AW.es_secreto({"texto": it["nombre"]}):
            raise RuntimeError("ese campo es de una clave o una tarjeta: lo llena el usuario")
        def pone():
            r.mueve(it["x"] + it["w"] // 2, it["y"] + it["h"] // 2)
            now = b.escribir(h, it, texto)
            return f"Escribí en «{it['nombre'][:50]}»" + ("." if MN.norm(texto) in MN.norm(now) else ", pero no pude comprobar cómo quedó.")
        return (f"Escribir «{texto[:40]}» en «{it['nombre'][:40]}»", pone) if J.pa158_pregunta(h, t) else pone()
    p = J.pa158_permiso(h, t, it)
    if p == "tuyo":
        raise RuntimeError(f"«{it['nombre']}» es un pago o una clave: eso lo hace el usuario")

    def go():
        x, y = it["x"] + it["w"] // 2, it["y"] + it["h"] // 2
        r.mueve(x, y)
        if a == "pulsar":
            antes = b.huella(h)
            b.pulsar(h, it)
            time.sleep(0.25)
            return f"Pulsé «{it['nombre'][:50]}»" + ("." if b.huella(h) != antes else ", y todavía no veo ningún cambio.")
        skills.focus_window(h)
        r.clic(x, y, "right" if a == "clic_derecho" else "left", 2 if a == "doble_clic" else 1)
        return f"Hice {'clic derecho' if a == 'clic_derecho' else 'doble clic'} en «{it['nombre'][:50]}»."
    return (f"Pulsar «{it['nombre']}» en {t[:50]}", go) if p == "permiso" else go()


def _busca143(a, que):
    """El programa no describe ese botón: se busca en la imagen de la pantalla (tarda un poco más)."""
    import os
    r = J.gv_find(que)
    try:
        os.remove(r["imagen"])
    except OSError:
        pass
    if not r["encontrado"]:
        return f"No veo «{que}» en la pantalla. {r.get('nota') or ''}".strip()
    n = r.get("que") or que
    p = "tuyo" if "tuyo" in (MN.permiso({"nombre": n}), MN.permiso({"nombre": que})) else "permiso" if "permiso" in (MN.permiso({"nombre": n}), MN.permiso({"nombre": que})) else "ok"
    if p == "ok" and MA._run124(lambda: J.pa158_pregunta(*MA._back124().ventana())):
        p = "permiso"
    if p == "tuyo":
        raise RuntimeError(f"«{n}» es un pago o una clave: eso lo hace el usuario")
    w, h = skills.pyautogui.size()

    def go():
        _raton143().clic(int(r["x"] * w), int(r["y"] * h), "right" if a == "clic_derecho" else "left", 2 if a == "doble_clic" else 1)
        return f"Hice clic en «{n[:50]}»."
    return _pide143(f"Pulsar «{n}»", go) if p == "permiso" else MA._run124(go)


def cp143_live(args):
    """La función manejar_pantalla de la conversación en vivo. → {"result"} o {"error"}."""
    if not cp143["on"]:
        return {"error": "El copiloto está apagado. Dile al usuario que diga «toma el control» y lo apruebe."}
    if J.alto124["on"] or J.lk_locked():
        return {"error": "Jarvis está bloqueado o en parada de emergencia: no toques nada."}
    a, que, texto = CP3.limpia(args)
    if not a:
        return {"error": "Esa acción no existe."}
    if a in ("pulsar", "doble_clic", "clic_derecho", "abrir", "ventana") and not que:
        return {"error": "Falta decir sobre qué."}
    if a == "escribir" and not texto:
        return {"error": "Falta el texto."}
    fin = time.time() + 4
    while a != "ver" and time.time() - cp143["tuyo"] < 1.2:   # tú tienes el ratón: espero a que lo sueltes
        if time.time() > fin:
            return {"error": "El usuario está usando el ratón: no hice nada. Espera a que lo suelte o pregúntale si sigues."}
        time.sleep(0.1)
    if not cp143["on"]:
        return {"error": "El usuario te quitó el control."}
    cp143["mio"] = time.time() + 60                           # lo que se mueva desde aquí lo muevo yo
    try:
        if a == "abrir":
            if MN.norm(que).replace(" ", "") in CP3.TR.NUNCA or MN.norm(que) in ("terminal", "simbolo del sistema", "editor del registro", "administrador de tareas"):
                return {"error": "Ese programa no lo abro desde el copiloto."}
            out = str(skills.open_app(que))
        else:
            out = MA._run124(lambda: _hace143(a, que, texto), 20)
            if out is None:
                out = f"No veo el campo «{que}»." if a == "escribir" else _busca143(a, que)
            elif isinstance(out, tuple):
                out = _pide143(*out)
        cp143["hechos"] += 1
        J.log_terminal(f"{a} {que or texto[:40]} → {out[:120]}", _O143)
        return {"result": out}
    except Exception as e:                                   # noqa: BLE001
        return {"error": f"No lo hice: {str(getattr(e, 'why', e))[:200]}."}
    finally:
        cp143["mio"] = time.time()


def copiloto143_voice(text, t):
    o = CP3.orden(t)
    if not o:
        return False
    if o == "off":
        if not cp143_off():
            return False
        J.reply("Listo, solté el control.", _O143)
        return True
    if getattr(J._tl, "remote", False):
        J.reply("El copiloto solo funciona si estás frente al computador. Desde el celular usa «Mi PC» en la app.", _O143)
        return True
    if cp143["on"]:
        cp143["hasta"] = time.time() + CP3.MINUTOS * 60
        J.reply("Ya tengo el control. Dime qué hago.", _O143)
        return True
    if not J.IS_WIN and cp143.get("raton") is None:
        J.reply("Manejar los programas solo funciona en Windows.", _O143)
        return True
    if J.live_mode() != "vivo" and not J.live.get("active"):
        J.reply(f"Para el copiloto necesito la conversación en vivo: {J.live.get('why') or 'actívala en Ajustes › Voz'}. Mientras tanto puedes decir «haz en Windows…» y lo hago como trámite.", _O143)
        return True

    def ok():
        cp143_on()
        J.notify("Tengo el control. Dime paso a paso qué hago; si mueves el ratón, me detengo, y con «suelta el control» lo dejo.", _O143)
    _permiso143("copiloto", "Dejar que maneje el ratón y el teclado 15 minutos", "Solo hago lo que me vayas diciendo. Enviar, borrar o instalar vuelve a pedir tu permiso; pagos y claves los haces tú.", on_ok=ok,
                       on_no=lambda: J.reply("Vale, no toco nada.", _O143), ttl=120)
    return True


__all__ = ["cp143", "Raton143", "cp143_on", "cp143_off", "cp143_live", "cp143_dicho", "cp143_jobs", "copiloto143_voice"]
