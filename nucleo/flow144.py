"""12.144: «lleva la película a Flow»: Jarvis abre tu proyecto, copia la instrucción de cada escena, recoge los clips que descargas y arma la película.

Tú pegas, generas y descargas con tu cuenta; Jarvis no entra a ella ni pulsa nada en la página. La lógica está en flowcine.py.
Desde la 12.148 hace lo mismo con Meta AI (Vibes) y Qwen Chat. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import shutil
import threading
import time

import animar
import cine
import flowcine as FL
import skills
from nucleo import J

fl144 = {"on": False, "folder": "", "g": None, "n": 0, "salta": set(), "ult": None, "sitio": "flow", "t": 0.0, "id": 0}
_O144 = "FLOW"
_ESPERA144 = 60 * 60
_lock144 = threading.RLock()


def fl144_descargas():
    """La carpeta de descargas de verdad (aunque la hayas movido a otro disco)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            p = os.path.expandvars(winreg.QueryValueEx(k, "{374DE290-123F-4565-9164-39C4925E467B}")[0])
            if os.path.isdir(p):
                return p
    except (ImportError, OSError):
        pass
    return os.path.join(os.path.expanduser("~"), "Downloads")


def _mira144():
    d, out = fl144_descargas(), {}
    try:
        for e in os.scandir(d):
            if e.is_file() and e.name.lower().endswith(cine.CLIP_EXT):
                s = e.stat()
                out[e.path] = (s.st_size, s.st_mtime)
    except OSError:
        pass
    return out


def _nom144():
    return FL.SITIOS[fl144["sitio"]][0]


def _abre144(donde=""):
    donde = donde or fl144["sitio"]
    J.webbrowser.open(donde == "flow" and J.settings.get("flow_project") or FL.SITIOS[donde][1])


def _copia144(txt):
    if not txt:
        return False
    try:
        skills.pyperclip.copy(txt)
        return True
    except Exception as e:                                   # noqa: BLE001
        J.log_terminal(f"Flow: no pude copiar ({str(e)[:80]}).", "AVISO")
        return False


def _texto144(g, sc):
    """La instrucción, sin nombres de tus estudiantes: va a una página de otros."""
    return J.lv146_limpio(cine.anim_prompt(g, sc))


def _toca144(n):
    """Deja lista la escena n en el portapapeles. → lo que se le dice a la persona."""
    fl144.update(n=n, t=time.time())
    sc = fl144["g"]["escenas"][n - 1]
    return (f"Copié la escena {n}, «{sc['titulo']}»: pégala en {_nom144()} con Ctrl+V, genera {str(sc['segundos']) + ' segundos' if fl144['sitio'] == 'flow' else 'el video'} y descárgala."
            if _copia144(_texto144(fl144["g"], sc)) else f"Toca la escena {n}, pero no pude copiarla: usa el botón Copiar de la página de escenas.")


def _carga144():
    f = J.cine_last_project()
    if not f:
        return None
    try:
        with open(os.path.join(f, "proyecto.json"), encoding="utf-8") as h:
            return f, json.load(h)
    except (OSError, ValueError):
        return None


def _guarda144(ruta, n):
    """El clip descargado, copiado a su escena (la descarga original se queda donde está)."""
    viejo = FL.hechas(fl144["folder"]).get(n)
    dst = os.path.join(fl144["folder"], "clips", f"escena {n}{os.path.splitext(ruta)[1].lower()}")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(ruta, dst + ".parte")
    if viejo and viejo != dst:
        os.remove(viejo)
    os.replace(dst + ".parte", dst)


def fl144_llega(ruta):
    """Terminó de bajar un video. → lo que se avisa, o "" si no servía."""
    with _lock144:
        if not fl144["on"]:
            return ""
        n = fl144["n"]
        if cine.media_info(animar.ffmpeg_exe(), ruta)[0] < .5:
            return ""
        _guarda144(ruta, n)
        fl144.update(ult=(ruta, n), t=time.time())
        s = FL.sigue(len(fl144["g"]["escenas"]), FL.hechas(fl144["folder"]), fl144["salta"])
        if s:
            return f"Llegó la escena {n}. " + _toca144(s)
        return _acaba144(f"Llegó la escena {n}, la última. ")


def _acaba144(pre):
    fl144["on"] = False
    fa = [k for k in range(1, len(fl144["g"]["escenas"]) + 1) if k not in FL.hechas(fl144["folder"])]
    if len(fa) == len(fl144["g"]["escenas"]):
        return pre + "No quedó ningún clip, así que no armo la película."
    J.cine_state["last"] = fl144["folder"]
    threading.Timer(1.0, J._cine_build_start).start()
    return pre + "Empiezo a armar la película" + (f" sin {'la escena' if len(fa) == 1 else 'las escenas'} {', '.join(map(str, fa))}" if fa else "") + "."


def _vigila144(yo, antes):
    usados = dict(antes)                                      # lo que ya estaba en Descargas no se toca
    previo = antes
    while fl144["on"] and fl144["id"] == yo:
        time.sleep(1.5)
        if J.alto124["on"]:
            fl144_stop()
            return
        if time.time() - fl144["t"] > _ESPERA144:
            fl144_stop()
            J.notify("Pasó una hora sin clips nuevos, así que dejo de esperar. Cuando quieras seguir, di «sigue la película en " + _nom144() + "».", _O144)
            return
        ahora = _mira144()
        for p in FL.nuevos(previo, ahora):
            if usados.get(p) == ahora[p]:
                continue
            usados[p] = ahora[p]
            try:
                m = fl144_llega(p)
            except OSError as e:
                m = f"Vi un video nuevo, pero no pude copiarlo: {str(e)[:120]}."
            if m:
                J.notify(m, _O144)
            if not fl144["on"] or fl144["id"] != yo:
                return
        previo = ahora


def fl144_stop():
    ya = fl144["on"]
    fl144["on"] = False
    return ya


def fl144_jobs():
    if not fl144["on"]:
        return []
    return [{"t": f"Película en {_nom144()}: espero la escena {fl144['n']} de {len(fl144['g']['escenas'])}", "s": -1, "paso": f"Pega, genera y descarga. Di «para {_nom144()}» para terminar"}]


def fl144_empieza(abre=True, donde="flow"):
    """Desde la primera escena sin clip. → lo que se dice."""
    p = _carga144()
    if not p:
        return "Todavía no hay ninguna película. Dime «crea un cortometraje sobre el ciclo del agua para quinto con Flow»."
    fl144["sitio"] = donde
    folder, g = p
    listas = FL.hechas(folder)
    n = FL.sigue(len(g["escenas"]), listas)
    with _lock144:
        fl144.update(folder=folder, g=g, salta=set(), ult=None, id=fl144["id"] + 1)
        if not n:
            fl144["on"] = False
            return f"«{g['titulo']}» ya tiene todas las escenas. Di «arma la película» o «repite la escena 3»."
        fl144["on"] = True
        faltan = [x for x in g["escenas"] if x["n"] not in listas]
        antes = _mira144()
        dice = _toca144(n)
        threading.Thread(target=_vigila144, args=(fl144["id"], antes), daemon=True, name="flow").start()
    if abre:
        _abre144()
    return (f"Abrí {_nom144()}. {dice} Yo recojo cada descarga y te paso la siguiente. {'Faltan' if len(faltan) > 1 else 'Falta'} {len(faltan)}. " + FL.aviso(donde, faltan, bool(g.get("vertical"))))


def flow144_voice(text, t):
    url = FL.enlace(text)
    o = ("conecta", 0) if url and len(FL.norm(text.replace(url, " "))) < 160 else FL.orden(t)
    if not o:
        return False
    q, n = o
    donde = FL.sitio(t)
    if q in ("copia", "otra", "repite", "salta", "era", "fichas") and not fl144["on"] and not (q in ("copia", "fichas", "repite") and _carga144()):
        return False
    if q == "para" and not fl144["on"]:
        return False
    if getattr(J._tl, "remote", False) and q not in ("va", "costo", "para"):
        J.reply("Eso lo hacemos frente al computador, porque tienes que pegar y generar en la página.", _O144)
        return True
    if q == "conecta":
        J.settings["flow_project"] = url
        J.save_settings_file()
        J.reply("Guardé tu proyecto de Flow en este equipo. Di «crea un cortometraje sobre el ciclo del agua para quinto con Flow», o «lleva la película a Flow» si ya tienes una.", _O144)
        return True
    if q == "abre":
        _abre144(donde or "flow")
        J.reply(f"Abrí {FL.SITIOS[donde][0]}." if donde in ("meta", "qwen") else "Abrí Flow." if J.settings.get("flow_project") else "Abrí Flow. Si me pegas el enlace de tu proyecto, abro ese directo.", _O144)
        return True
    if q == "para":
        fl144_stop()
        J.reply("Listo, dejo de esperar clips. Lo que ya llegó queda guardado; «sigue la película en " + _nom144() + "» retoma.", _O144)
        return True
    if q == "lleva":
        if J.cine_state["busy"]:
            J.reply(f"Estoy trabajando en «{J.cine_state['titulo']}». Apenas termine, repítemelo.", _O144)
            return True
        J.reply(fl144_empieza(donde=donde or "flow"), _O144)
        return True
    p = (fl144["folder"], fl144["g"]) if fl144["on"] else _carga144()
    if not p:
        J.reply("Todavía no hay ninguna película.", _O144)
        return True
    folder, g = p
    listas, tot = FL.hechas(folder), len(g["escenas"])
    if n and n > tot or q in ("copia", "repite", "era") and n < 1:
        J.reply(f"«{g['titulo']}» tiene {tot} escenas.", _O144)
        return True
    if q == "costo" and donde in ("meta", "qwen"):
        J.reply(FL.aviso(donde, g["escenas"], bool(g.get("vertical"))), _O144)
    elif q == "costo":
        J.reply(f"«{g['titulo']}» completa pide {FL.cuenta(g['escenas'])}. Sin suscripción, Flow da {FL.GRATIS} al día. Google puede cambiar esos costos: confírmalos en Flow.", _O144)
    elif q == "va":
        fa = [k for k in range(1, tot + 1) if k not in listas]
        J.reply(f"«{g['titulo']}»: {len(listas)} de {tot} escenas." + (f" Faltan: {', '.join(map(str, fa))}." + ("" if fl144["on"] else f" Di «sigue la película en {_nom144()}».") if fa else " Di «arma la película»."), _O144)
    elif q == "fichas":
        J.reply("Copié las fichas de los personajes. Créalos primero en la página y úsalos como referencia en cada escena: así no cambian de cara." if g["personajes"] and _copia144(J.lv146_limpio(FL.fichas(g))) else "No pude copiar fichas de personajes.", _O144)
    elif q == "era":
        if not fl144["ult"]:
            J.reply("Todavía no ha llegado ningún clip.", _O144)
            return True
        with _lock144:
            ruta, mal = fl144["ult"]
            if mal != n:
                _guarda144(ruta, n)
                viejo = listas.get(mal)
                if viejo:
                    os.remove(viejo)
            fl144["ult"] = (ruta, n)
            s = FL.sigue(tot, FL.hechas(folder), fl144["salta"])
        J.reply(f"Lo pasé a la escena {n}. " + (_toca144(s) if s else _acaba144("")), _O144)
    elif q == "salta":
        fl144["salta"].add(fl144["n"])
        s = FL.sigue(tot, listas, fl144["salta"])
        J.reply("La salto. " + (_toca144(s) if s else _acaba144("")), _O144)
    elif q == "otra":
        J.reply(_toca144(fl144["n"]), _O144)
    elif fl144["on"]:
        J.reply(_toca144(n) + (" Cuando la descargues, reemplaza la anterior." if n in listas else ""), _O144)
    elif q == "repite":
        with _lock144:
            fl144["sitio"] = donde or fl144["sitio"]
            fl144.update(folder=folder, g=g, salta={k for k in range(1, tot + 1) if k != n}, ult=None, id=fl144["id"] + 1, on=True)
            antes = _mira144()
            dice = _toca144(n)
            threading.Thread(target=_vigila144, args=(fl144["id"], antes), daemon=True, name="flow").start()
        _abre144()
        J.reply(dice + " Cuando la descargues, reemplaza la anterior y vuelvo a armar la película.", _O144)
    else:
        J.reply(f"Copié la escena {n}." if _copia144(_texto144(g, g["escenas"][n - 1])) else "No pude copiarla.", _O144)
    return True


__all__ = ["fl144", "fl144_descargas", "fl144_llega", "fl144_stop", "fl144_jobs", "fl144_empieza", "flow144_voice"]
