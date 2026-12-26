"""12.128: grabar una reunión en el PC. Lógica pura: qué frase es, los niveles, y juntar el sonido del PC con tu micrófono."""
import os
import re

RATE = 16000
MAX_SEG = 3 * 3600
SILENCIO_SEG = 15 * 60
_Q = (r"(?:la|esta|mi|una) (?:reunion|videollamada|videoconferencia|llamada(?: de (?:meet|zoom|teams))?|charla|capacitacion|clase virtual|conferencia)(?: (?:de|en|por) (?:meet|zoom|teams|google meet|area|padres))?|"
      r"(?:el|la) (?:meet|zoom|teams)|(?:el )?(?:audio|sonido) (?:del (?:pc|computador|equipo)|de la (?:reunion|videollamada|llamada))")
_GRABA = re.compile(rf"^(?:jarvis )?(?:graba(?:me)?|empieza a grabar|comienza a grabar|inicia la grabacion de|toma nota de|toma notas de) (?:{_Q})(?P<x>.*)$")
_PARA = re.compile(r"^(?:jarvis )?(?:(?:termina|para|deten|finaliza|cierra|corta) (?:de grabar|la grabacion)(?: de la reunion)?|deja de grabar|ya (?:termino|acabo) la (?:reunion|videollamada|llamada|capacitacion)|"
                   r"termina(?:r)? la reunion y (?:haz|saca|hazme|sacame) el acta)$")
_BOTA = re.compile(r"^(?:jarvis )?(?:descarta|borra|bota|cancela|elimina) la grabacion(?: de la reunion)?$")
_ESTADO = re.compile(r"^(?:jarvis )?(?:(?:estas|sigues) grabando|cuanto (?:llevas|llevamos) grabando)$")
_OTRA = re.compile(r"^(?:jarvis )?(?:(?:reintenta|intenta otra vez|vuelve a intentar|saca|hazme|haz) (?:el acta de |con )?(?:la )?grabacion(?: pendiente| guardada)?|(?:saca|haz) el acta de la grabacion(?: pendiente)?)$")


def orden(t):
    """t normalizada. → ("graba", {"local", "acta"}) · ("para",) · ("descarta",) · ("estado",) · ("reintenta",) · None."""
    m = _GRABA.match(t)
    if m:
        x = m.group("x")
        return "graba", {"local": bool(re.search(r"\b(?:solo|unicamente) en (?:mi|el|este) (?:pc|computador|equipo)\b|\bsin (?:internet|enviar|mandar)\b", x)),
                         "acta": not re.search(r"\b(?:solo (?:el )?texto|sin acta|solo transcri\w+)\b", x)}
    for rx, k in ((_PARA, "para"), (_BOTA, "descarta"), (_ESTADO, "estado"), (_OTRA, "reintenta")):
        if rx.match(t):
            return (k,)
    return None


def pico(b):
    """El nivel (0 a 1) de un trozo de sonido de 16 bits."""
    import array
    a = array.array("h", b[:len(b) // 2 * 2])
    return max(max(a), -min(a)) / 32768 if a else 0.0


def dura(seg):
    seg = int(seg)
    h, m = seg // 3600, seg % 3600 // 60
    return f"{h} h {m} min" if h else f"{m} min" if m else f"{seg} s"


def mezcla_cmd(ff, pistas, salida):
    """El comando que junta las pistas crudas en un .mp3 liviano. dynaudnorm empareja al que suena lejos con el que suena cerca."""
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-y"]
    for p in pistas:
        cmd += ["-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", p]
    n = len(pistas)
    fil = ";".join(f"[{i}:a]dynaudnorm=f=250:g=15[a{i}]" for i in range(n)) + ";" + "".join(f"[a{i}]" for i in range(n)) + (f"amix=inputs={n}:duration=longest:normalize=0,alimiter=limit=0.95[s]" if n > 1 else "anull[s]")
    return cmd + ["-filter_complex", fil, "-map", "[s]", "-ac", "1", "-ar", str(RATE), "-b:a", "40k", salida]


def pendientes(carpeta):
    """Las grabaciones que quedaron a medias (se fue la luz) → [(base, [pistas])] y las ya juntas sin acta → [ruta]."""
    crudas, listas = {}, []
    try:
        for f in sorted(os.listdir(carpeta)):
            m = re.match(r"^(.+)\.(pc|mic)\.pcm$", f)
            p = os.path.join(carpeta, f)
            if m and os.path.getsize(p) > RATE * 2 * 20:
                crudas.setdefault(m.group(1), []).append(p)
            elif f.endswith(".mp3"):
                listas.append(p)
    except OSError:
        pass
    return list(crudas.items()), listas
