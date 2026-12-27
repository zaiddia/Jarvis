"""12.139 (lógica pura): las ventanas por el nombre del programa: «minimiza Spotify», «pon Word a la izquierda y Chrome a la derecha», «pasa Excel al otro
monitor», «cierra todo menos Word», «baja el volumen de Spotify a 20», «silencia Chrome».

La idea está en Mark LVIII de FatihMakes (CC BY-NC); este código es propio.
"""
import re

from agenteweb import norm

_J = r"^(?:jarvis )?(?:por favor )?"
_ESTA = r"(?:(?:esta|la) ventana|esto|esta)"
_LADO = {"izquierda": "izquierda", "derecha": "derecha", "arriba": "arriba", "abajo": "abajo"}
_NUM = {"uno": 1, "primer": 1, "primero": 1, "dos": 2, "segundo": 2, "tres": 3, "tercer": 3, "tercero": 3}
_SIMPLE = re.compile(_J + r"(minimiza|maximiza|restaura|agranda|esconde)(?:r|me)?(?: la ventana de(?:l)?)?(?: el| la| a)? (.{2,40})$")
_PON = re.compile(_J + r"(?:pon|ponme|manda|coloca|acomoda|ubica|deja)(?: la ventana de(?:l)?)?(?: el| la| a)? (.{2,40}?) (?:a|en|hacia)(?: la)?(?: mitad(?: de(?: la)?| a la)?)?(?: la)? (izquierda|derecha|arriba|abajo)$")
_DOS = re.compile(_J + r"(?:pon|ponme|acomoda|coloca|deja)(?: el| la| a)? (.{2,40}?) (?:a la |en la )?izquierda y(?: el| la| a)? (.{2,40}?) (?:a la |en la )?derecha$")
_JUNTAS = re.compile(_J + r"(?:pon|ponme|acomoda|coloca|deja)(?: el| la| a)? (.{2,40}?) y(?: el| la| a)? (.{2,40}?) (?:lado a lado|juntos|juntas|uno al lado del otro|una al lado de la otra|en dos mitades)$")
_MON = re.compile(_J + r"(?:pasa|manda|mueve|lleva|pon)(?: la ventana de(?:l)?)?(?: el| la| a)? (.{2,40}?) (?:al|a la|en el|en la) (?:(otro|otra|siguiente|segundo|segunda|primer|primero|primera|tercer|tercero) (?:monitor|pantalla)|(?:monitor|pantalla) (\d|uno|dos|tres|principal))$")
_MENOS = re.compile(_J + r"cierra(?:me)? (?:todo|todas las ventanas|todos los programas|todas las aplicaciones|lo demas) (?:menos|excepto|salvo|pero deja|y deja)(?: abiertos?)?(?: el| la| a)? (.{2,80})$")
_VOL = re.compile(_J + r"(?:(sube|baja|pon|deja)(?:le|me)?(?: el)? (?:volumen|sonido)(?: solo)? (?:de|del|a|al) (.{2,40}?)(?: (?:al?|en|hasta) (\d{1,3})(?: por ciento)?)?|(silencia|calla|quitale el sonido a|quitale el volumen a|devuelvele el sonido a|activa el sonido de)(?: el| la| a)? (.{2,40}))$")
_NOAPP = re.compile(r"^(?:(?:todas|todos|las ventanas|ventanas|los programas|otras?|demas|lo demas|navegador y)\b|(?:el |la |los |las |mi |todo|toda )?(?:musica|volumen|sonido|microfono|notificaciones|telefono|celular|televisor|tele|tv|radio|pc|computador|equipo|sistema|windows|alarma|video|pantalla|ventana|jarvis|alarmas|avisos|clase|"
                    r"hud|orbe|pildora|reactor|grupo|voz|todo|eso|esto|lista|temporizador|salon|parlante\w*|audifonos|hijos|ninos|estudiantes|curso|timbre|luz|luces|ventilador)|\d.*)\b|^(?:la |una |mi |esta )?ventana\b")


def _limpio(x):
    return re.sub(r"^(?:el|la|a|al|mi|programa|ventana de) ", "", x.strip())


def orden(t):
    """→ {"op", "apps": […], …} o None. apps vacío = la ventana que estás usando."""
    n = norm(t)
    m = _MENOS.match(n)
    if m:
        xs = [_limpio(x) for x in re.split(r"\s*(?:,| y | e )\s*", m.group(1)) if x.strip()]
        return {"op": "menos", "apps": xs[:8]} if xs else None
    m = _DOS.match(n) or _JUNTAS.match(n)
    if m and not any(_NOAPP.match(x) for x in m.groups()):
        return {"op": "dos", "apps": [_limpio(m.group(1)), _limpio(m.group(2))]}
    m = _MON.match(n)
    if m and not _NOAPP.match(m.group(1)):
        k = m.group(2) or m.group(3)
        mon = "otro" if k in ("otro", "otra", "siguiente") else 1 if k == "principal" else int(k) if k.isdigit() else _NUM.get(k.rstrip("a") + ("o" if k.endswith("a") else ""), _NUM.get(k, 2))
        return {"op": "monitor", "apps": [_limpio(m.group(1))], "mon": mon}
    m = _PON.match(n)
    if m and not _NOAPP.match(m.group(1)) and not re.fullmatch(_ESTA, m.group(1)) and " y " not in m.group(1):
        return {"op": "lado", "apps": [_limpio(m.group(1))], "lado": _LADO[m.group(2)]}
    m = _SIMPLE.match(n)
    if m and not _NOAPP.match(m.group(2)) and not re.fullmatch(_ESTA, m.group(2)):
        return {"op": {"minimiza": "minimiza", "esconde": "minimiza", "maximiza": "maximiza", "agranda": "maximiza", "restaura": "restaura"}[m.group(1)], "apps": [_limpio(m.group(2))]}
    m = _VOL.match(n)
    if m:
        app = m.group(2) or m.group(5)
        if _NOAPP.match(app):
            return None
        if m.group(1):
            v = int(m.group(3)) if m.group(3) else None
            if v is not None and v > 100 or v is None and m.group(1) in ("pon", "deja"):
                return None
            return {"op": "volumen", "apps": [_limpio(app)], "a": v, "paso": 0 if v is not None else 20 if m.group(1) == "sube" else -20}
        return {"op": "sonido", "apps": [_limpio(app)], "mudo": not m.group(4).startswith(("devuelve", "activa"))}
    return None


def mitad(area, lado):
    """El pedazo del área de trabajo (x0, y0, x1, y1) que toca."""
    x0, y0, x1, y1 = area
    mx, my = x0 + (x1 - x0) // 2, y0 + (y1 - y0) // 2
    return {"izquierda": (x0, y0, mx, y1), "derecha": (mx, y0, x1, y1), "arriba": (x0, y0, x1, my), "abajo": (x0, my, x1, y1)}[lado]


def quedo(pedido, real, margen=40):
    """¿La ventana quedó donde se pidió? (algunos programas tienen un ancho mínimo y no caben)"""
    return all(abs(a - b) <= margen for a, b in zip(pedido, real))


def en_monitor(area_vieja, area_nueva, rect):
    """La misma ventana, con el mismo tamaño si cabe y en el mismo lugar relativo, en otro monitor."""
    (ax, ay, bx, by), (cx, cy, dx, dy), (l, t, r, b) = area_vieja, area_nueva, rect      # noqa: E741
    w, h = min(r - l, dx - cx), min(b - t, dy - cy)
    fx = (l - ax) / max(1, (bx - ax) - (r - l)) if (bx - ax) > (r - l) else 0
    fy = (t - ay) / max(1, (by - ay) - (b - t)) if (by - ay) > (b - t) else 0
    x, y = cx + int(min(1, max(0, fx)) * (dx - cx - w)), cy + int(min(1, max(0, fy)) * (dy - cy - h))
    return x, y, x + w, y + h


__all__ = ["orden", "mitad", "quedo", "en_monitor"]
