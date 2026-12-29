"""12.154 (lógica pura): lo que le enseñas a Jarvis con tus palabras y el repaso que se hace cada noche.

«Cuando te diga "me voy", apaga la música y bloquea el equipo» · «no era eso, quería que abrieras Word» · «olvida lo que te enseñé de "me voy"».
"""
import datetime
import re

import maneras as MA

norm = MA.norm
# palabras con las que se contesta o se para a Jarvis: nunca se cambian
PROHIBIDAS = {"si", "no", "para", "alto", "basta", "jarvis", "ok", "dale", "sigue", "cancela", "parada de emergencia", "listo", "gracias", "ya", "detente", "silencio"}
MAX = 300

_J = r"^(?:jarvis[ ,]+)?"
_COM = "«»\"“”'‘’"
_ENSENA = re.compile(_J + r"(?:(?:aprende|recuerda|ten en cuenta|quiero) que )?cuando (?:yo )?(?:te |le )?(?:diga|digo|pida|pido|escriba|escribo)(?: que)?[ :,]+(.+)$", re.I)
_SIGNIFICA = re.compile(_J + rf"(?:aprende|recuerda|ten en cuenta) que [{_COM}](.+?)[{_COM}] (?:es|significa|quiere decir|equivale a|es lo mismo que)[ :,]+(.+)$", re.I)
_MEDIO = re.compile(r"(?:,\s*|\s+)(?:(?:quiero|necesito) que (?:me )?hagas|(?:lo que )?(?:quiero|quiere) decir(?: es)?|me refiero a|(?:tu )?(?:haz|haces|ejecuta|hazme)(?=\s*[:«\"“])|significa|entiende|eso es)[ :,]+", re.I)
_NO_ERA = re.compile(_J + r"(?:no,?\s+)?(?:(?:eso )?no era eso|eso no (?:es|era) lo que (?:yo )?(?:te )?(?:pedi|pedí|dije|queria|quería)|eso no era|me entendiste mal|entendiste mal)[ ,.:;]+"
                     r"(?:(?:yo )?(?:lo que )?(?:queria|quería|quise decir|era|pedi|pedí|te pedi|te pedí|me referia a|me refería a|quiero|te dije)(?: era| es)?(?: que)?[ :,]+)?(.+)$", re.I)
_OLVIDA = re.compile(_J + rf"(?:olvida|borra|quita) (?:lo que te (?:he )?ense[nñ](?:[eé]|ado) (?:de|sobre|con|cuando (?:te )?digo)|la orden) [{_COM}]?(.+?)[{_COM}]?$", re.I)
_LISTA = re.compile(r"^(?:jarvis )?(?:que (?:te he ensenado|te ensene|ordenes te (?:he ensenado|ensene))|mis (?:ordenes|frases) (?:ensenadas|propias)|muestrame lo que te (?:he ensenado|ensene))$")
_NOENT = re.compile(r"^(?:jarvis )?(?:(?:que|cuales) (?:cosas |frases |ordenes )?no (?:me )?(?:has entendido|entendiste|entiendes)(?: (?:hoy|esta semana))?|(?:abre|muestra|muestrame) (?:lo que no (?:me )?entendiste|el repaso|tu repaso)|"
                    r"(?:quiero ensenarte|te quiero ensenar)(?: (?:cosas|ordenes|frases|algo))?)$")
_REVISA = re.compile(r"^(?:jarvis )?(?:haz|hazte|corre|inicia)(?:me)? (?:el |tu |la |un )?(?:repaso|examen diario|revision (?:diaria|de la noche))$")
_AMANECE = re.compile(r"^(?:jarvis )?(?:como amaneciste|que (?:arreglaste|revisaste|encontraste) (?:anoche|hoy|esta noche)|como (?:salio|te fue en) (?:el|tu) repaso)$")


def _limpia(s):
    return re.sub(r"\s+", " ", str(s or "")).strip(f" .,;:{_COM}¿?¡!")


def _parte(cuerpo):
    """«"me voy", apaga todo» · «me voy haz "x"» · «me voy apaga la música» → (frase, orden) o None."""
    s = cuerpo.strip()
    m = re.match(rf"^[«\"“'‘](.+?)[»\"”'’]\s*[,:]?\s*(.+)$", s)
    if m:
        return m.group(1), re.sub(r"^(?:tu |t[uú] )?(?:(?:haz|haces|ejecuta)\s*[:,]\s*|quiero que |es que |me refiero a |significa )", "", m.group(2), flags=re.I)
    m = _MEDIO.search(s)
    if m and s[:m.start()].strip():
        return s[:m.start()], s[m.end():]
    if "," in s:
        a, b = s.split(",", 1)
        return a, b
    pal = s.split()                                        # sin coma (por voz): la orden empieza en el primer verbo de orden que no abre la frase
    for i in range(1, len(pal)):
        v = MA.verbo(norm(pal[i]))
        if v and v[2] in ("tu",) and len(pal) - i >= 2:
            return " ".join(pal[:i]), " ".join(pal[i:])
    return None


def ensena(texto):
    """→ (frase, orden) si estás enseñando algo; ("", motivo) si se entendió pero no se puede; None si no es eso."""
    t = str(texto or "").strip()
    m = _SIGNIFICA.match(t)
    p = (m.group(1), m.group(2)) if m else None
    if not p:
        m = _ENSENA.match(t)
        if not m:
            return None
        p = _parte(m.group(1))
        if not p:
            return None
    frase, orden = _limpia(p[0]), _limpia(re.sub(r"^(?:t[uú] |entonces |que )+", "", p[1].strip(), flags=re.I))
    n = norm(frase)
    if len(n) < 2 or len(orden) < 3 or len(n) > 120 or len(orden) > 300:
        return None
    pr = norm(orden).split()[0]
    if not (MA.verbo(pr) or pr in ("modo", "volumen", "brillo", "silencio", "captura")) and re.search(r"\b(?:me refiero a|quiere decir|significa|entiende)\b", norm(t)):
        return None                                        # «cuando digo 7A me refiero a matemáticas» es un dato, no una orden
    if n in PROHIBIDAS:
        return "", f"«{frase}» la uso para contestarme o para pararme, así que no la puedo cambiar. Escoge otra."
    if n == norm(orden):
        return "", "Es la misma frase. Dime con qué palabras me lo vas a pedir y qué quieres que haga."
    return frase, orden


def corrige(texto):
    """«no era eso, quería que abrieras Word» → «que abrieras Word» sin el «que»; None si no es una corrección con la orden."""
    m = _NO_ERA.match(str(texto or "").strip())
    o = _limpia(m.group(1)) if m else ""
    if len(o) < 4 or len(norm(o).split()) < 2 or re.match(r"(?:lo|la|el) que\b|asi\b|para mi\b", norm(o)):
        return None
    v = MA.verbo(norm(o.split()[0]))
    if v and v[2] in ("que", "inf", "usted"):              # «que abrieras Word», «poner música» → «abre Word», «pon música»
        p = MA.principal(("quiero " if v[2] == "inf" else "quiero que ") + o)
        if p:
            return p[0]
    return o


def pide(texto, t):
    """→ ("olvida", frase) | ("lista",) | ("no_entendi",) | ("repaso",) | ("anoche",) | None"""
    m = _OLVIDA.match(str(texto or "").strip())
    if m:
        return "olvida", _limpia(m.group(1))
    for rx, que in ((_LISTA, "lista"), (_NOENT, "no_entendi"), (_REVISA, "repaso"), (_AMANECE, "anoche")):
        if rx.match(t):
            return (que,)
    return None


def pasos(orden):
    """«apaga la música y bloquea el equipo» → las dos órdenes. Solo corta delante de otro verbo de orden."""
    out, act = [], []
    pal = str(orden or "").split()
    i = 0
    while i < len(pal):
        w = norm(pal[i])
        sig = 1 + (1 if i + 1 < len(pal) and norm(pal[i + 1]) in ("luego", "despues", "tambien") else 0)
        v = MA.verbo(norm(pal[i + sig])) if w in ("y", "luego", "despues") and i + sig < len(pal) else None
        if act and v and v[2] == "tu" and len(act) >= 2:
            out.append(" ".join(act).strip(" ,;"))
            act = []
            i += sig
            continue
        act.append(pal[i])
        i += 1
    if act:
        out.append(" ".join(act).strip(" ,;"))
    return [o for o in out if o][:8]


def pendientes(fallos, no_era, ensenadas, vistas, dias=14, hoy=None):
    """Junta lo que no supo hacer y los «no era eso», sin repetir ni lo ya resuelto. → [{"frase", "veces", "fecha", "que"}] lo más repetido primero."""
    hoy = hoy or datetime.date.today()
    corte = (hoy - datetime.timedelta(days=dias)).isoformat()
    out = {}
    for frase, fecha, que in [(f.get("t"), f.get("f"), "no supe hacerlo") for f in fallos] + [(x.get("frase"), str(x.get("t"))[:10], "hice otra cosa") for x in no_era]:
        n = norm(frase)
        if not n or not fecha or str(fecha) < corte or n in ensenadas or n in vistas or len(n) > 160:
            continue
        x = out.setdefault(n, {"frase": str(frase).strip(), "veces": 0, "fecha": str(fecha), "que": que})
        x["veces"] += 1
        x["fecha"] = max(x["fecha"], str(fecha))
    return sorted(out.values(), key=lambda x: (x["veces"], x["fecha"]), reverse=True)[:40]


def toca(ahora, ultimo, ocioso, encendido):
    """¿Hago ya el repaso de hoy? De 2 a 6 si nadie usa el equipo; si estaba apagado, en la mañana, pasados 6 minutos de abrir. ocioso y encendido: segundos."""
    if ultimo == ahora.date().isoformat():
        return False
    if 2 <= ahora.hour < 6:
        return ocioso >= 600
    return 6 <= ahora.hour < 22 and encendido >= 360


def cuenta(rep):
    """El repaso dicho en una o dos frases."""
    mal = [x for x in rep["items"] if x["estado"] == "fallo"]
    arr = [x["arreglado"] for x in rep["items"] if x.get("arreglado")]
    s = f"Revisé {len(rep['items'])} cosas. "
    if arr:
        s += "Arreglé " + ("esto: " if len(arr) == 1 else f"{len(arr)}: ") + "; ".join(arr[:3]) + ". "
    if mal:
        s += ("Falta una: " if len(mal) == 1 else f"Faltan {len(mal)}: ") + "; ".join(x["texto"].rstrip(".") for x in mal[:3]) + ". "
    elif not arr:
        s += "Todo está bien. "
    if rep.get("frases"):
        n = rep["frases"]
        s += f"Hay {n} {'frase' if n == 1 else 'frases'} que no te entendí: di «quiero enseñarte» para decirme qué {'era' if n == 1 else 'eran'}."
    return s.strip()
