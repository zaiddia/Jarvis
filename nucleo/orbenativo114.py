"""12.114: la ventana del orbe flotante hecha por Jarvis (Windows), con transparencia real por píxel.

Una ventana «layered» de Windows (WS_EX_LAYERED + UpdateLayeredWindow con alfa por píxel), como los widgets y
asistentes de escritorio: solo existe el orbe. Lo transparente no se ve ni recibe clics (pasan a la ventana de atrás).

· Mantener presionado: hablarle (el mismo «mantén para hablar» del HUD: J.ptt_set; no hay otra grabación).
· Un toque: si está hablando, se calla; si no, abre el panel completo (HUD) con la respuesta.
· Arrastrar: lo mueve (como siempre, con of_on_drag).
Jarvis solo lee dónde está el puntero y mueve SU PROPIA ventana: nunca mueve el ratón ni hace clic.
Si algo falla al crearla, el orbe vuelve a la versión de página (12.89).
"""
import threading
import time

from nucleo import J
import orbeflot as OF
import orbenativo as ON

__all__ = ["on114_open", "on114_supported", "on114_feed", "NativeOrb"]

HOLD_S = .32                     # mantener presionado más que esto = hablar
CLASS_NAME = "JarvisOrbe114"
on114 = {"env": None, "env_t0": None, "env_fps": 30, "flash_t": 0.0, "n": 0}


def on114_supported():
    return bool(J.IS_WIN) and J.settings.get("orb_native", True) is not False


def on114_feed(env=None, fps=30):
    """Lo llama la voz justo antes de sonar (12.110): el ritmo de la frase, para que el orbe palpite con ella."""
    on114.update(env=list(env or []), env_t0=time.time(), env_fps=fps or 30)


def on114_open(x, y, on_closed=None):
    """Crea el orbe nativo. → NativeOrb (ya visible) o None si no se pudo."""
    if not on114_supported():
        return None
    orb = NativeOrb(on_closed)
    if orb.start(x, y):
        return orb
    return None


class NativeOrb:
    def __init__(self, on_closed=None):
        self.hwnd = 0
        self.scale = 1.0
        self.on_closed = on_closed
        self.ready = threading.Event()
        self.thread = None
        self.painter = None
        self.press = None
        self.ptt = False
        self.last_seq = (J.orb_feed.get("seq", 0), J.orb_feed.get("alert_seq", 0))
        self.flash = 0.0
        self.flash_t = 0.0
        self.t0 = time.time()
        self.fps = 0
        self._keep = []                                   # referencias que ctypes necesita vivas

    # ── lo que orbe89 usa (como la ventana de pywebview) ──
    def destroy(self):
        if self.hwnd:
            import ctypes
            ctypes.windll.user32.PostMessageW(self.hwnd, 0x0010, 0, 0)      # WM_CLOSE

    def restore(self):
        self.show()

    def show(self):
        if self.hwnd:
            import ctypes
            u = ctypes.windll.user32
            u.ShowWindow(self.hwnd, 4)                                        # SW_SHOWNOACTIVATE
            u.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)  # arriba de todo, sin activar

    def attention(self):
        self.flash, self.flash_t = 1.3, time.time()

    # ── la ventana ──
    def start(self, x, y):
        self.thread = threading.Thread(target=self._run, args=(int(x), int(y)), daemon=True, name="orbe-nativo")
        self.thread.start()
        self.ready.wait(5)
        return bool(self.hwnd)

    def _api(self):
        if getattr(self, "_api_c", None) is None:
            self._api_c = self._load_api()
        return self._api_c

    def _load_api(self):
        import ctypes
        from ctypes import wintypes as W
        u, g, k = ctypes.windll.user32, ctypes.windll.gdi32, ctypes.windll.kernel32
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
        u.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
        u.DefWindowProcW.restype = LRESULT
        u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
        u.CreateWindowExW.restype = W.HWND
        u.UpdateLayeredWindow.argtypes = [W.HWND, W.HDC, ctypes.c_void_p, ctypes.c_void_p, W.HDC, ctypes.c_void_p,
                                          W.DWORD, ctypes.c_void_p, W.DWORD]
        u.GetDC.restype = W.HDC
        u.GetDC.argtypes = [W.HWND]
        u.ReleaseDC.argtypes = [W.HWND, W.HDC]
        u.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
        u.SetTimer.argtypes = [W.HWND, ctypes.c_size_t, W.UINT, ctypes.c_void_p]
        u.KillTimer.argtypes = [W.HWND, ctypes.c_size_t]
        u.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
        u.ShowWindow.argtypes = [W.HWND, ctypes.c_int]
        u.SetCapture.argtypes = [W.HWND]
        u.DestroyWindow.argtypes = [W.HWND]
        u.GetCursorPos.argtypes = [ctypes.POINTER(W.POINT)]
        g.CreateCompatibleDC.argtypes = [W.HDC]
        g.CreateCompatibleDC.restype = W.HDC
        g.CreateDIBSection.argtypes = [W.HDC, ctypes.c_void_p, W.UINT, ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD]
        g.CreateDIBSection.restype = W.HBITMAP
        g.SelectObject.argtypes = [W.HDC, W.HGDIOBJ]
        g.SelectObject.restype = W.HGDIOBJ
        g.DeleteObject.argtypes = [W.HGDIOBJ]
        g.DeleteDC.argtypes = [W.HDC]
        k.GetModuleHandleW.restype = W.HMODULE
        return ctypes, W, u, g, k, WNDPROC

    def _run(self, x, y):
        try:
            self._loop(x, y)
        except Exception as e:                                                  # noqa: BLE001 (el orbe nunca tumba a Jarvis)
            J.note_error("ORBE", e)
        finally:
            self.ready.set()
            self.hwnd = 0
            if self.on_closed:
                try:
                    self.on_closed(self)
                except Exception:                                               # noqa: BLE001
                    pass

    def _loop(self, x, y):
        ctypes, W, u, g, k, WNDPROC = self._api()

        class WNDCLASSEXW(ctypes.Structure):
            _fields_ = [("cbSize", W.UINT), ("style", W.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", W.HINSTANCE), ("hIcon", W.HICON), ("hCursor", W.HANDLE),
                        ("hbrBackground", W.HBRUSH), ("lpszMenuName", W.LPCWSTR), ("lpszClassName", W.LPCWSTR),
                        ("hIconSm", W.HICON)]

        proc = WNDPROC(self._wndproc)
        self._keep.append(proc)
        hinst = k.GetModuleHandleW(None)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.style = 0x0008                                                       # CS_DBLCLKS
        wc.lpfnWndProc = proc
        wc.hInstance = hinst
        u.LoadCursorW.restype = W.HANDLE
        wc.hCursor = u.LoadCursorW(None, ctypes.c_void_p(32649))                 # la mano: se puede tocar
        on114["n"] += 1
        name = f"{CLASS_NAME}_{on114['n']}"                                     # una clase por orbe: cada uno con su WndProc
        wc.lpszClassName = name
        if not u.RegisterClassExW(ctypes.byref(wc)):
            return
        ex = 0x00080000 | 0x00000008 | 0x00000080 | 0x08000000                  # LAYERED | TOPMOST | TOOLWINDOW | NOACTIVATE
        hwnd = u.CreateWindowExW(ex, name, "Jarvis · Orbe", 0x80000000, x, y, 10, 10, None, None, hinst, None)
        if not hwnd:
            u.UnregisterClassW(name, hinst)
            return
        self.hwnd = hwnd
        self.scale = self._dpi_scale()
        self._paint(force=True)
        u.ShowWindow(hwnd, 4)                                                   # SW_SHOWNOACTIVATE
        self.ready.set()
        self._set_fps(ON.FPS_IDLE)
        msg = W.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))
        self._free_bitmap()
        u.UnregisterClassW(name, hinst)

    def _dpi_scale(self):
        import ctypes
        try:
            dpi = ctypes.windll.user32.GetDpiForWindow(self.hwnd)
            if dpi:
                return dpi / 96
        except Exception:                                                       # noqa: BLE001
            pass
        return 1.0

    def _set_fps(self, fps):
        if fps != self.fps and self.hwnd:
            import ctypes
            self.fps = fps
            ctypes.windll.user32.SetTimer(self.hwnd, 1, int(1000 / fps), None)

    # ── pintar ──
    def _free_bitmap(self):
        b = getattr(self, "_bmp", None)
        if b:
            import ctypes
            g = ctypes.windll.gdi32
            g.SelectObject(b["dc"], b["old"])
            g.DeleteObject(b["bmp"])
            g.DeleteDC(b["dc"])
        self._bmp = None

    def _bitmap(self, n):
        b = getattr(self, "_bmp", None)
        if b and b["n"] == n:
            return b
        self._free_bitmap()
        ctypes, W, u, g, k, _ = self._api()

        class BMIH(ctypes.Structure):
            _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD),
                        ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD),
                        ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG), ("biClrUsed", W.DWORD),
                        ("biClrImportant", W.DWORD)]
        h = BMIH()
        h.biSize, h.biWidth, h.biHeight, h.biPlanes, h.biBitCount = ctypes.sizeof(BMIH), n, -n, 1, 32   # de arriba abajo
        bits = ctypes.c_void_p()
        screen = u.GetDC(None)
        dc = g.CreateCompatibleDC(screen)
        bmp = g.CreateDIBSection(screen, ctypes.byref(h), 0, ctypes.byref(bits), None, 0)
        u.ReleaseDC(None, screen)
        old = g.SelectObject(dc, bmp)
        self._bmp = {"n": n, "dc": dc, "bmp": bmp, "old": old, "bits": bits}
        return self._bmp

    def _state(self):
        now = time.time()
        mode = J.state.get("mode", "idle")
        mode = mode if mode in ON.MODES else "idle"
        f = J.orb_feed
        seq = (f.get("seq", 0), f.get("alert_seq", 0))
        if seq != self.last_seq:
            if seq[1] != self.last_seq[1]:
                self.attention()                                                # un aviso: destello dorado
            elif f.get("role") != "user":
                self.flash, self.flash_t = .8, now                              # respuesta nueva: destello suave
            self.last_seq = seq
        flash = max(0.0, self.flash - (now - self.flash_t) * 1.4) if self.flash else 0.0
        beat = ON.env_at(on114["env"], on114["env_t0"], on114["env_fps"], now) if mode == "speaking" else 0.0
        if mode == "speaking" and not beat and not J.settings.get("orb_beat"):
            beat = .35 + .35 * abs(__import__("math").sin(now * 7.3))          # sin ritmo real: un latido parejo
        level = float(f.get("level", 0) or 0) if mode in ("listening", "awaiting") else 0.0
        return now, mode, level, beat, flash

    def _paint(self, force=False):
        ctypes, W, u, g, k, _ = self._api()
        s = self._dpi_scale()
        n = max(24, round(OF.ORB * s))
        style3d = bool(J.settings.get("orb_3d"))
        color = J.settings.get("orb_color", "aurora")
        key = (n, style3d, color)
        if self.painter is None or getattr(self, "_pkey", None) != key:
            self.painter = ON.Painter(n, OF.COLORS.get(color, OF.COLORS["aurora"]), style3d)
            self._pkey = key
        self.scale = s
        now, mode, level, beat, flash = self._state()
        self._set_fps(ON.fps_for(mode, flash))
        raw = self.painter.frame(now - self.t0, mode, level, beat, flash)
        b = self._bitmap(n)
        ctypes.memmove(b["bits"], raw, len(raw))

        class SIZE(ctypes.Structure):
            _fields_ = [("cx", W.LONG), ("cy", W.LONG)]
        size, src = SIZE(n, n), W.POINT(0, 0)
        blend = (ctypes.c_ubyte * 4)(0, 0, 255, 1)                              # AC_SRC_OVER, 0, 255, AC_SRC_ALPHA
        screen = u.GetDC(None)
        u.UpdateLayeredWindow(self.hwnd, screen, None, ctypes.byref(size), b["dc"], ctypes.byref(src), 0,
                              ctypes.byref(blend), 2)                           # ULW_ALPHA (la posición no cambia)
        u.ReleaseDC(None, screen)

    # ── ratón ──
    def _cursor(self):
        import ctypes
        from ctypes import wintypes as W
        p = W.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
        return p.x, p.y

    def _drag(self, phase, pt):
        s = self.scale or 1.0
        J.of_on_drag({"phase": phase, "x": pt[0] / s, "y": pt[1] / s})       # of_on_drag multiplica por la escala

    def _wndproc(self, hwnd, msg, wp, lp):
        import ctypes
        u = ctypes.windll.user32
        try:
            if msg == 0x0113:                                                   # WM_TIMER
                if wp == 1:
                    self._paint()
                elif wp == 2:                                                   # mantener presionado: hablar
                    u.KillTimer(hwnd, 2)
                    if self.press and not self.press["moving"] and not self.ptt:
                        self.ptt = True
                        self.attention()
                        J.ptt_set(True)
                return 0
            if msg == 0x0021:                                                   # WM_MOUSEACTIVATE: no robar el foco
                return 3                                                        # MA_NOACTIVATE
            if msg in (0x0201, 0x0203):                                         # WM_LBUTTONDOWN / DBLCLK
                u.SetCapture(hwnd)
                self.press = {"pt": self._cursor(), "moving": False, "t": time.time()}
                u.SetTimer(hwnd, 2, int(HOLD_S * 1000), None)
                return 0
            if msg == 0x0200 and self.press and not self.ptt:                   # WM_MOUSEMOVE
                pt = self._cursor()
                p0 = self.press["pt"]
                if not self.press["moving"] and abs(pt[0] - p0[0]) + abs(pt[1] - p0[1]) > 4 * (self.scale or 1):
                    self.press["moving"] = True
                    u.KillTimer(hwnd, 2)
                    self._drag("start", p0)
                if self.press["moving"]:
                    self._drag("move", pt)
                return 0
            if msg == 0x0202:                                                   # WM_LBUTTONUP
                u.ReleaseCapture()
                u.KillTimer(hwnd, 2)
                press, self.press = self.press, None
                if self.ptt:
                    self.ptt = False
                    J.ptt_set(False)
                elif press and press["moving"]:
                    self._drag("end", self._cursor())
                elif press:
                    self._tap()
                return 0
            if msg == 0x0010:                                                   # WM_CLOSE
                u.DestroyWindow(hwnd)
                return 0
            if msg == 0x0002:                                                   # WM_DESTROY
                if self.ptt:
                    self.ptt = False
                    J.ptt_set(False)
                u.PostQuitMessage(0)
                return 0
        except Exception as e:                                                  # noqa: BLE001
            J.note_error("ORBE", e)
            return 0
        return u.DefWindowProcW(hwnd, msg, wp, lp)

    def _tap(self):
        if J.state.get("mode") == "speaking":
            J.stop_speech()
        else:
            threading.Thread(target=J.hud_show, daemon=True).start()           # la respuesta, en el panel completo
