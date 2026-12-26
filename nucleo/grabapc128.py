"""12.128: «graba la reunión»: el sonido del PC (Meet, Zoom, Teams…) y tu micrófono, y al terminar el acta con acuerdos y tareas.

Nada empieza hasta que confirmas que avisaste a los presentes. Se ve en el HUD todo el tiempo, con su botón para parar. El audio se
guarda en tu PC mientras se hace el acta y después se borra. «Graba la reunión solo en mi PC» transcribe con Whisper, sin internet.
La lógica está en reunionpc.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import subprocess
import threading
import time

import aprobaciones
import reunionpc as RP
from nucleo import J

gr128 = {"on": False, "t": 0.0, "base": "", "local": False, "acta": True, "oido": 0.0, "stop": None, "hilos": [], "pistas": {}, "fallas": [], "abrir": None}
_gr_lock128 = threading.RLock()


def gr128_dir():
    d = os.path.join(J.CONFIG_DIR, "grabaciones")
    os.makedirs(d, exist_ok=True)
    return d


class _Fuente128:
    """Una entrada de sonido de Windows: lo que suena por los parlantes («pc») o el micrófono («mic»)."""
    def __init__(self, cual):
        import soundcard as sc
        if cual == "pc":
            self.m = sc.get_microphone(id=str(sc.default_speaker().id), include_loopback=True)
        else:
            self.m = sc.default_microphone()

    def __enter__(self):
        self.r = self.m.recorder(samplerate=RP.RATE, channels=1, blocksize=1600)
        self.r.__enter__()
        return self

    def __exit__(self, *a):
        return self.r.__exit__(*a)

    def read(self):
        import numpy as np
        x = self.r.record(numframes=RP.RATE // 4)
        return (np.clip(x[:, 0], -1, 1) * 32767).astype("<i2").tobytes()


def _gr_track128(cual, path, stop):
    """Graba una entrada hasta que se pare. Si cambias de audífonos o de parlante, vuelve a abrirla y rellena el hueco con silencio."""
    if J.IS_WIN:
        try:
            import ctypes
            ctypes.windll.ole32.CoInitializeEx(None, 0)
        except Exception:                               # noqa: BLE001
            pass
    t0, escrito, fallos = time.time(), 0, 0
    with open(path, "wb") as f:
        while not stop.is_set():
            try:
                with (gr128["abrir"] or _Fuente128)(cual) as src:
                    falta = int((time.time() - t0) * RP.RATE) * 2 - escrito
                    if falta > RP.RATE:                 # más de medio segundo sin grabar: las dos pistas siguen parejas
                        while falta > 0:
                            k = min(falta, 1 << 20)
                            f.write(b"\0" * k)
                            escrito, falta = escrito + k, falta - k
                    while not stop.is_set():
                        b = src.read()
                        f.write(b)
                        escrito, fallos = escrito + len(b), 0
                        if RP.pico(b) > 0.012:
                            gr128["oido"] = time.time()
            except Exception as e:                      # noqa: BLE001
                fallos += 1
                if fallos == 1:
                    J.log_terminal(f"Grabación ({'sonido del PC' if cual == 'pc' else 'micrófono'}): {e}", "AVISO")
                if fallos >= 8:
                    gr128["fallas"].append(cual)
                    return
                stop.wait(1.0)


def gr128_jobs():
    if not gr128["on"]:
        return []
    return [{"t": "Grabando la reunión", "s": int(time.time() - gr128["t"]), "parar": "Terminar", "paso": "Solo en este PC" if gr128["local"] else "El sonido del PC y tu micrófono"}]


def gr128_start(local=False, acta=True):
    """→ "" o por qué no se pudo."""
    with _gr_lock128:
        if gr128["on"]:
            return "ya estoy grabando"
        stop = threading.Event()
        base = time.strftime("Reunión %Y-%m-%d %H.%M.%S")
        pistas = {c: os.path.join(gr128_dir(), f"{base}.{c}.pcm") for c in ("pc", "mic")}
        gr128.update(on=True, t=time.time(), oido=time.time(), base=base, local=local, acta=acta, stop=stop, pistas=pistas, fallas=[])
        gr128["hilos"] = [threading.Thread(target=_gr_track128, args=(c, p, stop), daemon=True, name=f"graba-{c}") for c, p in pistas.items()]
        for h in gr128["hilos"]:
            h.start()
    threading.Thread(target=_gr_watch128, args=(stop,), daemon=True, name="graba-vigila").start()
    aprobaciones.log("hecha", texto=f"Empecé a grabar «{base}»")
    J._emit_jobs()
    return ""


def _gr_watch128(stop):
    avisado = False
    while not stop.wait(2.0):
        now = time.time()
        if not avisado and gr128["fallas"]:
            avisado = True
            if len(set(gr128["fallas"])) == 2:
                gr128_stop(acta=False, tira=True)
                J.notify("No pude grabar: Windows no me dejó usar ni el sonido del PC ni el micrófono.", "GRABACIÓN")
                return
            J.notify("Ojo: no puedo grabar " + ("el sonido del PC; solo se oye tu micrófono." if gr128["fallas"][0] == "pc" else "tu micrófono; solo se oye a los demás."), "GRABACIÓN")
        if now - gr128["t"] > RP.MAX_SEG or now - gr128["oido"] > RP.SILENCIO_SEG:
            why = "llegó a tres horas" if now - gr128["t"] > RP.MAX_SEG else "llevaba quince minutos en silencio"
            gr128_stop()
            J.notify(f"Terminé la grabación porque {why}. Hago el acta.", "GRABACIÓN")
            return


def _gr_join128(base, pistas):
    """Junta las pistas en un .mp3 y borra las crudas. → ruta"""
    ps = [p for p in pistas if os.path.exists(p) and os.path.getsize(p) > RP.RATE]
    if not ps:
        raise ValueError("no quedó nada grabado")
    ff = J._ffmpeg()
    if not ff:
        raise ValueError("falta el componente de audio (ffmpeg): vuelve a ejecutar instalar.bat")
    out = os.path.join(gr128_dir(), base + ".mp3")
    r = subprocess.run(RP.mezcla_cmd(ff, ps, out), capture_output=True, stdin=subprocess.DEVNULL, timeout=1800, creationflags=0x08000000 if J.IS_WIN else 0)
    if r.returncode != 0 or not os.path.exists(out):
        raise ValueError("no pude armar el audio: " + r.stderr.decode("utf-8", "replace").strip()[-150:])
    for p in pistas:
        try:
            os.remove(p)
        except OSError:
            pass
    return out


def gr128_acta(path, acta=True, local=False, nombre=""):
    """Transcribe y saca el acta. El audio se borra solo si salió bien. → ruta del documento o ''."""
    nombre = nombre or os.path.basename(path)
    J._tl.tr_local = local
    try:
        if local and acta and not J._is_local_ai(J._ai_cfg()):
            acta = False                                # el acta la haría una IA de internet: con «solo en mi PC» queda la transcripción
            J.log_terminal("«Solo en mi PC»: dejo la transcripción, porque el acta la haría una IA de internet.", "GRABACIÓN")
        dst = J.media_run({"nombre": nombre, "ruta": path, "tipo": "audio"}, with_minutes=acta)
    except Exception as e:                              # noqa: BLE001
        if isinstance(e, ValueError) and "no se oye ninguna voz" in str(e):
            os.remove(path)
            J.notify("En la grabación no se oye ninguna voz, así que la borré.", "GRABACIÓN")
            return ""
        J.notify(f"No pude sacar el acta: {getattr(e, 'why', '') or e}. Guardé el audio en este PC; cuando quieras di «reintenta la grabación» o «borra la grabación».", "GRABACIÓN")
        return ""
    finally:
        J._tl.tr_local = False
    if not J.settings.get("meeting_keep_audio", False):
        try:
            os.remove(path)
        except OSError:
            pass
    return dst or ""


def gr128_stop(acta=True, tira=False):
    """Para de grabar. acta=True: sigue con el acta. tira=True: borra lo grabado. → segundos grabados (0 si no estaba grabando)."""
    with _gr_lock128:
        if not gr128["on"]:
            return 0
        gr128["on"] = False
        gr128["stop"].set()
        seg, base, pistas, local, quiere = time.time() - gr128["t"], gr128["base"], list(gr128["pistas"].values()), gr128["local"], gr128["acta"]
        hilos = list(gr128["hilos"])
    J._emit_jobs()
    aprobaciones.log("hecha", texto=f"Terminé de grabar «{base}» ({RP.dura(seg)})")

    def cierra():
        for h in hilos:
            h.join(6)
        if tira:
            for p in pistas:
                try:
                    os.remove(p)
                except OSError:
                    pass
            return
        if not acta:                                    # parada de emergencia: queda guardada, sin mandar nada a internet
            return
        try:
            mp3 = _gr_join128(base, pistas)
        except Exception as e:                          # noqa: BLE001
            J.notify(f"No pude guardar la grabación: {e}.", "GRABACIÓN")
            return
        gr128_acta(mp3, quiere, local, base + ".mp3")
    if tira or not acta:
        threading.Thread(target=cierra, daemon=True, name="graba-cierra").start()
    else:
        J.start_job("Haciendo el acta de la reunión" if quiere else "Transcribiendo la reunión", cierra, "acta")
    return seg


def gr128_retry():
    """Lo que quedó sin acta (sin internet, o se apagó el PC a mitad)."""
    crudas, listas = RP.pendientes(gr128_dir())
    if gr128["on"]:
        crudas = [c for c in crudas if c[0] != gr128["base"]]
    if not crudas and not listas:
        return False

    def work():
        for base, ps in crudas:
            try:
                listas.append(_gr_join128(base, ps))
            except Exception as e:                      # noqa: BLE001
                J.notify(f"No pude recuperar «{base}»: {e}.", "GRABACIÓN")
        for p in listas:
            gr128_acta(p)
    J.start_job("Haciendo el acta de la grabación", work, "acta")
    return True


def gr128_wipe():
    n = 0
    for f in os.listdir(gr128_dir()):
        p = os.path.join(gr128_dir(), f)
        if f.endswith((".pcm", ".mp3")) and not (gr128["on"] and p in gr128["pistas"].values()):
            os.remove(p)
            n += 1
    return n


def grabapc128_voice(text, t):
    o = RP.orden(t)
    if not o:
        return False
    if o[0] == "reintenta" and not any(RP.pendientes(gr128_dir())):
        return False
    if o[0] == "para" and not gr128["on"]:
        return False
    if getattr(J._tl, "encargo", None) is not None or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea") or (getattr(J._tl, "remote", False) and o[0] == "graba"):
        J.reply("Para grabar tienes que estar frente al computador.", "GRABACIÓN")
        return True
    if o[0] == "estado":
        J.reply(f"Sí, llevo {RP.dura(time.time() - gr128['t'])} grabando." if gr128["on"] else "No, no estoy grabando.", "GRABACIÓN")
    elif o[0] == "para":
        seg = gr128_stop()
        J.reply(f"Paré la grabación, de {RP.dura(seg)}. " + ("Hago el acta y te aviso." if gr128["acta"] else "La paso a texto y te aviso."), "GRABACIÓN")
    elif o[0] == "descarta":
        seg = gr128_stop(acta=False, tira=True)
        n = 0 if seg else gr128_wipe()
        J.reply("Borré la grabación." if seg or n else "No hay ninguna grabación guardada.", "GRABACIÓN")
    elif o[0] == "reintenta":
        gr128_retry()
        J.reply("Lo intento otra vez y te aviso.", "GRABACIÓN")
    else:
        if gr128["on"]:
            J.reply("Ya estoy grabando. Di «termina la grabación» cuando acabe.", "GRABACIÓN")
            return True
        if gr128["abrir"] is None:
            if not J.IS_WIN:
                J.reply("Grabar el sonido del PC solo funciona en Windows.", "GRABACIÓN")
                return True
            try:
                __import__("soundcard")
            except Exception:                           # noqa: BLE001
                J.reply("Falta un componente (soundcard): ejecuta instalar.bat o reinstala la última versión.", "GRABACIÓN")
                return True
        local, acta = o[1]["local"], o[1]["acta"]
        donde = ("La transcripción se hace en este PC, con Whisper." if local else "Para el acta, el audio se envía a Google (Gemini)." if J._gemini_for_stt() else "La transcripción se hace en este PC, si tienes Whisper.")

        def ok():
            why = gr128_start(local, acta)
            J.notify(f"No empecé: {why}." if why else "Estoy grabando. Al acabar di «termina la grabación».", "GRABACIÓN")
        J.request_approval("grabar", "Grabar la reunión", f"{donde} Si hay menores de edad, hace falta la autorización del colegio y de las familias.", on_ok=ok,
                           on_no=lambda: J.reply("Vale, no grabo.", "GRABACIÓN"), ttl=300,
                           say=f"Antes de grabar, avísales a los presentes. {donde} ¿Ya les avisaste y están de acuerdo? Di «sí» para empezar o «no».")
    return True


@J.socketio.on("reunion_parar")
def handle_reunion_parar(data=None):
    return {"ok": bool(gr128_stop())}


def grabapc128_start():
    crudas, listas = RP.pendientes(gr128_dir())
    if crudas or listas:
        n = len(crudas) + len(listas)
        J.notice_add(f"Hay {n} grabaci{'ón' if n == 1 else 'ones'} sin acta. Di «reintenta la grabación» o «borra la grabación».", "aviso", "GRABACIÓN")


__all__ = ["gr128", "gr128_dir", "gr128_jobs", "gr128_start", "gr128_stop", "gr128_acta", "gr128_retry", "gr128_wipe", "grabapc128_voice", "handle_reunion_parar", "grabapc128_start"]
