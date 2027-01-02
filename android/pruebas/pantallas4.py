"""La 2.4 con un Android de mentira: el inicio de cristal, las conversaciones, los atajos de la burbuja, el QR en vivo y el PC que cambia de sitio.

python android/pruebas/pantallas4.py CARPETA"""
import base64
import io
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

from pantallas import ASSETS, FALSO, http

MAS = """
window.TARJ = []; window.VISIBLE = false; window.PC = { modo: "lan", host: "192.168.1.7", pide: [] }; const viejo = window.Android.pide; let guard = sessionStorage.getItem("chats");
const EST = () => ({ version: "12.162", state: {}, chat: [], agenda: [], approvals: [], net: window.PC.net || false, ips: ["192.168.1.7", "10.0.0.3"] });
window.Android.pide = (i, a, j) => { const x = JSON.parse(j), si = (v) => { window.hechos.push([a, x]); setTimeout(() => Jv.vuelve(i, { v }), 5); }, no = (e) => { window.hechos.push([a, x]); setTimeout(() => Jv.vuelve(i, { error: e }), 5); };
  if (a === "chats") { guard = x.json; sessionStorage.setItem("chats", guard); return si(true); } if (a === "chatsLee") return si(guard);
  if (a === "tarjeta") { window.TARJ.push(x); return si(!window.VISIBLE); } if (a === "fotoRapida" || a === "pantalla") return si(window.FOTO);
  if (a === "pcBusca") return si(window.PC.nueva || "");
  if (a === "pc") { window.PC.pide.push(x); const h = /\\/\\/([^:]+)/.exec(x.base)[1], ok = (o) => si(Object.assign({ status: 200, text: JSON.stringify({ status: 200, cuerpo: x.ruta === "/api/orden" ? { text: "Hecho en el PC." } : EST() }) }, o));
    if (window.PC.modo === "viejo") return si({ status: 403, text: "" }); if (window.PC.modo === "lan" && (h === window.PC.host || x.bases.includes(window.PC.host))) return x.ruta === "/api/sync" ? no("No respondió a tiempo.") : ok({ host: window.PC.host, via: "wifi" });
    if (window.PC.modo === "fuera" && x.net) return ok({ via: "internet" }); return no("No contesta en la wifi."); }
  viejo(i, a, j); };
"""


def main(carpeta):
    import qrcode
    os.makedirs(carpeta, exist_ok=True)
    buf = io.BytesIO()
    qrcode.make("http://10.0.0.3:5055/?k=codigo123456&ips=192.168.1.7&net=1", box_size=8).save(buf, "PNG")
    qr = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    dia = 86400000
    ya = int(time.time() * 1000)
    datos = {"ajustes": {"ia": "groq", "modelo": {"groq": "m"}, "nombre": "Zaid", "avisoVivo": True}, "notas": [], "chat": [{"t": "¿Cómo organizo el paseo a Buga con 7A?", "yo": 1, "ts": ya - dia}, {"t": "Primero el permiso de los padres.", "ts": ya - dia}]}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 393, "height": 800}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.expose_function("pyhttp", http)
        pg.add_init_script("if (!sessionStorage.s) sessionStorage.setItem('s', " + json.dumps(json.dumps({"datos": json.dumps(datos), "sec": {"clave_groq": {"v": "x", "h": "api.groq.com"}}})) + ");" + FALSO + MAS)

        def sirve(r):
            f = os.path.join(ASSETS, r.request.url.split("jarvis.local/")[1])
            r.fulfill(path=f) if os.path.exists(f) else r.fulfill(status=404)
        pg.route("https://jarvis.local/**", sirve)
        pg.goto("https://jarvis.local/index.html")
        pg.wait_for_selector("body[data-listo]")
        foto = lambda n: pg.screenshot(path=os.path.join(carpeta, n + ".png"))     # noqa: E731
        di = lambda t: (pg.fill("#texto", t), pg.press("#texto", "Enter"))      # noqa: E731
        js = pg.evaluate

        # 1. la conversación de ayer quedó guardada y se empieza limpio
        pg.wait_for_timeout(700)
        assert pg.is_visible("#inicio") and "Zaid" in pg.inner_text("#inicio") and js("Jv.caras.guardados.map((c) => c.titulo)") == ["Cómo organizo el paseo a Buga con 7A"]
        foto("d1-inicio")
        di("¿Por qué el cielo es azul?")
        pg.wait_for_selector(".m.jv >> text=dispersión")
        assert not pg.is_visible("#inicio") and pg.inner_text("#titulo") == "Por qué el cielo es azul"
        pg.wait_for_timeout(400)
        foto("d2-chat")
        pg.click("#chats")
        pg.wait_for_selector(".charla >> nth=1")
        foto("d3-conversaciones")
        pg.fill("dialog input[type=search]", "permiso padres")
        assert pg.locator(".charla").count() == 1
        pg.click(".charla")
        pg.wait_for_selector("#chat >> text=Primero el permiso")
        assert js("Jv.caras.guardados.length") == 1 and pg.locator("#chat .m").count() == 2
        di("chat privado")
        pg.wait_for_selector("text=Chat privado: no se guarda")
        di("¿Por qué el cielo es azul, en secreto?")
        pg.wait_for_selector(".m.jv >> text=dispersión")
        pg.wait_for_timeout(500)
        assert "en secreto" not in js("JSON.parse(sessionStorage.s).datos + sessionStorage.chats")
        foto("d4-privado")
        di("nueva conversación")
        pg.wait_for_selector("text=Lo anterior quedó guardado")
        assert js("Jv.caras.guardados.length") == 2 and not js("document.body.classList.contains('priv')")

        # 2. los atajos de la burbuja contestan en la tarjeta
        js("Jv.evento('orden', '¿Por qué el cielo es azul?')")
        pg.wait_for_function("() => window.TARJ.some((t) => t.texto.includes('dispersión') && t.pregunta.includes('cielo'))")
        js("window.FOTO = '" + qr + "'; window.TARJ.length = 0; Jv.evento('atajo', 'foto')")
        pg.wait_for_function("() => window.TARJ.length >= 2 && window.TARJ[0].texto === ''")
        js("window.TARJ.length = 0; Jv.evento('atajo', 'persona:calida')")
        pg.wait_for_function("() => window.TARJ.length === 1")
        assert "cálida" in js("window.TARJ[0].texto") and js("getComputedStyle(document.documentElement).getPropertyValue('--ac')") == "#ffb38a"
        x = [h[1] for h in js("window.hechos") if h[0] == "burbujaDatos"][-1]
        assert x["persona"] == "calida" and len(x["personas"]) == 6 and -2**31 <= x["color"] < 2**31
        js("window.VISIBLE = true; Jv.evento('orden', 'hola')")
        pg.wait_for_timeout(600)

        # 3. el QR en vivo, el PC que cambia de dirección, el código viejo y el camino por internet
        js("""(q) => { const c = document.createElement("canvas"); c.width = 640; c.height = 480; const x = c.getContext("2d"), i = new Image(); i.onload = () => setInterval(() => { x.fillStyle = "#ccc"; x.fillRect(0, 0, 640, 480); x.drawImage(i, 170, 80, 320, 320); }, 50); i.src = q;
            Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: async () => c.captureStream(20) }, configurable: true }); }""", qr)
        pg.click("#nav [data-v=pc]")
        foto("d5-pc")
        pg.click("text=Escanear el QR")
        pg.wait_for_selector("text=Conectado a tu PC", timeout=15000)
        pc = js("Jv._prueba.d().pc")
        assert pc["base"] == "http://192.168.1.7:5055" and "10.0.0.3" in pc["bases"] and js("window.PC.pide[0].bases") == ["192.168.1.7"] and js("window.PC.pide[0].net") is True
        js("window.PC.host = '192.168.1.44'; window.PC.nueva = '192.168.1.44'")
        pg.click("text=Revisar conexión")
        pg.wait_for_function("() => Jv._prueba.d().pc.base === 'http://192.168.1.44:5055'")
        pg.wait_for_selector("text=Conectado a tu PC")
        foto("d6-conectado")
        js("window.PC.modo = 'fuera'; window.PC.net = true; Jv._prueba.d().pc.net = true")
        pg.click("text=Revisar conexión")
        pg.wait_for_selector("#v-pc >> text=No están en la misma wifi")
        assert pg.inner_text("#chip") == "PC por internet" and not pg.is_visible("text=Ver mi PC")
        foto("d7-internet")
        js("window.PC.modo = 'viejo'")
        pg.click("text=Revisar conexión")
        pg.wait_for_selector("text=allá se creó uno nuevo")
        n = js("window.PC.pide.length")
        pg.wait_for_timeout(5000)
        assert js("window.PC.pide.length") == n, "con un código que no sirve no se insiste"
        for v in ("hoy", "aula", "ajustes"):
            pg.click(f"#nav [data-v={v}]")
            pg.wait_for_timeout(250)
            foto("d8-" + v)
        js("document.querySelector('label.sw input[type=checkbox]')")
        pg.click("label.sw:has-text('Efectos de cristal')")
        assert js("document.body.classList.contains('llano')")
        foto("d9-sin-cristal")
        assert not [e for e in errs if "404" not in e], errs
        b.close()
    print("pantallas 2.4: bien")


if __name__ == "__main__":
    main(sys.argv[1])
