"""12.158: «numera los botones» pone un número sobre cada botón de la ventana y «clic en el 2» lo pulsa; «¿dónde está el botón de imprimir?»
lo encierra en un círculo sobre tu propia pantalla. Los botones los describe Windows (UI Automation): no se gasta IA, salvo que
el programa no describa sus botones y haya que mirar la imagen. La lógica está en numeros.py. Los nombres globales se usan como J.<nombre>.
"""
import threading
import time

import guiado as GD
import manos as MN
import numeros as NU
import skills
from nucleo import J
from nucleo.capa137 import Marca137
from nucleo.guiado137 import Vista137
from nucleo.manos124 import _back124, _guard124, _run124

_O158N = "PANTALLA"
DURA158 = 90                       # segundos sin usarlos y los números se quitan solos
CIRCULO158 = 25
nu158 = {"on": False, "items": [], "h": 0, "titulo": "", "area": None, "hasta": 0.0, "vez": 0, "vista": None, "marca": None}
ci158 = {"on": False, "vez": 0, "marca": None}
_nu_lock158 = threading.RLock()


class Vista158(Vista137):
    def area(self, h):
        """(x, y, ancho, alto) de la ventana, recortada a la pantalla."""
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        if not skills.user32.IsWindow(h) or skills.user32.IsIconic(h) or not skills.user32.GetWindowRect(wintypes.HWND(h), ctypes.byref(r)):
            return None
        vx, vy, vw, vh = self.pantalla()
        x1, y1, x2, y2 = max(r.left, vx), max(r.top, vy), min(r.right, vx + vw), min(r.bottom, vy + vh)
        return (x1, y1, x2 - x1, y2 - y1) if x2 - x1 > 40 and y2 - y1 > 40 else None

    def controles(self, h):
        out = []
        for v in [*self._menus(h), h]:
            try:
                out += [c for c in self.b.escanear(v, self.b.BOTONES + self.b.CAMPOS, 1500, 3.0) if not c["clave"]]
            except Exception:                              # noqa: BLE001  (el menú se cerró mientras se leía)
                if v == h:
                    raise
        return out

    def adelante(self, h):
        """¿Sigue esa ventana al frente? (la del propio Jarvis no cuenta)"""
        f = skills.user32.GetForegroundWindow()
        return f == h or not f or skills._pid_of(f) in (skills.OWN_PID, skills._pid_of(h))

    def clic(self, h, it, boton):
        skills.focus_window(h)
        time.sleep(0.2)
        import uiautomation as auto
        x, y = it["x"] + it["w"] // 2, it["y"] + it["h"] // 2
        top = auto.ControlFromPoint(x, y)
        if top is None or skills._pid_of(top.GetTopLevelControl().NativeWindowHandle) != skills._pid_of(h):
            raise RuntimeError("hay otra ventana encima de ese botón")
        skills.pyautogui.click(x, y, clicks=2 if boton == "doble" else 1, interval=0.08, button="right" if boton == "derecho" else "left")


def _nu_lista158():
    """→ "" si se puede, o por qué no."""
    if nu158["vista"] is None:
        if not J.IS_WIN:
            return "Marcar los botones en la pantalla funciona en Windows."
        try:
            __import__("uiautomation")
        except Exception:                                  # noqa: BLE001
            return "Falta un componente (uiautomation): ejecuta instalar.bat o reinstala la última versión."
        nu158.update(vista=Vista158(), marca=Marca137())
    if ci158["marca"] is None:
        ci158["marca"] = Marca137()
    return ""


def nu158_pon():
    """Numera la ventana en la que estás. → cuántos."""
    v = nu158["vista"]
    with _nu_lock158:
        h, titulo = _run124(v.frente)
        if not h:
            raise RuntimeError("no veo ninguna ventana abierta")
        _run124(lambda: v.guarda(h, titulo))
        if nu158["on"]:
            nu158["marca"].quita()
        area = v.area(h)
        items = NU.escoge(_run124(lambda: v.controles(h)), area) if area else []
        if not items:
            nu158_quita()
            return 0
        if not nu158["marca"].pon(NU.dibuja(items, area, v.escala()), area[0], area[1]):
            raise RuntimeError("Windows no me dejó dibujar los números")
        nu158.update(on=True, items=items, h=h, titulo=titulo, area=area, hasta=time.time() + DURA158, vez=nu158["vez"] + 1)
        threading.Thread(target=_nu_vigila158, args=(nu158["vez"],), daemon=True, name="numeros").start()
        return len(items)


def nu158_quita():
    if not nu158["on"]:
        return False
    nu158.update(on=False, items=[])
    nu158["marca"].quita()
    return True


def _nu_vigila158(vez):
    """Si mueves, cierras o cambias de ventana, los números ya no corresponden: se quitan."""
    v = nu158["vista"]
    while nu158["on"] and nu158["vez"] == vez:
        time.sleep(0.3)
        try:
            bien = v.area(nu158["h"]) == nu158["area"] and v.adelante(nu158["h"]) and time.time() < nu158["hasta"] and not J.alto124["on"]
        except Exception:                                  # noqa: BLE001
            bien = False
        if not bien:
            with _nu_lock158:
                if nu158["vez"] == vez:
                    nu158_quita()
            return


def _nu_hace158(o):
    """→ lo que se dice; "" si quedó esperando tu permiso."""
    n = o[-1]
    if not 1 <= n <= len(nu158["items"]):
        return f"No hay un {n}: los números van del 1 al {len(nu158['items'])}."
    it, h, titulo, v, b = nu158["items"][n - 1], nu158["h"], nu158["titulo"], nu158["vista"], _back124()
    nombre = it["nombre"] or f"el campo {n}"
    _run124(lambda: _guard124(h, titulo))
    campo = it["tipo"] == "campo"
    if o[0] == "escribe" and (not campo or it.get("clave") or MN.AW.es_secreto({"texto": it["nombre"]})):
        return f"El {n} ({nombre[:50]}) no es un campo donde yo pueda escribir."
    p = J.pa158_permiso(h, titulo, it)
    if p == "tuyo":
        return f"«{nombre[:50]}» es un pago o una clave: eso lo haces tú."

    def go():
        if J.alto124["on"]:
            return "Estoy en parada de emergencia: no toqué nada."
        antes = b.huella(h)
        if o[0] == "escribe":
            now = b.escribir(h, it, o[1])
            return f"Escribí «{o[1][:60]}» en «{nombre[:50]}»" + ("." if MN.norm(o[1]) in MN.norm(now) else ", pero no pude comprobar cómo quedó.")
        if o[0] == "clic" and not campo:
            b.pulsar(h, it)
        else:
            v.clic(h, it, o[0])
        for _ in range(10):
            time.sleep(0.12)
            if campo or b.huella(h) != antes:
                return f"Listo, {'puse el cursor en' if campo else 'clic en'} «{nombre[:50]}»."
        return f"Hice clic en «{nombre[:50]}», pero no veo que haya cambiado nada."

    def hace():
        nu158["marca"].quita()
        r = _run124(go)
        time.sleep(0.35)
        try:                                               # la ventana cambió: se numera otra vez para el siguiente paso
            nu158_pon()
        except Exception:                                  # noqa: BLE001
            nu158_quita()
        return r
    if p == "permiso":
        def ok():
            try:
                J.notify(hace(), _O158N)
            except Exception as e:                         # noqa: BLE001
                J.notify(f"No lo hice: {str(e)[:160]}.", _O158N)
        J.request_approval("manos", f"{'Escribir en' if o[0] == 'escribe' else 'Pulsar'} «{nombre[:60]}» en {titulo[:60]}", "Puede llegar a otras personas o no poderse deshacer, o es un programa en el que pediste aprobar cada clic.",
                           on_ok=ok, on_no=lambda: J.reply("Vale, no lo toco.", _O158N), ttl=300)
        return ""
    return hace()


# ============================================================================ «¿DÓNDE ESTÁ…?»
def ci158_busca(meta):
    """→ (control, título) o (None, por qué). Primero los nombres que da Windows; si no aparece, la IA; si no hay nombres, la imagen."""
    v = nu158["vista"]
    h, titulo = _run124(v.frente)
    if not h:
        return None, "No veo ninguna ventana abierta. Abre el programa y vuelve a pedírmelo."
    _run124(lambda: v.guarda(h, titulo))
    ctl = [c for c in _run124(lambda: v.controles(h)) if c["nombre"]]
    q = NU.limpia_meta(meta)
    if q and ctl:
        r, it = MN.escoger(ctl, q)
        if r != "nada":
            return (it if r == "uno" else it[0]), titulo
    if len(ctl) >= 3:
        try:
            ctl = ctl[:GD.MAX_CONTROLES]
            d = GD.lee(J.ai_chat([{"role": "user", "content": GD.prompt(meta, titulo, ctl, [], "solo quiere saber dónde está el primer clic")}], json_mode=True, max_tokens=300), ctl)
            if d["estado"] not in ("listo", "no"):
                return {**ctl[d["n"]], "haz": d["haz"]}, titulo
        except J.AIError:
            raise
        except Exception as e:                             # noqa: BLE001  (no entendí la respuesta: queda mirar la imagen)
            J.log_terminal(f"No supe elegir el botón por su nombre ({str(e)[:80]}); miro la imagen.", _O158N)
    from nucleo.guiado137 import _gu_mira137
    c, porque = _gu_mira137(meta)
    return (c, titulo) if c else (None, "No lo encuentro en lo que se ve ahora." + (f" {porque}" if porque else " Puede estar dentro de un menú: di «guíame para…» y te llevo paso a paso."))


def ci158_pon(c, texto):
    v, m = nu158["vista"], ci158["marca"]
    pan = v.pantalla()
    abajo = c["y"] + c["h"] + 110 < pan[1] + pan[3]
    img, dx, dy = NU.circulo(max(14, min(c["w"], 900)), max(14, min(c["h"], 500)), texto, abajo, v.escala())
    x, y = GD.ubica(c, img.size, pan, dx, dy)
    if not m.pon(img, x, y):
        raise RuntimeError("Windows no me dejó dibujar el círculo en la pantalla")
    ci158.update(on=True, vez=ci158["vez"] + 1)
    vez = ci158["vez"]

    def espera():
        t0, antes = time.time(), v.raton()[0]
        while ci158["on"] and ci158["vez"] == vez and time.time() - t0 < CIRCULO158:
            time.sleep(0.05)
            aba = v.raton()[0]
            if aba and not antes and time.time() - t0 > 0.5:   # hiciste clic: ya no hace falta
                break
            antes = aba
        if ci158["vez"] == vez:
            ci158_quita()
    threading.Thread(target=espera, daemon=True, name="circulo").start()


def ci158_quita():
    if not ci158["on"]:
        return False
    ci158["on"] = False
    ci158["marca"].quita()
    return True


def ci158_muestra(meta):
    """→ lo que se dice."""
    c, x = ci158_busca(meta)
    if c is None:
        return x
    ci158_pon(c, c["nombre"][:50])
    return f"Ahí está: «{c['nombre'][:60]}». El clic lo das tú." + (" Si quieres, di «guíame para…» y te llevo por todos los pasos." if c.get("haz") else "")


def donde158(goal):
    """Lo usa también «¿dónde le doy clic para…?» (12.76). → True si se encarga."""
    if getattr(J._tl, "remote", False) or getattr(J._tl, "via", None) or _nu_lista158():
        return False

    def work():
        try:
            msg = ci158_muestra(goal)
        except J.AIError as e:
            msg = J.ai_error_reply(e)
        except Exception as e:                             # noqa: BLE001
            msg = f"No pude mostrártelo: {str(e)[:160]}."
        J.notify(msg, _O158N)
    J.reply("Miro la ventana y te lo encierro…", _O158N)
    J.start_job("Buscando dónde hacer clic", work, "guia")
    return True


# ============================================================================ LO QUE SE DICE
def numeros158_voice(text, t):
    if ci158["on"] and MN.norm(text) in ("quita el circulo", "quitalo", "ya lo vi", "gracias ya lo vi", "borra el circulo", "listo ya lo vi"):
        ci158_quita()
        J.reply("Listo.", _O158N)
        return True
    lejos = getattr(J._tl, "remote", False) or getattr(J._tl, "via", None)
    o = NU.orden(text, nu158["on"] and not lejos)
    if o:
        if lejos:
            J.reply("Los números salen en la pantalla del computador: pídemelos cuando estés frente a él.", _O158N)
            return True
        if o[0] == "off":
            nu158_quita()
            J.reply("Quité los números.", _O158N)
            return True
        why = _nu_lista158()
        if why:
            J.reply(why, _O158N)
            return True
        try:
            if o[0] == "on":
                n = nu158_pon()
                msg = (f"Numeré {n} botones. Di «clic en el 2», «doble clic en el 5» o «escribe hola en el 3»; con «quita los números» los borro." if n else
                       "Este programa no me dice qué botones tiene, así que no los puedo numerar. Pregúntame «¿dónde está…?» y lo busco en la imagen.")
            else:
                msg = _nu_hace158(o)
        except Exception as e:                             # noqa: BLE001
            msg = f"No lo hice: {str(e)[:180]}."
        if msg:
            J.reply(msg, _O158N)
        return True
    q = NU.donde(text)
    if q and not lejos:
        if donde158(q):
            return True
        if not J.IS_WIN:
            J.reply(_nu_lista158() or "Marcar los botones en la pantalla funciona en Windows.", _O158N)
            return True
    return False


__all__ = ["Vista158", "nu158", "ci158", "nu158_pon", "nu158_quita", "ci158_busca", "ci158_muestra", "ci158_pon", "ci158_quita", "donde158", "numeros158_voice"]
