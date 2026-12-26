"""12.137: ventanas transparentes de Windows para marcar sobre la pantalla: el recuadro de la guía (deja pasar los clics) y la hoja donde
encierras algo con el ratón. Los nombres globales de Jarvis se usan como J.<nombre>."""
import threading
import time

from nucleo import J
from nucleo.orbenativo114 import NativeOrb

_n137 = {"n": 0}


def _api137():
    return NativeOrb._load_api(None)                       # las mismas firmas de Windows que usa el orbe


class _Lienzo:
    """Un mapa de bits BGRA de ancho × alto que se puede escribir con numpy y mostrar con transparencia por píxel."""

    def __init__(self, api, w, h):
        import numpy as np
        self.api = ctypes, W, u, g, k, _p = api
        self.w, self.h = w, h

        class BMIH(ctypes.Structure):
            _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD), ("biBitCount", W.WORD), ("biCompression", W.DWORD),
                        ("biSizeImage", W.DWORD), ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG), ("biClrUsed", W.DWORD), ("biClrImportant", W.DWORD)]
        hd = BMIH()
        hd.biSize, hd.biWidth, hd.biHeight, hd.biPlanes, hd.biBitCount = ctypes.sizeof(BMIH), w, -h, 1, 32
        bits = ctypes.c_void_p()
        screen = u.GetDC(None)
        self.dc = g.CreateCompatibleDC(screen)
        self.bmp = g.CreateDIBSection(screen, ctypes.byref(hd), 0, ctypes.byref(bits), None, 0)
        u.ReleaseDC(None, screen)
        if not self.bmp or not bits.value:
            raise OSError("Windows no dio memoria para dibujar")
        self.old = g.SelectObject(self.dc, self.bmp)
        self.px = np.ctypeslib.as_array((ctypes.c_ubyte * (w * h * 4)).from_address(bits.value)).reshape(h, w, 4)

    def muestra(self, hwnd, x=None, y=None):
        ctypes, W, u, _g, _k, _p = self.api

        class SIZE(ctypes.Structure):
            _fields_ = [("cx", W.LONG), ("cy", W.LONG)]
        size, src, dst = SIZE(self.w, self.h), W.POINT(0, 0), None if x is None else W.POINT(int(x), int(y))
        blend = (ctypes.c_ubyte * 4)(0, 0, 255, 1)
        screen = u.GetDC(None)
        ok = u.UpdateLayeredWindow(hwnd, screen, ctypes.byref(dst) if dst is not None else None, ctypes.byref(size), self.dc, ctypes.byref(src), 0, ctypes.byref(blend), 2)
        u.ReleaseDC(None, screen)
        return bool(ok)

    def suelta(self):
        _c, _W, _u, g, _k, _p = self.api
        self.px = None
        g.SelectObject(self.dc, self.old)
        g.DeleteObject(self.bmp)
        g.DeleteDC(self.dc)


def _ventana137(api, proc, x, y, w, h, pasa_clics):
    """Crea la ventana en el hilo que llama. → (hwnd, nombre de clase, instancia)."""
    ctypes, W, u, _g, k, WNDPROC = api

    class WC(ctypes.Structure):
        _fields_ = [("cbSize", W.UINT), ("style", W.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", W.HINSTANCE),
                    ("hIcon", W.HICON), ("hCursor", W.HANDLE), ("hbrBackground", W.HBRUSH), ("lpszMenuName", W.LPCWSTR), ("lpszClassName", W.LPCWSTR), ("hIconSm", W.HICON)]
    _n137["n"] += 1
    name, hinst = f"JarvisCapa137_{_n137['n']}", k.GetModuleHandleW(None)
    wc = WC()
    wc.cbSize, wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = ctypes.sizeof(WC), proc, hinst, name
    u.LoadCursorW.restype = W.HANDLE
    wc.hCursor = u.LoadCursorW(None, ctypes.c_void_p(32512 if pasa_clics else 32515))      # flecha, o cruz para encerrar
    if not u.RegisterClassExW(ctypes.byref(wc)):
        raise OSError("Windows no dejó crear la ventana de marcas")
    ex = 0x00080000 | 0x00000008 | 0x00000080 | ((0x00000020 | 0x08000000) if pasa_clics else 0)      # LAYERED | TOPMOST | TOOLWINDOW (| TRANSPARENT | NOACTIVATE)
    hwnd = u.CreateWindowExW(ex, name, "Jarvis · Marca", 0x80000000, int(x), int(y), int(w), int(h), None, None, hinst, None)
    if not hwnd:
        u.UnregisterClassW(name, hinst)
        raise OSError("Windows no dejó crear la ventana de marcas")
    return hwnd, name, hinst


class Marca137:
    """El recuadro de la guía: siempre encima, no toma el foco y deja pasar los clics al programa de abajo."""

    def __init__(self):
        self.hwnd, self.img, self.th, self.ok = 0, None, None, threading.Event()
        self.pintado = False

    def pon(self, img, x, y):
        import numpy as np
        a = np.asarray(img.convert("RGBA")).astype(np.uint16)
        al = a[..., 3:4]
        self.img = (np.concatenate([(a[..., 2::-1] * al + 127) // 255, al], axis=2).astype(np.uint8), int(x), int(y))
        if self.th is None or not self.th.is_alive():
            self.ok.clear()
            self.th = threading.Thread(target=self._corre, daemon=True, name="marca-guia")
            self.th.start()
            return self.ok.wait(5) and self.pintado
        self._manda(0x8001)
        return True

    def quita(self):
        self._manda(0x8002)

    def cierra(self):
        self._manda(0x0010)

    def _manda(self, msg):
        if self.hwnd:
            import ctypes
            ctypes.windll.user32.PostMessageW(self.hwnd, msg, 0, 0)

    def _corre(self):
        try:
            api = _api137()
            ctypes, W, u, _g, _k, WNDPROC = api

            def pinta():
                px, x, y = self.img
                li = _Lienzo(api, px.shape[1], px.shape[0])
                try:
                    li.px[:] = px
                    self.pintado = li.muestra(self.hwnd, x, y)
                finally:
                    li.suelta()
                u.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010 | 0x0040)      # encima, sin activar

            def proc(hwnd, msg, wp, lp):
                try:
                    if msg == 0x8001:
                        pinta()
                        return 0
                    if msg == 0x8002:
                        u.ShowWindow(hwnd, 0)
                        return 0
                    if msg == 0x0084:                      # WM_NCHITTEST: transparente para el ratón
                        return -1
                    if msg == 0x0002:
                        u.PostQuitMessage(0)
                        return 0
                except Exception as e:                     # noqa: BLE001
                    J.note_error("GUÍA", e)
                return u.DefWindowProcW(hwnd, msg, wp, lp)
            p = WNDPROC(proc)
            self.hwnd, name, hinst = _ventana137(api, p, self.img[1], self.img[2], 10, 10, True)
            pinta()
            self.ok.set()
            m = W.MSG()
            while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
                u.DispatchMessageW(ctypes.byref(m))
            u.UnregisterClassW(name, hinst)
        except Exception as e:                             # noqa: BLE001
            J.note_error("GUÍA", e)
        finally:
            self.hwnd = 0
            self.ok.set()


def capa137_encierra(pantalla, segundos=20):
    """Una hoja casi invisible sobre todo el escritorio: arrastras el ratón y sueltas. → puntos, o [] si cancelas (Esc, clic derecho o se acaba el tiempo)."""
    import numpy as np
    vx, vy, vw, vh = pantalla
    api = _api137()
    ctypes, W, u, _g, _k, WNDPROC = api
    puntos, est = [], {"baja": False, "ok": False, "sucio": False}
    r = 5
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disco = xx * xx + yy * yy <= r * r
    li = _Lienzo(api, vw, vh)

    def sello(x, y):
        x0, y0 = int(x) - vx - r, int(y) - vy - r
        a, b, c, d = max(0, x0), max(0, y0), min(vw, x0 + 2 * r + 1), min(vh, y0 + 2 * r + 1)
        if c > a and d > b:
            li.px[b:d, a:c][disco[b - y0:d - y0, a - x0:c - x0]] = (53, 57, 229, 255)

    def traza(x, y):
        if puntos:
            px, py = puntos[-1]
            n = max(1, int(max(abs(x - px), abs(y - py)) // 3))
            for i in range(1, n + 1):
                sello(px + (x - px) * i / n, py + (y - py) * i / n)
        else:
            sello(x, y)
        puntos.append((x, y))
        est["sucio"] = True

    def proc(hwnd, msg, wp, lp):
        try:
            if msg in (0x0200, 0x0201, 0x0202):             # mover, bajar, soltar
                x, y = ctypes.c_short(lp & 0xFFFF).value + vx, ctypes.c_short((lp >> 16) & 0xFFFF).value + vy
                if msg == 0x0201:
                    est["baja"] = True
                    u.SetCapture(hwnd)
                if est["baja"]:
                    traza(x, y)
                if msg == 0x0202 and est["baja"]:
                    est["ok"] = True
                    u.ReleaseCapture()
                    u.DestroyWindow(hwnd)
                return 0
            if msg == 0x0113:
                if wp == 1 and est["sucio"]:
                    est["sucio"] = False
                    li.muestra(hwnd)
                elif wp == 2 and not est["baja"]:
                    u.DestroyWindow(hwnd)
                return 0
            if msg == 0x0204 or (msg == 0x0100 and wp == 0x1B):
                u.DestroyWindow(hwnd)
                return 0
            if msg == 0x0002:
                u.PostQuitMessage(0)
                return 0
        except Exception as e:                             # noqa: BLE001
            J.note_error("GUÍA", e)
        return u.DefWindowProcW(hwnd, msg, wp, lp)
    p = WNDPROC(proc)
    try:
        li.px[:] = (0, 0, 0, 1)                             # casi invisible, pero recibe el ratón
        hwnd, name, hinst = _ventana137(api, p, vx, vy, vw, vh, False)
        li.muestra(hwnd, vx, vy)
        u.ShowWindow(hwnd, 5)
        u.SetForegroundWindow(hwnd)
        u.SetTimer(hwnd, 1, 33, None)
        u.SetTimer(hwnd, 2, int(segundos * 1000), None)
        m = W.MSG()
        while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            u.DispatchMessageW(ctypes.byref(m))
        u.UnregisterClassW(name, hinst)
    finally:
        li.suelta()
    time.sleep(0.12)                                        # que Windows vuelva a pintar lo de abajo
    return puntos if est["ok"] else []


__all__ = ["Marca137", "capa137_encierra"]
