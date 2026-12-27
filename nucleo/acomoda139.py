"""12.139: las ventanas y el volumen por el nombre del programa: «pon Word a la izquierda y Chrome a la derecha», «minimiza Spotify», «pasa Excel al otro
monitor», «cierra todo menos Word», «baja el volumen de Spotify a 20».

Actúa sobre las ventanas de ese programa, nunca sobre las de Jarvis, y comprueba cómo quedaron antes de decir que lo hizo. La lógica está en acomoda.py.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import time

import acomoda as AC
import skills
from nucleo import J

_O139 = "PC"
ac139 = {"b": None}


class Win139:
    """Lo que toca Windows (en las pruebas se cambia por uno de mentira)."""

    def abiertas(self):
        return [w for w in skills.list_windows() if w["proc"] not in skills.PROTECTED or w["cls"] == "CabinetWClass"]

    def de(self, app):
        hits, _p, _q = skills._find_windows(app, self.abiertas())
        return hits

    def monitores(self):
        """[(área de trabajo, ¿principal?)], de izquierda a derecha."""
        import ctypes
        from ctypes import wintypes as W

        class MI(ctypes.Structure):
            _fields_ = [("cbSize", W.DWORD), ("rcMonitor", W.RECT), ("rcWork", W.RECT), ("dwFlags", W.DWORD)]
        u, out = ctypes.WinDLL("user32"), []
        P = ctypes.WINFUNCTYPE(W.BOOL, W.HMONITOR, W.HDC, ctypes.POINTER(W.RECT), W.LPARAM)
        u.GetMonitorInfoW.argtypes = [W.HMONITOR, ctypes.POINTER(MI)]
        u.EnumDisplayMonitors.argtypes = [W.HDC, ctypes.POINTER(W.RECT), P, W.LPARAM]

        def ve(h, _d, _r, _l):
            m = MI()
            m.cbSize = ctypes.sizeof(MI)
            if u.GetMonitorInfoW(h, ctypes.byref(m)):
                r = m.rcWork
                out.append(((r.left, r.top, r.right, r.bottom), bool(m.dwFlags & 1)))
            return True
        u.EnumDisplayMonitors(None, None, P(ve), 0)
        return sorted(out)

    def rect(self, h):
        """Lo que se ve de la ventana (sin el borde invisible que Windows le agrega)."""
        import ctypes
        from ctypes import wintypes as W
        r = W.RECT()
        if skills.dwmapi and skills.dwmapi.DwmGetWindowAttribute(W.HWND(h), 9, ctypes.byref(r), ctypes.sizeof(r)) == 0:
            return r.left, r.top, r.right, r.bottom
        skills.user32.GetWindowRect(W.HWND(h), ctypes.byref(r))
        return r.left, r.top, r.right, r.bottom

    def estado(self, h):
        from ctypes import wintypes as W
        return "min" if skills.user32.IsIconic(W.HWND(h)) else "max" if skills.user32.IsZoomed(W.HWND(h)) else "normal"

    def muestra(self, h, modo):
        from ctypes import wintypes as W
        skills.user32.ShowWindow(W.HWND(h), {"min": 6, "max": 3, "normal": 9}[modo])

    def pon(self, h, r):
        import ctypes
        from ctypes import wintypes as W
        u = skills.user32
        if self.estado(h) != "normal":
            self.muestra(h, "normal")
            time.sleep(0.15)
        fuera, ve = W.RECT(), self.rect(h)
        u.GetWindowRect(W.HWND(h), ctypes.byref(fuera))
        a, b, c, d = ve[0] - fuera.left, ve[1] - fuera.top, fuera.right - ve[2], fuera.bottom - ve[3]
        u.SetWindowPos(W.HWND(h), None, r[0] - a, r[1] - b, r[2] - r[0] + a + c, r[3] - r[1] + b + d, 0x0004 | 0x0010)

    def frente(self, h):
        skills.focus_window(h)

    def cierra(self, h):
        from ctypes import wintypes as W
        skills.user32.PostMessageW(W.HWND(h), skills.WM_CLOSE, 0, 0)

    def sonidos(self, procs):
        """Los controles de volumen de esos programas en el mezclador de Windows."""
        import comtypes
        comtypes.CoInitialize()
        from pycaw.pycaw import AudioUtilities
        try:
            todas = AudioUtilities.GetAllSessions()
        except comtypes.COMError as e:                     # sin parlantes ni audífonos no hay mezclador
            raise RuntimeError("no encuentro parlantes ni audífonos conectados") from e
        out = []
        for s in todas:
            try:
                if s.Process and s.Process.name().lower() in procs:
                    out.append(s.SimpleAudioVolume)
            except Exception:                              # noqa: BLE001  (ese programa se acaba de cerrar)
                continue
        return out

    def procesos(self, app):
        """Los .exe que casan con ese nombre: los de sus ventanas y los que suenan sin ventana."""
        ps = {w["proc"] for w in self.de(app) if w["proc"]}
        if skills.psutil:
            q = AC.norm(app).replace(" ", "")
            for p in skills.psutil.process_iter(["name"]):
                n = (p.info["name"] or "").lower()
                if len(q) > 2 and AC.norm(n.rsplit(".", 1)[0]).replace(" ", "").startswith(q):
                    ps.add(n)
        return ps


def _area139(b, h):
    """El monitor donde está la ventana (por su centro)."""
    ms, r = b.monitores(), b.rect(h)
    x, y = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    i = next((i for i, (a, _p) in enumerate(ms) if a[0] <= x < a[2] and a[1] <= y < a[3]), next((i for i, m in enumerate(ms) if m[1]), 0))
    return i, ms


def _pone139(b, w, r):
    b.pon(w["hwnd"], r)
    time.sleep(0.25)
    return AC.quedo(r, b.rect(w["hwnd"]))


def ac139_hace(o):
    """→ frase, o None si esa orden no era para esto."""
    b, op, apps = ac139["b"], o["op"], o["apps"]
    nom = [a[:1].upper() + a[1:] for a in apps]
    if op in ("volumen", "sonido"):
        ps = b.procesos(apps[0])
        if not ps:
            return None
        ss = b.sonidos(ps)
        if not ss:
            return f"{nom[0]} no está sonando ahora, así que Windows no me deja cambiarle el volumen. Ponlo a sonar y repítemelo."
        if op == "sonido":
            for s in ss:
                s.SetMute(1 if o["mudo"] else 0, None)
            return f"Listo, {nom[0]} quedó en silencio." if o["mudo"] else f"Listo, {nom[0]} vuelve a sonar."
        v = o["a"] if o["a"] is not None else max(0, min(100, round(max(s.GetMasterVolume() for s in ss) * 100) + o["paso"]))
        for s in ss:
            s.SetMasterVolume(v / 100, None)
            if v:
                s.SetMute(0, None)
        return f"{nom[0]}, al {round(ss[0].GetMasterVolume() * 100)} %. Lo demás sigue igual."
    if op == "menos":
        quedan, faltan = [], []
        for a, n in zip(apps, nom):
            ws = b.de(a)
            quedan += [w["hwnd"] for w in ws]
            if not ws:
                faltan.append(n)
        if faltan:
            return f"No veo abierto {' ni '.join(faltan)}, así que no cerré nada."
        otras = [w for w in b.abiertas() if w["hwnd"] not in quedan]
        if not otras:
            return "No hay nada más abierto."
        ts = [w["title"][:60] for w in otras]

        def ok():
            for w in otras:
                b.cierra(w["hwnd"])
            time.sleep(2)
            vivas = {w["hwnd"] for w in b.abiertas()}
            q = [w["title"][:40] for w in otras if w["hwnd"] in vivas]
            J.reply(f"Cerré {len(otras) - len(q)} ventana{'s' if len(otras) - len(q) != 1 else ''}." + (f" Siguen abiertas, quizá porque preguntan si guardas: {'; '.join(q[:4])}." if q else ""), _O139)
        J.request_approval("pc", f"Cerrar {len(otras)} ventana{'s' if len(otras) != 1 else ''} y dejar {' y '.join(nom)}", "\n".join(ts), on_ok=ok, on_no=lambda: J.reply("Vale, no cierro nada.", _O139), ttl=300,
                           say=f"Cierro {len(otras)}: {'; '.join(ts[:4])}{'…' if len(ts) > 4 else ''}. Dejo {' y '.join(nom)}. Si algo no está guardado, el programa te pregunta. ¿Lo hago? Di «sí» o «no».")
        return ""
    vs = [b.de(a) for a in apps]
    for v, n in zip(vs, nom):
        if not v:
            return f"No veo ninguna ventana abierta de {n}."
    w = vs[0][0]
    if op in ("minimiza", "maximiza", "restaura"):
        modo = {"minimiza": "min", "maximiza": "max", "restaura": "normal"}[op]
        todas = vs[0] if op == "minimiza" else [w]
        for x in todas:
            b.muestra(x["hwnd"], modo)
        if op != "minimiza":
            b.frente(w["hwnd"])
        time.sleep(0.2)
        bien = all(b.estado(x["hwnd"]) == modo for x in todas)
        return {"minimiza": f"Minimicé {nom[0]}", "maximiza": f"Maximicé {nom[0]}", "restaura": f"Restauré {nom[0]}"}[op] + (f" ({len(todas)} ventanas)." if len(todas) > 1 else ".") if bien else \
            f"Se lo pedí a {nom[0]}, pero no veo que la ventana haya cambiado. Si se abrió como administrador, Windows no me deja moverla."
    if op == "monitor":
        i, ms = _area139(b, w["hwnd"])
        if len(ms) < 2:
            return "Solo veo un monitor conectado."
        if o["mon"] != "otro" and not 1 <= o["mon"] <= len(ms):
            return f"No hay monitor {o['mon']}: veo {len(ms)}, contados de izquierda a derecha."
        j = (i + 1) % len(ms) if o["mon"] == "otro" else o["mon"] - 1
        if j == i:
            return f"{nom[0]} ya está en ese monitor."
        era = b.estado(w["hwnd"])
        if era != "normal":
            b.muestra(w["hwnd"], "normal")
            time.sleep(0.2)
        r = AC.en_monitor(ms[i][0], ms[j][0], b.rect(w["hwnd"]))
        b.pon(w["hwnd"], r)
        time.sleep(0.25)
        if era == "max":
            b.muestra(w["hwnd"], "max")
            time.sleep(0.2)
        b.frente(w["hwnd"])
        return f"Pasé {nom[0]} al monitor {j + 1}." if _area139(b, w["hwnd"])[0] == j else f"Intenté pasar {nom[0]}, pero sigue donde estaba."
    i, ms = _area139(b, w["hwnd"])
    if op == "lado":
        bien = _pone139(b, w, AC.mitad(ms[i][0], o["lado"]))
        b.frente(w["hwnd"])
        return f"Listo, {nom[0]} {'a la ' + o['lado'] if o['lado'] in ('izquierda', 'derecha') else o['lado']}." if bien else f"Moví {nom[0]}, pero no cabe justo en la mitad: tiene un tamaño mínimo."
    w2 = next((x for x in vs[1] if x["hwnd"] != w["hwnd"]), None)
    if w2 is None:
        return f"Solo veo una ventana de {nom[0]}: necesito dos para ponerlas lado a lado."
    bien = [_pone139(b, x, AC.mitad(ms[i][0], k)) for x, k in ((w, "izquierda"), (w2, "derecha"))]
    b.frente(w2["hwnd"])
    b.frente(w["hwnd"])
    return f"Listo: {nom[0]} a la izquierda y {nom[1]} a la derecha." + ("" if all(bien) else " Una no cabe justo en la mitad porque tiene un tamaño mínimo.")


def acomoda139_voice(text, t):
    o = AC.orden(text)
    if not o:
        return False
    if ac139["b"] is None:
        if not J.IS_WIN:
            return False
        ac139["b"] = Win139()
    try:
        msg = ac139_hace(o)
    except Exception as e:                                 # noqa: BLE001
        J.log_terminal(f"Ventanas: {str(e)[:160]}", "AVISO")
        msg = f"No pude: {str(e)[:120]}."
    if msg is None:
        return False
    if msg:
        J.reply(msg, _O139)
    return True


__all__ = ["Win139", "ac139", "ac139_hace", "acomoda139_voice"]
