"""El copiloto de la 2.3 con un Android de mentira: llamadas, mensajes manejando, ojos, intérprete y el mapa sin internet. python android/pruebas/pantallas3.py CARPETA"""
import json
import os
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

from pantallas2 import ASSETS, AQUI, C, ESTILO, FALSO, M, RUTA, VIAS, g, http

OFM = "https://tiles.openfreemap.org/"
MAS = """
window.DICE = []; window.MAPAS = {}; window.BAJADOS = []; const viejo = window.Android.pide;
window.Android.pide = (i, a, j) => { const x = JSON.parse(j), si = (v) => { window.hechos.push([a, x]); setTimeout(() => Jv.vuelve(i, { v }), 5); };
  if (a === "escuchar") { si(true); if (window.DICE.length) setTimeout(() => Jv.evento("oido", window.DICE.shift()), 90); return; }
  if (a === "carro") { si({ conectados: ["Mazda 2"], nombre: "", conduce: !!x.on }); if ("on" in x) setTimeout(() => Jv.evento("conductor", x.on ? "1" : ""), 20); return; }
  if (a === "mapaBaja") { window.BAJADOS.push(x.url); return si(900); }
  if (a === "guardaMapa") { window.MAPAS[x.k] = x.txt; return si(true); }
  if (a === "leeMapa") return si(window.MAPAS[x.k] ? { t: Date.now(), fijo: true, txt: window.MAPAS[x.k] } : null);
  if (a === "lugar") return si(x.haz === "ver" ? [] : true);
  viejo(i, a, j); };
"""


def base(d):
    """La base de Colombia de verdad, hecha con la ciudad de mentira."""
    t = lambda e: "".join(f'<tag k="{k}" v="{v}"/>' for k, v in e.get("tags", {}).items())      # noqa: E731
    nod = {}
    for v in VIAS:
        for n, p in zip(v.get("nodes", [v["id"]]), v.get("geometry", [v])):
            nod[n] = (p["lat"], p["lon"], t(v) if v["type"] == "node" else nod.get(n, (0, 0, ""))[2])
    cam = (*g(0, 700)[::-1], '<tag k="highway" v="speed_camera"/><tag k="maxspeed" v="50"/>')
    nod[900000000] = cam
    with open(d + "/c.osm", "w") as f:
        f.write('<osm version="0.6">' + "".join(f'<node id="{i}" version="1" lat="{a}" lon="{o}">{x}</node>' for i, (a, o, x) in sorted(nod.items()))
                + "".join(f'<way id="{v["id"]}" version="1">' + "".join(f'<nd ref="{n}"/>' for n in v["nodes"]) + t(v) + "</way>" for v in VIAS if v["type"] == "way") + "</osm>")
    subprocess.run([sys.executable, os.path.join(AQUI, "..", "herramientas", "colombia.py"), d + "/c.osm", d], check=True, stdout=subprocess.DEVNULL)


def responde(j):
    d = json.loads(j)
    si = lambda t: json.dumps({"status": 200, "text": json.dumps(t), "ir": ""})      # noqa: E731
    if d["url"].startswith(OFM + "styles/"):
        return si(dict(ESTILO, sprite=OFM + "sprites/ofm", glyphs=OFM + "fonts/{fontstack}/{range}.pbf", layers=[{"id": "n", "type": "symbol", "layout": {"text-font": ["Noto Sans Regular"]}}]))
    if d["url"] == OFM + "planet":
        return si({"tiles": [OFM + "planet/2026_pt/{z}/{x}/{y}.pbf"]})
    if "nominatim" in d["url"]:
        return si([{"name": "Cali", "lon": str(C[0]), "lat": str(C[1] + .005), "boundingbox": [str(C[1] - .012), str(C[1] + .022), str(C[0] - .016), str(C[0] + .022)]}])
    return http(j)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    tmp = tempfile.mkdtemp()
    base(tmp)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        cx = b.new_context(viewport={"width": 393, "height": 800})
        pg = cx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") and "GL Driver" not in m.text else None)
        pg.expose_function("pyhttp", responde)
        d = {"ajustes": {"ia": "groq", "modelo": {"groq": "m"}, "nombre": "Profe", "avisoVivo": True, "mapa": {"fav": {"casa": list(RUTA[-1])}}}, "notas": [], "chat": [{"t": "Hola", "ts": 1}]}
        pg.add_init_script("window.DATOS = " + json.dumps(json.dumps(d)) + ";" + FALSO + MAS)

        def sirve(r):
            n = r.request.url.split("jarvis.local/")[1].split("?")[0]
            f = os.path.join(tmp, os.path.basename(n)) if "/co_" in n else os.path.join(ASSETS, n)
            r.fulfill(path=f) if os.path.exists(f) else r.fulfill(status=404)
        pg.route("https://jarvis.local/**", sirve)
        pg.route(OFM + "**", lambda r: r.fulfill(json=ESTILO, headers={"Access-Control-Allow-Origin": "*"}) if "/styles/" in r.request.url else r.fulfill(status=404, headers={"Access-Control-Allow-Origin": "*"}))
        pg.goto("https://jarvis.local/index.html")
        pg.wait_for_selector("body[data-listo]")
        foto = lambda n: pg.screenshot(path=os.path.join(carpeta, n + ".png"))     # noqa: E731
        hechos = lambda a: [x[1] for x in pg.evaluate("window.hechos") if x[0] == a]      # noqa: E731
        ve = lambda js, t=15000: pg.wait_for_function(js, timeout=t)      # noqa: E731
        dicho = lambda: [x["texto"] for x in hechos("hablar")]      # noqa: E731
        ult = "[...document.querySelectorAll('.m.jv:not(.pensando)')].pop().textContent"

        def pide(t):
            pg.fill("#texto", t)
            pg.press("#texto", "Enter")
        # llamadas: sí, no y la que se cae mientras pregunta
        pg.evaluate("window.DICE = ['sí, contesta']; Jv.evento('llamada', { de: 'Rosa Gil', app: '' })")
        ve("() => window.hechos.some((h) => h[0] === 'llamada' && h[1].haz === 'contesta')")
        pg.evaluate("window.DICE = ['mmm', 'no']; Jv.evento('llamada', { de: 'Pedro', app: 'WhatsApp' })")
        ve("() => window.hechos.some((h) => h[0] === 'llamada' && h[1].haz === 'rechaza')")
        assert "Te llama Pedro por WhatsApp. ¿Contesto?" in dicho() and "¿Contesto? Di sí o no." in dicho(), dicho()
        n = len(hechos("llamada"))
        pg.evaluate("window.DICE = []; Jv.evento('llamada', { de: 'Banco', app: '' })")
        pg.wait_for_timeout(400)
        pg.evaluate("Jv.evento('llamadaFin', '')")
        pg.wait_for_timeout(500)
        assert not [x for x in hechos("llamada")[n:] if x["haz"] in ("contesta", "rechaza")]
        # un mensaje manejando
        pg.evaluate("window.DICE = ['dile que llego en diez minutos', 'sí']; Jv.evento('mensaje', { id: 'n7', de: 'Rosa Gil', app: 'WhatsApp', texto: '¿Dónde vienes?', resp: true })")
        ve("() => window.hechos.some((h) => h[0] === 'responderNoti')")
        assert hechos("responderNoti") == [{"id": "n7", "texto": "Llego en diez minutos"}]
        pg.evaluate("window.DICE = ['sí', 'ya voy', 'no']; Jv.evento('mensaje', { id: 'n8', de: 'Ana', app: 'WhatsApp', texto: 'Hola', resp: true })")
        ve("() => window.hechos.some((h) => h[0] === 'hablar' && h[1].texto === 'No lo envié.')")
        assert len(hechos("responderNoti")) == 1
        # modo conductor: a dónde vamos, y arranca
        pg.evaluate("window.DICE = ['a Chipichape', 'dale']")
        pide("voy manejando")
        ve("() => Jv.nuevo.mapa && Jv.nuevo.mapa._E.v", 40000)
        assert any("Chipichape está a 2,0 km" in t and "¿Arranco?" in t for t in dicho()), dicho()
        mf = next(x for x in pg.frames if "mapa.html" in x.url)
        assert mf.evaluate("window.Jv.base.hay && window.Jv.base.fecha.length === 10")
        ve("() => Jv.nuevo.mapa._E.cosas.length > 0")
        print("bien · en la vía:", pg.evaluate("JSON.stringify(Jv.nuevo.mapa._E.cosas.map((c) => [c.k, Math.round(c.s), c.max]))"), pg.evaluate("JSON.stringify(Jv.nuevo.mapa._E.lims.slice(0, 2))"))
        pg.evaluate("Jv.evento('conductor', ''); Jv.evento('parqueo', { lat: 3.4509, lon: -76.53, prec: 9 }); Jv.nuevo.mapa.termina(); Jv.mapaCierra()")
        pide("¿dónde dejé el carro?")
        ve("() => Jv.nuevo.mapa && Jv.nuevo.mapa._E.rutas.length", 40000)
        assert pg.evaluate("Jv.nuevo.mapa._E.modo") == "pie" and "Lo dejaste hace un momento, a 100 metros" in pg.evaluate(ult), pg.evaluate(ult)
        pg.evaluate("Jv.nuevo.mapa.pide({ modo: 'carro' }); Jv.mapaCierra()")
        # los ojos
        pg.evaluate("Jv._prueba.pedir('abre los ojos')")
        ve("() => window.hechos.filter((h) => h[0] === 'vivo' && h[1].haz === 'imagen').length > 1")
        im = [h for h in hechos("vivo") if h["haz"] == "imagen"][0]["img"]
        assert im.startswith("data:image/jpeg;base64,") and len(im) > 3000
        pg.wait_for_timeout(500)
        foto("g1-ojos")
        pg.click("#ojos >> text='Cerrar cámara'")
        assert hechos("ojos")[-1] == {"on": False} and not pg.query_selector("#ojos")
        # el intérprete, que reemplaza la conversación
        pg.evaluate("void Jv.nuevo.hacer({ hacer: 'interprete', a: 'español', b: 'inglés' })")
        ve("() => window.hechos.some((h) => h[0] === 'vivo' && h[1].haz === 'empieza' && h[1].aparte)")
        x = [h for h in hechos("vivo") if h["haz"] == "empieza"][-1]
        assert x["funciones"] == [] and "intérprete profesional entre español y inglés" in x["sistema"].replace("español e", "español y"), x
        pg.evaluate("Jv.evento('vivo', 'yo|¿Cuánto cuesta este libro?'); Jv.evento('vivo', 'jarvis|How much is this book?'); Jv.evento('vivo', 'turno|'); Jv.evento('vivo', 'yo|It is ten dollars.'); Jv.evento('vivo', 'jarvis|Cuesta diez dólares.')")
        pg.wait_for_timeout(500)
        foto("g2-interprete")
        pg.evaluate("Jv.evento('vivo', 'fin|')")
        # bajar la ciudad y usarla sin internet
        pide("descarga el mapa de Cali")
        pg.click("dialog >> text='Descargar'")
        pg.wait_for_selector("#baja-p")
        foto("g3-descarga")
        ve(f"() => {ult}.includes('Listo el mapa de Cali')", 60000)
        baj = pg.evaluate("window.BAJADOS")
        assert any("/planet/2026_pt/14/" in u for u in baj) and OFM + "fonts/Noto%20Sans%20Regular/0-255.pbf" in baj and OFM + "sprites/ofm@2x.png" in baj, baj[:8]
        cx.set_offline(True)
        pg.evaluate("window.hechos = []; Jv.nuevo.contar = 0")
        pide("llévame a casa")
        ve("() => Jv.nuevo.mapa && Jv.nuevo.mapa._E.rutas.length", 40000)
        r = pg.evaluate("(() => { const r = Jv.nuevo.mapa._E.rutas[0]; return [r.local, Math.round(r.m), r.man.map((m) => m.texto)]; })()")
        assert r[0] and 1900 < r[1] < 2300, r
        assert not [h for h in hechos("http") if "valhalla" in h["url"] or "overpass" in h["url"]], "sin internet no debe pedir nada"
        print("bien · ruta sin internet:", r)
        mf = next(x for x in pg.frames if "mapa.html" in x.url)
        pg.wait_for_timeout(1200)
        foto("g4-sin-internet")
        pg.evaluate("Jv.nuevo.mapa.pide({ simula: 1 })")
        ve("() => { const m = Jv.nuevo.mapa; return m._esc && m._esc.E.S && m._esc.cuenta().vertices > 3000 && m._cam.s > 60; }", 60000)
        mf.evaluate("() => { window.requestAnimationFrame = () => 0; }")
        pg.wait_for_timeout(800)
        foto("g5-viaje-sin-internet")
        pg.evaluate("Jv.nuevo.mapa.termina(); Jv.mapaCierra()")
        cx.set_offline(False)
        pg.evaluate("Jv.app.irA('ajustes')")
        pg.evaluate("[...document.querySelectorAll('#v-ajustes h2')].find((h) => h.textContent === 'En el carro').scrollIntoView()")
        pg.wait_for_timeout(300)
        foto("g6-ajustes")
        malos = [e for e in errs if "404" not in e and "Failed to load resource" not in e and "INTERNET_DISCONNECTED" not in e]
        assert not malos, malos[:6]
        b.close()
    print("TODO BIEN")


if __name__ == "__main__":
    main(sys.argv[1])
