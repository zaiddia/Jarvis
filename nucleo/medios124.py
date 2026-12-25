"""12.124: quitar silencios de un video, encontrar archivos por lo que dicen y explicar un tema con imágenes.

«Quítale los silencios al último video» · «encuéntrame el examen de fracciones», «ábrelo» · «explícame con imágenes la
fotosíntesis», «siguiente parte», «para el recorrido». Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import re
import threading
import time

import adjuntos
import archivosid as AR
import explica as EX
import silencios as SI
from nucleo import J

ar124 = {"hits": [], "t": 0.0}
ex124 = {"g": None, "i": 0, "j": 0, "tour": False, "n": 0}
_sil124 = {"busy": False}


def ar124_folders():
    home = os.path.expanduser("~")
    names = ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos", "Escritorio", "Documentos")
    fs = [os.path.join(home, d) for d in names] + [os.path.join(home, "OneDrive", d) for d in names] + [J.settings["output_dir"]]
    out = []
    for f in fs:
        if os.path.isdir(f) and not any(os.path.normcase(f).startswith(os.path.normcase(o) + os.sep) or os.path.normcase(f) == os.path.normcase(o) for o in out):
            out.append(f)
    return out


# ============================================================================ SILENCIOS
def si124_pick(nombre=""):
    """El archivo: el que acabas de subir, el que nombraste o el video más reciente."""
    exts = SI.VIDEO + SI.AUDIO
    if nombre:
        hs = [h for h in AR.buscar(nombre, ar124_folders()) if h["path"].lower().endswith(exts)]
        return hs[0]["path"] if hs else ""
    up = [x for x in adjuntos.recent(1800) if str(x.get("ruta") or "").lower().endswith(exts)]
    if up:
        return max(up, key=lambda x: x["t"])["ruta"]
    best = (0, "")
    for root in ar124_folders():
        for d, subs, files in os.walk(root):
            subs[:] = [x for x in subs if x.lower() not in AR.SALTA and d.count(os.sep) - root.count(os.sep) < 3]
            for f in files:
                if f.lower().endswith(SI.VIDEO) and "sin silencios" not in f:
                    try:
                        best = max(best, (os.path.getmtime(os.path.join(d, f)), os.path.join(d, f)))
                    except OSError:
                        pass
    return best[1]


def si124_go(path):
    if _sil124["busy"]:
        J.reply("Ya estoy quitando silencios de otra grabación.", "VIDEO")
        return
    ff = J._ffmpeg()
    if not ff:
        J.reply("Falta ffmpeg (imageio-ffmpeg): ejecuta instalar.bat o reinstala la última versión.", "VIDEO")
        return
    _sil124["busy"] = True
    J.reply(f"Le quito las pausas largas a «{os.path.basename(path)}». Puede tardar lo que dura el video; te aviso.", "VIDEO")

    def work():
        try:
            r = SI.cortar(ff, path)
            msg = (f"Listo: quité {SI.dura(r['antes'] - r['despues'])} de silencio en {r['cortes'] - 1 or 1} cortes. Quedó de {SI.dura(r['despues'])}: "
                   f"«{os.path.basename(r['out'])}», en la misma carpeta. El original no se tocó.") if r["ok"] else f"No lo cambié: {r['motivo']}."
        except Exception as e:                          # noqa: BLE001
            msg = f"No pude quitar los silencios: {str(e)[:140]}."
        finally:
            _sil124["busy"] = False
        J.notify(msg, "VIDEO")
    J.start_job("Quitando silencios", work, "silencios")


# ============================================================================ EXPLICAR CON IMÁGENES
def ex124_state():
    return {"g": ex124["g"], "i": ex124["i"], "j": ex124["j"], "tour": ex124["tour"]}


def _ex_emit124():
    J.socketio.emit("explica124", ex124_state())


def ex124_load(tema):
    """→ la guía o None. Las fotos llegan aparte (si fallan, queda el texto)."""
    g = EX.armar(json.loads(J._get_text(EX.url_titulo(tema)))) or EX.armar(json.loads(J._get_text(EX.url_texto(tema))))
    if not g:
        return None
    try:
        ps = (json.loads(J._get_text(EX.url_fotos(g["titulo"]))).get("query") or {}).get("pages") or []
        g["fotos"] = EX.fotos(ps, g["partes"], g["titulo"])
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Explicación con imágenes: sin fotos ({str(e)[:80]}).", "AVISO")
    return g


def ex124_stop():
    if ex124["tour"]:
        ex124.update(tour=False, n=ex124["n"] + 1)
        J.stop_speech(log=False)
        _ex_emit124()


def _wait124(texto, n):
    """Espera a que termine de decirlo. → False si se detuvo el recorrido."""
    vivo = lambda: ex124["tour"] and ex124["n"] == n     # noqa: E731
    largo = max(3.0, len(texto) / 14)
    if not (J.audio_ready and J.settings["tts_enabled"]):
        end = time.time() + largo
        while time.time() < end and vivo():
            time.sleep(0.1)
        return vivo()
    t0 = time.time()
    while not J.tts_playing.is_set() and time.time() - t0 < 15 and vivo():
        time.sleep(0.05)
    while (J.tts_playing.is_set() or not J.tts_queue.empty()) and time.time() - t0 < largo * 3 + 30 and vivo():
        time.sleep(0.1)
    return vivo()


def ex124_tour(i=0, j=0):
    ex124.update(tour=True, n=ex124["n"] + 1)
    n, g = ex124["n"], ex124["g"]

    def go():
        for a, b in [p for p in EX.pasos(g) if p >= (i, j)]:
            if not ex124["tour"] or ex124["n"] != n:
                return
            ex124.update(i=a, j=b)
            _ex_emit124()
            txt = EX.decir(g, a, b)
            J.speak(txt)
            if not _wait124(txt, n):
                return
            time.sleep(0.35)
        if ex124["n"] == n:
            ex124["tour"] = False
            _ex_emit124()
            J.reply(f"Eso es lo principal de {g['titulo']}. Puedes preguntarme lo que quieras.", "EXPLICA")
    threading.Thread(target=go, daemon=True, name="recorrido").start()


@J.app.route("/explica")
def ex124_page():
    from flask import abort, render_template, request
    if request.remote_addr not in ("127.0.0.1", "::1"):
        abort(403)
    return render_template("explica124.html")


@J.socketio.on("explica124")
def handle_explica124(data=None):
    d, g = data or {}, ex124["g"]
    act = str(d.get("accion") or "")
    if g and act in ("ir", "seguir"):
        i = min(max(int(d.get("i") or 0), 0), len(g["partes"]) - 1)
        ex124_tour(*((i, 0) if act == "ir" else (ex124["i"], ex124["j"])))
    elif act == "parar":
        ex124_stop()
    return ex124_state()


# ============================================================================ VOZ
_S124 = re.compile(r"^(?:jarvis\s+)?(?:quita(?:le)?|corta(?:le)?|elimina(?:le)?|recorta(?:le)?) (?:los silencios|las pausas(?: largas)?)(?: (?:al?|del?|en) (?:el |la )?(?:ultimo |mi |este |esta )?"
                   r"(?:video|grabacion|audio|archivo|clase)?\s*(.*))?$")
_F124 = re.compile(r"^(?:jarvis\s+)?(?:encuentra(?:me)?|encuentreme|donde (?:guarde|deje|quedo|esta guardad[oa])) (?:el|la|los|las|mi) ((?:archivo|documento|pdf|word|excel|presentacion|"
                   r"diapositivas|examen|evaluacion|taller|guia|factura|carta|circular|acta|contrato|informe|planilla|foto|video|recibo|certificado|formato)\b.*)$")
_O124 = re.compile(r"^(?:jarvis\s+)?(?:abrelo|abrela|abre (?:ese|el (primero|segundo|tercero|cuarto|quinto)))$")
_E124 = re.compile(r"^(?:jarvis[, ]+)?(?:expl[ií]ca(?:me|les|nos)?|mu[eé]stra(?:me|les|nos)?|ens[eé][ñn]a(?:me|les|nos)?)\s+(?:visualmente|con (?:im[aá]genes|fotos)|de forma visual)\s*:?\s+"
                   r"(?:qu[eé] (?:es|son|fue)\s+)?(.{3,80})$", re.I)
_E2_124 = re.compile(r"^(?:jarvis[, ]+)?(?:expl[ií]ca(?:me|les|nos)?|mu[eé]stra(?:me|les|nos)?)\s+(.{3,80}?)\s+(?:visualmente|con (?:im[aá]genes|fotos)|de forma visual)$", re.I)
_EN124 = re.compile(r"^(?:jarvis\s+)?(?:siguiente|proxima|pasa a la siguiente) (?:parte|pestana|seccion)$")
_EP124 = re.compile(r"^(?:jarvis\s+)?(?:para|deten|pausa) (?:el recorrido|la explicacion)$")
_EC124 = re.compile(r"^(?:jarvis\s+)?(?:sigue|continua) (?:con )?(?:el recorrido|la explicacion)$")


def medios124_voice(text, t):
    m = _S124.match(t)
    if m:
        name = (m.group(1) or "").strip()
        p = si124_pick(re.sub(r"^(?:de|del|que se llama|llamad[oa])\s+", "", name))
        if p:
            si124_go(p)
        else:
            J.reply(f"No encuentro {'una grabación que se llame «' + name + '»' if name else 'ningún video reciente'}. Arrástrala al chat y dime «quítale los silencios».", "VIDEO")
        return True
    m = _F124.match(t)
    if m:
        hits = AR.buscar(m.group(1), ar124_folders())
        ar124.update(hits=[h["path"] for h in hits], t=time.time())
        if not hits:
            J.reply("No encontré nada así en Escritorio, Documentos, Descargas, Imágenes ni Videos.", "ARCHIVOS")
        else:
            J.reply("Encontré: " + "; ".join(f"{i + 1}, {os.path.basename(h['path'])}" + (" (lo dice adentro)" if h["dentro"] else "") for i, h in enumerate(hits[:4])) +
                    ". Di «ábrelo»" + (" o «abre el segundo»." if len(hits) > 1 else "."), "ARCHIVOS")
        return True
    m = _O124.match(t)
    if m and ar124["hits"] and time.time() - ar124["t"] < 180 and not getattr(J._tl, "remote", False):
        i = {None: 0, "primero": 0, "segundo": 1, "tercero": 2, "cuarto": 3, "quinto": 4}[m.group(1)]
        if i >= len(ar124["hits"]):
            return False
        p = ar124["hits"][i]
        if os.path.exists(p) and hasattr(os, "startfile"):
            os.startfile(p)
            J.reply(f"Abro {os.path.basename(p)}.", "ARCHIVOS")
        else:
            J.reply(f"Está en {p}.", "ARCHIVOS")
        return True
    if ex124["g"]:
        if _EN124.match(t):
            ex124_tour((ex124["i"] + 1) % len(ex124["g"]["partes"]), 0)
            return True
        if _EP124.match(t):
            ex124_stop()
            J.reply("Paro. Di «sigue el recorrido» cuando quieras.", "EXPLICA")
            return True
        if _EC124.match(t):
            ex124_tour(ex124["i"], ex124["j"])
            return True
    m = _E124.match(text.strip(" ¿?.")) or _E2_124.match(text.strip(" ¿?."))
    if m:
        tema = m.group(1).strip(" .?¿")
        J.reply(f"Busco {tema} con imágenes…", "EXPLICA")

        def work():
            try:
                g = ex124_load(tema)
            except Exception as e:                      # noqa: BLE001
                J.notify(f"No pude abrir la enciclopedia: {str(e)[:120]}.", "EXPLICA")
                return
            if not g:
                J.notify(f"La enciclopedia no tiene nada claro sobre «{tema}». Pregúntamelo de otra forma.", "EXPLICA")
                return
            ex124_stop()
            ex124.update(g=g, i=0, j=0)
            J.open_window("/explica", g["titulo"])
            time.sleep(1.2)                             # que la ventana alcance a abrir
            ex124_tour()
        J.start_job(f"Explicación: {tema[:40]}", work, "explica")
        return True
    return False


__all__ = ["ar124", "ex124", "ar124_folders", "si124_pick", "si124_go", "ex124_state", "ex124_load", "ex124_stop", "ex124_tour", "ex124_page",
           "handle_explica124", "medios124_voice"]
