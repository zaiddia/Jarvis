"""12.144 (lógica pura): el estudio de cine con Google Flow. Qué escena toca, cuántos créditos pide y qué descarga es de cuál.

Flow no tiene una conexión oficial para programas, así que el botón de generar lo pulsa la persona en su propia cuenta: Jarvis le deja cada
instrucción copiada, recoge lo que descargue y arma la película. No toca la página ni la cuenta.
"""
import os
import re

import agenteweb as AW
import cine

norm = AW.norm
GRATIS = 50                                                  # créditos de Flow al día sin suscripción (ayuda de Google, diciembre de 2026)
_URL = re.compile(r"https://(?:flow\.google\.com|labs\.google)/(?:[\w-]+/){0,5}project/[0-9a-fA-F-]{8,64}(?![\w-])")
_PELI = r"(?:(?:la |el |mi )?(?:pelicula|peli|cortometraje|corto)|las escenas(?: de la pelicula)?)"
_NUM = {"uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15}
_N = r"(\d{1,2}|" + "|".join(_NUM) + ")"
# 12.148: las páginas donde generas tú, y cómo las puede escribir el micrófono
SITIOS = {"flow": ("Flow", "https://flow.google.com/", r"(?:google )?flow"), "meta": ("Meta AI", "https://www.meta.ai/", r"(?:meta(?: ai| ia)?(?: vibes)?|vibes(?: ai)?)"),
          "qwen": ("Qwen Chat", "https://chat.qwen.ai/", r"(?:qwen|kwen|quen|cuen)(?: chat| studio)?")}
_S = "(?:" + "|".join(v[2] for v in SITIOS.values()) + ")"
_R = [(k, re.compile(r"^(?:jarvis )?" + p + "$")) for k, p in (
    ("abre", r"(?:abre|abreme|muestrame) (?:el |mi )?(?:proyecto (?:de|en) )?(?:google )?flow|(?:abre|abreme) (?:meta (?:ai|ia)(?: vibes)?|(?:meta )?vibes|qwen(?: chat| studio)?)"),
    ("lleva", rf"(?:lleva|manda|pasa|haz|graba|sigue|continua|crea|genera|anima|empieza|retoma)(?: con)? {_PELI} (?:a|en|con) {_S}"),
    ("copia", rf"copia(?:me)? (?:la |el )?(?:texto de la |instruccion de la )?escena {_N}"),
    ("otra", r"copia(?:me)?(?:la|lo)? (?:otra vez|de nuevo)(?: la escena)?"),
    ("fichas", r"copia(?:me)? (?:las fichas|los personajes|el personaje|la ficha)(?: de (?:la pelicula|los personajes))?"),
    ("repite", rf"(?:repite|rehaz|cambia|vuelve a hacer) la escena {_N}(?: (?:de la pelicula|en {_S}))?"),
    ("salta", r"(?:salta|omite|pasa)(?:te)? (?:esta|la|esa) escena"),
    ("era", rf"(?:ese|este|el ultimo) (?:clip|video) (?:es|era) (?:de |para )?la escena {_N}"),
    ("va", rf"como va {_PELI} (?:en|con) {_S}|que escena(?:s)? (?:falta|faltan|sigue)(?: en {_S})?"),
    ("costo", rf"cuantos creditos (?:cuesta|gasta|necesita|pide) {_PELI}(?: en {_S})?"),
    ("para", rf"(?:para|cierra|termina|deten) (?:con )?{_S}|deja de esperar (?:los clips|las descargas)"))]


def enlace(text):
    """El enlace del proyecto de Flow que venga en el mensaje, o ""."""
    m = _URL.search(str(text or ""))
    return m.group(0) if m else ""


def orden(t):
    """→ (qué, número o 0) o None."""
    n = norm(t)
    for k, r in _R:
        m = r.match(n)
        if m:
            g = next((x for x in m.groups() if x), "")
            return k, (_NUM.get(g) or int(g)) if g else 0
    return None


def sitio(t):
    """Cuál de las páginas nombra, o ""."""
    n = norm(t)
    return next((k for k, v in SITIOS.items() if re.search(rf"\b{v[2]}\b", n)), "")


def con_sitio(t):
    """«… con Flow», «… con Meta AI» o «… con Qwen» al final de «crea una película…». → (orden sin eso, página o "")."""
    m = re.search(rf"\s+(?:con|en|usando)\s+({_S})$", t)
    return (t[:m.start()], sitio(m.group(1))) if m else (t, "")


def aviso(donde, faltan, vertical=False):
    """Lo que conviene saber de esa página antes de empezar."""
    if donde == "meta":
        return "Meta puede darte primero una imagen: escoge una y toca Animar. Es gratis hasta un límite diario que no publica."
    if donde == "qwen":
        return "Escoge crear video" + (" en 9:16" if vertical else " en 16:9") + ". Qwen da 40 créditos al día y cada video gastaba 25, así que alcanza para uno diario: mañana di «sigue la película en Qwen»."
    return f"Formato {'9:16' if vertical else '16:9'}. Son {cuenta(faltan)}. Sin suscripción, Flow da {GRATIS} al día; mira el costo allá antes de generar."


def hechas(folder):
    """Las escenas que ya tienen clip con su número. → {número: ruta}."""
    d, out = os.path.join(folder, "clips"), {}
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        k = cine.clip_num(f)
        if f.lower().endswith(cine.CLIP_EXT) and k and k not in out:
            out[k] = os.path.join(d, f)
    return out


def sigue(n, listas, saltadas=()):
    """La próxima escena sin clip, o 0."""
    return next((k for k in range(1, n + 1) if k not in listas and k not in saltadas), 0)


def creditos(escenas):
    """→ {"360", "720", "veo"}: lo que piden esas escenas con cada modelo, según la ayuda de Flow."""
    s = sum(x["segundos"] for x in escenas)
    return {"360": s, "720": 3 * s, "veo": 10 * len(escenas)}


def cuenta(escenas):
    c = creditos(escenas)
    return f"unos {c['360']} créditos en Omni Flash a 360p, {c['720']} a 720p {'u' if str(c['veo'])[0] == '8' else 'o'} {c['veo']} en Veo 3.1 Lite"


def fichas(g):
    """Para crear primero los personajes en Flow y usarlos como referencia."""
    return "\n\n".join(f"{p['nombre']}: {p['ficha']} Estilo: {g['estilo_visual']}. Cuerpo entero, de frente, fondo liso, sin texto." for p in g["personajes"])


def nuevos(antes, ahora):
    """Los videos que terminaron de descargarse. antes/ahora: {ruta: (tamaño, fecha)}; conocidos y en crecimiento no cuentan. → [ruta] por fecha."""
    return sorted((p for p, v in ahora.items() if p.lower().endswith(cine.CLIP_EXT) and v[0] > 20000 and antes.get(p) == v), key=lambda p: ahora[p][1])


__all__ = ["enlace", "orden", "con_sitio", "sitio", "aviso", "SITIOS", "hechas", "sigue", "creditos", "cuenta", "fichas", "nuevos", "GRATIS"]
