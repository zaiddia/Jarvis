"""12.154: «¿dónde está mi celular?»: la app de Jarvis lo hace sonar a todo volumen, aunque esté en silencio, si tiene internet.

El aviso viaja por ntfy.sh (gratis, sin cuenta) dentro del mismo sobre cifrado con el que se hablan el PC y el celular: ese servicio solo ve texto
cifrado y un nombre de canal que nadie puede adivinar. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import hashlib
import json
import os
import re
import threading
import time
import urllib.request
import webbrowser

from nucleo import J

ti154 = {"on": False, "t": 0.0, "id": "", "falto": 0.0}
URL154 = "https://ntfy.sh/"
_SUENA154 = re.compile(r"^(?:jarvis )?(?:(?:donde (?:esta|quedo|deje|puse|tengo)|no encuentro|no veo|perdi|se me perdio|encuentra(?:me)?|busca(?:me)?|ayudame a (?:buscar|encontrar)) (?:el|mi|a mi) (?:celular|telefono|movil|cel)|"
                        r"(?:haz (?:sonar|que suene)|hazme sonar|suena|timbra|llama a|marca a) (?:el|mi|a mi) (?:celular|telefono|movil|cel))(?: por favor)?$")
_PARA154 = re.compile(r"^(?:jarvis )?(?:(?:ya )?(?:lo encontre|encontre (?:el|mi) (?:celular|telefono|movil|cel)|aparecio (?:el|mi) (?:celular|telefono|movil))|(?:para|calla|silencia|deten) (?:el|mi) (?:celular|telefono|movil)|que (?:deje de|no) (?:sonar|suene)(?: (?:el|mi) (?:celular|telefono))?)$")
_LOCALIZA154 = re.compile(r"^(?:jarvis )?(?:abre (?:el localizador|encontrar mi dispositivo)(?: de google)?|(?:muestra|muestrame|localiza|ubica)(?:me)? (?:en el mapa )?(?:el|mi) (?:celular|telefono)(?: en el mapa)?)$")


def _ti_canal154():
    return "jarvis" + hashlib.sha256(b"jarvis-timbre-v1:" + J.settings["mobile_token"].encode()).hexdigest()[:40]


def ti154_red(url, cuerpo=None, espera=12):
    r = urllib.request.Request(url, data=cuerpo, headers={"User-Agent": "Jarvis", "Content-Type": "text/plain"})
    with urllib.request.urlopen(r, timeout=espera) as f:
        return f.read(60000).decode("utf-8", "replace")


def ti154_manda(haz):
    """→ el id del aviso. Lanza OSError si no hay internet."""
    uno = os.urandom(8).hex()
    J.ti154_red(URL154 + _ti_canal154(), json.dumps(J.sobre_cerrar({"haz": haz, "t": int(time.time()), "id": uno})).encode())
    return uno


def _ti_contesto154(uno):
    for ln in J.ti154_red(URL154 + _ti_canal154() + "r/json?poll=1&since=3m").splitlines():
        try:
            d = json.loads(ln)
            if d.get("event") == "message" and J.sobre_abrir(json.loads(d["message"])).get("id") == uno:
                return True
        except Exception:                               # noqa: BLE001  (no es un sobre mío)
            continue
    return False


def ti154_suena(espera=30):
    """Lo hace sonar y espera a que el celular conteste. → lo que se dice"""
    try:
        uno = ti154_manda("suena")
    except OSError:
        return "No tengo internet para llamar a tu celular."
    ti154.update(on=True, t=time.time(), id=uno)
    fin = time.time() + espera
    while time.time() < fin:
        time.sleep(0 if espera < 1 else 3)
        try:
            if _ti_contesto154(uno):
                return "Está sonando a todo volumen. Cuando lo encuentres, di «ya lo encontré» o toca el aviso en el celular."
        except OSError:
            pass
    ti154.update(on=False, falto=time.time())
    return ("Tu celular no contestó: puede estar apagado, sin internet, o sin la opción «Encontrar mi celular» encendida en la app de Jarvis (la 1.6 o más nueva). "
            "Si quieres verlo en el mapa de Google, di «abre el localizador».")


def timbre154_voice(text, t):
    if _LOCALIZA154.match(t) and not getattr(J._tl, "remote", False):
        webbrowser.open("https://www.google.com/android/find")
        J.reply("Te abrí el localizador de Google. Entra con la misma cuenta del celular: ahí lo ves en el mapa y también puedes hacerlo sonar.", "CELULAR")
        return True
    if _PARA154.match(t) and time.time() - ti154["t"] < 900:
        def calla():
            try:
                ti154_manda("para")
            except OSError:
                pass
        threading.Thread(target=calla, daemon=True, name="timbre-para").start()
        ti154.update(on=False, t=0.0)
        J.reply("¡Qué bueno! Ya lo callo.", "CELULAR")
        return True
    if not _SUENA154.match(t):
        return False
    if getattr(J._tl, "via", None) in ("enlace", "mcp"):
        return False
    if not J.settings.get("mobile_token"):
        J.reply("Primero conecta la app de Jarvis de tu celular con el QR: di «conecta el celular». Mientras tanto, di «abre el localizador» y lo buscas con Google.", "CELULAR")
        return True
    J.reply("Lo hago sonar…", "CELULAR")
    J.start_job("Llamando a tu celular", lambda: J.notify(ti154_suena(), "CELULAR"), "timbre")
    return True


__all__ = ["ti154", "ti154_red", "ti154_manda", "ti154_suena", "timbre154_voice"]
