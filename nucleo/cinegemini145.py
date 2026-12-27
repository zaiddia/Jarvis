"""12.145: «haz la película con Gemini»: Jarvis genera todas las escenas con tu clave de Gemini y arma la película solo.

Es de pago: antes de empezar dice cuánto cuesta como máximo y espera tu «sí»; hay un tope al mes. Una petición que ya salió no se repite sola,
para no cobrarte dos veces. La lógica está en cinegemini.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import subprocess
import threading
import time
import urllib.error
import urllib.request

import animar
import cine
import cinegemini as CG
import flowcine as FL
from nucleo import J

cg145 = {"busy": False, "stop": False, "n": 0, "de": 0, "titulo": "", "modelo": "", "aid": "", "abre": None}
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


def _red145(method, url, payload=None, timeout=60):
    """Una sola petición, sin reintentos: repetir una generación la cobraría otra vez. → bytes."""
    try:
        J.env_note(method, url, payload)
    except Exception:                                        # noqa: BLE001
        pass
    req = urllib.request.Request(url, method=method, data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": f"Jarvis/{J.VERSION}", **J._gemini_headers(J._gemini_for_stt())})
    try:
        with (cg145["abre"] or urllib.request.urlopen)(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        kind, why, msg = J._classify(e.code, body)
        if e.code == 429 or "billing" in body.lower() or "free tier" in body.lower():
            why = "Google no aceptó el video: esta API no tiene nivel gratis. Activa la facturación de tu clave en aistudio.google.com, o espera un minuto si ya la tienes"
        raise J.AIError(f"{why}. (HTTP {e.code}: {msg})", code=e.code, raw=body[:800], kind=kind, why=why)
    except (OSError, ValueError) as e:
        raise J.AIError(f"Se cortó la conexión con Google: {str(e)[:100]}", code=0, kind="net", why="se cortó la conexión con Google")


def cg145_clip(txt, seg, vertical, cal, dst, ref=None):
    """Un clip a dst. Anota el gasto. AIError o ValueError si no salió."""
    base, cobro = J.GEMINI_BASE, CG.costo(seg, cal)
    if _gasto145() + cobro > _tope145() + 1e-6:
        raise ValueError(f"llegaste al tope de video de este mes, {CG.dolares(_tope145())}")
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
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst[:-4] + ".parte.mp4"
    with open(tmp, "wb") as f:
        f.write(v)
    if cine.media_info(animar.ffmpeg_exe(), tmp)[0] < .5:
        os.remove(tmp)
        raise ValueError("el video llegó dañado")
    os.replace(tmp, dst)
    return dst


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
    return [{"t": f"Gemini genera la escena {cg145['n']} ({cg145['de']} en total) de «{cg145['titulo']}»", "s": -1, "paso": "Di «cancela la película con Gemini» para parar"}] if cg145["busy"] and cg145["de"] else []


def _hace145(folder, g, cuales, cal):
    from nucleo import flow144
    cg145.update(busy=True, stop=False, de=len(cuales), titulo=g["titulo"])
    antes, bien, mal = _gasto145(), 0, []
    try:
        for n in cuales:
            if cg145["stop"] or J.alto124["on"]:
                break
            cg145["n"], sc = n, g["escenas"][n - 1]
            listas = FL.hechas(folder)
            try:
                nue = cg145_clip(CG.texto_escena(g, sc), sc["segundos"], bool(g.get("vertical")), cal, os.path.join(folder, "clips", f"nueva{n}", "x.mp4"), _referencia145(g, sc, listas))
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
    gasto = f"Gasto estimado, como máximo: {CG.dolares(_gasto145() - antes)}."
    fa = [k for k in range(1, len(g["escenas"]) + 1) if k not in FL.hechas(folder)]
    if cg145["stop"] or J.alto124["on"]:
        J.notify(f"Paré la película. Alcancé a generar {bien} escena(s). {gasto} «Sigue la película con Gemini» hace las que faltan.", _O145)
        return
    if mal or fa:
        J.notify(f"Generé {bien} de {len(cuales)} escena(s). " + "".join(f"La {n} no salió: {w}. " for n, w in mal[:3]) + f"{gasto} Con «sigue la película con Gemini» hago las que faltan, o di «arma la película» con lo que hay.", _O145)
        return
    J.notify(f"{'Lista la escena' if bien == 1 else f'Listas las {bien} escenas'}. {gasto} Armo la película.", _O145)
    J.cine_state["last"] = folder
    flow144.fl144["on"] = False
    J._cine_build_start()


def _no145():
    J.reply("Listo, no genero nada y no se cobra.", _O145)


def _puede145(usd):
    """El motivo por el que no se puede, o ""."""
    if not J._gemini_for_stt():
        return "Falta la clave de Gemini en Ajustes, sección Inteligencia artificial."
    if not animar.ffmpeg_exe():
        return "Me falta el componente de video. Actualiza Jarvis o ejecuta instalar.bat."
    if J.is_offline():
        return "Para generar los videos necesito internet."
    if cg145["busy"]:
        return f"Ya estoy generando «{cg145['titulo']}». Te aviso al terminar."
    if _gasto145() + usd > _tope145() + 1e-6:
        return (f"Eso puede costar hasta {CG.dolares(usd)} y tu tope de video es de {CG.dolares(_tope145())} al mes (llevas {CG.dolares(_gasto145())}). "
                "Súbelo con «pon el tope de video en 10 dólares», pídela «en 360p» o haz menos escenas.")
    return ""


def _pide145(titulo, usd, cal, detalle, fn):
    """El permiso, con el precio. Uno pendiente a la vez."""
    if cg145["aid"]:
        J.resolve_approval(cg145["aid"], False, "reemplazada")

    def si():
        cg145["aid"] = ""
        no = _puede145(usd)
        if no:
            J.notify(no, _O145)
            return
        fn()

    def nega():
        if cg145["aid"] == it["id"]:
            cg145["aid"] = ""
            _no145()
    it = J.request_approval("gasto", titulo, detalle, si, nega, 900,
                            say=f"{titulo}. Con tu clave de Gemini, en {cal}, cuesta hasta {CG.dolares(usd)} de tu cuenta de Google. ¿La genero? Di «sí» o «no».")
    cg145["aid"] = it["id"]


def cg145_pide(cal="720p", solo=0):
    """Pide permiso para las escenas que faltan (o una sola)."""
    from nucleo import flow144
    p = flow144._carga144()
    if not p:
        J.reply("Todavía no hay ninguna película. Dime «crea un cortometraje sobre el ciclo del agua para quinto con Gemini».", _O145)
        return
    folder, g = p
    if solo > len(g["escenas"]):
        J.reply(f"«{g['titulo']}» tiene {len(g['escenas'])} escenas.", _O145)
        return
    listas = FL.hechas(folder)
    cuales = [solo] if solo else [x["n"] for x in g["escenas"] if x["n"] not in listas]
    if not cuales:
        J.reply(f"«{g['titulo']}» ya tiene todas las escenas. Di «arma la película» o «repite la escena 3 con Gemini».", _O145)
        return
    segs = sum(g["escenas"][n - 1]["segundos"] for n in cuales)
    usd = CG.costo(segs, cal)
    no = _puede145(usd)
    if no:
        J.reply(no, _O145)
        return
    que = f"La escena {solo} de «{g['titulo']}»" if solo else f"«{g['titulo']}», {len(cuales)} {'escena' if len(cuales) == 1 else 'escenas'} y {segs} segundos"
    _pide145(que, usd, cal, f"Modelo {cg145['modelo'] or CG.MODELO}. Este mes llevas {CG.dolares(_gasto145())} de {CG.dolares(_tope145())}.",
             lambda: J.start_job("Generando la película con Gemini", lambda: _hace145(folder, g, cuales, cal), "cine-gemini"))


def _clip145(o, tema):
    usd = CG.costo(o["seg"], o["cal"])
    no = _puede145(usd)
    if no:
        J.reply(no, _O145)
        return

    def work():
        cg145.update(busy=True, stop=False, n=1, de=1, titulo=tema[:50])
        try:
            out = os.path.join(J.settings["output_dir"], "Videos", "IA", animar.safe_name(tema)[:50] + time.strftime(" %Y-%m-%d %H%M%S") + ".mp4")
            cg145_clip(f"{tema}. Sin texto ni letreros en la imagen.", o["seg"], o["vertical"], o["cal"], out)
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
        J.notify(f"Listo el video de «{tema[:60]}», con sonido. Gasto estimado, como máximo: {CG.dolares(usd)}. Quedó en Videos, IA.", _O145)
    _pide145(f"Un video de {o['seg']} segundos de «{tema[:60]}»", usd, o["cal"], "", lambda: J.start_job("Generando el video con Gemini", work, "video-gemini"))


def cinegemini145_voice(text, t):
    o = CG.orden(t)
    if not o:
        return False
    q = o["q"]
    if q == "para":
        J.reply("Paro después de la escena que está en curso, porque Google ya la empezó." if cg145_stop() else "No estoy generando ninguna película con Gemini.", _O145)
    elif q == "gasto":
        J.reply(f"Este mes llevas, como máximo, {CG.dolares(_gasto145())} en videos con Gemini, de un tope de {CG.dolares(_tope145())}. Es mi cuenta; la factura exacta está en aistudio.google.com.", _O145)
    elif q == "tope":
        J.settings["gemini_video_cap"] = o["usd"]
        J.save_settings_file()
        J.reply(f"El tope de video con Gemini queda en {o['usd']} dólares al mes.", _O145)
    elif q == "costo":
        from nucleo import flow144
        p = flow144._carga144()
        if not p:
            J.reply("Todavía no hay ninguna película.", _O145)
            return True
        s = sum(x["segundos"] for x in p[1]["escenas"])
        J.reply(f"«{p[1]['titulo']}» completa, {s} segundos: hasta {CG.dolares(CG.costo(s, '720p'))} en 720p o {CG.dolares(CG.costo(s, '360p'))} en 360p. Con Flow puedes hacerla con tus créditos gratis.", _O145)
    elif q == "clip":
        from collage import _tal_cual
        _clip145(o, _tal_cual(text, o["tema"]))
    elif J.cine_state["busy"]:
        J.reply(f"Estoy trabajando en «{J.cine_state['titulo']}». Apenas termine, repítemelo.", _O145)
    else:
        cg145_pide(o["cal"], o["n"])
    return True


__all__ = ["cg145", "cg145_clip", "cg145_pide", "cg145_stop", "cg145_jobs", "cinegemini145_voice"]
