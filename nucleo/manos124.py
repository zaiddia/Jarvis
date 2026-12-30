"""12.124: Jarvis pulsa botones y llena campos en los programas de Windows: «pulsa Guardar en Word», «escribe Séptimo en el
campo Curso», «¿qué botones hay?».

Usa UI Automation (la forma en que Windows describe cada botón). Lo que envía, borra, instala o no se deshace pide tu «sí»;
pagos, contraseñas y ventanas protegidas son tuyos. Después de pulsar mira si algo cambió y lo dice tal cual.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import queue
import re
import threading
import time

import manos as MN
import skills
from nucleo import J

mn124 = {"backend": None, "q": None, "th": None}


class Uia124:
    """Lo que toca Windows de verdad. Todo corre en un hilo propio (UI Automation usa COM)."""
    BOTONES = ("ButtonControl", "HyperlinkControl", "MenuItemControl", "TabItemControl", "CheckBoxControl", "RadioButtonControl", "ListItemControl",
               "SplitButtonControl", "TreeItemControl")
    CAMPOS = ("EditControl", "ComboBoxControl", "DocumentControl")
    NOMBRE = {"ButtonControl": "botón", "SplitButtonControl": "botón", "HyperlinkControl": "enlace", "MenuItemControl": "menú", "TabItemControl": "pestaña",
              "CheckBoxControl": "casilla", "RadioButtonControl": "opción", "ListItemControl": "elemento", "TreeItemControl": "elemento"}

    def ventana(self, nombre=""):
        """(hwnd, título) de la ventana: la que se nombró o la última que usabas."""
        if nombre:
            q = MN.norm(nombre)
            best = max(((MN.encaja(q, w["title"] + " " + self.programa(w["pid"])), w) for w in skills.list_windows() if w.get("title")),
                       key=lambda t: t[0], default=(0, None))
            return (best[1]["hwnd"], best[1]["title"]) if best[0] >= 0.72 else (0, "")
        h = skills.target_window()
        return h, skills._title_of(h)

    @staticmethod
    def programa(pid):
        try:
            import psutil
            return re.sub(r"\.exe$", "", psutil.Process(pid).name(), flags=re.I)
        except Exception:                               # noqa: BLE001
            return ""

    def abiertas(self):
        return [w["title"] for w in skills.list_windows() if w.get("title")]

    def titulo(self, h):
        return skills._title_of(h)

    def exe(self, h):
        return self.programa(skills._pid_of(h))

    def tecla(self, h, teclas):
        """12.128: un atajo de teclado, solo si esa ventana de verdad quedó adelante."""
        import pyautogui
        skills.focus_window(h)
        time.sleep(0.25)
        if skills.user32.GetForegroundWindow() != h:
            raise RuntimeError("esa ventana no quedó adelante, así que no pulsé la tecla")
        pyautogui.hotkey(*teclas)
        time.sleep(0.2)

    def protegida(self, h):
        pid = skills._pid_of(h)
        if pid == os.getpid():
            return "esa ventana es mía: ahí pulsas tú"
        name = self.programa(pid)
        if not name:
            return "ese programa corre con más permisos que yo y Windows no me deja tocarlo"
        return f"«{name}» es un programa protegido: ahí pulsas tú" if name.lower() in MN.PROTEGIDOS else ""

    def escanear(self, h, tipos, limite=1500, segundos=5.0):
        import uiautomation as auto
        out, t0 = [], time.time()
        walk = auto.WalkControl(auto.ControlFromHandle(h), includeTop=False, maxDepth=30)
        while limite > 0 and time.time() - t0 < segundos:
            limite -= 1
            try:
                c, _d = next(walk)
            except Exception:                           # noqa: BLE001  (se acabó, o la ventana cambió a mitad de la lectura)
                break
            try:
                ty = c.ControlTypeName
                if ty not in tipos or c.IsOffscreen:
                    continue
                r = c.BoundingRectangle
                if r.width() < 3 or r.height() < 3:
                    continue
                name = (c.Name or "").strip() or (c.HelpText or "").strip()
                if name or ty in self.CAMPOS:
                    out.append({"nombre": name[:200], "tipo": self.NOMBRE.get(ty, "campo"), "x": r.left, "y": r.top, "w": r.width(), "h": r.height(), "activo": bool(c.IsEnabled),
                                "clave": bool(c.IsPassword), "c": c})
            except Exception:                           # noqa: BLE001  (el control desapareció mientras se leía)
                continue
        return out

    def huella(self, h):
        try:
            return hash((skills._title_of(h), skills.user32.GetForegroundWindow(),
                         tuple((i["nombre"], i["tipo"], i["x"], i["y"], i["activo"]) for i in self.escanear(h, self.BOTONES + self.CAMPOS, 400, 1.5))))
        except Exception:                               # noqa: BLE001
            return time.time()

    def pulsar(self, h, it):
        import uiautomation as auto
        c, r = it["c"], it["c"].BoundingRectangle
        if (c.Name or c.HelpText or "").strip()[:200] != it["nombre"] or abs(r.left - it["x"]) > 6 or abs(r.top - it["y"]) > 6:
            raise RuntimeError(f"«{it['nombre']}» se movió o cambió antes de pulsarlo: no lo pulsé")
        for pid, act in ((auto.PatternId.InvokePattern, "Invoke"), (auto.PatternId.TogglePattern, "Toggle"), (auto.PatternId.SelectionItemPattern, "Select"),
                         (auto.PatternId.ExpandCollapsePattern, "Expand")):
            p = c.GetPattern(pid)
            if p:
                getattr(p, act)()
                return
        skills.focus_window(h)
        time.sleep(0.25)
        top = auto.ControlFromPoint(r.xcenter(), r.ycenter())
        if top is None or top.GetTopLevelControl().NativeWindowHandle != h:
            raise RuntimeError("hay otra ventana encima de ese botón")
        c.Click(simulateMove=False, waitTime=0.1)

    def escribir(self, h, it, texto):
        import uiautomation as auto
        c = it["c"]
        p = c.GetPattern(auto.PatternId.ValuePattern)
        if not p:
            raise RuntimeError("ese campo no deja que otro programa escriba")
        if p.IsReadOnly:
            raise RuntimeError("ese campo es de solo lectura")
        p.SetValue(texto)
        time.sleep(0.15)
        return p.Value or ""


def _worker124():
    ini = None
    try:
        import uiautomation as auto
        auto.Logger.SetLogFile("")                     # sin dejar @AutomationLog.txt por ahí
        ini = auto.UIAutomationInitializerInThread()
        ini.__enter__()
    except Exception:                                   # noqa: BLE001
        ini = None
    q = mn124["q"]
    while mn124["q"] is q:
        fn, box = q.get()
        try:
            box["r"] = fn()
        except Exception as e:                          # noqa: BLE001
            box["e"] = e
        box["ev"].set()


def _run124(fn, timeout=40):
    if mn124["th"] is None or not mn124["th"].is_alive():
        mn124["q"] = queue.Queue()
        mn124["th"] = threading.Thread(target=_worker124, daemon=True, name="manos")
        mn124["th"].start()
    box = {"ev": threading.Event()}
    mn124["q"].put((fn, box))
    if not box["ev"].wait(timeout):
        mn124["th"] = None                              # ese hilo quedó esperando a la ventana: el próximo usa otro
        raise RuntimeError("la ventana no respondió a tiempo")
    if "e" in box:
        raise box["e"]
    return box.get("r")


def _back124():
    if mn124["backend"] is None:
        mn124["backend"] = Uia124()
    return mn124["backend"]


def _where124(que):
    """«guardar en word» → (ventana, título, «guardar»): la parte de «en …» solo cuenta si es una ventana abierta."""
    b = _back124()
    m = re.match(r"^(.+)\s+(?:en|de)\s+(?:la\s+ventana\s+(?:de\s+)?|el\s+programa\s+)?(.+)$", que, re.I)
    if m:
        h, title = b.ventana(m.group(2))
        if h:
            return h, title, m.group(1).strip(" «»\"")
    h, title = b.ventana()
    return h, title, que


def _guard124(h, title):
    if title and J.SENSITIVE_TITLES.search(title):
        raise RuntimeError("esa ventana parece privada (contraseñas, banco o pagos): ahí pulsas tú")
    why = _back124().protegida(h)
    if why:
        raise RuntimeError(why)


def mn124_press(que):
    """→ frase. Con algo grave, pide permiso y la acción queda pendiente."""
    b = _back124()
    h, title, que = _where124(que)
    if not h:
        return "No veo ninguna ventana abierta donde pulsar."
    _guard124(h, title)
    items = b.escanear(h, Uia124.BOTONES)
    r, it = MN.escoger(items, que)
    if r == "nada":
        near = [i["nombre"] for i in items if i["tipo"] == "botón" and i["activo"]][:6]
        return f"No veo «{que}» en {title or 'esa ventana'}." + (f" Veo: {', '.join(near)}." if near else "")
    if r == "varios":
        return f"Hay {len(it)} que se llaman así: " + "; ".join(f"{i['nombre']} ({i['tipo']})" for i in it[:4]) + f". Repítelo diciendo cuál: «pulsa el segundo {que}»."
    if not it["activo"]:
        return f"«{it['nombre']}» está apagado en este momento, así que no se puede pulsar."
    p = J.pa158_permiso(h, title, it)
    if p == "tuyo":
        return f"«{it['nombre']}» es un pago o una clave: eso lo haces tú."

    def go():
        if J.alto124["on"]:
            return "Estoy en parada de emergencia: no pulsé nada."
        antes = b.huella(h)
        b.pulsar(h, it)
        for _ in range(12):
            time.sleep(0.12)
            if b.huella(h) != antes:
                return f"Pulsé «{it['nombre']}» en {title or 'la ventana'}."
        return f"Pulsé «{it['nombre']}», pero no veo que haya cambiado nada."
    if p == "permiso":
        def ok():
            try:
                J.notify(_run124(go), "MANOS")
            except Exception as e:                      # noqa: BLE001
                J.notify(f"No lo pulsé: {str(e)[:160]}.", "MANOS")
        J.request_approval("manos", f"Pulsar «{it['nombre']}» en {title[:60]}", "Puede llegar a otras personas o no poderse deshacer.", on_ok=ok,
                           on_no=lambda: J.reply("Vale, no lo pulso.", "MANOS"), ttl=300)
        return ""
    return go()


def mn124_type(texto, campo):
    b = _back124()
    h, title, campo = _where124(campo)
    if not h:
        return "No veo ninguna ventana abierta donde escribir."
    _guard124(h, title)
    items = b.escanear(h, Uia124.CAMPOS)
    r, it = MN.escoger([i for i in items if i["nombre"]], campo)
    if r == "nada":
        return f"No veo el campo «{campo}» en {title or 'esa ventana'}." + (" Veo: " + ", ".join(i["nombre"] for i in items if i["nombre"])[:200] + "." if items else "")
    if r == "varios":
        return f"Hay {len(it)} campos que se llaman así: repítelo con «el primer {campo}» o «el segundo {campo}»."
    if it["clave"] or MN.AW.es_secreto({"texto": it["nombre"]}):
        return "Ese campo es de una clave o una tarjeta: lo llenas tú."
    if J.pa158_pregunta(h, title):                      # 12.158: pediste aprobar cada cosa en este programa
        def ok():
            try:
                _run124(lambda: b.escribir(h, it, texto))
                J.notify(f"Escribí en «{it['nombre']}».", "MANOS")
            except Exception as e:                      # noqa: BLE001
                J.notify(f"No lo escribí: {str(e)[:160]}.", "MANOS")
        J.request_approval("manos", f"Escribir «{texto[:40]}» en {title[:60]}", "Pediste aprobar cada cosa que haga en este programa.", on_ok=ok, on_no=lambda: J.reply("Vale, no escribo.", "MANOS"), ttl=300)
        return ""
    now = b.escribir(h, it, texto)
    return f"Escribí «{texto[:80]}» en «{it['nombre']}»." if MN.norm(texto) in MN.norm(now) else f"Escribí en «{it['nombre']}», pero no pude comprobar cómo quedó."


def mn124_list():
    b = _back124()
    h, title = b.ventana()
    if not h:
        return "No veo ninguna ventana abierta."
    _guard124(h, title)
    names = list(dict.fromkeys(i["nombre"] for i in b.escanear(h, Uia124.BOTONES) if i["activo"] and i["tipo"] in ("botón", "menú", "pestaña")))
    return f"En {title or 'la ventana'} veo: " + ", ".join(names[:12]) + (f" y {len(names) - 12} más." if len(names) > 12 else ".") if names else \
        "Esa ventana no me dice qué botones tiene (algunos programas no los describen)."


def manos124_voice(text, t):
    o = MN.orden(text, t)
    if not o:
        return False
    if getattr(J._tl, "remote", False) or getattr(J._tl, "via", None):
        J.reply("Solo pulso botones si estás frente al computador.", "MANOS")
        return True
    if mn124["backend"] is None:
        if not J.IS_WIN:
            J.reply("Pulsar botones de otros programas solo funciona en Windows.", "MANOS")
            return True
        try:
            __import__("uiautomation")
        except Exception:                               # noqa: BLE001
            J.reply("Falta un componente (uiautomation): ejecuta instalar.bat o reinstala la última versión.", "MANOS")
            return True
    try:
        msg = _run124((lambda: mn124_press(o[1])) if o[0] == "pulsar" else (lambda: mn124_type(o[1], o[2])) if o[0] == "escribir" else mn124_list)
    except Exception as e:                              # noqa: BLE001
        msg = f"No lo hice: {str(e)[:180]}."
    if msg:
        J.reply(msg, "MANOS")
    return True


__all__ = ["mn124", "Uia124", "mn124_press", "mn124_type", "mn124_list", "manos124_voice"]
