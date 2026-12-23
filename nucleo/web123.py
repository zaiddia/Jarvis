"""12.123: el agente web («en la web: descarga las circulares de semcali.gov.co») y los trámites que aprende mirándote
(«te voy a enseñar a subir la asistencia en …», «apréndelo», «haz el trámite subir la asistencia con curso 8B»).

Usa el navegador propio de Jarvis (el de las plataformas), donde tú inicias sesión. Las reglas están en agenteweb.py y no
dependen de la IA: contraseñas, pagos y captchas son tuyos; lo definitivo pide tu «sí»; solo escribe datos que tú diste.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import os
import re
import threading
import time
import urllib.parse

import agenteweb as AW
import confianza
import datos
import notas
from nucleo import J

web123 = {"on": False, "pedido": "", "hist": [], "sitio": "", "espera": "", "n": 0, "bajados": [], "stop": False, "token": 0, "tr": None, "archivos": [], "vistos": set(), "buena": ""}
rec123 = {"on": False, "nombre": "", "pasos": [], "ctx": None}
tr123 = {"lista": [], "path": "", "locked": False}
_w_lock123 = threading.Lock()
BUSCADOR123 = "https://duckduckgo.com/?q="


def web123_public(url):
    return confianza.public_url(url)


def _web_url123(url):
    return str(url or "").lower().startswith(("http://", "https://"))


def _listen123(pg):
    """Las descargas de cualquier pestaña (algunas páginas abren otra solo para descargar)."""
    if not getattr(pg, "_jarvis_dl", False):
        pg._jarvis_dl = True
        pg.on("download", lambda d: web123["bajados"].append(d) if web123["on"] else None)


def _pg123(nueva=False):
    """La pestaña de trabajo (si una página abrió otra, esa). Las internas del navegador (edge://, chrome://: Edge abre una
    al descargar) no son páginas de trabajo. nueva=True: para empezar, una pestaña limpia si la actual no es de una página web."""
    ctx = J.agent["ctx"]
    if ctx is None:
        raise RuntimeError("cerraste mi navegador")
    vivas = [p for p in ctx.pages if not p.is_closed()]
    if not vivas:
        raise RuntimeError("cerraste mi navegador")
    if not getattr(ctx, "_jarvis_dl", False):
        ctx._jarvis_dl = True
        ctx.on("page", _listen123)
    for p in vivas:
        _listen123(p)
    webs = [p for p in vivas if _web_url123(p.url)]
    pg = J.agent["page"]
    if pg not in vivas or (not _web_url123(pg.url) and webs) or (web123["on"] and webs and webs[-1] is not pg):
        pg = webs[-1] if webs else vivas[-1]
    if nueva and not _web_url123(pg.url) and pg.url != "about:blank":
        pg = ctx.new_page()
        _listen123(pg)
    J.agent["page"] = pg
    return pg


def _settle123(pg, ms=700):
    try:
        pg.wait_for_load_state("domcontentloaded", timeout=15000)
    except Exception:                                   # noqa: BLE001
        pass
    pg.wait_for_timeout(ms)


def web123_goto(url):
    if not J.web123_public(url):
        raise RuntimeError("esa dirección no es de internet público")

    def go():
        J._agent_launch()
        pg = _pg123(nueva=True)
        pg.goto(url, wait_until="domcontentloaded", timeout=60000)
        pg.bring_to_front()
        _settle123(pg)
    J._run(go)


def web123_snap():
    def go():
        pg = _pg123()
        _settle123(pg, 300)
        if not _web_url123(pg.url) and web123["buena"]:   # un aviso interno del navegador en vez de una página: vuelve a la última
            pg.goto(web123["buena"], wait_until="domcontentloaded", timeout=60000)
            _settle123(pg, 300)
        d = pg.evaluate(AW.SNAP_JS)
        web123["buena"] = d["url"] if _web_url123(d["url"]) else web123["buena"]
        return d
    s = J._run(go)
    if not J.web123_public(s["url"]):
        raise RuntimeError("la página me llevó a una dirección que no es de internet público y me detuve")
    return s


def _save_dir123():
    d = os.path.join(J.settings["output_dir"], "Descargas de Jarvis")
    os.makedirs(d, exist_ok=True)
    return d


def _free123(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name or "archivo")).strip(" .")[:120] or "archivo"
    base, ext = os.path.splitext(name)
    path, i = os.path.join(_save_dir123(), name), 2
    while os.path.exists(path):
        path, i = os.path.join(_save_dir123(), f"{base} ({i}){ext}"), i + 1
    return path


def _keep_downloads123():
    """Guarda lo que se descargó (en el hilo del navegador). → frases para el historial."""
    out = []
    while web123["bajados"]:
        d = web123["bajados"].pop(0)
        name = d.suggested_filename
        if AW.PELIGRO_EXT.search(name):
            d.cancel()
            out.append(f"no descargué «{name}»: ese tipo de archivo puede ser peligroso")
            continue
        path = _free123(name)
        d.save_as(path)
        web123["archivos"] = web123.get("archivos", []) + [path]
        out.append(f"descargué «{os.path.basename(path)}»")
    return out


_DOC123 = re.compile(r"\.(?:pdf|docx?|xlsx?|pptx?|csv|zip|odt|ods|odp|rtf|txt|jpe?g|png)$", re.I)


def _fetch_doc123(pg, url):
    """Un enlace directo a un documento: se baja sin abrirlo (el navegador lo mostraría en vez de guardarlo)."""
    r = pg.context.request.get(url, timeout=90000)
    if not r.ok or not J.web123_public(r.url):
        return ""
    ty = (r.headers.get("content-type") or "").lower()
    body = r.body()
    if "text/html" in ty or len(body) > 80_000_000:
        return ""
    m = re.search(r"filename\*?=(?:UTF-8'')?\"?([^\";]+)", r.headers.get("content-disposition") or "", re.I)
    name = urllib.parse.unquote(m.group(1) if m else urllib.parse.urlparse(url).path.rsplit("/", 1)[-1])
    if AW.PELIGRO_EXT.search(name):
        return f"no descargué «{name}»: ese tipo de archivo puede ser peligroso"
    path = _free123(name)
    with open(path, "wb") as f:
        f.write(body)
    web123["archivos"] = web123.get("archivos", []) + [path]
    return f"descargué «{os.path.basename(path)}»"


def web123_act(d, e):
    """Hace la acción ya revisada. → lo que pasó (para el historial)."""
    a = d["accion"]

    def go():
        pg = _pg123()
        if a == "volver":
            pg.go_back(wait_until="domcontentloaded", timeout=30000)
            return []
        if a == "bajar":
            pg.mouse.wheel(0, 900)
            return []
        loc = pg.locator(f'[data-jarvis-web="{e["id"]}"]')
        if loc.count() != 1:
            raise RuntimeError(f"la página cambió y ya no veo «{e['texto']}»")
        if a == "escribir":
            loc.fill(str(d["valor"])[:2000], timeout=8000)
        elif a == "elegir":
            if e["tag"] == "select":
                loc.select_option(label=next((o for o in e["opciones"] if AW.norm(o) == AW.norm(d["valor"])), d["valor"]), timeout=8000)
            else:
                loc.check(timeout=8000) if AW.norm(d["valor"]) not in ("no", "0", "false") else loc.uncheck(timeout=8000)
        else:
            now = AW.norm(loc.inner_text(timeout=3000) or loc.get_attribute("value") or "")
            if AW.norm(e["texto"]) and now and AW.norm(e["texto"])[:40] not in now and now[:40] not in AW.norm(e["texto"]):
                raise RuntimeError(f"el botón «{e['texto']}» cambió: no lo pulsé")
            if e["clase"] == "enlace" and e["url"] and _DOC123.search(urllib.parse.urlparse(e["url"]).path):
                r = _fetch_doc123(pg, e["url"])
                if r:
                    return [r]
            loc.click(timeout=8000)
            _settle123(pg)
        return _keep_downloads123()
    extra = J._run(go)
    return AW.contar(a, e, d) + ("; " + "; ".join(extra) if extra else "")


def web123_end(msg):
    files = web123.get("archivos", [])
    if files:
        msg = msg.rstrip(". ") + f". Guardé {len(files)} archivo{'s' if len(files) != 1 else ''} en «Descargas de Jarvis»: " + \
            ", ".join(os.path.basename(f) for f in files[:5]) + "."
    web123.update(on=False, espera="", token=web123["token"] + 1, tr=None)
    J.notify(msg, "WEB")


def web123_wait(kind, msg):
    web123["espera"] = kind
    J.notify(msg, "WEB")


def web123_approve(titulo, detalle, fn):
    """Lo definitivo: se detiene hasta tu «sí». fn hace la acción y devuelve lo que pasó."""
    web123["espera"] = "aprobar"
    tok = web123["token"]

    def ok():
        if web123["token"] != tok or not web123["on"]:
            J.reply("Eso ya no está en marcha: no hice nada.", "WEB")
            return
        try:
            web123["hist"].append(fn() + " (con tu permiso)")
        except Exception as e:                          # noqa: BLE001
            web123_end(f"No pude hacerlo: {str(e)[:160]}")
            return
        web123["espera"] = ""
        web123_go()

    def no():
        if web123["token"] == tok:
            web123_end("Vale, no lo hice. La página quedó como estaba en mi navegador")
    J.request_approval("web", titulo, detalle, on_ok=ok, on_no=no, ttl=1800)


def _web123_step():
    """Un paso del agente. → True para seguir."""
    s = web123_snap()
    visto = _path123(s["url"]) in web123["vistos"]         # ya dijiste «sigue» en esta página (algunas dejan el cuadro de entrar a la vista)
    if s["captcha"] and not visto:
        web123["vistos"].add(_path123(s["url"]))
        web123_wait("login", "La página pide comprobar que eres una persona: resuélvelo tú en mi navegador y di «sigue».")
        return False
    if s["clave"] and not visto and not any(e["clase"] == "campo" and not AW.es_secreto(e) and e.get("busca") for e in s["elementos"]):
        web123["vistos"].add(_path123(s["url"]))
        web123_wait("login", "La página pide iniciar sesión. Entra tú en mi navegador (yo no escribo contraseñas) y di «sigue».")
        return False
    if not web123["sitio"] and AW.dominio(s["url"]) != AW.dominio(BUSCADOR123):
        web123["sitio"] = s["url"]
    limpio, malas = confianza.scan(s["texto"])
    s["texto"] = limpio
    if malas:
        J.log_terminal("La página traía frases que intentan darme órdenes: las ignoré.", "WEB")
    raw = J.ai_chat([{"role": "system", "content": "Eliges el siguiente paso en un navegador." + confianza.RULE},
                     {"role": "user", "content": AW.prompt(web123["pedido"], s, web123["hist"], confianza.wrap)}], json_mode=True, max_tokens=900)
    d = J._extract_json(raw)
    if web123["stop"] or not web123["on"]:
        return False
    v, e, why = AW.revisar(d, s, web123["pedido"], web123["sitio"])
    if v == "fin":
        web123_end(why or "Terminé")
    elif v == "preguntar":
        web123_wait("dato", (why or "Me falta un dato.") + " Di «el dato es …».")
    elif v == "tuyo":
        web123_wait("login", why[:1].upper() + why[1:] + ". Hazlo en mi navegador y di «sigue», o di «detén el navegador».")
    elif v == "aprobar":
        llenos = [f"{x['texto']}: {x['valor']}" for x in s["elementos"] if x["clase"] == "campo" and x["valor"] and not AW.es_secreto(x)][:15]
        web123_approve(f"En {AW.dominio(s['url'])}: {why}", f"Pediste: {web123['pedido'][:200]}\nPágina: {s['titulo']}\n" + "\n".join(llenos),
                       lambda: _web123_approved(d, e))
    elif v == "no":
        web123["hist"].append(f"no se pudo: {why}")
        return True
    else:
        web123["hist"].append(web123_act(d, e))
        return True
    return False


def _web123_approved(d, e):
    if d["accion"] == "clic" and e["clase"] == "enlace" and e["url"] and not J.web123_public(e["url"]):
        raise RuntimeError("esa dirección no es de internet público")
    r = web123_act(d, e)
    if d["accion"] == "clic" and e["clase"] == "enlace" and e["url"].startswith("http"):
        web123["sitio"] = e["url"]                      # aprobaste salir a ese sitio
    return r


def web123_loop():
    if not _w_lock123.acquire(blocking=False):
        return
    try:
        if web123["tr"]:
            _tr_loop123()
            return
        while web123["on"] and not web123["stop"] and not web123["espera"]:
            web123["n"] += 1
            if web123["n"] > AW.MAX_PASOS:
                web123_end(f"Hice {AW.MAX_PASOS} pasos y no terminé. Lo último: {web123['hist'][-1] if web123['hist'] else 'nada'}. Dime cómo seguir con más detalle")
                return
            if not _web123_step():
                return
    except J.AIError as e:
        web123_end(J.ai_error_reply(e))
    except Exception as e:                              # noqa: BLE001
        if web123["on"]:
            web123_end(f"Me detuve: {str(e)[:180]}")
    finally:
        _w_lock123.release()


def web123_go():
    J.start_job("Mi navegador: " + (web123["pedido"][:50] or "trabajando"), web123_loop, "navegador")


def web123_start(pedido, url=""):
    web123.update(on=True, pedido=pedido, hist=[], sitio=url, espera="", n=0, stop=False, bajados=[], archivos=[], vistos=set(), buena="", token=web123["token"] + 1, tr=None)

    def go():
        try:
            web123_goto(url or BUSCADOR123 + urllib.parse.quote(pedido[:200]))
        except Exception as e:                          # noqa: BLE001
            web123_end(f"No pude abrir la página: {str(e)[:140]}")
            return
        web123_loop()
    J.start_job("Mi navegador: " + pedido[:50], go, "navegador")


def web123_stop():
    web123.update(stop=True, on=False, espera="", token=web123["token"] + 1, tr=None)


# ============================================================================ APRENDE MIRÁNDOTE
def _tr_load123():
    try:
        d = datos.read_json(tr123["path"])
        tr123.update(lista=d if isinstance(d, list) else [], locked=False)
    except datos.DataLocked:
        tr123.update(lista=[], locked=True)
    except (OSError, ValueError, TypeError):
        tr123.update(lista=[], locked=False)


def _tr_save123():
    if tr123["path"] and not tr123["locked"]:
        datos.write_json(tr123["path"], tr123["lista"])


def tr123_find(name):
    n = AW.norm(name)
    ws = {w for w in n.split() if len(w) > 3}
    return next((x for x in tr123["lista"] if AW.norm(x["nombre"]) == n), None) or \
        next((x for x in tr123["lista"] if ws and ws <= set(AW.norm(x["nombre"]).split())), None)


def _rec_pump123():
    """Mientras te mira, el hilo del navegador debe atender lo que avisa la página."""
    t0 = time.time()
    while rec123["on"]:
        try:
            J._run(lambda: _pg123().wait_for_timeout(150), 30)
        except Exception:                               # noqa: BLE001
            if rec123["on"]:
                rec123["on"] = False
                J.notify("Cerraste mi navegador: dejé de mirar y no guardé el trámite.", "TRÁMITES")
            return
        if time.time() - t0 > 1800:
            rec123["on"] = False
            J.notify("Llevaba media hora mirando: paré y no guardé el trámite.", "TRÁMITES")
            return
        time.sleep(0.05)


def tr123_record(nombre, url=""):
    if url and not J.web123_public(url):
        raise RuntimeError("esa dirección no es de internet público")

    def go():
        J._agent_launch()
        ctx = J.agent["ctx"]
        if rec123["ctx"] is not ctx:
            ctx.expose_binding("__jarvisPaso", lambda src, p: rec123["pasos"].append(p) if rec123["on"] and isinstance(p, dict) and len(rec123["pasos"]) < 300 else None)
            ctx.add_init_script(f"({AW.GRABA_JS})()")
            rec123["ctx"] = ctx
        rec123.update(on=True, nombre=nombre, pasos=[])
        pg = _pg123(nueva=True)
        if url:
            pg.goto(url, wait_until="domcontentloaded", timeout=60000)
        for p in ctx.pages:
            for f in p.frames:
                try:
                    f.evaluate(AW.GRABA_JS)
                except Exception:                       # noqa: BLE001
                    pass
        pg.bring_to_front()
    J._run(go)
    threading.Thread(target=_rec_pump123, daemon=True, name="aprende-mirando").start()


def tr123_finish():
    time.sleep(0.5)                                     # lo último que hiciste
    rec123["on"] = False
    pasos = AW.limpiar(rec123["pasos"])
    if not [p for p in pasos if p["accion"] != "tuyo"]:
        return None
    x = {"nombre": rec123["nombre"], "creado": datetime.date.today().isoformat(), "url": pasos[0]["url"], "pasos": pasos, "usado": ""}
    tr123["lista"] = [y for y in tr123["lista"] if AW.norm(y["nombre"]) != AW.norm(x["nombre"])] + [x]
    _tr_save123()
    return x


def _path123(url):
    u = urllib.parse.urlparse(str(url or ""))
    return f"{u.hostname}{u.path.rstrip('/')}"


def _locate123(sel, wait=6.0):
    """El elemento grabado, si hay UNO visible que cuadre (en la página o en sus marcos). Corre en el hilo del navegador."""
    pg, end = _pg123(), time.time() + wait
    while True:
        for s in AW.lugares(sel):
            for fr in pg.frames:
                try:
                    loc = fr.locator(s)
                    vis = [i for i in range(min(loc.count(), 30)) if loc.nth(i).is_visible()]
                except Exception:                       # noqa: BLE001
                    continue
                if len(vis) == 1:
                    return loc.nth(vis[0])
        if sel.get("etiqueta") and sel.get("tag") in ("input", "select", "textarea"):
            loc = pg.get_by_label(sel["etiqueta"], exact=True)
            if loc.count() == 1:
                return loc
        if time.time() > end:
            return None
        pg.wait_for_timeout(300)


def _tr_do123(p, valor):
    """Un paso del trámite. → "ok" o el motivo."""
    def go():
        pg = _pg123()
        loc = _locate123(p["sel"], 4.0 if _path123(pg.url) != _path123(p["url"]) else 7.0)
        if loc is None and _path123(pg.url) != _path123(p["url"]) and J.web123_public(p["url"]):
            pg.goto(p["url"], wait_until="domcontentloaded", timeout=60000)
            _settle123(pg)
            loc = _locate123(p["sel"])
        if loc is None:
            return "no encuentro «" + (p["sel"].get("texto") or p["sel"].get("etiqueta") or p["sel"].get("name") or "ese elemento") + "»: la página cambió"
        if p["accion"] == "clic":
            loc.click(timeout=8000)
            _settle123(pg)
        elif p["accion"] == "marcar":
            loc.check(timeout=8000) if valor == "sí" else loc.uncheck(timeout=8000)
        elif p["accion"] == "elegir":
            ops = [o.strip() for o in loc.locator("option").all_inner_texts()]
            op = next((o for o in ops if AW.norm(o) == AW.norm(valor)), None)
            if op is None:
                return f"«{valor}» no está entre las opciones de «{p['sel'].get('etiqueta') or p['sel'].get('name')}» ({', '.join(ops[:6])})"
            loc.select_option(label=op, timeout=8000)
        else:
            v = str(valor)
            if p["sel"].get("tipo") == "date" and not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
                f, _h = notas.parse_when(v)
                if not f:
                    return f"no entendí la fecha «{v}»"
                v = f.isoformat()
            loc.fill(v, timeout=8000)
        return "ok"
    return J._run(go)


def _tr_loop123():
    """Repite el trámite desde donde va; se detiene en lo tuyo y en lo definitivo."""
    st = web123["tr"]
    x = st["x"]
    login = {_path123(p["url"]) for p in x["pasos"] if p["accion"] == "tuyo"}
    while web123["on"] and not web123["stop"] and not web123["espera"]:
        if st["i"] >= len(x["pasos"]):
            x["usado"] = datetime.date.today().isoformat()
            _tr_save123()
            web123_end(f"Listo el trámite «{x['nombre']}». Revisa en la página que haya quedado bien")
            return
        p = x["pasos"][st["i"]]
        aqui = J._run(lambda: _pg123().url)
        if not J.web123_public(aqui):
            web123_end("La página me llevó a una dirección que no es de internet público y me detuve")
            return
        if _path123(p["url"]) in login and _path123(aqui) != _path123(p["url"]):
            st["i"] += 1                                # ya tenías la sesión abierta: la entrada no hace falta
            continue
        e = AW.como_elemento(p)
        if p["accion"] == "tuyo" or p["accion"] == "archivo" or AW.es_secreto(e) and e["clase"] == "campo":
            st["i"] += 1
            if p["accion"] == "tuyo":                   # la clave y lo que quede de esa página (el botón de entrar) lo haces tú
                while st["i"] < len(x["pasos"]) and _path123(x["pasos"][st["i"]]["url"]) == _path123(p["url"]):
                    st["i"] += 1
            que = "Escoge tú el archivo" if p["accion"] == "archivo" else "Inicia sesión tú (yo no escribo contraseñas)"
            web123_wait("login", f"{que} en mi navegador y di «sigue».")
            return
        if p["accion"] == "clic" and AW.es_pago(e):
            st["i"] += 1
            web123_wait("login", f"«{e['texto']}» parece un pago: eso lo haces tú. Después di «sigue».")
            return
        val = st["valores"].get(st["i"], p.get("valor", ""))
        if p["accion"] == "clic" and AW.es_final(e):
            datos_ = "\n".join(f"{c['nombre']}: {st['valores'].get(c['i'], c['antes'])}" for c in AW.campos(x) if c["i"] < st["i"])

            def push(p=p, val=val, e=e):
                r = _tr_do123(p, val)
                if r != "ok":
                    raise RuntimeError(r)
                st["i"] += 1
                return f"pulsé «{e['texto']}»"
            web123_approve(f"Trámite «{x['nombre']}»: pulsar «{e['texto'] or 'el botón'}»", f"En {AW.dominio(p['url'])}\n{datos_}", push)
            return
        r = _tr_do123(p, val)
        if r != "ok":
            web123_end(f"Paré el trámite «{x['nombre']}» en el paso {st['i'] + 1}: {r}. No pulsé nada definitivo desde ahí. Si la página cambió, enséñamelo otra vez")
            return
        st["i"] += 1


def tr123_run(x, valores):
    """valores: {"nombre del campo": "valor"}; los que falten quedan con el valor que grabaste."""
    por_i = {c["i"]: valores[c["nombre"]] for c in AW.campos(x) if str(valores.get(c["nombre"]) or "").strip()}
    web123.update(on=True, pedido=x["nombre"], hist=[], sitio=x["url"], espera="", n=0, stop=False, bajados=[], archivos=[], vistos=set(), buena="", token=web123["token"] + 1,
                  tr={"x": x, "i": 0, "valores": por_i})

    def go():
        try:
            web123_goto(x["url"])
        except Exception as e:                          # noqa: BLE001
            web123_end(f"No pude abrir la página: {str(e)[:140]}")
            return
        web123_loop()
    J.start_job(f"Trámite: {x['nombre'][:50]}", go, "navegador")


# ============================================================================ VOZ
_W_NEW123 = re.compile(r"^(?:jarvis[, ]+)?(?:(?:en la web|agente web)\s*[:,]|(?:usa (?:el|tu) navegador(?: para)?|con tu navegador|en tu navegador)\s*[:,]?)\s+(.{6,})$", re.I)
_W_URL123 = re.compile(r"^(?:jarvis[, ]+)?(?:entra|ve|vete|navega|ingresa)\s+(?:a|en|hasta)\s+(?:la p[aá]gina (?:de )?)?((?:https?://)?(?:[\w-]+\.)+[a-z]{2,}(?:/\S*)?)\s*,?\s+(?:y\s+)?(.{5,})$", re.I)
_W_STOP123 = re.compile(r"^(?:jarvis\s+)?(?:deten|para|cancela|frena) (?:el navegador|tu navegador|el agente web|el tramite)$")
_W_GO123 = re.compile(r"^(?:jarvis\s+)?(?:sigue|continua|ya entre|ya inicie sesion|listo sigue|ya esta sigue|ya lo hice sigue)$")
_W_DATA123 = re.compile(r"^(?:jarvis[, ]+)?(?:el dato es|es|son)\s+(.+)$", re.I)
_T_REC123 = re.compile(r"^(?:jarvis[, ]+)?(?:te voy a ense[ñn]ar (?:a|c[oó]mo(?: se)?|el tr[aá]mite(?: de)?)|aprende el tr[aá]mite(?: de)?|aprende mir[aá]ndome(?: a)?)\s+(.+?)"
                    r"(?:\s+en\s+((?:https?://)?(?:[\w-]+\.)+[a-z]{2,}(?:/\S*)?))?$", re.I)
_T_END123 = re.compile(r"^(?:jarvis\s+)?(?:aprendelo|ya termine|termine|listo eso es todo|eso es todo|guarda el tramite|deja de mirar)$")
_T_NO123 = re.compile(r"^(?:jarvis\s+)?(?:no lo (?:aprendas|guardes)|cancela)$")
_T_RUN123 = re.compile(r"^(?:jarvis[, ]+)?(?:haz|repite|ejecuta|corre|hazme)\s+el\s+tr[aá]mite\s+(?:de\s+)?(.+?)(?:\s+con\s+(.+))?$", re.I)
_T_LIST123 = re.compile(r"^(?:jarvis\s+)?(?:que tramites (?:sabes|conoces|tienes|has aprendido)|mis tramites)(?: hacer)?$")
_T_DEL123 = re.compile(r"^(?:jarvis\s+)?(?:olvida|borra|elimina) el tramite (?:de )?(.+)$")


def _web123_pc_only():
    if getattr(J._tl, "remote", False) or getattr(J._tl, "via", None):
        J.reply("Mi navegador lo uso solo si estás frente al computador: tienes que poder ver lo que hago.", "WEB")
        return True
    return False


def _web123_free():
    if web123["on"] or rec123["on"] or J.agent["busy"]:
        J.reply("Mi navegador está ocupado. Di «detén el navegador» para parar lo que está haciendo.", "WEB")
        return False
    return True


def web123_voice(text, t):
    text = text.strip()
    if rec123["on"]:
        if _T_END123.match(t):
            x = tr123_finish()
            cs = AW.campos(x) if x else []
            J.reply((f"Aprendí «{x['nombre']}»: {len(x['pasos'])} pasos. " + (f"Cada vez puedes cambiar: {', '.join(c['nombre'] for c in cs[:6])}. " if cs else "") +
                     f"Di «haz el trámite {x['nombre']}»" + (f" con {cs[0]['nombre'].lower()} …" if cs else "") + ". Antes de enviar o guardar te pregunto.")
                    if x else "No vi ningún paso, así que no guardé nada.", "TRÁMITES")
            return True
        if _T_NO123.match(t):
            rec123.update(on=False, pasos=[])
            J.reply("Vale, no lo guardo.", "TRÁMITES")
            return True
    if _W_STOP123.match(t) and (web123["on"] or rec123["on"]):
        web123_stop()
        rec123.update(on=False, pasos=[])
        J.reply("Me detuve. No hago nada más en el navegador.", "WEB")
        return True
    if web123["on"] and web123["espera"] in ("login", "dato"):
        if _W_GO123.match(t):
            if web123["espera"] == "dato":
                J.reply("Me falta el dato: di «el dato es …».", "WEB")
                return True
            web123["hist"].append("el usuario hizo su parte")
            web123["espera"] = ""
            J.reply("Sigo.", "WEB")
            web123_go()
            return True
        m = _W_DATA123.match(text) if web123["espera"] == "dato" else None
        if m:
            web123["pedido"] += ". Dato: " + m.group(1).strip()
            web123["hist"].append("el usuario dio el dato que faltaba")
            web123["espera"] = ""
            J.reply("Gracias, sigo.", "WEB")
            web123_go()
            return True
    if _T_LIST123.match(t):
        J.reply("Sé hacer: " + "; ".join(x["nombre"] for x in tr123["lista"]) + "." if tr123["lista"] else
                "Todavía no me has enseñado trámites. Di «te voy a enseñar a …» y hazlo una vez en mi navegador.", "TRÁMITES")
        return True
    m = _T_DEL123.match(t)
    if m and tr123_find(m.group(1)):
        x = tr123_find(m.group(1))
        J.request_approval("web", f"Olvidar el trámite «{x['nombre']}»", "Tendrías que enseñármelo otra vez.",
                           on_ok=lambda: (tr123["lista"].remove(x), _tr_save123(), J.reply("Lo olvidé.", "TRÁMITES")), on_no=lambda: J.reply("Vale, lo dejo.", "TRÁMITES"))
        return True
    m = _T_RUN123.match(text)
    if m:
        x = tr123_find(m.group(1)) or tr123_find(m.group(1) + " con " + (m.group(2) or ""))
        if not x:
            J.reply(f"No conozco el trámite «{m.group(1)}». " + ("Sé: " + "; ".join(y["nombre"] for y in tr123["lista"][:5]) + "." if tr123["lista"] else
                                                               "Enséñamelo: «te voy a enseñar a …»."), "TRÁMITES")
            return True
        if _web123_pc_only() or not _web123_free():
            return True
        cs = AW.campos(x)
        vals = AW.valores_de(m.group(2) or "", cs)
        mismos = bool(re.search(r"\blos mismos datos\b", t))
        faltan = [c["nombre"] for c in cs if c["nombre"] not in vals]
        if cs and faltan and not mismos:
            J.reply(f"Para «{x['nombre']}» me falta: {', '.join(faltan[:6])}. Dilo así: «haz el trámite {x['nombre']} con " +
                    " y ".join(f"{n.lower()} …" for n in [c["nombre"] for c in cs][:3]) + "», o «con los mismos datos». También puedes llenarlo en «abre el centro».", "TRÁMITES")
            return True
        J.reply(f"Hago «{x['nombre']}» en mi navegador" + (" con " + ", ".join(f"{k}: {v}" for k, v in vals.items()) if vals else "") + ".", "TRÁMITES")
        tr123_run(x, vals)
        return True
    m = _T_REC123.match(text)
    if m:
        if _web123_pc_only() or not _web123_free():
            return True
        if tr123["locked"]:
            J.reply("Tus trámites están cifrados con otra clave: no puedo guardar uno nuevo.", "TRÁMITES")
            return True
        name = m.group(1).strip(" .,:")
        try:
            tr123_record(name, AW.pedido_url(m.group(2) or ""))
        except Exception as e:                          # noqa: BLE001
            rec123["on"] = False
            J.reply(f"No pude abrir mi navegador ({str(e)[:100]}). Si falta el componente, ejecuta instalar.bat.", "TRÁMITES")
            return True
        J.reply(f"Te miro. Haz «{name}» en mi navegador, despacio y una sola vez. No guardo contraseñas ni tarjetas. Al terminar di «apréndelo».", "TRÁMITES")
        return True
    m, url = _W_URL123.match(text), ""
    if m:
        url, pedido = AW.pedido_url(m.group(1)), m.group(2).strip()
    else:
        m = _W_NEW123.match(text)
        if not m:
            return False
        pedido = m.group(1).strip()
        url = AW.pedido_url(pedido)
    if _web123_pc_only() or not _web123_free():
        return True
    if J.state.get("ai") != "ok":
        J.reply("Para manejar el navegador necesito la IA conectada.", "WEB")
        return True
    if url and not J.web123_public(url):
        J.reply("Esa dirección no es de internet público: no entro.", "WEB")
        return True
    J.reply("Voy. Lo ves en mi navegador; antes de enviar, guardar o inscribir algo te pregunto. Para parar: «detén el navegador».", "WEB")
    web123_start(pedido, url)
    return True


def web123_boot():
    tr123["path"] = os.path.join(J.CONFIG_DIR, "tramites.json")
    _tr_load123()


__all__ = ["web123", "rec123", "tr123", "web123_public", "web123_goto", "web123_snap", "web123_act", "web123_end", "web123_wait", "web123_approve", "web123_loop",
           "web123_go", "web123_start", "web123_stop", "web123_voice", "web123_boot", "tr123_find", "tr123_record", "tr123_finish", "tr123_run"]
