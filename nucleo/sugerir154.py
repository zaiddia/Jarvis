"""12.154: autocompletar en cualquier programa. Paras de escribir medio segundo, Jarvis te muestra cómo sigue la frase y la tecla Tab la acepta.

Viene apagado. Encendido, lee solo el texto que está justo antes del cursor, nunca en campos de clave ni en ventanas de bancos o contraseñas. Si la
frase no se parece a una tuya de antes, ese trozo va a tu IA (nunca con nombres de tus estudiantes). La lógica está en sugerir.py.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import threading
import time

import datos
import estilo
import responder
import skills
import sugerir as SU
from nucleo import J
from nucleo.capa137 import Marca137
from nucleo.manos124 import _back124, _run124

sg154 = {"on": False, "th": None, "txt": "", "antes": "", "leido": "", "gen": 0, "frases": None, "sucio": 0, "dia": "", "ia": 0, "veces": 0, "aceptadas": 0, "ve": None}
PAUSA154 = 0.55


def _sg_ruta154():
    return os.path.join(J.CONFIG_DIR, "frases_propias.json")


def sg154_frases():
    if sg154["frases"] is None:
        try:
            d = datos.read_json(_sg_ruta154())
        except Exception:                               # noqa: BLE001
            d = None
        sg154["frases"] = [str(x) for x in d] if isinstance(d, list) else []
        for e in estilo.data.get("ejemplos") or []:     # lo que ya sabía de cómo escribes
            SU.guarda(sg154["frases"], SU.frases_de("\n" + str(e.get("texto") if isinstance(e, dict) else e) + "\n", responder.secreto))
    return sg154["frases"]


def _sg_guarda154():
    if sg154["sucio"]:
        sg154["sucio"] = 0
        try:
            datos.write_json(_sg_ruta154(), sg154["frases"])
        except OSError as e:
            J.note_error("AUTOCOMPLETAR", e)


class Ve154:
    """Lo que mira y escribe en Windows (en las pruebas se cambia por uno de mentira)."""

    def __init__(self):
        self.marca, self.tab = Marca137(), False

    def tick(self):
        import ctypes

        class LII(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
        li = LII()
        li.cbSize = ctypes.sizeof(li)
        ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
        return li.dwTime

    def frente(self):
        h = skills.user32.GetForegroundWindow()
        return h, skills._title_of(h), _back124().programa(skills._pid_of(h)) or ""

    def lee(self):
        """→ {"antes", "despues", "x", "y", "h"} del cursor, o None (campo de clave, selección, o un programa que no lo deja leer)."""
        def go():
            import uiautomation as auto
            c = auto.GetFocusedControl()
            if c is None or c.IsPassword or c.ControlTypeName not in ("EditControl", "DocumentControl", "ComboBoxControl", "PaneControl", "GroupControl"):
                return None
            v = c.GetPattern(auto.PatternId.ValuePattern)
            if v is not None and v.IsReadOnly:
                return None
            p = c.GetPattern(auto.PatternId.TextPattern)
            sel = p.GetSelection() if p else None
            if not sel or sel[0].GetText(2):
                return None
            r = sel[0]
            a = r.Clone()
            a.MoveEndpointByUnit(0, 0, -900, 0)
            d = r.Clone()
            d.MoveEndpointByUnit(1, 0, 30, 0)
            g = r.Clone()
            g.MoveEndpointByUnit(0, 0, -1, 0)
            q = [x for x in g.GetBoundingRectangles() if x.height() > 0]
            if not q:
                return None
            return {"antes": a.GetText(-1), "despues": d.GetText(-1), "x": q[-1].right, "y": q[-1].top, "h": q[-1].height()}
        return _run124(go, 3)

    def muestra(self, texto, d):
        import ctypes
        im = SU.dibujo(texto, d["h"])
        vx, vy, vw, vh = J._pt_virtual()
        x, y = d["x"] + 6, d["y"] + (d["h"] - im.height) // 2
        if x + im.width > vx + vw:                      # no cabe a la derecha: debajo del renglón
            x, y = max(vx, vx + vw - im.width), min(d["y"] + d["h"] + 4, vy + vh - im.height)
        if not self.marca.pon(im, x, y):
            return False
        if not self.tab:
            self.tab = bool(ctypes.windll.user32.RegisterHotKey(None, 154, 0x4000, 0x09))      # Tab es mío solo mientras se ve la sugerencia
        return self.tab

    def quita(self):
        if self.tab:
            import ctypes
            ctypes.windll.user32.UnregisterHotKey(None, 154)
            self.tab = False
        self.marca.quita()

    def tab_pulsado(self):
        import ctypes
        from ctypes import wintypes
        m, hit = wintypes.MSG(), False
        while ctypes.windll.user32.PeekMessageW(ctypes.byref(m), None, 0x0312, 0x0312, 1):
            hit = hit or m.wParam == 154
        return hit

    def escribe(self, texto):
        skills._paste_type(texto)


def _sg_puede154(ve):
    """→ (título, programa) si en la ventana de adelante se puede, o None."""
    if J.private_on() or J.lk_locked() or J.alto124["on"] or J.dk129["on"]:
        return None
    h, titulo, exe = ve.frente()
    if not h or SU.excluido(exe, J.settings.get("suggest_exclude", "")) or J.SENSITIVE_TITLES.search(titulo or ""):
        return None
    return titulo, exe


def _sg_pide154(antes, titulo, gen, tick):
    """En otro hilo: la IA rápida dice cómo sigue. Si mientras tanto seguiste escribiendo, no se muestra."""
    hoy = datetime.date.today().isoformat()
    if sg154["dia"] != hoy:
        sg154.update(dia=hoy, ia=0)
    if sg154["ia"] >= int(J.settings.get("suggest_daily", 200)) or J.state.get("ai") != "ok" or J.privacy_names_in(antes) or responder.secreto(antes):
        return
    sg154["ia"] += 1
    J._tl.fast_model = J.fast_model()
    try:
        d = J._extract_json(J.ai_chat([{"role": "user", "content": SU.prompt(antes, titulo, estilo.data.get("perfil", ""))}], json_mode=True, max_tokens=120))
    except Exception:                                   # noqa: BLE001  (sin cuota o sin red: no se sugiere y ya)
        return
    finally:
        J._tl.fast_model = ""
    s = SU.limpia(d, antes)
    if s and gen == sg154["gen"]:
        sg154["lista"] = (gen, tick, s)


def _sg_quita154(ve):
    if sg154["txt"]:
        sg154["txt"] = ""
        ve.quita()


def _sg_pon154(ve, texto, d):
    if ve.muestra(texto, d):
        sg154["txt"], sg154["veces"] = texto, sg154["veces"] + 1
    else:
        ve.quita()


def sg154_paso(ve, e, ahora):
    """Una vuelta del reloj (cada 0,1 s). e: lo que se recuerda entre vueltas."""
    tab = ve.tab_pulsado()
    if tab and sg154["txt"]:
        s = sg154["txt"]
        _sg_quita154(ve)
        ve.escribe(s)
        sg154["aceptadas"] += 1
        e.update(tick=None, hecho=None)
        return
    tick = ve.tick()
    if tick != e.get("tick"):
        e.update(tick=tick, t=ahora)
        sg154["gen"] += 1
        sg154["lista"] = None
        _sg_quita154(ve)
        return
    ya = sg154.get("lista")
    if ya and ya[0] == sg154["gen"] and e.get("d") and not sg154["txt"]:
        sg154["lista"] = None
        _sg_pon154(ve, ya[2], e["d"])
        return
    if ahora - e.get("t", ahora) < PAUSA154 or e.get("hecho") == tick:
        return
    e["hecho"] = tick
    w = _sg_puede154(ve)
    if not w:
        return
    d = ve.lee()
    if not d or d["antes"] == sg154["leido"]:           # moviste el ratón, no escribiste
        return
    sigue, sg154["leido"] = SU.siguio(sg154["leido"], d["antes"]), d["antes"]
    if not sigue:                                       # cambiaste de ventana o de lugar: eso ya estaba, no lo acabas de escribir
        return
    fr = sg154_frases()
    if SU.guarda(fr, SU.frases_de(d["antes"], responder.secreto)):
        sg154["sucio"] += 1
        if sg154["sucio"] >= 10:
            _sg_guarda154()
    if not SU.conviene(d["antes"], d["despues"]):
        return
    e["d"] = d
    s = SU.propia(d["antes"], fr)
    if s:
        _sg_pon154(ve, s, d)
        return
    threading.Thread(target=_sg_pide154, args=(d["antes"], w[0], sg154["gen"], tick), daemon=True, name="autocompletar").start()


def _sg_ciclo154():
    ve, e, fallos = sg154["ve"] or Ve154(), {}, 0
    try:
        while sg154["on"] and fallos < 20:
            time.sleep(0.1)
            try:
                sg154_paso(ve, e, time.time())
                fallos = max(0, fallos - 0.01)
            except Exception as x:                      # noqa: BLE001  (la ventana se cerró, o ese programa no deja leer)
                fallos += 1
                sg154["ultimo_error"] = f"{type(x).__name__}: {x}"
                _sg_quita154(ve)
    finally:
        ve.quita()
        _sg_guarda154()
    if sg154["on"]:
        sg154["on"] = False
        J.log_terminal(f"Autocompletado: lo apagué porque fallaba seguido ({sg154.get('ultimo_error', '')}).", "AVISO")


def sg154_pon(on):
    """→ por qué no se pudo, o ''"""
    if on:
        if not J.IS_WIN and sg154["ve"] is None:
            return "Eso funciona en Windows."
        if sg154["ve"] is None:
            try:
                __import__("uiautomation")
            except ImportError:
                return "Falta un componente (uiautomation): ejecuta instalar.bat o reinstala la última versión."
        if not sg154["on"] or not sg154["th"] or not sg154["th"].is_alive():
            sg154.update(on=True, leido="", th=threading.Thread(target=_sg_ciclo154, daemon=True, name="autocompletado"))
            sg154["th"].start()
    else:
        sg154["on"] = False
    return ""


def _sg_ajusta154(k, v):
    J.settings[k] = v
    J.save_settings_file()
    J.socketio.emit("settings_updated", J.public_settings())


def sugerir154_voice(text, t):
    p = SU.pide(t)
    if not p:
        return False
    if getattr(J._tl, "via", None) in ("enlace", "mcp"):
        J.reply("Eso lo enciendes tú, no un enlace ni otra IA.", "ESCRIBIR")
        return True
    if p[0] == "on":
        mal = sg154_pon(True)
        if not mal:
            _sg_ajusta154("suggest_on", True)
        J.reply(mal or "Listo. Escribe en Word, el correo o WhatsApp y, cuando pares un momento, te muestro cómo sigue la frase: con Tab la aceptas y si sigues escribiendo desaparece. "
                "Leo solo lo que está antes del cursor y, si no se parece a algo tuyo, ese trozo va a tu IA. En claves, bancos, Excel y programación no aparece.", "ESCRIBIR")
    elif p[0] == "off":
        sg154_pon(False)
        _sg_ajusta154("suggest_on", False)
        J.reply("Apagué el autocompletado.", "ESCRIBIR")
    elif p[0] in ("no_en", "si_en"):
        L = [x.strip() for x in str(J.settings.get("suggest_exclude", "")).split(",") if x.strip()]
        x = {"word": "winword", "el correo": "outlook", "navegador": "chrome", "edge": "msedge"}.get(p[1], p[1].replace(" ", ""))
        L = [y for y in L if y != x] + ([x] if p[0] == "no_en" else [])
        _sg_ajusta154("suggest_exclude", ", ".join(L))
        J.reply(f"Listo, ya no completo en {p[1]}." if p[0] == "no_en" else f"Listo, vuelvo a completar en {p[1]}.", "ESCRIBIR")
    elif p[0] == "borra":
        sg154_frases().clear()
        sg154["sucio"] = 1
        _sg_guarda154()
        J.reply("Borré las frases que había aprendido para completar.", "ESCRIBIR")
    else:
        J.reply((f"El autocompletado está encendido. Desde que abriste Jarvis te sugerí {sg154['veces']} veces y aceptaste {sg154['aceptadas']}; hoy le pregunté {sg154['ia']} veces a la IA." if sg154["on"] else
                 "El autocompletado está apagado. Di «activa el autocompletado» y te sugiero cómo sigue cada frase; la aceptas con Tab."), "ESCRIBIR")
    return True


def sugerir154_start():
    if J.settings.get("suggest_on") and J.IS_WIN:
        threading.Timer(25, lambda: sg154_pon(True)).start()


__all__ = ["sg154", "sg154_frases", "sg154_paso", "sg154_pon", "sugerir154_voice", "sugerir154_start"]
