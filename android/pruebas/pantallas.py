"""Las pantallas de la app con un Android de mentira y el panel del celular de verdad (el mismo que corre en el PC).

python android/pruebas/pantallas.py CARPETA_DE_CAPTURAS
"""
import json
import os
import urllib.error
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(AQUI, "..", "app", "src", "main", "assets")
FALSO = """
window.hechos = []; const S = JSON.parse(sessionStorage.getItem("s") || "{}"); const pon = () => sessionStorage.setItem("s", JSON.stringify(S)); S.sec = S.sec || {};
window.Android = { pide(i, a, j) { const x = JSON.parse(j); window.hechos.push([a, x]); (async () => { let v = true;
  if (a === "info") v = { version: "prueba", datos: S.datos, secretos: Object.keys(S.sec), permisos: { calendario: false }, lanzado: null };
  else if (a === "guardar") { S.datos = x.json; pon(); }
  else if (a === "secreto") { if (x.valor) S.sec[x.nombre] = { v: x.valor, h: x.host }; else delete S.sec[x.nombre]; pon(); }
  else if (a === "http") { const r = await window.pyhttp(j, JSON.stringify(S.sec)); if (r.error) return Jv.vuelve(i, r); v = r; }
  else if (a === "flujo") { const r = await window.pyhttp(j, JSON.stringify(S.sec)), o = typeof r === "string" ? JSON.parse(r) : r; if (o.error) return Jv.vuelve(i, o); if (o.status !== 200) return Jv.vuelve(i, { v: o }); const m = JSON.parse(o.text).choices[0].message, D = (d) => Jv.trozo(x.flujo, "data: " + JSON.stringify({ choices: [{ delta: d }] }) + "\\n"); if (m.tool_calls) D({ tool_calls: m.tool_calls }); for (const p of (m.content || "").match(/\\S+\\s*/g) || []) { D({ content: p }); await new Promise((r) => setTimeout(r, 12)); } v = { status: 200, text: "" }; }
  else if (a === "pc") { const r = await window.pypc(j, JSON.stringify(S.sec)); if (r.error) return Jv.vuelve(i, r); v = r; }
  else if (a === "contactos") v = [{ nombre: "Rosa Gil", numero: "3001234567" }]; else if (a === "apps") v = [{ nombre: "Calculadora", paquete: "c" }];
  else if (a === "eventos") v = []; else if (a === "foto") v = window.fotoFalsa; else if (a === "descargar") v = "Quedó en Descargas › Jarvis: " + x.nombre;
  else if (a === "hablarTrozo") { if (x.fin) setTimeout(() => Jv.evento("dicho", ""), 50); } else if (a === "hablar") setTimeout(() => Jv.evento("dicho", ""), 150);
  else if (a === "grabar") { S.on = x.id; S.desde = Date.now(); S.ar = S.ar || {}; pon(); }
  else if (a === "timbre") { if ("on" in x) { S.tb = x.on; pon(); } v = { on: !!S.tb, libre: true }; }
  else if (a === "grabaciones" || a === "dejaDeGrabar") { S.ar = S.ar || {}; if (a === "dejaDeGrabar" && S.on) { S.ar[S.on] = 5000; S.on = ""; pon(); } v = { archivos: S.ar, on: S.on || "", desde: S.desde || 0 }; }
  else if (a === "borrarGrabacion") { delete S.ar[x.id]; pon(); }
  else if (a === "subirGrabacion") { const r = await window.pypc(JSON.stringify({ base: x.base, ruta: "/api/grabacion", cuerpo: { id: x.id, nombre: x.nombre, modo: x.modo, total: 6, desde: 0, datos: btoa("sonido") } }), JSON.stringify(S.sec)); Jv.evento("subida", x.id + " 100"); v = JSON.parse(r.text); }
  else if (a === "recordar") v = { aviso: "" }; else if (a === "volumen") v = { a: 50 };
  Jv.vuelve(i, { v }); })(); } };
"""


def http(j, sec):
    d, s = json.loads(j), json.loads(sec)
    u = d["url"]
    if "api.groq.com" in u:                             # una IA de mentira
        assert s["clave_groq"]["h"] == "api.groq.com"
        if u.endswith("/models"):
            return {"status": 200, "text": '{"data":[{"id":"llama-9-versatile"}]}'}
        q = json.loads(d["body"])["messages"][-1]["content"]
        if "Alguien le escribió" in str(q):
            return {"status": 200, "text": json.dumps({"choices": [{"message": {"content": json.dumps({"quiere": "Saber por qué perdió la materia.", "riesgo": "medio", "porque": "viene molesta y puede escalar.",
                    "cuidado": "no prometas cambiar la nota.", "respuestas": [{"estilo": "Cordial", "texto": "Buenas tardes. Entiendo su preocupación; con gusto le explico cómo se calificó. ¿Puede venir el [día]?"},
                    {"estilo": "Breve", "texto": "Buenas tardes, revisemos juntos las notas el [día]."}, {"estilo": "Firme", "texto": "La nota corresponde a lo entregado; se la explico en persona."}]})}}]})}
        ms = json.loads(d["body"])["messages"]
        if "madrugar" in str(q) and ms[-1]["role"] != "tool":
            return {"status": 200, "text": json.dumps({"choices": [{"message": {"content": "", "tool_calls": [{"index": 0, "id": "a", "function": {"name": "alarma", "arguments": json.dumps({"accion": "poner", "hora": "05:00"})}}]}}]})}
        if ms[-1]["role"] == "tool":
            return {"status": 200, "text": json.dumps({"choices": [{"message": {"content": ms[-1]["content"]}}]})}
        r = "Por la dispersión de la luz: el azul se reparte más por el cielo."
        return {"status": 200, "text": json.dumps({"choices": [{"message": {"content": r}}]})}
    if "wikipedia" in u:
        ex = ("La fotosíntesis es un proceso químico que ocurre en las plantas, las algas y algunas bacterias.\n== Cloroplastos ==\n"
              "Los cloroplastos son los orgánulos donde ocurre la fotosíntesis en las plantas verdes.\n")
        return {"status": 200, "text": json.dumps({"query": {"pages": [] if "generator=images" in u else [{"title": "Fotosíntesis", "fullurl": "https://es.wikipedia.org/wiki/F", "extract": ex}]}})}
    h = {k: v.replace("{{pc}}", s.get("pc", {}).get("v", "")) for k, v in (d.get("headers") or {}).items()}
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=h, data=(d.get("body") or "").encode() or None, method=d.get("method", "GET")), timeout=30) as r:
            return {"status": r.status, "text": r.read().decode()}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "text": ""}
    except OSError:
        return {"error": "No contesta en la wifi."}


def sobre(j, sec):
    """Lo que hace Red.java: el sobre cifrado, escrito aparte para comprobar que los dos lados se entienden."""
    import base64
    import hashlib
    import time
    import uuid
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    d, s = json.loads(j), json.loads(sec)["pc"]
    k = AESGCM(hashlib.sha256(("jarvis-sobre-v1:" + s["v"]).encode()).digest())
    iv = os.urandom(12)
    carta = json.dumps({"ruta": d["ruta"], "cuerpo": d["cuerpo"], "id": str(uuid.uuid4()), "t": time.time()}).encode()
    r = http(json.dumps({"url": d["base"] + "/api/sobre", "method": "POST", "headers": {"Content-Type": "application/json"},
                         "body": json.dumps({"iv": base64.b64encode(iv).decode(), "ct": base64.b64encode(k.encrypt(iv, carta, b"jarvis")).decode()})}), "{}")
    if r.get("status") == 200:
        v = json.loads(r["text"])
        r["text"] = k.decrypt(base64.b64decode(v["iv"]), base64.b64decode(v["ct"]), b"jarvis").decode()
    return r


def correr(url_pc, token, carpeta, qr="", respuesta="144", al_sincronizar=None):
    from playwright.sync_api import sync_playwright
    os.makedirs(carpeta, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 393, "height": 800}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.expose_function("pyhttp", http)
        pg.expose_function("pypc", sobre)
        pg.add_init_script(FALSO)

        def sirve(r):
            f = os.path.join(ASSETS, r.request.url.split("jarvis.local/")[1])
            r.fulfill(path=f) if os.path.exists(f) else r.fulfill(status=404)
        pg.route("https://jarvis.local/**", sirve)
        pg.goto("https://jarvis.local/index.html")
        pg.wait_for_selector("body[data-listo]")
        foto = lambda n: pg.screenshot(path=os.path.join(carpeta, n + ".png"))     # noqa: E731

        def di(t, espera):
            pg.fill("#texto", t)
            pg.press("#texto", "Enter")
            pg.wait_for_function("(x) => [...document.querySelectorAll('.m.jv:not(.pensando)')].pop().textContent.includes(x) && !document.querySelector('.pensando')", arg=espera, timeout=20000)
        ir = lambda v: pg.click(f"#nav [data-v={v}]")      # noqa: E731
        foto("1-inicio")
        di("¿Por qué el cielo es azul?", "Pega tu clave en Ajustes")
        ir("ajustes")
        pg.select_option("#ia", "groq")
        pg.fill("#clave", "clave-de-prueba")
        pg.click("text=Guardar y probar")
        pg.wait_for_selector("text=Funciona, con llama-9-versatile")
        foto("2-ajustes")
        pg.wait_for_timeout(600)                          # se guarda por ráfagas
        assert "clave-de-prueba" not in pg.evaluate("JSON.parse(sessionStorage.s).datos")
        ir("aula")
        pg.click("text=Crear curso")
        pg.fill("dialog input", "7A")
        pg.fill("dialog textarea", "1. Juan Pérez\n2. Ana Ruiz\n3. Luis Gil")
        pg.click("dialog >> text=Guardar")
        pg.click("#v-aula button:has-text('Ana Ruiz')")
        ir("hablar")
        di("Recuérdame calificar los talleres de 7A para el viernes", "Anotado: Calificar los talleres de 7A")
        di("Ponle 4,5 a Juan en el quiz", "Juan Pérez, 4,5 en quiz")
        di("¿Por qué el cielo es azul?", "dispersión")
        di("mañana me toca madrugar", "Alarma puesta para")
        foto("3-conversacion")
        ir("aula")
        foto("4-aula")
        ir("hoy")
        pg.wait_for_selector("#v-hoy >> text=Calificar los talleres")
        foto("5-hoy")
        ir("pc")
        foto("6-pc")
        if qr:                                            # leer el QR de verdad
            pg.evaluate("(q) => { window.fotoFalsa = q }", qr)
            pg.click("text=Escanear el QR")
        else:
            pg.fill("#pc-url", f"{url_pc}/?k={token}")
            pg.click("#v-pc >> text='Conectar'")
        pg.wait_for_selector("text=Conectado a tu PC", timeout=15000)
        pg.wait_for_selector("text=Iguales desde las", timeout=15000)
        pg.wait_for_timeout(300)
        foto("7-pc-conectado")
        if al_sincronizar:
            al_sincronizar(pg)
        ir("hablar")
        pg.wait_for_timeout(1100)
        di("¿cuánto es 12 por 12 en el PC?", respuesta)
        foto("8-desde-el-pc")
        di("explícame con imágenes la fotosíntesis", "Te explico: Fotosíntesis")
        pg.wait_for_selector("dialog[open]")
        pg.click("dialog >> text='Escuchar'")
        pg.wait_for_selector(".ex.on")
        foto("9-explica")
        pg.wait_for_selector("dialog >> text='Escuchar'")
        pg.click("dialog >> text='Cerrar'")
        di2 = lambda t: (pg.fill("#texto", t), pg.press("#texto", "Enter"))      # noqa: E731
        di2("graba la clase")
        pg.wait_for_selector("dialog >> text=Avísales a los presentes")
        foto("10-grabar")
        pg.click("dialog >> text='Ya les avisé, grabar'")
        pg.wait_for_selector("#rec:visible")
        pg.wait_for_timeout(1200)
        foto("11-grabando")
        pg.click("#v-hoy >> text='Terminar'")
        assert "null" not in pg.inner_text("dialog")
        pg.click("dialog >> text='Sacar el acta'")
        pg.wait_for_selector("#v-hoy >> text=Acta lista", timeout=40000)
        assert not pg.is_visible("#rec") and pg.evaluate("Object.keys(JSON.parse(sessionStorage.s).ar).length") == 0      # con el acta, el audio se borra
        pg.click("#v-hoy >> text='Ver'")
        pg.wait_for_selector("dialog >> text=Se acordó la salida")
        foto("12-acta")
        pg.click("dialog >> text='Cerrar'")
        pg.evaluate("Jv.evento('lanzado', { texto: 'Profe, no entiendo por qué mi hijo perdió matemáticas. Eso no es justo.' })")      # compartido desde WhatsApp
        pg.wait_for_selector("#ayresp:visible")
        foto("13-compartido")
        pg.click("#ayresp")
        pg.wait_for_selector("dialog >> text=Saber por qué perdió")
        foto("14-respuestas")
        assert "null" not in pg.inner_text("dialog")
        pg.click("dialog >> text='Copiar' >> nth=1")
        pg.wait_for_selector("dialog >> text='Copiada'")
        assert ["copiar", {"texto": "Buenas tardes, revisemos juntos las notas el [día]."}] in pg.evaluate("window.hechos") and not pg.is_visible("#ayresp")
        pg.click("dialog >> text='Cerrar'")
        pg.wait_for_timeout(600)
        pg.reload()                                       # lo guardado vuelve
        pg.wait_for_selector("body[data-listo]")
        assert pg.evaluate("Jv._prueba.d().cursos['7A'].notas.quiz['Juan Pérez']") == 4.5
        assert not errs, errs
        b.close()
