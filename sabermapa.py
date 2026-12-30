"""12.156 (lógica pura): el mapa de lo que Jarvis sabe: cada dato, de dónde salió y con qué se relaciona."""
import re
from collections import defaultdict

import biblioref

GRUPOS = {"ti": "Sobre ti", "reglas": "Cómo te gusta", "ensenado": "Lo que me enseñaste", "personas": "Personas", "cursos": "Tus cursos", "temas": "Temas que sigo", "biblioteca": "Tu biblioteca",
          "metas": "Metas y hábitos"}
MAX_NODOS = 260
MAX_LAZOS = 3


def nodo(gid, g, t, txt="", de="", fecha="", puede=(), padre=""):
    return {"id": gid, "g": g, "t": re.sub(r"\s+", " ", str(t)).strip()[:70], "txt": re.sub(r"\s+", " ", str(txt or t)).strip()[:500], "de": str(de)[:60], "f": str(fecha or "")[:10], "puede": list(puede), "padre": padre}


def _palabras(n):
    return set(biblioref.terms(f"{n['t']} {n['txt']}"))


def arma(nodos):
    """→ {"nodos", "lazos": [[a, b, "de" | "igual", palabra]]}. Une cada dato con su dueño y con los que hablan de lo mismo."""
    nodos = nodos[:MAX_NODOS]
    ids = {n["id"] for n in nodos}
    lazos = [[n["padre"], n["id"], "de", ""] for n in nodos if n["padre"] in ids]
    por = defaultdict(list)
    for n in nodos:
        for w in _palabras(n):
            por[w].append(n)
    ya, cuenta = {tuple(sorted(x[:2])) for x in lazos}, defaultdict(int)
    for w, L in sorted(por.items(), key=lambda kv: (len(kv[1]), kv[0])):          # las palabras más raras dicen más
        if not 2 <= len(L) <= 5 or w.isdigit():
            continue
        for i, a in enumerate(L):
            for b in L[i + 1:]:
                k = tuple(sorted((a["id"], b["id"])))
                if a["g"] == b["g"] or k in ya or a["padre"] == b["id"] or b["padre"] == a["id"] or cuenta[a["id"]] >= MAX_LAZOS or cuenta[b["id"]] >= MAX_LAZOS:
                    continue
                ya.add(k)
                cuenta[a["id"]] += 1
                cuenta[b["id"]] += 1
                lazos.append([a["id"], b["id"], "igual", w])
    return {"nodos": nodos, "lazos": lazos, "grupos": {g: {"nombre": GRUPOS[g], "n": sum(1 for n in nodos if n["g"] == g)} for g in GRUPOS if any(n["g"] == g for n in nodos)}}


_ABRE = re.compile(r"^(?:jarvis )?(?:(?:abre|muestra|muestrame|ver|ensename|dibuja)(?:me)? (?:el |un |tu )?mapa (?:de|con) (?:todo )?(?:lo que (?:sabes|recuerdas|has aprendido)(?: de mi)?|tu memoria|tu conocimiento)|"
                   r"(?:abre|muestra|muestrame|ver|ensename)(?:me)? (?:todo )?lo que (?:sabes|recuerdas|has aprendido) (?:de mi )?en (?:un )?mapa|(?:abre|muestra|muestrame) tu memoria)$")


def pide(n):
    return bool(_ABRE.match(n))


__all__ = ["GRUPOS", "nodo", "arma", "pide"]
