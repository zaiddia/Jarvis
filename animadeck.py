"""12.161 (lógica pura): una presentación animada a pantalla completa, en un solo archivo que abre sin internet.

La IA entrega el contenido con una lista cerrada de láminas; aquí se valida y static/clase/presenta.html lo dibuja. Las cifras y las citas
textuales solo pasan si están en la fuente (el documento del profesor o Wikipedia): así no se cuela un dato inventado en letra gigante.
"""
import json
import re

import confianza
from agenteweb import norm
from clasepagina import _G, _lista, _t

TIPOS = ("portada", "idea", "puntos", "linea", "cifras", "barras", "comparacion", "proceso", "cita", "foto", "pregunta", "cierre")
# fondo, superficie, texto, texto suave, principal, segundo
AMBIENTES = {"noche": ("#101a3a", "#1b2853", "#f3f5ff", "#aab5dc", "#ffc145", "#6fc3ff"), "selva": ("#0d3327", "#15463a", "#effaf3", "#a5cbb9", "#ffd25e", "#7fe0a8"), "ladrillo": ("#f2f4f3", "#ffffff", "#241b19", "#655b58", "#a63520", "#1f6b75"),
             "mar": ("#04394a", "#0b4e63", "#effbff", "#9fcfdd", "#ff9d6c", "#79e3e0"), "uva": ("#2b1640", "#3c2358", "#faf3ff", "#c6aede", "#ff8fb1", "#9fd0ff"), "papel": ("#fdfdfb", "#eef1f6", "#17202e", "#566277", "#1d4fd8", "#d0342c")}
_ORD = re.compile(r"^(?:jarvis )?(?:por favor )?(?:quiero |necesito )?(?:haz|hazme|crea|creame|arma|armame|prepara|preparame|genera|generame)? ?(?:una |la |unas )?(?:presentacion(?:es)?|diapositivas|exposicion)(?: (?:web|html))? (?:muy )?(?:animadas?|cinematicas?|a pantalla completa|en movimiento)"
                  r"(?: (?:de|para) (?:la )?clase)?(?: (?:sobre|acerca de|de la clase de|del tema|que explique|para explicar|con el tema|de|del) (.+?)| (?:con|de) (?:este|el|mi|estos|mis) (?:documento|archivo|material|pdf|guia|documentos|archivos))?"
                  rf"(?: para (?:los de |el grado |grado )?({_G}))?$")


def orden(t):
    """→ {"tema", "material", "grado"} o None."""
    n = norm(t)
    m = _ORD.match(n)
    if not m:
        return None
    mat = bool(re.search(r"\b(?:con|de) (?:este|el|mi|estos|mis) (?:documento|archivo|material|pdf|guia)", n))
    return {"tema": "" if mat else (m.group(1) or "").strip(), "material": mat, "grado": (m.group(2) or "").strip()}


def prompt(tema, grado="", material="", fuente=""):
    p = f"""Diseña una presentación para proyectar en clase a estudiantes de {'grado ' + str(grado) if grado else 'bachillerato'} en Colombia: {tema or 'el tema del material adjunto'}.
Se ve desde el fondo del salón: una sola idea por lámina, muy pocas palabras en pantalla y lo demás en las notas del profesor. Entre 9 y 14 láminas que cuenten algo de principio a fin: empieza con una pregunta o un hecho que dé curiosidad y termina con lo que deben recordar.

Tipos de lámina (usa SOLO estos campos y mezcla al menos seis tipos). Todas llevan "notas": 2 o 3 frases para que las diga el profesor.
- portada: "titulo" (máximo 7 palabras), "bajada" (una pregunta o frase).   - idea: "texto" (una frase de máximo 18 palabras).
- puntos: "titulo", "puntos" (2 a 4, de máximo 12 palabras).
- linea: "titulo", "hechos": [{{"cuando": "1810", "que": "máximo 12 palabras"}}] (3 a 6).
- cifras: "titulo", "cifras": [{{"valor": "71 %", "que": "de la superficie es agua"}}] (1 a 3, solo cifras que estén en la fuente).
- barras: "titulo", "unidad", "datos": [{{"nombre": "…", "valor": 12.5}}] (3 a 7, misma unidad, solo valores que estén en la fuente).
- comparacion: "titulo", "a": {{"nombre": "…", "puntos": ["…"]}}, "b": {{"nombre": "…", "puntos": ["…"]}} (2 a 4 puntos cada lado).
- proceso: "titulo", "pasos" (3 a 6, de máximo 10 palabras).
- cita: "texto", "autor" (solo si la frase está palabra por palabra en la fuente).
- foto: "busca" (qué buscar en Wikimedia Commons, concreto), "titulo" (máximo 8 palabras).   (2 o 3 en total)
- pregunta: "pregunta", "opciones" (3 o 4), "correcta" (número desde 0), "porque".   (1 o 2 en total)
- cierre: "titulo", "puntos" (3 cosas para recordar), "tarea" (algo corto para hacer).

Fórmulas en texto simple (x², ½, √). Revisa que la respuesta correcta de verdad lo sea.
"""
    if material:
        p += "\nBásate en el material del profesor y no lo contradigas:\n" + confianza.wrap(material[:16000], "MATERIAL") + confianza.RULE + "\n"
    elif fuente:
        p += "\nLos datos, fechas y cifras deben salir de aquí:\n" + confianza.wrap(fuente[:11000], "ARTÍCULO DE WIKIPEDIA") + confianza.RULE + "\n"
    else:
        p += "\nNo hay fuente a la mano: no uses láminas de cifras, barras ni cita.\n"
    return p + f'\nElige un "ambiente" que vaya con el tema: {", ".join(AMBIENTES)}. Responde SOLO JSON: {{"titulo": "…", "ambiente": "noche", "laminas": [{{"tipo": "portada", …}}]}}'


def _nums(t):
    """Los números de un texto, sin separadores: «1.345,5» → 13455 (así da igual cómo estén escritos)."""
    return {re.sub(r"\D", "", x).lstrip("0") or "0" for x in re.findall(r"\d[\d.,\u00a0\u202f ]*\d|\d", str(t))} | {x.lstrip("0") or "0" for x in re.findall(r"\d+", str(t))}


def _esta(valor, nums):
    v = re.findall(r"\d[\d.,]*\d|\d", str(valor))
    return bool(v) and all((re.sub(r"\D", "", x).lstrip("0") or "0") in nums for x in v)


def _pal(t, n):
    w = t.split()
    return " ".join(w[:n]) + ("…" if len(w) > n else "")


def limpia(d, fuente=""):
    """Las láminas de la IA, validadas contra la fuente. → (presentación, avisos). ValueError si no alcanza."""
    if not isinstance(d, dict):
        raise ValueError("el contenido no es un JSON")
    nums, plano, out, avisos, fotos = _nums(fuente), norm(fuente), [], [], 0
    for x in (d.get("laminas") or [])[:20] if isinstance(d.get("laminas"), list) else []:
        if not isinstance(x, dict) or x.get("tipo") not in TIPOS:
            continue
        tp = x["tipo"]
        s = {"tipo": tp, "titulo": _t(x.get("titulo"), 90), "notas": _t(x.get("notas"), 700)}
        if tp == "portada":
            s["bajada"] = _t(x.get("bajada"), 160)
            ok = bool(s["titulo"]) and not out
        elif tp == "idea":
            s["texto"] = _pal(_t(x.get("texto"), 260), 30)
            ok = bool(s["texto"])
        elif tp in ("puntos", "proceso"):
            k = "puntos" if tp == "puntos" else "pasos"
            s[k] = [_pal(p, 20) for p in _lista(x.get(k), 5 if tp == "puntos" else 6, 200)]
            ok = len(s[k]) >= 2
        elif tp == "linea":
            s["hechos"] = [{"cuando": _t(c.get("cuando"), 24), "que": _pal(_t(c.get("que"), 160), 18)} for c in (x.get("hechos") or [])[:6] if isinstance(c, dict) and _t(c.get("cuando")) and _t(c.get("que"))]
            ok = len(s["hechos"]) >= 2
        elif tp == "cifras":
            cs = [{"valor": _t(c.get("valor"), 18), "que": _pal(_t(c.get("que"), 120), 14)} for c in (x.get("cifras") or [])[:3] if isinstance(c, dict) and _t(c.get("valor")) and _t(c.get("que"))]
            s["cifras"] = [c for c in cs if _esta(c["valor"], nums)]
            avisos += [f"la cifra «{c['valor']}»" for c in cs if c not in s["cifras"]]
            ok = bool(s["cifras"])
        elif tp == "barras":
            ds = []
            for c in (x.get("datos") or [])[:7]:
                try:
                    v = float(c["valor"])
                except (KeyError, TypeError, ValueError):
                    continue
                if 0 <= v < 1e13 and _t(c.get("nombre")):
                    (ds if _esta(f"{v:g}" if v < 1e6 else f"{v:.0f}", nums) else avisos).append({"nombre": _t(c["nombre"], 40), "valor": v} if _esta(f"{v:g}" if v < 1e6 else f"{v:.0f}", nums) else f"el dato «{_t(c['nombre'], 40)}: {c['valor']}»")
            s.update(datos=ds, unidad=_t(x.get("unidad"), 40))
            ok = len(ds) >= 2 and max(c["valor"] for c in ds) > 0
        elif tp == "comparacion":
            for k in "ab":
                y = x.get(k) if isinstance(x.get(k), dict) else {}
                s[k] = {"nombre": _t(y.get("nombre"), 40), "puntos": [_pal(p, 16) for p in _lista(y.get("puntos"), 4, 160)]}
            ok = all(s[k]["nombre"] and s[k]["puntos"] for k in "ab")
        elif tp == "cita":
            s.update(texto=_t(x.get("texto"), 300).strip("«»\"“” "), autor=_t(x.get("autor"), 80))
            ok = bool(s["texto"] and s["autor"]) and norm(s["texto"]) in plano
            if s["texto"] and not ok:
                avisos.append(f"la cita de {s['autor'] or 'autor desconocido'}")
        elif tp == "foto":
            fotos += 1
            s["busca"] = _t(x.get("busca"), 90)
            ok = bool(s["busca"]) and fotos <= 3
        elif tp == "pregunta":
            op = _lista(x.get("opciones"), 4, 120)
            try:
                c = int(x.get("correcta"))
            except (TypeError, ValueError):
                c = -1
            s.update(pregunta=_t(x.get("pregunta"), 220), opciones=op, correcta=c, porque=_t(x.get("porque"), 260))
            ok = bool(s["pregunta"]) and len(op) >= 2 and 0 <= c < len(op) == len({norm(o) or o for o in op}) == len(x.get("opciones") or [])
        else:
            s.update(puntos=[_pal(p, 18) for p in _lista(x.get("puntos"), 4, 180)], tarea=_t(x.get("tarea"), 200))
            ok = bool(s["puntos"])
        if ok:
            out.append(s)
    if len(out) < 4:
        raise ValueError("el contenido llegó muy incompleto")
    tit = _t(d.get("titulo"), 90) or next((s["titulo"] for s in out if s["titulo"]), "Presentación")
    if out[0]["tipo"] != "portada":
        out.insert(0, {"tipo": "portada", "titulo": tit, "bajada": "", "notas": ""})
    a = norm(d.get("ambiente"))
    return {"titulo": tit, "ambiente": a if a in AMBIENTES else "noche", "laminas": out}, list(dict.fromkeys(avisos))


def html(plantilla, d, creditos=(), docente=""):
    """El archivo final: la plantilla con el contenido como datos (nada de lo que diga la IA se ejecuta)."""
    dato = json.dumps(dict(d, creditos=list(creditos), docente=docente), ensure_ascii=False)
    for a, b in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        dato = dato.replace(a, b)
    esc = d["titulo"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    col = ";".join(f"--{k}:{v}" for k, v in zip(("f", "c", "t", "s", "a", "b"), AMBIENTES[d["ambiente"]], strict=True))
    return plantilla.replace("__COLORES__", col).replace("__TITULO__", esc).replace("__DATOS__", dato)
