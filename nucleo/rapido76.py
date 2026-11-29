"""12.76: más rápido. Respuestas al instante para lo que se repite, y la IA según la batería.

  · Una pregunta de saber general que ya respondí hoy («¿qué es la fotosíntesis?») sale al instante, sin volver a la IA.
    Solo en la memoria (al cerrar Jarvis se borra); nunca lo personal, lo de hoy ni lo que depende de la conversación.
  · Con el portátil desconectado, si tienes internet y una IA en la nube, Jarvis responde con la nube en vez de la IA
    de tu PC (que gasta mucha batería), y no usa el generador de imágenes del PC. Al conectarlo vuelve a lo de siempre.
    Ajustes: «battery_smart». Por voz: «no cambies de IA con la batería» / «cambia de IA con la batería».
La lógica pura está en respcache.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re
import time

import respcache as RC
from nucleo import J

rc76 = RC.Cache()
bat76 = {"t": 0.0, "state": None, "told": False}
BAT_ORDER = ("gemini", "nvidia", "iteracompute", "zai", "deepseek", "chatgpt", "anthropic", "kimi", "mistral", "groq", "openrouter", "xai")


# ============================================================================ RESPUESTAS AL INSTANTE
def _rc_provider():
    return str(J.settings.get("ai_provider", ""))


def rc_get(prompt):
    if not J.settings.get("answer_cache", True):
        return None
    J._tl.rc_skip = False
    return rc76.get(prompt, _rc_provider())


def rc_skip():
    """Esta respuesta usó algo tuyo (la biblioteca…): no se guarda como de saber general."""
    J._tl.rc_skip = True


def rc_put(prompt, answer):
    if not J.settings.get("answer_cache", True) or getattr(J._tl, "rc_skip", False):
        return False
    return rc76.put(prompt, answer, _rc_provider())


# ============================================================================ LA BATERÍA
def bat_state():
    """(conectado, porcentaje) o None si no hay batería (un PC de escritorio). Se mira como mucho cada minuto."""
    now = time.time()
    if now - bat76["t"] < 60:
        return bat76["state"]
    bat76["t"] = now
    try:
        import psutil
        b = psutil.sensors_battery()
        bat76["state"] = None if b is None else (bool(b.power_plugged), int(b.percent))
    except Exception:
        bat76["state"] = None
    if bat76["state"] is None or bat76["state"][0]:
        bat76["told"] = False
    return bat76["state"]


def bat_on_battery():
    st = J.bat_state()
    return bool(st) and not st[0]


def bat_cloud(cfg):
    """Si estás con batería y la IA es la de tu PC: la mejor de la nube que tengas (o None para seguir igual)."""
    if not J.settings.get("battery_smart", True) or not cfg or J.net.get("offline"):
        return None
    try:
        if not J._is_local_ai(cfg) or not J.bat_on_battery():
            return None
    except Exception:
        return None
    for pid in BAT_ORDER:
        if pid in J.PROVIDERS and str(J.settings.get(f"{pid}_api_key") or "").strip() and not J.c73_is_down(pid):
            try:
                c = J._ai_cfg({"ai_provider": pid})
            except Exception:
                continue
            if c.get("key"):
                if not bat76["told"]:
                    bat76["told"] = True
                    J.log_terminal(f"Estás con batería: respondo con {c['label']} para no gastarla; al conectar el cargador "
                                   "vuelvo a la IA de tu PC.", "BATERÍA")
                return c
    return None


_BAT_VOICE = re.compile(r"^(?:jarvis\s+)?(no )?(?:cambies|cambiar|cambia|uses|usar|usa)\s+(?:de\s+)?(?:la\s+)?(?:ia|inteligencia artificial)\s+"
                        r"(?:de la nube\s+)?(?:con|cuando (?:este|estoy) (?:con|en))\s+(?:la\s+)?bateria$")
_RC_VOICE = re.compile(r"^(?:jarvis\s+)?(activa|desactiva|apaga|enciende)\s+(?:las\s+)?respuestas\s+(?:al instante|guardadas|rapidas)$")


def rapido76_voice(text, t):
    m = _BAT_VOICE.match(t)
    if m:
        on = not m.group(1)
        J.apply_settings({"battery_smart": on})
        J.reply("Listo: con el portátil desconectado respondo con la IA de la nube para no gastar batería." if on else
                "Listo: uso la IA que tengas elegida aunque estés con batería.", "BATERÍA")
        return True
    m = _RC_VOICE.match(t)
    if m:
        on = m.group(1) in ("activa", "enciende")
        J.apply_settings({"answer_cache": on})
        if not on:
            rc76.clear()
        J.reply("Listo: las preguntas de saber general que repites salen al instante." if on else
                "Listo: cada pregunta va de nuevo a la IA, aunque la repitas.", "RAPIDEZ")
        return True
    return False


__all__ = ["BAT_ORDER", "bat76", "bat_cloud", "bat_on_battery", "bat_state", "rapido76_voice", "rc76", "rc_get", "rc_put", "rc_skip"]
