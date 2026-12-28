"""12.108: cambiar el estilo de la interfaz por voz («pon el estilo Cristal», «cambia el estilo a clásico»).

El estilo Stark (static/css/hud3.css) es una capa visual: cristal oscuro, cian eléctrico para Jarvis, violeta para la
persona, magenta en los botones de acción y letra de lectura fácil. No cambia cómo funciona el HUD.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re

from nucleo import J

ESTILOS = {"stark": "Cristal", "iron man": "Cristal", "ironman": "Cristal", "futurista nuevo": "Cristal",
           "clasico": "Clásico", "aurora": "Aurora"}
_RX = re.compile(r"^(?:jarvis[\s,]+)?(?:pon(?:me)?|cambia|usa|activa|deja)\s+(?:el\s+)?(?:estilo|aspecto|look|diseno)\s+(?:de\s+la\s+"
                 r"interfaz\s+|del\s+hud\s+)?(?:a\s+|en\s+|al\s+|por\s+el\s+)?(?:el\s+)?(?:estilo\s+)?"
                 r"(cristal|vidrio|stark|iron ?man|futurista nuevo|clasico|aurora)\b")
_WHICH = re.compile(r"^(?:jarvis[\s,]+)?(?:que|cuales)\s+estilos\s+(?:hay|tienes|tiene la interfaz)\b")


def es108_voice(text, t):
    m = _RX.match(t)
    if m:
        key = m.group(1).replace(" ", "")
        look = {"cristal": "stark", "vidrio": "stark", "ironman": "stark", "futuristanuevo": "stark"}.get(key, key)
        if J.settings.get("look") == look:
            J.reply(f"Ya está en el estilo {ESTILOS[look if look != 'futuristanuevo' else 'stark']}.", "ESTILO")
            return True
        J.apply_settings({"look": look})
        J.socketio.emit("settings_updated", J.public_settings())      # el HUD cambia al instante
        J.reply(f"Listo, profesor: estilo {ESTILOS[look]}." + (" Vidrio con luces de color en todas las ventanas." if look == "stark" else ""),
                "ESTILO")
        return True
    if _WHICH.match(t):
        actual = ESTILOS.get(J.settings.get("look", "stark"), "Cristal")
        J.reply(f"Hay tres estilos: Cristal (vidrio con luces de color), Clásico (visor futurista) y Aurora (azul noche, "
                f"redondeado). Ahora tiene {actual}. Diga, por ejemplo, «pon el estilo Cristal».", "ESTILO")
        return True
    return False


__all__ = ["es108_voice"]
