"""12.143: «graba un tutorial»: Jarvis graba la pantalla y tu voz; al terminar quita las pausas, se acerca donde hiciste clic, pone subtítulos y deja el QR.

Todo se graba y se edita en este equipo. La lógica está en tutorial.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import shutil
import subprocess
import tempfile
import threading
import time
import wave

import animar
import silencios
import tutorial as TU
from nucleo import J

tu143 = {"on": False, "busy": False, "tema": "", "t0": 0.0, "stop": None, "tmp": "", "clics": [], "vivo": None, "pct": 0, "fuente": None, "ult": ""}
_O143T = "TUTORIAL"
SR143 = 44100


class Captura143:
    """La pantalla, el micrófono y el ratón de verdad (Windows)."""

    def tam(self):
        import ctypes
        from ctypes import wintypes as W

        class DM(ctypes.Structure):
            _fields_ = [("a", ctypes.c_wchar * 32), ("b", W.WORD * 4), ("c", W.DWORD), ("d", ctypes.c_byte * 16), ("e", ctypes.c_short * 5), ("f", ctypes.c_wchar * 32), ("g", W.WORD), ("bpp", W.DWORD), ("w", W.DWORD), ("h", W.DWORD),
                        ("resto", ctypes.c_byte * 40)]
        m = DM()
        m.b[2] = ctypes.sizeof(DM)
        if ctypes.windll.user32.EnumDisplaySettingsW(None, -1, ctypes.byref(m)) and m.w > 300 and m.h > 200:
            return int(m.w), int(m.h)                         # el tamaño real, aunque Windows esté al 125 o 150 %
        return tuple(J.skills.pyautogui.size())

    def video(self, salida):
        ff = animar.ffmpeg_exe()
        w, h = self.tam()
        return subprocess.Popen(TU.comando(ff, w // 2 * 2, h // 2 * 2, salida), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=animar._no_window())

    def raton(self):
        """→ (¿botón izquierdo apretado?, (x, y) de 0 a 1)."""
        import ctypes
        from ctypes import wintypes as W
        u, p = ctypes.windll.user32, W.POINT()
        u.GetCursorPos(ctypes.byref(p))
        w, h = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        x, y = p.x / w, p.y / h
        return bool(u.GetAsyncKeyState(1) & 0x8000), (x, y) if 0 <= x <= 1 and 0 <= y <= 1 else None      # en otra pantalla no cuenta

    def voz(self, path, stop):
        """Graba el micrófono hasta que se pare. → cuándo terminó, o 0 si no hubo micrófono."""
        import numpy as np
        import soundcard as sc
        try:
            import ctypes
            ctypes.windll.ole32.CoInitializeEx(None, 0)
        except Exception:                                    # noqa: BLE001
            pass
        with wave.open(path, "wb") as f, sc.default_microphone().recorder(samplerate=SR143, channels=1, blocksize=2048) as r:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(SR143)
            while not stop.is_set():
                f.writeframes((np.clip(r.record(numframes=SR143 // 10)[:, 0], -1, 1) * 32767).astype("<i2").tobytes())
        return time.time()


def tu143_jobs():
    return [{"t": f"Grabando la pantalla: {tu143['tema'] or 'tutorial'}", "s": int(time.time() - tu143["t0"]), "paso": "Di «termina el tutorial»"}] if tu143["on"] else []


def _graba143():
    f, stop, tmp = tu143["fuente"] or Captura143(), tu143["stop"], tu143["tmp"]
    t = time.time()
    while time.time() - t < 9 and (time.time() - t < 1.2 or J.state.get("mode") == "speaking") and not stop.is_set():
        time.sleep(0.1)                                      # que no quede grabado mi «listo, grabo»
    if stop.is_set():
        return
    fin = {"voz": 0.0}

    def voz():
        try:
            fin["voz"] = f.voz(os.path.join(tmp, "voz.wav"), stop)
        except Exception as e:                               # noqa: BLE001
            J.log_terminal(f"Tutorial: no pude usar el micrófono ({str(e)[:90]}); sigo solo con la pantalla.", "AVISO")
    try:
        p = f.video(os.path.join(tmp, "pantalla.mkv"))
    except Exception as e:                                   # noqa: BLE001
        tu143["on"] = False
        J.notify(f"No pude grabar la pantalla: {str(e)[:120]}.", _O143T)
        return
    tu143.update(vivo=p, t0=time.time())
    th = threading.Thread(target=voz, daemon=True, name="tutorial-voz")
    th.start()
    antes, ult = False, None
    while not stop.is_set():
        if p.poll() is not None:
            stop.set()
            tu143["on"] = False
            J.notify("Se cortó la grabación de la pantalla. Vuelve a decirme «graba un tutorial».", _O143T)
            break
        if time.time() - tu143["t0"] > TU.MAX_MIN * 60:
            J.notify(f"El tutorial llegó a {TU.MAX_MIN} minutos, así que lo termino.", _O143T)
            tu143_termina()
            break
        try:
            ya, pos = f.raton()
        except Exception:                                    # noqa: BLE001
            ya, pos = False, None
        now = time.time()
        if TU.reloj_clic(antes, ya, now, pos, ult):
            ult = (now, *pos)
            tu143["clics"].append(ult)
        antes = ya
        time.sleep(0.016)
    tu143["fin"] = time.time()
    try:
        p.stdin.write(b"q")
        p.stdin.close()
        p.wait(15)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        p.kill()
        p.wait()
    th.join(5)
    tu143["finvoz"] = fin["voz"]


def tu143_empieza(tema):
    tu143.update(on=True, tema=tema, t0=time.time(), stop=threading.Event(), tmp=tempfile.mkdtemp(prefix="jarvis_tutorial_"), clics=[], vivo=None, fin=0.0, finvoz=0.0)
    tu143["th"] = threading.Thread(target=_graba143, daemon=True, name="tutorial")
    tu143["th"].start()
    J.socketio.emit("tutorial", {"on": True})


def tu143_corta():
    """Para la grabación y la descarta (parada de emergencia, «cancela el tutorial»)."""
    if not tu143["on"]:
        return False
    tu143["on"] = False
    tu143["stop"].set()
    J.socketio.emit("tutorial", {"on": False})
    th, tmp = tu143["th"], tu143["tmp"]

    def limpia():
        if th is not threading.current_thread():
            th.join(25)
        shutil.rmtree(tmp, ignore_errors=True)
    threading.Thread(target=limpia, daemon=True).start()
    return True


def tu143_edita(tmp, tema, clics, fin, finvoz):
    """De lo grabado al tutorial terminado. → {"mp4", "srt", "segundos", "antes", "zooms", "voz"}."""
    ff = animar.ffmpeg_exe()
    pant, wav = os.path.join(tmp, "pantalla.mkv"), os.path.join(tmp, "voz.wav")
    dura = silencios.info(ff, pant)["secs"] if os.path.exists(pant) else 0
    if dura < 1:
        raise RuntimeError("no quedó nada grabado de la pantalla")
    hasta, voz = dura, ""
    if finvoz and os.path.exists(wav) and os.path.getsize(wav) > SR143:
        import numpy as np
        with wave.open(wav, "rb") as f:
            x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
        falta = dura - (len(x) / SR143) - (fin - finvoz)      # las dos terminan a la vez: se cuadran por el final
        x = np.concatenate([np.zeros(int(falta * SR143), np.float32), x]) if falta > 0 else x[int(-falta * SR143):]
        if float(np.abs(x).max()) > .01:
            hasta = min(dura, TU.fin_util(x, SR143))
            voz = os.path.join(tmp, "voz_lista.wav")
            with wave.open(voz, "wb") as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(SR143)
                f.writeframes((x[:int(hasta * SR143)] * 32767).astype("<i2").tobytes())
    base = fin - dura                                         # a qué hora empezó el video
    cs = [(t - base, x, y) for t, x, y in clics if 0 <= t - base <= hasta - .3]
    nombre = animar.safe_name(TU.titulo(tema)) + time.strftime(" %Y-%m-%d %H%M")
    carpeta = os.path.join(J.settings["output_dir"], "Tutoriales")
    os.makedirs(carpeta, exist_ok=True)
    crudo, out = os.path.join(tmp, nombre + ".mp4"), os.path.join(carpeta, nombre + ".mp4")
    TU.edita(ff, pant, voz, crudo, cs, hasta, progreso=lambda q: tu143.update(pct=int(70 * q)))
    final = crudo
    if voz:
        r = silencios.cortar(ff, crudo, pausa=1.1)
        final = r["out"] if r["ok"] else crudo
    tu143["pct"] = 80
    shutil.move(final, out)
    srt = ""
    if voz:
        try:
            body = J.subtitle_media({"ruta": out, "nombre": nombre})[0]
            srt = os.path.splitext(out)[0] + ".srt"
            with open(srt, "w", encoding="utf-8") as f:
                f.write(body)
        except Exception as e:                               # noqa: BLE001  (sin subtítulos el video igual sirve)
            J.log_terminal(f"Tutorial: sin subtítulos ({str(getattr(e, 'why', e))[:100]}).", "AVISO")
    return {"mp4": out, "srt": srt, "segundos": silencios.info(ff, out)["secs"], "antes": dura, "zooms": len(TU.tramos(cs)), "voz": bool(voz)}


def tu143_termina():
    if not tu143["on"]:
        return False
    tu143.update(on=False, busy=True, pct=0)
    tu143["stop"].set()
    J.socketio.emit("tutorial", {"on": False})
    th, tmp, tema = tu143["th"], tu143["tmp"], tu143["tema"]

    def work():
        try:
            if th is not threading.current_thread():
                th.join(30)
            r = tu143_edita(tmp, tema, list(tu143["clics"]), tu143["fin"], tu143["finvoz"])
        except Exception as e:                               # noqa: BLE001
            J.note_error(_O143T, e)
            J.notify(f"No pude armar el tutorial: {str(e)[:160]}.", _O143T)
            return
        finally:
            tu143["busy"] = False
            shutil.rmtree(tmp, ignore_errors=True)
        J.generated_files.add(r["mp4"])
        J.video_job["last"] = J.share_video(r["mp4"], TU.titulo(tema))
        J.ar124.update(hits=[r["mp4"]], t=time.time())
        J._open_doc(r["mp4"])
        q = r["antes"] - r["segundos"]
        J.notify(f"Listo el tutorial: {silencios.dura(r['segundos'])}" + (f", sin {silencios.dura(q)} de pausas" if q > 2 else "") + (f", con {r['zooms']} acercamientos" if r["zooms"] else "") + (" y subtítulos" if r["srt"] else "") +
                 ("" if r["voz"] else ". No oí tu micrófono, así que quedó sin voz") + ". Quedó en Tutoriales. Di «muestra el QR del video» para que lo vean en el celular.", _O143T)
    J.start_job("Editando el tutorial", work, "tutorial")
    return True


def tutorial143_voice(text, t):
    o = TU.orden(t)
    if not o:
        return False
    if o[0] != "graba" and not tu143["on"]:
        if o[0] == "termina" and tu143["busy"]:
            J.reply(f"Ya lo estoy editando (va en el {tu143['pct']} %).", _O143T)
            return True
        return False
    if o[0] == "cancela":
        tu143_corta()
        J.reply("Listo, paré y borré esa grabación.", _O143T)
        return True
    if o[0] == "termina":
        tu143_termina()
        J.reply("Listo, paré. Quito las pausas, acerco los clics y pongo los subtítulos; te aviso.", _O143T)
        return True
    if getattr(J._tl, "remote", False):
        J.reply("Para grabar la pantalla tienes que estar frente al computador.", _O143T)
        return True
    if tu143["on"] or tu143["busy"]:
        J.reply("Ya estoy grabando. Di «termina el tutorial» cuando acabes." if tu143["on"] else f"Estoy editando el anterior (va en el {tu143['pct']} %). Apenas termine empezamos otro.", _O143T)
        return True
    if not J.IS_WIN and tu143["fuente"] is None:
        J.reply("Grabar la pantalla solo funciona en Windows.", _O143T)
        return True
    if not animar.ffmpeg_exe():
        J.reply("Falta el componente de video (imageio-ffmpeg): ejecuta instalar.bat o reinstala la última versión.", _O143T)
        return True
    J.reply("Grabo tu pantalla y tu voz apenas termine de hablar. Haz una pausa y di «Jarvis, termina el tutorial» al final. Ojo: sale todo lo que se vea en la pantalla.", _O143T)
    tu143_empieza(_tema143(text, o[1]))
    return True


def _tema143(text, q):
    from collage import _tal_cual
    return _tal_cual(text, q)


__all__ = ["tu143", "Captura143", "tu143_jobs", "tu143_empieza", "tu143_corta", "tu143_edita", "tu143_termina", "tutorial143_voice"]
