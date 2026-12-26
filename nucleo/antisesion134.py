"""12.134: la conexión que se queda con Antigravity, y Antigravity usando a Jarvis.

«Conéctate con Antigravity»: los trabajos van por una sola sesión abierta (el modo que Google documenta para varios pedidos seguidos), así que
«ahora ponle sonido» no lo nombra ni espera a que arranque. Si se cae, se abre otra vez y sigue la conversación; tras 20 minutos sin uso se
cierra y vuelve sola al siguiente pedido. «Desconéctate» la quita. «Deja que Antigravity use a Jarvis» lo pone como conector en Antigravity.
La lógica está en antigravity.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import json
import os
import subprocess
import sys
import threading
import time

import antigravity as GR
from nucleo import J

OCIO134 = 1200
gy134 = {"fija": False, "s": None, "cerca": 0, "t": 0.0}
_gy_lock134 = threading.RLock()


def _gy_cfg134():
    return os.path.join(J.CONFIG_DIR, "antigravity_sesion.json")


def _gy_fija134(si):
    gy134["fija"] = si
    os.makedirs(J.CONFIG_DIR, exist_ok=True)
    with open(_gy_cfg134(), "w", encoding="utf-8") as f:
        json.dump({"fija": si}, f)


# ============================================================================ LA SESIÓN
def _gy_abrir134(exe, ver, carpeta, conv):
    p = subprocess.Popen(GR.comando_sesion(exe, ver, conv), cwd=carpeta, env=GR.entorno(os.environ), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    s = {"p": p, "carpeta": carpeta, "uso": time.time(), "m": GR.Marcha(), "fin": threading.Event(), "err": [], "abierto": [], "paso": lambda x: None, "conv": conv}

    def lee():
        for raw in p.stdout:
            m = s["m"]
            if m.linea(raw.decode("utf-8", "replace")):
                if m.permiso in GR.ABIERTOS and not s["abierto"]:
                    s["abierto"].append(1)
                    J.gy133_mata(p)
                    break
                if m.res is not None:
                    s["fin"].set()
                elif J.gy133["on"]:
                    J.gy133_ve(m, s["paso"])
        s["fin"].set()

    def lee_err():
        for raw in p.stderr:
            s["err"].append(raw.decode("utf-8", "replace"))
            del s["err"][:-40]

    def ocio():
        while p.poll() is None:
            time.sleep(min(5, OCIO134 / 4))
            with _gy_lock134:
                if not J.gy133["on"] and time.time() - s["uso"] > OCIO134 and gy134["s"] is s:
                    gy134_cerrar()
    for f in (lee, lee_err, ocio):
        threading.Thread(target=f, daemon=True, name="antigravity-sesion").start()
    gy134["s"] = s
    return s


def gy134_cerrar():
    with _gy_lock134:
        s, gy134["s"] = gy134["s"], None
    if not s:
        return False
    try:
        s["p"].stdin.close()                            # así se despide: termina solo
        s["p"].wait(2)
    except Exception:                                   # noqa: BLE001  (ya estaba cerrado, o no quiso)
        J.gy133_mata(s["p"])
    return True


def gy134_turno(exe, ver, carpeta, txt, conv, paso):
    """Un pedido por la sesión abierta. → lo mismo que un trabajo suelto, o None si no hay conexión puesta (o no sirvió: se hace suelto)."""
    if not gy134["fija"]:
        return None
    for intento in range(2):
        with _gy_lock134:
            s = gy134["s"]
            if not s or s["p"].poll() is not None or os.path.normcase(s["carpeta"]) != os.path.normcase(carpeta) or conv and s["conv"] and s["conv"] != conv:
                gy134_cerrar()
                try:
                    s = _gy_abrir134(exe, ver, carpeta, conv)
                except OSError:
                    return None
            permiso = s["m"].permiso
            s["m"], s["paso"], s["uso"] = GR.Marcha(), paso, time.time()
            s["m"].permiso = permiso
            s["fin"].clear()
            J.gy133["proc"] = s["p"]
        try:
            s["p"].stdin.write(GR.linea_pedido(("Se cortó la conexión. Si ya hiciste parte de esto, revisa los archivos y termina lo que falte.\n" if intento else "") + txt))
            s["p"].stdin.flush()
        except (OSError, ValueError):
            s["fin"].set()
        while not s["fin"].wait(0.05) and s["p"].poll() is None:
            if J.gy133["stop"] or J.alto124["on"]:
                break
            if time.time() - J.gy133["t"] > GR.MAX_SEG:
                gy134_cerrar()
                s["m"].res = {"status": "ERROR", "error": f"tardó más de {GR.MAX_SEG // 60} minutos"}
                return s["m"], 1, [], []
        m = s["m"]
        if J.gy133["stop"] or J.alto124["on"] or s["abierto"]:
            J.gy133_mata(s["p"])
            gy134["s"] = None
            return m, 1, s["err"], s["abierto"]
        if m.res is None:
            time.sleep(0.1)                             # lo último que haya dicho antes de cerrarse
        why = GR.falla(m.res, 0 if m.res else 1, " ".join(s["err"]))
        if not why:
            s["uso"], s["conv"] = time.time(), m.conv or s["conv"]
            return m, 0, s["err"], []
        gy134_cerrar()
        J.log_terminal(f"Sesión de Antigravity: {why[:140]}", "ANTIGRAVITY")
        if GR.definitiva(why) or "no has entrado" in why and J.gy133_corto([exe, "login", "--status"])[0] != 0:
            return m, 1, s["err"], []
        conv = m.conv or conv
        paso("Volviendo a conectar")
    return None


def gy134_inicio():
    """Al arrancar: si dejaste la conexión puesta, comprueba que siga sirviendo. Solo habla si hay algo que hacer."""
    try:
        with open(_gy_cfg134(), encoding="utf-8") as f:
            gy134["fija"] = json.load(f).get("fija") is True
    except (OSError, ValueError, AttributeError):
        gy134["fija"] = False
    _gy_puente_al_dia134()
    exe = J.gy133_exe() if gy134["fija"] else ""
    if exe and J.gy133_corto([exe, "login", "--status"])[0] == 1:
        J.notify("Se cerró tu sesión de Antigravity. Abre PowerShell, escribe agy y entra con Google; yo sigo donde íbamos.", "ANTIGRAVITY")


# ============================================================================ ANTIGRAVITY USA A JARVIS
def mcp_enlace134():
    """Cómo abre otra IA el puente con Jarvis. El .exe se llama a sí mismo; con Python, el archivo de siempre."""
    if getattr(sys, "frozen", False):
        return {"command": sys.executable, "args": ["--mcp"]}
    return {"command": sys.executable.replace("pythonw.exe", "python.exe"), "args": [os.path.join(J.APP_DIR, "jarvis_mcp.py")]}


def mcp_sin_nombres134(texto):
    """Lo que Jarvis le contesta a otra IA sale de este equipo: nunca con nombres de tus estudiantes."""
    return "Hecho, pero la respuesta tiene nombres de estudiantes y no la comparto con otra IA: mírala en Jarvis." if J.privacy_names_in(texto) else texto


def _gy_mcp134():
    return os.path.join(os.path.expanduser("~"), ".gemini", "config", "mcp_config.json")


def _gy_escribe134(entrada):
    """Pone (o quita) a Jarvis en los conectores de Antigravity, con copia de lo que había. Lanza ValueError/OSError."""
    p, antes = _gy_mcp134(), ""
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as f:
            antes = f.read()
    nuevo = GR.config_mcp(antes, entrada)
    if antes.strip():
        with open(p + ".antes-de-jarvis", "w", encoding="utf-8") as f:
            f.write(antes)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        f.write(nuevo)
    os.replace(p + ".tmp", p)


def _gy_puente_al_dia134():
    """Si Jarvis cambió de carpeta al actualizarse, corrige la dirección en Antigravity (solo si ya lo habías puesto)."""
    try:
        with open(_gy_mcp134(), encoding="utf-8-sig") as f:
            y = (json.load(f).get("mcpServers") or {}).get("jarvis")
        e = mcp_enlace134()
        if isinstance(y, dict) and any(y.get(k) != v for k, v in e.items()):
            _gy_escribe134(e)
    except (OSError, ValueError, AttributeError):
        pass


def _gy_poner134():
    try:
        _gy_escribe134(mcp_enlace134())
    except ValueError:
        J.reply("El archivo de conectores de Antigravity tiene algo que no entiendo, y no lo toqué. Ábrelo en Antigravity, con /mcp, y revísalo.", "ANTIGRAVITY")
        return
    except OSError as e:
        J.reply(f"No pude escribir en los conectores de Antigravity: {e.strerror or e}.", "ANTIGRAVITY")
        return
    if not J.settings["mcp_server_enabled"]:
        J.apply_settings({"mcp_server_enabled": True})
    J.reply("Listo. Abre Antigravity otra vez y dile, por ejemplo: «pídele a Jarvis que me recuerde esto mañana a las siete». Antigravity te pide permiso antes de usarme, y yo tengo que estar abierto.", "ANTIGRAVITY")


# ============================================================================ LO QUE SE DICE
def antisesion134_voice(text, t):
    if getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea") or getattr(J._tl, "sa132", False):
        return False
    o = GR.orden_sesion(text, gy134["fija"], gy134["cerca"] > 0 and time.time() - gy134["t"] < OCIO134)
    if not o:
        gy134["cerca"] = max(0, gy134["cerca"] - 1)     # ya están hablando de otra cosa
        return False
    if isinstance(o, tuple):
        return J.antigravity133_voice(text, t, o)
    if o == "desconecta":
        if J.gy133["on"]:
            J.gy133_stop()
        estaba = gy134["fija"]
        _gy_fija134(False)
        gy134_cerrar()
        J.reply("Cerré la conexión con Antigravity. Tu cuenta sigue guardada; para volver di «conéctate con Antigravity»." if estaba else "No tenía la conexión puesta.", "ANTIGRAVITY")
    elif o == "sin_puente":
        try:
            if os.path.exists(_gy_mcp134()):
                _gy_escribe134(None)
            J.reply("Listo: Antigravity ya no puede darme órdenes. Si no usas otra IA conmigo, apaga también «Dejar que otras IA usen Jarvis» en Ajustes.", "ANTIGRAVITY")
        except (OSError, ValueError):
            J.reply("No pude cambiar los conectores de Antigravity. Quítalo allá con /mcp.", "ANTIGRAVITY")
    elif not J.gy133_exe():
        return J.antigravity133_voice("¿Está listo Antigravity?", t)      # explica cómo instalarlo
    elif o == "puente":
        J.request_approval("antigravity", "Dejar que Antigravity le dé órdenes a Jarvis", f"Agrega «jarvis» en {_gy_mcp134()}\nLo que Jarvis le conteste llega a Google. No puede aprobar permisos, apagar, enviar ni borrar.",
                           on_ok=_gy_poner134, on_no=lambda: J.reply("Vale, no lo conecto.", "ANTIGRAVITY"), ttl=900,
                           say="Antigravity podrá darme órdenes, como poner un recordatorio, y lo que yo le conteste llega a Google. No puede aprobar permisos ni borrar nada. ¿Lo conecto? Di «sí» o «no».")
    else:
        def mira():
            exe = J.gy133_exe()
            if J.gy133_corto([exe, "login", "--status"])[0] != 0:
                J.notify("Dejé la conexión puesta, pero falta que entres con tu cuenta. En PowerShell escribe agy y entra con Google.", "ANTIGRAVITY")
                return
            u = J.gy133_ultimo()
            if u:
                gy134.update(cerca=2, t=time.time())
            J.notify("Conectado con Antigravity." + (f" El último trabajo fue «{u['pedido'][:60]}»: dime qué le cambio, o pídeme uno nuevo." if u else " Dime, por ejemplo: crea un juego de fracciones con Antigravity."), "ANTIGRAVITY")
        _gy_fija134(True)
        J.reply("Me conecto.", "ANTIGRAVITY")
        J.start_job("Conectando con Antigravity", mira, "antigravity")
    return True


__all__ = ["OCIO134", "gy134", "gy134_cerrar", "gy134_turno", "gy134_inicio", "mcp_enlace134", "mcp_sin_nombres134", "antisesion134_voice"]
