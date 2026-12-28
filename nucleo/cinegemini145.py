"""12.145: «haz la película con Gemini»: Jarvis genera todas las escenas con tu clave de Gemini y arma la película solo.

Es de pago: antes de empezar dice cuánto cuesta como máximo y espera tu «sí»; hay un tope al mes. Una petición que ya salió no se repite sola,
para no cobrarte dos veces. Desde la 12.147 también «con Grok», con el mismo permiso y el mismo tope. Con Agnes (12.148) es gratis
mientras dure su promoción: no cuenta para el tope, pero también pregunta, porque los textos van a su servidor. La lógica está en cinegemini.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import animar
import cine
import cinegemini as CG
import confianza
import flowcine as FL
from nucleo import J

cg145 = {"busy": False, "stop": False, "n": 0, "de": 0, "titulo": "", "modelo": "", "ia": "gemini", "aid": "", "abre": None, "pausa": 4, "cola": 65}
_O145 = "CINE"
_lock145 = threading.Lock()


def _mes145():
    return time.strftime("%Y-%m")


def _gasto145():
    return CG.gastado(J.settings.get("gemini_video_spent") or {}, _mes145())


def _anota145(usd):
    with _lock145:
        J.settings["gemini_video_spent"] = {"mes": _mes145(), "usd": round(_gasto145() + usd, 3)}
        J.save_settings_file()


def _tope145():
    try:
        return float(J.settings.get("gemini_video_cap", CG.TOPE))
    except (TypeError, ValueError):
        return CG.TOPE


def _cfg145(ia):
    """La clave de ese servicio, o None."""
    if ia == "gemini":
        return J._gemini_for_stt()
    c = J._ai_cfg({"ai_provider": "xai" if ia == "grok" else ia})
    return c if c["key"] else None


def _red145(method, url, payload=None, timeout=60, ia="gemini"):
    """Una sola petición, sin reintentos: repetir una generación la cobraría otra vez. → bytes."""
    try:
        J.env_note(method, url, payload)
    except Exception:                                        # noqa: BLE001
        pass
    c = _cfg145(ia) if ia else None                          # ia="": la descarga del video va sin clave
    cab = {} if not ia else J._gemini_headers(c) if ia == "gemini" else J._oa_headers(c)
    req = urllib.request.Request(url, method=method, data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": f"Jarvis/{J.VERSION}", **cab})
    try:
        with (cg145["abre"] or urllib.request.urlopen)(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        kind, why, msg = J._classify(e.code, body)
        if ia == "agnes":
            if e.code == 402 or re.search(r"insufficient|balance|payment required", body, re.I):
                why = "Agnes ya pide saldo: parece que se acabó su promoción gratis. Míralo en platform.agnes-ai.com"
                kind = "saldo"
        elif ia != "gemini":
            if e.code in (402, 403, 429) and re.search(r"credit|spending|billing|balance", body, re.I):
                why = "tu cuenta de xAI no tiene saldo para videos. Agrégalo en console.x.ai"
        elif e.code == 429 or "billing" in body.lower() or "free tier" in body.lower():
            why = "Google no aceptó el video: esta API no tiene nivel gratis. Activa la facturación de tu clave en aistudio.google.com, o espera un minuto si ya la tienes"
        raise J.AIError(f"{why}. (HTTP {e.code}: {msg})", code=e.code, raw=body[:800], kind=kind, why=why)
    except (OSError, ValueError) as e:
        raise J.AIError(f"Se cortó la conexión: {str(e)[:100]}", code=0, kind="net", why=f"se cortó la conexión con {CG.CUENTA.get(ia, 'el servidor del video')}")


def _guarda145(v, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst[:-4] + ".parte.mp4"
    with open(tmp, "wb") as f:
        f.write(v)
    if cine.media_info(animar.ffmpeg_exe(), tmp)[0] < .5:
        os.remove(tmp)
        raise ValueError("el video llegó dañado")
    os.replace(tmp, dst)
    return dst


def _grok147(txt, seg, vertical, cal, ref, cobro):
    """El video hecho por Grok. → bytes. Se pide una vez y luego se pregunta si ya está; preguntar no cuesta."""
    base = J.PROVIDERS["xai"]["base"]
    for _ in range(2):
        try:
            d = json.loads(_red145("POST", f"{base}/videos/generations", CG.cuerpo_grok(txt, seg, vertical, cal, ref), 90, "grok"))
            break
        except J.AIError as e:
            if e.code == 400 and ref:
                ref = None                                   # no quiso la imagen de referencia: se intenta con la ficha escrita
                continue
            if e.kind == "net" or (e.code or 0) >= 500:      # pudo alcanzar a empezar: se cuenta, y no se repite
                _anota145(cobro)
            raise
    _anota145(cobro)
    rid = str(d.get("request_id") or "")
    if not re.fullmatch(r"[\w-]{6,100}", rid):
        raise ValueError("Grok no aceptó la escena")
    fin, mal = time.time() + 900, 0
    while True:
        if J.alto124["on"]:
            raise ValueError("lo paraste")
        try:
            d = json.loads(_red145("GET", f"{base}/videos/{rid}", timeout=40, ia="grok"))
            mal = 0
        except (J.AIError, ValueError):
            mal += 1
            if mal > 8:
                raise
            d = {}
        st = str(d.get("status") or "pending")
        if st in ("done", "failed", "expired"):
            break
        if time.time() > fin:
            raise ValueError("Grok tardó más de 15 minutos")
        time.sleep(cg145["pausa"])
    real = CG.costo_real(d)
    if real is not None:
        _anota145(real - cobro)                              # Grok sí dice cuánto cobró: queda la cifra exacta
    if st != "done":
        e = d.get("error") if isinstance(d.get("error"), dict) else {}
        raise ValueError(f"Grok no pudo hacerla ({str(e.get('message') or e.get('code') or st)[:100]})")
    return _red145("GET", CG.saca_grok(d), timeout=300, ia="")


def _espera148(seg):
    """Espera, pero deja de hacerlo si la persona para. → True si paró."""
    fin = time.time() + seg
    while time.time() < fin:
        if cg145["stop"] or J.alto124["on"]:
            return True
        time.sleep(min(.5, seg))
    return cg145["stop"] or J.alto124["on"]


def _agnes148(txt, seg, vertical):
    """El video hecho por Agnes. → bytes. No cobra, así que aquí sí se reintenta: su cola gratis se llena seguido."""
    txt = J.lv146_limpio(txt)
    if not txt:
        raise ValueError("la escena trae nombres de estudiantes que no pude quitar")
    base = J.PROVIDERS["agnes"]["base"]
    fin, red = time.time() + 1200, 0
    while True:
        try:
            d = json.loads(_red145("POST", f"{base}/videos", CG.cuerpo_agnes(txt, seg, vertical), 90, "agnes"))
            break
        except J.AIError as e:
            if e.kind == "saldo" or not (e.kind == "net" or e.code == 429 or (e.code or 0) >= 500):
                raise
            red += e.kind == "net"
            if time.time() > fin or red > 5:
                raise J.AIError(str(e), code=e.code, kind=e.kind, why="la cola gratis de Agnes está llena. Prueba más tarde" if red <= 5 else e.why)
            if _espera148(cg145["cola"]):                    # atiende un video por minuto
                raise ValueError("lo paraste")
    vid = str(d.get("video_id") or "")
    if not re.fullmatch(r"[\w=+/.:-]{4,400}", vid):
        raise ValueError("Agnes no aceptó la escena")
    q = urllib.parse.urlencode({"video_id": vid, "model_name": CG.AGNES})
    fin, mal = time.time() + 1500, 0
    while True:
        if J.alto124["on"]:
            raise ValueError("lo paraste")
        time.sleep(cg145["pausa"])
        try:
            d = json.loads(_red145("GET", f"{base[:-3]}/agnesapi?{q}", timeout=40, ia="agnes"))
            mal = 0
        except (J.AIError, ValueError):
            mal += 1
            if mal > 10:
                raise
            continue
        if d.get("status") == "completed":
            break
        if d.get("status") == "failed":
            e = d.get("error") if isinstance(d.get("error"), dict) else {}
            raise ValueError(f"Agnes no pudo hacerla ({str(e.get('message') or 'sin explicación')[:100]})")
        if time.time() > fin:
            raise ValueError("Agnes tardó más de 25 minutos")
    u = str(d.get("url") or "")
    if not u.startswith("https://") or not confianza.public_url(u):
        raise ValueError("Agnes no devolvió un enlace de video válido")
    return _red145("GET", u, timeout=300, ia="")


def cg145_clip(txt, seg, vertical, cal, dst, ref=None, ia="gemini"):
    """Un clip a dst. Anota el gasto. AIError o ValueError si no salió."""
    base, cobro = J.GEMINI_BASE, CG.costo(seg, cal, ia)
    if ia == "agnes":
        return _guarda145(_agnes148(txt, seg, vertical), dst)
    if _gasto145() + cobro > _tope145() + 1e-6:
        raise ValueError(f"llegaste al tope de video de este mes, {CG.dolares(_tope145())}")
    if ia == "grok":
        return _guarda145(_grok147(txt, seg, vertical, cal, ref, cobro), dst)
    mod = cg145["modelo"] or CG.MODELO
    for _ in range(3):                                       # solo se repite lo que Google rechazó sin generar nada
        try:
            crudo = _red145("POST", f"{base}/interactions", CG.cuerpo(txt, seg, vertical, cal, ref, mod), 420)
            break
        except J.AIError as e:
            if e.code == 404 and not cg145["modelo"]:
                nue = CG.modelo_nuevo(m.get("name", "") for m in json.loads(_red145("GET", f"{base}/models?pageSize=200")).get("models", []))
                if nue and nue != mod:
                    cg145["modelo"] = mod = nue
                    continue
            elif e.code == 400 and ref and e.kind == "bad":
                ref = None                                   # no quiso la imagen de referencia: se intenta con la ficha escrita
                continue
            elif e.kind == "net" or (e.code or 0) >= 500:    # pudo alcanzar a generarse: se cuenta, y no se repite
                _anota145(cobro)
            raise
    else:
        raise ValueError("Google rechazó la escena")
    _anota145(cobro)
    d = json.loads(crudo)
    if str(d.get("status") or "completed") != "completed":
        raise ValueError(f"Gemini no terminó el video ({str(d.get('status'))[:40]})")
    q, v = CG.saca(d)
    if q == "file":
        fin = time.time() + 300
        while True:
            st = json.loads(_red145("GET", f"{base}/files/{v}"))
            st = (st.get("file") or st).get("state")
            if st == "ACTIVE":
                break
            if st == "FAILED" or time.time() > fin or J.alto124["on"]:
                raise ValueError("Google no pudo entregar el video")
            time.sleep(3)
        v = _red145("GET", f"{base}/files/{v}:download?alt=media", timeout=300)
    return _guarda145(v, dst)


def _cuadro145(clip):
    """Un cuadro de la mitad del clip, para que los personajes sigan iguales en las demás escenas."""
    ff = animar.ffmpeg_exe()
    s = cine.media_info(ff, clip)[0]
    r = subprocess.run([ff, "-loglevel", "error", "-ss", f"{s / 2:.2f}", "-i", clip, "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "3", "-f", "mjpeg", "-"], capture_output=True, timeout=60, creationflags=animar._no_window())
    return r.stdout if r.returncode == 0 and len(r.stdout) > 1000 else None


def _referencia145(g, sc, listas):
    """Un cuadro de la escena ya hecha que más personajes comparte con esta, o None."""
    quien = {p.lower() for p in sc["personajes"]}
    mejor = max(((len(quien & {p.lower() for p in x["personajes"]}), x["escenario"] == sc["escenario"], -x["n"], x["n"]) for x in g["escenas"] if x["n"] in listas and x["n"] != sc["n"]), default=None)
    return _cuadro145(listas[mejor[3]]) if mejor and (mejor[0] or mejor[1]) else None


def cg145_stop():
    if not cg145["busy"]:
        return False
    cg145["stop"] = True
    return True


def cg145_jobs():
    return [{"t": f"{CG.NOMBRE[cg145['ia']]} genera la escena {cg145['n']} ({cg145['de']} en total) de «{cg145['titulo']}»", "s": -1, "paso": f"Di «cancela la película con {CG.NOMBRE[cg145['ia']]}» para parar"}] if cg145["busy"] and cg145["de"] else []


def _hace145(folder, g, cuales, cal, ia="gemini"):
    from nucleo import flow144
    yo = CG.NOMBRE[ia]
    cg145.update(ia=ia, busy=True, stop=False, de=len(cuales), titulo=g["titulo"])
    antes, bien, mal = _gasto145(), 0, []
    try:
        for n in cuales:
            if cg145["stop"] or J.alto124["on"]:
                break
            cg145["n"], sc = n, g["escenas"][n - 1]
            listas = FL.hechas(folder)
            try:
                nue = cg145_clip(CG.texto_escena(g, sc), sc["segundos"], bool(g.get("vertical")), cal, os.path.join(folder, "clips", f"nueva{n}", "x.mp4"), _referencia145(g, sc, listas) if ia == "gemini" or cal == "alta" else None, ia)
                if listas.get(n):
                    os.remove(listas[n])
                os.replace(nue, os.path.join(folder, "clips", f"escena {n}.mp4"))
                os.rmdir(os.path.dirname(nue))
                bien += 1
            except ValueError as e:
                mal.append((n, str(e)))
                if "tope" in str(e):
                    break
            except J.AIError as e:                           # clave, cuota o conexión: seguir solo repetiría el error
                mal.append((n, e.why))
                break
            except (OSError, subprocess.SubprocessError) as e:
                mal.append((n, str(e)[:120]))
                break
    finally:
        cg145["busy"] = False
    gasto = "No te costó nada." if ia == "agnes" else f"Gasto estimado, como máximo: {CG.dolares(_gasto145() - antes)}."
    fa = [k for k in range(1, len(g["escenas"]) + 1) if k not in FL.hechas(folder)]
    if cg145["stop"] or J.alto124["on"]:
        J.notify(f"Paré la película. Alcancé a generar {bien} escena(s). {gasto} «Sigue la película con {yo}» hace las que faltan.", _O145)
        return
    if mal or fa:
        J.notify(f"Generé {bien} de {len(cuales)} escena(s). " + "".join(f"La {n} no salió: {w}. " for n, w in mal[:3]) + f"{gasto} Con «sigue la película con {yo}» hago las que faltan, o di «arma la película» con lo que hay.", _O145)
        return
    J.notify(f"{'Lista la escena' if bien == 1 else f'Listas las {bien} escenas'}. {gasto} Armo la película.", _O145)
    J.cine_state["last"] = folder
    flow144.fl144["on"] = False
    J._cine_build_start()


def _no145():
    J.reply("Listo, no genero nada y no se cobra.", _O145)


def _puede145(usd, ia="gemini"):
    """El motivo por el que no se puede, o ""."""
    if not _cfg145(ia):
        if ia == "agnes":
            return ("Falta la clave de Agnes. Créala gratis en platform.agnes-ai.com, sin tarjeta, y pégala en Ajustes, sección Claves de IA.")
        return "Falta la clave de Gemini en Ajustes, sección Claves de IA." if ia == "gemini" else \
            "Falta la clave de Grok. Créala en console.x.ai, agrégale saldo y pégala en Ajustes, sección Claves de IA."
    if not animar.ffmpeg_exe():
        return "Me falta el componente de video. Actualiza Jarvis o ejecuta instalar.bat."
    if J.is_offline():
        return "Para generar los videos necesito internet."
    if cg145["busy"]:
        return f"Ya estoy generando «{cg145['titulo']}». Te aviso al terminar."
    if usd and _gasto145() + usd > _tope145() + 1e-6:
        return (f"Eso puede costar hasta {CG.dolares(usd)} y tu tope de video es de {CG.dolares(_tope145())} al mes (llevas {CG.dolares(_gasto145())}). "
                "Súbelo con «pon el tope de video en 10 dólares», pídela «en calidad baja» o haz menos escenas.")
    return ""


def _pide145(titulo, usd, cal, detalle, fn, ia="gemini", segs=0):
    """El permiso, con el precio. Uno pendiente a la vez."""
    if cg145["aid"]:
        J.resolve_approval(cg145["aid"], False, "reemplazada")

    def si():
        cg145["aid"] = ""
        no = _puede145(usd, ia)
        if no:
            J.notify(no, _O145)
            return
        fn()

    def nega():
        if cg145["aid"] == it["id"]:
            cg145["aid"] = ""
            _no145()
    dice = (f"{titulo}. Con Agnes hoy es gratis, por una promoción que puede acabarse; sin ella costaría {CG.dolares(segs * CG.LISTA_AGNES)}. Si no registras una tarjeta, no te pueden cobrar. "
            "Los textos de las escenas van a su servidor en Singapur y pueden usarlos para entrenar su IA. ¿La genero? Di «sí» o «no».")
    it = J.request_approval("gasto", titulo, detalle, si, nega, 900,
                            say=dice if ia == "agnes" else f"{titulo}. Con tu clave de {CG.NOMBRE[ia]}, en {CG.dice_cal(ia, cal)}, cuesta hasta {CG.dolares(usd)} de tu cuenta de {CG.CUENTA[ia]}. ¿La genero? Di «sí» o «no».")
    cg145["aid"] = it["id"]


def cg145_pide(cal="720p", solo=0, ia="gemini"):
    """Pide permiso para las escenas que faltan (o una sola)."""
    from nucleo import flow144
    p, yo = flow144._carga144(), CG.NOMBRE[ia]
    if not p:
        J.reply(f"Todavía no hay ninguna película. Dime «crea un cortometraje sobre el ciclo del agua para quinto con {yo}».", _O145)
        return
    folder, g = p
    if solo > len(g["escenas"]):
        J.reply(f"«{g['titulo']}» tiene {len(g['escenas'])} escenas.", _O145)
        return
    listas = FL.hechas(folder)
    cuales = [solo] if solo else [x["n"] for x in g["escenas"] if x["n"] not in listas]
    if not cuales:
        J.reply(f"«{g['titulo']}» ya tiene todas las escenas. Di «arma la película» o «repite la escena 3 con {yo}».", _O145)
        return
    segs = sum(g["escenas"][n - 1]["segundos"] for n in cuales)
    usd = CG.costo(segs, cal, ia, len(cuales))
    no = _puede145(usd, ia)
    if no:
        J.reply(no, _O145)
        return
    que = f"La escena {solo} de «{g['titulo']}»" if solo else f"«{g['titulo']}», {len(cuales)} {'escena' if len(cuales) == 1 else 'escenas'} y {segs} segundos"
    _pide145(que, usd, cal, f"Modelo {ia == 'gemini' and cg145['modelo'] or CG.modelo(ia, cal)}. Este mes llevas {CG.dolares(_gasto145())} de {CG.dolares(_tope145())}.",
             lambda: J.start_job(f"Generando la película con {yo}", lambda: _hace145(folder, g, cuales, cal, ia), "cine-gemini"), ia, segs)


def _clip145(o, tema):
    ia = o["ia"]
    usd = CG.costo(o["seg"], o["cal"], ia)
    no = _puede145(usd, ia)
    if no:
        J.reply(no, _O145)
        return

    def work():
        cg145.update(ia=ia, busy=True, stop=False, n=1, de=1, titulo=tema[:50])
        try:
            out = os.path.join(J.settings["output_dir"], "Videos", "IA", animar.safe_name(tema)[:50] + time.strftime(" %Y-%m-%d %H%M%S") + ".mp4")
            cg145_clip(f"{tema}. Sin texto ni letreros en la imagen.", o["seg"], o["vertical"], o["cal"], out, ia=ia)
        except J.AIError as e:
            J.notify(f"No pude hacer el video: {e.why}.", _O145)
            return
        except (ValueError, OSError) as e:
            J.notify(f"No pude hacer el video: {str(e)[:160]}.", _O145)
            return
        finally:
            cg145["busy"] = False
        J.generated_files.add(out)
        J.ar124.update(hits=[out], t=time.time())
        J._open_doc(out)
        J.notify(f"Listo el video de «{tema[:60]}», con sonido. " + ("No te costó nada" if ia == "agnes" else f"Gasto estimado, como máximo: {CG.dolares(usd)}") + ". Quedó en Videos, IA.", _O145)
    _pide145(f"Un video de {o['seg']} segundos de «{tema[:60]}»", usd, o["cal"], "", lambda: J.start_job(f"Generando el video con {CG.NOMBRE[ia]}", work, "video-gemini"), ia, o["seg"])


def _cal149(ia, cal, t):
    """La calidad que dijo o, si no dijo ninguna, la de Ajustes."""
    return cal if CG.dijo_calidad(t) or ia == "agnes" else J.settings.get("video_" + ia, cal)


def cinegemini145_voice(text, t):
    if CG.sin_servicio(t):                                   # 12.149: con el servicio escogido en Ajustes
        s = J.settings.get("video_service", "flow")
        if s in FL.SITIOS:
            return J.flow144_voice("", f"lleva la pelicula a {FL.SITIOS[s][0]}")
        t = f"haz la pelicula con {s}"
    o = CG.orden(t)
    if not o:
        return False
    q, ia = o["q"], o["ia"]
    o["cal"] = _cal149(ia, o["cal"], t)
    if q == "para":
        J.reply("Paro después de la escena que está en curso, porque ya empezó." if cg145_stop() else "No estoy generando ninguna película.", _O145)
    elif q == "gasto":
        J.reply(f"Este mes llevas, como máximo, {CG.dolares(_gasto145())} en videos con Gemini y Grok, de un tope de {CG.dolares(_tope145())}. Es mi cuenta; la factura exacta está en aistudio.google.com y console.x.ai.", _O145)
    elif q == "tope":
        J.settings["gemini_video_cap"] = o["usd"]
        J.save_settings_file()
        J.reply(f"El tope de video, entre Gemini y Grok, queda en {o['usd']} dólares al mes.", _O145)
    elif q == "costo":
        from nucleo import flow144
        p = flow144._carga144()
        if not p:
            J.reply("Todavía no hay ninguna película.", _O145)
            return True
        s = sum(x["segundos"] for x in p[1]["escenas"])
        if ia == "agnes":
            J.reply(f"«{p[1]['titulo']}» con Agnes hoy es gratis, por una promoción que puede acabarse. Sin ella costaría {CG.dolares(s * CG.LISTA_AGNES)}.", _O145)
            return True
        if ia == "grok":
            k = len(p[1]["escenas"])
            J.reply(f"«{p[1]['titulo']}» completa, {s} segundos: {CG.dolares(CG.costo(s, '480p', ia))} en 480p, {CG.dolares(CG.costo(s, '720p', ia))} en 720p o {CG.dolares(CG.costo(s, 'alta', ia, k))} en calidad alta, "
                    "que además mantiene mejor los personajes.", _O145)
            return True
        J.reply(f"«{p[1]['titulo']}» completa, {s} segundos: hasta {CG.dolares(CG.costo(s, '720p'))} en 720p o {CG.dolares(CG.costo(s, '360p'))} en 360p. Con Flow puedes hacerla con tus créditos gratis.", _O145)
    elif q == "clip":
        from collage import _tal_cual
        _clip145(o, _tal_cual(text, o["tema"]))
    elif J.cine_state["busy"]:
        J.reply(f"Estoy trabajando en «{J.cine_state['titulo']}». Apenas termine, repítemelo.", _O145)
    else:
        cg145_pide(o["cal"], o["n"], ia)
    return True


__all__ = ["cg145", "cg145_clip", "cg145_pide", "cg145_stop", "cg145_jobs", "cinegemini145_voice"]
