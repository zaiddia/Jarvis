"""12.143: «haz un pódcast con ambiente sobre la Expedición Botánica para 8B»: personajes con voces distintas, el sonido del lugar, efectos y música.

Los sonidos se fabrican en este equipo (ambiente.py); las voces son las de Edge. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import asyncio
import concurrent.futures
import json
import os
import secrets
import shutil
import subprocess
import tempfile
import time
import wave

import ambiente as AB
import animar
import aula
import guiaviva
import silencios
from nucleo import J
from nucleo import collage140 as C140

am143 = {"busy": False, "stop": False, "pct": 0, "voz": None}
_O143A = "PODCAST"


def _voz143(texto, p, dst):
    """Una línea con la voz de su personaje, en mp3."""
    for k in range(3):                                       # el servicio de voces a veces corta: se reintenta
        try:
            asyncio.run(J.edge_tts.Communicate(texto, p["voz"], rate=f"{p['ritmo']:+d}%", pitch=f"{p['tono']:+d}Hz").save(dst))
            return dst
        except Exception:                                    # noqa: BLE001
            if k == 2 or am143["stop"]:
                raise
            time.sleep(1 + k)


def _onda143(path):
    import numpy as np
    with wave.open(path, "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    k = np.where(np.abs(x) > max(.006, float(np.abs(x).max()) * .02))[0] if len(x) else []
    return x[max(0, k[0] - 600):k[-1] + 2200] if len(k) else x[:0]


def am143_graba(g, salida):
    """El guion validado a un MP3 estéreo. → segundos."""
    ff, tmp = animar.ffmpeg_exe(), tempfile.mkdtemp(prefix="jarvis_ambiente_")
    ls = [x for e in g["escenas"] for x in e["lineas"]]
    try:
        def una(k):
            if am143["stop"] or J.alto124["on"]:
                raise RuntimeError("cancelado")
            src = (am143["voz"] or _voz143)(ls[k]["texto"], ls[k]["p"], os.path.join(tmp, f"l{k}.mp3"))
            x = _onda143(animar.to_wav(src, os.path.join(tmp, f"l{k}_44.wav"), ff, AB.SR))
            am143["pct"] += 70 / len(ls)
            return x
        with concurrent.futures.ThreadPoolExecutor(3) as ex:
            voces = list(ex.map(una, range(len(ls))))
        if sum(bool(len(v)) for v in voces) < len(ls):
            raise RuntimeError("faltó la voz de algunas líneas")
        x, segs = AB.monta(g, voces)
        am143["pct"] = 92
        wav = os.path.join(tmp, "todo.wav")
        with wave.open(wav, "wb") as f:
            f.setnchannels(2)
            f.setsampwidth(2)
            f.setframerate(AB.SR)
            f.writeframes(x.tobytes())
        r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "128k", "-metadata", "title=" + g["titulo"], "-metadata", "artist=Jarvis", salida], capture_output=True, timeout=600, creationflags=animar._no_window())
        if r.returncode or not os.path.exists(salida):
            raise RuntimeError("no pude guardar el MP3")
        return segs
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def am143_stop():
    if not am143["busy"]:
        return False
    am143["stop"] = True
    return True


def ambiente143_voice(text, t):
    n = AB.norm(t)
    if am143["busy"] and n in ("cancela el podcast", "para el podcast", "cancela la radionovela"):
        am143_stop()
        J.reply("Cancelo el pódcast.", _O143A)
        return True
    if am143["busy"] and n in ("como va el podcast", "como va la radionovela"):
        J.reply(f"Va en el {int(am143['pct'])} %.", _O143A)
        return True
    o = AB.orden(t)
    if not o:
        return False
    if am143["busy"]:
        J.reply(f"Estoy grabando otro (va en el {int(am143['pct'])} %). Te aviso al terminar.", _O143A)
        return True
    if J.state.get("ai") != "ok":
        J.reply("Para el guion necesito la IA conectada.", _O143A)
        return True
    if am143["voz"] is None and (J.edge_tts is None or J.is_offline()):
        J.reply("Para las voces de los personajes necesito internet.", _O143A)
        return True
    if not animar.ffmpeg_exe():
        J.reply("Falta el componente de audio (imageio-ffmpeg): ejecuta instalar.bat o reinstala la última versión.", _O143A)
        return True
    from collage import _tal_cual
    tema = _tal_cual(text, o["tema"])
    curso = (J._resolve_course(o["grado"]) or o["grado"]) if o["grado"] else aula.data.get("activo", "")
    J.reply(f"Escribo y grabo el pódcast sobre «{tema}» con personajes, ambiente y música. Te aviso en unos minutos.", _O143A)

    def work():
        am143.update(busy=True, stop=False, pct=5)
        try:
            gr = aula.grade_of(curso) if curso else None
            fu = None if J.is_offline() else C140.cg140_fuente(tema)
            g = AB.limpia(J._extract_json(J.ai_chat([{"role": "user", "content": AB.prompt(tema, gr or "", fu["texto"] if fu else "")}], json_mode=True, max_tokens=7000)))
            am143["pct"] = 22
            path = guiaviva.podcast_path(J.settings["output_dir"], (curso or "").replace(" · ", " "), g["titulo"])
            base, k = path[:-4], 2
            while os.path.exists(path):
                path, k = f"{base} ({k}).mp3", k + 1
            segs = am143_graba(g, path)
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), _O143A)
            return
        except (ValueError, RuntimeError, OSError, json.JSONDecodeError) as e:
            J.notify("Cancelé el pódcast." if am143["stop"] else f"No pude hacer el pódcast: {str(e)[:160]}.", _O143A)
            return
        except Exception as e:                               # noqa: BLE001  (el servicio de voces)
            J.log_terminal(f"Pódcast: {e}", "AVISO")
            J.notify("Cancelé el pódcast." if am143["stop"] else "Escribí el guion, pero el servicio de voces no respondió. Inténtalo en unos minutos.", _O143A)
            return
        finally:
            am143["busy"] = False
        ls = AB.lineas(g) + ([{"quien": "Fuente", "texto": f"«{fu['titulo']}», Wikipedia en español (CC BY-SA 4.0)"}] if fu else [])
        code = secrets.token_urlsafe(5)
        guiaviva.data["podcasts"][code] = {"titulo": g["titulo"], "curso": curso or "", "tema": tema, "guion": {"titulo": g["titulo"], "lineas": ls}, "mp3": path, "creado": time.strftime("%Y-%m-%d %H:%M")}
        guiaviva.save()
        J.generated_files.add(path)
        J.ar124.update(hits=[path], t=time.time())
        qr = bool(J.mobile.get("server"))
        if qr:
            J._open_projector()
            J.socketio.emit("ticket", {"open": True, "url": J._lan(f"/a/{code}"), "qr": "/podcast-qr.png?c=" + code, "tipo": "podcast", "tema": f"🎧 {g['titulo']}", "n": 0})
        J._open_doc(path)
        J.notify(f"Listo el pódcast «{g['titulo']}», de {silencios.dura(segs)}. Suena mejor con audífonos." + (" El QR está en el proyector." if qr else "") + " Quedó en Podcasts. Óyelo antes de ponerlo en clase, porque el guion lo escribió la IA.", _O143A)
    J.start_job("Grabando el pódcast con ambiente", work, "podcast-ambiente")
    return True


__all__ = ["am143", "am143_graba", "am143_stop", "ambiente143_voice"]
