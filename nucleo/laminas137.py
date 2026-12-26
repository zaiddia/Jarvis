"""12.137: mapas para la clase, moléculas en 3D y recortes de video o audio.

La lógica está en laminas.py y medios.py; el mapa se dibuja en templates/mapa137.html y la molécula, en la escena 3D de siempre.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import secrets
import subprocess
import time
import urllib.parse

import adjuntos
import conversiones
import escena3d as E3
import laminas as LM
import medios as MD
from nucleo import J

mp137 = {"mapas": {}, "proc": None}


# ============================================================================ MAPAS
def mp137_abre(m):
    mid = secrets.token_hex(4)
    mp137["mapas"][mid] = m
    for k in list(mp137["mapas"])[:-20]:
        del mp137["mapas"][k]
    J.open_window(f"/mapa137/{mid}", m["titulo"])
    return mid


@J.app.route("/mapa137/<mid>")
def mp137_pagina(mid):
    from flask import abort, render_template
    m = mp137["mapas"].get(mid)
    if not m:
        abort(404)
    return render_template("mapa137.html", m={k: m[k] for k in ("base", "resaltar", "zona", "titulo", "mudo")})


def _mapa137(m):
    if not m["duda"]:
        mp137_abre(m)
        J.reply(f"Ahí está el mapa: {m['titulo']}." + (" Va sin nombres: toca un lugar para descubrirlo." if m["mudo"] else " Tiene un modo «Practicar» para preguntar dónde queda cada lugar."), "MAPA")
        return

    def work():
        try:
            m["resaltar"] = LM.mapa_lee(J._extract_json(J.ai_chat([{"role": "user", "content": LM.mapa_prompt(m["duda"], m["base"])}], json_mode=True, max_tokens=900)), m["base"])
        except (J.AIError, ValueError) as e:
            J.notify(J.ai_error_reply(e) if isinstance(e, J.AIError) else "No entendí qué lugares marcar en el mapa.", "MAPA")
            return
        if not m["resaltar"]:
            J.notify("No tengo claro qué lugares son. Dímelos por su nombre: «mapa con Perú, Chile y Bolivia».", "MAPA")
            return
        mp137_abre(m)
        ns = [LM.nombre(i, m["base"]) for i in m["resaltar"]]
        J.notify(f"Marqué {len(ns)}: {', '.join(ns[:12])}{'…' if len(ns) > 12 else ''}. La lista la dio la IA: revísala antes de mostrarla en clase.", "MAPA")
    J.start_job("Buscando los lugares del mapa", work, "mapa")


# ============================================================================ MOLÉCULAS
def ml137_trae(q):
    """La molécula por su nombre en español. ValueError si no se encuentra."""
    m = LM.local(q)
    if m:
        return m
    if J.is_offline():
        raise ValueError("sin internet solo tengo las más comunes: agua, dióxido de carbono, metano, amoniaco, oxígeno y ozono")
    nombres = [LM.en_ingles(q)] if LM.en_ingles(q) else []
    if not nombres:
        try:
            d = J._extract_json(J.ai_chat([{"role": "user", "content": f"Nombre químico en inglés de «{q[:60]}», como aparece en PubChem. Responde SOLO JSON: {{\"en\": \"…\"}}; vacío si no es una sustancia con molécula propia."}],
                                          json_mode=True, max_tokens=60))
            nombres = [str(d.get("en") or "").strip()[:80]]
        except (J.AIError, ValueError):
            nombres = []
        nombres = [x for x in [*nombres, q] if x]
    for n in nombres:
        try:
            txt = J._get_text(f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{urllib.parse.quote(n, safe='')}/record/JSON?record_type=3d")
        except Exception as e:                             # noqa: BLE001  (404: no la conoce por ese nombre, o no la tiene en 3D)
            J.log_terminal(f"PubChem «{n}»: {e}", "AVISO")
            continue
        return LM.pubchem(txt, q)
    raise ValueError(f"no encontré la forma en 3D de «{q}» en PubChem")


def _molecula137(q):
    def work():
        try:
            m = ml137_trae(q)
            esc, _p = E3.check(LM.escena(m))
            sid = J.e68_save(esc, m["nombre"])
        except ValueError as e:
            J.notify(f"No pude armar esa molécula: {e}.", "ESCENA 3D")
            return
        J._e68_open(sid, esc["titulo"])
        J.notify(f"Ahí está: {m['nombre']}, {_habla137(m['formula'])}. {m['dato']} Gírala con el ratón o di «muéstrales la escena en el celular».", "ESCENA 3D")
    J.reply(f"Armo la molécula de {q}.", "ESCENA 3D")
    J.start_job("Armando la molécula", work, "escena3d")


def _habla137(f):
    """«H₂O» → «H 2 O», para que la voz lo diga bien."""
    s = f.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))
    return re.sub(r"(?<=[A-Za-z\d])(?=[A-Z])|(?<=[A-Za-z])(?=\d)", " ", s)


# ============================================================================ VIDEO Y AUDIO
def md137_archivo(tipo):
    """El último video o audio que subiste (12 horas)."""
    quiere = {"video": ("video",), "mp4": ("video",), "": ("video", "audio")}.get(tipo, ("audio", "video") if tipo in ("grabacion", "") else ("audio",))
    return next((x for x in reversed(adjuntos.recent(12 * 3600, 20)) if x["tipo"] in quiere and os.path.isfile(x["ruta"])), None)


def md137_hace(o, it):
    """→ la ruta del archivo nuevo. RuntimeError con la razón si ffmpeg no pudo."""
    ff = J._ffmpeg()
    if not ff:
        raise RuntimeError("falta un componente (imageio-ffmpeg): ejecuta instalar.bat o reinstala la última versión")
    video = it["tipo"] == "video"
    ext = {"corta": "mp4" if video else "mp3", "audio": "mp3", "peso": "mp4", "foto": "jpg"}[o["op"]]
    suf = {"corta": f" ({MD.reloj(o['de'])} a {MD.reloj(o['a']) if o['a'] is not None else 'final'})", "audio": " (audio)", "peso": " (liviano)", "foto": f" ({MD.reloj(o['de'])})"}[o["op"]].replace(":", "-")
    dst = conversiones._out(os.path.join(J.settings["output_dir"], "Medios"), os.path.splitext(it["nombre"])[0] + suf + ".x", ext)
    p = subprocess.Popen(MD.comando(ff, o, it["ruta"], dst, video), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=0x08000000 if J.IS_WIN else 0)
    mp137["proc"] = p
    try:
        err = p.communicate(timeout=3600)[1].decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        err = "tardó más de una hora"
    finally:
        mp137["proc"] = None
    if p.returncode or not os.path.isfile(dst) or os.path.getsize(dst) < 100:
        try:
            os.remove(dst)
        except OSError:
            pass
        if not p.returncode:                               # ffmpeg no se quejó, pero no salió nada: el tiempo está fuera del video
            raise RuntimeError("ese momento queda después del final")
        raise RuntimeError("no tiene audio" if "does not contain any stream" in err or "matches no streams" in err else (err.strip().splitlines() or ["lo pararon"])[-1][:140])
    J.generated_files.add(dst)
    return dst


def md137_stop():
    p = mp137["proc"]
    if p:
        p.kill()
    return bool(p)


def _medios137(o):
    if o["op"] == "mal":
        J.reply("El final tiene que ir después del comienzo. Por ejemplo: «recorta el video del 1:20 al 3:05».", "VIDEO")
        return
    it = md137_archivo(o["tipo"])
    if not it:
        J.reply("Sube primero el video o el audio con el clip y repítemelo.", "VIDEO")
        return

    def work():
        try:
            dst = md137_hace(o, it)
        except Exception as e:                             # noqa: BLE001
            J.notify(f"No pude con «{it['nombre']}»: {str(e)[:160]}.", "VIDEO")
            return
        a, b = it.get("bytes") or os.path.getsize(it["ruta"]), os.path.getsize(dst)
        J.ar124.update(hits=[dst], t=time.time())
        J.notify({"corta": "Listo el recorte", "audio": "Listo el audio en MP3", "foto": "Lista la foto",
                  "peso": f"Listo: pasó de {a / 1e6:.0f} a {b / 1e6:.0f} MB" if b < a else "Ya estaba bastante liviano: el nuevo no pesa menos"}[o["op"]] +
                 f". Quedó en Medios como «{os.path.basename(dst)}»; el original sigue igual. Di «ábrelo».", "VIDEO")
    J.reply("Voy con eso. Te aviso al terminar.", "VIDEO")
    J.start_job({"corta": "Recortando", "audio": "Sacando el audio", "peso": "Aligerando el video", "foto": "Sacando la foto"}[o["op"]], work, "medios")


# ============================================================================ LO QUE SE DICE
def laminas137_voice(text, t):
    lejos = getattr(J._tl, "remote", False) or getattr(J._tl, "via", None)
    o = MD.orden(text)
    if o:
        _medios137(o)
        return True
    q = LM.molecula(text)
    m = None if q else LM.mapa(text)
    if not (q or m):
        return False
    if lejos:
        J.reply("Eso se abre en la pantalla del computador: pídemelo cuando estés frente a él.", "MAPA" if m else "ESCENA 3D")
    elif m:
        _mapa137(m)
    else:
        _molecula137(q)
    return True


__all__ = ["mp137", "mp137_abre", "mp137_pagina", "ml137_trae", "md137_archivo", "md137_hace", "md137_stop", "laminas137_voice"]
