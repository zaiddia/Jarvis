"""12.122: en la práctica de estudiantes (el QR del tutor personal) nunca responde una IA sin censura.

Tú puedes tenerla de principal: solo mientras se atiende la práctica se usa otra IA que tenga clave (o la de tu PC). Si no
hay otra, la práctica sigue con el banco de preguntas y el tutor dice que no está disponible.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re

import enrutador as EN
from nucleo import J

_UNCENSORED = re.compile(r"uncensored|sin[ _-]?censura|abliterat|heretic|unbound|unfiltered|derestricted", re.I)


def pr122_uncensored(cfg):
    """¿Es una IA sin censura? Por el modelo, venga de Inferway, Infron, OpenRouter, Ollama, tu PC u otro."""
    name = str(cfg.get("model") or "")
    if cfg.get("ai_provider") == "motor":
        name += " " + str(J.settings.get("motor_model") or "")
    return bool(_UNCENSORED.search(name))


def pr122_on():
    return bool(getattr(J._tl, "practica122", False))


def _pr122_none():
    return J.AIError("En la práctica de estudiantes no se usa una IA sin censura y no hay otra lista.", kind="config",
                     why="la práctica no usa la IA sin censura: guarda la clave de otra IA (por ejemplo Gemini, gratis)")


def pr122_guard(cfg):
    """Última barrera, justo antes de llamar al modelo."""
    if pr122_on() and pr122_uncensored(cfg):
        raise _pr122_none()


def pr122_safe(cfg):
    """La IA para la práctica: la tuya si es normal; si no tiene censura, otra que sí."""
    if not pr122_on() or not pr122_uncensored(cfg):
        return cfg
    if not J.net.get("offline"):
        for pid in tuple(J.BACKUP_ORDER) + tuple(EN.EXTRA_BACKUP):
            if J.c73_is_down(pid) or pid == cfg.get("ai_provider"):
                continue
            c = J._ai_cfg({"ai_provider": pid})
            if c.get("key") and not pr122_uncensored(c):
                return c
    c = J._ai_cfg({"ai_provider": "motor"})
    if not pr122_uncensored(c) and J.motor_ready():
        return c
    raise _pr122_none()


def practice_chat(messages, json_mode=False, max_tokens=None):
    """ai_chat para lo que ven los estudiantes en la práctica."""
    old = pr122_on()
    J._tl.practica122 = True
    try:
        return J.ai_chat(messages, json_mode=json_mode, max_tokens=max_tokens)
    finally:
        J._tl.practica122 = old


__all__ = ["pr122_uncensored", "pr122_on", "pr122_guard", "pr122_safe", "practice_chat"]
