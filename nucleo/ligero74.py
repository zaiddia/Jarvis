"""12.75: modo ligero para la IA de tu PC (instrucciones cortas, solo las acciones de la orden, menos historial).

Ajustes: «ai_lite» = "auto" (solo modelos pequeños de tu PC, el normal), "on" (toda IA de tu PC) u "off".
Por voz: «activa el modo ligero», «desactiva el modo ligero», «¿está el modo ligero?».
La lógica pura está en ligero.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import datetime
import re

import ligero
import ligero as LG
from nucleo import J


def _lite_gb(model):
    for m in getattr(J.motorlocal, "CATALOG", []):
        pat = m.get("archivo")
        if pat and re.search(pat, str(model or ""), re.I):
            return m.get("gb")
    return None


def lite_on(cfg=None):
    cfg = cfg or J._ai_cfg()
    try:
        local = J._is_local_ai(cfg)
    except Exception:
        return False
    model = cfg.get("model") or ""
    return LG.wants_lite(str(J.settings.get("ai_lite", "auto") or "auto"), local, model, _lite_gb(model))


def lite_static():
    """Las instrucciones fijas, cortas. Si cambiaste la personalidad en Ajustes, se respeta la tuya."""
    own = J.settings.get("system_prompt", "")
    base = own if own and own != J.DEFAULT_SYSTEM_PROMPT else LG.LITE_RULES
    return base + f" Hoy es {J.fecha_hablada(datetime.date.today())}."


def lite_router(prompt):
    return J.ROUTER_PROMPT.format(skills=LG.pick_actions(J.router_catalog(prompt), prompt) or "- (ninguna para esta orden)")


_LITE_VOICE = re.compile(r"^(?:jarvis\s+)?(activa|enciende|pon|desactiva|apaga|quita)\s+(?:el\s+)?modo\s+ligero(?:\s+(?:de|para)\s+la\s+ia(?:\s+local)?)?$")
_LITE_ASK = re.compile(r"\b(?:esta|estas|tienes)\s+(?:(?:activo|activado|encendido|prendido)\s+)?(?:el\s+)?modo\s+ligero\b|\bque es el modo ligero\b")


def ligero74_voice(text, t):
    m = _LITE_VOICE.match(t)
    if m:
        on = m.group(1) in ("activa", "enciende", "pon")
        J.apply_settings({"ai_lite": "on" if on else "off"})
        J.reply("Listo: la IA de tu PC recibe instrucciones cortas, solo las acciones de cada orden y menos historial; "
                "responde más rápido." if on else
                "Listo: la IA de tu PC vuelve a recibir las instrucciones completas (más lenta en un portátil sin tarjeta gráfica).", "IA")
        return True
    if _LITE_ASK.search(t):
        st = str(J.settings.get("ai_lite", "auto"))
        now = lite_on()
        J.reply(("El modo ligero está " + ("encendido" if now else "apagado") + " para la IA que usas ahora. ") +
                {"auto": "Lo pongo solo cuando respondo con un modelo pequeño de tu PC.",
                 "on": "Lo tienes siempre para la IA de tu PC.", "off": "Lo tienes apagado."}.get(st, "") +
                " Sirve para que la IA de tu PC conteste más rápido: lee instrucciones cortas y menos historial.", "IA")
        return True
    return False


__all__ = ["ligero", "lite_on", "lite_router", "lite_static", "ligero74_voice", "_LITE_ASK", "_LITE_VOICE"]
