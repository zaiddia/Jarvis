"""12.137: «guíame para poner bordes en Word»: Jarvis marca en tu pantalla el siguiente botón, espera tu clic y sigue con el otro. Y «déjame
encerrar algo» (o Ctrl+Alt+A): encierras o subrayas con el ratón y preguntas.

Jarvis solo mira y marca: los clics y lo que se escribe son tuyos. No funciona en ventanas privadas (contraseñas, bancos, pagos).
La lógica está en guiado.py y las ventanas transparentes en capa137.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import tempfile
import threading
import time
import uuid

import guiado as GD
import manos as MN
import skills
from nucleo import J
from nucleo.capa137 import Marca137
from nucleo.manos124 import _back124, _guard124, _run124

_O137 = "GUÍA"
ESPERA137 = 240                    # segundos sin que hagas nada y la guía se cierra sola
gu137 = {"on": False, "stop": False, "cmd": "", "haz": "", "vista": None, "marca": None}
en137 = {"busy": False}


class Vista137:
    """Lo que la guía mira de Windows (en las pruebas se cambia por una de mentira)."""

    def __init__(self):
        self.b = _back124()

    def frente(self):
        return self.b.ventana()

    def guarda(self, h, titulo):
        _guard124(h, titulo)

    def controles(self, h):
        """Los de la ventana y los de los menús que ese programa tenga desplegados (que Windows trata como ventanas aparte)."""
        out = []
        for v in [*self._menus(h), h]:
            try:
                out += [c for c in self.b.escanear(v, self.b.BOTONES + self.b.CAMPOS, 900, 3.0) if not c["clave"] and c["nombre"]]
            except Exception:                              # noqa: BLE001  (el menú se cerró mientras se leía)
                if v == h:
                    raise
        return out[:GD.MAX_CONTROLES]

    def _menus(self, h):
        import ctypes
        from ctypes import wintypes as W
        u = ctypes.windll.user32
        pid, out = skills._pid_of(h), []

        @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        def ve(w, _l):
            if w != h and u.IsWindowVisible(w):
                p = W.DWORD()
                u.GetWindowThreadProcessId(w, ctypes.byref(p))
                buf = ctypes.create_unicode_buffer(80)
                u.GetClassNameW(w, buf, 80)
                if p.value == pid and re.search(r"#32768|popup|menu|tool window|dropdown|flyout", buf.value, re.I) and "tooltip" not in buf.value.lower():
                    out.append(w)
            return len(out) < 4
        u.EnumWindows(ve, 0)
        return out

    def raton(self):
        """(¿botón izquierdo abajo?, (x, y), ¿Enter o Tab?)"""
        import ctypes
        k = ctypes.windll.user32.GetAsyncKeyState
        return bool(k(0x01) & 0x8000), J._pt_cursor(), bool((k(0x0D) | k(0x09)) & 0x8000)

    def pantalla(self):
        return J._pt_virtual()

    def escala(self):
        import ctypes
        try:
            return ctypes.windll.user32.GetDpiForSystem() / 96
        except Exception:                                  # noqa: BLE001
            return 1.0


def _gu_marca137(c, texto):
    v, m = gu137["vista"], gu137["marca"]
    pan = v.pantalla()
    abajo = c["y"] + c["h"] + 110 < pan[1] + pan[3]
    img, dx, dy = GD.marco(max(12, min(c["w"], 900)), max(12, min(c["h"], 500)), texto, abajo, v.escala())
    x, y = GD.ubica(c, img.size, pan, dx, dy)
    if not m.pon(img, x, y):
        raise RuntimeError("Windows no me dejó dibujar la marca en la pantalla")


def _gu_espera137(c, h, ctl):
    """Espera a que hagas el paso. → "hecho" | "otro" (hiciste clic en otra parte y la ventana cambió) | "sigue" | "otra" | "para" | "tiempo"."""
    v, t0, campo, escribiendo = gu137["vista"], time.time(), c["tipo"] == "campo", False
    abajo_antes = v.raton()[0]
    while time.time() - t0 < ESPERA137:
        time.sleep(0.04)
        if gu137["stop"] or J.alto124["on"]:
            return "para"
        cmd, gu137["cmd"] = gu137["cmd"], ""
        if cmd in ("sigue", "otra"):
            return cmd
        aba, p, tecla = v.raton()
        if escribiendo and tecla:
            return "hecho"
        if aba and not abajo_antes:
            t0 = time.time()
            if GD.dentro(p, c):
                if not campo:
                    return "hecho"
                if not escribiendo:
                    escribiendo = True
                    gu137["marca"].quita()
                    J.reply("Escribe ahí. Al terminar pulsa Enter o Tab, o di «siguiente».", _O137)
            elif not escribiendo:
                time.sleep(0.9)
                h2, _t = _run124(v.frente)
                if h2 != h or [(x["nombre"], x["tipo"]) for x in _run124(lambda: v.controles(h2))] != [(x["nombre"], x["tipo"]) for x in ctl]:
                    return "otro"
        abajo_antes = aba
    return "tiempo"


def _gu_mira137(meta):
    """Un programa que no describe sus botones: la IA con visión busca el punto en una captura. → control de mentira o None, y la nota."""
    r = J.gv_find(meta)
    try:
        from PIL import Image
        with Image.open(r["imagen"]):
            pass
        os.remove(r["imagen"])
    except OSError:
        pass
    if not r["encontrado"]:
        return None, r["nota"]
    w, h = skills.pyautogui.size()
    return {"nombre": r["que"] or "ahí", "tipo": "botón", "x": int(r["x"] * w) - 30, "y": int(r["y"] * h) - 22, "w": 60, "h": 44, "activo": True}, ""


def gu137_run(meta):
    """La guía completa. → lo que se dice al final ("" si la paraste tú)."""
    v, hechos, nota, mira = gu137["vista"], [], "", False
    for _ in range(GD.MAX_PASOS):
        h, titulo = _run124(v.frente)
        if not h:
            return "No veo ninguna ventana abierta. Abre el programa y vuelve a pedírmelo."
        _run124(lambda h=h, titulo=titulo: v.guarda(h, titulo))
        ctl = [] if mira else _run124(lambda h=h: v.controles(h))
        if len(ctl) >= 3:
            d = GD.lee(J.ai_chat([{"role": "user", "content": GD.prompt(meta, titulo, ctl, hechos, nota)}], json_mode=True, max_tokens=300), ctl)
            if gu137["stop"]:
                return ""
            if d["estado"] == "listo":
                return f"Eso era todo: {len(hechos)} paso{'s' if len(hechos) != 1 else ''}. Revisa que haya quedado como querías."
            if d["estado"] == "no":
                return f"Hasta aquí te puedo guiar: {d['porque'].rstrip('.') or 'no veo cómo seguir en esta ventana'}."
            c, haz = ctl[d["n"]], d["haz"] or f"Haz clic en «{ctl[d['n']]['nombre'][:40]}»"
        else:                                              # no describe sus botones, o dijiste «no lo veo»
            mira = False
            c, porque = _gu_mira137(meta + (". Ya hizo: " + "; ".join(hechos[-6:]) if hechos else ""))
            if gu137["stop"]:
                return ""
            if not c:
                return "No encuentro en la pantalla lo que sigue." + (f" {porque}" if porque else "")
            haz = f"Haz clic en «{c['nombre'][:40]}»"
        nota = ""
        if MN.permiso(c) != "ok" and "ojo" not in haz.lower():
            haz += ". Ojo: revisa antes, puede no deshacerse"
        gu137["haz"] = haz
        _gu_marca137(c, f"{len(hechos) + 1}. {haz}")
        J.reply(haz + ".", _O137)
        que = _gu_espera137(c, h, ctl)
        gu137["marca"].quita()
        if que == "para":
            return ""
        if que == "tiempo":
            return "Cerré la guía porque pasó un rato sin que hicieras clic. Di «guíame para…» y la empezamos otra vez."
        if que == "otra":
            nota, mira = f"dice que «{c['nombre'][:60]}» no está o no es: elige otro camino", True
            continue
        hechos.append(f"clic en otra parte (se le había señalado «{c['nombre'][:40]}»)" if que == "otro" else f"{'escribió en' if c['tipo'] == 'campo' else 'clic en'} «{c['nombre'][:60]}»")
        time.sleep(0.8)
    return f"Ya van {GD.MAX_PASOS} pasos, así que paro aquí. Dime «guíame para…» con lo que falta."


def gu137_stop():
    if not gu137["on"]:
        return False
    gu137["stop"] = True
    if gu137["marca"]:
        gu137["marca"].quita()
    return True


def _gu_lanza137(meta):
    gu137.update(on=True, stop=False, cmd="", haz="")

    def work():
        try:
            msg = gu137_run(meta)
        except J.AIError as e:
            msg = J.ai_error_reply(e)
        except Exception as e:                             # noqa: BLE001
            msg = f"No pude seguir con la guía: {str(e)[:160]}."
        finally:
            gu137["on"] = False
            try:
                gu137["marca"].cierra()
            except Exception:                              # noqa: BLE001
                pass
        if msg:
            J.notify(msg, _O137)
    J.start_job("Guiándote en la pantalla", work, "guiado")


# ============================================================================ ENCERRAR Y PREGUNTAR
def _en_captura137(puntos, pantalla):
    """La imagen de lo que encerraste, con tu trazo. Lanza PermissionError si la ventana es privada."""
    from PIL import ImageDraw, ImageGrab
    box = GD.caja(puntos, pantalla)
    if not box:
        return None
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    titulos = [J._pt_title_at(cx, cy), J._foreground_title(), *(J._pt_title_at(x, y) for x, y in ((box[0] + 2, box[1] + 2), (box[2] - 2, box[3] - 2)))]
    if any(t and J.SENSITIVE_TITLES.search(t) for t in titulos):
        raise PermissionError("ventana privada")
    J._pt_hide_overlays(True)
    time.sleep(0.3)
    try:
        img = J.pa158_tapa(ImageGrab.grab(bbox=box, all_screens=True).convert("RGB"), box[0], box[1])
    finally:
        J._pt_hide_overlays(False)
    ImageDraw.Draw(img).line([(x - box[0], y - box[1]) for x, y in puntos], fill=(229, 57, 53), width=4, joint="curve")
    path = os.path.join(tempfile.gettempdir(), f"jarvis_puntero_{uuid.uuid4().hex}.png")
    img.save(path)
    return {"ruta": path, "x": cx, "y": cy, "titulo": titulos[0], "t": time.time(), "encerrado": True}


def en137_encierra():
    """Ctrl+Alt+A o «déjame encerrar algo»: encierras, sueltas y preguntas. Si no preguntas nada, te dice qué es."""
    if en137["busy"] or J.pt100["busy"]:
        return False
    en137["busy"] = True
    try:
        pan = J._pt_virtual()
        puntos = J.capa137_encierra(pan)
        cap = _en_captura137(puntos, pan) if puntos else None
        if not cap:
            J.log_terminal("No encerraste nada: lo dejé así.", _O137)
            return False
        J._pt_wait(cap)
        return True
    except PermissionError:
        J.reply("Esa ventana parece privada (contraseñas, banco o pagos), así que no la miro.", _O137)
    except Exception as e:                                 # noqa: BLE001
        J.reply(f"No pude mirar lo que encerraste: {str(e)[:120]}.", _O137)
    finally:
        en137["busy"] = False
    return False


# ============================================================================ LO QUE SE DICE
def guiado137_voice(text, t):
    lejos = getattr(J._tl, "remote", False) or getattr(J._tl, "via", None) or getattr(J._tl, "in_job", False)
    if gu137["on"] and not lejos:
        o = GD.orden(t)
        if o == "para":
            gu137_stop()
            J.reply("Listo, quité la guía.", _O137)
            return True
        if o == "repite":
            J.reply(gu137["haz"] + "." if gu137["haz"] else "Todavía estoy mirando la ventana.", _O137)
            return True
        if o:
            gu137["cmd"] = o
            if o == "otra":
                J.reply("Lo busco otra vez.", _O137)
            return True
    if GD.encierra(t):
        if lejos or not J.IS_WIN:
            J.reply("Encerrar algo en la pantalla funciona en Windows, frente al computador.", _O137)
            return True
        J.reply("Enciérralo con el ratón y suelta. Con Esc o clic derecho lo cancelas.", _O137)
        threading.Thread(target=J.en137_encierra, daemon=True, name="encerrar").start()
        return True
    meta = GD.pedido(t)
    if not meta:
        return False
    if lejos:
        J.reply("La guía marca los botones en la pantalla del computador: pídemela cuando estés frente a él.", _O137)
        return True
    if gu137["on"]:
        J.reply("Ya te estoy guiando. Di «para la guía» y la cambiamos.", _O137)
        return True
    if gu137["vista"] is None:
        if not J.IS_WIN:
            J.reply("La guía en pantalla funciona en Windows.", _O137)
            return True
        try:
            __import__("uiautomation")
        except Exception:                                  # noqa: BLE001
            J.reply("Falta un componente (uiautomation): ejecuta instalar.bat o reinstala la última versión.", _O137)
            return True
        gu137.update(vista=Vista137(), marca=Marca137())
    J.reply("Te voy marcando cada paso en la pantalla y tú haces los clics. Di «no lo veo» si no aparece, o «para la guía» para terminar.", _O137)
    _gu_lanza137(meta)
    return True


__all__ = ["Vista137", "en137", "en137_encierra", "gu137", "gu137_run", "gu137_stop", "guiado137_voice"]
