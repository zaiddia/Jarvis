"""Las pantallas nuevas de la 2.0 con un Android, una IA, un Gmail y un mapa de mentira. python android/pruebas/pantallas2.py CARPETA"""
import json
import math
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(AQUI, "..", "app", "src", "main", "assets")
HOY = "2026-12-31"
FALSO = """
window.hechos = []; window.S = { pod: { encima: true, notis: false, brillo: false, bloqueo: false, nomolestar: false, libre: true, completa: true, oidoListo: false } };
window.Android = { pide(i, a, j) { const x = JSON.parse(j); window.hechos.push([a, x]); (async () => { let v = true; const P = window.S.pod;
  if (a === "info") v = { version: "2.0", datos: window.DATOS, secretos: ["clave_groq", "clave_gemini", "correo"], permisos: { calendario: true }, lanzado: null };
  else if (a === "http") { v = JSON.parse(await window.pyhttp(j)); if (v.error) return Jv.vuelve(i, v); }
  else if (a === "flujo") { const r = await window.pyhttp(j), o = typeof r === "string" ? JSON.parse(r) : r; if (o.error) return Jv.vuelve(i, o); if (o.status !== 200) return Jv.vuelve(i, { v: o }); const m = JSON.parse(o.text).choices[0].message, D = (d) => Jv.trozo(x.flujo, "data: " + JSON.stringify({ choices: [{ delta: d }] }) + "\\n"); if (m.tool_calls) D({ tool_calls: m.tool_calls }); for (const p of (m.content || "").match(/\\S+\\s*/g) || []) { D({ content: p }); await new Promise((r) => setTimeout(r, 12)); } v = { status: 200, text: "" }; }
  else if (a === "hablarTrozo") { if (x.fin) setTimeout(() => Jv.evento("dicho", ""), 50); }
  else if (a === "llaves") { const L = window.S.ll = window.S.ll || [{ fin: "…aB12", usa: true }]; if (x.haz === "agregar") L.push({ fin: "…" + x.valor.slice(-4) }); if (x.haz === "quitar") L.splice(x.n, 1); v = L; }
  else if (a === "poderes") v = P; else if (a === "poder") { P[x.cual] = true; v = P; } else if (a === "despierto") { Object.assign(P, x); v = P; }
  else if (a === "oidoBajar") { Jv.evento("oido%", "40"); await new Promise((r) => setTimeout(r, 300)); P.oidoListo = true; }
  else if (a === "notis") v = [{ id: "n1", app: "WhatsApp", de: "Rosa Gil", texto: "Profe, ¿a qué hora es la reunión?", chat: true, resp: true }];
  else if (a === "apps") v = [{ nombre: "WhatsApp", paquete: "w" }]; else if (a === "eventos") v = []; else if (a === "contactos") v = [];
  else if (a === "hablar") setTimeout(() => Jv.evento("dicho", ""), 120); else if (a === "grabaciones") v = { archivos: {}, on: "", desde: 0 };
  else if (a === "pantalla" || a === "foto") v = window.IMG; else if (a === "archivo") { window.ARCH = x; v = { donde: "Descargas › Jarvis", abierto: true }; }
  else if (a === "casaBuscar") v = ["192.168.1.20"]; else if (a === "casaPide") v = JSON.stringify(x.cmd === 0 ? { msg: { did: "d1" } } : { msg: { data: { 1: 1, 4: 500 } } });
  else if (a === "ubicacion") v = { lat: 3.45, lon: -76.53, prec: 8, vel: 0, rumbo: -1, edad: 10 }; else if (a === "alarmaPropia") v = { t: 1, aviso: "" };
  else if (a === "seguir") { if (x.on) setTimeout(() => Jv.evento("gps", { lat: 3.45, lon: -76.53, prec: 8, vel: 0, rumbo: -1, edad: 10 }), 60); }
  else if (a === "correo") v = x.haz === "ver" ? [{ id: "12", de: "Rectoría <rector@x.co>", asunto: "Acta de la reunión", fecha: "Wed, 30 Dec 2026 08:00:00 -0500", nuevo: "1" }, { id: "9", de: "Rosa Gil <rosa@x.co>", asunto: "Permiso", fecha: "", nuevo: "" }] : x.haz === "leer" ? { de: "Rectoría <rector@x.co>", responder: "rector@x.co", asunto: "Acta de la reunión", fecha: "", mid: "<a@x>", adjuntos: "acta.pdf", texto: "Buenos días.\\nAdjunto el acta. Por favor firmarla el viernes." } : true;
  else if (a === "vivo") { if (x.haz === "empieza") setTimeout(() => { Jv.evento("vivo", "listo|"); for (let k = 0; k < 20; k++) setTimeout(() => Jv.evento("vivo", "nivel|" + (30 + 40 * Math.random())), k * 40); }, 80); if (x.haz === "termina") setTimeout(() => Jv.evento("vivo", "fin|"), 50); }
  Jv.vuelve(i, { v }); })().catch((e) => Jv.vuelve(i, { error: e.message })); } };
"""


def cod(pts):
    s, a, b = "", 0, 0
    for x, y in pts:
        u, w = round(y * 1e6), round(x * 1e6)
        for v in (u - a, w - b):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 32:
                s += chr((32 | (v & 31)) + 63)
                v >>= 5
            s += chr(v + 63)
        a, b = u, w
    return s


C = (-76.53, 3.45)
M = 1 / 111195
RUTA = [C] + [(C[0], C[1] + k * 100 * M) for k in range(1, 13)] + [(C[0] + k * 100 * M / math.cos(math.radians(3.45)), C[1] + 1200 * M) for k in range(1, 9)]
ESTILO = {"version": 8, "glyphs": "https://tiles.openfreemap.org/f/{fontstack}/{range}.pbf", "sources": {"c": {"type": "geojson", "data": {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": {"type": "LineString", "coordinates": g}} for g in
          [[[C[0] + k * .0018, C[1] - .02], [C[0] + k * .0018, C[1] + .03]] for k in range(-9, 10)] + [[[C[0] - .02, C[1] + k * .0018], [C[0] + .03, C[1] + k * .0018]] for k in range(-9, 14)]]}}},
          "layers": [{"id": "f", "type": "background", "paint": {"background-color": "#10161f"}}, {"id": "calles", "type": "line", "source": "c", "paint": {"line-color": "#33415a", "line-width": 9}}]}
pedidas = []
conversa = []


def http(j):
    d = json.loads(j)
    u, b = d["url"], d.get("body") or ""
    pedidas.append(u)
    si = lambda t: json.dumps({"status": 200, "text": t if isinstance(t, str) else json.dumps(t), "ir": ""})      # noqa: E731
    if "api.groq.com" in u:
        ms = json.loads(b)["messages"]
        q = ms[-1]["content"]
        usa = lambda *l: si({"choices": [{"message": {"content": "", "tool_calls": [{"index": i, "id": f"c{i}", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(l)]}}]})      # noqa: E731
        conversa.append(ms)
        if ms[-1]["role"] == "tool":
            r = "Listo. " + " ".join(m["content"] for m in ms if m["role"] == "tool")[:300]
            return si({"choices": [{"message": {"content": r}}]})
        if isinstance(q, str) and "recuérdame llevar los libros" in q and "saca SOLO" not in q:
            return usa(("alarma", {"accion": "poner", "hora": "05:00"}), ("recordatorio", {"texto": "llevar los libros", "fecha": "2027-01-02", "hora": "06:00"}))
        if isinstance(q, str) and q.endswith("cámbiala a las 6"):
            return usa(("alarma", {"accion": "poner", "hora": "06:00"}))
        if isinstance(q, str) and "dile a Rosa que llego tarde" in q and "saca SOLO" not in q:
            return usa(("responder_mensaje", {"a": "Rosa", "texto": "Llego tarde"}))
        if isinstance(q, str) and "saca SOLO" in q:
            return si({"choices": [{"message": {"content": json.dumps({"nuevos": ["Le gusta el vallenato"], "corrige": [], "resumen": "Organizó su madrugada."})}}]})
        if isinstance(q, list):
            r = "Hay un mensaje de error: falta espacio. Borra fotos viejas."
        elif "Prepara el contenido" in q:
            r = json.dumps({"titulo": "El ciclo del agua", "subtitulo": "Grado 5", "secciones": [{"titulo": "Evaporación", "puntos": ["El sol calienta el agua", "Sube como vapor"]}]})
        elif "Alguien le escribió" in q:
            r = json.dumps({"quiere": "Saber la hora.", "riesgo": "bajo", "porque": "es una pregunta.", "cuidado": "", "respuestas": [{"estilo": "Cordial", "texto": "Hola Rosa, es a las 3."}]})
        elif "Escribe un correo" in q:
            r = json.dumps({"asunto": "Cambio de clase", "texto": "Hola Rosa:\n\nMañana no hay clase.\n\nSaludos."})
        else:
            r = "Piden firmar el acta el viernes."
        return si({"choices": [{"message": {"content": r}}]})
    if "news.google" in u:
        if "&x=1" not in u:
            return json.dumps({"status": 302, "text": "", "ir": u + "&x=1"})
        return si("<rss><channel>" + "".join(f"<item><title>Noticia número {k} sobre la educación en el país - El Diario</title><link>https://news.google.com/a{k}</link><pubDate>Thu, 31 Dec 2026 12:00:00 GMT</pubDate><source url='https://x.co'>El Diario</source></item>" for k in range(6)) + "</channel></rss>")
    if "open-meteo" in u:
        dias = [f"2027-01-{k:02d}" for k in range(1, 8)]
        return si({"current": {"time": HOY + "T22:00", "temperature_2m": 24.3, "apparent_temperature": 26, "weather_code": 2, "relative_humidity_2m": 78},
                   "hourly": {"time": [f"{x}T{h:02d}:00" for x in [HOY] + dias for h in range(24)], "temperature_2m": [22] * 192, "precipitation_probability": [30] * 192, "weather_code": [61] * 192},
                   "daily": {"time": [HOY] + dias[:6], "weather_code": [2, 0, 61, 95, 3, 1, 80], "temperature_2m_max": [30] * 7, "temperature_2m_min": [19] * 7, "precipitation_probability_max": [70, 10, 80, 90, 40, 20, 60]}})
    if "valhalla" in u and "/route" in u:
        return si({"trip": {"summary": {"time": 240}, "legs": [{"shape": cod(RUTA), "maneuvers": [{"type": 1, "instruction": "Conduce hacia el norte por la Calle 5.", "begin_shape_index": 0, "length": 1.2, "street_names": ["Calle 5"]},
                   {"type": 10, "instruction": "Gira a la derecha hacia la Carrera 100.", "begin_shape_index": 12, "length": .8, "street_names": ["Carrera 100"]}, {"type": 4, "instruction": "Has llegado.", "begin_shape_index": 20, "length": 0}]}]},
                   "alternates": [{"trip": {"summary": {"time": 420}, "legs": [{"shape": cod([C, (C[0] + .004, C[1]), (C[0] + .004, C[1] + 1200 * M), RUTA[-1]]), "maneuvers": [{"type": 1, "instruction": "Conduce.", "begin_shape_index": 0, "length": 2, "street_names": ["Avenida 3"]}, {"type": 4, "instruction": "Fin", "begin_shape_index": 3, "length": 0}]}]}}]})
    if "trace_attributes" in u:
        return si({"edges": [{"length": 5, "speed_limit": 50}]})
    if "overpass" in u:
        return si({"elements": [{"lon": C[0], "lat": C[1] + 700 * M, "tags": {"maxspeed": "50"}}] if "speed_camera" in b else [{"lon": C[0] + .002, "lat": C[1] + .003, "tags": {"name": "Droguería La Salud", "addr:street": "Calle 9"}}, {"lon": C[0] - .004, "lat": C[1] + .006, "tags": {"name": "Farmacia Central"}}, {"lon": C[0], "lat": C[1] - .005, "tags": {"name": "Cruz Verde"}}]})
    if "photon" in u:
        return si({"features": [{"properties": {"name": "Chipichape", "city": "Cali", "countrycode": "CO", "street": "Avenida 6"}, "geometry": {"coordinates": list(RUTA[-1])}}]})
    if "api.github.com" in u:
        return si([{"assets": [{"name": "Jarvis-Android-2.1.apk", "browser_download_url": "https://github.com/zaiddia/Jarvis/releases/download/x/Jarvis-Android-2.1.apk"}]}])
    return json.dumps({"error": "no se esperaba " + u})


def main(carpeta):
    from playwright.sync_api import sync_playwright
    os.makedirs(carpeta, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": 393, "height": 800}, device_scale_factor=1.5)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.expose_function("pyhttp", http)
        d = {"ajustes": {"ia": "groq", "modelo": {"groq": "m"}, "correo": "profe@gmail.com", "nombre": "Profe"}, "notas": [], "chat": []}
        pg.add_init_script("window.DATOS = " + json.dumps(json.dumps(d)) + ";" + FALSO + "window.IMG = (() => { const c = document.createElement('canvas'); c.width = 60; c.height = 90; c.getContext('2d').fillRect(0, 0, 60, 90); return c.toDataURL('image/jpeg'); })();")

        def sirve(r):
            f = os.path.join(ASSETS, r.request.url.split("jarvis.local/")[1].split("?")[0])
            r.fulfill(path=f) if os.path.exists(f) else r.fulfill(status=404)
        pg.route("https://jarvis.local/**", sirve)
        pg.route("https://tiles.openfreemap.org/**", lambda r: r.fulfill(json=ESTILO, headers={"Access-Control-Allow-Origin": "*"}) if "/styles/" in r.request.url else r.fulfill(status=404, headers={"Access-Control-Allow-Origin": "*"}))
        pg.goto("https://jarvis.local/index.html")
        pg.wait_for_selector("body[data-listo]")
        foto = lambda n: pg.screenshot(path=os.path.join(carpeta, n + ".png"))     # noqa: E731
        ult = "[...document.querySelectorAll('.m.jv:not(.pensando)')].pop().textContent"

        def di(t, espera):
            pg.fill("#texto", t)
            pg.press("#texto", "Enter")
            try:
                pg.wait_for_function(f"(x) => {ult}.includes(x) && !document.querySelector('.pensando')", arg=espera, timeout=12000)
            except Exception:
                raise AssertionError(f"«{t}» → {pg.evaluate(ult)} (esperaba {espera}) {errs}")
        hechos = lambda a: [x[1] for x in pg.evaluate("window.hechos") if x[0] == a]      # noqa: E731
        cierra = lambda: pg.click("dialog >> text='Cerrar'")      # noqa: E731
        foto("a1-inicio")
        di("¿qué mensajes tengo?", "Rosa Gil, por WhatsApp")
        di("respóndele a Rosa que la reunión es a las 3", "¿Lo envío?")
        foto("a2-confirma")
        assert not hechos("responderNoti")
        di("no", "no lo hago")
        di("respóndele a Rosa que la reunión es a las 3", "¿Lo envío?")
        pg.click("#sug >> text='Sí'")
        pg.wait_for_function(f"() => {ult}.includes('Enviado a Rosa')")
        assert hechos("responderNoti") == [{"id": "n1", "texto": "La reunión es a las 3"}]
        pg.fill("#texto", "¿qué le respondo a Rosa?")
        pg.press("#texto", "Enter")
        pg.wait_for_selector("dialog >> text=Responderle a Rosa")
        pg.click("dialog >> text='Enviar'")
        pg.wait_for_function(f"() => {ult}.includes('es a las 3.')")
        di("¿qué hay en mi pantalla?", "falta espacio")
        di("revisa mi correo", "1. Rectoría: Acta")
        foto("a3-correos")
        pg.click("dialog >> text='Rectoría'")
        pg.wait_for_selector("dialog >> text=firmarla el viernes")
        pg.click("dialog >> text='Resumir'")
        pg.wait_for_selector("dialog >> text=Piden firmar")
        foto("a4-correo")
        cierra()
        di("envíale un correo a Rosa que diga que mañana no hay clase", "revísalo y toca Enviar")
        assert pg.input_value("dialog input[type=email]") == "rosa@x.co"
        foto("a5-redactar")
        pg.click("dialog >> text='Enviar'")
        pg.wait_for_function(f"() => {ult}.includes('Correo enviado a rosa@x.co')")
        di("noticias de educación", "Sobre educación")
        foto("a6-noticias")
        cierra()
        di("pronóstico en Cali", "probabilidad") if False else None
        di("pronóstico", "Lleva sombrilla")
        foto("a7-clima")
        cierra()
        di("hazme una presentación sobre el ciclo del agua", "Listo la presentación")
        assert pg.evaluate("window.ARCH.nombre") == "El ciclo del agua.pptx"
        # ajustes
        pg.click("#nav [data-v=ajustes]")
        pg.wait_for_selector("#p-burbuja")
        pg.select_option("#ia", "gemini")
        pg.fill("#clave", "otra-clave-9xYz")
        pg.click("text='Guardar y probar'")
        pg.wait_for_selector("text=Clave 2, termina en …9xYz")
        foto("b0-claves")
        pg.select_option("#ia", "groq")
        pg.locator("#poderes").scroll_into_view_if_needed()
        foto("b1-poderes")
        pg.click("text='Bajar el oído'")
        pg.wait_for_selector("#p-oido:checked")
        pg.click("#poderes >> text='Permitir' >> nth=0")
        pg.click("text='Nueva rutina'")
        pg.fill("dialog input[type=text]", "Buenos días")
        pg.fill("dialog textarea", "¿Qué hora es?\n¿Qué mensajes tengo?")
        pg.fill("dialog input[type=time]", "05:30")
        foto("b2-rutina")
        pg.click("dialog >> text='Guardar'")
        pg.wait_for_selector("text=5:30 a. m., de lunes a viernes")
        assert hechos("alarmaPropia")[-1]["dias"] == "0111110"
        pg.click("text='Buscar aparatos'")
        pg.wait_for_selector("dialog input")
        pg.fill("dialog input", "Luz de la sala")
        pg.click("dialog >> text='Guardar'")
        pg.click("#nav [data-v=hablar]")
        di("prende la luz de la sala", "Luz de la sala: encendido")
        di("buenos días", "Rosa Gil")
        # piensa, usa varias herramientas y entiende lo que sigue
        di("pon una alarma a las 5 y recuérdame llevar los libros", "Anotado: Llevar los libros")
        assert hechos("alarma")[-1]["hora"] == 5
        pg.wait_for_function("() => Jv._prueba.d().chat.slice(-1)[0].t.startsWith('Listo. Alarma')")
        di("mejor cámbiala a las 6", "puesta para las 6")
        assert any("llevar los libros" in str(m["content"]) for m in conversa[-1][1:-3]) and "AHORA" in conversa[-1][0]["content"]
        foto("b3-piensa")
        pg.fill("#texto", "profe dile a Rosa que llego tarde porfa")
        pg.press("#texto", "Enter")
        pg.wait_for_selector("#sug >> text='Sí'")
        antes = len(hechos("responderNoti"))
        pg.click("#sug >> text='No'")
        di("recuerda que tomo café sin azúcar", "Lo recordaré")
        pg.evaluate("Jv.app.repasar(1)")
        pg.wait_for_function("() => Jv._prueba.d().memoria.length === 2 && Jv._prueba.d().resumenes.length === 1")
        di("cuéntame un chiste corto", "firmar")
        assert "café sin azúcar" in conversa[-1][0]["content"] and "vallenato" in conversa[-1][0]["content"]
        # conversación en vivo
        pg.click("#mic")
        pg.click("dialog >> text='Entendido, hablemos'")
        pg.wait_for_function("() => document.querySelector('#viva-estado').textContent === 'Te escucho'")
        x = next(h for h in hechos("vivo") if h["haz"] == "empieza")
        assert len(x["funciones"]) > 20 and "café sin azúcar" in x["sistema"] and "VOZ EN VIVO" in x["sistema"]
        res = lambda: [h for h in hechos("vivo") if h["haz"] == "respuesta"]      # noqa: E731
        pg.evaluate("Jv.evento('vivo', 'yo|Respóndele a Rosa que ya voy'); Jv.evento('vivoOrden', { id: 'f1', nombre: 'responder_mensaje', args: { a: 'Rosa', texto: 'ya voy' } })")
        pg.wait_for_function("() => window.hechos.some((h) => h[0] === 'vivo' && h[1].haz === 'respuesta')")
        assert "TODAVÍA NO" in res()[0]["texto"]
        pg.evaluate("Jv.evento('vivo', 'jarvis|¿Lo envío?'); Jv.evento('vivo', 'turno|'); Jv.evento('vivoOrden', { id: 'f2', nombre: 'confirmar', args: {} })")      # el modelo no puede confirmar solo
        pg.wait_for_function("() => window.hechos.filter((h) => h[0] === 'vivo' && h[1].haz === 'respuesta').length === 2")
        assert "todavía no ha dicho que sí" in res()[1]["texto"] and len(hechos("responderNoti")) == antes
        pg.evaluate("Jv.evento('vivo', 'yo|Sí, dale'); Jv.evento('vivoOrden', { id: 'f3', nombre: 'confirmar', args: {} })")
        pg.wait_for_function("(n) => window.hechos.filter((h) => h[0] === 'responderNoti').length === n + 1", arg=antes)
        pg.evaluate("Jv.evento('vivo', 'jarvis|Listo, ya le envié el mensaje a Rosa.'); for (let k = 0; k < 8; k++) setTimeout(() => Jv.evento('vivo', 'habla|60'), k * 40)")
        pg.wait_for_timeout(420)
        foto("c2-vivo-habla")
        pg.evaluate("Jv.evento('vivo', 'turno|'); Jv.evento('vivo', 'oye|'); Jv.evento('vivoOrden', { id: 'f4', nombre: 'descansar', args: {} })")
        pg.wait_for_selector("#viva", state="detached")
        assert "Listo, ya le envié" in pg.evaluate("Jv._prueba.d().chat.slice(-1)[0].t")
        # mapa
        pg.fill("#texto", "llévame a Chipichape")
        pg.press("#texto", "Enter")
        f = pg.frame_locator("#mapa")
        f.locator("text='Empezar'").wait_for(timeout=20000)
        pg.wait_for_timeout(1500)
        foto("d1-ruta")
        f.locator("text='Empezar'").click()
        pg.wait_for_timeout(400)
        for s in range(0, 2001, 40):
            k = min(s, 1200)
            e = max(0, s - 1200)
            pg.evaluate("(q) => Jv.evento('gps', q)", {"lat": C[1] + k * M, "lon": C[0] + e * M / math.cos(math.radians(3.45)), "prec": 6, "vel": 15, "rumbo": 90 if e else 0, "edad": 5})
            pg.wait_for_timeout(60)
            if s == 800:
                pg.wait_for_timeout(900)
                foto("d2-viaje")
                m = next(x for x in pg.frames if "mapa.html" in x.url)
                n = m.evaluate("['yo', 'ruta', 'hecho'].map((c) => window.parent.Jv.nuevo.mapa._mapa.queryRenderedFeatures({ layers: [c] }).length)")
                assert min(n) > 0, n
                assert "Faltan" in pg.evaluate("Jv.nuevo.mapa.falta()")
        dicho = [x["texto"] for x in hechos("hablar")]
        assert any("gira a la derecha" in t for t in dicho) and any("Cámara de velocidad" in t and "50" in t for t in dicho) and any("Llegaste" in t for t in dicho), dicho
        foto("d3-llego")
        pg.evaluate("Jv.mapaCierra()")
        pg.fill("#texto", "farmacias cerca")
        pg.press("#texto", "Enter")
        f.locator(".it >> text=Droguería La Salud").wait_for(timeout=15000)
        pg.wait_for_timeout(900)
        foto("d4-cerca")
        pg.evaluate("Jv.mapaCierra()")
        pg.wait_for_selector("dialog >> text=Hay una versión nueva", timeout=40000)
        foto("e1-version")
        cierra()
        malos = [e for e in errs if "404" not in e and "Failed to load resource" not in e]
        assert not malos, malos
        b.close()
    print("bien · frases del viaje:", dicho[-8:])


if __name__ == "__main__":
    main(sys.argv[1])
