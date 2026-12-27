"""12.143: «dobla el video al español»: transcribe, traduce y narra con la voz de Jarvis ajustada a los tiempos. La lógica está en doblaje.py.

El original no se toca. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import wave

import animar
import archivosid as AR
import doblaje as DB
import perezoso
import silencios
from nucleo import J

CPD = perezoso.lazy("collagepinta", owner=sys.modules[__name__], gname="CPD")
db143 = {"busy": False, "stop": False, "pct": 0, "de": ""}
_O143D = "DOBLAJE"


def _video143(nombre):
    """El video que subiste con el clip o uno de tus carpetas. → (ruta, nombre) o None."""
    if nombre:
        for h in AR.buscar(nombre, J.ar124_folders(), 12):
            if h["path"].lower().endswith(silencios.VIDEO):
                return h["path"], os.path.basename(h["path"])
    it = J.md137_archivo("video")
    return (it["ruta"], it["nombre"]) if it and not nombre else None


def _para143():
    if db143["stop"] or J.alto124["on"]:
        raise RuntimeError("cancelado")


def db143_hace(ruta, nombre):
    """→ {"mp4", "frases", "idioma", "segundos", "rapidas"}. ValueError o RuntimeError con el motivo."""
    import numpy as np
    ff = animar.ffmpeg_exe()
    inf = silencios.info(ff, ruta)
    if not inf["video"] or not inf["audio"]:
        raise ValueError("ese video no tiene sonido para doblar" if inf["video"] else "ese archivo no es un video que yo pueda leer")
    if inf["secs"] > 45 * 60:
        raise ValueError("dura más de 45 minutos; recórtalo primero («recorta el video del 0:00 al 20:00»)")
    srt = J.subtitle_media({"ruta": ruta, "nombre": nombre}, lambda n, t: db143.update(pct=int(25 * n / t)), idioma="")[0]
    _para143()
    frs = DB.frases(DB.lee_srt(srt))
    if not frs:
        raise ValueError("no se oye ninguna voz")
    tr, idioma = {}, ""
    for i in range(0, len(frs), 30):
        _para143()
        lote = [(k + 1, (frs[k + 1][0] if k + 1 < len(frs) else frs[k][1] + 1) - frs[k][0], frs[k][2]) for k in range(i, min(len(frs), i + 30))]
        idi, x = DB.lee(J._extract_json(J.ai_chat([{"role": "user", "content": DB.prompt(lote)}], json_mode=True, max_tokens=6000)), lote)
        idioma = idioma or idi
        if idioma == "es":
            raise ValueError("ese video ya está en español")
        tr.update(x)
        db143["pct"] = 25 + int(15 * min(1, (i + 30) / len(frs)))
    tmp = tempfile.mkdtemp(prefix="jarvis_doblaje_")
    try:
        voces = []
        for k in range(len(frs)):
            _para143()
            x = np.zeros(0, np.float32)
            if tr.get(k + 1):
                src = J._synth(tr[k + 1], os.path.join(tmp, f"f{k}"))
                if src and os.path.exists(src):
                    x = CPD.lee_wav(animar.to_wav(src, os.path.join(tmp, f"f{k}_44.wav"), ff, DB.SR))
            voces.append(x)
            db143["pct"] = 40 + int(45 * (k + 1) / len(frs))
        if not any(len(x) for x in voces):
            raise RuntimeError("no hubo voz para narrar (falta internet o la voz del equipo)")
        plan = DB.acomoda(frs, [len(x) / DB.SR for x in voces], inf["secs"])
        out = np.zeros(int((inf["secs"] + 1) * DB.SR), np.float32)
        for k, (x, (a, v)) in enumerate(zip(voces, plan)):
            if not len(x):
                continue
            if v > 1.02:                                      # más rápida, sin cambiarle el tono
                p1, p2 = os.path.join(tmp, "a.wav"), os.path.join(tmp, "b.wav")
                _wav143(p1, x)
                subprocess.run([ff, "-y", "-loglevel", "error", "-i", p1, "-af", f"atempo={v:.3f}", "-ar", str(DB.SR), "-ac", "1", p2], check=True, capture_output=True, timeout=60, creationflags=animar._no_window())
                x = CPD.lee_wav(p2)
            i = int(a * DB.SR)
            x = x[:max(0, len(out) - i)]
            out[i:i + len(x)] += x / (float(np.abs(x).max()) + 1e-6) * .8 if len(x) else 0
        voz = os.path.join(tmp, "narracion.wav")
        _wav143(voz, out[:int(inf["secs"] * DB.SR)])
        _para143()
        carpeta = os.path.join(J.settings["output_dir"], "Videos doblados")
        os.makedirs(carpeta, exist_ok=True)
        dst = os.path.join(carpeta, animar.safe_name(os.path.splitext(nombre)[0]) + " (en español)" + time.strftime(" %H%M%S") + ".mp4")
        r = subprocess.run(DB.mezcla_cmd(ff, ruta, voz, dst), capture_output=True, timeout=1800, creationflags=animar._no_window())
        if r.returncode:                                      # un video que no cabe tal cual en un .mp4: se convierte
            c = DB.mezcla_cmd(ff, ruta, voz, dst)
            c[c.index("copy"):c.index("copy") + 1] = ["libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p"]
            r = subprocess.run(c, capture_output=True, timeout=7200, creationflags=animar._no_window())
        if r.returncode or not os.path.exists(dst):
            raise RuntimeError("no pude armar el video doblado")
        with open(os.path.splitext(dst)[0] + ".srt", "w", encoding="utf-8") as f:
            f.write("\n".join(f"{n}\n{animar.srt_time(a)} --> {animar.srt_time(a + max(.8, len(x) / DB.SR / v))}\n{tr[k + 1]}\n"
                              for n, (k, x, a, v) in enumerate(((k, x, a, v) for k, (x, (a, v)) in enumerate(zip(voces, plan)) if tr.get(k + 1)), 1)))
        return {"mp4": dst, "frases": len(frs), "idioma": idioma, "segundos": inf["secs"], "rapidas": sum(v >= DB.MAX_VEL - .01 for _, v in plan)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _wav143(path, x):
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(DB.SR)
        f.writeframes((x.clip(-1, 1) * 32767).astype("<i2").tobytes())


def db143_stop():
    if not db143["busy"]:
        return False
    db143["stop"] = True
    return True


def doblaje143_voice(text, t):
    n = DB.norm(t)
    if db143["busy"] and n in ("cancela el doblaje", "para el doblaje", "deten el doblaje"):
        db143_stop()
        J.reply("Cancelo el doblaje.", _O143D)
        return True
    if db143["busy"] and n in ("como va el doblaje", "cuanto le falta al doblaje"):
        J.reply(f"Voy en el {db143['pct']} % de «{db143['de']}».", _O143D)
        return True
    q = DB.orden(t)
    if q is None:
        return False
    if db143["busy"]:
        J.reply(f"Estoy doblando «{db143['de']}» (va en el {db143['pct']} %). Te aviso y seguimos con ese.", _O143D)
        return True
    if J.state.get("ai") != "ok":
        J.reply("Para traducir el video necesito la IA conectada.", _O143D)
        return True
    v = _video143(q)
    if not v:
        J.reply(f"No encontré un video que se llame «{q}». Súbelo con el clip y dime «dobla el video»." if q else "Sube primero el video con el clip y repíteme «dobla el video al español».", _O143D)
        return True
    J.reply(f"Doblo «{v[1]}» al español con mi voz. Tarda más o menos lo que dura el video; te aviso.", _O143D)

    def work():
        db143.update(busy=True, stop=False, pct=0, de=v[1])
        try:
            r = db143_hace(*v)
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), _O143D)
            return
        except Exception as e:                               # noqa: BLE001
            J.notify("Cancelé el doblaje." if db143["stop"] else f"No pude doblar «{v[1]}»: {str(e)[:170]}.", _O143D)
            return
        finally:
            db143["busy"] = False
        J.generated_files.add(r["mp4"])
        J.video_job["last"] = J.share_video(r["mp4"], os.path.splitext(v[1])[0])
        J.ar124.update(hits=[r["mp4"]], t=time.time())
        J._open_doc(r["mp4"])
        J.notify(f"Listo: «{v[1]}» quedó en español, con {r['frases']} frases y subtítulos. Está en Videos doblados; el original sigue igual." +
                 (" En algunas partes hablo rápido porque el original va muy seguido." if r["rapidas"] > r["frases"] * .2 else "") + " Es una traducción automática: revísalo antes de ponerlo en clase.", _O143D)
    J.start_job("Doblando el video", work, "doblaje")
    return True


__all__ = ["db143", "db143_hace", "db143_stop", "doblaje143_voice"]
