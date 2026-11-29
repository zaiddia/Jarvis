"""12.78: las palabras de cortesía no cambian la orden. Lógica pura.

«Jarvis, baja el brillo por favor» es lo mismo que «baja el brillo»: se quitan el nombre al principio y «por favor»,
«porfa», «please» al principio o al final, antes de buscar qué orden es. Solo en los bordes: lo de en medio se respeta
(«dile a Juan por favor que…» queda igual).
"""
import re

_LEAD_T = re.compile(r"^(?:(?:oye|hola|ey|hey|bueno|ok|okay|okey)\s+)?jarvis(?:\s+|$)")
_POLITE = r"(?:por favor|porfa vor|porfavor|porfa|porfis|please|plis)"
_LEAD_P = re.compile(rf"^{_POLITE}\s+")
_TAIL_P = re.compile(rf"\s+(?:{_POLITE}|jarvis)(?:\s+(?:{_POLITE}|jarvis))*$")

_LEAD_X = re.compile(r"^[\s¿¡]*(?:(?:oye|hola|ey|hey|bueno|ok|okay|okey)[\s,]+)?jarvis\b[\s,.:;!¡]*", re.I)
_POLITE_X = r"(?:por\s+favor|porfa\s*vor|porfa|porfis|please|plis)"
_LEAD_PX = re.compile(rf"^[\s¿¡]*{_POLITE_X}[\s,.:;!]+", re.I)
_TAIL_PX = re.compile(rf"[\s,]+(?:{_POLITE_X}|jarvis)(?:[\s,]+(?:{_POLITE_X}|jarvis))*(?=[\s.!?¡¿…]*$)", re.I)


def strip(t, text):
    """(t, text) sin el nombre ni la cortesía en los bordes. Si no queda nada, devuelve lo de antes."""
    t2 = _TAIL_P.sub("", _LEAD_P.sub("", _LEAD_T.sub("", t, count=1), count=1)).strip()
    if not t2 or t2 == t:
        return t, text
    x = _LEAD_PX.sub("", _LEAD_X.sub("", str(text), count=1), count=1)
    x = _TAIL_PX.sub("", x).strip()
    if str(text).lstrip().startswith(("¿", "¡")) and not x.startswith(("¿", "¡")):
        x = str(text).lstrip()[0] + x                  # «¿Jarvis, qué hora es?» → «¿qué hora es?»
    return t2, (x[:1].upper() + x[1:]) if x else str(text)


__all__ = ["strip"]
