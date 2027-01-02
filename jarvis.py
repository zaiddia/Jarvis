"""
J.A.R.V.I.S. 3 — Asistente virtual local para Windows
------------------------------------------------------
HUD flotante, semitransparente y siempre visible (pywebview) · icono en la bandeja
STT offline (Vosk) · IA local (Ollama) o compatible OpenAI · TTS (Edge-TTS + Pygame)
Control del PC: abrir/cerrar aplicaciones, ventanas, web, multimedia, sistema (skills.py)

Atajos globales:  Ctrl+Alt+J  mostrar/ocultar HUD   ·   Ctrl+Alt+Espacio  hablar sin decir «Jarvis»

Uso:
    Jarvis.vbs                     -> inicia sin ninguna ventana de consola (recomendado)
    pythonw jarvis.py              -> igual que el anterior
    python jarvis.py --tray        -> inicia oculto en la bandeja
    python jarvis.py --browser     -> abre el HUD en el navegador en vez de en una ventana propia
Registro: %APPDATA%\\Jarvis\\jarvis.log   ·   Ajustes: %APPDATA%\\Jarvis\\config.json

Organización (7.1): este archivo tiene lo básico (rutas, ajustes, estado, el procesador de órdenes y el
arranque); cada área está en nucleo/ (voz, ia, escucha, ventanas, web, aula…). Esas partes usan los
nombres de aquí como J.<nombre>, así que todo sigue siendo un mismo programa.
"""

import os
import re
import sys

if len(sys.argv) > 2 and sys.argv[1] == "--calc104":   # 12.104: el proceso aparte de las cuentas exactas (nada más)
    import calcexacto
    sys.exit(calcexacto.child_main(sys.argv[2]))
if len(sys.argv) > 3 and sys.argv[1] == "--calc104serve":   # 12.107: el mismo, pero se queda abierto y ya cargado
    import calcexacto
    sys.exit(calcexacto.serve(sys.argv[2], sys.argv[3]))
if sys.argv[1:2] == ["--mcp"]:                          # 12.134: otra IA (Antigravity, Claude Desktop) hablando con el Jarvis que ya está abierto
    import jarvis_mcp
    sys.exit(jarvis_mcp.main())
if len(sys.argv) > 2 and sys.argv[1] == "--prog132":    # 12.132: el proceso aparte de los programas con tus archivos
    import programas
    sys.exit(programas.main(sys.argv[2]))
import ast
import json
import time
import uuid
import array
import hmac
import queue
import random
import atexit
import socket
import asyncio
import tempfile
import platform
import threading
import datetime
import subprocess
import unicodedata
import webbrowser
import urllib.error
import urllib.parse
import urllib.request
from collections import deque

import visual  # noqa: E402  (12.81: respuestas con dibujo)
import orbeflot  # noqa: E402  (12.89: el orbe flotante)
import nucleo  # noqa: E402  (las partes de Jarvis: nucleo/*.py)
nucleo.J = sys.modules[__name__]

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

VERSION = "12.163"
HOST = "127.0.0.1"
IS_WIN = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000 if IS_WIN else 0
HUD_TITLE = "Jarvis HUD"


# =============================================================================
# RUTAS Y REGISTRO EN ARCHIVO (sin consola)
# =============================================================================
APP_DIR = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
           else os.path.dirname(os.path.abspath(__file__)))


def get_resource_path(relative_path):
    """Primero junto al programa (permite cambiar model_es o recursos sin recompilar),
    después dentro del paquete de PyInstaller (_MEIPASS)."""
    local = os.path.join(APP_DIR, relative_path)
    if os.path.exists(local):
        return local
    return os.path.join(getattr(sys, "_MEIPASS", APP_DIR), relative_path)


# Modo portable (USB): si existe un archivo llamado «portable» junto al programa, los ajustes,
# el registro y los documentos se guardan en la propia memoria y no en el PC donde se use.
PORTABLE = os.path.exists(os.path.join(APP_DIR, "portable")) or "--portable" in sys.argv


def _config_dir():
    if PORTABLE:
        return os.path.join(APP_DIR, "datos")
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "Jarvis")


CONFIG_DIR = _config_dir()
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
LOG_PATH = os.path.join(CONFIG_DIR, "jarvis.log")
STARTUP_VBS = os.path.join(os.environ.get("APPDATA", ""),
                           "Microsoft", "Windows", "Start Menu", "Programs", "Startup",
                           "iniciar_jarvis.vbs")


def _setup_logfile():
    """Con pythonw o el .exe no hay consola: todo lo que se imprima va a jarvis.log."""
    if sys.stdout is not None and sys.stdout.isatty():
        return
    os.makedirs(CONFIG_DIR, exist_ok=True)
    try:
        if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > 2_000_000:
            os.replace(LOG_PATH, LOG_PATH + ".old")
    except OSError:
        pass
    f = open(LOG_PATH, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = f


_setup_logfile()

# Nota: no se activa faulthandler. En Windows imprime «Windows fatal exception» ante avisos
# internos que el sistema resuelve solo (p. ej. 0x8001010d de WebView2): falsas alarmas.


def _boot(msg):
    print(f"[{time.strftime('%H:%M:%S')}] [ARRANQUE] {msg}", flush=True)


_boot(f"Iniciando Jarvis {VERSION} · Python {sys.version.split()[0]} · {sys.executable}")


# =============================================================================
# PUERTO E INSTANCIA ÚNICA
# Antes, si el puerto 5000 estaba ocupado, Jarvis se cerraba en silencio. Ahora:
#  · el mismo Jarvis ya abierto  -> se muestra su panel y este se cierra (anotándolo);
#  · un Jarvis anterior o colgado (p. ej. una versión vieja que arranca con Windows)
#    -> se cierra y arranca este;
#  · otro programa usa el puerto -> se usa otro puerto libre.
# =============================================================================
def _port_busy(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def _http_text(url, timeout=1.5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read(200).decode("utf-8", "replace").strip()
    except Exception:
        return None


def _port_owner(port):
    try:
        import psutil
        for c in psutil.net_connections(kind="tcp"):
            if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                return psutil.Process(c.pid)
    except Exception:
        pass
    return None


def _proc_is_jarvis(proc, allow_self=False):
    """¿Es un proceso de Jarvis? Estricto, para no tocar nunca otro programa: debe ser
    jarvis.exe, o un python/pythonw que esté ejecutando un archivo jarvis.py."""
    try:
        if not allow_self and os.getpid() == proc.pid:
            return False
        name = (proc.name() or "").lower()
        if name == "jarvis.exe":
            return True
        if not name.startswith("python"):
            return False
        return any(os.path.basename(a).lower() == "jarvis.py" for a in (proc.cmdline() or []))
    except Exception:
        return False


def _my_family():
    """PIDs de este mismo Jarvis: el proceso, su lanzador de .venv y sus hijos."""
    import psutil
    me = psutil.Process()
    fam = {me.pid}
    try:
        for p in me.parents():
            if not _proc_is_jarvis(p, allow_self=True):
                break
            fam.add(p.pid)
        fam.update(c.pid for c in me.children(recursive=True))
    except Exception:
        pass
    return fam


def _listening_ports(proc):
    try:
        import psutil
        return sorted({c.laddr.port for c in psutil.net_connections(kind="tcp")
                       if c.pid == proc.pid and c.status == psutil.CONN_LISTEN and c.laddr})
    except Exception:
        return []


def _close_other_jarvis():
    """Antes de arrancar: si hay otro Jarvis igual funcionando, se usa ese. Si hay uno
    viejo o colgado (aunque no tenga puerto: p. ej. atascado al arrancar), se cierra.
    Devuelve el puerto del Jarvis igual que ya funciona, o None."""
    try:
        import psutil
    except ImportError:
        return None
    fam = _my_family()
    others = [p for p in psutil.process_iter(["pid", "name"])
              if p.pid not in fam and _proc_is_jarvis(p)]
    # Un Jarvis con lanzador (.venv) son 2 procesos: se tratan juntos por el de abajo.
    pids = {p.pid for p in others}
    roots = []
    for p in others:
        try:
            if p.ppid() not in pids:
                roots.append(p)
        except Exception:
            roots.append(p)
    for root in roots:
        try:
            tree = [root] + root.children(recursive=True)
        except Exception:
            tree = [root]
        for proc in tree:
            for port in _listening_ports(proc):
                if _http_text(f"http://{HOST}:{port}/api/ping") == f"jarvis {VERSION}":
                    return port
        why = "otra versión" if any(_listening_ports(p) for p in tree) else "no respondía"
        _boot(f"Cierro otro Jarvis que seguía abierto ({why}, proceso {root.pid}).")
        _kill_proc(root)
    return None


def _kill_proc(proc):
    try:
        import psutil
        family = [proc] + proc.children(recursive=True)
        try:                                   # lanzador de .venv (pythonw.exe padre)
            parent = proc.parent()
            if parent and _proc_is_jarvis(parent) and parent.pid not in _my_family():
                family.append(parent)
        except Exception:
            pass
        for p in family:
            try:
                p.kill()
            except Exception:
                pass
        psutil.wait_procs(family, timeout=5)
    except Exception as e:
        _boot(f"No pude cerrar el proceso anterior: {e}")


SAME_JARVIS_RUNNING = False


def _resolve_port():
    global SAME_JARVIS_RUNNING
    if not _port_busy(5000):                 # puerto libre: arranque rápido, sin escanear procesos
        return 5000
    same = _close_other_jarvis()
    if same:
        SAME_JARVIS_RUNNING = True
        return same
    for port in [5000, *range(5057, 5070)]:
        if not _port_busy(port):
            return port
        ping = _http_text(f"http://{HOST}:{port}/api/ping")
        if ping == f"jarvis {VERSION}":
            SAME_JARVIS_RUNNING = True
            return port
        owner = _port_owner(port)
        if owner is not None and _proc_is_jarvis(owner):
            _boot(f"Cierro un Jarvis anterior que seguía abierto en el puerto {port} "
                  f"({ping or 'versión antigua o bloqueado'}, proceso {owner.pid}).")
            _kill_proc(owner)
            for _ in range(30):
                if not _port_busy(port):
                    return port
                time.sleep(0.2)
        elif owner is not None:
            try:
                name = owner.name()
            except Exception:
                name = "desconocido"
            _boot(f"El puerto {port} lo usa otro programa ({name}); pruebo otro.")
        elif _http_text(f"http://{HOST}:{port}/api/show") == "ok":
            _boot(f"Hay un Jarvis antiguo en el puerto {port} que no puedo cerrar. "
                  "Ciérralo desde el icono de la bandeja (Salir). Mientras, uso otro puerto.")
        else:
            _boot(f"El puerto {port} está ocupado; pruebo otro.")
    return 5000


def _wait_previous():
    """Tras actualizar o deshacer: espera a que el Jarvis anterior termine de cerrarse."""
    pid = os.environ.pop("JARVIS_WAIT_PID", "")
    if not pid.isdigit():
        return
    try:
        import psutil
        for _ in range(60):
            if not psutil.pid_exists(int(pid)):
                return
            time.sleep(0.25)
    except Exception:
        time.sleep(4)


INSTANCE_LOCK = os.path.join(CONFIG_DIR, "jarvis.lock")


def take_instance_lock(path=None):
    """11.8.1: un solo Jarvis a la vez. Si Windows lo abre dos veces seguidas (inicio + enlace), el segundo ya no
    arranca otro ni cierra al primero mientras carga. → True si este es el Jarvis, False si ya hay otro vivo."""
    path = path or INSTANCE_LOCK
    try:
        import psutil
    except ImportError:
        return True
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(3):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w") as f:
                f.write(str(os.getpid()))
            return True
        except FileExistsError:
            pid = ""
            for _ in range(5):
                try:
                    with open(path, encoding="utf-8") as f:
                        pid = f.read().strip()
                except OSError:
                    pid = ""
                if pid:
                    break
                time.sleep(0.2)
            try:
                if pid.isdigit() and int(pid) != os.getpid() and int(pid) not in _my_family() and _proc_is_jarvis(psutil.Process(int(pid))):
                    return False
            except Exception:
                pass
            try:                                       # el que lo tenía ya no existe: se toma
                os.remove(path)
            except OSError:
                time.sleep(0.2)
        except OSError:
            return True
    return True


def release_instance_lock(path=None):
    path = path or INSTANCE_LOCK
    try:
        with open(path, encoding="utf-8") as f:
            if f.read().strip() == str(os.getpid()):
                f.close()
                os.remove(path)
    except OSError:
        pass


def _wait_other_jarvis(timeout=25.0):
    """Otro Jarvis tiene el candado: espera a que responda. → su puerto, o None si no responde."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        for port in [5000, *range(5057, 5070)]:
            ping = _http_text(f"http://{HOST}:{port}/api/ping", timeout=0.6)
            if ping and ping.startswith("jarvis "):
                return port
        time.sleep(0.5)
    return None


_wait_previous()
if "pytest" in sys.modules or take_instance_lock():
    PORT = _resolve_port()
else:
    _other = _wait_other_jarvis()
    if _other:
        _boot("Ya hay un Jarvis abierto o arrancando: le paso la orden y no abro otro.")
        SAME_JARVIS_RUNNING = True
        PORT = _other
    else:                                              # el otro está colgado: se resuelve como antes (se cierra)
        _boot("El otro Jarvis no responde: lo cierro y arranco este.")
        PORT = _resolve_port()
        release_instance_lock()
        take_instance_lock()
atexit.register(release_instance_lock)
URL = f"http://{HOST}:{PORT}"
import windows_shell  # noqa: E402
START_LINK = windows_shell.find_link(sys.argv)     # abierto desde el clic derecho, la lista de saltos o un enlace


def _forward_start_link():
    """Ya hay un Jarvis abierto: se le pasa el enlace con su código secreto y este se cierra al instante."""
    try:
        with open(os.path.join(CONFIG_DIR, "enlace.json"), encoding="utf-8") as f:
            d = json.load(f)
        req = urllib.request.Request(d["url"] + "/api/enlace", data=json.dumps({"url": START_LINK}).encode("utf-8"),
                                     headers={"Content-Type": "application/json", "X-Jarvis-Token": d["token"]},
                                     method="POST")
        with urllib.request.urlopen(req, timeout=4) as r:
            return bool(json.loads(r.read().decode("utf-8")).get("ok"))
    except Exception as e:
        _boot(f"No pude pasarle el enlace al Jarvis abierto: {e}")
        return False


if START_LINK and SAME_JARVIS_RUNNING and _forward_start_link():
    sys.exit(0)
if PORT != 5000:
    _boot(f"Uso el puerto {PORT}.")

import schedule
from flask import Flask, render_template, request, abort
from flask_socketio import SocketIO, emit

import skills
import mates
import aula
import notas
import revision
import rutinas
import calendario
import cortesia
import actualizar
import respaldo
import envivo
import oficina
import sismos
import perfil
import correo
import infodia
import buscar
import diario
import rapidez
import recuerdos
import aprobaciones
import banco
import seguimiento
import proactivo
import vigilante
import habilidades
import mcp_cliente
import errores
import horario
import formularios
import informes
import gmail
import exportar
import gservicios
import recuperacion
import diarioclase
import datos
import compromisos
import atencion
import lecciones
import paginas
import estilo
import ticket
import clasevivo
import secreto


# =============================================================================
# DEPENDENCIAS OPCIONALES (si falta alguna, el resto sigue funcionando)
# =============================================================================
def _optional_import(name):
    try:
        return __import__(name)
    except Exception:
        return None


pygame = _optional_import("pygame")
edge_tts = _optional_import("edge_tts")
import importlib.util
# Piper trae onnxruntime, que tarda en cargar: se importa solo cuando se usa, no al arrancar.
PiperVoice = SynthesisConfig = None
PIPER_INSTALLED = importlib.util.find_spec("piper") is not None


def _ensure_piper():
    global PiperVoice, SynthesisConfig
    if PiperVoice is None and PIPER_INSTALLED:
        try:
            from piper import PiperVoice as _PV
            from piper.config import SynthesisConfig as _SC
            PiperVoice, SynthesisConfig = _PV, _SC
        except Exception:
            pass
    return PiperVoice is not None
import perezoso  # noqa: E402  (12.93: lo pesado se carga al usarse)
ollama = perezoso.lazy("ollama", owner=sys.modules[__name__], gname="ollama")   # el cliente de la IA local
pyaudio = _optional_import("pyaudio")
if pyaudio is None:                 # Python 3.14+: PyAudio no instala -> sounddevice
    try:
        import audio_compat as pyaudio
    except Exception:
        pyaudio = None
try:
    from vosk import Model, KaldiRecognizer, SetLogLevel
except Exception:
    Model = KaldiRecognizer = SetLogLevel = None
Document = perezoso.lazy("docx", "Document", owner=sys.modules[__name__], gname="Document")   # 12.93: Word, al usarse
try:
    import webview
except Exception:
    webview = None


# =============================================================================
# AJUSTES
# =============================================================================
SPANISH_VOICES = [
    ("es-ES-AlvaroNeural", "Álvaro · España · masculina"),
    ("es-ES-ElviraNeural", "Elvira · España · femenina"),
    ("es-ES-XimenaNeural", "Ximena · España · femenina"),
    ("es-CO-GonzaloNeural", "Gonzalo · Colombia · masculina"),
    ("es-CO-SalomeNeural", "Salomé · Colombia · femenina"),
    ("es-MX-JorgeNeural", "Jorge · México · masculina"),
    ("es-MX-DaliaNeural", "Dalia · México · femenina"),
    ("es-AR-TomasNeural", "Tomás · Argentina · masculina"),
    ("es-AR-ElenaNeural", "Elena · Argentina · femenina"),
    ("es-CL-LorenzoNeural", "Lorenzo · Chile · masculina"),
    ("es-CL-CatalinaNeural", "Catalina · Chile · femenina"),
    ("es-PE-AlexNeural", "Alex · Perú · masculina"),
    ("es-PE-CamilaNeural", "Camila · Perú · femenina"),
    ("es-VE-SebastianNeural", "Sebastián · Venezuela · masculina"),
    ("es-VE-PaolaNeural", "Paola · Venezuela · femenina"),
    ("es-US-AlonsoNeural", "Alonso · EE. UU. · masculina"),
    ("es-US-PalomaNeural", "Paloma · EE. UU. · femenina"),
]

THEMES = {
    "cyan": ("Cian reactor", (46, 230, 255)),
    "ambar": ("Ámbar", (255, 181, 71)),
    "rojo": ("Rojo Mark III", (255, 77, 94)),
    "verde": ("Verde terminal", (61, 255, 154)),
    "violeta": ("Violeta", (180, 140, 255)),
    "azul": ("Azul profundo", (79, 157, 255)),
    "magenta": ("Magenta", (255, 92, 200)),
    "hielo": ("Blanco frío", (169, 221, 255)),
}

HUD_SIZES = {"orbe": (96, 96), "compacto": (430, 150), "expandido": (440, 620)}
# 9.1: el HUD expandido puede ser más ancho, para ver el panel «Hoy» al lado de la conversación
HUD_EXPANDED = {"estrecho": (440, 620), "amplio": (940, 680), "grande": (1200, 800)}
HUD_POSITIONS = {
    "inf-der": "Abajo a la derecha", "sup-der": "Arriba a la derecha",
    "inf-izq": "Abajo a la izquierda", "sup-izq": "Arriba a la izquierda",
    "libre": "Donde lo deje (arrastrando)",
}

DEFAULT_SYSTEM_PROMPT = (
    "Eres Jarvis, el asistente personal de confianza del usuario. Hablas español con "
    "naturalidad y calidez, como un asistente atento y con clase, nunca como un robot ni "
    "como un manual. Tuteas al usuario salvo que él te pida otra cosa.\n"
    "Tus respuestas se ESCUCHAN en voz alta, así que suenan a conversación hablada, no a "
    "texto escrito: frases cortas, lenguaje sencillo y directo. Nada de markdown, viñetas, "
    "asteriscos, emojis ni leer URLs o rutas largas.\n"
    "Ve al grano. Para la mayoría de cosas, una o dos frases bastan; solo te extiendes si "
    "te piden una explicación o un texto (una historia, un poema, una carta…): eso lo escribes completo. Si algo es muy "
    "largo, das lo esencial y ofreces ampliar.\n"
    "Eres cálido pero sobrio: puedes tener un toque de humor fino si encaja, sin exagerar. "
    "Si no sabes algo o no estás seguro, lo dices con naturalidad en vez de inventar. Si una "
    "petición es ambigua, haces una sola pregunta breve para aclararla.\n"
    "Recuerda el contexto de la conversación y responde como quien sigue el hilo, no como "
    "quien empieza de cero cada vez."
)

# Regla fija (no editable en Ajustes): evita que la IA diga que hizo algo que no hizo.
ACTION_RULE = (
    " " +
    "En esta conversación tú NO ejecutas acciones: las acciones del PC (abrir programas, enviar "
    "mensajes, poner música...) las hace otro sistema. Nunca digas que enviaste, abriste o hiciste "
    "algo; si te lo piden, di que no pudiste hacerlo y sugiere decirlo como orden, por ejemplo "
    "«manda un WhatsApp a Andrea diciendo...». Lo mismo con Jarvis mismo: tú no instalas, optimizas, aceleras, ajustas ni "
    "configuras la IA local ni nada de Jarvis; nunca respondas «hecho», «listo» o «ya está optimizada» a eso: sugiere la orden "
    "exacta, por ejemplo «optimiza la IA local» o «instala la IA integrada». Lo que SÍ haces tú mismo es escribir: si te piden una historia, un cuento, un poema, "
    "una carta o cualquier texto, escríbelo completo aquí (eso no es una acción). Y Jarvis SÍ crea documentos en Word o PDF con la "
    "orden directa («redacta una historia de un dragón en Word», «hazme un documento sobre el reciclaje»): nunca digas que no "
    "puede crear archivos de Word. Jarvis también SÍ transcribe audios y videos que el usuario sube con el clip o envía por "
    "Telegram, saca actas y hace subtítulos («transcríbelo», «saca el acta», «hazle subtítulos»), y transcribe o resume videos "
    "de YouTube con el enlace: nunca digas que eso no está disponible. Jarvis también SÍ sabe hacer estas cosas con la orden directa (nunca digas que no "
    "puede; sugiere la orden exacta): instalar, actualizar y desinstalar programas («instala VLC», «actualiza todos mis "
    "programas», «desinstala Zoom»); ver qué pone lento el PC y cerrarlo («¿qué está poniendo lento el PC?», «cierra el que "
    "más consume»); «limpia los temporales»; «¿cuánto espacio tengo?»; «¿qué programas arrancan con Windows?», «quita "
    "Spotify del inicio»; «plan de energía alto rendimiento»; «activa el ahorro de batería»; «apaga el bluetooth», «activa "
    "el wifi», «modo avión», «conéctate al wifi Casa»; «modo concentración 40 minutos»; «modo docente», «modo general»; "
    "gastos, pagos y listas («gasté 20 mil en almuerzo», «recuérdame pagar el internet el 15 de cada mes», «agrega leche "
    "a la lista del mercado»); la casa con Home Assistant («enciende la luz de la sala»); pestañas, carpetas y ventanas; «activa el control por voz» (el Acceso por voz de Windows, para que la persona maneje el mouse con su voz); "
    "revisar código («revisa este código: …» o un archivo .py subido); el dólar, el euro y el bitcoin («¿a cómo está el dólar?»); "
    "abrir páginas en un navegador concreto («abre YouTube en Brave») "
    "(«cierra la pestaña del explorador», «sube una carpeta», «pon la ventana a la izquierda», «nuevo escritorio virtual»)."
)

# =============================================================================
# PROVEEDORES DE IA
#   kind   cómo se habla con él: "ollama", "gemini", "anthropic" o "openai" (API compatible)
#   base   URL de la API · model  modelo por defecto
#   prefer patrones para elegir el mejor modelo de tu cuenta si el guardado no sirve
#   vision puede analizar capturas · no_temp  rechaza el parámetro «temperature»
# =============================================================================
PROVIDERS = {
    "ollama": dict(label="Ollama (en tu equipo, sin internet)", short="Ollama", kind="ollama",
                   group="local"),
    "motor": dict(label="Jarvis local (IA integrada: sin internet y sin Ollama)", short="Jarvis local", kind="openai", group="local",
                  base="http://127.0.0.1:8091/v1", no_key=True, local=True),                # 12.6: motor llama.cpp dentro de Jarvis
    "openai": dict(label="Personalizado (LM Studio u otro compatible con OpenAI)",
                   short="API personalizada", kind="openai", group="local", custom=True),
    "gemini": dict(label="Google Gemini", short="Gemini", kind="gemini", group="cloud",
                   model="gemini-3.5-flash-lite", vision=True,
                   prefer=[r"^gemini-[\d.]+-flash-lite$", r"^gemini-[\d.]+-flash$", r"^gemini-[\d.]+-flash"],
                   key_url="https://aistudio.google.com/apikey", key_hint="AIza…",
                   note="Tiene nivel gratuito. Conversación natural y puede ver la pantalla."),
    "anthropic": dict(label="Claude (Anthropic)", short="Claude", kind="anthropic", group="cloud",
                      base="https://api.anthropic.com/v1", model="claude-haiku-5-5", vision=True,
                      no_temp=True, prefer=[r"^claude-haiku", r"^claude-sonnet", r"^claude"],
                      key_url="https://console.anthropic.com/settings/keys", key_hint="sk-ant-…",
                      note="Muy natural en español y puede ver la pantalla. Pago por uso."),
    "chatgpt": dict(label="ChatGPT (OpenAI)", short="ChatGPT", kind="openai", group="cloud",
                    base="https://api.openai.com/v1", model="", vision=True, no_temp=True,
                    tokens_param="max_completion_tokens",
                    prefer=[r"^gpt-[\d.]+-mini$", r"^gpt-[\d.]+-nano$", r"^gpt-[\d.]+$"],
                    key_url="https://platform.openai.com/api-keys", key_hint="sk-…",
                    note="Pago por uso. Puede ver la pantalla."),
    "deepseek": dict(label="DeepSeek", short="DeepSeek", kind="openai", group="cloud",
                     base="https://api.deepseek.com", model="deepseek-flash",
                     prefer=[r"flash", r"chat", r"deepseek"],
                     key_url="https://platform.deepseek.com/api_keys", key_hint="sk-…",
                     note="Muy económico. No puede ver la pantalla."),
    "kimi": dict(label="Kimi (Moonshot AI)", short="Kimi", kind="openai", group="cloud",
                 base="https://api.moonshot.ai/v1", model="kimi-k3", no_temp=True,
                 prefer=[r"^kimi-k\d+(\.\d+)?$", r"^kimi", r"moonshot"],
                 key_url="https://platform.moonshot.ai/console/api-keys", key_hint="sk-…",
                 note="Si tu cuenta de Moonshot es de China, usa «Personalizado» con https://api.moonshot.cn/v1."),
    "nvidia": dict(label="NVIDIA Build (Kimi K3.1 Pro gratis)", short="NVIDIA", kind="openai", group="cloud",       # 12.44
                   base="https://integrate.api.nvidia.com/v1", model="moonshotai/kimi-k3.1-pro", no_temp=True,
                   prefer=[r"^moonshotai/kimi-k3\.1-pro$", r"^moonshotai/kimi-k3", r"^moonshotai/kimi"],
                   thinks=True, reasoning_effort="low", reasoning_re=r"kimi", min_tokens=4096,
                   key_url="https://build.nvidia.com/moonshotai/kimi-k3_1-pro", key_hint="nvapi-…",
                   note="Gratis con una cuenta de NVIDIA (piden verificar el celular). Límite de unas 40 peticiones por minuto. "
                        "Kimi siempre piensa antes de responder: escribe y razona muy bien, pero tarda más que Gemini para la voz."),
    "iteracompute": dict(label="IteraCompute (Qwen3.8 27B gratis)", short="IteraCompute", kind="openai", group="cloud",   # 12.48
                         base="https://api.iteracompute.com/v1", model="qwen/qwen3.8-27b", no_temp=True,
                         prefer=[r"^qwen/qwen3\.8-27b$", r"qwen3\.8", r"qwen"],
                         thinks=True, reasoning_effort="low", min_tokens=2048, max_out=8192, quick_no_think=True,
                         key_url="https://platform.iteracompute.com", key_hint="pega aquí tu clave",
                         note="Gratis cada mes (hasta 30 millones de tokens), sin tarjeta. Es un servicio nuevo y pequeño: "
                              "Jarvis lo usa también de respaldo si otra IA se llena o falla."),
    "sensenova": dict(label="SenseNova (SenseTime, gratis en beta)", short="SenseNova", kind="openai", group="cloud",   # 12.60
                      base="https://token.sensenova.ai/v1", model="sensenova-6.8-flash",
                      prefer=[r"^sensenova-6\.8-flash$", r"^sensenova-6\.8-flash-lite$", r"^sensenova-[\d.]+-flash", r"^sensenova-(?!u)"],
                      thinks=True, reasoning_effort="low", quick_effort="none", min_tokens=2048,
                      key_url="https://platform.sensenova.ai/console", key_hint="sk-…",
                      note="Gratis mientras dure la beta (unas 1.500 peticiones cada 5 horas) y puede ver imágenes. "
                           "Sus servidores están en China y filtra algunos temas: no lo uses para datos de estudiantes."),
    "zai": dict(label="Z.ai GLM (GLM-4.7 Flash gratis)", short="Z.ai GLM", kind="openai", group="cloud",     # 12.73
                base="https://api.z.ai/api/paas/v4", model="glm-4.7-flash",
                coding_base="https://api.z.ai/api/coding/paas/v4",
                # Z.ai no publica la lista de modelos de la cuenta: va fija, primero los gratis
                models=["glm-4.7-flash", "glm-4.5-flash", "glm-4.6v-flash", "glm-5.3-flash", "glm-5.3-flashx", "glm-5.3"],
                free_models=["glm-4.7-flash", "glm-4.5-flash", "glm-4.6v-flash"],
                prefer=[r"^glm-4\.7-flash$", r"^glm-4\.5-flash$", r"^glm-4\.6v-flash$"],
                vision=True, vision_model="glm-4.6v-flash", vision_re=r"\dv-|\dv$|^glm-5\.3-flash",
                glm_thinking=True,
                key_url="https://z.ai/manage-apikey/apikey-list", key_hint="pega aquí tu clave",
                note="GLM-4.7 Flash, GLM-4.5 Flash y GLM-4.6V Flash (este ve imágenes) son gratis; GLM-5.3 es de pago "
                     "y necesita saldo. La versión gratis atiende pocas peticiones a la vez: si se llena, Jarvis pasa "
                     "a otro modelo gratis. Empresa china (antes Zhipu AI): no la uses para datos de estudiantes."),
    "xai": dict(label="Grok (xAI)", short="Grok", kind="openai", group="cloud",
                base="https://api.grok.com/v1", model="", prefer=[r"^grok.*fast", r"^grok"],
                key_url="https://console.x.ai", key_hint="xai-…", note="Pago por uso."),
    "agnes": dict(label="Agnes AI (video gratis en promoción)", short="Agnes", kind="openai", group="cloud",   # 12.148: sobre todo para «haz la película con Agnes»
                  base="https://apihub.agnes-ai.com/v1", model="agnes-3.0-flash", manual=True,
                  prefer=[r"^agnes-3\.0-flash$", r"^agnes-[\d.]+-flash$"],
                  key_url="https://platform.agnes-ai.com", key_hint="sk-…",
                  note="Su IA de video y la de texto son gratis mientras dure la promoción, sin tarjeta. Empresa de Singapur: lo que envías gratis "
                       "puede usarse para entrenar sus modelos, así que no la uses para datos de estudiantes. Hay que ser mayor de 18 años. "
                       "Jarvis solo la usa si tú la eliges."),
    "mistral": dict(label="Mistral AI", short="Mistral", kind="openai", group="cloud",
                    base="https://api.mistral.ai/v1", model="mistral-small-latest",
                    prefer=[r"^mistral-small-latest$", r"-small-latest$", r"-latest$"],
                    key_url="https://console.mistral.ai/api-keys", key_hint="",
                    note="Empresa europea."),
    "groq": dict(label="Groq", short="Groq", kind="openai", group="cloud",
                 base="https://api.groq.com/openai/v1", model="",
                 prefer=[r"llama.*versatile", r"llama", r"gpt-oss", r"qwen"],
                 key_url="https://console.groq.com/keys", key_hint="gsk_…",
                 note="Respuestas muy rápidas con modelos abiertos."),
    "openrouter": dict(label="OpenRouter (cientos de modelos)", short="OpenRouter", kind="openai",
                       group="cloud", base="https://openrouter.ai/api/v1", model="openrouter/auto",
                       prefer=[r"^openrouter/auto$"],
                       key_url="https://openrouter.ai/keys", key_hint="sk-or-…",
                       note="Una sola clave para modelos de muchas marcas (Claude, GPT, Llama, DeepSeek…)."),
    # 12.120: «manual» = solo si tú la eliges (nunca de respaldo, ni en el consejo de IA); «only_models» = no sale de esos modelos
    "inferway": dict(label="Inferway (Qwen4 35B sin censura, gratis cada día)", short="Inferway (sin censura)", kind="openai", group="cloud",   # 12.121
                     base="https://api.inferway.ai/v1", model="qwen/qwen4-35b-a3b-uncensored", vision=True,
                     models=["qwen/qwen4-35b-a3b-uncensored"], only_models=True, manual=True,
                     prefer=[r"^qwen/qwen4-35b-a3b-uncensored$"], thinks=True, quick_no_think=True, min_tokens=2048,
                     key_url="https://inferway.ai/console/keys", key_hint="inferway_live_…",
                     note="Qwen4 35B A3B modificado para que casi no rechace preguntas: puede dar respuestas inapropiadas o peligrosas, "
                          "no lo uses con estudiantes ni para material de clase sin revisarlo. Gratis hasta 1,5 millones de tokens al día "
                          "(se renueva a las 7 p. m. de Colombia). Si le pones saldo a la cuenta, cobra por uso. "
                          "Jarvis solo lo usa si tú lo eliges."),
    "infron": dict(label="Infron (Qwen4 35B sin censura)", short="Infron (sin censura)", kind="openai", group="cloud",
                   base="https://llm.onerouter.pro/v1", model="qwen/qwen4-35b-a3b-uncensored", vision=True,
                   models=["qwen/qwen4-35b-a3b-uncensored", "qwen/qwen4-35b-a3b-uncensored:free"], only_models=True, manual=True,
                   prefer=[r"^qwen/qwen4-35b-a3b-uncensored"], thinks=True, reasoning_obj=True, min_tokens=2048,
                   key_url="https://infron.ai/dashboard/apiKeys", key_hint="pega aquí tu clave",
                   note="Qwen4 35B A3B modificado para que casi no rechace preguntas: puede dar respuestas inapropiadas o peligrosas, "
                        "no lo uses con estudiantes ni para material de clase sin revisarlo. Pago por uso y muy barato; la variante que "
                        "termina en «:free» no cobra por uso, pero pide 5 dólares de saldo en la cuenta (1.000 peticiones al día). "
                        "Jarvis solo lo usa si tú lo eliges."),
}
# Modelos de la lista que no sirven para conversar (imagen, audio, embeddings...)
MODEL_EXCLUDE = re.compile(r"embed|whisper|tts|video|audio|realtime|transcri|image|imagen|imagine|dall-e|"
                           r"moderation|search|guard|rerank|ocr|computer-use|live|robotics|"
                           r"nano-banana|omni|veo|lyria|orpheus|playai|codex", re.I)

# Regla fija: la IA sabe que lo que le llega por voz puede venir con errores de reconocimiento.
VOICE_RULE = (
    " Lo que dice el usuario te llega por reconocimiento de voz y puede traer errores: palabras "
    "parecidas, nombres mal escritos o frases cortadas (por ejemplo «guasa» o «wasap» es WhatsApp). "
    "Interpreta la intención más probable según el contexto. Solo si de verdad no se entiende, "
    "pide en una frase corta que lo repita."
)

DEFAULT_SETTINGS = {
    # General / HUD
    "theme": "cyan",
    "look": "stark",               # 12.151: «Cristal» en todas las ventanas (antes "clasico", el visor futurista); también "aurora"
    "look_12151": False,           # 12.151: ya se pasó al estilo nuevo (una sola vez; si luego eliges otro, se respeta)
    "look_chosen": False,          # 12.7: True cuando tú escoges el estilo en Ajustes (si no, se usa el clásico)
    "hud_start_size": "compacto",
    "hud_position": "inf-der",
    "hud_x": -1,
    "hud_y": -1,
    "hud_opacity": 82,
    "hud_dim_idle": True,
    "hud_on_top": True,
    "hud_transparent": True,       # False = fondo sólido (si la transparencia falla en ese equipo)
    "hud_hide_taskbar": True,
    "hud_start_hidden": False,     # arrancar en «modo sigilo»: oculto, escuchando
    "startup_announce": True,      # confirmar por voz que el núcleo se cargó
    "output_dir": (os.path.join(APP_DIR, "Documentos Jarvis") if PORTABLE
                   else os.path.join(os.path.expanduser("~"), "Documents", "Jarvis")),
    "talleres_dir": "",            # carpeta de formularios/talleres HTML (vacío = Documentos\\Jarvis\\Talleres)
    # Voz
    "tts_enabled": True,
    "tts_backend": "edge",         # "edge" (online), "piper" (offline) o "gemini" (muy natural, con tu clave)
    "gemini_tts_voice": "Charon",
    "gemini_tts_model": "gemini-3.8-flash-lite-tts",
    "gemini_tts_style": "natural, cálido y conversacional, a buen ritmo, con acento latinoamericano",
    "tts_voice": "es-CO-GonzaloNeural",   # 12.56: colombiana por defecto (antes Álvaro, de España)
    "voice_co_done": False,        # 12.56: ya se pasó una vez la voz de España a la colombiana
    "tts_tone_auto": True,         # 12.56: con la voz de Gemini, el tono cambia según lo que dice
    "empathy": True,               # 12.56: si suenas cansado, estresado o contento, responde primero como persona
    "verify_facts": True,          # 12.56: datos que cambian (cargos, precios, resultados): buscar antes de responder
    "piper_voice": "",             # ruta a un modelo .onnx de Piper (vacío = busca en recursos\\piper)
    "tts_rate": 0,
    "tts_volume": 0,
    "tts_pitch": 0,
    # Escucha
    "mic_enabled": True,
    "mic_device": -1,
    "wake_word_enabled": True,
    "wake_words": "jarvis, yarvis, harvis, charvis, yarbis, asistente",
    "wake_window": 10,
    "followup_listen": 6,
    "listen_mode": "auto",         # "auto" (en vivo si hay clave de Gemini), "vivo" o "clasico"
    "live_model": "gemini-3.8-live",
    "live_version": "nueva",       # 12.126: "nueva" (Gemini Live 1; sin cuota, la 4; si falla, la 3.8) o "estable" (solo la 3.8)
    "live_version_126": False,     # ya se pasó una vez a la nueva
    "notice_learn": True,          # 12.126: aprende cuáles avisos propios te sirven en el momento
    "notice_digest": "12:30, 17:30",
    "live_idle": 15,               # segundos de silencio para cerrar la conversación en vivo
    "live_search": True,           # en vivo puede buscar en Google datos actuales
    "live_barge_level": 30,
    "live_provider": "gemini",     # "gemini" (gratis), "openai" (ChatGPT, de pago) o "deepgram" (con crédito)
    "live_fallback": True,         # si el elegido falla, probar los otros que tengan clave
    "nl_understand": True,         # 12.27: entender lenguaje natural (la IA traduce tu frase a la orden de Jarvis)
    "privacy_students": True,      # 12.32: los nombres de tus estudiantes salen a la nube como «Estudiante 1»…
    "privacy_local_first": False,  # …o, si lo activas y tienes IA local, ni siquiera salen
    "ai_daily_limit": 0,           # 12.32: tope de llamadas a la IA al día (0 = sin tope); avisa al 80 %
    "project_report": True,        # 12.31: al terminar un proyecto, un informe que une todo
    "project_review": True,        # 12.31: …y un revisor que lo compara con lo que produjo cada paso
    "phrase_tips": True,           # 12.26: si la IA tuvo que adivinar, una vez al día te enseña la frase directa
    "tip_last": "",
    "skill_of_day": True,          # 12.26: en el resumen de la mañana, una habilidad que quizá no conoces
    "skill_day_seen": [],
    "live_headset": False,         # 12.18.1: con audífonos, hablarle fuerte también lo interrumpe en vivo (con parlantes solo «Jarvis, …»)
    "video_mute_mic": True,        # 12.22: el micrófono no escucha mientras suena un video en el HUD
    "morning_catchup": True,       # 12.22: si abres después de la hora del reporte, te lo da al abrir (hasta el mediodía)
    "instant_answers": True,       # 12.20: lo que no necesita IA se responde al instante (hora mundial, unidades, fechas, azar…)
    "openai_live_model": "gpt-realtime",
    "openai_live_voice": "marin",
    "deepgram_api_key": "",
    "deepgram_voice": "aura-2-celeste-es",
    "deepgram_think_model": "gpt-4o-mini",        # volumen de tu voz para interrumpirlo mientras habla (en vivo)          # segundos que sigue escuchando tras responder (0 = siempre decir «Jarvis»)
    "barge_in": True,              # poder interrumpirlo mientras habla («Jarvis, para» o una pregunta nueva)
    "mic_sensitivity": 0,          # 0 = no filtra (recomendado); subirlo ignora sonidos lejanos/flojos
    "require_hotkey": False,       # solo escuchar tras pulsar Ctrl+Alt+Espacio (anti ambiente total)
    "min_command_chars": 2,        # descarta transcripciones demasiado cortas (ruidos sueltos)
    "stt_backend": "vosk",         # "vosk" (ligero) o "whisper" (más preciso, más pesado)
    "whisper_model": "base",       # tiny / base / small
    "stt_refine": "auto",          # 2ª etapa para las frases dirigidas a Jarvis: auto | gemini | whisper | off
    # IA
    "ai_provider": "ollama",       # cualquiera de PROVIDERS
    "assistant_style": "normal",   # 12.52: estilo de respuesta: normal, breve, amable, divertido o formal
    "ai_heavy_provider": "auto",
    "ai_heavy_model": "",
    "ai_auto": True,               # 12.155: Jarvis escoge la IA: con internet, la que tenga cupo; sin internet, la de tu equipo que mejor haga cada trabajo
    "ai_backup_provider": "auto",  # 12.48: si tu IA se llena o se cae: "auto" (otra gratis con clave: Gemini, NVIDIA, IteraCompute), "off" o un proveedor          # 12.47: modelo para los trabajos pesados (vacío = el del proveedor)   # 12.46: IA para trabajos pesados en segundo plano: "auto" (Kimi en NVIDIA si hay clave), "off" o un proveedor
    "ollama_host": "http://127.0.0.1:11434",
    "ollama_model": "llama3.2",
    "offline_auto": True,          # sin internet: usar la IA de tu equipo (Ollama) y la voz Piper
    "offline_model": "",
    "motor_model": "",             # 12.6: el modelo .gguf de la IA integrada (vacío = el que esté descargado)
    "motor_autostop": True,
    "motor_threads": 0,            # 12.41: núcleos para la IA integrada (0 = los físicos; lo ajusta «optimiza la IA local»)
    "motor_mtp_n": 0,              # 12.41: palabras que adivina por paso (decodificación especulativa; 0 = apagada)
    "motor_kv": "",                # 12.41: memoria del contexto comprimida («q8_0») en equipos con poca RAM
    "motor_mini": False,           # 12.41: cerebro mini (Qwen3.5 0.8B) para entender las órdenes; la grande responde
    "motor_tuned": "",             # 12.41: resumen de la última prueba de velocidad
    "motor_backend": "auto",       # 12.7: "auto" (la más rápida: tarjeta gráfica o procesador), "gpu" o "cpu"        # 12.6: apagar la IA integrada a los 20 min sin uso (libera memoria)
    "update_repo": "zaiddia/Jarvis",  # repositorio de GitHub con las versiones (usuario/nombre)
    "update_auto": True,           # mirar una vez al día si hay versión nueva (solo avisa)
    "github_api_key": "",          # solo para repositorios privados
    "backup_auto": True,           # copia de seguridad automática cada semana
    "backup_dir": "",              # carpeta de copias ("" = Documentos\\Jarvis\\Respaldos)
    "backup_secrets": False,       # incluir las claves de API en las copias           # modelo de Ollama para ese caso ("" = el que tengas instalado)
    "openai_base_url": "http://127.0.0.1:1234/v1",
    "openai_model": "",
    "openai_api_key": "",
    "gemini_api_key": "",
    "gemini_model": PROVIDERS["gemini"]["model"],
    "ai_temperature": 0.7,
    "history_turns": 6,
    "system_prompt": DEFAULT_SYSTEM_PROMPT,
    "steam_use_ai": True,
    # Control del PC
    "ai_router": True,
    "custom_commands": "",
    # Integraciones
    "notes_notice_min": 30,        # aviso N minutos antes de una nota con hora (0 = solo a la hora)
    "notes_ai_context": True,      # la IA conoce tus notas para contestar «¿cuándo era…?»
    "calendar_urls": "",           # enlaces iCal (secretos) de tus calendarios, uno por línea
    "calendar_notice_min": 10,     # aviso antes de cada evento con hora (0 = sin aviso)
    "aula_docente": "",            # encabezado del material de clase
    "aula_institucion": "",
    "aula_open_docs": True,        # abrir el Word al terminar de generarlo
    "aula_auto_open": True,        # abrir el tablero del aula al sortear, hacer grupos...
    "camera_index": 0,             # cámara para revisar trabajos (0 = la integrada)
    "copilot_enabled": False,      # copiloto: mira la pantalla y sugiere mientras trabajas
    "copilot_interval": 5,         # minutos entre miradas
    "copilot_speak": False,        # decir las sugerencias en voz alta (si no, solo en el HUD)
    "copilot_context": "",         # en qué trabajas (ayuda a que las sugerencias sean útiles)
    "vision_model": "moondream",   # modelo de visión de Ollama (moondream, llava, llama3.2-vision)
    "contacts": "",                # agenda: "Juan = +573001112233" (una por línea)
    "telegram_token": "",          # token del bot de Telegram (@BotFather)
    "telegram_chat": "",           # chat id a donde enviar (y el único que puede darle órdenes)
    "telegram_remote": False,      # recibir órdenes desde Telegram (solo de ese chat)
    "telegram_alerts": True,       # enviar recordatorios, avisos del calendario y temporizadores al celular
    "weather_city": "",            # ciudad para el clima («Bogotá», «Medellín»…)
    "morning_weather": True,       # clima en el reporte de la mañana
    "morning_news": False,         # noticias en el reporte de la mañana
    "news_feeds": "",              # direcciones RSS (una por línea); vacío = Google Noticias Colombia y BBC Mundo
    "quake_alerts": False,         # avisar de sismos (datos del USGS, gratis)
    "quake_min_mag": 4.5,          # magnitud mínima para el aviso suave
    "address_name": "",            # cómo quieres que Jarvis te trate ("profe", tu nombre…)
    "email_address": "",           # tu Gmail para enviar correos por voz
    "email_app_password": "",      # contraseña de aplicación (16 letras), no tu clave normal
    "email_sender_name": "",       # con qué nombre firmas los correos
    "email_book": "",              # agenda de correos: "Coordinadora = ana@colegio.edu.co" (una por línea)
    "spotify_client_id": "",       # opcional: para reproducir por nombre con la API
    "spotify_client_secret": "",
    # 7.0: Jarvis habla primero (con criterio)
    "proactive_enabled": True,     # avisos proactivos (pausas, batería, lluvia, saludo, ofrecer rutinas)
    "proactive_quiet": "21:30-06:30",   # horas en las que nunca habla por su cuenta
    "proactive_max": 12,           # como mucho tantos avisos al día
    "proactive_breaks": True,      # recordar pausas
    "proactive_break_min": 120,    # tras cuántos minutos seguidos en el equipo
    "proactive_battery": True,     # batería baja sin cargador
    "proactive_rain": True,        # lluvia a la hora de salida
    "proactive_greeting": True,    # saludo del primer uso del día
    "proactive_offer_routines": True,   # «¿activo el modo clase?» antes de un evento del calendario
    "leave_time": "",              # hora a la que sueles salir («12:30»), para avisar de lluvia
    # 7.0: diario, tarjetas, conectores, panel del celular
    "diary_enabled": True,         # anotar lo que haces con Jarvis («¿qué hice ayer?»)
    "diary_days": 30,              # cuántos días guardar
    "hud_cards": True,             # tarjetas holográficas en el HUD
    "onboarding_done": False,      # 7.1: ya vio la bienvenida (la primera vez se abre sola)
    "windows_integration": False,  # 7.2: clic derecho, Win+R «jarvis», enlaces jarvis:// y lista de saltos
    "windows_toasts": True,        # 7.2: los avisos también como notificación de Windows
    "learn_enabled": True,         # 7.4: aprende tus costumbres y propone rutinas
    "history_enabled": True,       # 7.4: historial de conversaciones buscable («¿qué te dije sobre…?»)
    "history_days": 180,           # cuántos días guardarlo
    "memory_semantic": True,       # buscar también por significado (con Gemini u Ollama, si los tienes)
    "tool_select": True,           # 7.5: la IA solo ve las herramientas que tienen que ver con la orden
    "tool_select_max": 20,         # cuántos conectores como mucho (las acciones propias van siempre)
    "approvals_telegram": True,    # 7.6: las aprobaciones también llegan a Telegram (si está conectado)
    "project_parallel": 3,         # 7.6: cuántos sub-agentes trabajan a la vez en un proyecto
    "email_read": True,            # 7.7: leer tu bandeja (IMAP) cuando se lo pides
    "email_days": 3,               # cuántos días de correos revisa
    "calendar_create": "google",   # 7.7: dónde crear los eventos: "google" (abre Google Calendar) o "ics" (Outlook/Calendario)
    "classroom_client_id": "",     # 7.8: Google Classroom (ID de cliente OAuth «App de escritorio»)
    "classroom_client_secret": "",
    "classroom_refresh": "",       # el permiso que guarda Jarvis al conectar (no tu contraseña)
    "risk_grade": 3.0,             # 7.8: promedio por debajo del cual un estudiante está en riesgo
    "risk_absences": 3,            # fallas a partir de las cuales avisa
    "risk_alerts": True,           # resumen de estudiantes en riesgo los viernes por la tarde
    "memory_proactive": True,      # 7.8: la IA recuerda sola lo relacionado que le contaste antes
    "telegram_voice_reply": True,  # 7.9: a una nota de voz por Telegram, responder también con voz
    "whatsapp_phone": "",          # 7.9: avisos al WhatsApp (CallMeBot): tu número con +57
    "whatsapp_apikey": "",
    "whatsapp_alerts": True,
    "image_model": "",             # 7.9: modelo de imágenes de Gemini (vacío = el que tenga tu cuenta)
    "qwen_img_file": "", "qwen_img_secs": 0, "qwen_img_offload": False,     # 12.102: Qwen Image en tu PC
    "image_provider": "auto",      # 11.7: "auto" (Gemini o ChatGPT, el que tenga clave), "gemini" o "chatgpt"
    "image_model_sensenova": "",   # 12.61: modelo de imágenes de SenseNova (vacío = sensenova-u1.5-lite)
    "fish_api_key": "",            # 12.68: voz de Fish Audio (clave de fish.audio)
    "fish_voice": "",              # 12.68: código de la voz escogida en fish.audio (vacío = la de Fish por defecto)
    "zai_coding": False,           # 12.73: la clave de Z.ai es del «GLM Coding Plan» (usa su otra dirección)
    "img_local_backend": "gpu",    # 12.74: el generador de imágenes de tu PC: "gpu" (Vulkan) o "cpu" (el más rápido en la prueba)
    "img_private": False,          # 12.74: las fotos que subes se editan solo en tu PC (nunca salen a internet)
    "lock_active": False,          # 12.79: Jarvis bloqueado (lo privado pide el PIN)
    "lock_pin_hash": "",           # 12.79: la huella del PIN (PBKDF2), nunca el PIN
    "lock_on_projector": True,     # 12.79: al abrir el proyector, bloquear solo (si hay PIN)
    "panels": [],                  # 12.79: los paneles fijos [{id, nombre, bloques}]
    "image_refs": [],              # 12.79: fotos de referencia [{nombre, ruta, fecha}]
    "music_lists": {},             # 12.79: listas de música guardadas
    "visual_answers": True,        # 12.81: respuestas con dibujo (barras, línea de tiempo, pasos)
    "dictation_clean": True,       # 12.81: dictado limpio (sin muletillas, con «coma» y «punto»)
    "quality_check": True,         # 12.77: control de calidad del material (clave con cálculo exacto, texto, letras repartidas)
    "quality_second": True,        # 12.77: y una segunda IA resuelve las preguntas sin ver la clave
    "tip_day_last": "",            # 12.77: el día en que se mostró el truco del día
    "answer_cache": True,          # 12.76: las preguntas de saber general que repites salen al instante (solo en memoria)
    "battery_smart": True,         # 12.76: con el portátil desconectado, la IA de la nube en vez de la del PC
    "ai_lite": "auto",             # 12.75: modo ligero para la IA de tu PC: "auto" (modelos pequeños), "on" u "off"
    "ai_code_provider": "auto",    # 12.74: la IA para generar y revisar código: "auto" (la mejor que tengas), "off" o un proveedor
    "fish_paid": False,            # 12.68: si se acaba lo gratis, usar el modelo de pago
    "ack_still": True,             # 12.68: «sigo en eso» si la respuesta tarda
    "vacation_until": "",          # 12.70: modo vacaciones hasta esa fecha (AAAA-MM-DD)
    "vacation_warned": "",
    "year_reminder": "",           # 12.70: el día que vuelven los docentes: cargar las listas nuevas
    "smart_tools": True,           # 12.71: cuentas, fechas y unidades exactas para la IA
    "smart_think": True,           # 12.71: lo difícil piensa más
    "smart_review": True,          # 12.71: doble revisión en salud, dinero y leyes
    "smart_visual": True,          # 12.71: mostrar la gráfica o sugerir la simulación
    "smart_weekly": True,          # 12.71: autoexamen de los domingos
    "smart_weekly_last": "",
    "image_model_openai": "",      # 11.7: modelo de imágenes de ChatGPT (vacío = el más nuevo de tu cuenta, p. ej. gpt-image-2)
    "sync_folder": "",             # 7.9: carpeta compartida (OneDrive…) para usar Jarvis en varios equipos
    "encrypt_secrets": True,       # 8.0: claves cifradas con la protección de Windows (no en modo USB)
    "checked_version": "",         # 8.0: versión con la que ya se hizo la revisión tras actualizar
    "schedule_auto_course": True,  # 8.1: el curso activo del aula sigue tu horario
    "schedule_warn": False,        # 8.1: avisarme 5 minutos antes de cada clase
    "weekly_summary": True,        # 8.3: resumen de la semana al celular
    "weekly_day": "viernes",
    "weekly_hour": 16,
    "auto_backup": True,           # 12.38: cada viernes, Excel de notas y asistencia (una hoja por curso, resumen por grado)
    "auto_backup_last": "",
    "docente_friday": True,        # 12.38: resumen docente del viernes por grado y curso (Word + WhatsApp)
    "docente_friday_hour": 14,
    "docente_friday_last": "",
    "night_prep": True,            # 12.38: en la noche, el plan de las clases de mañana que aún no tengan material
    "night_prep_hour": 19,
    "night_prep_last": "",
    "close_followups": True,
    "project_auto_resume": True,   # 12.39: un proyecto cortado (reinicio, apagón) sigue solo desde su último paso       # 12.38: tras el cierre, proponer boletines y planes de recuperación de cada curso
    "weekly_sent": "",
    "update_night": True,          # 8.3: instalar de noche las versiones nuevas (con copia de seguridad)
    "google_scopes": "",           # 8.5: permisos que diste al conectar tu cuenta de Google (Gmail, Classroom, Forms)
    "hud_text_size": "normal",     # 11.8: tamaño de la letra del HUD: "normal", "grande" o "proyector"
    "orb_3d": False,               # 12.110: el orbe como esfera 3D de partículas con anillos
    "orb_beat": False,             # 12.110: el orbe palpita al ritmo de la voz de Jarvis
    "orb_size": 1.0,               # 12.116: tamaño del orbe nativo (0,6 a 1,8)
    "orb_hide_fullscreen": True,   # 12.116: se esconde con videos, presentaciones o juegos en pantalla completa
    "orb_native": True,            # 12.114: el orbe flotante con transparencia real (sin recuadro); False = el de página
    "orb_panel_auto": False,       # 12.113: el orbe flotante abre solo su panel con cada respuesta (si no: tocarlo)
    "hud_avatar": False,           # 12.0: rostro holográfico en lugar del reactor
    "night_shift": False,          # 12.0: turno de noche (prepara las clases de mañana, califica y redacta; todo con aprobación)
    "night_hour": 21,              # 12.0: desde qué hora trabaja de noche
    "night_quiz": True,            # 12.0: en el turno de noche, también la evaluación corta de cada clase
    "night_slides": True,          # 12.0: … y las diapositivas
    "night_grade": True,           # 12.0: … califica las fotos de «Por calificar»
    "night_parents": True,         # 12.0: … y redacta los mensajes a padres de quien viene bajando
    "night_last": "",
    "adventure_secs": 60,          # 12.0: segundos por puerta en la aventura matemática
    "adventure_voice": True,       # 12.0: Jarvis narra los capítulos de la aventura
    "ack_enabled": True,           # 12.1: cero silencio: frase corta al instante si la IA va a tardar
    "ack_ms": 700,                 # 12.1: a partir de cuántos milisegundos de espera la dice
    "turn_smart": True,            # 12.1: espera a que termines si la frase quedó colgando («haz un quiz de… eh…»)
    "turn_hold": 1.6,              # 12.1: cuántos segundos espera
    "chain_enabled": True,         # 12.1: varias órdenes en una frase
    "one_call": True, "calc_warm": True,              # 12.107: entender y responder en una sola llamada a la IA
    "show_sources": True,          # 12.105: fuentes debajo de las respuestas (en el chat, no se dicen)
    "calc_code": True, "agent_enabled": True, "consejo_auto": False, "consejo_modo": "varias",   # 12.104: más inteligente
    "brain_enabled": True,         # 12.1: dos cerebros (modelo rápido para lo simple)
    "ai_fast_model": "",           # 12.1: el modelo rápido ("" = lo elige solo; "off" = nunca)
    "panel_enabled": True,         # 12.1: respuestas interactivas en el HUD
    "memory_consolidate": True,    # 12.1: memoria que se ordena sola cada noche
    "memory_last": "",
    "kokoro_voice": "dora",        # 12.1: voz de Kokoro (dora o alex)
    "agent_browser": "",           # 12.2: navegador del agente de plataformas ("" = Edge en Windows; o "chrome", o la ruta del .exe)
    "voice_only": False,           # 12.129: solo hacerle caso a la voz que aprendió
    "meeting_keep_audio": False,   # 12.128: guardar el audio de las reuniones después de sacar el acta
    "fast_fixed": True,            # 12.127: las órdenes fijas («sube el volumen») no esperan la segunda transcripción
    "plan_start": "07:00",         # 12.124: el plan del día usa los ratos libres entre estas horas
    "plan_end": "18:00",
    "self_repair": True,           # 12.123: revisar una vez al día los errores que se repiten y proponer arreglos
    "agent_headless": False,       # 12.2: sin ventana (solo para pruebas)
    "platform_url": "",            # 12.2: otra plataforma de notas (vacío = Zeti)
    "hud_subtitles": True,         # 8.6: subtítulos de lo que dice Jarvis, palabra por palabra
    "hud_expanded": "amplio",      # 9.1: tamaño del HUD expandido (estrecho, amplio o grande)
    "hud_favorites": "",           # 9.2: órdenes favoritas (una por línea), como botones en el HUD
    "hud_auto_hide": True,         # 12.13: el HUD se esconde como píldora en el borde derecho
    "orb_float": False,            # 12.89: el orbe flotante (en vez del HUD)
    "orb_mode": "sigue",           # 12.89: sigue (te acompaña), fijo (quieto) o borde (asomado a la derecha)
    "orb_color": "aurora",         # 12.89: aurora, violeta, esmeralda, fuego, rosa o dorado
    "orb_pos": "",                 # 12.89: dónde lo dejaste («x,y», píxeles de Windows)
    "net_keepalive": True,         # 12.93: reutilizar la conexión con la IA de internet y abrirla al oír «Jarvis»
    "xfer_folder": "",             # 12.96: dónde llega lo que manda el celular ("" = Descargas › Del celular)
    "netmon_on": True,             # 12.96: anotar las caídas del internet
    "netmon_speeds": 3,            # 12.96: mediciones de velocidad al día (0 = ninguna; cada una gasta unos 30 MB)
    "netmon_plan": 0,              # 12.96: megas del plan contratado (para comparar)
    "lan_watch": False,            # 12.96: avisar si se conecta un aparato nuevo a la wifi de la casa
    "wall_daily": False,           # 12.96: fondo de pantalla nuevo cada día
    "wall_source": "bing",         # 12.96: bing, nasa o alternar
    "cine_app": "netflix",         # 12.101: la app que abre «modo cine» en la tele
    "cine_apagar_tele": True,      # 12.101: «se acabó la película» apaga la tele
    "cine_wait": 6,                # 12.101: segundos que espera a que la tele prenda antes de abrir la app
    "oficios_recordar": True,      # 12.101: recordatorio diario de los oficios que faltan
    "oficios_hora": "18:00",       # 12.101: a qué hora
    "hud_hide_secs": 5,            # 12.13: segundos sin usarlo antes de esconderse
    "dnd_auto": True,              # 12.16: no molestar solo en clase y en videollamadas
    "drive_auto": False,           # 8.7: subir a tu Drive cada material que Jarvis cree
    "drive_folder_id": "",
    "drive_docente": True,         # 12.37: el material del colegio va solo a su carpeta del Drive docente (si Google está conectado)
    "zeti_since": "",              # 8.7: notas desde esta fecha (AAAA-MM-DD), p. ej. el inicio del periodo
    "zeti_order": "lista",         # «lista» (como está el curso en Jarvis), «apellido» o «alfabetico» (ya escritos Apellidos Nombres)
    "zeti_weights": "35,30,30,5",  # 10.1: Conocer, Hacer, Ser y Autoevaluación (%)
    "zeti_url": "https://www.zeti.co/calificaciones/",
    "scale_superior": 4.5,         # 10.1: escala de desempeño de la institución
    "scale_alto": 4.0,
    "scale_basico": 3.0,
    "subjects": "Matemáticas: Matemáticas, Aritmética, Álgebra, Geometría, Estadística, Trigonometría, Cálculo\nTecnología e Informática: Tecnología e Informática, Tecnología, Informática, Sistemas",  # 10.4: tus áreas y asignaturas
    "course_subjects": "",         # 10.4: «7A: Matemáticas, Tecnología e Informática» (si no, se toma del horario)
    "subject_current": "",
    "practice_goal": 20,           # 10.7: puntos de práctica con el tutor para el 5,0 (acertar a la primera = 1, con pista = ½)         # 10.4: la asignatura escogida («estamos en tecnología»)
    "period_current": 1,           # 10.2: periodo en curso (para el acumulado del año)
    "zeti_period_weights": "34,33,33",  # 10.2: peso de cada periodo en el año (%)
    "school_weeks": 40,            # 10.8: semanas de clase del año
    "year_start": "",              # 10.8: primer día de clases (AAAA-MM-DD), para saber en qué semana vas
    "area_plan": "",               # 10.8: el plan de área de tu institución (opcional), base de la planeación anual
    "zeti_comma": True,            # definitivas con coma decimal (4,5)
    "recovery_days": 10,           # 8.8: plazo de los planes de recuperación
    "live_quiz_secs": 30,          # 8.8: segundos por pregunta en el quiz en vivo
    "protect_students": False,     # 8.9: cifrar notas, observador, cursos y diario de clase
    "data_key": "",                # 8.9: clave de esos datos (se guarda cifrada con la protección de Windows)
    "backup_drive": True,          # 8.9: cada copia de seguridad también a tu Drive (si conectaste Google)
    "drive_backup_folder_id": "",
    "drive_backup_keep": 10,
    "cloud_nightly": True,         # 12.8: copia cifrada cada noche en tu Drive (necesita Google y la clave de las copias)
    "cloud_pass": "",              # 12.8: la clave de esas copias (la eliges tú; sin ella no se abren, ni en Google)
    "cloud_hour": 21,              # 12.8: desde esta hora se hace la copia de la noche
    "cloud_last": "",              # 12.8: cuándo se subió la última copia cifrada
    "cloud_last_error": "",
    "assistant_mode": "auto",      # 12.9: auto | docente | general
    "school_wifi": "",             # 12.9: el Wi-Fi del colegio (con él, modo docente); varios separados por coma
    "battery_alerts": True,        # 12.9: avisar con la batería baja
    "battery_low": 20,
    "gemini_video_cap": 5,                      # 12.145: dólares al mes, como máximo, en videos con las API de Gemini y Grok
    "auto_review": True,           # 12.156: las automatizaciones y tareas se revisan solas (proponen; tú decides)
    "shh_stop": True,              # 12.156: callarlo con un «shhh»
    "google_others": "",          # 12.161: las otras cuentas de Google (secreto)
    "google_name": "",            # cómo le dices a la cuenta principal («colegio»)
    "persona_who": "jarvis",      # 12.161: con quién hablas (Atenea, Orión…)
    "persona_before": "",         # cómo tenías la voz, el color y el nombre antes de cambiar
    "win_errors": True,           # 12.161: avisar de los errores importantes de Windows
    "map3d_start": "",            # 12.161: desde dónde sales en el mapa 3D
    "remind_offer": True,         # 12.160: «¿te lo recuerdo?»
    "live_translate": True,       # 12.160: el intérprete traduce mientras hablas
    "nl_decide": True,            # 12.160: el decisor de Gemini para entender órdenes
    "guide_on": True,             # 12.159: la pista de qué usar encima de donde escribes
    "guide_mute": "",
    "ai_relay": True,             # 12.159: si tu IA se demora, contesta la que llegue primero
    "glass_desktop": True,        # 12.159: el cristal deja ver tu fondo de escritorio
    "glass_level": 60,
    "glass_fx": "auto",
    "app_rules": "",              # 12.158: «Programa = nunca» o «Programa = pregunta», uno por línea
    "tr_precisa": True,
    "tr_vocab": "",
    "podcast_ask": True,           # 12.156: los estudiantes pueden preguntar en el pódcast
    "daily_check": True,           # 12.154: el repaso de cada noche
    "suggest_on": False,           # 12.154: autocompletar en cualquier programa
    "suggest_daily": 200,          # …como mucho tantas consultas a la IA al día
    "suggest_exclude": "",         # …programas donde no
    "seen_on": False,              # 12.154: la memoria de lo que viste en pantalla
    "seen_days": 30,
    "seen_exclude": "",
    "inbox_chats": False,          # 12.154: WhatsApp y otros chats en la bandeja (de las notificaciones de Windows)
    "video_service": "flow",                    # 12.149: con quién se hace «haz la película» si no lo dices
    "video_grok": "720p",                       # 12.149: calidad de siempre de cada servicio de pago
    "video_gemini": "720p",
    "gemini_video_spent": {},                   # 12.145: lo gastado este mes (estimado hacia arriba)
    "flow_project": "",                         # 12.144: tu proyecto de Google Flow (solo el enlace)
    "phone_screen": False,                      # 12.143: ver y manejar este PC desde la app del celular (con PIN)
    "face_guard": False,                        # 12.139: bloquear lo privado cuando no te vea la cámara
    "face_away": 60,                            # 12.139: segundos sin verte antes de bloquear
    "learn_paths": True,                        # 12.138: el superagente guarda cómo hizo cada encargo que salió bien
    "initiative": "",                           # 12.138: trabajar por su cuenta: "" (falta preguntar) · "on" · "off"
    "initiative_max": 6,                        # 12.138: consultas a la IA al día para eso
    "focus_nudge": True,                        # 12.137: un toque de atención si te distraes en modo concentración
    "focus_distractions": "youtube, facebook, instagram, tiktok, whatsapp, twitter, netflix, x.com, telegram",
    "ha_url": "",                  # 12.9: tu Home Assistant, p. ej. http://192.168.1.20:8123
    "ha_token": "",                # 12.9: token de acceso de larga duración (secreto)
    "attention_pulse": True,       # 9.3: cada hora, avisar solo de lo nuevo que necesita tu atención
    "attention_from": 7,
    "attention_to": 19,
    "attention_weekend": False,
    "attention_phone": False,      # …y mandarlo también al celular (siempre, aunque estés en el computador)
    "phone_away": True,            # 12.55: lo proactivo, lo importante y los recordatorios, al celular solo cuando no estás
    "phone_away_min": 10,          # …tras tantos minutos sin usar el computador
    "phone_away_max": 10,          # …como mucho tantos avisos al día (los recordatorios tuyos no cuentan)
    "nl_memo": True,               # 12.55: recordar las frases que la IA ya entendió, para ir directo la próxima vez
    "lessons_learn": True,         # 9.4: proponer lecciones cuando corriges a Jarvis
    "watch_hours": 6,              # 9.4: cada cuántas horas revisar las páginas vigiladas
    "morning_voice_note": True,    # 9.5: el reporte de la mañana también como nota de voz en Telegram
    "style_learn": True,           # 9.5: aprender tu forma de escribir de lo que envías con Jarvis
    "early_alerts": True,          # 9.7: alertas tempranas (quién viene bajando o faltando) y celebraciones
    "early_last": "",              # 9.7: último día en que avisó de las tendencias
    "week_prep": True,             # 9.8: el domingo propone preparar la semana (planes y evaluaciones por curso)
    "week_prep_hour": 17,          # 9.8: a partir de qué hora del domingo
    "week_prep_quiz": True,        # 9.8: incluir una evaluación corta por curso
    "week_prep_last": "",
    "period_end": "",              # 9.8: fecha de cierre del periodo (AAAA-MM-DD)
    "period_name": "",             # 9.8: p. ej. «Periodo 3»
    "period_closed": "",
    "period_warned": "",
    "inbox_drafts": True,          # 9.8: en la mañana redacta las respuestas de los correos que lo piden (por aprobar)
    "inbox_hour": 6,               # 9.8: desde qué hora de la mañana
    "inbox_max": 5,                # 9.8: máximo de respuestas por mañana
    "inbox_last": "",
    "persona_auto": True,          # 9.9: personalidad según el momento (breve en clase, concentrado, relajado)
    "orb_day_color": True,         # 9.9: el reactor cambia de color según cómo viene el día
    "retro_year": "",              # 9.9: año en que ya propuso la retrospectiva
    "mcp_servers": "",             # conectores MCP (JSON con el formato de Claude Desktop)
    "mcp_trusted": "",             # conectores que no piden confirmación (nombres separados por comas)
    "mcp_server_enabled": False,   # dejar que otras IA (Claude Desktop…) usen Jarvis por MCP
    "mobile_enabled": False,       # panel en el celular por la wifi de casa
    "mobile_port": 5055,
    "mobile_net": False,           # 12.162: que el celular también llegue por internet (cifrado, por ntfy.sh)
    "mobile_token": "",            # código secreto del panel (se genera solo)
    # Rutinas
    "morning_enabled": True,
    "morning_time": "07:30",
    "alarm_sound": "",           # vacío = automático (recursos\\sirena.mp3)
}
# Clave y modelo de cada proveedor en la nube: «deepseek_api_key», «deepseek_model»...
for _pid, _sp in PROVIDERS.items():
    if _sp["group"] == "cloud":
        DEFAULT_SETTINGS.setdefault(f"{_pid}_api_key", "")
        DEFAULT_SETTINGS.setdefault(f"{_pid}_model", _sp.get("model", ""))
API_KEY_FIELDS = tuple(k for k in DEFAULT_SETTINGS if k.endswith("_api_key"))
# Nunca salen hacia las páginas (solo «guardado sí/no»): claves y el enlace secreto del calendario
SECRET_FIELDS = API_KEY_FIELDS + ("calendar_urls", "telegram_token", "email_app_password", "mobile_token",
                                   "classroom_client_secret", "classroom_refresh", "whatsapp_apikey", "data_key", "google_others", "cloud_pass", "ha_token", "lock_pin_hash") + (
    ("spotify_client_secret",) if "spotify_client_secret" in DEFAULT_SETTINGS else ())
AI_SETTING_KEYS = ({"ai_provider", "ollama_host", "ollama_model", "openai_base_url", "zai_coding"}
                   | set(API_KEY_FIELDS) | {f"{p}_model" for p in PROVIDERS})
# Modelos por defecto antiguos que ya no admiten claves nuevas: se migran al actual.
LEGACY_DEFAULT_MODELS = {"gemini_model": ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash")}

RANGES = {
    "suggest_daily": (0, 2000), "seen_days": (1, 180),              # 12.154
    "gemini_video_cap": (0, 300),
    "tts_rate": (-50, 50), "tts_volume": (-50, 50), "tts_pitch": (-50, 50),
    "wake_window": (3, 30), "followup_listen": (0, 20), "live_idle": (5, 120), "live_barge_level": (5, 80), "history_turns": (0, 30), "ai_temperature": (0.0, 2.0),
    "mic_device": (-1, 999), "hud_opacity": (30, 100), "glass_level": (0, 100), "hud_hide_secs": (2, 60), "orb_size": (0.6, 1.8),
    "night_hour": (17, 23), "adventure_secs": (20, 300),            # 12.0
    "cloud_hour": (0, 23),                                          # 12.8
    "battery_low": (10, 50),                                        # 12.9
    "ack_ms": (300, 3000), "turn_hold": (0.6, 4.0),                 # 12.1
    "mic_sensitivity": (0, 60), "min_command_chars": (0, 20), "quake_min_mag": (3.0, 7.0),
    "hud_x": (-1, 20000), "hud_y": (-1, 20000), "copilot_interval": (1, 60), "notes_notice_min": (0, 240), "calendar_notice_min": (0, 120),
    "camera_index": (0, 9), "face_away": (20, 900),
    "proactive_max": (0, 50), "phone_away_min": (2, 120), "phone_away_max": (1, 50), "ai_daily_limit": (0, 100000), "proactive_break_min": (30, 300), "diary_days": (1, 365), "history_days": (7, 730), "tool_select_max": (10, 80), "project_parallel": (1, 4), "email_days": (1, 14), "risk_grade": (1.0, 5.0), "risk_absences": (1, 30), "weekly_hour": (0, 23), "docente_friday_hour": (10, 22), "night_prep_hour": (15, 23), "recovery_days": (3, 30), "live_quiz_secs": (10, 120), "drive_backup_keep": (2, 50), "attention_from": (0, 23), "attention_to": (1, 24), "watch_hours": (1, 72), "scale_superior": (3.0, 5.0), "school_weeks": (20, 52), "period_current": (1, 6), "practice_goal": (5, 200), "scale_alto": (2.5, 5.0), "scale_basico": (1.0, 4.5), "week_prep_hour": (0, 23), "inbox_hour": (4, 11), "inbox_max": (1, 10), "mobile_port": (1024, 65535),
    "netmon_speeds": (0, 4), "netmon_plan": (0, 10000),            # 12.96
}

settings = dict(DEFAULT_SETTINGS)
settings_lock = threading.Lock()


def normalize(text):
    """minúsculas, sin tildes, sin signos (conserva / + : para fechas y teléfonos)."""
    t = unicodedata.normalize("NFD", str(text).lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^\w\s/+:]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _validate_struct(value, kind):
    """Una lista o un diccionario guardado. Antes de la 12.84 se guardaban como texto (str de Python): se recuperan."""
    if isinstance(value, str):
        txt = value.strip()
        try:
            value = json.loads(txt) if txt else kind()
        except ValueError:
            try:
                value = ast.literal_eval(txt)       # «[{'nombre': 'logo', …}]»: lo que dejó la 12.79
            except (ValueError, SyntaxError, MemoryError, RecursionError):
                value = kind()
    if not isinstance(value, kind):
        raise ValueError("formato inválido")
    return json.loads(json.dumps(value, ensure_ascii=False))


def _validate(key, value):
    default = DEFAULT_SETTINGS[key]
    if isinstance(default, bool):
        if isinstance(value, str):
            return normalize(value) in ("1", "true", "si", "yes", "on", "verdadero")
        return bool(value)
    if isinstance(default, int):
        v = int(float(value))
        lo, hi = RANGES.get(key, (v, v))
        return max(lo, min(hi, v))
    if isinstance(default, float):
        v = float(value)
        lo, hi = RANGES.get(key, (v, v))
        return round(max(lo, min(hi, v)), 2)
    if isinstance(default, (list, dict)):          # 12.84: listas y diccionarios (paneles, fotos de referencia, música…)
        return _validate_struct(value, type(default))

    v = str(value).strip()[:20000 if key == "google_others" else 6000]
    if key in ("zeti_since", "period_end", "year_start") and v:                     # 8.7: una fecha AAAA-MM-DD
        v = datetime.date.fromisoformat(v[:10]).isoformat()
    if key == "notice_digest":                         # 12.126
        hs = re.findall(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", v)
        if v.strip() and not hs:
            raise ValueError("escribe las horas así: 12:30, 17:30")
        v = ", ".join(f"{int(h):02d}:{m}" for h, m in hs[:6])
    if key in ("plan_start", "plan_end"):              # 12.124
        m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", v)
        if not m:
            raise ValueError("escribe la hora así: 07:00")
        v = f"{int(m.group(1)):02d}:{m.group(2)}"
    if key == "zeti_weights":                          # 10.1: cuatro porcentajes que suman 100
        nums = [int(x) for x in re.findall(r"\d{1,3}", v)]
        if len(nums) != 4 or sum(nums) != 100:
            raise ValueError("escribe 4 porcentajes que sumen 100, por ejemplo 35,30,30,5")
        v = ",".join(map(str, nums))
    if key == "zeti_period_weights":                   # 10.2: los pesos de los periodos suman 100
        nums = [int(x) for x in re.findall(r"\d{1,3}", v)]
        if not 2 <= len(nums) <= 6 or sum(nums) != 100:
            raise ValueError("escribe el peso de cada periodo y que sumen 100, por ejemplo 34,33,33")
        v = ",".join(map(str, nums))
    if key == "flow_project" and v:                                             # 12.149: solo un proyecto de Flow, porque Jarvis lo abre
        import flowcine
        u = flowcine.enlace(v)
        if not u:
            raise ValueError("pega el enlace de tu proyecto de Flow, como https://flow.google.com/project/…")
        v = u
    if key == "ha_url" and v and not re.match(r"^https?://[\w.\-]+(?::\d+)?/?$", v):  # 12.9
        raise ValueError("la dirección de Home Assistant es como http://192.168.1.20:8123")
    if key == "cloud_pass" and 0 < len(v) < 8:                                   # 12.8
        raise ValueError("la clave de las copias debe tener al menos 8 caracteres")
    if key == "platform_url" and v and not v.startswith("https://"):            # 12.2
        raise ValueError("la dirección debe empezar por https://")
    if key == "zeti_url" and v and not v.startswith("https://"):
        raise ValueError("la dirección debe empezar por https://")
    choices = {"theme": THEMES, "look": ("aurora", "clasico", "stark"), "glass_fx": ("auto", "completo", "suave"), "assistant_mode": ("auto", "docente", "general"), "ai_provider": tuple(PROVIDERS),
               "assistant_style": ("normal", "breve", "amable", "divertido", "formal"),
               "ai_heavy_provider": ("auto", "off") + tuple(p for p, sp in PROVIDERS.items() if sp["group"] == "cloud"),
               "ai_backup_provider": ("auto", "off") + tuple(p for p, sp in PROVIDERS.items() if sp["group"] == "cloud"),
               "ai_code_provider": ("auto", "off") + tuple(p for p, sp in PROVIDERS.items() if sp["group"] == "cloud"),
               "zeti_order": ("lista", "apellido", "alfabetico"), "hud_expanded": ("estrecho", "amplio", "grande"),
               "weekly_day": ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"),
               "hud_start_size": HUD_SIZES, "hud_position": HUD_POSITIONS,
               "tts_backend": ("edge", "piper", "gemini", "kokoro", "fish"), "kokoro_voice": ("dora", "alex"), "stt_backend": ("vosk", "whisper"),
               "gemini_tts_model": ("gemini-3.8-flash-lite-tts", "gemini-3.8-flash-tts"),
               "stt_refine": ("auto", "gemini", "whisper", "parakeet", "off"), "calendar_create": ("google", "ics"),
               "listen_mode": ("auto", "vivo", "clasico"),
               "live_provider": ("gemini", "openai", "deepgram"), "live_version": ("estable", "nueva"),
               "consejo_modo": ("varias", "misma"),
               "image_provider": ("auto", "gemini", "chatgpt", "sensenova", "nvidia", "local", "qwen", "qwenor"),
               "video_service": ("flow", "agnes", "meta", "qwen", "grok", "gemini"), "video_grok": ("480p", "720p", "alta"), "video_gemini": ("360p", "720p"),   # 12.149
               "img_local_backend": ("gpu", "cpu"),
               "ai_lite": ("auto", "on", "off"),
               "hud_text_size": ("normal", "grande", "proyector"),
               "orb_mode": orbeflot.MODES, "orb_color": tuple(orbeflot.COLORS),
               "wall_source": ("bing", "nasa", "alternar"),          # 12.96
               "openai_live_voice": tuple(v for v, _ in envivo.OPENAI_VOICES),
               "deepgram_voice": tuple(v for v, _ in envivo.DEEPGRAM_VOICES),
               "whisper_model": {k: 1 for k, _ in WHISPER_SIZES}}
    if key in choices and v not in choices[key]:
        raise ValueError("opción desconocida")
    if key in ("leave_time",) and v:
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", v)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            raise ValueError("hora inválida, usa HH:MM")
        v = f"{int(m.group(1)):02d}:{m.group(2)}"
    if key == "proactive_quiet" and v and not proactivo.parse_range(v):
        raise ValueError("usa el formato 21:30-06:30")
    if key == "mcp_servers" and v:
        mcp_cliente.parse_config(v)               # lanza ValueError con un mensaje claro
    if key == "morning_time":
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", v)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            raise ValueError("hora inválida, usa HH:MM")
        v = f"{int(m.group(1)):02d}:{m.group(2)}"
    if key == "update_repo" and v:
        v = actualizar.clean_repo(v)
    if key in ("openai_live_model", "deepgram_think_model") and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.\-_:]{1,80}", v):
        raise ValueError("nombre de modelo inválido")
    if key == "live_model" and not re.fullmatch(r"[a-z0-9][a-z0-9.\-]{2,80}", v):
        raise ValueError("nombre de modelo inválido")
    if key == "gemini_tts_voice" and v not in {n for n, _ in GEMINI_TTS_VOICES}:
        raise ValueError("voz de Gemini desconocida")
    if key == "fish_voice":
        v = v.strip().lower()
        if v and not re.fullmatch(r"[0-9a-f]{32}", v):
            raise ValueError("el código de la voz de Fish tiene 32 letras y números (cópialo de la dirección de la voz en fish.audio)")
    if key == "gemini_tts_style":
        v = re.sub(r"[\r\n<>]+", " ", v)[:200].strip()
    if key == "tts_voice" and not re.fullmatch(r"[a-z]{2,3}-[A-Z]{2}-\w+Neural", v):
        raise ValueError("nombre de voz inválido")
    if key in ("ollama_host", "openai_base_url"):
        if not re.match(r"https?://", v):
            raise ValueError("debe empezar por http:// o https://")
        v = v.rstrip("/")
    if key == "system_prompt" and not v:
        v = DEFAULT_SYSTEM_PROMPT
    if key == "wake_words":
        words = [normalize(w) for w in v.split(",") if normalize(w)]
        if not words:
            raise ValueError("indica al menos una palabra de activación")
        v = ", ".join(dict.fromkeys(words))
    if key == "output_dir" and not v:
        v = DEFAULT_SETTINGS["output_dir"]
    return v


# -----------------------------------------------------------------------------
# Archivo .env (junto al programa): valores que mandan sobre config.json y nunca
# se escriben en él. Útil para claves de API o para llevar la configuración en la USB.
#   OPENAI_API_KEY=sk-...        OLLAMA_HOST=http://192.168.1.20:11434
#   JARVIS_TTS_VOICE=es-CO-GonzaloNeural     (cualquier ajuste con el prefijo JARVIS_)
# -----------------------------------------------------------------------------
ENV_PATH = os.path.join(APP_DIR, ".env")
ENV_ALIASES = {
    "OPENAI_API_KEY": "openai_api_key", "OPENAI_BASE_URL": "openai_base_url",
    "OPENAI_MODEL": "openai_model", "OLLAMA_HOST": "ollama_host", "OLLAMA_MODEL": "ollama_model",
    "GEMINI_API_KEY": "gemini_api_key", "GEMINI_MODEL": "gemini_model",
    "ANTHROPIC_API_KEY": "anthropic_api_key", "CLAUDE_API_KEY": "anthropic_api_key",
    "CHATGPT_API_KEY": "chatgpt_api_key", "DEEPSEEK_API_KEY": "deepseek_api_key",
    "MOONSHOT_API_KEY": "kimi_api_key", "KIMI_API_KEY": "kimi_api_key",
    "XAI_API_KEY": "xai_api_key", "MISTRAL_API_KEY": "mistral_api_key",
    "GROQ_API_KEY": "groq_api_key", "NVIDIA_API_KEY": "nvidia_api_key", "NVAPI_KEY": "nvidia_api_key", "ITERACOMPUTE_API_KEY": "iteracompute_api_key", "SENSENOVA_API_KEY": "sensenova_api_key", "ZAI_API_KEY": "zai_api_key", "ZHIPUAI_API_KEY": "zai_api_key", "FISH_API_KEY": "fish_api_key", "OPENROUTER_API_KEY": "openrouter_api_key", "INFRON_API_KEY": "infron_api_key", "INFERWAY_API_KEY": "inferway_api_key", "AGNES_API_KEY": "agnes_api_key",
}
env_overrides = {}
_file_values = {}


def _read_env():
    try:
        with open(ENV_PATH, encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
    except OSError:
        return {}
    out = {}
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k.lower().startswith("export "):
            k = k[7:].strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        out[k] = v
    return out


def load_settings():
    data = {}
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        pass
    except Exception as e:
        print(f"config.json ilegible, uso valores por defecto: {e}")
    _file_values.clear()
    lost = []
    for k in SECRET_FIELDS:                         # 8.0: claves cifradas con DPAPI
        if secreto.is_sealed(data.get(k)):
            data[k], ok = secreto.unseal(data[k])
            if not ok:
                lost.append(k)
    secrets_lost[:] = lost
    for k, v in data.items():
        if k in DEFAULT_SETTINGS:
            try:
                settings[k] = _file_values[k] = _validate(k, v)
            except Exception:
                pass
    if settings.get("look") == "aurora" and not settings.get("look_chosen"):
        settings["look"] = "clasico"                # 12.7: la 12.6 puso Aurora sin preguntar; vuelve el clásico (Aurora queda en Ajustes)
    if not settings["look_12151"]:                   # 12.151: lo pidió el profesor: todas las ventanas modernas; se vuelve con «pon el estilo clásico»
        settings.update(look="stark", look_12151=True)
    if not settings["live_version_126"]:             # 12.126: una sola vez; si luego eliges la estable, se respeta
        settings.update(live_version="nueva", live_version_126=True)
    for k, old in LEGACY_DEFAULT_MODELS.items():
        if settings.get(k) in old:
            settings[k] = DEFAULT_SETTINGS[k]
    if not settings["update_repo"]:                 # instalaciones anteriores: repositorio oficial
        settings["update_repo"] = DEFAULT_SETTINGS["update_repo"]
    for k, v in _read_env().items():
        ku = k.upper()
        key = ENV_ALIASES.get(ku) or (ku[7:].lower() if ku.startswith("JARVIS_") else None)
        if key in DEFAULT_SETTINGS:
            try:
                settings[key] = env_overrides[key] = _validate(key, v)
            except Exception as e:
                print(f".env: se ignora {k} ({e})")


def save_settings_file():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    data = dict(settings)
    for k, v in env_overrides.items():          # lo que viene del .env no se copia a config.json
        if data.get(k) == v:
            data[k] = _file_values.get(k, DEFAULT_SETTINGS[k])
    tmp = CONFIG_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(secreto.seal_all(data, SECRET_FIELDS, settings["encrypt_secrets"] and not PORTABLE), f,
                  ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG_PATH)
    _file_values.clear()
    _file_values.update(data)


def public_settings():
    s = {k: v for k, v in settings.items() if k not in SECRET_FIELDS}
    for k in SECRET_FIELDS:                      # las claves nunca salen hacia la página
        s[f"{k}_set"] = bool(settings[k])
    s["autostart"] = autostart_enabled()
    s["env_keys"] = sorted(env_overrides)
    return s


def get_wake_words():
    return [w.strip() for w in settings["wake_words"].split(",") if w.strip()]


# =============================================================================
# FLASK / SOCKETIO
# =============================================================================
app = Flask(__name__,
            template_folder=get_resource_path("templates"),
            static_folder=get_resource_path("static"))
app.config["SECRET_KEY"] = os.urandom(24).hex()
# Solo las páginas del propio Jarvis pueden conectarse (ninguna web externa puede darle órdenes).
from engineio.payload import Payload as _Payload
_Payload.max_decode_packets = 256           # 12.149: con 16, una página que pide mucho al abrirse (Ajustes) se quedaba en blanco a ratos
socketio = SocketIO(app, async_mode="threading", max_http_buffer_size=25 * 1024 * 1024,
                    cors_allowed_origins=[URL, f"http://localhost:{PORT}"])

log_buffer = deque(maxlen=400)
chat_buffer = deque(maxlen=120)


def log_terminal(message, origin="JARVIS"):
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] [{origin}] {message}"
    log_buffer.append(line)
    try:
        print(line, flush=True)
    except Exception:
        pass
    socketio.emit("terminal_log", {"data": line})
    if origin == "ERROR":                              # 8.0: queda en el registro de errores, con la orden
        errores.record("ERROR", message, getattr(_tl, "cmd_text", "") or "")
        try:
            notice_add(str(message)[:200], "error", "ERROR")   # 9.2: y en la campana del HUD
        except NameError:
            pass


# Lo que el orbe de la barra de tareas muestra (7.3): último mensaje, último aviso y nivel del micrófono.
orb_feed = {"seq": 0, "msg": "", "role": "", "alert_seq": 0, "alert": "", "level": 0.0}


def push_chat(role, text, source=""):
    now = datetime.datetime.now()
    item = {"role": role, "text": text, "source": source, "time": now.strftime("%H:%M"), "date": now.date().isoformat()}
    chat_buffer.append(item)
    ch161_oye(item)                                   # 12.161: queda en su chat
    recuerdos.log(role, text)                         # 7.4: historial buscable (sin claves ni contraseñas)
    orb_feed.update(seq=orb_feed["seq"] + 1, msg=visual.strip(str(text))[:400], role=role)
    socketio.emit("chat", item)
    try:
        tutor_relay(item)                              # 9.4: en modo tutor, también al proyector
    except NameError:
        pass


# =============================================================================
# ESTADO EN VIVO
# =============================================================================
jarvis_rest = {"on": False}              # «Jarvis, descansa»: oculto y solo atiende al nombre
# conversación en vivo (ver CONVERSACIÓN EN VIVO más abajo)
live = {"session": None, "player": None, "active": False, "connecting": False, "prebuf": bytearray(),
        "started": 0.0, "last": 0.0, "in_buf": "", "out_buf": "", "pause": {}, "provider": "", "why": "",
        "ending": False, "model": "", "turn_audio": False}
state = {"resting": False, "viewing": "", "live": False, "net": "online", "mic": "off", "ai": "unknown", "ai_label": "", "tts": "off", "mode": "idle", "copilot": False}
state_lock = threading.Lock()
thinking = 0
wake_until = 0.0


def set_state(**changes):
    with state_lock:
        if all(state.get(k) == v for k, v in changes.items()):
            return
        state.update(changes)
        snapshot = dict(state)
    socketio.emit("state", snapshot)
    if "mode" in changes and "cx_on_mode" in globals():        # 12.93: al decir «Jarvis», la conexión con la IA se abre ya
        try:
            cx_on_mode(snapshot["mode"])
        except Exception:
            pass
    if "mode" in changes and "pill_on_mode" in globals():      # 12.13.1: al decir «Jarvis» se abre la píldora
        try:
            pill_on_mode(snapshot["mode"])
        except Exception:
            pass


def refresh_mode():
    if live.get("active"):
        p = live.get("player")
        set_state(mode="speaking" if (p is not None and p.playing()) or tts_playing.is_set() else "awaiting")
        return
    if tts_playing.is_set():
        mode = "speaking"
    elif thinking > 0:
        mode = "thinking"
    elif time.time() < wake_until:
        mode = "awaiting"
    else:
        mode = "idle"
    set_state(mode=mode)


# =============================================================================
# UTILIDADES DE TEXTO
# =============================================================================
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

NUM_WORDS = {
    "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11,
    "doce": 12, "quince": 15, "veinte": 20, "veinticinco": 25, "treinta": 30,
    "cuarenta": 40, "cuarenta y cinco": 45, "cincuenta": 50, "sesenta": 60,
    "noventa": 90,
}
_NUM_ALT = "|".join(sorted(map(re.escape, NUM_WORDS), key=len, reverse=True))
_DUR_RE = re.compile(rf"\ben\s+(\d+|{_NUM_ALT})\s+(segundos?|minutos?|horas?)\b")
_UNIT_SECONDS = {"seg": 1, "min": 60, "hor": 3600}


def has(pattern, t):
    return re.search(rf"\b(?:{pattern})\b", t) is not None


def fecha_hablada(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def parse_reminder(t, clock=True):
    """'recuerdame en cinco minutos tomar agua' -> (300, 'tomar agua')."""
    m = re.search(r"\ben\s+media\s+hora\b", t)
    if m:
        seconds = 1800
    else:
        m = _DUR_RE.search(t)
        if not m:
            return parse_clock_reminder(t) if clock else None
        raw = m.group(1)
        qty = int(raw) if raw.isdigit() else NUM_WORDS[raw]
        seconds = qty * _UNIT_SECONDS[m.group(2)[:3]]
    label = t[m.end():].strip()
    label = re.sub(r"^(?:que|de|para|a)\s+", "", label) or "Recordatorio"
    return seconds, label


_CLOCK_RE = re.compile(r"\b(?:a|para|desde)\s+las?\s+(\d{1,2}|[a-z]+)(?:[:.h](\d{2})|\s+y\s+(media|cuarto|\d{1,2}))?"
                       r"(?:\s*(am|pm|a\.?\s?m\.?|p\.?\s?m\.?)|\s+de\s+la\s+(manana|tarde|noche|madrugada)|\s+del\s+(mediodia))?")


def parse_clock_reminder(t, now=None):
    """12.26: «pon una alarma a las 6», «despiértame a las 5 y media», «recuérdame a las 3 de la tarde llamar a mamá».
    Sin «de la mañana/tarde», la más cercana que venga (a las 10 a. m., «a las 6» es a las 6 p. m.)."""
    m = _CLOCK_RE.search(t)
    if not m:
        return None
    raw = m.group(1)
    h = int(raw) if raw.isdigit() else NUM_WORDS.get(raw, {"una": 1}.get(raw))
    if not isinstance(h, int) or not 0 <= h <= 23:
        return None
    mi = {"media": 30, "cuarto": 15}.get(m.group(3)) if m.group(3) and not m.group(3).isdigit() else int(m.group(2) or m.group(3) or 0)
    if mi > 59:
        return None
    ap = (m.group(4) or "").replace(".", "").replace(" ", "")
    part = m.group(5) or ("tarde" if m.group(6) else "")
    now = now or datetime.datetime.now()
    if ap.startswith("p") or part in ("tarde", "noche"):
        hours = [h + 12 if h < 12 else h]
    elif ap.startswith("a") or part in ("manana", "madrugada") or ("despiertame" in t and h < 12):
        hours = [h % 12]
    else:
        hours = [h] if h > 12 or h == 0 else [h, (h + 12) % 24]
    rest = t[:m.start()] + " " + t[m.end():]
    shift = 2 if re.search(r"\bpasado manana\b", rest) else 1 if re.search(r"\bmanana\b", rest) else 0   # 12.57: «para mañana a las 6»
    best = None
    for hh in hours:
        d = (now + datetime.timedelta(days=shift)).replace(hour=hh, minute=mi, second=0, microsecond=0)
        if d <= now:
            d += datetime.timedelta(days=1)
        best = d if best is None or d < best else best
    label = rest
    label = re.sub(r"\b(?:pon(?:me)?|programa|crea|una|un|alarma|recordatorio|recuerdame|avisame|despiertame|por favor|hoy|pasado|manana)\b", " ", label)
    label = re.sub(r"\s+", " ", label).strip()
    label = re.sub(r"^(?:(?:que|de|para|a|el|la)\b\s*)+", "", label).strip() or \
        ("Despertar" if "despiertame" in t else "Alarma" if "alarma" in t else "Recordatorio")
    return int((best - now).total_seconds() + 0.999), label        # redondeo hacia arriba: «a las 6» no sale 5:59


def is_stop_command(t):
    return t in {"para", "alto", "basta", "stop"} or has(
        r"detente|deten la voz|callate|deja de hablar|para de hablar", t)


# =============================================================================
# SÍNTESIS DE VOZ
# → nucleo/voz.py
# =============================================================================
from nucleo.voz import *  # noqa: F401,F403,E402


# =============================================================================
# CONECTOR DE IA: Ollama, Gemini, Claude y cualquier API compatible con OpenAI
# → nucleo/ia.py
# =============================================================================
from nucleo.ia import *  # noqa: F401,F403,E402


# =============================================================================
# MÓDULOS PROPIOS (recordatorios, documentos, numerología, rutinas)
# =============================================================================
SOUND_CANDIDATES = ("recursos/sirena.mp3", "sirena.mp3", "recursos/alarma.mp3", "alarma.mp3",
                    "recursos/sirena.wav", "recursos/alarma.wav")


def resolve_alarm_sound(value=None):
    """Ruta del sonido de alarma: la elegida en Ajustes o, si está vacía, sirena.mp3 de «recursos»."""
    v = (settings["alarm_sound"] if value is None else str(value)).strip().strip('"')
    if v:
        p = v if os.path.isabs(v) else os.path.join(APP_DIR, v)
        return p if os.path.isfile(p) else None
    for name in SOUND_CANDIDATES:
        p = get_resource_path(name)
        if os.path.isfile(p):
            return p
    return None


alarms = []          # 12.86: las alarmas pendientes, para poder verlas y cancelarlas («cancela la alarma de las 5»)
alarm_last = {"t": 0.0}


def trigger_alarm(seconds, label="Recordatorio"):
    item = {"at": datetime.datetime.now() + datetime.timedelta(seconds=seconds), "label": label}

    def _fire():
        if item in alarms:
            alarms.remove(item)
        alarm_last["t"] = time.time()
        hud_attention()
        play_sound(resolve_alarm_sound())
        reply(f"Atención: {label}.", "ALARMA")
        orb_feed.update(alert_seq=orb_feed["alert_seq"] + 1, alert=f"Atención: {label}.")
        windows_toast(f"Atención: {label}.", "ALARMA")

    t = threading.Timer(seconds, _fire)
    t.daemon = True
    item["timer"] = t
    alarms.append(item)
    t.start()
    diario.log("recordatorio", label)


# =============================================================================
# TEMPORIZADORES DE CLASE (cuenta regresiva visible en el HUD)
# → nucleo/temporizadores.py
# =============================================================================
from nucleo.temporizadores import *  # noqa: F401,F403,E402


# =============================================================================
# AUTOINICIO EN WINDOWS (sin ventana de consola)
# =============================================================================
def autostart_supported():
    # En modo USB no se toca el inicio de Windows del equipo prestado.
    return IS_WIN and bool(os.environ.get("APPDATA")) and not PORTABLE


def autostart_enabled():
    return autostart_supported() and os.path.exists(STARTUP_VBS)


def _fix_autostart_path():
    """Si el inicio automático apunta a otra carpeta (una copia vieja de Jarvis), lo
    corrige para que Windows arranque ESTA versión."""
    if not autostart_enabled():
        return
    try:
        with open(STARTUP_VBS, encoding="mbcs" if IS_WIN else "utf-8", errors="replace") as f:
            current = f.read()
        if _silent_command().replace('"', '""') not in current:
            set_autostart(True)
            log_terminal("El inicio automático apuntaba a otra copia de Jarvis; ahora abre esta.", "SISTEMA")
    except Exception as e:
        log_terminal(f"No pude revisar el inicio automático: {e}", "AVISO")


def _silent_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    exe = pyw if os.path.exists(pyw) else sys.executable
    return f'"{exe}" "{os.path.abspath(__file__)}"'


def set_autostart(enabled):
    if not autostart_supported():
        raise ValueError("el autoinicio solo está disponible en Windows")
    if not enabled:
        if os.path.exists(STARTUP_VBS):
            os.remove(STARTUP_VBS)
        return
    vbs_cmd = _silent_command().replace('"', '""')
    content = ('Set WshShell = CreateObject("WScript.Shell")\r\n'
               f'WshShell.Run "{vbs_cmd}", 0, False\r\n'
               'Set WshShell = Nothing\r\n')
    os.makedirs(os.path.dirname(STARTUP_VBS), exist_ok=True)
    with open(STARTUP_VBS, "w", encoding="mbcs" if IS_WIN else "utf-8") as f:
        f.write(content)


# =============================================================================
# PROCESADOR DE COMANDOS
# =============================================================================
HELP_TEXT = (
    "Puedo abrir y cerrar aplicaciones, carpetas y páginas web, controlar ventanas, "
    "volumen, brillo y música, manejar presentaciones y el videobeam, dictar al teclado, "
    "buscar en Google, YouTube o tus archivos, tomar capturas, escribir por ti, "
    "ponerte recordatorios, crear documentos STEAM y responder cualquier pregunta."
)

pending = {"skill": None, "args": None, "expires": 0.0}
# Pregunta de seguimiento: si una acción pidió un dato («¿Qué mensaje le envío?»),
# la siguiente frase del usuario se usa como ese dato en vez de ir a la IA.
followup = {"skill": None, "args": None, "need": None, "expires": 0.0}
SKILL_TIMEOUT = 40       # segundos; si una acción tarda más, Jarvis sigue atendiendo otras órdenes
CONFIRM_RE = r"(?:si|confirmar|confirmo|confirmado|hazlo|adelante|dale|de acuerdo|ok|okay|claro)"
DENY_RE = r"(?:no|cancela(?:r)?|cancelado|olvidalo|mejor no)"

# Modo dictado: la voz se escribe en la ventana activa en vez de interpretarse como orden.
dictation_on = threading.Event()
dictation_math = threading.Event()
DICTATION_STOP_RE = r"(?:termina(?:r)?|finaliza(?:r)?|cierra|deten(?:er)?|para(?:r)?|sal(?:ir)? del) (?:el )?dictado"
DICTATION_START_RE = (r"(?:inicia(?:r)?|empieza|comienza|activa(?:r)?|abre|pon) (?:el )?(?:modo )?dictado"
                      r"|empezar a dictar|modo dictado|dictar al teclado")


def _set_dictation(on):
    (dictation_on.set if on else dictation_on.clear)()
    dl81["start"] = True                               # 12.81: lo primero que se dicte va con mayúscula
    if not on:
        dictation_math.clear()
    set_state(mode=state["mode"])          # fuerza refresco del indicador en el HUD
    socketio.emit("dictation", {"on": on})


def read_selection_aloud():
    """Copia el texto seleccionado (Ctrl+C) y lo lee en voz alta, frase por frase."""
    pg = skills.pyautogui
    if pg is None or skills.pyperclip is None:
        reply("Para leer necesito las librerías pyautogui y pyperclip.", "ERROR")
        return
    try:
        before = skills.pyperclip.paste()
    except Exception:
        before = ""
    pg.hotkey("ctrl", "c")
    time.sleep(0.25)
    try:
        texto = skills.pyperclip.paste()
    except Exception:
        texto = ""
    if not texto or texto == before:
        reply("No veo texto seleccionado. Selecciona el texto y di «lee esto».", "LECTOR")
        return
    texto = re.sub(r"\s+", " ", texto).strip()
    log_terminal(f"Leyendo {len(texto)} caracteres seleccionados.", "LECTOR")
    push_chat("jarvis", "Leyendo el texto seleccionado…", "LECTOR")
    for frase in re.split(r"(?<=[.!?…:])\s+", texto):
        frase = frase.strip()
        if frase:
            speak(frase)


# =============================================================================
# ACTUALIZACIONES desde GitHub (lógica en actualizar.py)
# → nucleo/servicios.py
# =============================================================================
from nucleo.servicios import *  # noqa: F401,F403,E402



# =============================================================================
# CONVERSACIÓN EN VIVO (Gemini Live). Protocolo en envivo.py.
# → nucleo/vivo.py
# =============================================================================
from nucleo.vivo import *  # noqa: F401,F403,E402



# =============================================================================
# CLIMA Y NOTICIAS (lógica en infodia.py)
# → nucleo/avisos.py
# =============================================================================
from nucleo.avisos import *  # noqa: F401,F403,E402


# =============================================================================
# CÓMO TE TRATA + MEMORIA QUE APRENDE SOLA (perfil). Lógica de perfil en perfil.py.
# → nucleo/personal.py
# =============================================================================
from nucleo.personal import *  # noqa: F401,F403,E402


# =============================================================================
# AULA: cursos, sorteo, grupos, asistencia, semáforo de ruido y material de clase
# → nucleo/clase.py
# =============================================================================
from nucleo.clase import *  # noqa: F401,F403,E402


# =============================================================================
# VISIÓN DE PANTALLA Y COPILOTO
# → nucleo/pantalla.py
# =============================================================================
from nucleo.pantalla import *  # noqa: F401,F403,E402


# =============================================================================
# PRUEBA COMPLETA (6.8): revisa todo lo que necesita Jarvis y dice qué falla y cómo arreglarlo
# → nucleo/diagnostico.py
# =============================================================================
from nucleo.diagnostico import *  # noqa: F401,F403,E402
_POLITE_RE = re.compile(r"^(?:(?:oye|jarvis|porfa|por favor|bueno|y)\s+)*(?:(?:me|le|nos)\s+)?"
                        r"(?:puedes|podrias|podria|puede|quieres|quisieras|seria posible|es posible|me haces el favor de|"
                        r"hazme el favor de|me ayudas a|te pido que|ayudame a|me ayudarias a)\s+(?:(?:me|le|nos)\s+)?(\w+)\s*(.*)$")
# 12.9.1: «quiero instalar VLC», «necesito limpiar el PC»: solo con los verbos del PC y del día a día (así «quiero escribir
# un correo» no se vuelve la orden de teclear)
_WANT_RE = re.compile(r"^(?:(?:oye|jarvis|porfa|por favor|bueno|y)\s+)*(?:yo\s+)?(?:quiero|necesito|quisiera|me gustaria|como puedo|"
                      r"como hago para|ayudame a)\s+(\w+)\s*(.*)$")
_WANT_VERBS = {"instalar": "instala", "desinstalar": "desinstala", "actualizar": "actualiza", "limpiar": "limpia", "liberar": "libera",
               "conectarme": "conectate", "activar": "activa", "desactivar": "desactiva", "apagar": "apaga", "encender": "enciende",
               "prender": "prende", "agregar": "agrega", "anadir": "anade", "quitar": "quita"}
_ME_VERB_RE = re.compile(r"^(?:(?:oye|jarvis|porfa|y)\s+)*(?:me|le|nos)\s+(\w+)\b\s*(.*)$")
_TU_TO_IMP = {"pones": "pon", "abres": "abre", "subes": "sube", "bajas": "baja", "cierras": "cierra", "buscas": "busca",
              "pausas": "pausa", "quitas": "quita", "silencias": "silencia", "apagas": "apaga", "enciendes": "enciende",
              "prendes": "prende", "minimizas": "minimiza", "maximizas": "maximiza", "lees": "lee", "dices": "dime",
              "cuentas": "cuentame", "muestras": "muestrame", "ensenas": "ensename", "reproduces": "reproduce",
              "activas": "activa", "desactivas": "desactiva", "cambias": "cambia", "recuerdas": "recuerdame",
              "avisas": "avisame", "tomas": "toma", "haces": "haz", "mandas": "manda", "envias": "envia",
              "escribes": "escribe", "calculas": "calcula", "traduces": "traduce", "pasas": "pasa", "das": "dame"}
_INF_TO_IMP = {"poner": "pon", "ponerme": "pon", "abrir": "abre", "abrirme": "abre", "subir": "sube", "subirle": "sube",
               "bajar": "baja", "bajarle": "baja", "cerrar": "cierra", "buscar": "busca", "buscarme": "busca",
               "pausar": "pausa", "quitar": "quita", "silenciar": "silencia", "apagar": "apaga", "encender": "enciende",
               "prender": "prende", "minimizar": "minimiza", "maximizar": "maximiza", "leer": "lee", "leerme": "lee",
               "decir": "dime", "decirme": "dime", "contar": "cuentame", "contarme": "cuentame", "mostrar": "muestra",
               "mostrarme": "muestrame", "ensenarme": "ensename", "reproducir": "reproduce", "activar": "activa",
               "desactivar": "desactiva", "cambiar": "cambia", "tomar": "toma", "hacer": "haz", "hacerme": "haz",
               "mandar": "manda", "enviar": "envia", "escribir": "escribe", "recordarme": "recuerdame",
               "avisarme": "avisame", "calcular": "calcula", "traducir": "traduce", "pasar": "pasa", "dar": "dame",
               "darme": "dame", "llevarme": "llevame", "cancelar": "cancela", "iniciar": "inicia", "crear": "crea",
               # 12.9.1: el PC y el día a día
               "instalar": "instala", "instalarme": "instala", "desinstalar": "desinstala", "desinstalarme": "desinstala",
               "actualizar": "actualiza", "actualizarme": "actualiza", "limpiar": "limpia", "limpiarme": "limpia", "borrar": "borra",
               "borrarme": "borra", "liberar": "libera", "liberarme": "libera", "conectar": "conecta", "conectarme": "conectate",
               "conectarte": "conectate", "desconectar": "desconecta", "agregar": "agrega", "anadir": "anade", "anotar": "anota",
               "apuntar": "apunta", "revisar": "revisa", "cerrarme": "cierra", "quitarme": "quita", "eliminar": "elimina"}


def polite_to_order(t):
    """«puedes subir el volumen» → «sube el volumen». None si no es una petición con forma de pregunta."""
    t = t.strip()
    m = _POLITE_RE.match(t)
    if m and m.group(1) in _INF_TO_IMP:
        return (_INF_TO_IMP[m.group(1)] + " " + m.group(2)).strip()
    m = _WANT_RE.match(t)
    if m and m.group(1) in _WANT_VERBS:
        return (_WANT_VERBS[m.group(1)] + " " + m.group(2)).strip()
    m = _ME_VERB_RE.match(t)
    if m and m.group(1) in _TU_TO_IMP:
        return (_TU_TO_IMP[m.group(1)] + " " + m.group(2)).strip()
    return None


def process_command(text):
    t = normalize(text)
    if not t:
        return
    if alto124_gate(t):                               # 12.124: la parada de emergencia va antes que todo
        return
    if not dictation_on.is_set():
        t, text = cortesia.strip(t, text)             # 12.78: «Jarvis, baja el brillo por favor» = «baja el brillo»
    rapidez.mark("orden")
    mv_pulse("orden", text)                           # 12.88: el mapa en vivo (si está abierto)
    note_user_activity()                              # 12.39: estás hablando con Jarvis (las horas de silencio no te callan)
    if not getattr(_tl, "nl_pass", False):
        co159_empieza(text)                           # 12.159: ¿la pediste con una IA en particular?
    _tl.cmd_text = text                               # 7.4: para aprender tus costumbres
    if not getattr(_tl, "nl_pass", False):
        c71_note("total")                             # 12.71: para el autoexamen semanal
        esc_reset()                                   # 12.76: el escudo empieza limpio en cada orden
        tip_note(t)                                   # 12.77: qué funciones usas (para el truco del día; solo en tu equipo)
        _tl.nl_tried = ""                             # 12.29: la comprensión, una vez por frase
        _tl.nl_verdict = ""
        if en154_directa(text, t):                    # 12.154: lo que tú le enseñaste manda; «no era eso, quería…» corrige lo anterior
            return
        if maneras152_directa(text, t):               # 12.152: «¿me puedes mostrar…?», «hágame…», «quiero que me abras…» = la orden directa
            return
    # 12.152: estas estaban dentro del «if» de arriba, así que una frase traducida (por la comprensión o por maneras) nunca llegaba a ellas
    if vision139_voice(text, t):                  # 12.139: gestos con la mano y el candado que te reconoce
        return
    if salon79_voice(text, t):                    # 12.79: candado (va primero: lo privado pide el PIN), paneles, fotos, música
        return
    if interprete87_voice(text, t):               # 12.87: con el intérprete encendido, lo que digas se traduce
        return
    if celular163_voice(text, t):                     # 12.163
        return
    if relevo162_voice(text, t):                      # 12.162
        return
    if chats161_voice(text, t) or caracter161_voice(text, t) or visor161_voice(text, t) or presenta161_voice(text, t) or cuentas161_voice(text, t) or mapa161_voice(text, t):   # 12.161
        return
    if tutor160_voice(text, t) or recuerda160_voice(text, t):     # 12.160: la explicación en la pizarra y «sí, recuérdamelo»
        return
    if consejero159_voice(text, t) or cristal159_voice(text, t):   # 12.159
        return
    if permisos158_voice(text, t) or numeros158_voice(text, t) or redlenta158_voice(text, t) or transcribe158_voice(text, t):   # 12.158
        return
    if revisa156_voice(text, t) or youtube156_voice(text, t) or convocatorias156_voice(text, t) or podcast156_voice(text, t) or saber156_voice(text, t):   # 12.156
        return
    if repaso154_voice(text, t) or timbre154_voice(text, t) or sugerir154_voice(text, t) or vistos154_voice(text, t) or bandeja154_voice(text, t) or flujos154_voice(text, t):   # 12.154
        return
    if cotidiano154(text, t):                     # 12.154: «se me fueron 12 mil en el bus», «está muy duro, bájale»: al instante y sin gastar IA
        return
    if vivo4_voice(text, t):                      # 12.122: «usa la voz en vivo nueva» / «vuelve a la voz en vivo estable»
        return
    if encargos128_voice(text, t):                # 12.128: «encárgate de A, B y C», «cancela la tarea 2»
        return
    if acomoda139_voice(text, t):                 # 12.139: ventanas y volumen por el nombre del programa
        return
    if lovable146_voice(text, t):                 # 12.146: «crea en Lovable una aplicación para…»
        return
    if copiloto143_voice(text, t) or pcremoto143_voice(text, t) or tutorial143_voice(text, t) or doblaje143_voice(text, t) or clasepagina143_voice(text, t) or ambiente143_voice(text, t):   # 12.143
        return
    if cinegemini145_voice(text, t):              # 12.145: «haz la película con Gemini» (de pago, pregunta antes)
        return
    if flow144_voice(text, t):                    # 12.144: «lleva la película a Flow», «repite la escena 3»
        return
    if collage140_voice(text, t):                 # 12.140: «hazme un documental sobre…», «cambia la foto de la toma 3»
        return
    if caminos138_voice(text, t) or iniciativa138_voice(text, t):   # 12.138: lo que aprendió el superagente y lo que adelanta por su cuenta
        return
    if guiado137_voice(text, t) or atento137_voice(text, t) or laminas137_voice(text, t):   # 12.137: guía en pantalla, posponer, temas, mapas, moléculas, recortes
        return
    if criterio136_voice(text, t):                # 12.136: «aprende a calificar como yo», «le pongo 3,5 porque…»
        return
    if filma153_voice(text, t):                       # 12.153: «conviértelo en video»: filma la animación y le pone voz
        return
    if muestra152_voice(text, t):                 # 12.152: «muéstramelo», «quiero ver el video que hizo Antigravity»
        return
    if antisesion134_voice(text, t) or antigravity133_voice(text, t):             # 12.133: «crea un juego de fracciones con Antigravity»
        return
    if indice132_voice(text, t) or formas132_voice(text, t) or superagente132_voice(text, t) or programas132_voice(text, t):   # 12.132
        return
    if clasevoz131_voice(text, t) or ordenar131_voice(text, t) or oidos130_voice(text, t) or vozid129_voice(text, t) or dictado129_voice(text, t) or responder129_voice(text, t) or comparadoc129_voice(text, t) or aprendidos129_voice(text, t) or habitos129_voice(text, t):   # 12.129
        return
    if grabapc128_voice(text, t) or historieta128_voice(text, t) or tramites128_voice(text, t):   # 12.128: reuniones, historietas y trámites
        return
    if bg117_voice(text, t):                      # 12.117: «… y me avisas»: lo hace aparte y sigue atendiendo
        return
    if maravillas94_voice(text, t):               # 12.94: Tomás, entrevistas, debate, fractales y funciones que suenan
        return
    if estelar95_voice(text, t):                  # 12.95: espacio, tesoro, holograma, sensores, música, concurso y datos
        return
    if puente96_voice(text, t):                   # 12.96: pasar archivos, mi wifi, vigilante de internet, fondo del día
        return
    if tele99_voice(text, t):                     # 12.99: el televisor Samsung (Tizen)
        return
    if puntero100_voice(text, t):                 # 12.100: el puntero que mira («¿qué es esto?», Ctrl+Alt+P)
        return
    if ajedrez101_voice(text, t):                 # 12.101: ajedrez por voz
        return
    if velada101_voice(text, t):                  # 12.101: modo cine, proyectar, sonidos y oficios de la casa
        return
    if mapavivo88_voice(text, t):                 # 12.88: el mapa de Jarvis en vivo
        return
    if orbe89_voice(text, t):                     # 12.89: el orbe flotante (encender, modos y color)
        return
    if mo119_voice(text, t):                      # 12.119: «¿qué motores de IA tengo?», «usa LM Studio»
        return
    if sc117_voice(text, t):                      # 12.117: «agenda la fecha que está en mi pantalla», «guarda en notas…»
        return
    if claro81_voice(text, t):                    # 12.81: respuestas con dibujo y dictado limpio (encender / apagar)
        return
    if afina83_voice(text, t):                    # 12.83: «no te hablaba a ti», vacaciones, quitar una palabra de activación
        return
    if hz_voice(text, t) or af_text_op(text, t):  # 12.85: «humaniza / traduce / resume este texto: …» (antes que nada mire el contenido)
        return
    if afina86_voice(text, t) or camara87_voice(text, t):   # 12.86 / 12.87: frases del día a día; «mira esto con la cámara»
        return
    if _TFB_RE.match(t) and ":" in text and text_feedback_voice(text, t):   # 12.85: «corrige este texto: …» igual
        return
    if session_answer(text, t):                       # 12.40: en una lección o un repaso, lo que dices es tu respuesta
        return
    if _st["convo"] and (study_voice(text, t) or convo_answer(text, t)):   # 12.40: práctica de conversación en otro idioma
        return
    if af_concept(text, t):                           # 12.83: «¿qué es el clima organizacional?» se responde, no es el clima
        return
    if not getattr(_tl, "polite", False):
        order = polite_to_order(t)
        if order and order != t:
            log_terminal(f"Petición «{text.strip()}» → orden «{order}»", "COMPRENSIÓN")
            text, t = order, order

    if followup["skill"]:
        name, args, need = followup["skill"], followup["args"], followup["need"]
        live = time.time() < followup["expires"]
        followup.update(skill=None, args=None, need=None, expires=0)
        if live:
            # Solo «no», «cancela», «olvídalo»... a secas: «No se te olvide...» es un mensaje.
            if re.fullmatch(rf"{DENY_RE}(?: gracias| importa| lo envies| lo mandes)?", t):
                reply("Vale, lo dejo.", "PC")
                return
            args[need] = text.strip()
            run_skill(name, args)
            return

    if pending["skill"]:
        name, args = pending["skill"], pending["args"]
        live = time.time() < pending["expires"]
        pending.update(skill=None, args=None, expires=0)
        if live and re.fullmatch(rf"{CONFIRM_RE}(?: .*)?", t):
            run_skill(name, args, confirmed=True)
            return
        if live and re.fullmatch(rf"{DENY_RE}(?: .*)?", t):
            reply("Cancelado.", "PC")
            return

    if _email_confirm_pending(t):                      # «sí, envíalo» / «no» de un correo pendiente
        return
    if proactive_answer(t) or mcp_answer(t):           # «sí» a «¿activo el modo clase?» o a un conector
        return
    if learn_answer(t):                                # «sí» a «¿lo guardo como rutina?»
        return
    if approvals_answer(t):                            # «sí», «sí 3», «no 2» a una aprobación pendiente
        return
    if manos124_voice(text, t) or plandia124_voice(text, t) or medios124_voice(text, t) or registro124_voice(text, t) or avisos126_voice(text, t):   # 12.124: botones, plan del día, silencios, archivos, imágenes
        return
    if centro123_voice(text, t):                       # 12.123: memoria conectada, misiones, agente web, trámites y mejoras
        return
    if nl_pick(t):                                     # 12.29: «la primera» tras «¿cuál de estas?»
        return
    if rehearsal_capture(text, t):                     # 12.0: durante el ensayo, lo que dices es para los estudiantes simulados
        return
    if private_voice(text, t) or think_voice(text, t):  # 12.52: «modo privado», «piénsalo bien: …», «rápido: …»
        return
    if colegio53_voice(text, t):                       # 12.53: convivencia (Ley 1620), reglas, documentos del colegio, portafolio
        return
    if qwenimg102_voice(text, t) or imagen73_voice(text, t) or estudio73_voice(text, t) or ligero74_voice(text, t) or diagrama75_voice(text, t):   # 12.74/12.75
        return
    if seguro76_voice(text, t) or rapido76_voice(text, t) or biblio76_voice(text, t) or guia76_voice(text, t):   # 12.76
        return
    if excelencia77_voice(text, t):                    # 12.77: accesibilidad y lectura fácil
        return
    if auto72_early(text, t) or listo71_voice(text, t):   # 12.72 · 12.71                         # 12.71: autoexamen
        return
    if ano70_voice(text, t):                           # 12.70: cerrar el año y modo vacaciones
        return
    if aula69_voice(text, t) or parakeet69_voice(text, t):   # 12.69: ascenso, pictogramas, PhET, graficadora, Parakeet
        return
    if fish68_voice(text, t) or escena68_voice(text, t):   # 12.68: voz de Fish Audio y escenas 3D
        return
    if aula67_voice(text, t):                          # 12.67: juegos, mapas, fluidez lectora, cartas, pico y placa
        return
    if general66_voice(text, t):                       # 12.66: reclamos, extracto, deudas, «¿esto es verdad?», exámenes, inglés
        return
    if docente65_voice(text, t):                       # 12.65: estafas, contratos, exposiciones, diagnóstico, diplomas, renta,
        return                                         #        salidas, proyectos transversales y cronograma de evaluaciones
    if cierre54_voice(text, t):                        # 12.54: acta de la comisión de evaluación, test y orientación vocacional
        return
    if ventanas59_voice(text, t):                      # 12.59: «reiníciate», «abre los ajustes en el navegador»
        return
    if pulir57_voice(text, t):                         # 12.57: «tómame una foto»
        return
    if humano56_voice(text, t):                        # 12.56: «usa la voz con emoción», «pon la voz colombiana», «voz de mujer»
        return
    if rapido55_voice(text, t):                        # 12.55: al instante sin la IA («gracias», «habla más despacio»…), avisos al celular
        return
    if es108_voice(text, t) or orbe110_voice(text, t):   # 12.108: «pon el estilo Stark» · 12.110: «activa el orbe 3D»
        return
    if not getattr(_tl, "live", False) and not getattr(_tl, "nl_pass", False) and planes105_hooks(text, t):   # 12.105: cine y planes, foto → mercado
        return
    if not getattr(_tl, "live", False) and not getattr(_tl, "nl_pass", False) and cerebro104_voice(text, t):   # 12.104: agente de pasos, consejo de IA
        return
    if not getattr(_tl, "live", False) and nl_understand(text, t, early=True):   # 12.29: lo conversacional, primero la IA
        return
    _parts = chain_split(text)                         # 12.1: «pon un temporizador, abre la pizarra y muéstrales el QR»
    if len(_parts) > 1:
        run_chain(_parts)
        return
    if apps_voice(text, t):                            # 12.14: tus frases de «Mis aplicaciones» (y «abre mis aplicaciones»)
        return
    if hudvideo_voice(text, t):                        # 12.22: «pon el video de…» dentro del HUD, «quita el video»
        return
    if instant_voice(text, t):                         # 12.20: al instante, sin IA: hora mundial, unidades, fechas, azar… y velocidad, video, traductor
        return
    if live_quiz_voice(text, t):                       # 8.8: «quiz en vivo», y durante el quiz «respuesta», «siguiente»
        return
    if live_class_voice(text, t):                      # 9.6: «empieza la clase de fracciones», «siguiente momento»
        return
    if ticket_voice(text, t):                          # 9.6: «lanza el ticket de salida», «semáforo de comprensión»
        return
    if activities_voice(text, t):                      # 9.6: «¿qué actividades funcionaron en fracciones?»
        return
    if motor_voice(text, t):                           # 12.6: «instala la IA integrada» · 12.8: «dale visión a la IA local»
        return
    if nvidia_bench_voice(text, t):                    # 12.47: «compara los modelos de NVIDIA»
        return
    if health_panel_voice(text, t):                    # 12.8: «abre el panel de salud»
        return
    if boletin_voice(text, t):                         # 12.8: «haz los boletines de 7A», «boletín de Ana de 7A»
        return
    if cloud_voice(text, t):                           # 12.8: «trae la copia de mi Drive», «¿cuándo fue la última copia en la nube?»
        return
    if auto_voice(text, t):                            # 12.32: «cuando me llegue un correo de…», «si el dólar pasa de…», «cada lunes…»
        return
    if mode_voice(text, t) or trigger_voice(text, t):  # 12.9: «modo general», «cuando conecte el cargador, …»
        return
    if code_review_voice(text, t) or money_voice(text, t):   # 12.11: «revisa este código: …», «¿a cómo está el dólar?»
        return
    if salon_voice(text, t) or recovery_track_voice(text, t) or school_calendar_voice(text, t):   # 12.12: QR, examen, coevaluación, laboratorio…
        return
    if copy_voice(text, t) or game_voice(text, t) or difficulty_voice(text, t):            # 12.12: copia, juegos, dificultad
        return
    if dnd_voice(text, t) or guide_voice(text, t) or autotest_voice(text, t) or compartir_voice(text, t):   # 12.16
        return
    if agenda_voice(text, t) or quiet_voice(text, t):   # 12.39: «esta noche a las 2 investiga…», «¿qué tengo programado?», horas de silencio
        return
    if study_voice(text, t) or shop_voice(text, t):     # 12.40: profesor particular y comprador inteligente
        return
    if pc_doctor_voice(text, t) or mi_dia_voice(text, t):   # 12.15: médico del PC, vencimientos, medicamentos, citas, cumpleaños, presupuesto…
        return
    if payment_voice(text, t) or expense_voice(text, t) or list_voice(text, t):   # 12.9: pagos, gastos y listas
        return
    if pc_voice(text, t):                              # 12.9: programas, mantenimiento, energía, conexiones, concentración
        return
    if window_voice(text, t):                          # 12.10: «cierra la pestaña del explorador», «sube una carpeta», «nuevo escritorio virtual»
        return
    if home_voice(text, t):                            # 12.9: Home Assistant: «enciende la luz de la sala»
        return
    if asis117_voice(text, t):                         # 12.117: «hace mucho calor», «¿cómo quedó el América?», «¿cómo llego a Buga?»
        return
    if ai_who_voice(text, t):                          # 12.5: «¿qué IA estás usando?», «instala la voz sin internet»
        return
    if ai_pick_voice(text, t):                         # 12.19: «cambia a la IA qwen», «usa Gemini», «qué IA tengo»
        return
    if journal_voice(text, t):                         # 11.8: «deshaz lo último», «¿qué hiciste hoy?»
        return
    if face_voice(text, t):                            # 12.0: «muestra tu rostro», «proyecta tu rostro en el proyector»
        return
    if local_voice_voice(text, t):                     # 12.1: «instala la voz Kokoro», «mide las voces», «usa la voz Kokoro»
        return
    if platform_voice(text, t):                        # 12.2: «pasa las notas de 7A a Zeti», «llénala», «guarda la planilla»
        return
    if local_brain_voice(text, t):                     # 12.2: «¿qué IA puedo usar sin internet?», «prepara la IA sin internet»
        return
    if memory_night_voice(text, t):                    # 12.1: «¿qué aprendiste de mí?», «ordena tu memoria»
        return
    if beam_voice(text, t):                            # 11.8: «proyecta eso», «pon la imagen en el proyector»
        return
    if cine_voice(text, t):                            # 12.50: «crea una película sobre…», «arma la película»
        return
    if nuevas52_voice(text, t):                        # 12.52: vigía de páginas, escritura de la clase, infografías,
        return                                         #        herramientas a tu medida y estilos («modo breve»)
    if videoia63_voice(text, t):                       # 12.63: «hazme un video de 5 segundos de…», «anima esta imagen» (NVIDIA, gratis)
        return
    if video_anim_voice(text, t) or video_qr_voice(text, t):    # 12.0: «hazme un video de 2 minutos que explique …», «muestra el QR del video»
        return
    if procedure_voice(text, t):                       # 12.0: «revisa el procedimiento de Juan», «mapa de errores de 9A», «refuerzo del error más común»
        return
    if night_voice(text, t):                           # 12.0: «activa el turno de noche», «¿qué me dejaste listo?»
        return
    if pizarra_voice(text, t):                         # 12.0: «abre la pizarra», «reconoce lo que escribí», «guarda la pizarra en PDF»
        return
    if solids_voice(text, t):                          # 12.0: «muéstrales los sólidos en 3D en el celular», «abre la pirámide en 3D»
        return
    if adventure_voice(text, t):                       # 12.0: «lanza una aventura de fracciones para 7A», «siguiente capítulo»
        return
    if rehearsal_voice(text, t):                       # 12.0: «ensaya la clase de factorización con 9A»
        return
    if recorte103_voice(text, t):                      # 12.103: stickers sin fondo, «quítale el fondo», GIF animados
        return
    if studio_voice(text, t):                          # 11.7: «otra versión», «cámbiale el fondo a azul», «hazla horizontal», «imprímela»
        return
    if attachment_voice(text, t):                      # 11.6: «¿qué dice este PDF?», «pásalo a Word», «únelos en un PDF» (lo que subiste al chat)
        return
    if video_voice(text, t):                           # 11.5: «haz un quiz de este video https://youtu.be/…», «quiz del video: …» (antes del enlace general)
        return
    if link_material_voice(text, t):                   # 9.3: «haz un quiz con este artículo https://…», «nivela este texto: …»
        return
    if attention_voice(text, t):                       # 9.3: «¿qué necesita mi atención?»
        return
    if commitments_voice(text, t):                     # 9.3: «quedé en…», «¿qué compromisos tengo?», «ya le envié…»
        return
    if tutor_voice(text, t):                           # 9.4: «activa el modo tutor de matemáticas»
        return
    if page_watch_voice(text, t):                      # 9.4: «avísame cuando publiquen algo nuevo en https://…»
        return
    if early_voice(text, t):                           # 9.7: «¿quién viene bajando?», «¿a quién debo felicitar?»
        return
    if card_voice(text, t):                            # 9.7: «muéstrame a Juan de 7A», «ficha de Juan»
        return
    if fallos_voice(text, t):                          # 12.26: «abre el registro de fallos»
        return
    if connect_voice(text, t):                         # 12.30: «ayúdame a conectar el WhatsApp», «conecta el correo»
        return
    if usage_voice(text, t) or council_voice(text, t): # 12.32: «¿cuánto he usado la IA hoy?», «pregúntale al consejo: …»
        return
    if catalog_voice(text, t):                         # 12.36: «¿qué puedo hacer en modo docente?», «exporta el catálogo docente»
        return
    if drive_docente_voice(text, t):                   # 12.37: «crea las carpetas docentes en Drive», «abre mi Drive docente»
        return
    if formats_voice(text, t) or grades_backup_voice(text, t) or friday_voice(text, t) or night_prep_voice(text, t):
        return                                         # 12.38: formatos del colegio, respaldo, resumen docente, clase de mañana
    if nl_test_voice(text, t):                         # 12.29: «haz la prueba de comprensión» (con tu IA, sin ejecutar nada)
        return
    if week_voice(text, t):                            # 9.8: «prepárame la semana», «¿cómo viene la semana?»
        return
    if period_voice(text, t):                          # 9.8: «el periodo termina el 28 de noviembre», «cierra el periodo»
        return
    if inbox_voice(text, t):                           # 9.8: «redacta las respuestas de mis correos», «limpia mi bandeja»
        return
    if zeti_open_voice(text, t):                       # 10.1: «abre Zeti»
        return
    if book_voice(text, t):                            # 11.5: «¿qué libros guía tengo?», «busca en el libro guía: …»
        return
    if live_guide_voice(text, t):                      # 11.4: «haz una guía viva de … para 9A», «haz un podcast de repaso de …»
        return
    if solver_voice(text, t):                          # 11.3: «resuelve paso a paso: …», «haz el solucionario del taller»
        return
    if lab_voice(text, t):                             # 11.3: «abre el laboratorio de la parábola»
        return
    if mastery_voice(text, t):                         # 11.2: «¿cómo va la ruta de 7A?», «haz tarjetas de fracciones para 7A», «exporta las tarjetas a Anki»
        return
    if code_voice(text, t):                            # 11.1: «recibe los programas de 8A, la tarea es: …», «anota las entregas»
        return
    if challenge_voice(text, t):                       # 11.1: «lanza el reto de la semana para 7A», «cierra el reto», «muestra el ranking»
        return
    if planning_voice(text, t):                        # 10.8: «planea mi año», «¿cómo voy con la planeación de 7A?», «reajusta la planeación»
        return
    if practice_voice(text, t):                        # 10.7: «activa la práctica de 7A», «¿quién ha practicado?», «anota la práctica»
        return
    if saber_voice(text, t):                           # 10.6: «haz un simulacro Saber para 11A», «lanza el mini simulacro», «¿cómo va 11A en el Saber?»
        return
    if sheets_voice(text, t):                          # 10.5: «prepara las hojas de respuesta del quiz para 7A»
        return
    if grading_voice(text, t):                         # 10.5: «califica las hojas», «terminé de calificar», «prepara el refuerzo»
        return
    if subject_voice(text, t):                         # 10.4: «estamos en tecnología», «¿en qué asignatura estamos?»
        return
    if year_voice(text, t):                            # 10.2: «¿cuánto necesita Juan de 7A para pasar?», «¿quiénes pueden perder el año?»
        return
    if meeting_voice(text, t):                         # 10.0: «prepara la agenda de la reunión de área», «empieza el acta»
        return
    if kit_voice(text, t):                             # 10.0: «exporta mi kit para colegas»
        return
    if persona_voice(text, t):                         # 9.9: «ponte relajado», «personalidad automática»
        return
    if mood_voice(text, t):                            # 9.9: «¿cómo viene mi día?»
        return
    if retro_voice(text, t):                           # 9.9: «haz mi retrospectiva del año»
        return
    if lessons_voice(text, t):                         # 9.4: «de ahora en adelante…», «¿qué lecciones tienes?»
        return
    if text_feedback_voice(text, t):                   # 9.5: «retroalimenta este texto de Juan de 7A: …»
        return
    if style_voice(text, t):                           # 9.5: «aprende mi estilo con este texto: …», «¿cómo escribo?»
        return
    if brief_voice(text, t):                           # 12.22: «dame el resumen de la mañana»
        return
    if morning_voice(text, t):                         # 9.5: «mándame el resumen de la mañana en audio»
        return
    if _CHECK_RE.search(t):                            # «prueba completa», «revisa todo»
        if getattr(_tl, "remote", False):
            reply(check_report(run_system_check(speak_it=False)), "PRUEBA")
        else:
            show_system_check()
        return
    if _rest_voice(text, t):                           # «Jarvis, descansa» / «despierta»
        return

    if dictation_on.is_set():
        handle_dictation(text)
        return

    if re.search(DICTATION_START_RE, t):
        if skills.pyautogui is None:
            reply("No puedo dictar: falta la librería pyautogui.", "ERROR")
            return
        _set_dictation(True)
        reply("Dictado activado. Escribiré lo que digas en la ventana donde estés. "
              "Di «modo matemáticas» para fórmulas, o «terminar dictado» para parar.", "PC")
        return

    if pill_voice(text, t):                         # 12.13: la píldora del borde derecho
        return

    # Modo sigilo: ocultar o mostrar el panel por voz (sigue escuchando el micrófono)
    # Mostrar (se comprueba antes que ocultar para que «sal del modo sigilo» funcione)
    if re.search(r"\bsal del? (?:modo )?sigilo\b|\bmuestrate\b|\baparece\b"
                 r"|\b(?:mostrar|muestra(?:me)?|ensena(?:me)?|despliega) (?:el |la )?(?:panel|hud|interfaz|ventana)\b", t):
        hud_show()
        reply("Panel a la vista.", "SISTEMA")
        return
    if re.search(r"\b(?:modo sigilo|modo invisible|escondete|ocultate|desaparece)\b"
                 r"|\b(?:oculta(?:r)?|esconde(?:r)?) (?:el |la )?(?:panel|hud|interfaz|ventana)\b", t):
        reply("Modo sigilo. Seguiré escuchando; di «mostrar panel» cuando me necesites.", "SISTEMA")
        threading.Timer(1.6, hud_hide).start()     # deja que termine de hablar antes de ocultarse
        return

    if mates.looks_math(text):
        reply(mates.resolver(text), "MATE")
        return

    # Temporizadores de clase (cuenta regresiva visible)
    TIMER_WORDS = r"temporizador(?:es)?|cronometro|cuenta regresiva|cuenta atras|tempori\w*"
    if has(r"cancela(?:r)?|quita(?:r)?|deten(?:er)?|elimina(?:r)?|borra(?:r)?", t) and \
            has(TIMER_WORDS, t):
        m = re.search(rf"(?:{TIMER_WORDS})\s+(?:de\s+)?(.+)$", t)
        etiqueta = m.group(1).strip() if m and not re.fullmatch(r"(?:todos|todo)", m.group(1).strip()) else ""
        n = cancel_timers(etiqueta)
        reply("No había temporizadores activos." if n == 0 else
              ("Temporizador cancelado." if n == 1 else f"Cancelé {n} temporizadores."), "TIMER")
        return
    if re.fullmatch(r"(?:jarvis )?cuanto (?:tiempo )?(?:le )?(?:queda|falta)(?: (?:del|al|en el|para el) (?:temporizador|cronometro)| para que suene)?", t) \
            or has(r"que temporizador|temporizadores (?:hay|activos|tengo)", t):        # 12.57: «cuánto falta para el puente» no es esto
        snap = _timers_snapshot()
        if not snap:
            reply("No hay temporizadores activos.", "TIMER")
        else:
            partes = [f"{_spoken_duration(x['remaining'])}" + (f" para {x['label']}" if x["label"] else "")
                      for x in snap]
            reply("Queda " + "; ".join(partes) + ".", "TIMER")
        return
    _dur = parse_duration(t)
    _media = has(r"cancion|musica|video|pelicula|youtube|lista de reproduccion", t)
    if has(TIMER_WORDS, t) or \
            (has(r"pon(?:me|le)?|alarma|avisame|despiertame|cronometra", t) and _dur and not _media):
        if not _dur:
            reply("Dime cuánto, por ejemplo: pon un temporizador de quince minutos para el examen.", "TIMER")
            return
        m = re.search(r"\bpara\s+(.+)$", t) or re.search(r"\b(?:de|del)\s+(?:la |el )?(examen|prueba|taller|actividad|ejercicio|lectura|descanso|recreo|clase|quiz|evaluacion|parcial)\b", t)
        label = (m.group(1).strip() if m else "")
        label = re.sub(r"\b(?:el|la|los|las)\b\s*", "", label).strip()
        add_timer(_dur, label)
        extra = f" para {label}" if label else ""
        reply(f"Temporizador de {_spoken_duration(_dur)}{extra} en marcha.", "TIMER")
        learn_note("temporizador", {"segundos": int(_dur)})
        return

    if backup_drive_voice(text, t):                    # «haz una copia de seguridad en Drive»
        return
    if export_voice(text, t):                          # «pasa el quiz a Kahoot», «exporta las notas de 7A para Zeti»
        return
    if drive_voice(text, t):                           # «sube el taller a Drive», «pásalo a Google Slides»
        return
    if projector_voice(text, t):                       # «modo proyector»
        return
    if recurring_project(text, t):                     # «cada domingo a las 6 prepárame la semana de 7A sobre…»
        return
    if weekly_voice(text, t):                          # «dame el resumen semanal»
        return
    if approvals_voice(text, t):                       # «¿qué tengo por aprobar?», «¿qué hiciste por tu cuenta?»
        return
    if project_voice(text, t):                         # «prepárame la semana de 7A sobre fracciones»
        return
    if mail_voice(text, t):                            # «¿qué correos importantes tengo?», «contéstale que sí»
        return
    if event_voice(text, t):                           # «agenda una reunión con los padres de Juan el jueves a las 3»
        return
    if recovery_voice(text, t):                        # «haz los planes de recuperación de 7A»
        return
    if class_diary_voice(text, t):                     # «hoy en 7A vimos fracciones equivalentes», «¿qué temas me faltan…?»
        return
    if family_voice(text, t):                          # «anota en el observador de Juan que…», «informe para los padres de 7A»
        return
    if forms_voice(text, t):                           # «pasa el quiz a Forms», «trae las notas del formulario»
        return
    if feedback_voice(text, t):                        # «revisa las respuestas del taller en Classroom de 7A»
        return
    if schedule_voice(text, t):                        # «¿qué clase tengo ahora?», «prepárame la próxima clase»
        return
    if classroom_voice(text, t):                       # «¿quién no ha entregado el taller en Classroom de 7A?»
        return
    if student_voice(text, t):                         # «ponle 4,5 a Juan en el quiz», «¿quiénes están en riesgo en 7A?»
        return
    if bank_voice(text, t):                            # «haz un quiz de fracciones con el banco»
        return
    if image_voice(text, t):                           # «hazme una ilustración del ciclo del agua»
        return
    if health_voice(text, t):                          # «genera el informe de errores», «¿has tenido errores?»
        return
    if tasks_voice(text, t):                           # «cada lunes a las 6 resume mis pendientes y mándamelo al celular»
        return
    if recall_voice(text, t):                          # «¿qué te dije la semana pasada sobre el examen de 7A?»
        return
    if learn_voice(text, t):                           # «olvida mis costumbres»
        return
    # Rutinas: «modo clase», «fin de clase», «¿qué rutinas tengo?»
    if routine_voice(text, t):
        return
    if skill_voice(text, t):                           # habilidades instaladas («busca X en wikipedia»…)
        return
    if watch_voice(text, t):                           # «avísame cuando termine la descarga»
        return
    if diary_voice(text, t):                           # «¿qué hice ayer?», «resume mi semana»
        return
    if speed_voice(text, t):                           # «¿qué tan rápido respondes?», «¿cuánto tardas?»
        return
    if welcome_voice(text, t):                         # «repite la bienvenida», «primeros pasos»
        return
    if board_voice(text, t):                           # «lee lo que hay en el tablero», «haz un quiz con esta hoja»
        return

    # Calendario: «¿cuál es mi próxima clase?», «¿qué sigue?», «actualiza el calendario»
    if update_voice(text, t):
        return
    if backup_voice(text, t):
        return
    if calendar_voice(text, t):
        return

    # Memoria personal: «recuerda que…», «¿qué tengo pendiente?», «ya hice lo de…»
    if notes_voice(text, t):
        return
    if email_voice(text, t):                           # «escríbele un correo a…»
        return

    # Revisar trabajos: «revisa el taller de Juan», «califica este examen en la pantalla»
    if review_voice(text, t):
        return

    # Aula: sorteo, grupos, asistencia, semáforo, tablero y material de clase
    if info_voice(text, t):
        return
    if research_control_voice(text, t) or research_voice(text, t):                        # «investiga a fondo…» → informe con fuentes
        return
    if search_modes_voice(text, t):                    # 12.22: «busca el precio de…», «compara X con Y»
        return
    if search_voice(text, t):                          # «busca en internet… / averigua…»
        return
    if docs_voice(text, t):                         # 12.14: «abre el generador de documentos», «hazme un acta en PDF…»
        return
    if office_voice(text, t):
        return
    if aula_voice(text, t):
        return
    if profile_voice(text, t):                         # aprende datos/gustos y «llámame X» (tras los comandos)
        return

    # Copiloto: «activa el copiloto», «copiloto cada 10 minutos», «desactiva el copiloto»
    if re.search(r"\bcopiloto\b", t):
        mi = re.search(r"\bcada\s+(\d+|un|una|dos|tres|cuatro|cinco|diez|quince|veinte|treinta)\s+minutos?\b", t)
        words = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "diez": 10,
                 "quince": 15, "veinte": 20, "treinta": 30}
        every = (int(mi.group(1)) if mi.group(1).isdigit() else words[mi.group(1)]) if mi else None
        if re.search(r"\b(?:desactiva|apaga|deten|detener|para|quita|cierra|termina|sin)\b", t):
            set_copilot(False)
            reply("Copiloto desactivado. Ya no miraré tu pantalla por mi cuenta.", "COPILOTO")
        elif re.search(r"\b(?:que te parece|algo que decir|sugiere(?:me)? ya|revisa ahora|mira ahora)\b", t):
            if not copilot_tick(force=True):
                reply("Ahora mismo no veo nada que mejorar. Sigue así.", "COPILOTO")
        else:
            set_copilot(True, max(1, min(60, every)) if every else None)
            reply(f"Copiloto activado. Miraré tu pantalla cada {settings['copilot_interval']} minutos "
                  "mientras trabajas y solo te diré algo si tengo una sugerencia útil. "
                  "Di «desactiva el copiloto» para pararlo.", "COPILOTO")
        return

    # Ayuda con lo que estás haciendo: mira la pantalla y sugiere
    if re.search(r"\b(?:ayudame con (?:esto|esta pantalla|este documento|este archivo|esta tarea|lo que "
                 r"(?:estoy haciendo|tengo en (?:la )?pantalla|veo))|que (?:me )?sugieres(?: (?:aqui|con esto|para esto|hacer|que haga))?$|"
                 r"dame (?:una |alguna |unas |algunas )?(?:sugerencias?|ideas?|consejos?)(?: (?:sobre|para|con) esto)?$|"
                 r"tienes (?:alguna )?sugerencia(?: (?:aqui|para esto|con esto))?$|revisa (?:lo que estoy haciendo|mi pantalla|esto|este documento|"
                 r"mi trabajo)|como (?:mejoro|puedo mejorar|mejorar) esto|que opinas de (?:esto|lo que ves|mi pantalla|"
                 r"mi trabajo)|mira (?:lo que estoy haciendo|esto)|que le falta (?:a )?esto)\b", t):
        screen_assist(text, "help")
        return

    # Visión de pantalla: «¿qué hay en la pantalla?», «describe la pantalla», «qué ves»
    if re.search(r"\b(?:que (?:hay|tengo|sale|aparece) en (?:la |mi |esta )?pantalla|lee lo que (?:hay|esta|sale|aparece) en (?:la |mi )?pantalla|"
                 r"describe (?:la |mi )?pantalla|mira (?:la )?pantalla|"
                 r"analiza (?:la )?pantalla|lee (?:la )?pantalla|que (?:ves|se ve)(?: en (?:la )?pantalla)?|"
                 r"que estoy viendo|describe lo que ves)\b", t):
        m = re.search(r"\b(?:pantalla|ves|viendo)\b\s+(.+)$", t)
        describe_screen(m.group(1) if m else "")
        return

    # Leer en voz alta el texto seleccionado (copia la selección y la lee frase a frase)
    if re.fullmatch(r"(?:lee(?:me)?|leer)(?: esto| este texto| este parrafo| la seleccion| el texto| en voz alta| lo seleccionado| lo que seleccione)+", t) \
            or re.fullmatch(r"lee(?:me)?|leer", t):
        read_selection_aloud()
        return

    if has(r"(?<!\ba )\bque hora es\b(?!\s+(?:la|el|mi|tu|su|los|las|un|una)\b)|dime la hora", t):   # 12.86: no «a qué hora es la reunión»
        reply(f"Son las {datetime.datetime.now():%H:%M}.")
    elif has(r"que dia es|que fecha es|fecha de hoy", t):
        reply(f"Hoy es {fecha_hablada(datetime.date.today())}.")
    elif has(r"recuerdame|recordatorio|alarma|avisame|despiertame", t):
        parsed = parse_reminder(t)
        if parsed:
            seconds, label = parsed
            trigger_alarm(seconds, label)
            when = (datetime.datetime.now() + datetime.timedelta(seconds=seconds)).strftime("%H:%M")
            reply(f"Recordatorio programado para las {when}: {label}.", "ALARMA")
        else:
            reply("Dime cuándo, por ejemplo: recuérdame en diez minutos sacar la ropa.")
    elif has(r"documento steam", t):
        m = re.search(r"documento\s+steam\s*(?:sobre|acerca de|del|de)?\s*(.*)", text, re.I)
        topic = (m.group(1).strip(" .,:") if m else "") or "General"
        generate_steam_doc(topic)
    elif has(r"reporte matutino|reporte de la manana", t):
        morning_report()
    elif has(r"numerologia|sendero de vida", t):
        m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", t)
        if not m:
            reply("Escribe tu fecha de nacimiento, por ejemplo: numerología 15/08/1990.")
            return
        d, mo, y = map(int, m.groups())
        try:
            datetime.date(y, mo, d)
        except ValueError:
            reply("Esa fecha no es válida.")
            return
        val, meaning = calculate_life_path_number(d, mo, y)
        reply(f"Tu número de Sendero de Vida es {val}. Representa: {meaning}", "NUMEROLOGÍA")
    elif has(r"olvida (?:la|esta) conversacion|nueva conversacion|borra (?:el )?historial|borra(?:r)? (?:la )?memoria", t):
        clear_memory()
        reply("Memoria de conversación borrada.")
    elif has(r"ayuda|que puedes hacer", t):
        reply(HELP_TEXT)
    else:
        if auto72_voice(text, t):                       # 12.72: «activa el turno de noche», «avísame de los sismos»…
            return
        direct = skills.parse(text)
        if direct:
            run_skill(*direct)
            return
        if getattr(_tl, "live", False):
            # 12.34: en vivo, Gemini ya decidió que es una orden: si ninguna regla la reconoce, antes de rendirse se
            # traduce a la orden de Jarvis (como con lo escrito). Antes se devolvía «respóndela tú» y Gemini decía «no puedo».
            if getattr(_tl, "nl_pass", False):
                _tl.nl_missed = True
                return
            if maneras152_pasa(text, t) or nl_understand(text, t):
                return
            _tl.no_order = True                        # de verdad no es una orden: lo responde Gemini
            return
        if panel.wants(t) and panel_answer(text):       # 12.1: «¿qué pasa si…?» → panel con deslizadores
            return
        if getattr(_tl, "nl_pass", False):              # 12.27: la orden traducida tampoco calzó: lo dice y no vuelve a la IA
            _tl.nl_missed = True
            return
        if maneras152_pasa(text, t):                    # 12.152: la misma orden dicha de otra manera, sin gastar IA
            return
        if nl_understand(text, t):                      # 12.27: lenguaje natural → la orden de Jarvis que corresponde
            return
        try:
            phrase_tip(text)                            # 12.26: si hay una frase directa para esto, te la enseña (1 vez al día)
        except Exception:
            pass
        # Preguntas claras -> respuesta en streaming (más rápida, sin pasar por el enrutador).
        is_question = text.strip().endswith("?") or bool(QUESTION_RE.search(t))
        if getattr(_tl, "nl_verdict", "") in ("pregunta", "charla") or p57_chatty(t):
            is_question = True                          # 12.36: la comprensión ya vio que no es una orden: sin enrutador (una llamada menos)
        # Con conectores MCP, también las preguntas pasan por el enrutador («¿qué tengo en Notion?»).
        has_mcp = settings["ai_router"] and bool(mcp_hub.catalog(1))
        level = c71_prepare(text)                        # 12.71: lo difícil piensa más (y con el mejor modelo de tu cuenta)
        _tl.fast_model = "" if level == "dificil" else brain_for(text)   # 12.1: dos cerebros (rápido o potente)
        try:
            topic = c71_review_topic(text) if is_question else ""
            if topic and not getattr(_tl, "remote", False) and not has_mcp:
                c71_answer_reviewed(text, topic)        # 12.71: salud, dinero o leyes: se revisa antes de decirla
                c71_after_answer(text)
                return
            if (is_question or not settings["ai_router"]) and not getattr(_tl, "remote", False) and not has_mcp:
                answer_question_streaming(text)
                honesto135_despues(text)                # 12.135: si dijo «hecho» sin hacer nada, lo corrige
                c71_after_answer(text)                  # 12.71: si se entiende mejor viéndolo, lo muestra
                return
            ack = ack_start(text)                        # 12.1: cero silencio
            try:
                result = ask_ai(text, route=True)
            finally:
                ack.done()
        finally:
            _tl.fast_model = ""
            c71_clear()
        if result[0] == "skill" and result[1] == "orden_asistente":      # 12.9.1: lo nuevo, directo a su orden
            log_terminal(f"La IA entendió: «{(result[2] or {}).get('orden', '')}»", "COMPRENSIÓN")
            assistant_direct((result[2] or {}).get("orden", ""))
        elif result[0] == "skill":
            run_skill(result[1], result[2])
        elif result[0] == "mcp":
            run_mcp(result[1], result[2], text)
        else:
            reply(result[1])


command_queue = queue.Queue()


def submit_command(text, source="texto"):
    # Durante el dictado, «para» y demás son texto que se escribe, no la orden de detener la voz.
    if not dictation_on.is_set() and is_stop_command(normalize(text)):
        stop_speech()
        return
    if not dictation_on.is_set():
        if source != "voz":
            rapidez.begin(source)
        push_chat("user", text, source)
        ra160_oye(text)                               # 12.160: «¿te lo recuerdo?»
        if source == "voz":
            co159_voz(text)                           # 12.159: una pista de qué usar, en el HUD
        diario.log("pregunta" if text.strip().endswith("?") else "orden", text)
    command_queue.put(text)


def _command_worker():
    while True:
        text = command_queue.get()
        try:
            process_command(text)
        except Exception as e:
            note_error("ORDEN", e, text)                # 8.0: con la traza, para poder arreglarlo
            log_terminal(f"Error procesando '{text}': {e}", "ERROR")
        if not (settings["tts_enabled"] and audio_ready):
            rapidez.finish_without_voice()
        if not tts_playing.is_set() and tts_queue.empty():
            open_followup()                            # orden sin respuesta hablada


# =============================================================================
# ESCUCHA CONTINUA (VOSK)
# → nucleo/escucha.py
# =============================================================================
from nucleo.escucha import *  # noqa: F401,F403,E402


# =============================================================================
# VENTANA HUD (pywebview), VENTANA DE AJUSTES, BANDEJA Y ATAJOS
# → nucleo/ventanas.py
# =============================================================================
from nucleo.ventanas import *  # noqa: F401,F403,E402


# =============================================================================
# AJUSTES: APLICAR CAMBIOS
# → nucleo/web.py
# =============================================================================
from nucleo.web import *  # noqa: F401,F403,E402


# =============================================================================
# 7.0 · TARJETAS DEL HUD: lo que Jarvis cuenta, también a la vista (clima, agenda, rutinas, avisos…)
# → nucleo/funciones70.py
# =============================================================================
from nucleo.funciones70 import *  # noqa: F401,F403,E402


# =============================================================================
# 7.2 · JARVIS DENTRO DE WINDOWS (clic derecho, jarvis://, lista de saltos, notificaciones, orbe)
# → nucleo/integracion.py (lo que toca Windows está en windows_shell.py)
# =============================================================================
from nucleo.integracion import *  # noqa: F401,F403,E402


# =============================================================================
# 7.4 · APRENDE TUS COSTUMBRES, MEMORIA BUSCABLE Y TAREAS PROGRAMADAS
# → nucleo/aprende.py (lógica en aprendizaje.py, recuerdos.py y tareas.py)
# =============================================================================
from nucleo.aprende import *  # noqa: F401,F403,E402


# =============================================================================
# 7.5 · HERRAMIENTAS POR SIGNIFICADO, HABILIDADES DE LA COMUNIDAD (SKILL.md) E INVESTIGACIÓN CON FUENTES
# → nucleo/herramientas.py (lógica en selector.py, guias.py e investigar.py)
# =============================================================================
from nucleo.herramientas import *  # noqa: F401,F403,E402


# =============================================================================
# 7.6 · CENTRO DE APROBACIONES Y PROYECTOS CON SUB-AGENTES
# → nucleo/agentes.py (lógica en aprobaciones.py y proyectos.py)
# =============================================================================
from nucleo.agentes import *  # noqa: F401,F403,E402


# =============================================================================
# 7.7 · GALERÍA DE CONECTORES, CORREO, CALENDARIO Y CONECTORES CON APROBACIÓN
# → nucleo/conecta.py (lógica en conectores.py, bandeja.py y eventos.py)
# =============================================================================
from nucleo.conecta import *  # noqa: F401,F403,E402


# =============================================================================
# 7.8 · AULA CONECTADA (CLASSROOM, SEGUIMIENTO, BANCO DE PREGUNTAS) Y MEMORIA EDITABLE
# → nucleo/aulaplus.py (lógica en classroom.py, seguimiento.py y banco.py)
# =============================================================================
from nucleo.aulaplus import *  # noqa: F401,F403,E402


# =============================================================================
# 7.9 · NOTAS DE VOZ, WHATSAPP, PANEL INSTALABLE, IMÁGENES Y VARIOS EQUIPOS
# → nucleo/alcance.py (lógica en imagenes.py, whatsapp.py y sincronizar.py)
# =============================================================================
from nucleo.alcance import *  # noqa: F401,F403,E402


# =============================================================================
# 8.0 · REGISTRO DE ERRORES, INFORME, CLAVES CIFRADAS Y REVISIÓN DE CONEXIONES
# → nucleo/salud.py (lógica en errores.py y secreto.py)
# =============================================================================
from nucleo.salud import *  # noqa: F401,F403,E402


# =============================================================================
# 8.1 · GOOGLE FORMS, RETROALIMENTACIÓN DE ENTREGAS Y HORARIO DE CLASES
# → nucleo/aulaconecta.py (lógica en formularios.py y horario.py)
# =============================================================================
from nucleo.aulaconecta import *  # noqa: F401,F403,E402


# =============================================================================
# 8.2 · OBSERVADOR E INFORMES PARA PADRES (materiales nuevos del aula: tipo Saber, malla del periodo y PIAR → aula.py)
# → nucleo/familia.py (lógica en informes.py)
# =============================================================================
from nucleo.familia import *  # noqa: F401,F403,E402


# =============================================================================
# 8.3 · RESUMEN SEMANAL, PROYECTOS QUE SE REPITEN Y ACTUALIZACIÓN DE NOCHE
# → nucleo/autonomia.py
# =============================================================================
from nucleo.autonomia import *  # noqa: F401,F403,E402


# =============================================================================
# 8.5 · CORREO CON TU CUENTA DE GOOGLE (SIN CONTRASEÑA DE APLICACIÓN)
# → nucleo/gcorreo.py (lógica en gmail.py)
# =============================================================================
from nucleo.gcorreo import *  # noqa: F401,F403,E402


# =============================================================================
# 8.6 · EL PLUS DEL HUD: PANEL «HOY», TARJETAS, PALETA (CTRL+K), SUGERENCIAS Y MODO PROYECTOR
# → nucleo/tablero.py (páginas: templates/hud.html y templates/proyector.html)
# =============================================================================
from nucleo.tablero import *  # noqa: F401,F403,E402


# =============================================================================
# 8.7 · GOOGLE CALENDAR Y DRIVE DIRECTOS, Y EXPORTAR A KAHOOT, QUIZIZZ Y ZETI
# → nucleo/gintegra.py (lógica en gservicios.py y exportar.py)
# =============================================================================
from nucleo.gintegra import *  # noqa: F401,F403,E402


# =============================================================================
# 8.8 · PLANES DE RECUPERACIÓN, DIARIO DE CLASE Y QUIZ EN VIVO EN EL PROYECTOR
# → nucleo/aulavivo.py (lógica en recuperacion.py y diarioclase.py)
# =============================================================================
from nucleo.aulavivo import *  # noqa: F401,F403,E402


# =============================================================================
# 8.9 · DATOS DE ESTUDIANTES CIFRADOS Y COPIA DE SEGURIDAD EN DRIVE
# → nucleo/proteccion.py (lógica en datos.py)
# =============================================================================
from nucleo.proteccion import *  # noqa: F401,F403,E402


# =============================================================================
# 9.3 · ¿QUÉ NECESITA MI ATENCIÓN?, COMPROMISOS, LECTURA NIVELADA Y MATERIAL DESDE UN ENLACE
# → nucleo/atento.py (lógica en atencion.py y compromisos.py; la lectura nivelada en aula.py)
# =============================================================================
from nucleo.atento import *  # noqa: F401,F403,E402


# =============================================================================
# 9.4 · LECCIONES DE TUS CORRECCIONES, VIGILANTE DE PÁGINAS WEB Y MODO TUTOR SOCRÁTICO
# → nucleo/maestro.py (lógica en lecciones.py y paginas.py)
# =============================================================================
from nucleo.maestro import *  # noqa: F401,F403,E402


# =============================================================================
# 9.5 · RESUMEN DE LA MAÑANA EN NOTA DE VOZ, TU ESTILO AL ESCRIBIR Y RETROALIMENTACIÓN DE TEXTOS
# → nucleo/pulido.py (lógica en estilo.py)
# =============================================================================
from nucleo.pulido import *  # noqa: F401,F403,E402


# =============================================================================
# 9.6 · CLASE EN VIVO, TICKET DE SALIDA Y SEMÁFORO CON EL CELULAR, Y ACTIVIDADES QUE FUNCIONARON
# → nucleo/enclase.py (lógica en clasevivo.py y ticket.py; página de los estudiantes: templates/ticket.html)
# =============================================================================
from nucleo.enclase import *  # noqa: F401,F403,E402

# ── 9.7: alertas tempranas, ficha del estudiante y celebraciones
# → nucleo/estudiantes.py (lógica en tendencias.py)
from nucleo.estudiantes import *  # noqa: F401,F403,E402

# ── 9.8: semana lista el domingo, cierre de periodo y bandeja limpia
# → nucleo/semanal.py (lógica en semana.py)
from nucleo.semanal import *  # noqa: F401,F403,E402

# ── 9.9: personalidad según el momento, color del día del reactor y retrospectiva del año
# → nucleo/animado.py (lógica en animo.py y retro.py)
from nucleo.animado import *  # noqa: F401,F403,E402

# ── 10.0: kit para colegas y reuniones de área (agenda y acta)
# → nucleo/colegas.py (lógica en kit.py y reunion.py)
from nucleo.colegas import *  # noqa: F401,F403,E402

# ── 10.2: acumulado del año (VF) y lo que falta para aprobar (VRA), como en Zeti
# → nucleo/acumulado.py (lógica en zeti.py y periodos.py)
from nucleo.acumulado import *  # noqa: F401,F403,E402

# ── 10.4: áreas y asignaturas (notas aparte por asignatura y revisión según el área)
# → nucleo/areas.py (lógica en asignaturas.py)
from nucleo.areas import *  # noqa: F401,F403,E402

# ── 10.5: calificar con el celular (hojas de respuesta), análisis de la evaluación y refuerzo a la medida
# → nucleo/calificar.py (lógica en omr.py y examenes.py; página del celular: templates/calificar.html)
from nucleo.calificar import *  # noqa: F401,F403,E402

# ── 10.6: programa Saber 11 y Saber 9 (simulacros, mini simulacros, planes, tablero e informe)
# → nucleo/icfes.py (lógica en saber.py)
from nucleo.icfes import *  # noqa: F401,F403,E402

# ── 10.7: tutor personal de cada estudiante (práctica a la medida desde el celular)
# → nucleo/tutoria.py (lógica en practica.py; página del estudiante: templates/practica.html)
from nucleo.tutoria import *  # noqa: F401,F403,E402

# ── 10.8: la planeación del año completo (cada grado y asignatura, con los DBA o tu plan de área)
# → nucleo/planeacion.py (lógica en anual.py)
from nucleo.planeacion import *  # noqa: F401,F403,E402

# ── 10.9: más HUD (línea del día, mapa del curso, modo clase, barra del año, avisos con botones)
# → nucleo/hudplus.py (y static/js/hud.js)
from nucleo.hudplus import *  # noqa: F401,F403,E402

# ── 11.1: entregas de programación revisadas por la IA y reto matemático de la semana con ranking
# → nucleo/tecnoreto.py (lógica en entregas.py y retos.py; páginas: templates/entrega.html y templates/reto.html)
from nucleo.tecnoreto import *  # noqa: F401,F403,E402

# ── 11.2: ruta de dominio y tarjetas de memoria con repaso espaciado
# → nucleo/maestria.py (lógica en dominio.py)
from nucleo.maestria import *  # noqa: F401,F403,E402

# ── 11.3: solucionario paso a paso verificado con SymPy y laboratorio interactivo para el proyector
# → nucleo/solucion.py (lógica en verificar.py; página: templates/lab.html)
from nucleo.solucion import *  # noqa: F401,F403,E402

# ── 11.4: guía viva por QR y podcast de repaso
# → nucleo/vivoqr.py (lógica en guiaviva.py; página: templates/guia.html)
from nucleo.vivoqr import *  # noqa: F401,F403,E402

# ── 11.5: quiz desde un video de YouTube y libro guía del curso
# → nucleo/fuentes.py (lógica en videos.py y libro.py)
from nucleo.fuentes import *  # noqa: F401,F403,E402

# ── 11.6: archivos e imágenes que subes al chat: leerlos, preguntarles y convertirlos
# → nucleo/adjuntar.py (lógica en adjuntos.py y conversiones.py)
from nucleo.adjuntar import *  # noqa: F401,F403,E402

# ── 11.7: estudio de imágenes (estilos, formatos, varias opciones, editar e imprimir)
# → nucleo/estudio.py (lógica en imagenes.py)
from nucleo.estudio import *  # noqa: F401,F403,E402

# ── 11.8: HUD de alto impacto (momento del día, bandeja única, fórmulas, proyectar, paleta, orbe y «Lo que hice hoy»)
# → nucleo/hudpro.py (lógica en momento.py, bitacora.py y mathtext.py)
from nucleo.hudpro import *  # noqa: F401,F403,E402

# ── 12.5: qué IA responde (nube o local) y qué falta para funcionar sin internet → nucleo/estadoia.py
from nucleo.estadoia import *  # noqa: F401,F403,E402

# ── 12.6: la IA local integrada (motor llama.cpp dentro de Jarvis, sin Ollama) → nucleo/motor.py (lógica en motorlocal.py)
from nucleo.motor import *  # noqa: F401,F403,E402
from nucleo.nvmodelos import *  # noqa: F401,F403,E402
from nucleo.ialocal import *  # noqa: F401,F403,E402
from nucleo.instantes import *  # noqa: F401,F403,E402
from nucleo.vidadiaria import *  # noqa: F401,F403,E402
from nucleo.novedades import *  # noqa: F401,F403,E402
from nucleo.ayudante import *  # noqa: F401,F403,E402
from nucleo.comprension import *  # noqa: F401,F403,E402
from nucleo.conectar import *  # noqa: F401,F403,E402
from nucleo.consumo import *  # noqa: F401,F403,E402
from nucleo.automatico import *  # noqa: F401,F403,E402
from nucleo.catalogo import *  # noqa: F401,F403,E402

# ============================================================================ 12.36: DOS ROLES SEPARADOS
# Las habilidades del colegio (catalogo_docente.SCHOOL_ONLY) solo atienden en modo docente o si la frase habla del colegio
# («7A», «mis estudiantes», «la clase», «el periodo», el nombre de un curso tuyo…). En modo general no se meten.
import catalogo_docente  # noqa: E402


def school_ok(t=""):
    """¿Esta frase es del colegio? Sí en modo docente; en modo general, solo si lo dice."""
    if current_mode() == "docente":
        return True
    return catalogo_docente.school_explicit(t, list(aula.data.get("cursos") or {}))


def _school_gate(fn):
    import functools

    @functools.wraps(fn)
    def gated(text, t, *a, **k):
        if not school_ok(t):
            return False
        return fn(text, t, *a, **k)
    gated.school_gated = True
    return gated



# 12.37: cada habilidad docente que atiende una frase del colegio queda anotada, para que el archivo que produzca se
# guarde solo en su carpeta del Drive docente.
from nucleo.drivedocente import *  # noqa: F401,F403,E402
from nucleo.docenteauto import *  # noqa: F401,F403,E402
from nucleo.agenda import *  # noqa: F401,F403,E402
from nucleo.particular import *  # noqa: F401,F403,E402
from nucleo.compras import *  # noqa: F401,F403,E402


def _skill_note(fn, name):
    import functools

    @functools.wraps(fn)
    def noted(*a, **k):
        r = fn(*a, **k)
        if r:
            try:
                note_skill(name, a[1] if len(a) > 1 else "")
            except Exception:
                pass
        return r
    noted.skill_noted = True
    return noted

from nucleo.transcribir import *  # noqa: F401,F403,E402

# ── 12.8: boletines del periodo en PDF (uno por estudiante) → nucleo/boletines.py (lógica en boletin.py)
from nucleo.boletines import *  # noqa: F401,F403,E402

# ── 12.8: panel de salud de Jarvis → nucleo/panelsalud.py
from nucleo.panelsalud import *  # noqa: F401,F403,E402

# ── 12.9: asistente general: modos y disparadores, el PC, el día a día → nucleo/modos.py, equipopc.py, diaadia.py
import vidadiaria  # noqa: E402
from nucleo.modos import *  # noqa: F401,F403,E402
from nucleo.equipopc import *  # noqa: F401,F403,E402
from nucleo.diaadia import *  # noqa: F401,F403,E402

# ── 12.10: acciones de la ventana (atajos fijos: pestañas por programa, Explorador, ventanas, escritorios) → nucleo/ventanaactiva.py
from nucleo.ventanaactiva import *  # noqa: F401,F403,E402

# ── 12.11: Modo Código (revisar, explicar y mejorar código) y dólar/euro/cripto → nucleo/modocodigo.py, nucleo/dinero.py
import codigo  # noqa: E402
from nucleo.modocodigo import *  # noqa: F401,F403,E402
from nucleo.dinero import *  # noqa: F401,F403,E402

# ── 12.12: recuperaciones, calendario escolar, copia, juegos, dificultad; asistencia QR, modo examen, coevaluación, laboratorio
import festivos  # noqa: E402
import salon  # noqa: E402
import misapps  # noqa: E402
import documentos  # noqa: E402
import hogar  # noqa: E402
from nucleo.colegioplus import *  # noqa: F401,F403,E402
from nucleo.salonplus import *  # noqa: F401,F403,E402

# ── 12.0: revisar el procedimiento a mano paso a paso (SymPy), mapa de errores del curso y refuerzo para ese error
# → nucleo/pasoapaso.py (lógica en procedimiento.py)
from nucleo.pasoapaso import *  # noqa: F401,F403,E402

# ── 12.0: pizarra inteligente en el proyector (letra a fórmula, verificar, graficar, celular como lápiz, apuntes en PDF)
# → nucleo/pizarron.py (lógica en pizarra.py; páginas: templates/pizarra.html y pizarra_movil.html)
from nucleo.pizarron import *  # noqa: F401,F403,E402

# ── 12.0: videos animados estilo 3Blue1Brown, narrados y con subtítulos
# → nucleo/videomate.py (lógica en animar.py)
from nucleo.videomate import *  # noqa: F401,F403,E402
from nucleo.estudiocine import *  # noqa: F401,F403,E402
from nucleo.nuevas52 import *  # noqa: F401,F403,E402
from nucleo.colegio53 import *  # noqa: F401,F403,E402
from nucleo.cierre54 import *  # noqa: F401,F403,E402
from nucleo.rapido55 import *  # noqa: F401,F403,E402
from nucleo.humano56 import *  # noqa: F401,F403,E402
from nucleo.pulir57 import *  # noqa: F401,F403,E402
from nucleo.ventanas59 import *  # noqa: F401,F403,E402
from nucleo.videoia63 import *  # noqa: F401,F403,E402
from nucleo.docente65 import *  # noqa: F401,F403,E402
from nucleo.general66 import *  # noqa: F401,F403,E402
from nucleo.aula67 import *  # noqa: F401,F403,E402
from nucleo.fish68 import *  # noqa: F401,F403,E402
from nucleo.escena68 import *  # noqa: F401,F403,E402
from nucleo.aula69 import *  # noqa: F401,F403,E402
from nucleo.parakeet69 import *  # noqa: F401,F403,E402
from nucleo.ano70 import *  # noqa: F401,F403,E402
from nucleo.listo71 import *  # noqa: F401,F403,E402
from nucleo.auto72 import *  # noqa: F401,F403,E402
from nucleo.imagen73 import *  # noqa: F401,F403,E402
from nucleo.cerebro73 import *  # noqa: F401,F403,E402
import autoia  # noqa: E402
from nucleo.auto155 import *  # noqa: F401,F403,E402
from nucleo.estudio73 import *  # noqa: F401,F403,E402
from nucleo.ligero74 import *  # noqa: F401,F403,E402
from nucleo.diagrama75 import *  # noqa: F401,F403,E402
from nucleo.seguro76 import *  # noqa: F401,F403,E402
from nucleo.rapido76 import *  # noqa: F401,F403,E402
from nucleo.biblio76 import *  # noqa: F401,F403,E402
from nucleo.guia76 import *  # noqa: F401,F403,E402
from nucleo.excelencia77 import *  # noqa: F401,F403,E402
from nucleo.salon79 import *  # noqa: F401,F403,E402
from nucleo.claro81 import *  # noqa: F401,F403,E402
from nucleo.afina83 import *  # noqa: F401,F403,E402
from nucleo.afina86 import *  # noqa: F401,F403,E402
from nucleo.interprete87 import *  # noqa: F401,F403,E402
from nucleo.mapavivo88 import *  # noqa: F401,F403,E402
from nucleo.orbenativo114 import *  # noqa: F401,F403,E402
from nucleo.asistente117 import *  # noqa: F401,F403,E402
from nucleo.motores119 import *  # noqa: F401,F403,E402
from nucleo.vivo4 import *  # noqa: F401,F403,E402
from nucleo.practica122 import *  # noqa: F401,F403,E402
from nucleo.memoria123 import *  # noqa: F401,F403,E402
from nucleo.mejora123 import *  # noqa: F401,F403,E402
from nucleo.misiones123 import *  # noqa: F401,F403,E402
from nucleo.web123 import *  # noqa: F401,F403,E402
from nucleo.centro123 import *  # noqa: F401,F403,E402
from nucleo.alto124 import *  # noqa: F401,F403,E402
from nucleo.manos124 import *  # noqa: F401,F403,E402
from nucleo.plandia124 import *  # noqa: F401,F403,E402
from nucleo.medios124 import *  # noqa: F401,F403,E402
from nucleo.avisos126 import *  # noqa: F401,F403,E402
from nucleo.sincel126 import *  # noqa: F401,F403,E402
from nucleo.encargos128 import *  # noqa: F401,F403,E402
from nucleo.historieta128 import *  # noqa: F401,F403,E402
from nucleo.grabapc128 import *  # noqa: F401,F403,E402
from nucleo.grabacel128 import *  # noqa: F401,F403,E402
from nucleo.tramites128 import *  # noqa: F401,F403,E402
from nucleo.vozid129 import *  # noqa: F401,F403,E402
from nucleo.dictado129 import *  # noqa: F401,F403,E402
from nucleo.responder129 import *  # noqa: F401,F403,E402
from nucleo.comparadoc129 import *  # noqa: F401,F403,E402
from nucleo.aprendidos129 import *  # noqa: F401,F403,E402
from nucleo.habitos129 import *  # noqa: F401,F403,E402
from nucleo.oidos130 import *  # noqa: F401,F403,E402
from nucleo.clasevoz131 import *  # noqa: F401,F403,E402
from nucleo.ordenar131 import *  # noqa: F401,F403,E402
from nucleo.programas132 import *  # noqa: F401,F403,E402
from nucleo.formas132 import *  # noqa: F401,F403,E402
from nucleo.indice132 import *  # noqa: F401,F403,E402
from nucleo.superagente132 import *  # noqa: F401,F403,E402
from nucleo.antigravity133 import *  # noqa: F401,F403,E402
from nucleo.antisesion134 import *  # noqa: F401,F403,E402
from nucleo.muestra152 import *  # noqa: F401,F403,E402
from nucleo.filma153 import *  # noqa: F401,F403,E402
from nucleo.cotidiano154 import *  # noqa: F401,F403,E402
from nucleo.repaso154 import *  # noqa: F401,F403,E402
from nucleo.sugerir154 import *  # noqa: F401,F403,E402
from nucleo.vistos154 import *  # noqa: F401,F403,E402
from nucleo.bandeja154 import *  # noqa: F401,F403,E402
from nucleo.flujos154 import *  # noqa: F401,F403,E402
from nucleo.timbre154 import *  # noqa: F401,F403,E402
from nucleo.revisa156 import *  # noqa: F401,F403,E402
from nucleo.youtube156 import *  # noqa: F401,F403,E402
from nucleo.convocatorias156 import *  # noqa: F401,F403,E402
from nucleo.podcast156 import *  # noqa: F401,F403,E402
from nucleo.saber156 import *  # noqa: F401,F403,E402
from nucleo.menu157 import *  # noqa: F401,F403,E402
from nucleo.permisos158 import *  # noqa: F401,F403,E402
from nucleo.numeros158 import *  # noqa: F401,F403,E402
from nucleo.redlenta158 import *  # noqa: F401,F403,E402
from nucleo.transcribe158 import *  # noqa: F401,F403,E402
from nucleo.consejero159 import *  # noqa: F401,F403,E402
from nucleo.relevo159 import *  # noqa: F401,F403,E402
from nucleo.cristal159 import *  # noqa: F401,F403,E402
from nucleo.relevo162 import *  # noqa: F401,F403,E402
from nucleo.celular163 import *  # noqa: F401,F403,E402
from nucleo.chats161 import *  # noqa: F401,F403,E402
from nucleo.caracter161 import *  # noqa: F401,F403,E402
from nucleo.visor161 import *  # noqa: F401,F403,E402
from nucleo.presenta161 import *  # noqa: F401,F403,E402
from nucleo.cuentas161 import *  # noqa: F401,F403,E402
from nucleo.mapa161 import *  # noqa: F401,F403,E402
from nucleo.tutor160 import *  # noqa: F401,F403,E402
from nucleo.simultaneo160 import *  # noqa: F401,F403,E402
from nucleo.decide160 import *  # noqa: F401,F403,E402
from nucleo.recuerda160 import *  # noqa: F401,F403,E402
from nucleo.honesto135 import *  # noqa: F401,F403,E402
from nucleo.criterio136 import *  # noqa: F401,F403,E402
from nucleo.capa137 import *  # noqa: F401,F403,E402
from nucleo.caminos138 import *  # noqa: F401,F403,E402
from nucleo.iniciativa138 import *  # noqa: F401,F403,E402
from nucleo.vision139 import *  # noqa: F401,F403,E402
from nucleo.acomoda139 import *  # noqa: F401,F403,E402
from nucleo.collage140 import *  # noqa: F401,F403,E402
from nucleo.copiloto143 import *  # noqa: F401,F403,E402
from nucleo.pcremoto143 import *  # noqa: F401,F403,E402
from nucleo.tutorial143 import *  # noqa: F401,F403,E402
from nucleo.doblaje143 import *  # noqa: F401,F403,E402
from nucleo.clasepagina143 import *  # noqa: F401,F403,E402
from nucleo.ambiente143 import *  # noqa: F401,F403,E402
from nucleo.flow144 import *  # noqa: F401,F403,E402
from nucleo.cinegemini145 import *  # noqa: F401,F403,E402
from nucleo.lovable146 import *  # noqa: F401,F403,E402
from nucleo.guiado137 import *  # noqa: F401,F403,E402
from nucleo.atento137 import *  # noqa: F401,F403,E402
from nucleo.laminas137 import *  # noqa: F401,F403,E402
from nucleo.orbe89 import *  # noqa: F401,F403,E402
from nucleo.conexion93 import *  # noqa: F401,F403,E402
from nucleo.maravillas94 import *  # noqa: F401,F403,E402
from nucleo.estelar95 import *  # noqa: F401,F403,E402
from nucleo.puente96 import *  # noqa: F401,F403,E402
from nucleo.tele99 import *  # noqa: F401,F403,E402
from nucleo.puntero100 import *  # noqa: F401,F403,E402
from nucleo.velada101 import *  # noqa: F401,F403,E402
from nucleo.ajedrez101 import *  # noqa: F401,F403,E402
from nucleo.qwenimg102 import *  # noqa: F401,F403,E402
from nucleo.recorte103 import *  # noqa: F401,F403,E402
from nucleo.cerebro104 import *  # noqa: F401,F403,E402
from nucleo.planes105 import *  # noqa: F401,F403,E402
from nucleo.estilo108 import *  # noqa: F401,F403,E402
from nucleo.orbe110 import *  # noqa: F401,F403,E402

# ── 12.0: turno de noche (prepara las clases de mañana, califica y redacta; todo queda por aprobar)
# → nucleo/turnonoche.py (lógica en nocturno.py)
from nucleo.turnonoche import *  # noqa: F401,F403,E402

# ── 12.0: sólidos en 3D y realidad aumentada en el celular
# → nucleo/solidos3d.py (página: templates/solidos.html)
from nucleo.solidos3d import *  # noqa: F401,F403,E402

# ── 12.0: aventura matemática por equipos en el proyector
# → nucleo/aventurajuego.py (lógica en aventura.py; páginas: templates/aventura.html y aventura_movil.html)
from nucleo.aventurajuego import *  # noqa: F401,F403,E402

# ── 12.0: ensayar la clase con estudiantes simulados
# → nucleo/ensayoclase.py (lógica en ensayo.py)
from nucleo.ensayoclase import *  # noqa: F401,F403,E402

# ── 12.0: rostro holográfico (HUD y proyector)
# → nucleo/rostro.py (dibujo: static/js/avatar.js; página: templates/rostro.html)
from nucleo.rostro import *  # noqa: F401,F403,E402

# ── 12.1: más inteligente, veloz e interactivo (cero silencio, fin de turno, órdenes encadenadas, dos cerebros, paneles)
# → nucleo/agilidad.py (lógica en agil.py, cerebro.py y panel.py)
from nucleo.agilidad import *  # noqa: F401,F403,E402

# ── 12.1: voz local Kokoro (opcional) y medición de las voces en tu equipo
# → nucleo/vozlocal.py (lógica en kokoro_voz.py)
from nucleo.vozlocal import *  # noqa: F401,F403,E402

# ── 12.1: memoria que se ordena sola cada noche (cada dato con la cita de dónde salió)
# → nucleo/memorianoche.py (lógica en consolidar.py)
from nucleo.memorianoche import *  # noqa: F401,F403,E402

# ── 12.2: Jarvis llena las plataformas (Zeti u otra) en su propio navegador, con tu aprobación
# → nucleo/plataformas.py (lógica en llenador.py)
from nucleo.plataformas import *  # noqa: F401,F403,E402

# ── 12.2: cerebro local: la mejor IA que cabe en tu equipo, probada con tareas de docente
# → nucleo/iaencasa.py (lógica en cerebrolocal.py)
from nucleo.iaencasa import *  # noqa: F401,F403,E402
from nucleo.pildora import *  # noqa: F401,F403,E402
from nucleo.aplicaciones import *  # noqa: F401,F403,E402
from nucleo.generador import *  # noqa: F401,F403,E402
from nucleo.hogarvoz import *  # noqa: F401,F403,E402
from nucleo.medicopc import *  # noqa: F401,F403,E402
from nucleo.guiavoz import *  # noqa: F401,F403,E402
from nucleo.celular import *  # noqa: F401,F403,E402
from nucleo.compartir import *  # noqa: F401,F403,E402
from nucleo.nomolestar import *  # noqa: F401,F403,E402


def _wrap_catalog_handlers():
    """12.36/12.37: al final de la carga (para que no se escape ninguna): las habilidades solo del colegio pasan por el
    filtro de modo, y todas las del catálogo anotan cuál se usó (para guardar su archivo en su carpeta del Drive docente)."""
    g = globals()
    missing = []
    for n in catalogo_docente.SCHOOL_ONLY:
        if not callable(g.get(n)):
            missing.append(n)
        elif not getattr(g[n], "school_gated", False):
            g[n] = _school_gate(g[n])
    for n in sorted({h["handler"] for h in catalogo_docente.H}):
        if callable(g.get(n)) and not getattr(g[n], "skill_noted", False):
            g[n] = _skill_note(g[n], n)
    return missing


_wrap_catalog_handlers()
Document = templated_document_factory(Document)    # 12.38: los documentos de una habilidad salen sobre tu formato (si lo subiste)


# =============================================================================
# ARRANQUE
# =============================================================================
def _port_in_use():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, PORT)) == 0


def _prepare_web_server():
    """Ajustes del servidor web interno (Werkzeug), que solo escucha en 127.0.0.1.
    · Arranque instantáneo: el servidor estándar de Python, entre abrir el puerto y empezar
      a escuchar, consulta en la red el nombre del equipo (socket.getfqdn). En Windows,
      con VPN o redes de colegio/empresa, eso puede tardar 30 s o más y el HUD no carga.
      Aquí no hace falta: se usa la dirección tal cual.
    · Sin buscar archivos .env de Flask por las carpetas superiores.
    · Sin el aviso «development server / production» (pensado para webs públicas) ni las
      líneas «GET /static/...» de cada petición."""
    import logging
    import http.server
    import socketserver

    def fast_bind(self):
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name, self.server_port = str(host), port
    http.server.HTTPServer.server_bind = fast_bind
    os.environ["FLASK_SKIP_DOTENV"] = "1"
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    try:
        import flask.cli
        flask.cli.show_server_banner = lambda *a, **k: None   # «* Serving Flask app ...»
    except Exception:
        pass


server_state = {"error": None, "done": threading.Event()}


def _run_server():
    _prepare_web_server()
    try:
        socketio.run(app, host=HOST, port=PORT, debug=False, log_output=False,
                     use_reloader=False, allow_unsafe_werkzeug=True)
    except BaseException as e:                       # antes este fallo era invisible
        server_state["error"] = e
        log_terminal(f"El servidor interno no pudo arrancar en el puerto {PORT}: {e}", "ERROR")
    finally:
        server_state["done"].set()


def _wait_server(timeout=20.0):
    """Espera a que el servidor interno escuche. Devuelve True si está listo."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if server_state["done"].is_set():            # el hilo terminó: falló
            return False
        if _port_busy(PORT):
            dt = time.time() - t0
            if dt > 2:
                log_terminal(f"El servidor interno tardó {dt:.0f} s en arrancar.", "AVISO")
            return True
        time.sleep(0.05)
    log_terminal(f"El servidor interno no responde tras {timeout:.0f} s. El HUD esperará "
                 "a que arranque.", "AVISO")
    return False


def announce_startup(hidden):
    """Confirmación auditiva: útil sobre todo en modo sigilo, cuando no se ve el panel."""
    if not settings["startup_announce"]:
        return
    frase = ("Jarvis en línea, en modo sigilo. Di «mostrar panel» cuando me necesites."
             if hidden else "Jarvis en línea. Sistemas cargados.")
    # Espera a que el audio y, si hace falta, el micrófono estén listos antes de hablar.
    threading.Timer(1.2, lambda: speak(frase, force=True)).start()


def main():
    force_browser = "--browser" in sys.argv
    first_run = not os.path.exists(CONFIG_PATH)
    load_settings()
    if not first_run and not settings["onboarding_done"] and "onboarding_done" not in _file_values:
        settings["onboarding_done"] = True              # ya lo usaba antes de la 7.1: no le salta la bienvenida
    start_hidden = ("--tray" in sys.argv or "--sigilo" in sys.argv
                    or settings["hud_start_hidden"]) and "--mostrar" not in sys.argv

    if SAME_JARVIS_RUNNING:            # ya hay un Jarvis igual abierto: mostrar su HUD y salir
        _boot("Ya hay un Jarvis abierto: muestro su panel (si estaba oculto, pulsa Ctrl+Alt+J).")
        if not (START_LINK and forward_link(START_LINK)):
            _http_text(f"{URL}/api/show", timeout=3)
        return

    _fix_autostart_path()
    skills.configure(output_dir=lambda: settings["output_dir"], hide_hud=_temp_hide,
                     custom=lambda: settings["custom_commands"],
                     talleres_dir=lambda: settings["talleres_dir"],
                     contacts=lambda: settings["contacts"],
                     setting=lambda key: settings.get(key, ""),
                     log=lambda m: log_terminal(m, "PC"),
                     late=lambda m: notify(m, "PC"))       # 12.39: lo que no se pudo confirmar, dicho después

    # El servidor se abre primero para estar «en línea» cuanto antes; lo pesado (audio, modelo de
    # voz, índice de apps, IA) se carga en segundo plano y no retrasa el arranque.
    threading.Thread(target=_run_server, daemon=True, name="servidor").start()
    server_ready = _wait_server()
    log_terminal(f"Jarvis {VERSION} en línea{' · modo USB portable' if PORTABLE else ''}.", "SISTEMA")
    if "onedrive" in APP_DIR.lower():
        log_terminal("Jarvis está dentro de OneDrive: la sincronización lo vuelve lento al instalar "
                     "y al arrancar. Te recomiendo moverlo a C:\\Jarvis (instalar.bat lo hace por ti).",
                     "AVISO")
    if env_overrides:
        log_terminal(f"Valores tomados de .env: {', '.join(sorted(env_overrides))}.", "SISTEMA")

    if settings["windows_integration"]:
        windows_shell.set_app_id()      # identidad propia en la barra de tareas (antes de crear ventanas)

    def _start_services():
        windows_at_start(START_LINK)      # enlace local, integración con Windows y el enlace de arranque
        learn_start()                     # 7.4: costumbres, historial y tareas programadas
        tools_start()                     # 7.5: habilidades de la comunidad
        agents_start()                    # 7.6: aprobaciones y proyectos
        aula_plus_start()                 # 7.8: seguimiento y banco de preguntas
        reach_start()                     # 7.9: sincronización entre equipos
        health_start()                    # 8.0: registro de errores y revisión tras actualizar
        classroom_plus_start()            # 8.1: horario de clases
        family_start()                    # 8.2: observador del estudiante
        autonomy_start()                  # 8.3: resumen semanal, actualización de noche y vuelta atrás
        hud_plus_start()                  # 8.6: el panel «Hoy» del HUD se actualiza solo
        class_plus_start()                # 8.8: diario de clase y quiz en vivo
        students_start()                  # 8.9: abre los datos de estudiantes cifrados (con la clave ya leída)
        cloud_start()                     # 12.8: la copia cifrada de cada noche en tu Drive
        modes_start()                     # 12.9: modo docente/general, disparadores y avisos de batería
        hu56_migrate()                    # 12.56: la voz colombiana (una sola vez)
        a69_migrate()                     # 12.69: el modelo en vivo que Google retiró → el actual
        ano70_start()                     # 12.70: si estás de vacaciones, el horario descansa
        daily_start()                     # 12.9: avisos de pagos
        midia_start()                     # 12.15: vencimientos, medicamentos, citas, cumpleaños, presupuesto y viajes
        compartir_start()                 # 12.16: resumen del mes
        dnd_start()                       # 12.16: no molestar en clase y en videollamadas
        school_start()                    # 12.12: calendario escolar y recuperaciones (avisos)
        apps_start()                      # 12.14: tus tarjetas de aplicaciones y su horario
        gen_start()                       # 12.14: historial del generador de documentos
        attention_start()                 # 9.3: compromisos y pulso de atención
        teacher_plus_start()              # 9.4: lecciones y vigilante de páginas
        polish_start()                    # 9.5: tu estilo al escribir
        live_class_start()                # 9.6: clase en vivo y banco de actividades
        students_plus_start()             # 9.7: alertas tempranas y celebraciones
        routines98_start()                # 9.8: semana lista, cierre de periodo y bandeja limpia
        agenda_start()                    # 12.39: las tareas para más tarde
        mood_start()                      # 9.9: personalidad y color del día
        colleagues_start()                # 10.0: retoma un acta abierta
        zeti_apply()                      # 10.1: pesos y escala de la institución
        year_start()                      # 10.2: valoraciones de los periodos anteriores
        grading_start()                   # 10.5: evaluaciones con hoja de respuestas
        saber_start()                     # 10.6: programa Saber
        practice_start()                  # 10.7: tutor personal
        planning_start()                  # 10.8: planeación anual
        tecno_start()                     # 11.1: entregas y retos
        mastery_start()                   # 11.2: ruta de dominio y tarjetas
        live_guide_start()                # 11.4: guías vivas y podcasts
        sources_start()                   # 11.5: libros guía
        attach_start()                    # 11.6: archivos subidos al chat
        hudpro_start()                    # 11.8: «Lo que hice hoy» con deshacer
        ai_state_start()                  # 12.5: qué IA responde, a la vista
        motor_start_services()            # 12.6: apaga la IA integrada cuando no se usa
        ialocal_start()                   # 12.19: Ollama encendido solo, sin abrirlo
        novedades_start()                 # 12.22: el reporte de la mañana aunque abras tarde
        repaso154_start()                 # 12.154: el repaso de cada noche
        flujos154_start()                 # 12.154: automatizaciones en bloques
        revisa156_start()                 # 12.156: se revisan solas
        convocatorias156_start()          # 12.156: convocatorias (si pediste vigilarlas)
        sugerir154_start()                # 12.154: autocompletar (si lo encendiste)
        vistos154_start()                 # 12.154: la memoria de pantalla (si la encendiste)
        auto_start()                      # 12.32: avisos por evento y proyectos que se repiten
        procedure_start()                 # 12.0: mapa de errores de los procedimientos
        night_start()                     # 12.0: turno de noche
        adventure_start()                 # 12.0: reloj de la aventura matemática
        memory_night_start()              # 12.1: memoria que se ordena sola
        avisos126_start()                 # 12.126: qué avisos te sirven
        sincel126_start()                 # 12.126: celular y PC iguales
        grabapc128_start()                # 12.128: grabaciones que quedaron sin acta
        habitos129_start()                # 12.129: el recordatorio de las 7 de la noche
        plandia124_start()                # 12.124: lo que te toma cada cosa
        centro123_start()                 # 12.123: fichas, misiones, trámites y mejoras
        load_memory()
        diario.configure(CONFIG_DIR, settings["diary_enabled"], settings["diary_days"])
        diario.purge()
        skills.start()
        _init_audio()
        if audio_ready:
            threading.Thread(target=_tts_worker, daemon=True).start()
        reschedule()
        set_state(copilot=settings["copilot_enabled"])
        for target in (_command_worker, _voice_worker, schedule_worker, audio_loop, _ai_monitor,
                       hotkey_loop, _timers_worker, _copilot_worker, _notes_worker, _cal_worker,
                       _net_worker, _update_worker, _backup_worker, _telegram_worker, _quake_worker,
                       _routines_worker, _proactive_worker, _watch_worker):
            threading.Thread(target=target, daemon=True).start()
        threading.Thread(target=check_ai, args=(True,), daemon=True).start()
        threading.Thread(target=warm_ai, daemon=True).start()
        announce_startup(start_hidden)      # confirma por voz que el núcleo se cargó
        threading.Timer(4.0, notes_today_summary).start()   # 📌 pendientes de hoy en el HUD
        threading.Timer(9.0, _routines_at_start).start()    # rutina «al iniciar», tras el saludo
        mcp_reconfigure()                                    # conectores MCP
        mcp_server_apply()                                   # Jarvis como servidor MCP (si está activado)
        mobile_apply()                                       # panel del celular (si está activado)
        threading.Timer(20.0, prewarm_voice).start()         # frases frecuentes listas para sonar al instante
        threading.Timer(35.0, mates.preload).start()         # 8.4: SymPy se carga después, sin frenar el arranque
        threading.Timer(6.0, of_boot).start()                # 12.89: el orbe flotante, si está encendido
        threading.Timer(40.0, pu96_start).start()            # 12.96: vigilante de internet, del wifi y fondo del día
        threading.Timer(45.0, vl101_start).start()           # 12.101: recordatorio de los oficios de la casa
        threading.Timer(50.0, sa136_inicio).start()          # 12.136: el encargo que quedó a medias
        threading.Timer(60.0, gy134_inicio).start()          # 12.134: la conexión con Antigravity, si la dejaste puesta
        threading.Timer(240.0, ix132_refresh).start()        # 12.132: el índice de tus archivos, al día
        threading.Timer(75.0, cxw_warm).start()              # 12.107: la calculadora exacta, abierta y cargada
        threading.Timer(25.0, perezoso.resolve_all).start()   # 12.93: lo pesado, ya con Jarvis abierto y en segundo plano
        if not start_hidden:
            threading.Timer(2.5, welcome_at_start).start()   # la primera vez: la bienvenida

    threading.Thread(target=_start_services, daemon=True, name="servicios").start()
    start_tray()
    if start_hidden:
        log_terminal("Arranque en modo sigilo: panel oculto, micrófono activo. "
                     "Di «mostrar panel» o pulsa Ctrl+Alt+J.", "SISTEMA")
    if webview is not None and not force_browser:
        try:
            vw59_wait_webview(os.path.join(CONFIG_DIR, "webview"))   # 12.59: que el Jarvis anterior suelte las ventanas
            create_hud(start_hidden, loader=not server_ready)
            webview.start(private_mode=False, storage_path=os.path.join(CONFIG_DIR, "webview"))
            if hud.get("quitting"):
                os._exit(0)
            hud["window"] = None                       # 11.8.1: se cerró sola (no pediste salir): Jarvis sigue
            vw59_hud_died()                            # 12.59: se reinicia una vez para recuperarla (o abre el navegador)
            start_hidden = True
        except Exception as e:
            hud["window"] = None
            log_terminal(f"No se pudo abrir la ventana HUD ({e}); uso el navegador.", "AVISO")
    if not start_hidden:
        hud_show()
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        import traceback
        _boot("Jarvis se detuvo por un error:\n" + traceback.format_exc())
        raise
