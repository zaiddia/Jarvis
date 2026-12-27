"""«Ver mi PC» con el servidor de verdad de Jarvis y una pantalla de mentira.

python android/pruebas/mipc.py CARPETA_DE_JARVIS CARPETA_DE_CAPTURAS
"""
import os
import sys
import threading

sys.path[:0] = [sys.argv[1], os.path.dirname(os.path.abspath(__file__))]
import pantallas as P                                          # noqa: E402

SALIDA = sys.argv[2]


class Pantalla:
    t, h = "Carta - Word", []

    def foto(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (1920, 1080), (236, 239, 243))
        g = ImageDraw.Draw(im)
        g.rectangle((0, 0, 1920, 90), fill=(35, 87, 150))
        g.rectangle((400, 130, 1520, 1040), fill="white")
        for i in range(14):
            g.rectangle((480, 200 + i * 52, 1400 - i % 4 * 90, 216 + i * 52), fill=(60, 66, 74))
        g.rectangle((0, 1040, 1920, 1080), fill=(24, 28, 36))
        return im

    def titulo(self):
        return self.t

    def tam(self):
        return 1920, 1080

    def raton(self):
        return .42, .4

    def toque(self, *a):
        self.h.append(a)

    def texto(self, t):
        self.h.append(t)

    def tecla(self, k):
        self.h.append(k)


def main():
    import candado
    antes = sys.stdout, sys.stderr
    import jarvis as jv
    sys.stdout, sys.stderr = antes                            # jarvis manda la salida a su registro
    from playwright.sync_api import sync_playwright
    from werkzeug.serving import make_server
    pant = jv.pr143["raton"] = Pantalla()
    jv.settings.update(phone_screen=False, lock_pin_hash=candado.make_hash("2468"), mobile_token="codigo-de-prueba")
    jv.notify = lambda *a, **k: None
    s = make_server("127.0.0.1", 8799, jv.mobile_app, threaded=True)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    os.makedirs(SALIDA, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        cx = b.new_context(viewport={"width": 393, "height": 800}, device_scale_factor=2, has_touch=True)
        pg, errs = cx.new_page(), []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.expose_function("pyhttp", P.http)
        pg.expose_function("pypc", P.sobre)
        pg.add_init_script(P.FALSO)

        def sirve(r):
            f = os.path.join(P.ASSETS, r.request.url.split("jarvis.local/")[1])
            r.fulfill(path=f) if os.path.exists(f) else r.fulfill(status=404)
        pg.route("https://jarvis.local/**", sirve)
        pg.goto("https://jarvis.local/index.html")
        pg.wait_for_selector("body[data-listo]")
        pg.click("#nav [data-v=pc]")
        pg.fill("#pc-url", f"http://127.0.0.1:8799/?k={jv.settings['mobile_token']}")
        pg.click("#v-pc >> text='Conectar'")
        pg.wait_for_selector("#v-pc >> text='Ver mi PC'", timeout=15000)
        pg.screenshot(path=os.path.join(SALIDA, "pc-1.png"))

        def entra(pin):
            pg.fill("#mipc-pin", pin)
            pg.click("#mipc >> text='Ver mi PC' >> nth=-1")
        pg.click("#v-pc >> text='Ver mi PC'")
        entra("2468")
        pg.wait_for_selector("#mipc >> text=Está apagado en el PC")
        jv.settings["phone_screen"] = True
        entra("1111")
        pg.wait_for_selector("#mipc >> text=PIN equivocado")
        pg.screenshot(path=os.path.join(SALIDA, "pc-2.png"))
        entra("2468")
        pg.wait_for_function("() => document.querySelector('#mipc-marco img')?.naturalWidth > 300")
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(SALIDA, "pc-3.png"))
        c = pg.locator("#mipc-marco").bounding_box()
        mx, my = c["x"] + c["width"] / 2, c["y"] + c["height"] / 2

        def llega(f):
            for _ in range(60):
                if f():
                    return True
                pg.wait_for_timeout(50)
            return False
        pg.mouse.click(mx, my)
        assert llega(lambda: pant.h) and pant.h[-1][0] == "clic" and abs(pant.h[-1][1] - 960) < 8 and abs(pant.h[-1][2] - 540) < 8, pant.h
        pg.mouse.dblclick(mx, my)
        assert llega(lambda: pant.h[-1][0] == "doble")
        pg.mouse.move(mx, my)
        pg.mouse.down()
        pg.wait_for_timeout(700)
        pg.mouse.up()
        assert llega(lambda: pant.h[-1][0] == "derecho")
        n = len(pant.h)
        pg.mouse.click(mx, c["y"] + 5)                          # fuera de la imagen: nada
        pg.wait_for_timeout(500)
        assert len(pant.h) == n
        pg.click("#mipc >> text='Arrastrar'")
        pg.mouse.move(mx - 60, my)
        pg.mouse.down()
        pg.mouse.move(mx + 60, my + 20, steps=5)
        pg.mouse.up()
        assert llega(lambda: pant.h[-1][0] == "arrastre") and pant.h[-1][3] > pant.h[-1][1]
        pg.click("#mipc >> text='Arrastrar'")
        pg.fill("#mipc input", "Hola, 8B")
        pg.click("#mipc >> text='Enviar'")
        pg.click("#mipc .tira >> text='Enter'")
        assert llega(lambda: pant.h[-1] == ["enter"]) and pant.h[-2] == "Hola, 8B"
        s2 = cx.new_cdp_session(pg)                             # dos dedos: acercar
        t = lambda k, a: s2.send("Input.dispatchTouchEvent", {"type": k, "touchPoints": [{"x": x, "y": my, "id": i} for i, x in enumerate(a)]})      # noqa: E731
        t("touchStart", [mx - 30, mx + 30])
        for q in (50, 80, 110):
            t("touchMove", [mx - q, mx + q])
        t("touchEnd", [])
        pg.wait_for_timeout(900)
        z = pg.evaluate("new DOMMatrix(getComputedStyle(document.querySelector('#mipc-marco img')).transform).a")
        assert 3 < z < 4.2, z
        pg.screenshot(path=os.path.join(SALIDA, "pc-4.png"))
        pg.mouse.click(mx, my)
        assert llega(lambda: pant.h[-1][0] == "clic") and abs(pant.h[-1][1] - 960) < 12, pant.h[-1]
        pant.t = "Bitwarden - Contraseñas"
        pg.wait_for_selector("#mipc >> text=ventana privada")
        assert not pg.is_visible("#mipc-marco img")
        pant.t = "Carta - Word"
        pg.wait_for_function("() => !document.querySelector('#mipc').textContent.includes('ventana privada')")
        pg.set_viewport_size({"width": 800, "height": 393})
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(SALIDA, "pc-5.png"))
        pg.evaluate("Jv.evento('atras', '')")
        assert not pg.query_selector("#mipc") and llega(lambda: not jv.pr143["puerta"].s)
        assert not errs, errs
        b.close()
    print("bien")
    os._exit(0)


main()
