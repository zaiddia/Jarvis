"""12.137 (lógica pura): mapas para la clase («muéstrame en el mapa Perú, Chile y Bolivia», «mapa mudo de Colombia») y moléculas en 3D con la forma real.

Mapas: contornos de Natural Earth (dominio público) en static/geo/mapas.json; funcionan sin internet. Moléculas: las más comunes vienen medidas aquí y
las demás se piden a PubChem (la base pública de química de los NIH). Las ideas están en Roamies (AGPL); el código y los datos no salen de allá.
"""
import functools
import json
import math
import os
import re

from agenteweb import norm
from temas import tal_cual

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "geo", "mapas.json")
_ALIAS = {"eeuu": "US", "estados unidos de america": "US", "usa": "US", "inglaterra": "GB", "gran bretana": "GB", "holanda": "NL", "corea": "KR", "myanmar": "MM", "suazilandia": "SZ",
          "republica del congo": "CG", "congo": "CD", "chequia": "CZ", "taiwan": "TW", "qatar": "QA", "vaticano": "VA", "emiratos arabes": "AE", "bielorusia": "BY", "arabia saudi": "SA",
          "turkiye": "TR", "costa de marfil": "CI", "macedonia": "MK", "suriname": "SR", "santo domingo": "DO", "malvinas": "FK", "union sovietica": "", "sudan del sur": "SS"}
_DALIAS = {"valle": "CO-VAC", "san andres": "CO-SAP", "guajira": "CO-LAG", "bogota dc": "CO-DC", "choco": "CO-CHO", "norte santander": "CO-NSA"}
_ZONAS = {"america del sur": "South America", "sudamerica": "South America", "suramerica": "South America", "centroamerica": "Central America", "america central": "Central America",
          "el caribe": "Caribbean", "las antillas": "Caribbean", "europa occidental": "Western Europe", "europa oriental": "Eastern Europe", "africa occidental": "Western Africa",
          "africa oriental": "Eastern Africa", "africa del norte": "Northern Africa", "norte de africa": "Northern Africa", "medio oriente": "Western Asia", "asia central": "Central Asia",
          "sudeste asiatico": "South-Eastern Asia"}
_CONT = {"europa": "Europe", "africa": "Africa", "asia": "Asia", "oceania": "Oceania", "norteamerica": "North America", "america del norte": "North America"}
_GRUPOS = {"paises andinos": "CO EC PE BO", "comunidad andina": "CO EC PE BO", "paises vecinos de colombia": "VE BR PE EC PA", "vecinos de colombia": "VE BR PE EC PA",
           "paises limitrofes de colombia": "VE BR PE EC PA", "paises limitrofes con colombia": "VE BR PE EC PA", "paises nordicos": "SE NO DK FI IS"}
_DGRUPOS = {"eje cafetero": "CO-CAL CO-RIS CO-QUI", "region caribe": "CO-LAG CO-MAG CO-ATL CO-BOL CO-SUC CO-COR CO-CES CO-SAP", "region pacifica": "CO-CHO CO-VAC CO-CAU CO-NAR",
            "region pacifico": "CO-CHO CO-VAC CO-CAU CO-NAR", "region amazonica": "CO-AMA CO-CAQ CO-GUA CO-GUV CO-PUT CO-VAU", "amazonia": "CO-AMA CO-CAQ CO-GUA CO-GUV CO-PUT CO-VAU",
            "region orinoquia": "CO-ARA CO-CAS CO-MET CO-VID", "orinoquia": "CO-ARA CO-CAS CO-MET CO-VID", "llanos orientales": "CO-ARA CO-CAS CO-MET CO-VID",
            "region andina": "CO-ANT CO-BOY CO-CAL CO-CUN CO-DC CO-HUI CO-NSA CO-QUI CO-RIS CO-SAN CO-TOL"}


@functools.lru_cache(maxsize=1)
def datos():
    with open(RUTA, encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(maxsize=2)
def _nombres(base):
    d = {norm(x["n"]): x["id"] for x in datos()[base]}
    ids = {x["id"] for x in datos()[base]}
    d.update({k: v for k, v in (_DALIAS if base == "departamentos" else _ALIAS).items() if v in ids})
    return d


def nombre(i, base="paises"):
    return next((x["n"] for x in datos()[base] if x["id"] == i), i)


def _lugares(q, base):
    """→ ([ids en el orden en que se dijeron], [lo que no se entendió])."""
    n, gr = norm(q), _DGRUPOS if base == "departamentos" else _GRUPOS
    n = re.sub(r"^(?:los|las|la|el|de|del) ", "", n)
    for k, v in gr.items():
        if re.fullmatch(rf"(?:los |las |la )?{k}(?: de colombia)?", n):
            return v.split(), []
    nombres, ids, resto = _nombres(base), [], " " + n + " "
    halla = []
    for k in sorted(nombres, key=len, reverse=True):
        m = re.search(rf"(?<= ){re.escape(k)}(?= )", resto)
        if m:
            halla.append((m.start(), nombres[k]))
            resto = resto[:m.start()] + "·" * len(k) + resto[m.end():]
    for _p, i in sorted(halla):
        if i not in ids:
            ids.append(i)
    return ids, [w for w in re.sub("·+", " ", resto).split() if w not in ("y", "e", "la", "el", "los", "las", "de", "del", "con", "a", "en", "paises", "departamentos", "republica")]


_MAPA = re.compile(r"^(?:jarvis )?(?:(?:muestra|pon|abre|ensena|senala|ubica|dibuja|haz|proyecta|marca|quiero|crea)(?:me|nos|les)? )?"
                   r"(?:(?:en )?(?:el |un |los )?mapas?(?: (mudo|sin nombres|en blanco|politico))?(?: (?:de|del|con|para|a))?(?: (?:la|el|los|las))?(?: (.+))?"
                   r"|(?:a |donde (?:queda|esta|quedan|estan) )?(.{3,120}?) en (?:el|un) mapa(?: (mudo))?)$")
_NO_MAPA = re.compile(r"\b(?:mental|conceptual|jarvis|errores|calor|bits|sitio|curricular|empatia|ruta|curso|tuyo|procesos|sonoro|genetico|aqui|google|maps|casa|direccion|calle|barrio)\b")


def mapa(t):
    """→ {"base", "resaltar", "zona", "titulo", "mudo", "duda"} o None si no es un mapa que Jarvis sepa hacer. duda: lo que habría que preguntarle a la IA."""
    n = re.sub(r"\bmapa ?mundi\b", "mapa del mundo", norm(t))
    m = _MAPA.match(n)
    if not m or _NO_MAPA.search(n) or not re.search(r"\bmapas?\b", n):
        return None
    q = (m.group(2) or m.group(3) or "").strip()
    mudo = bool(re.search(r"mudo|sin nombres|en blanco", n))
    q = re.sub(r"\b(?:mudo|sin nombres|en blanco|politico)\b", " ", q).strip()
    q = re.sub(r"^(?:donde (?:queda|esta|quedan|estan) |de |del |a )", "", re.sub(r"\s+", " ", q))
    q = re.sub(r"^(?:la |el |los |las )", "", q)
    base = {"mudo": mudo, "resaltar": [], "zona": [], "duda": ""}
    if not q:
        return None
    if q in ("mundo", "mundi", "planeta", "todo el mundo", "todos los paises"):
        return {**base, "base": "paises", "titulo": "Mapa del mundo"}
    if re.fullmatch(r"(?:colombia|(?:los )?departamentos(?: de colombia)?|colombia (?:con|por) (?:sus |los )?departamentos)", q):
        return {**base, "base": "departamentos", "titulo": "Colombia y sus departamentos"}
    k = _ZONAS.get(q) or _ZONAS.get("el " + q)
    zona = [x["id"] for x in datos()["paises"] if (k and x["s"] == k) or (q in _CONT and x["k"] == _CONT[q])]
    if zona:
        return {**base, "base": "paises", "zona": zona, "titulo": "Mapa de " + _BONITO.get(q, q.title().replace(" Del ", " del "))}
    m = re.match(r"^(?:colombia|departamentos)(?: de colombia)?(?: con| y| resaltando| senalando)? (.+)$", q)
    dep, sobra_d = _lugares(m.group(1) if m else q, "departamentos")
    pais, sobra_p = _lugares(q, "paises")
    if dep and not sobra_d and (m and not (pais and not sobra_p) or len(dep) > len(pais) or not pais):
        return {**base, "base": "departamentos", "resaltar": dep, "titulo": _lista([nombre(i, "departamentos") for i in dep])}
    if pais and not sobra_p:
        return {**base, "base": "paises", "resaltar": pais, "titulo": _lista([nombre(i) for i in pais])}
    if re.search(r"\b(?:paises|departamentos|capitales|naciones|continentes)\b", q):
        return {**base, "base": "departamentos" if "departamentos" in q else "paises", "duda": q, "titulo": (lambda s: s[:1].upper() + s[1:])(tal_cual(t, q))}
    return None


_BONITO = {"el caribe": "el Caribe", "suramerica": "Suramérica", "sudamerica": "Sudamérica", "centroamerica": "Centroamérica", "america del sur": "América del Sur", "america central": "América Central",
           "norteamerica": "Norteamérica", "america del norte": "América del Norte", "africa": "África", "oceania": "Oceanía", "africa occidental": "África Occidental", "africa oriental": "África Oriental",
           "africa del norte": "África del Norte", "norte de africa": "el norte de África", "medio oriente": "Medio Oriente", "sudeste asiatico": "el Sudeste Asiático", "las antillas": "las Antillas"}


def _lista(xs):
    if not xs:
        return ""
    xs = xs[:8] + (["otros"] if len(xs) > 8 else [])
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def mapa_prompt(q, base):
    return (f"¿Cuáles son: «{q[:200]}»? " + ("Son departamentos de Colombia. " if base == "departamentos" else "Son países. ") +
            "Responde SOLO JSON: {\"nombres\": [\"…\"]} con los nombres en español. Solo los que con seguridad cumplen; si la pregunta no se puede responder con una lista, deja la lista vacía.")


def mapa_lee(d, base):
    out = []
    for x in (d or {}).get("nombres") or []:
        i = _nombres(base).get(norm(x))
        if i and i not in out:
            out.append(i)
    return out


# ============================================================================ MOLÉCULAS
_CPK = {1: ("H", "#f5f5f5", .32), 5: ("B", "#ffb5b5", .5), 6: ("C", "#8d99a6", .5), 7: ("N", "#4f7bff", .5), 8: ("O", "#ff4b3e", .48), 9: ("F", "#7ee07a", .45), 11: ("Na", "#b07cf2", .7),
        12: ("Mg", "#7bd88f", .65), 14: ("Si", "#e8c39e", .62), 15: ("P", "#ff9c33", .6), 16: ("S", "#ffe04a", .6), 17: ("Cl", "#3ddc5a", .58), 19: ("K", "#a06be0", .75), 20: ("Ca", "#5fd35f", .72),
        26: ("Fe", "#e07a3f", .62), 29: ("Cu", "#d98b4a", .6), 30: ("Zn", "#9aa0c8", .6), 35: ("Br", "#c0503a", .64), 53: ("I", "#b05ad0", .7)}
_NOMBRE_EL = {"H": "hidrógeno", "C": "carbono", "N": "nitrógeno", "O": "oxígeno", "S": "azufre", "P": "fósforo", "Cl": "cloro", "F": "flúor", "Na": "sodio", "Br": "bromo", "I": "yodo", "Mg": "magnesio",
              "Fe": "hierro", "Ca": "calcio", "K": "potasio", "Si": "silicio", "B": "boro", "Zn": "zinc", "Cu": "cobre"}
# Ángstroms; longitudes y ángulos de enlace experimentales en fase gaseosa.
_T = 1.087 / math.sqrt(3)
_N = 1.012
_LOCAL = {
    "agua": ("Agua", "H₂O", [8, 1, 1], [(0, 0, 0), (.757, -.586, 0), (-.757, -.586, 0)], [(0, 1, 1), (0, 2, 1)], "El ángulo entre los dos hidrógenos es de 104,5 grados."),
    "dioxido de carbono": ("Dióxido de carbono", "CO₂", [6, 8, 8], [(0, 0, 0), (1.162, 0, 0), (-1.162, 0, 0)], [(0, 1, 2), (0, 2, 2)], "Es una molécula recta, con dos enlaces dobles."),
    "metano": ("Metano", "CH₄", [6, 1, 1, 1, 1], [(0, 0, 0), (_T, _T, _T), (_T, -_T, -_T), (-_T, _T, -_T), (-_T, -_T, _T)], [(0, i, 1) for i in range(1, 5)], "Los cuatro hidrógenos forman un tetraedro: 109,5 grados entre enlaces."),
    "amoniaco": ("Amoniaco", "NH₃", [7, 1, 1, 1], [(0, 0, 0)] + [(round(.9377 * math.cos(math.radians(a)), 4), -.381, round(.9377 * math.sin(math.radians(a)), 4)) for a in (0, 120, 240)], [(0, i, 1) for i in (1, 2, 3)],
                 "Tiene forma de pirámide, con 106,7 grados entre enlaces."),
    "oxigeno": ("Oxígeno", "O₂", [8, 8], [(-.604, 0, 0), (.604, 0, 0)], [(0, 1, 2)], "Dos átomos unidos por un enlace doble."),
    "nitrogeno": ("Nitrógeno", "N₂", [7, 7], [(-.549, 0, 0), (.549, 0, 0)], [(0, 1, 3)], "Un enlace triple, muy difícil de romper."),
    "hidrogeno": ("Hidrógeno", "H₂", [1, 1], [(-.3705, 0, 0), (.3705, 0, 0)], [(0, 1, 1)], "La molécula más pequeña que existe."),
    "ozono": ("Ozono", "O₃", [8, 8, 8], [(0, 0, 0), (1.089, -.665, 0), (-1.089, -.665, 0)], [(0, 1, 2), (0, 2, 1)], "Los dos enlaces son iguales en la realidad; aquí uno se dibuja doble."),
    "monoxido de carbono": ("Monóxido de carbono", "CO", [6, 8], [(-.564, 0, 0), (.564, 0, 0)], [(0, 1, 3)], "Es un gas sin olor y muy peligroso."),
    "acido clorhidrico": ("Cloruro de hidrógeno", "HCl", [17, 1], [(0, 0, 0), (1.275, 0, 0)], [(0, 1, 1)], "Disuelto en agua es el ácido clorhídrico."),
}
_ML = {"h2o": "agua", "co2": "dioxido de carbono", "anhidrido carbonico": "dioxido de carbono", "gas carbonico": "dioxido de carbono", "ch4": "metano", "nh3": "amoniaco", "o2": "oxigeno", "n2": "nitrogeno", "h2": "hidrogeno",
       "o3": "ozono", "co": "monoxido de carbono", "hcl": "acido clorhidrico", "cloruro de hidrogeno": "acido clorhidrico"}
_EN = {"cafeina": "caffeine", "aspirina": "aspirin", "etanol": "ethanol", "alcohol": "ethanol", "alcohol etilico": "ethanol", "metanol": "methanol", "glucosa": "glucose", "fructosa": "fructose", "sacarosa": "sucrose",
       "azucar": "sucrose", "benceno": "benzene", "acido acetico": "acetic acid", "vinagre": "acetic acid", "acido citrico": "citric acid", "acido sulfurico": "sulfuric acid", "acido nitrico": "nitric acid",
       "vitamina c": "ascorbic acid", "acido ascorbico": "ascorbic acid", "urea": "urea", "acetona": "acetone", "propano": "propane", "butano": "butane", "etano": "ethane", "eteno": "ethylene", "etileno": "ethylene",
       "acetileno": "acetylene", "colesterol": "cholesterol", "dopamina": "dopamine", "serotonina": "serotonin", "adrenalina": "epinephrine", "melatonina": "melatonin", "paracetamol": "acetaminophen",
       "acetaminofen": "acetaminophen", "ibuprofeno": "ibuprofen", "penicilina": "penicillin g", "adenina": "adenine", "timina": "thymine", "citosina": "cytosine", "guanina": "guanine", "atp": "adenosine triphosphate",
       "glicina": "glycine", "alanina": "alanine", "peroxido de hidrogeno": "hydrogen peroxide", "agua oxigenada": "hydrogen peroxide", "naftaleno": "naphthalene", "naftalina": "naphthalene", "tolueno": "toluene",
       "fenol": "phenol", "formaldehido": "formaldehyde", "capsaicina": "capsaicin", "vainillina": "vanillin", "mentol": "menthol", "glicerina": "glycerol", "glicerol": "glycerol", "acido lactico": "lactic acid", "teobromina": "theobromine"}
_MOL = re.compile(r"^(?:jarvis )?(?:(?:muestra|construye|arma|dibuja|haz|pon|abre|ensena|proyecta|quiero ver|como es)(?:me|nos|les)? )?(?:en (?:3d|tres de) )?(?:la |una )?(?:molecula|estructura molecular|estructura quimica)"
                  r"(?: en (?:3d|tres de))? (?:de|del) (?:la |el |los |las )?(.{2,60}?)(?: en (?:3d|tres de|tres dimensiones))?$")


def molecula(t):
    """«muéstrame la molécula de la cafeína» → «cafeina» o ""."""
    m = _MOL.match(norm(t))
    return tal_cual(t, m.group(1).strip()) if m else ""


def local(q):
    q = _ML.get(norm(q), norm(q))
    x = _LOCAL.get(q)
    return dict(zip(("nombre", "formula", "atomos", "pos", "enlaces", "dato"), x)) if x else None


def en_ingles(q):
    return _EN.get(norm(q), "")


def pubchem(texto, nombre_es):
    """El JSON de PubChem (registro 3D) → la misma forma que local(). ValueError si no trae coordenadas."""
    try:
        c = json.loads(texto)["PC_Compounds"][0]
        pos = {a: i for i, a in enumerate(c["atoms"]["aid"])}
        conf = c["coords"][0]["conformers"][0]
        xyz = [None] * len(pos)
        for a, x, y, z in zip(c["coords"][0]["aid"], conf["x"], conf["y"], conf["z"]):
            xyz[pos[a]] = (float(x), float(y), float(z))
        b = c.get("bonds") or {"aid1": [], "aid2": [], "order": []}
        en = [(pos[i], pos[j], o if o in (1, 2, 3) else 1) for i, j, o in zip(b["aid1"], b["aid2"], b["order"])]
        el = [int(e) for e in c["atoms"]["element"]]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        raise ValueError("PubChem no tiene la forma en 3D de esa sustancia") from e
    if None in xyz or len(el) != len(xyz):
        raise ValueError("PubChem no tiene la forma en 3D de esa sustancia")
    return {"nombre": nombre_es[:1].upper() + nombre_es[1:], "formula": formula(el), "atomos": el, "pos": xyz, "enlaces": en, "dato": "Forma tomada de PubChem."}


def formula(el):
    """Orden de Hill, con subíndices: C, H y lo demás por orden alfabético."""
    cta = {}
    for e in el:
        s = _CPK.get(e, (f"[{e}]",))[0]
        cta[s] = cta.get(s, 0) + 1
    ks = (["C"] + (["H"] if "H" in cta else []) if "C" in cta else []) + sorted(k for k in cta if "C" not in cta or k not in ("C", "H"))
    return "".join(k + ("" if cta[k] == 1 else str(cta[k]).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))) for k in ks)


def escena(m, tope=140):
    """La molécula como escena de escena3d: por pasos (esqueleto, los demás átomos, los hidrógenos). ValueError si es demasiado grande."""
    el, pos, en = list(m["atomos"]), [list(p) for p in m["pos"]], list(m["enlaces"])
    n_en = lambda es: sum(o for _a, _b, o in es)            # noqa: E731
    sin_h = False
    if len(el) + n_en(en) > tope and 6 in el:              # las grandes, sin los hidrógenos (como en los libros)
        ok = [i for i, e in enumerate(el) if e != 1]
        nuevo = {v: k for k, v in enumerate(ok)}
        en = [(nuevo[a], nuevo[b], o) for a, b, o in en if a in nuevo and b in nuevo]
        el, pos, sin_h = [el[i] for i in ok], [pos[i] for i in ok], True
    if len(el) + n_en(en) > tope:
        raise ValueError(f"tiene {len(m['atomos'])} átomos y es demasiado grande para dibujarla bien")
    c = [sum(p[k] for p in pos) / len(pos) for k in range(3)]
    lejos = max([math.dist(p, c) for p in pos] + [.6])
    s = min(3.4, 8.5 / lejos)
    xyz = [[round((p[k] - c[k]) * s, 3) for k in range(3)] for p in pos]
    clase = [0 if e == 6 else 2 if e == 1 else 1 for e in el]
    if 0 not in clase:                                     # sin carbono: primero el centro, luego el resto
        clase = [1 if e != 1 else 2 for e in el]
    pasos = {k: [] for k in (0, 1, 2)}
    visto = set()
    for i, e in enumerate(el):
        sim, col, r = _CPK.get(e, ("?", "#c0c0c0", .6))
        o = {"forma": "esfera", "radio": round(r * s * .62, 3), "pos": xyz[i], "color": col}
        if len(el) <= 12 or sim not in visto:
            o["etiqueta"] = sim if len(el) <= 12 else _NOMBRE_EL.get(sim, sim)
        visto.add(sim)
        pasos[clase[i]].append(o)
    for a, b, n in en:
        p, q = xyz[a], xyz[b]
        d = [q[k] - p[k] for k in range(3)]
        w = (d[1], -d[0], 0) if abs(d[0]) + abs(d[1]) > .05 else (1, 0, 0)
        lw = math.sqrt(sum(x * x for x in w)) or 1
        for j in range(n):
            f = (j - (n - 1) / 2) * .2 * s * .62 / lw
            pasos[max(clase[a], clase[b])].append({"forma": "linea", "desde": [round(p[k] + w[k] * f, 3) for k in range(3)], "hasta": [round(q[k] + w[k] * f, 3) for k in range(3)],
                                                   "grosor": round((.09 if n == 1 else .06) * s * .62, 3), "color": "#c9d3dd"})
    ex = sorted({_NOMBRE_EL.get(_CPK.get(e, ("?",))[0], "otros") for e in el if e not in (1, 6)})
    txt = {0: "El esqueleto de carbono." if any(e != 6 for e in el) else "Los átomos de carbono.",
           1: ("Los átomos de " + _lista(ex) + ".") if 0 in clase else f"{_lista(ex)[:1].upper() + _lista(ex)[1:]}.", 2: "Los hidrógenos, en blanco."}
    out = [{"texto": txt[k], "objetos": pasos[k]} for k in (0, 1, 2) if pasos[k]]
    out[-1]["texto"] += " " + (m.get("dato") or "") + (" No se dibujan los hidrógenos, para que se entienda." if sin_h else "")
    return {"titulo": f"{m['nombre']} · {m['formula']}", "fondo": "#0b1020", "pasos": out}


__all__ = ["datos", "nombre", "mapa", "mapa_prompt", "mapa_lee", "molecula", "local", "en_ingles", "pubchem", "formula", "escena"]
