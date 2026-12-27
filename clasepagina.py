"""12.143 (lógica pura): la página web interactiva de una clase, en un solo archivo que abre sin internet.

La IA no escribe código: entrega el contenido con una lista cerrada de secciones, aquí se valida y la página la dibuja siempre el mismo programa
(static/clase/plantilla.html). Las fórmulas de los simuladores pasan por el analizador de panel.py.
"""
import json
import re

import agenteweb as AW
import confianza
import panel

norm = AW.norm
_G = r"(?:el )?(?:grado )?(?:\d{1,2}(?: ?[a-h])?|sexto|septimo|octavo|noveno|decimo|undecimo|once|primero|segundo|tercero|cuarto|quinto)(?: [a-h])?"
_ORD = re.compile(r"^(?:jarvis )?(?:haz|hazme|crea|creame|arma|armame|prepara|preparame|genera|generame) (?:una |la )?pagina(?: web)?(?: interactiva| de (?:la )?clase| para (?:la clase|mis estudiantes))*"
                  r"(?: (?:sobre|acerca de|de la clase de|que explique|para explicar|con el tema) (.+?)| (con (?:este|el|mi|estos|mis) (?:documento|archivo|material|pdf|guia|documentos|archivos)))"
                  rf"(?: con (?:este|el|mi|estos|mis) (?:documento|archivo|material|pdf|guia|documentos|archivos))?(?: para (?:los de )?({_G}))?$")
TIPOS = ("texto", "idea", "foto", "tarjetas", "tabla", "linea", "pasos", "simulador", "quiz", "parejas", "ordenar", "reto")
COLORES = {"azul": ("#1f5fbf", "#e8a33d"), "verde": ("#1d7a55", "#d9822b"), "vino": ("#8f2f45", "#2f7f8f"), "morado": ("#5b46a8", "#c98a1b"), "naranja": ("#b8521a", "#1f6f8b"), "petroleo": ("#14616b", "#c4562f")}


def orden(t):
    """→ {"tema", "material", "grado"} o None."""
    n = norm(t)
    m = _ORD.match(n)
    if not m or re.search(r"\bantigravity\b|\bcodigo\b|\bhtml\b", n):
        return None
    return {"tema": (m.group(1) or "").strip(), "material": bool(re.search(r"\bcon (?:este|el|mi|estos|mis) (?:documento|archivo|material|pdf|guia)", n)), "grado": (m.group(3) or "").strip()}


def prompt(tema, grado="", material="", fuente=""):
    p = f"""Diseña el contenido de una página web interactiva para que estudiantes de {'grado ' + str(grado) if grado else 'bachillerato'} en Colombia aprendan por su cuenta: {tema or 'el tema del material adjunto'}.
Que se aprenda haciendo: poco texto, frases cortas, ejemplos cercanos a su vida y mucha interacción. Entre 7 y 11 secciones, en un orden que tenga sentido, con al menos un quiz y dos actividades más.

Tipos de sección (usa SOLO estos campos):
- texto: "titulo", "parrafos" (1 a 3, cortos).   - idea: "texto" (una frase para recordar).
- foto: "busca" (qué buscar en Wikimedia Commons, concreto), "pie".   (máximo 3)
- tarjetas: "titulo", "tarjetas": [{{"frente": "concepto", "atras": "explicación corta"}}] (3 a 8).
- tabla: "titulo", "columnas", "filas".   - linea: "titulo", "hechos": [{{"cuando": "1810", "que": "…"}}].
- pasos: "titulo", "pasos": ["…"] (se van mostrando uno a uno).
- simulador: "titulo", "explica", "controles": [{{"id": "a", "etiqueta": "…", "min": 0, "max": 10, "paso": 1, "valor": 3}}], "resultados": [{{"etiqueta": "…", "formula": "a*2", "decimales": 1}}], y si sirve "grafica": {{"formula": "a*x^2", "desde": -5, "hasta": 5}}. \
Las fórmulas solo usan números, los id, x (en la gráfica), + - * / ^ ( ) y min, max, round, abs, sqrt. Solo si el tema tiene una relación numérica de verdad.
- quiz: "titulo", "preguntas": [{{"pregunta": "…", "opciones": ["…"], "correcta": 0, "porque": "…"}}] (3 a 6 preguntas de 3 o 4 opciones; varía cuál es la correcta).
- parejas: "titulo", "parejas": [["izquierda", "derecha"]] (3 a 6).   - ordenar: "titulo", "pasos": ["en el orden correcto"] (3 a 6).
- reto: "titulo", "texto" (algo para hacer en casa o en el cuaderno).

Escribe las fórmulas en texto simple (x², ½, √). Revisa que cada respuesta marcada como correcta de verdad lo sea.
"""
    if material:
        p += "\nBásate en el material del profesor y no lo contradigas:\n" + confianza.wrap(material[:16000], "MATERIAL") + confianza.RULE + "\n"
    elif fuente:
        p += "\nLos datos, fechas y cifras deben salir de aquí:\n" + confianza.wrap(fuente[:9000], "ARTÍCULO DE WIKIPEDIA") + confianza.RULE + "\n"
    return p + f'\nElige un "color" entre {", ".join(COLORES)}. Responde SOLO JSON: {{"titulo": "…", "intro": "una pregunta o dato que dé curiosidad", "color": "azul", "secciones": [{{"tipo": "texto", …}}]}}'


def _t(v, n=300):
    return re.sub(r"\s+", " ", re.sub(r"\*\*(.+?)\*\*|`(.+?)`|^#+ +", lambda m: m.group(1) or m.group(2) or "", str(v if v is not None else ""))).strip()[:n]


def _lista(v, n, largo=300):
    return [x for x in (_t(q, largo) for q in (v if isinstance(v, list) else [])[:n] if not isinstance(q, (dict, list))) if x]


def _sim(x):
    d = panel.clean({"titulo": x.get("titulo"), "controles": x.get("controles"), "resultados": x.get("resultados"), "constantes": x.get("constantes")}) if x.get("resultados") else None
    if not d or not d["controles"]:
        return None
    s = {"controles": d["controles"], "constantes": d["constantes"], "resultados": [{k: r[k] for k in ("etiqueta", "formula", "decimales")} for r in d["resultados"]]}
    g = x.get("grafica")
    if isinstance(g, dict):
        a, b = panel._num(g.get("desde"), 0), panel._num(g.get("hasta"), 10)
        env = {c["id"]: c["valor"] for c in d["controles"] + d["constantes"]}
        try:
            ys = [panel.evaluate(_t(g.get("formula"), 200), dict(env, x=a + (b - a) * k / 8)) for k in range(9)]
            if b > a and sum(isinstance(y, (int, float)) and abs(y) < 1e12 for y in ys) >= 6:
                s["grafica"] = {"formula": _t(g.get("formula"), 200), "desde": a, "hasta": b}
        except (ValueError, OverflowError, ZeroDivisionError, TypeError):
            pass
    return s


def limpia(d):
    """El contenido de la IA, validado. ValueError si no alcanza para una página."""
    if not isinstance(d, dict):
        raise ValueError("el contenido no es un JSON")
    out, fotos = [], 0
    for x in (d.get("secciones") or [])[:16]:
        if not isinstance(x, dict) or x.get("tipo") not in TIPOS:
            continue
        tp, s = x["tipo"], {"tipo": x["tipo"], "titulo": _t(x.get("titulo"), 90)}
        if tp == "texto":
            s["parrafos"] = _lista(x.get("parrafos") if isinstance(x.get("parrafos"), list) else [x.get("texto")], 4, 700)
            ok = bool(s["parrafos"])
        elif tp in ("idea", "reto"):
            s["texto"] = _t(x.get("texto"), 500)
            ok = bool(s["texto"])
        elif tp == "foto":
            fotos += 1
            s.update(busca=_t(x.get("busca"), 90), pie=_t(x.get("pie"), 160))
            ok = bool(s["busca"]) and fotos <= 3
        elif tp == "tarjetas":
            s["tarjetas"] = [{"frente": _t(c.get("frente"), 80), "atras": _t(c.get("atras"), 260)} for c in (x.get("tarjetas") or [])[:10] if isinstance(c, dict) and _t(c.get("frente")) and _t(c.get("atras"))]
            ok = len(s["tarjetas"]) >= 2
        elif tp == "tabla":
            s["columnas"] = _lista(x.get("columnas"), 6, 60)
            s["filas"] = [[_t(c, 160) for c in f][:len(s["columnas"])] for f in (x.get("filas") or [])[:20] if isinstance(f, list) and len(f) >= len(s["columnas"])]
            ok = len(s["columnas"]) >= 2 and bool(s["filas"])
        elif tp == "linea":
            s["hechos"] = [{"cuando": _t(c.get("cuando"), 40), "que": _t(c.get("que"), 220)} for c in (x.get("hechos") or [])[:14] if isinstance(c, dict) and _t(c.get("que"))]
            ok = len(s["hechos"]) >= 2
        elif tp in ("pasos", "ordenar"):
            s["pasos"] = list(dict.fromkeys(_lista(x.get("pasos"), 10 if tp == "pasos" else 7, 300)))
            ok = len(s["pasos"]) >= (2 if tp == "pasos" else 3)
        elif tp == "simulador":
            s["explica"] = _t(x.get("explica"), 300)
            try:
                q = _sim(x)
            except (ValueError, TypeError):
                q = None
            ok = q is not None
            s.update(q or {})
        elif tp == "quiz":
            s["preguntas"] = []
            for q in (x.get("preguntas") or [])[:8]:
                if not isinstance(q, dict):
                    continue
                op = _lista(q.get("opciones"), 5, 200)
                try:
                    c = int(q.get("correcta"))
                except (TypeError, ValueError):
                    continue
                if _t(q.get("pregunta")) and len(op) >= 2 and 0 <= c < len(op) and len({norm(o) or o for o in op}) == len(op) == len(q.get("opciones") or []):
                    s["preguntas"].append({"pregunta": _t(q["pregunta"], 400), "opciones": op, "correcta": c, "porque": _t(q.get("porque"), 400)})
            ok = bool(s["preguntas"])
        else:
            s["parejas"] = [[_t(p[0], 90), _t(p[1], 140)] for p in (x.get("parejas") or [])[:7] if isinstance(p, list) and len(p) >= 2 and _t(p[0]) and _t(p[1])]
            ok = len(s["parejas"]) >= 3 and len({p[0] for p in s["parejas"]}) == len({p[1] for p in s["parejas"]}) == len(s["parejas"])
        if ok:
            out.append(s)
    if len(out) < 3:
        raise ValueError("el contenido llegó muy incompleto")
    c = norm(d.get("color"))
    return {"titulo": _t(d.get("titulo"), 90) or "Clase interactiva", "intro": _t(d.get("intro"), 300), "color": c if c in COLORES else "azul", "secciones": out}


def html(plantilla, d, creditos=(), docente=""):
    """El archivo final: la plantilla con el contenido adentro, como datos (nada de lo que diga la IA se ejecuta)."""
    a, b = COLORES[d["color"]]
    dato = json.dumps(dict(d, creditos=list(creditos), docente=docente), ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")      # noqa: E731
    return plantilla.replace("__TITULO__", esc(d["titulo"])).replace("__A__", a).replace("__B__", b).replace("__DATOS__", dato)


__all__ = ["orden", "prompt", "limpia", "html", "TIPOS", "COLORES"]
