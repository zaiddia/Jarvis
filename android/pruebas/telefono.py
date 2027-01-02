"""Prueba la app en un Android de verdad (o emulado) por adb: instala, da órdenes y mira que el teléfono las haya hecho.

python android/pruebas/telefono.py CARPETA   (con app-debug.apk y Jarvis-Android.apk dentro)
"""
import asyncio
import base64
import hashlib
import http.server
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

import websockets
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SALE = sys.argv[1]
PKG = "co.zaiddia.jarvis"
pedidos, crudos, sync = [], [], []
audio = {"b": b"", "estado": "nueva"}
CAJA = AESGCM(hashlib.sha256(b"jarvis-sobre-v1:codigo123456").digest())


def adb(*a, check=True):
    r = subprocess.run(["adb", *a], capture_output=True, text=True, errors="replace", timeout=180)
    if check and r.returncode:
        raise RuntimeError(f"adb {a}: {r.stdout} {r.stderr}")
    return r.stdout


def captura(n):
    with open(f"{SALE}/{n}.png", "wb") as f:
        f.write(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True, timeout=60).stdout)


class Pc(http.server.BaseHTTPRequestHandler):
    """Un PC de mentira con el mismo contrato que /api/estado y /api/orden."""
    def _r(self, d, st=200):
        b = json.dumps(d).encode()
        self.send_response(st)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"]))
        crudos.append(str(self.headers).encode() + b)
        try:
            s = json.loads(b)
            d = json.loads(CAJA.decrypt(base64.b64decode(s["iv"]), base64.b64decode(s["ct"]), b"jarvis"))
        except Exception:
            return self._r({}, 403)
        reloj = time.time() + 7200                      # el reloj del PC va dos horas adelantado: la app debe ajustarse
        if self.path != "/api/sobre" or abs(reloj - d["t"]) > 300:
            return self._r({"hora": reloj}, 409)
        if d["ruta"] == "/api/sync":
            sync.append(d["cuerpo"])
            x = d["cuerpo"]["datos"]
            x["cursos"]["8B"] = {"est": ["Mara Lía"], "asis": {}, "notas": {"Taller": {"Mara Lía": 3.8}}}
            r = {"ok": True, "ver": f"v{len(sync)}", "datos": x, "ids": {}, "choques": [], "cuenta": {"cursos": 1, "notas": 1, "pendientes": 0}}
        elif d["ruta"] == "/api/grabacion":
            c = d["cuerpo"]
            if c.get("accion") == "estado":
                r = {"ok": True, "estado": audio["estado"], "bytes": len(audio["b"]), "texto": "RESUMEN: todo bien", "archivo": "acta.docx"}
            else:
                assert c["desde"] == len(audio["b"])
                audio["b"] += base64.b64decode(c["datos"])
                audio["estado"] = "lista" if len(audio["b"]) == c["total"] else "llegando"
                r = {"ok": True, "estado": audio["estado"], "bytes": len(audio["b"])}
        elif d["ruta"] == "/api/orden":
            pedidos.append(d["cuerpo"])
            r = {"status": 200, "cuerpo": {"text": "Hecho en el PC."}}
        else:
            r = {"status": 200, "cuerpo": {"state": {}, "chat": [], "agenda": [], "version": "12.126", "approvals": []}}
        iv = b"123456789012"
        self._r({"iv": base64.b64encode(iv).decode(), "ct": base64.b64encode(CAJA.encrypt(iv, json.dumps(r).encode(), b"jarvis")).decode()})

    def do_GET(self):                                  # una respuesta que va llegando
        self.send_response(200)
        self.end_headers()
        for k in range(6):
            self.wfile.write(f'data: {{"k":{k}}}\n\n'.encode())
            self.wfile.flush()
            time.sleep(0.2)

    def log_message(self, *a):
        pass


class Pagina:
    async def abrir(self):
        for _ in range(60):
            pid = adb("shell", "pidof", PKG, check=False).strip()
            if pid:
                adb("forward", "tcp:9333", f"localabstract:webview_devtools_remote_{pid}")
                try:
                    j = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5))
                    url = next(x["webSocketDebuggerUrl"] for x in j if "jarvis.local" in x["url"])
                    self.ws, self.n = await websockets.connect(url, max_size=None), 0
                    await self.hasta("!!(document.body && document.body.dataset.listo)")
                    return self
                except (OSError, StopIteration, ValueError, RuntimeError, websockets.ConnectionClosed):
                    pass
            time.sleep(1)
        raise RuntimeError("la app no abrió: " + adb("logcat", "-d", "-t", "150", "*:E", check=False))

    async def js(self, e):
        self.n += 1
        await self.ws.send(json.dumps({"id": self.n, "method": "Runtime.evaluate", "params": {"expression": e, "awaitPromise": True, "returnByValue": True}}))
        while True:
            r = json.loads(await asyncio.wait_for(self.ws.recv(), 90))
            if r.get("id") == self.n:
                if "exceptionDetails" in r["result"]:
                    raise RuntimeError(f"{e}: {r['result']['exceptionDetails'].get('exception', {}).get('description')}")
                return r["result"]["result"].get("value")

    async def hasta(self, e, seg=40):
        t = time.time()
        while time.time() - t < seg:
            if await self.js(e):
                return
            await asyncio.sleep(0.4)
        captura("fallo")
        raise AssertionError(f"no pasó: {e} · chat: " + str(await self.js("document.querySelector('#chat').innerText")))

    async def pide(self, t):
        await self.js(f"Jv._prueba.pedir({json.dumps(t)})")
        return await self.js("[...document.querySelectorAll('.m')].pop().textContent.replace(/\\u00a0/g, ' ')")

    async def error(self, e):
        return await self.js(f"{e}.then(() => 'SIN ERROR', (x) => x.message)")


def volver():
    adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity")
    time.sleep(2)


async def copiloto(p, bien, n):
    """La 2.3: llamadas, lugares, la base de Colombia y el mapa en modo avión."""
    for q in ("ANSWER_PHONE_CALLS", "CAMERA", "ACCESS_BACKGROUND_LOCATION"):
        adb("shell", "pm", "grant", PKG, f"android.permission.{q}", check=False)
    volver()
    # una llamada de verdad (del emulador): se entera, la contesta y la cuelga
    await p.js("window.LL = []; window._ev = window._ev || Jv.evento; Jv.evento = (n, x) => { if (/^llamada/.test(n)) window.LL.push([n, x]); else window._ev(n, x); }")
    r = await p.js("Jv.nat('despierto', { llamadas: true }).then((x) => x.llamadas, (e) => e.message)")
    bien("avisar llamadas se enciende", r is True, r)
    estado = lambda: "RINGING" if "mCallState=1" in (d := adb("shell", "dumpsys", "telephony.registry")) else "HABLANDO" if "mCallState=2" in d else "LIBRE"      # noqa: E731
    adb("emu", "gsm", "call", "3001112233", check=False)
    for _ in range(20):
        await asyncio.sleep(1)
        if await p.js("window.LL.length"):
            break
    r = await p.js("JSON.stringify(window.LL)")
    extras = [x.strip()[:160] for x in n().splitlines() if "android.title" in x or "android.text=" in x or "callPerson" in x or "category=call" in x]
    bien("se entera de la llamada y de quién es", "llamada" in r and ("300" in r or "desconocido" in r), (r, extras[-8:]))
    r = await p.js("Jv.nat('llamada', { haz: 'contesta' }).then(() => 'ok', (e) => e.message)")
    await asyncio.sleep(3)
    bien("la contesta", estado() == "HABLANDO", (r, estado()))
    r = await p.js("Jv.nat('llamada', { haz: 'cuelga' }).then(() => 'ok', (e) => e.message)")
    await asyncio.sleep(3)
    bien("la cuelga", estado() == "LIBRE", (r, estado()))
    # quien está en los contactos sí sale con su nombre
    u = "content://com.android.contacts/"
    adb("shell", f"content insert --uri {u}raw_contacts --bind account_type:n: --bind account_name:n:", check=False)
    k = adb("shell", f"content query --uri {u}raw_contacts --projection _id", check=False).strip().split("_id=")[-1].strip()
    adb("shell", f"content insert --uri {u}data --bind raw_contact_id:i:{k} --bind mimetype:s:vnd.android.cursor.item/name --bind data1:s:Mariela", check=False)
    adb("shell", f"content insert --uri {u}data --bind raw_contact_id:i:{k} --bind mimetype:s:vnd.android.cursor.item/phone_v2 --bind data1:s:3001112244 --bind data2:i:2", check=False)
    await p.js("window.LL = []")
    adb("emu", "gsm", "call", "3001112244", check=False)
    await asyncio.sleep(8)
    print("aviso: llama un contacto ·", await p.js("JSON.stringify(window.LL)"))
    r = await p.js("Jv.nat('llamada', { haz: 'rechaza' }).then(() => 'ok', (e) => e.message)")
    await asyncio.sleep(3)
    bien("la rechaza", estado() == "LIBRE", (r, estado()))
    adb("emu", "gsm", "cancel", "3001112244", check=False)
    await p.js("Jv.evento = window._ev; Jv.nat('despierto', { llamadas: false })")
    volver()
    # un recordatorio por lugar: llega de verdad al sitio
    adb("emu", "geo", "fix", "-76.5320", "3.4516", check=False)
    await p.js("Jv.nat('seguir', { on: true })")
    await asyncio.sleep(4)
    r = await p.pide("guarda este lugar como mi casa")
    bien("guarda un lugar", "Guardé tu casa" in r, r)
    r = await p.js("Jv.nat('lugar', { haz: 'poner', id: 'gprueba', texto: 'Entregar las notas', lugar: 'el colegio', lat: 3.4700, lon: -76.5320, radio: 150, sale: false, dentro: false }).then(() => 'ok', (e) => e.message)")
    bien("anota un recordatorio por lugar", r == "ok", r)
    llego = False
    for k in range(40):
        adb("emu", "geo", "fix", "-76.5320", f"{3.4700 + (k % 3) * 0.00005:.5f}", check=False)
        await asyncio.sleep(3)
        if "Entregar las notas" in n():
            llego = True
            break
    bien("avisa al llegar", llego, f"{k * 3} s")
    r = await p.js("Jv.nat('lugar', { haz: 'ver' }).then((l) => l.length)")
    bien("y no lo repite", r == 0 if llego else True, r)
    await p.js("Jv.nat('seguir', { on: false })")
    r = await p.js("Jv.nat('carro', {}).then((x) => JSON.stringify(x))")
    bien("mira el Bluetooth sin pedir permiso", "conectados" in r, r)
    # la cámara, para los ojos en vivo
    r = await p.js("""Jv.nat('ojos', { on: true }).then(() => navigator.mediaDevices.getUserMedia({ video: true })).then((s) => { const t = s.getVideoTracks()[0], x = t.getSettings(); t.stop(); return 'ok ' + x.width; }, (e) => e.name + ' ' + e.message)""")
    bien("abre la cámara dentro de la app", r.startswith("ok"), r)
    await p.js("Jv.nat('ojos', { on: false })")
    r = await p.js("navigator.mediaDevices.getUserMedia({ video: true }).then((s) => { s.getTracks().forEach((t) => t.stop()); return 'abrió'; }, (e) => e.name)")
    bien("y cerrada no la presta", r == "NotAllowedError", r)
    # la base de Colombia
    await p.js("Jv.nuevo.hacer({ hacer: 'mapa' })")
    await asyncio.sleep(4)
    r = await p.js("(() => { const W = document.querySelector('#mapa').contentWindow, fetch = W.fetch.bind(W); return Promise.all(['co_senales', 'co_carriles'].map((f) => fetch('js/mapa/' + f + '.json').then((x) => x.ok ? x.json() : null, () => null))).then(([a, b]) => { if (!a || !b) return null; const t = Date.now(); W.Jv.base.pon(a, b); const q = W.Jv.base.cerca([-76.532, 3.4516], 2500), c = {}; q.puntos.forEach((x) => { c[x.k] = (c[x.k] || 0) + 1; }); return { f: a.f, casillas: Object.keys(a.c).length, cali: c, carriles: q.vias.length, giros: q.vias.filter((v) => v.giros).length, ms: Date.now() - t }; }); })()")
    await p.js("Jv.mapaCierra()")
    if r is None:
        print("aviso: este APK salió sin la base de Colombia")
    else:
        bien("la base de Colombia conoce el centro de Cali", r["casillas"] > 300 and r["cali"].get("sem", 0) > 20 and r["carriles"] > 50, json.dumps(r))
    # un pedazo de Cali descargado, y el mapa en modo avión
    try:
        r = await p.js("(async () => { const b = Jv.red.zona([-76.532, 3.4516], null, .011), c = { n: 'Centro', b, ok: [], t: 0 }; await Jv.copiloto.baja2(c); return [c.t > 0, c.ok.length, Math.round(await Jv.nat('mapaOcupa') / 1024)]; })()")
    except (RuntimeError, asyncio.TimeoutError) as e:
        r = [False, str(e)[:120]]
    if not r[0]:
        print("aviso: no se pudo descargar el pedazo de Cali:", r, await p.js("document.querySelector('#chat').innerText.slice(-200)"))
        return
    bien("descarga un pedazo de Cali", r[2] > 200, f"{r} KB")
    adb("shell", "cmd", "connectivity", "airplane-mode", "enable", check=False)
    try:
        await asyncio.sleep(6)
        r = await p.js("navigator.onLine")
        print("aviso: con internet en modo avión ·", r)
        await p.js("Jv.nat('ubicacion').catch(() => 0)")
        r = await p.js("Jv.nuevo.hacer({ hacer: 'mapa', punto: { n: 'Prueba', dir: '', p: [-76.5260, 3.4570] }, modo: 'carro' })")
        await asyncio.sleep(12)
        r = await p.js("(() => { const m = Jv.nuevo.mapa, r = m._E.rutas[0]; return r ? [!!r.local, Math.round(r.m), r.man.map((x) => x.texto).slice(0, 4), m._mapa.queryRenderedFeatures().length] : ['sin ruta', document.querySelector('#mapa').contentDocument.querySelector('#hoja').innerText]; })()")
        captura("t14-modo-avion")
        bien("en modo avión traza la ruta y dibuja el mapa", r[0] is True and r[1] > 300 and r[3] > 20, r)
    finally:
        adb("shell", "cmd", "connectivity", "airplane-mode", "disable", check=False)
        await p.js("Jv.mapaCierra()")
        await asyncio.sleep(6)


async def nuevas(p, bien):
    """Los poderes de la 2.0 y la 2.1, en un Android de verdad."""
    volver()
    n = lambda: adb("shell", "dumpsys", "notification", "--noredact")      # noqa: E731
    for q in ("SYSTEM_ALERT_WINDOW", "WRITE_SETTINGS", "PROJECT_MEDIA", "USE_FULL_SCREEN_INTENT"):
        adb("shell", "appops", "set", PKG, q, "allow", check=False)
    adb("shell", "cmd", "notification", "allow_listener", f"{PKG}/{PKG}.Lector")
    for q in ("ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "WRITE_CALENDAR"):
        adb("shell", "pm", "grant", PKG, f"android.permission.{q}")
    await asyncio.sleep(2)
    r = await p.js("Jv.nat('poderes')")
    bien("ve los permisos que tiene", r["encima"] and r["brillo"] and r["notis"], r)
    adb("shell", "cmd", "notification", "post", "-S", "bigtext", "-t", "Rosa", "prueba1", "'Tu código es 482913 y la reunión es a las 3'")
    adb("shell", "cmd", "notification", "post", "-S", "bigtext", "-t", "Rosa", "prueba2", "'Profe, la reunión es a las 3'")
    await asyncio.sleep(3)
    r = await p.js("Jv.nat('notis')")
    bien("lee las notificaciones y tapa los códigos", any("Profe, la reunión" in x["texto"] for x in r) and not any("482913" in x["texto"] for x in r), r)
    await p.js("Jv.nat('brillo', {a: 40})")
    bien("cambia el brillo", 95 < int(adb("shell", "settings", "get", "system", "screen_brightness").strip()) < 110)
    r = await p.js("Jv.nat('archivo', {nombre: 'prueba.pdf', tipo: 'application/pdf', b64: Jv.docs.b64(Jv.docs.hacer('pdf', {titulo: 'Hola', secciones: [{titulo: 'Uno', parrafos: ['Texto']}]}))})")
    bien("guarda documentos", "prueba.pdf" in adb("shell", "ls", "/sdcard/Download/Jarvis"), r)
    r = await p.js("Jv.nat('evento', {haz: 'crear', titulo: 'x', a: Date.now() + 1e7, b: Date.now() + 2e7}).then((x) => 'creada', (e) => e.message)")
    bien("calendario", r == "creada" or "No encontré un calendario" in r, r)
    # rapidez: la respuesta llega a pedazos, las conexiones se reutilizan y las órdenes sencillas salen al instante
    r = await p.js("(async () => { const t0 = performance.now(), l = [], v = Jv.trozo; Jv.trozo = (q, t) => { l.push(Math.round(performance.now() - t0)); v(q, t); }; const x = await Jv.nat('flujo', {flujo: 'z', url: 'http://10.0.2.2:5055/pedazos'}); Jv.trozo = v; return [x.status, l]; })()")
    bien("la IA se lee mientras escribe", r[0] == 200 and len(r[1]) >= 4 and r[1][-1] - r[1][0] > 700, r)
    r = await p.js("(async () => { const o = []; for (let i = 0; i < 4; i++) { const t = performance.now(); await Jv.nat('http', {url: 'https://generativelanguage.googleapis.com/v1beta/models?k=' + i}); o.push(Math.round(performance.now() - t)); } return o; })()")
    print("aviso: milisegundos por petición, la primera y las que siguen ·", r)
    r = await p.js("(async () => { const t = performance.now(); await Jv._prueba.pedir('¿qué hora es?'); return Math.round(performance.now() - t); })()")
    bien("una orden sencilla es inmediata", r < 400, f"{r} ms")
    await p.js("(async () => { await Jv.nat('hablarTrozo', {texto: 'Hola profe. ', nuevo: true}); await Jv.nat('hablarTrozo', {texto: 'Esto es una prueba.'}); await Jv.nat('hablarTrozo', {texto: '', fin: true}); })()")
    await asyncio.sleep(4)
    await p.js("Jv.nat('secreto', {nombre: 'clave_gemini', valor: 'falsa-uno falsa-dos', host: 'generativelanguage.googleapis.com'})")
    r = await p.js("Jv.nat('http', {url: 'https://generativelanguage.googleapis.com/v1beta/models', headers: {'x-goog-api-key': '{{clave_gemini}}'}}).then(async (x) => [x.status, await Jv.nat('llaves', {})])")
    bien("prueba con las otras claves de Gemini", r[0] in (400, 403) and len(r[1]) == 2 and all(k["descansa"] for k in r[1]), r)
    r = await p.error("Jv.nat('llaves', {haz: 'agregar', valor: 'clave-inventada'})")
    bien("no guarda una clave que Google rechaza", "no aceptó" in r, r)
    # conversación en vivo y correo: llegan a Google de verdad y entienden el rechazo de una clave falsa
    await p.js("Jv.nat('secreto', {nombre: 'clave_gemini', valor: 'clave-falsa', host: 'generativelanguage.googleapis.com'})")
    await p.js("(() => { const e = Jv.evento; window.viv = []; Jv.evento = (n, x) => { if (n === 'vivo') window.viv.push(x); return e(n, x); }; return Jv.nat('vivo', {haz: 'empieza', modelos: ['gemini-3.8-live', 'gemini-4-live'], voz: 'Charon', sistema: 'hola', funciones: Jv.cerebro.paraGemini({voz: 1})}); })()")
    await p.hasta("window.viv.some((x) => x.startsWith('fin|'))", 60)
    r = await p.js("window.viv.filter((x) => !x.startsWith('nivel'))")
    bien("conversación en vivo: llega a Google", any(k in r[-1].lower() for k in ("key", "clave")), r)
    await p.js("Jv.nat('secreto', {nombre: 'correo', valor: 'abcdefghijklmnop', host: 'imap.gmail.com/nadie@example.com'})")
    r = await p.error("Jv.nat('correo', {haz: 'ver', cuenta: 'nadie@example.com'})")
    bien("correo: llega a Gmail", "no aceptó la clave" in r, r)
    await p.js("Jv.nat('secreto', {nombre: 'correo', valor: '', host: ''}).then(() => Jv.nat('secreto', {nombre: 'clave_gemini', valor: '', host: ''}))")
    # el oído sin internet
    r = await p.js("Jv.nat('oidoBajar').then(() => 'bajó', (e) => e.message)")
    bien("baja el oído", r == "bajó", r)
    r = await p.js("Jv.nat('despierto', {oido: true, burbuja: true})")
    await asyncio.sleep(6)
    r = await p.js("Jv.nat('poderes')")
    log = adb("logcat", "-d", check=False)
    bien("espera la palabra Jarvis", r["oye"] and "FATAL EXCEPTION" not in log, r)
    bien("conoce la palabra «jarvis»", "missing in vocabulary: 'jarvis'" not in log)
    # la burbuja y su panel
    adb("shell", "input", "keyevent", "3")
    await asyncio.sleep(3)
    captura("t8-burbuja")
    import re
    def encima():                                      # los marcos de lo que Jarvis tiene puesto sobre las demás aplicaciones
        o = adb("shell", "dumpsys", "window", "windows")
        return [tuple(map(int, m)) for b in o.split("  Window #")[1:] if PKG in b and "APPLICATION_OVERLAY" in b for m in re.findall(r" frame=\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]", b)[:1]]
    m = encima()
    bien("la burbuja está encima", len(m) == 1, m)
    if m:
        cx, cy = (m[0][0] + m[0][2]) // 2, (m[0][1] + m[0][3]) // 2
        adb("shell", "input", "tap", str(cx), str(cy))                          # un toque: los atajos
        await asyncio.sleep(3)
        captura("t8b-atajos")
        x = encima()
        bien("un toque abre los atajos", any((a[2] - a[0]) > 3 * (m[0][2] - m[0][0]) for a in x), x)
        adb("shell", "input", "keyevent", "4")
        adb("shell", "input", "tap", "20", "300")
        await asyncio.sleep(2)
        r = await p.js("Jv.nat('tarjeta', {pregunta: '¿Por qué el cielo es azul?', texto: 'Por la dispersión de la luz.'})")
        await asyncio.sleep(2)
        captura("t8c-tarjeta")
        bien("contesta en una tarjeta", r is True and any((a[2] - a[0]) > 3 * (m[0][2] - m[0][0]) for a in encima()), (r, encima()))
        adb("shell", "input", "tap", "20", "300")
        await asyncio.sleep(2)
        m = encima()
        cx, cy = min(((a[2] - a[0], (a[0] + a[2]) // 2, (a[1] + a[3]) // 2) for a in m), default=(0, cx, cy))[1:]
        adb("shell", "input", "swipe", str(cx), str(cy), str(cx), str(cy), "1200")      # presionada: el panel
    await asyncio.sleep(4)
    r = await p.js("document.body.classList.contains('panel')")
    print("aviso: ventanas", encima(), [x for x in adb("logcat", "-d", "-t", "400", check=False).splitlines() if "jarvis" in x.lower() and (" E " in x or " W " in x)][-12:])
    captura("t9-panel")
    bien("la burbuja presionada abre el panel", r is True, r)
    await p.js("Jv.nat('dejaDeEscuchar').then(() => Jv.nat('cierraPanel'))")
    r = await p.js("Jv.nat('pantalla').then((x) => x ? x.length : 0, (e) => e.message)")
    bien("mira la pantalla", isinstance(r, int) and r > 5000, r)
    volver()
    await p.js("Jv.nat('despierto', {oido: false, burbuja: false})")
    # 2.5: el asistente del teléfono, encima de otra aplicación y con la imagen de la pantalla sin pedir permiso
    print("aviso: asistente", adb("shell", "cmd", "role", "add-role-holder", "android.app.role.ASSISTANT", PKG, "0", check=False).strip(), adb("shell", "settings", "get", "secure", "voice_interaction_service", check=False).strip())
    await asyncio.sleep(3)
    adb("shell", "input", "keyevent", "3")
    await asyncio.sleep(2)
    adb("shell", "input", "keyevent", "219")
    await asyncio.sleep(5)
    captura("t9b-asistente")
    r = await p.js("document.body.classList.contains('panel')")
    bien("el asistente sale encima de la otra aplicación", r is True and "MainActivity" not in adb("shell", "dumpsys activity activities | grep -i topResumed", check=False), r)
    r = await p.js("Jv.nat('dejaDeEscuchar').then(() => Jv.nat('pantalla')).then((x) => x ? x.length : 0, (e) => e.message)")
    bien("y sabe qué había en la pantalla", isinstance(r, int) and r > 5000, r)
    adb("shell", "input", "keyevent", "4")
    await asyncio.sleep(2)
    bien("el panel del asistente se cierra", await p.js("!document.body.classList.contains('panel')"))
    # 2.5: manejar otra aplicación, con sus límites
    adb("shell", "settings", "put", "secure", "enabled_accessibility_services", f"{PKG}/{PKG}.Manos")
    adb("shell", "settings", "put", "secure", "accessibility_enabled", "1")
    await asyncio.sleep(3)
    bien("las manos se encienden", await p.js("Jv.nat('manos', {haz: 'listas'})"))
    bien("no maneja los ajustes", "Por seguridad" in await p.error("Jv.nat('manos', {haz: 'empieza', paquete: 'com.android.settings'})"))
    bien("sin encargo no mira nada", "se paró" in await p.error("Jv.nat('manos', {haz: 'mira'})"))
    app = await p.js("Jv.nat('apps').then((l) => l.find((a) => /deskclock|clock|contacts|calendar|messaging/.test(a.paquete)))")
    await p.js("Jv.nat('manos', {haz: 'empieza', paquete: %s}).then(() => Jv.nat('abrirApp', {paquete: %s}))" % (json.dumps(app["paquete"]), json.dumps(app["paquete"])))
    await asyncio.sleep(6)
    r = await p.js("Jv.nat('manos', {haz: 'mira'})")
    captura("t9c-manos")
    bien("ve los botones de otra aplicación", len([x for x in r.get("l", []) if "n" in x]) > 0 or r.get("otra"), (app, str(r)[:400]))
    adb("shell", "input", "keyevent", "3")
    await asyncio.sleep(2)
    bien("si cambia la aplicación, no sigue", "Cambió la aplicación" in await p.error("Jv.nat('manos', {haz: 'desliza', a: 'abajo'})"))
    await p.js("Jv.nat('manos', {haz: 'termina'})")
    adb("shell", "settings", "put", "secure", "enabled_accessibility_services", "''")
    volver()
    await asyncio.sleep(2)
    # 2.5: el teclado escribe
    adb("shell", "ime", "enable", f"{PKG}/.Teclado")
    adb("shell", "ime", "set", f"{PKG}/.Teclado")
    await p.js("Jv.app.irA('hablar')")
    await asyncio.sleep(2)
    c = await p.js("(() => { const r = document.querySelector('#texto').getBoundingClientRect(); return [r.x + 40, r.y + r.height / 2, devicePixelRatio, innerHeight]; })()")
    al = [int(x) for x in re.findall(r"(\d+)x(\d+)", adb("shell", "wm", "size"))[-1]]
    barra_alta = re.search(r"statusBars.*?frame=\[0,0\]\[\d+,(\d+)\]", adb("shell", "dumpsys", "window", check=False))
    y0 = int(barra_alta[1]) if barra_alta else 0
    adb("shell", "input", "tap", str(round(c[0] * c[2])), str(round(c[1] * c[2]) + y0))
    await asyncio.sleep(4)
    captura("t9d-teclado")
    o = adb("shell", "dumpsys", "window", "windows")
    b = next((x for x in o.split("  Window #")[1:] if "InputMethod" in x.splitlines()[0]), "")
    k = re.search(r"touchable region=SkRegion\(\((\d+),(\d+),(\d+),(\d+)\)", b) or re.search(r"mGivenContentInsets=\[0,(\d+)\]", b)
    print("aviso: teclado", k[0] if k else b[:600])
    d = c[2]
    arriba = int(k[2]) if k and k.re.groups == 4 else int(k[1]) if k else al[1] // 2
    for fx in (.05, .25, .45):
        adb("shell", "input", "tap", str(round(al[0] * fx)), str(round(arriba + 81 * d)))
        await asyncio.sleep(1)
        print("aviso: tecla", fx, await p.js("document.querySelector('#texto').value"))
    for _ in range(10):
        r = await p.js("document.querySelector('#texto').value")
        if len(r) > 2:
            break
        await asyncio.sleep(.5)
    captura("t9e-teclado")
    bien("el teclado escribe", r.lower() == "qet", r)
    await p.js("(() => { const t = document.querySelector('#texto'); t.value = ''; t.dispatchEvent(new Event('input')); t.blur(); })()")
    adb("shell", "ime", "reset")
    # 2.5: el widget
    await p.js("Jv.nat('ventana', {horario: [{dia: new Date().getDay(), ini: '00:00', fin: '23:59', curso: '7A', materia: 'Matemáticas'}], pend: [{t: 'Calificar 7A', f: ''}]})")
    r = await p.js("Jv.nat('ventanaPon').then(() => 'ok', (e) => e.message)")
    await asyncio.sleep(4)
    captura("t9f-widget")
    adb("shell", "uiautomator", "dump", "/sdcard/v.xml", check=False)
    x = re.search(r'text="(?:Add to home screen|Add automatically|Add|Agregar[^"]*)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', adb("shell", "cat", "/sdcard/v.xml", check=False))
    if x:
        x = [int(v) for v in x.groups()]
        adb("shell", "input", "tap", str((x[0] + x[2]) // 2), str((x[1] + x[3]) // 2))
        await asyncio.sleep(4)
        adb("shell", "input", "keyevent", "3")
        await asyncio.sleep(3)
        captura("t9g-widget")
        bien("el widget queda en la pantalla de inicio", await p.js("Jv.nat('poderes').then((q) => q.widget)"))
    else:
        print("aviso: el inicio de este emulador no ofreció poner el widget", r)
    volver()
    await asyncio.sleep(2)
    # alarma propia
    await p.js("Jv.nat('alarmaPropia', {id: 'al1', texto: 'Prueba de alarma', t: Date.now() + 9000})")
    adb("shell", "input", "keyevent", "223")
    ok = False
    for _ in range(25):
        await asyncio.sleep(1)
        ok = "Prueba de alarma" in n()
        if ok:
            break
    await asyncio.sleep(3)
    captura("t10-alarma")
    bien("la alarma suena con la pantalla apagada", ok)
    adb("shell", "am", "broadcast", "-n", f"{PKG}/.Avisos", "-a", f"{PKG}.CALLA", "--es", "id", "al1", check=False)
    adb("shell", "input", "keyevent", "224")
    adb("shell", "input", "keyevent", "82")
    await asyncio.sleep(1)
    adb("shell", "input", "keyevent", "4")
    volver()
    # el mapa, con internet de verdad
    adb("emu", "geo", "fix", "-76.5320", "3.4516", check=False)
    r = await p.pide("llévame a Chipichape")
    print("aviso: mapa ·", r)
    await asyncio.sleep(12)
    r = await p.js("(() => { const f = document.querySelector('#mapa'), h = f && f.contentDocument.querySelector('#hoja'); const t = h ? h.innerText : ''; const b = h && !Jv.nuevo.mapa._E.rutas.length && h.querySelector('.it'); if (b) b.click(); return t; })()")
    print("aviso: hoja del mapa ·", str(r).replace("\n", " | ")[:700])
    await asyncio.sleep(10)
    adb("emu", "geo", "fix", "-76.5321", "3.4517", check=False)
    await asyncio.sleep(6)
    captura("t11-mapa")
    r = await p.js("(() => { const m = Jv.nuevo.mapa; if (!m) return null; const E = m._E; return [!!E.yo, E.rutas.length, E.rutas[0] ? E.rutas[0].m : 0, m._mapa.isStyleLoaded(), m._mapa.queryRenderedFeatures().length]; })()")
    bien("el mapa se abre y se dibuja", bool(r) and r[4] > 0, r)
    r2 = await p.js("Jv.nuevo.mapa._E.dest && Jv.nuevo.mapa._E.dest.n")
    print("aviso: destino ·", r2)
    if r and not r[1]:
        print("aviso: no llegó la ruta (el buscador o el servicio de rutas no respondió)")
    # la ciudad en 3D con calles de verdad (sin tarjeta gráfica va despacio: solo se mira que aparezca)
    await p.js("Jv.nuevo.mapa.pide({ simula: 1 })")
    r3 = None
    for _ in range(14):
        await asyncio.sleep(5)
        r3 = await p.js("(() => { const m = Jv.nuevo.mapa, e = m._esc; return e && e.E.S ? [e.cuenta(), e.E.S.asfalto.length, e.E.S.postes.length, m._E.completa, Math.round(m._cam.s), m._E.ahorro || false] : null; })()")
        if r3 and r3[0]["puesto"] and r3[1] > 3 and r3[4] > 20 and r3[3]:
            break
    captura("t13-viaje3d")
    bien("la ciudad en 3D se arma y el carro avanza", bool(r3) and bool(r3[0]["puesto"]) and r3[1] > 3 and r3[4] > 5, r3)
    await p.js("Jv.nuevo.mapa.termina()")
    await p.js("Jv.mapaCierra()")
    await p.js("document.querySelector('#dlg').open && document.querySelector('#dlg').close()")
    await copiloto(p, bien, n)
    bien("nada se cayó", "FATAL EXCEPTION" not in adb("logcat", "-d", "*:E", check=False))


async def main():
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", 5055), Pc)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    adb("install", "-r", f"{SALE}/app-debug.apk")
    for p in ("RECORD_AUDIO", "READ_CONTACTS", "READ_CALENDAR", "POST_NOTIFICATIONS"):
        adb("shell", "pm", "grant", PKG, f"android.permission.{p}")
    adb("shell", "input", "keyevent", "82")
    volver()
    p = await Pagina().abrir()
    time.sleep(2)
    captura("t1-inicio")
    hecho = []

    def bien(n, ok, v=""):
        print(("bien  " if ok else "MAL   ") + n, "·", str(v)[:200], flush=True)
        hecho.append((n, ok))
    r = await p.js("[innerHeight, devicePixelRatio, screen.height, document.querySelector('nav').getBoundingClientRect().bottom, document.documentElement.scrollWidth <= innerWidth]")
    bien("nada queda debajo de las barras del teléfono", r[0] < r[2] - 30 and r[3] <= r[0] + 1 and r[4], r)
    r = await p.pide("¿cuánta batería tengo?")
    bien("batería", "% de batería" in r, r)
    r = await p.pide("sube el volumen")
    bien("volumen", "Volumen al" in r, r)
    r = await p.js("Jv.nat('apps').then((x) => x.length)")
    bien("aplicaciones", r > 3, r)
    r = await p.error("Jv.nat('http', {url: 'http://example.com/'})")
    bien("http público no", "no es segura" in r, r)
    await p.js("Jv.nat('secreto', {nombre: 'clave_groq', valor: 'xyz', host: 'api.groq.com'})")
    r = await p.error("Jv.nat('http', {url: 'https://example.com/', headers: {a: '{{clave_groq}}'}})")
    bien("la clave no sale a otro sitio", "no es para esa dirección" in r, r)
    r = await p.js("fetch('https://example.com/').then(() => 'salió', () => 'bloqueado')")
    bien("la página no sale a internet", r == "bloqueado", r)
    # el PC
    await p.js("Jv._prueba.irA('pc')")
    await p.js("document.querySelector('#pc-url').value = 'http://10.0.2.2:5055/?k=codigo123456'; [...document.querySelectorAll('#v-pc button')].find((b) => b.textContent === 'Conectar').click()")
    await p.hasta("document.querySelector('#v-pc').innerText.includes('Conectado a tu PC')")
    captura("t2-pc")
    r = await p.pide("abre Word en el PC")
    bien("orden al PC", "Hecho en el PC" in r and pedidos == [{"texto": "abre Word"}], (r, pedidos))
    await p.hasta("Jv._prueba.d().cursos['8B'] && Jv._prueba.d().cursos['8B'].notas.Taller['Mara Lía'] === 3.8")
    bien("sincroniza con el PC", sync and sync[0]["equipo"].startswith("cel-"), len(sync))
    bien("nada legible en la wifi", crudos and not any(x in c for c in crudos for x in (b"codigo123456", "Mara".encode(), b"Word", b"X-Jarvis")), len(crudos))
    # el PC lo hace sonar con el celular en silencio (por ntfy.sh de verdad)
    canal = "https://ntfy.sh/jarvis" + hashlib.sha256(b"jarvis-timbre-v1:codigo123456").hexdigest()[:40]

    def manda(haz):
        iv, uno = os.urandom(12), os.urandom(6).hex()
        b = json.dumps({"iv": base64.b64encode(iv).decode(), "ct": base64.b64encode(CAJA.encrypt(iv, json.dumps({"haz": haz, "t": int(time.time()), "id": uno}).encode(), b"jarvis")).decode()}).encode()
        urllib.request.urlopen(urllib.request.Request(canal, data=b), timeout=20).read()
        return uno
    adb("shell", "dumpsys", "deviceidle", "whitelist", "+" + PKG)
    r = await p.js("Jv.nat('timbre', {on: true})")
    bien("encontrar mi celular se enciende", r["on"] and r["libre"], r)
    await asyncio.sleep(6)
    adb("shell", "cmd", "notification", "set_dnd", "off", check=False)
    adb("shell", "input", "keyevent", "26")
    try:
        uno = manda("suena")
    except OSError as e:
        print("aviso: ntfy.sh no respondió desde aquí,", e)
        uno = ""
    if uno:
        ve = lambda: "Aquí estoy" in adb("shell", "dumpsys", "notification", "--noredact")      # noqa: E731
        for _ in range(20):
            await asyncio.sleep(1)
            if ve():
                break
        bien("suena cuando lo busca el PC", ve())
        bien("como una alarma", "USAGE_ALARM" in adb("shell", "dumpsys", "audio"))
        await asyncio.sleep(2)
        resp = urllib.request.urlopen(canal + "r/json?poll=1&since=2m", timeout=20).read().decode().splitlines()
        ids = []
        for ln in resp:
            s = json.loads(json.loads(ln).get("message", "{}"))
            if s:
                ids.append(json.loads(CAJA.decrypt(base64.b64decode(s["iv"]), base64.b64decode(s["ct"]), b"jarvis"))["id"])
        bien("y le contesta al PC", uno in ids, ids)
        manda("para")
        await asyncio.sleep(5)
        bien("se calla cuando lo encuentras", not ve())
    adb("shell", "input", "keyevent", "224")
    adb("shell", "input", "keyevent", "82")
    volver()
    # grabar con la pantalla apagada y mandarlo al PC
    await p.js("Jv._prueba.pedir('graba la clase')")
    await p.hasta("!!document.querySelector('dialog[open]')")
    await p.js("[...document.querySelectorAll('dialog button')].find((b) => b.textContent.startsWith('Ya les')).click()")
    await p.hasta("!!Jv._prueba.gr.on")
    captura("t2b-grabando")
    adb("shell", "input", "keyevent", "223")
    time.sleep(6)
    n = adb("shell", "dumpsys", "notification", "--noredact")
    bien("avisa mientras graba", "Jarvis está grabando" in n or "grabando" in n)
    adb("shell", "input", "keyevent", "224")
    adb("shell", "input", "keyevent", "82")
    volver()
    r = await p.js("(async () => { const x = await Jv.nat('dejaDeGrabar'); return Object.values(x.archivos)[0] || 0; })()")
    bien("grabó con la pantalla apagada", r > 12000, r)
    await p.js("Jv.nat('grabaciones').then(() => { const g = Jv._prueba.d().grab[0]; g.estado = 'espera'; Jv._prueba.gr.on = ''; return Jv._prueba.enviarGrab(); })")
    await p.hasta("Jv._prueba.d().grab[0].estado === 'lista'")
    b = audio["b"]
    bien("el PC recibe el audio completo", len(b) == r and b[0] == 0xFF and b[1] & 0xF0 == 0xF0, len(b))
    q = await p.js("Jv.nat('grabaciones').then((x) => Object.keys(x.archivos).length)")
    bien("borra el audio al tener el acta", q == 0, q)
    # recordatorio con la app cerrada
    await p.js("Jv.nat('recordar', {id: 'x1', texto: 'Prueba de recordatorio', t: Date.now() + 12000})")
    r = await p.pide("recuérdame calificar 7A mañana a las 4")
    bien("recordatorio anotado", "mañana a las 4 p. m." in r, r)
    r = await p.js("""(async () => { const E = Jv.explica, g = async (u) => JSON.parse((await Jv.nat('http', {url: u})).text), t = await g(E.urlTitulo('la fotosíntesis')), x = E.armar(t), i = await g(E.urlFotos(x.titulo)), f = E.fotos(i, x);
      const c = await Promise.all(f.slice(0, 3).map((q) => new Promise((ok) => { const m = new Image(); m.referrerPolicy = 'no-referrer'; m.onload = () => ok('bien'); m.onerror = () => ok('mal ' + q.url); m.src = q.url; })));
      return JSON.stringify([x.titulo, t.query.pages[0].extract.length, x.partes.map((p) => p.nombre + ':' + p.tarjetas.length), ((i.query || {}).pages || []).length, f.map((q) => q.pie.slice(0, 30)), c, t.query.pages[0].extract.split('\\n').filter((l) => l[0] === '=').slice(0, 14)]); })()""")
    print("bien  wikipedia ·", r)
    r = await p.pide("explícame con imágenes la fotosíntesis")
    await p.hasta("!!document.querySelector('dialog[open]')")
    await asyncio.sleep(5)
    n = await p.js("[document.querySelectorAll('dialog .ex').length, [...document.querySelectorAll('dialog img')].filter((i) => i.naturalWidth > 0).length]")
    bien("Wikipedia de verdad (tarjetas, fotos)", n[0] > 3 and n[1] > 0, n)
    captura("t3-explica")
    await p.js("document.querySelector('dialog').close()")
    adb("shell", "input", "keyevent", "3")
    ok = False
    for _ in range(40):
        ok = "Prueba de recordatorio" in adb("shell", "dumpsys", "notification", "--noredact")
        if ok:
            break
        time.sleep(1)
    bien("el recordatorio sonó", ok)
    # abrir otras aplicaciones
    volver()
    r = await p.pide("pon una alarma a las 5 y media de la mañana")
    time.sleep(3)
    captura("t4-alarma")
    al = adb("shell", "dumpsys", "alarm")
    bien("alarma en el reloj", "Alarma puesta" in r and "deskclock" in al, r)
    volver()
    r = await p.pide("llama al 123456")
    time.sleep(3)
    captura("t5-marcar")
    f = adb("shell", "dumpsys", "activity", "activities")
    arriba = next((x for x in f.splitlines() if "ResumedActivity" in x), "")
    bien("marca sin llamar", "dialer" in arriba, arriba)
    await nuevas(p, bien)
    # lo guardado sigue ahí al cerrar del todo
    volver()
    await p.js("Jv._prueba.irA('aula')")
    await p.ws.close()
    adb("shell", "am", "force-stop", PKG)
    volver()
    p = await Pagina().abrir()
    r = await p.js("Jv._prueba.d().notas.map((n) => n.texto).join()")
    bien("datos guardados y cifrados", "Calificar 7A" in r, r)
    crudo = adb("shell", "run-as", PKG, "sh", "-c", "'cat files/datos.bin files/claves.bin shared_prefs/* | grep -c -a -e Calificar -e codigo123456 -e xyz'", check=False).strip()
    bien("nada legible en el almacenamiento", crudo == "0", crudo)
    # compartir un texto no lo ejecuta
    adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity", "-a", "android.intent.action.SEND", "-t", "text/plain", "--es", "android.intent.extra.TEXT", "'llama al 123'")
    await asyncio.sleep(2)
    r = await p.js("[document.querySelector('#texto').value, document.querySelector('#chat').innerText.includes('llama al 123\\n')]")
    bien("lo compartido solo se escribe", r[0] == "llama al 123" and not r[1], r)
    r = await p.js("Jv.nat('copiar', {texto: 'hola'}).then(() => !document.querySelector('#ayresp').hidden)")
    bien("ofrece ayudar a responder lo compartido", r is True, r)
    # abrir para hablar
    await p.js("(() => { const n = Jv.nat; Jv.nat = (a, x) => { const r = n(a, x); if (a === 'escuchar') r.then(() => { window.oyo = true; }); return r; }; })()")
    adb("shell", "am", "start", "-n", f"{PKG}/.MainActivity", "-a", "android.intent.action.ASSIST")
    await asyncio.sleep(3)
    r = await p.js("[window.oyo === true, document.querySelector('#mic').className, document.querySelector('#texto').placeholder, [...document.querySelectorAll('.m')].pop().textContent]")
    bien("abre escuchando y avisa si no oyó", r[0] and (r[1] == "oye" or "No te oí" in r[2] or "voz" in r[3] or "oírte" in r[3]), r)
    captura("t6-asistente")
    # la versión final también abre
    await p.ws.close()
    adb("uninstall", PKG)
    adb("logcat", "-c")
    adb("install", f"{SALE}/Jarvis-Android.apk")
    volver()
    time.sleep(6)
    captura("t7-final")
    vivo = adb("shell", "pidof", PKG, check=False).strip()
    log = adb("logcat", "-d", "*:E", check=False)
    bien("la versión final abre", bool(vivo) and "FATAL EXCEPTION" not in log, vivo)
    malas = [n for n, ok in hecho if not ok]
    if malas:
        print(adb("logcat", "-d", "-t", "80", "*:E", check=False))
        sys.exit("Fallaron: " + ", ".join(malas))


try:
    asyncio.run(main())
except BaseException:
    captura("fallo")
    print("\n".join(x for x in adb("logcat", "-d", check=False).splitlines() if any(k in x for k in ("AndroidRuntime", "FATAL", "jarvis.local", "DEBUG   :")))[-9000:])
    raise
