"""Casa inteligente con Home Assistant (12.9). Lógica pura: qué aparato nombraste y qué servicio llamar.

«Enciende la luz de la sala», «apaga el ventilador», «luz del cuarto al 40 %», «¿está prendida la luz de la cocina?».
Se conecta a TU Home Assistant (en tu red) con un token que creas en tu perfil de Home Assistant.
"""
import difflib
import re
import unicodedata

DOMAINS = ("light", "switch", "fan", "cover", "media_player", "climate", "scene", "script", "input_boolean", "vacuum", "lock")
ON_WORDS = r"(?:enciende|prende|activa|abre|pon)"
OFF_WORDS = r"(?:apaga|desactiva|cierra)"
_ARTS = r"(?:el|la|los|las|mi|mis)\s+"
NOT_HOME = re.compile(r"\b(?:equipo|pc|computador|portatil|pantalla|monitor|microfono|videobeam|proyector|notificaciones|wifi|wi fi|"
                      r"bluetooth|ia|inteligencia|motor|copiloto|camara|modo|ahorro|plan|musica|cancion|radio|volumen|sonido|"
                      r"presentacion|diapositiva|temporizador|alarma|jarvis|voz|subtitulos|tablero|pizarra)\b")


def norm(t):
    t = unicodedata.normalize("NFD", str(t).lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s%]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def parse(t):
    """→ {"accion": on|off|estado, "nombre", "brillo"} o None. t normalizado."""
    t = norm(t)
    m = re.match(rf"^(?:jarvis\s+)?{ON_WORDS}\s+(?:{_ARTS})?(.+?)(?:\s+al?\s+(\d{{1,3}})\s*%?)?$", t)
    if m:
        return {"accion": "on", "nombre": m.group(1), "brillo": int(m.group(2)) if m.group(2) else None}
    m = re.match(rf"^(?:jarvis\s+)?{OFF_WORDS}\s+(?:{_ARTS})?(.+)$", t)
    if m:
        return {"accion": "off", "nombre": m.group(1), "brillo": None}
    m = re.match(rf"^(?:jarvis\s+)?(?:pon\s+)?(?:{_ARTS})?((?:luz|luces|lampara|bombillo)\b.*?)\s+al?\s+(\d{{1,3}})\s*%?$", t)
    if m:
        return {"accion": "on", "nombre": m.group(1), "brillo": int(m.group(2))}
    m = re.match(rf"^(?:jarvis\s+)?(?:esta|estan)\s+(?:prendid[oa]s?|encendid[oa]s?|apagad[oa]s?|abiert[oa]s?|cerrad[oa]s?)\s+(?:{_ARTS})?(.+)$", t)
    if m:
        return {"accion": "estado", "nombre": m.group(1), "brillo": None}
    return None


def entities(states):
    """De /api/states: [{"id","nombre","dominio","estado"}] de los aparatos que se pueden manejar."""
    out = []
    for s in states or []:
        eid = str(s.get("entity_id", ""))
        dom = eid.split(".", 1)[0]
        if dom not in DOMAINS:
            continue
        name = (s.get("attributes") or {}).get("friendly_name") or eid.split(".", 1)[-1].replace("_", " ")
        out.append({"id": eid, "nombre": str(name), "dominio": dom, "estado": str(s.get("state", ""))})
    return out


def match(ents, name, cutoff=0.72):
    """El aparato que nombraste (o None si no hay uno claro)."""
    n = norm(name)
    if not n or NOT_HOME.search(n):
        return None
    best, score = None, 0.0
    for e in ents:
        cand = norm(e["nombre"])
        s = 1.0 if cand == n else difflib.SequenceMatcher(None, n, cand).ratio()
        if n in cand.split() or (len(n) > 3 and (n in cand or cand in n)):
            s = max(s, 0.86)
        if s > score:
            best, score = e, s
    return best if score >= cutoff else None


def service(e, accion, brillo=None):
    """(dominio, servicio, datos) para la API de Home Assistant."""
    dom = e["dominio"]
    data = {"entity_id": e["id"]}
    if dom == "cover":
        return dom, "open_cover" if accion == "on" else "close_cover", data
    if dom == "lock":
        return dom, "unlock" if accion == "on" else "lock", data
    if dom in ("scene", "script"):
        return dom, "turn_on", data
    if dom == "vacuum":
        return dom, "start" if accion == "on" else "return_to_base", data
    if dom == "light" and brillo is not None and accion == "on":
        data["brightness_pct"] = max(1, min(100, int(brillo)))
    return dom, "turn_on" if accion == "on" else "turn_off", data


def spoken_state(e):
    st = e["estado"]
    word = {"on": "encendida" if e["dominio"] == "light" else "encendido", "off": "apagada" if e["dominio"] == "light" else "apagado",
            "open": "abierta", "closed": "cerrada", "locked": "con seguro", "unlocked": "sin seguro",
            "unavailable": "sin conexión"}.get(st, st)
    return f"{e['nombre']}: {word}."


# ── 12.117: frases naturales («hace mucho calor», «voy a dormir») → qué aparatos mover ─────────────────────────────
INTENTS = (
    ("calor", re.compile(r"^(?:uf+,? )?(?:que |hace |esta haciendo |tengo )?(?:mucho |demasiado |un )?(?:calor|bochorno)(?: aqui| aca| en (?:la|el) \w+)?$"
                         r"|^(?:me estoy (?:asando|derritiendo|cocinando))$|^(?:esta|hace) (?:muy |demasiado )?(?:caliente|sofocante)(?: aqui| aca)?$")),
    ("frio", re.compile(r"^(?:brr+,? )?(?:que |hace |esta haciendo |tengo )?(?:mucho |demasiado )?frio(?: aqui| aca| en (?:la|el) \w+)?$"
                        r"|^(?:me estoy congelando|esta (?:muy |demasiado )?helado(?: aqui| aca)?)$")),
    ("dormir", re.compile(r"^(?:ya )?(?:me )?voy a dormir$|^(?:es )?hora de dormir$|^me voy a acostar$|^modo (?:noche|dormir)$")),
    ("oscuro", re.compile(r"^(?:esta|esto esta) (?:muy |demasiado )?oscuro(?: aqui| aca)?$|^no (?:se )?veo nada$|^(?:hay )?(?:muy )?poca luz(?: aqui| aca)?$")),
    ("llegue", re.compile(r"^(?:ya )?(?:llegue|estoy en (?:la )?casa)(?: a (?:la )?casa)?$|^(?:hola,? )?ya estoy aqui$")),
    ("salgo", re.compile(r"^(?:ya )?(?:me voy|salgo|voy saliendo)(?: de (?:la )?casa)?$|^modo (?:fuera|ausente)$")),
    ("pelicula", re.compile(r"^(?:vamos a |voy a )?ver una pelicula$|^modo pelicula(?: en casa)?$|^hora de la pelicula$")),
)
_SCENE_WORDS = {"dormir": r"dormir|noche|buenas noches|descanso", "llegue": r"llegada|llegue|bienvenida|en casa",
                "salgo": r"salida|ausente|fuera|me voy", "pelicula": r"pelicula|cine", "oscuro": r"luz|luces",
                "calor": r"fresco|calor", "frio": r"calido|frio"}
_COOL = re.compile(r"ventilador|abanico|aire|clima|split|enfriador")


def intent(t):
    """«hace mucho calor» → "calor"; None si no es una de esas frases."""
    t = norm(t)
    for name, rx in INTENTS:
        if rx.match(t):
            return name
    return None


def plan(name, ents):
    """Qué hacer con los aparatos para esa frase. → [(aparato, accion, brillo)]. Primero una escena con ese nombre."""
    scenes = [e for e in ents if e["dominio"] in ("scene", "script") and re.search(_SCENE_WORDS.get(name, r"$^"), norm(e["nombre"]))]
    if scenes:
        return [(scenes[0], "on", None)]
    lights = [e for e in ents if e["dominio"] == "light"]
    cool = [e for e in ents if e["dominio"] in ("fan", "climate") or (e["dominio"] == "switch" and _COOL.search(norm(e["nombre"])))]
    media = [e for e in ents if e["dominio"] == "media_player"]
    locks = [e for e in ents if e["dominio"] == "lock"]
    if name == "calor":
        return [(e, "on", None) for e in cool if e["estado"] != "on"][:3]
    if name == "frio":
        return [(e, "off", None) for e in cool if e["estado"] not in ("off", "unavailable")][:3]
    if name == "oscuro":
        return [(e, "on", 100) for e in lights if e["estado"] != "on"][:3]
    if name == "llegue":
        return [(e, "on", None) for e in lights if e["estado"] != "on"][:2]
    if name in ("dormir", "salgo"):
        out = [(e, "off", None) for e in lights + media if e["estado"] not in ("off", "unavailable", "standby")]
        out += [(e, "off", None) for e in locks if e["estado"] == "unlocked"]       # «off» en un seguro = ponerle seguro
        if name == "salgo":
            out += [(e, "off", None) for e in cool if e["estado"] not in ("off", "unavailable")]
        return out[:8]
    if name == "pelicula":
        return [(e, "on", 20) for e in lights][:3]
    return []


def plan_spoken(name, done):
    """La respuesta: qué se hizo."""
    if not done:
        return ""
    if len(done) == 1 and done[0][0]["dominio"] in ("scene", "script"):
        return f"Listo, activé «{done[0][0]['nombre']}»."
    on = [e["nombre"] for e, a, _b in done if a == "on"]
    off = [e["nombre"] for e, a, _b in done if a == "off" and e["dominio"] != "lock"]
    lk = [e["nombre"] for e, a, _b in done if e["dominio"] == "lock"]
    parts = []
    if on:
        parts.append(("Encendí " if name != "pelicula" else "Bajé al 20 % ") + _join(on))
    if off:
        parts.append("Apagué " + _join(off))
    if lk:
        parts.append("Le puse seguro a " + _join(lk))
    tail = {"dormir": " Que descanse.", "salgo": " Que le vaya bien.", "llegue": " Bienvenido."}.get(name, "")
    return "Listo. " + "; ".join(parts) + "." + tail


def _join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " y " + names[-1]
