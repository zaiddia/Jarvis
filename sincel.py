"""12.126: juntar lo del celular y lo del PC sin perder nada. Lógica pura.

Cada dato es una clave con su valor («la nota de Juan en el quiz de 7A» → 4.5). Se comparan tres fotos: la última vez que
quedaron iguales (base), lo que hay ahora en el PC y lo que hay ahora en el celular. Lo que solo cambió en un lado pasa al
otro. Si cambió en los dos, vale el PC y se cuenta. Sin base (la primera vez, o tras recuperar una copia) no se borra nada.
"""
import copy
import datetime
import re
import unicodedata

DIAS_ASISTENCIA = 120


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def clave_curso(n):
    return norm(n).replace("grado", "").replace("curso", "").replace(" ", "")


def aplanar(d, desde=""):
    """d (forma del celular): {"cursos": {nombre: {"est", "asis", "notas"}}, "notas": [pendientes], "horario": […]} → {clave: valor}."""
    out = {}
    for c, x in (d.get("cursos") or {}).items():
        ck = clave_curso(c)
        if not ck:
            continue
        out[f"c|{ck}"] = str(c)
        est = {}
        for i, e in enumerate(x.get("est") or []):
            est[norm(e)] = str(e)
        for ek, e in est.items():
            out[f"e|{ck}|{ek}"] = e
        for dia, aus in (x.get("asis") or {}).items():
            if re.fullmatch(r"\d{4}-\d\d-\d\d", str(dia)) and dia >= desde:
                out.update({f"f|{ck}|{dia}|{norm(e)}": 1 for e in aus if norm(e) in est})
        for act, ns in (x.get("notas") or {}).items():
            ak = norm(act)
            if not ak:
                continue
            for e, v in ns.items():
                if norm(e) in est and isinstance(v, (int, float)) and 0 <= v <= 5:
                    out[f"n|{ck}|{ak}|{norm(e)}"] = [round(float(v), 1), str(act)]
    for n in d.get("notas") or []:
        if n.get("id") and n.get("texto"):
            out[f"p|{n['id']}"] = [str(n["texto"])[:500], n.get("fecha") or "", n.get("hora") or "", bool(n.get("hecho"))]
    for h in d.get("horario") or []:
        try:
            out[f"h|{int(h['dia']) % 7}|{h['ini']}"] = [str(h["fin"]), str(h["curso"]), str(h.get("materia") or "")]
        except (KeyError, TypeError, ValueError):
            continue
    return out


def _igual(k, a, b):
    if k[0] == "n" and a is not None and b is not None:
        return a[0] == b[0]
    if k[0] in "ce" and a is not None and b is not None:
        return True                                     # solo cambia una tilde o una mayúscula: no es un cambio
    return a == b


def juntar(base, pc, cel):
    """→ (junto, conflictos [(clave, pc, celular)], borrados {"pc": n, "cel": n})."""
    junto, choques, borra = {}, [], {"pc": 0, "cel": 0}
    for k in dict.fromkeys(list(pc) + list(cel)):
        p, c, b = pc.get(k), cel.get(k), (base or {}).get(k)
        if _igual(k, p, c):
            v = p
        elif b is None:                                 # nuevo en uno, o distinto en los dos
            v = c if p is None else p
            if p is not None and c is not None:
                choques.append((k, p, c))
        elif _igual(k, c, b):
            v = p
        elif _igual(k, p, b):
            v = c
        else:
            v = p if p is not None else c               # cambió en los dos: gana el PC; un cambio le gana a un borrado
            if p is not None and c is not None:
                choques.append((k, p, c))
        if v is None:
            if p is not None:
                borra["pc"] += 1
            if c is not None:
                borra["cel"] += 1
            continue
        junto[k] = v
    for k in [k for k in junto if k[0] in "fn" and f"e|{k.split('|')[1]}|{k.split('|')[-1]}" not in junto] + \
             [k for k in junto if k[0] == "e" and f"c|{k.split('|')[1]}" not in junto]:
        junto.pop(k)                                    # notas o fallas de alguien que ya no está en la lista
    return junto, choques, borra


def emparejar(pc, cel, base):
    """El mismo pendiente anotado en los dos por separado: queda uno, con el código del PC. → (cel, {id viejo: id nuevo})."""
    mios = {(norm(v[0]), v[1]): k for k, v in pc.items() if k[0] == "p" and not v[3]}
    cambio = {}
    for k, v in cel.items():
        if k[0] == "p" and k not in pc and k not in (base or {}) and not v[3]:
            o = mios.get((norm(v[0]), v[1]))
            if o and o not in cel and o not in cambio.values():
                cambio[k] = o
    return {cambio.get(k, k): v for k, v in cel.items()}, {a[2:]: b[2:] for a, b in cambio.items()}


def armar(plano, orden=None):
    """{clave: valor} → la forma del celular. orden: {curso: [nombres normalizados en el orden de la lista del PC]}."""
    d = {"cursos": {}, "notas": [], "horario": []}
    nom, est = {}, {}
    for k, v in plano.items():
        if k[0] == "c":
            nom[k[2:]] = v
            d["cursos"][v] = {"est": [], "asis": {}, "notas": {}}
    for k, v in plano.items():
        if k[0] == "e":
            _, ck, ek = k.split("|")
            if ck in nom:
                est[(ck, ek)] = v
    for ck, name in nom.items():
        pos = {e: i for i, e in enumerate((orden or {}).get(ck) or [])}
        d["cursos"][name]["est"] = [v for (c, e), v in sorted(((x, v) for x, v in est.items() if x[0] == ck), key=lambda t: (pos.get(t[0][1], 999), ""))]
    for k, v in sorted(plano.items(), key=lambda t: t[0] if t[0][0] == "f" else ""):
        p = k.split("|")
        if k[0] in "fn" and (p[1], p[3]) in est:
            c = d["cursos"][nom[p[1]]]
            if k[0] == "f":
                c["asis"].setdefault(p[2], []).append(est[(p[1], p[3])])
            else:
                act = next((a for a in c["notas"] if norm(a) == p[2]), v[1])
                c["notas"].setdefault(act, {})[est[(p[1], p[3])]] = v[0]
        elif k[0] == "p":
            d["notas"].append({"id": k[2:], "texto": v[0], "fecha": v[1], "hora": v[2], "hecho": v[3]})
        elif k[0] == "h":
            d["horario"].append({"dia": int(p[1]), "ini": p[2], "fin": v[0], "curso": v[1], "materia": v[2]})
    d["horario"].sort(key=lambda h: (h["dia"], h["ini"]))
    return d


def demasiados(borra, pc, cel):
    """Un borrado grande suele ser un accidente (un archivo dañado, una copia vieja): se pregunta antes. → "pc" | "cel" | ""."""
    for lado, total in (("pc", len(pc)), ("cel", len(cel))):
        if borra[lado] > max(8, total * 0.25):
            return lado
    return ""


def contar(junto):
    n = {k: sum(1 for x in junto if x[0] == k) for k in "cenf"}
    n["p"] = sum(1 for k, v in junto.items() if k[0] == "p" and not v[3])
    return {"cursos": n["c"], "estudiantes": n["e"], "notas": n["n"], "fallas": n["f"], "pendientes": n["p"]}


def desde(hoy=None):
    return ((hoy or datetime.date.today()) - datetime.timedelta(days=DIAS_ASISTENCIA)).isoformat()


def describir(k, p, c, plano):
    """Un choque, en palabras."""
    x = k.split("|")
    if k[0] == "n":
        return f"{plano.get(f'e|{x[1]}|{x[3]}', x[3])}, {p[1]}: quedó {p[0]} (el celular tenía {c[0]})"
    if k[0] == "p":
        return f"«{p[0][:60]}»: quedó como está en el PC"
    return f"Clase de las {x[2]}: quedó {p[1]}" if k[0] == "h" else ""


copiar = copy.deepcopy
