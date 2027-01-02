"""La 2.5 contra el Jarvis del PC de verdad: calificar con la cámara, la copia, el teclado, un encargo y el widget (con un Android de mentira).

python android/pruebas/pantallas5.py CARPETA_DE_JARVIS CARPETA_DE_CAPTURAS"""
import base64
import gzip
import io
import json
import os
import sys
import tempfile
import threading
import time

sys.path[:0] = [sys.argv[1], os.path.dirname(os.path.abspath(__file__))]
import pantallas as P                                          # noqa: E402

SALIDA, COD = sys.argv[2], "codigo-de-prueba"
MAS = """
window.MANOS = []; window.PAN = []; const viejo = window.Android.pide;
window.Android.pide = (i, a, j) => { const x = JSON.parse(j), si = (v) => { window.hechos.push([a, x]); setTimeout(() => Jv.vuelve(i, { v }), 5); }, no = (e) => setTimeout(() => Jv.vuelve(i, { error: e }), 5);
  if (a === "ojos" || a === "ventana" || a === "tecladoDa" || a === "burbujaDatos") return si(true); if (a === "chats") { window.CH = x.json; return si(true); } if (a === "chatsLee") return si(window.CH || null);
  if (a === "copiaSube" || a === "copiaBaja") { window.pycopia(a, JSON.stringify(x)).then((r) => { const q = JSON.parse(r); q.error ? no(q.error) : si(q.v); }); return; }
  if (a === "apps") return si([{ nombre: "Spotify", paquete: "com.spotify.music" }]); if (a === "abrirApp") return si(true); if (a === "archivo") { window.PDF = x.b64; return si({ donde: "Descargas › Jarvis", abierto: false }); }
  if (a === "manos") { window.MANOS.push(x); if (x.haz === "listas") return si(true); if (x.haz === "mira") return si({ paquete: "com.spotify.music", app: "Spotify", l: [{ n: 0, t: "Buscar", escribe: true }, { n: 1, t: "Seguir" }] }); if (x.haz === "toca" && !x.si) return si({ pide: "«Seguir»" }); return si({ ok: true }); }
  viejo(i, a, j); };
"""


def copia(acc, j):
    x = json.loads(j)
    ir = lambda c: json.loads(P.sobre(json.dumps({"base": x["base"], "ruta": "/api/copia", "cuerpo": c}), json.dumps({"pc": {"v": COD}}))["text"])      # noqa: E731
    if acc == "copiaSube":
        b = gzip.compress(x["json"].encode())
        r = ir({"accion": "guarda", "equipo": x["equipo"], "modelo": "Moto G54", "total": len(b), "desde": 0, "datos": base64.b64encode(b).decode()})
        return json.dumps({"v": r} if r["ok"] else {"error": r["motivo"]})
    r = ir({"accion": "baja", "id": x["id"], "desde": 0})
    return json.dumps({"v": gzip.decompress(base64.b64decode(r["datos"])).decode()} if r["ok"] else {"error": r["motivo"]})


def main():
    antes = sys.stdout, sys.stderr
    import jarvis as jv
    sys.stdout, sys.stderr = antes
    import aula
    import examenes
    import omr
    import seguimiento
    from playwright.sync_api import sync_playwright
    from werkzeug.serving import make_server
    tmp = tempfile.mkdtemp()
    jv.CONFIG_DIR = tmp
    for m, n in ((aula, "a"), (seguimiento, "s"), (examenes, "e")):
        m._path = os.path.join(tmp, n + ".json")
    aula.data.update(cursos={"7A": ["Ana Ruiz", "Juan Pérez", "Luis Gil"]}, activo="7A", asistencia={}, pendientes={})
    jv.sc126["path"] = os.path.join(tmp, "sync.json")
    jv.settings.update(mobile_token=COD)
    ex = examenes.new("Quiz del PC", "7A", [0, 1, 2, 3] * 5, 4, [], {"1": "Ana Ruiz", "2": "Juan Pérez", "3": "Luis Gil"})
    s = make_server("127.0.0.1", 8798, jv.mobile_app, threaded=True)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    os.makedirs(SALIDA, exist_ok=True)

    def img(est, fill):
        b = io.BytesIO()
        omr.draw_sheet(ex["code"], est, 20, 4, ex["titulo"], "7A", "", "", fill=fill).save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    bien = {q: q % 4 for q in range(20)}
    flojo = {**bien, **{q: (q + 1) % 4 for q in range(12)}}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg, errs = b.new_page(viewport={"width": 393, "height": 820}, device_scale_factor=2), []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.expose_function("pyhttp", P.http)
        pg.expose_function("pypc", P.sobre)
        pg.expose_function("pycopia", copia)
        datos = {"ajustes": {"ia": "groq", "modelo": {"groq": "m"}, "nombre": "Zaid", "avisoVivo": True}, "notas": [{"id": "n1", "texto": "Calificar 7A", "fecha": "", "hora": ""}], "chat": []}
        pg.add_init_script("if (!sessionStorage.s) sessionStorage.setItem('s', " + json.dumps(json.dumps({"datos": json.dumps(datos), "sec": {"clave_groq": {"v": "x", "h": "api.groq.com"}}})) + ");" + P.FALSO + MAS)

        def sirve(r):
            f = os.path.join(P.ASSETS, r.request.url.split("jarvis.local/")[1])
            r.fulfill(path=f) if os.path.exists(f) else r.fulfill(status=404)
        pg.route("https://jarvis.local/**", sirve)
        pg.goto("https://jarvis.local/index.html")
        pg.wait_for_selector("body[data-listo]")
        js, foto, D = pg.evaluate, lambda n: pg.screenshot(path=os.path.join(SALIDA, n + ".png")), "Jv._prueba.d()"
        hasta = lambda e, t=20000: pg.wait_for_function("() => " + e, timeout=t)      # noqa: E731

        # conectar: llegan los cursos y la evaluación del PC
        pg.click("#nav [data-v=pc]")
        pg.fill("#pc-url", f"http://127.0.0.1:8798/?k={COD}")
        pg.click("#v-pc >> text='Conectar'")
        hasta(D + ".cursos['7A'] && Object.keys(" + D + ".examenes).length === 1")
        js("Jv.calif.ventana()")
        hasta("window.hechos.some((h) => h[0] === 'ventana' && h[1].pend.length === 1)")
        pg.click("#nav [data-v=aula]")
        pg.wait_for_selector("text=Quiz del PC")
        pg.locator("text=Evaluaciones").scroll_into_view_if_needed()
        foto("e1-aula")

        # la cámara: una hoja, otra, y una sin nombre
        js("""() => { const c = document.createElement("canvas"); c.width = 1440; c.height = 1920; const x = c.getContext("2d"); window.HOJA = null; setInterval(() => { x.fillStyle = "#6d5a48"; x.fillRect(0, 0, 1440, 1920); if (window.HOJA) { x.save(); x.translate(720, 960); x.rotate(.06); x.drawImage(window.HOJA, -560, -792, 1120, 1584); x.restore(); } }, 60);
            window.pon = (s) => new Promise((ok) => { if (!s) { window.HOJA = null; return ok(); } const i = new Image(); i.onload = () => { window.HOJA = i; ok(); }; i.src = s; }); Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: async () => c.captureStream(15) }, configurable: true }); }""")
        pg.click("text=Calificar con la cámara")
        pg.wait_for_selector("text=Que se vean los cuatro cuadros negros", timeout=15000)
        js("(s) => window.pon(s)", img(1, bien))
        pg.wait_for_selector(".res >> text=Ana Ruiz", timeout=15000)
        assert "5,0" in pg.inner_text(".res")
        js("(s) => window.pon(s)", img(2, flojo))
        pg.wait_for_selector(".res >> text=Juan Pérez", timeout=15000)
        foto("e2-camara")
        assert "2,6" in pg.inner_text(".res") and "Falló: 1, 2" in pg.inner_text(".res")
        js("(s) => window.pon(s)", img(0, bien))
        pg.wait_for_selector("text=Esta hoja no trae nombre", timeout=15000)
        pg.select_option(".res select", "Luis Gil")
        foto("e3-sin-nombre")
        pg.click(".res >> text='Guardar'")
        pg.wait_for_selector(".res >> text=Luis Gil")
        assert js(D + ".cursos['7A'].notas['Quiz del PC']") == {"Ana Ruiz": 5, "Juan Pérez": 2.6, "Luis Gil": 5}
        pg.click("dialog >> text='Cerrar'")
        pg.wait_for_selector("dialog >> text=Promedio 4,2")
        foto("e4-resultados")
        t = time.time()
        while time.time() - t < 15 and len(ex["resultados"]) < 3:
            pg.wait_for_timeout(300)
        assert {r["nombre"]: r["nota"] for r in ex["resultados"].values()} == {"Ana Ruiz": 5.0, "Juan Pérez": 2.6, "Luis Gil": 5.0}, ex["resultados"]

        # corregir una respuesta a mano
        pg.click("dialog .f:has-text('Juan Pérez') button")
        pg.wait_for_selector(".malla")
        pg.click("[aria-label='Pregunta 1, A']")
        foto("e5-corregir")
        pg.click("dialog >> text='Guardar'")
        hasta(D + ".cursos['7A'].notas['Quiz del PC']['Juan Pérez'] === 2.8")
        pg.click("dialog >> text='Cerrar'")

        # una evaluación hecha en el celular
        pg.click("text=Nueva evaluación")
        pg.fill("dialog input", "Examen de ciencias")
        pg.fill("dialog textarea", "A C B F")
        pg.click("text=Crear y hacer las hojas")
        pg.wait_for_selector("text=Escribe las respuestas correctas")
        pg.fill("dialog textarea", "1a 2c 3b 4d")
        foto("e6-nueva")
        pg.click("text=Crear y hacer las hojas")
        pg.wait_for_selector("text=Las hojas quedaron en Descargas")
        assert base64.b64decode(js("window.PDF"))[:5] == b"%PDF-"
        t = time.time()
        while time.time() - t < 15 and len(examenes.data["examenes"]) < 2:
            pg.wait_for_timeout(300)
        assert any(e["titulo"] == "Examen de ciencias" and e["clave"] == [0, 2, 1, 3] for e in examenes.data["examenes"].values())
        pg.click("dialog >> text='Cerrar'")

        # el teclado: el nombre del estudiante no sale hacia la IA
        js("window.pide0 = Jv.app.ia; Jv.app.ia = async (m) => { window.VIO = m[0].texto; return 'Buenos días. [E1] no asistió hoy.'; }; Jv.evento('teclado', JSON.stringify({ id: 'k1', que: 'corregir', texto: 'buenos dias Ana Ruiz no asistio hoy' }))")
        hasta("window.hechos.some((h) => h[0] === 'tecladoDa')")
        assert "Ana Ruiz" not in js("window.VIO") and js("window.hechos.filter((h) => h[0] === 'tecladoDa')[0][1].texto") == "Buenos días. Ana Ruiz no asistió hoy."

        # un encargo en otra aplicación
        js("window.PASOS = ['{\"haz\":\"toca\",\"n\":1}', '{\"haz\":\"fin\",\"digo\":\"Ya sigues el pódcast.\"}']; Jv.app.ia = async () => window.PASOS.shift(); Jv._prueba.pedir('usa Spotify para seguir el pódcast de historia')")
        pg.wait_for_selector("text=Voy a usar Spotify para: seguir el pódcast de historia")
        foto("e7-encargo")
        pg.click("#sug >> text='Sí'")
        hasta("window.MANOS.some((m) => m.siNo)", 15000)
        js("Jv.evento('manos', 'si')")
        pg.wait_for_selector("text=Ya sigues el pódcast.", timeout=15000)
        assert js("window.MANOS.filter((m) => m.haz === 'toca').map((m) => !!m.si)") == [False, True] and js("window.MANOS[window.MANOS.length - 1].haz") == "termina"

        # la copia: se guarda sola, se daña todo y se recupera
        pg.click("#nav [data-v=pc]")
        pg.click("text=Guardar copia ahora")
        pg.wait_for_selector("text=Última copia", timeout=15000)
        pg.locator("text=Copia de este celular").scroll_into_view_if_needed()
        foto("e8-copia")
        js(D + ".examenes = {}; " + D + ".ajustes.nombre = 'Otro'")
        pg.click("#v-pc >> text='Recuperar'")
        pg.wait_for_selector("text=Copias en el PC")
        foto("e9-recuperar")
        pg.click("dialog .f >> text='Recuperar' >> nth=0")
        pg.click("dialog >> text='Reemplazar'")
        pg.wait_for_selector("text=Recuperé la copia", timeout=15000)
        assert js(D + ".ajustes.nombre") == "Zaid" and js("Object.keys(" + D + ".examenes).length") == 2 and js(D + ".pc.base").startswith("http://127.0.0.1")
        pg.click("dialog >> text='Cerrar'")
        pg.click("#nav [data-v=ajustes]")
        pg.wait_for_timeout(500)
        assert not [e for e in errs if "404" not in e], errs
        b.close()
    print("pantallas 2.5: bien")
    os._exit(0)


main()
