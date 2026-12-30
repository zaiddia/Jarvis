"""12.143: «Mi PC» en la app del celular: la pantalla del computador en vivo, para verla y tocarla. Las reglas están en pcremoto.py.

Llega por el sobre cifrado de la app (nucleo/sincel126.py), nunca por la página web del panel. Hay que encenderlo en el PC y escribir el PIN.
Las ventanas privadas (claves, banco, pagos) no se mandan. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import base64
import hashlib
import io
import threading
import time

import candado as LK
import pcremoto as PR
import skills
from nucleo import J

pr143 = {"puerta": PR.Puerta(), "raton": None, "visto": 0.0}
_pr_lock143 = threading.Lock()
_O143P = "MI PC"


class Pantalla143:
    """La pantalla principal y el ratón de verdad."""

    def foto(self):
        from PIL import ImageGrab
        return J.pa158_tapa(ImageGrab.grab().convert("RGB"))

    def titulo(self):
        h = skills.user32.GetForegroundWindow() if skills.user32 else 0
        return skills._title_of(h) if h else ""

    def tam(self):
        return tuple(skills.pyautogui.size())

    def raton(self):
        x, y = skills.pyautogui.position()
        w, h = self.tam()
        return x / w, y / h

    def toque(self, tipo, x, y, x2=0, y2=0, n=0):
        g = skills.pyautogui
        if tipo == "rueda":
            g.moveTo(x, y)
            g.scroll(n)
        elif tipo == "mover":
            g.moveTo(x, y)
        elif tipo == "arrastre":
            g.moveTo(x, y)
            g.dragTo(x2, y2, duration=0.25, button="left")
        else:
            g.click(x, y, clicks=2 if tipo == "doble" else 1, interval=0.08, button="right" if tipo == "derecho" else "left")

    def texto(self, t):
        import pyperclip
        try:
            old = pyperclip.paste()
        except Exception:                                    # noqa: BLE001
            old = None
        pyperclip.copy(t)
        skills.pyautogui.hotkey("ctrl", "v")
        if old is not None:
            time.sleep(0.25)
            pyperclip.copy(old)

    def tecla(self, k):
        skills.pyautogui.hotkey(*k)


def _pantalla143():
    if pr143["raton"] is None:
        pr143["raton"] = Pantalla143()
    return pr143["raton"]


def pr143_cierra(aviso=""):
    if not pr143["puerta"].cierra():
        return False
    J.log_terminal("El celular dejó de ver la pantalla." + (f" ({aviso})" if aviso else ""), _O143P)
    J.socketio.emit("mipc", {"on": False})
    return True


def pr143_jobs():
    pu = pr143["puerta"]
    return [{"t": "Tu celular ve esta pantalla", "s": -1, "paso": "Di «quita mi PC del celular» para cortarlo"}] if pu.s and pu.t() <= pu.vence else []


def pr143_recibe(d):
    """Lo que pide la app, ya descifrado. → dict con «ok» o «error»; «cerrada» si hay que volver a poner el PIN."""
    if not J.settings.get("phone_screen"):
        return {"error": "Está apagado en el PC. Frente a él, dile a Jarvis: «activa mi PC en el celular».", "cerrada": True}
    if J.alto124["on"]:
        pr143_cierra()
        return {"error": "Jarvis está en parada de emergencia.", "cerrada": True}
    if not J.IS_WIN and pr143["raton"] is None:
        return {"error": "Solo funciona con un PC con Windows.", "cerrada": True}
    op, pu, p = str(d.get("op") or ""), pr143["puerta"], _pantalla143()
    if op == "entrar":
        if not J.settings.get("lock_pin_hash"):
            return {"error": "Primero crea tu PIN en el PC: di «pon un PIN».", "cerrada": True}
        with _pr_lock143:
            s, why = pu.entra(lambda: LK.check(str(d.get("pin") or ""), J.settings["lock_pin_hash"]))
        if not s:
            J.log_terminal(f"Mi PC: {why}", "AVISO")
            return {"error": why, "cerrada": True}
        J.log_terminal("El celular está viendo la pantalla.", _O143P)
        J.notify("Tu celular está viendo y manejando esta pantalla. Si no eres tú, di «quita mi PC del celular».", _O143P)
        J.socketio.emit("mipc", {"on": True})
        return {"ok": True, "s": s}
    if not pu.vale(d.get("s")):
        return {"error": "La sesión se cerró. Escribe tu PIN otra vez.", "cerrada": True}
    if op == "salir":
        pr143_cierra()
        return {"ok": True}
    try:
        privada = bool(J.SENSITIVE_TITLES.search(p.titulo() or ""))
        if op == "ver":
            if privada:
                return {"ok": True, "privada": True}
            img = p.foto()
            ancho = max(480, min(1600, int(d.get("ancho") or 1000)))
            if img.width > ancho:
                img = img.resize((ancho, round(img.height * ancho / img.width)))
            h = hashlib.blake2b(img.tobytes(), digest_size=8).hexdigest()
            rx, ry = p.raton()
            if h == d.get("h"):
                return {"ok": True, "h": h, "r": [round(rx, 4), round(ry, 4)]}
            b = io.BytesIO()
            img.save(b, "JPEG", quality=max(30, min(85, int(d.get("cal") or 55))))
            return {"ok": True, "h": h, "w": img.width, "a": img.height, "img": base64.b64encode(b.getvalue()).decode(), "r": [round(rx, 4), round(ry, 4)]}
        if privada and op != "tecla":
            return {"error": "Hay una ventana privada delante (claves, banco o pagos): eso se hace en el PC."}
        w, a = p.tam()
        if op == "toque":
            t = str(d.get("tipo") or "")
            if t not in PR.TOQUES:
                return {"error": "Ese toque no existe."}
            x, y = int(PR.frac(d.get("x")) * (w - 1)), int(PR.frac(d.get("y")) * (a - 1))
            x2, y2 = (int(PR.frac(d.get("x2")) * (w - 1)), int(PR.frac(d.get("y2")) * (a - 1))) if t == "arrastre" else (0, 0)
            p.toque(t, x, y, x2, y2, max(-1500, min(1500, int(d.get("n") or 0))))
            return {"ok": True}
        if op == "texto":
            t = str(d.get("t") or "")[:2000]
            if t:
                p.texto(t)
            return {"ok": True}
        if op == "tecla":
            k = PR.TECLAS.get(str(d.get("k") or ""))
            if not k or privada and k not in (["esc"], ["alt", "tab"], ["win", "d"]):
                return {"error": "Esa tecla no se puede ahora."}
            p.tecla(k)
            return {"ok": True}
    except (TypeError, ValueError):
        return {"error": "Eso quedó fuera de la pantalla."}
    except Exception as e:                                   # noqa: BLE001  (pantalla bloqueada, permiso de administrador…)
        J.log_terminal(f"Mi PC: {e}", "AVISO")
        return {"error": "Windows no me deja ver o tocar la pantalla en este momento (¿está bloqueada o pide permiso de administrador?)."}
    return {"error": "No entendí."}


def pcremoto143_voice(text, t):
    o = PR.orden(t)
    if not o:
        return False
    if o == "off":
        J.settings["phone_screen"] = False
        pr143_cierra("lo apagaste")
        J.save_settings_file()
        J.reply("Listo: tu celular ya no puede ver ni manejar esta pantalla.", _O143P)
        return True
    if getattr(J._tl, "remote", False) or getattr(J._tl, "via", None):
        J.reply("Eso se enciende frente al computador, por seguridad.", _O143P)
        return True
    if not J.settings.get("lock_pin_hash"):
        J.reply("Primero necesito que crees tu PIN: di «pon un PIN». Después repíteme «activa mi PC en el celular».", _O143P)
        return True
    J.settings["phone_screen"] = True
    J.save_settings_file()
    J.reply("Listo. En la app del celular, abre «PC» y toca «Ver mi PC»: te pide el PIN. Funciona en la misma wifi y con la app 1.5 o más nueva." +
            ("" if J.settings.get("mobile_enabled") else " Falta encender el panel del celular en Ajustes › Windows y celular."), _O143P)
    return True


__all__ = ["pr143", "Pantalla143", "pr143_cierra", "pr143_recibe", "pr143_jobs", "pcremoto143_voice"]
