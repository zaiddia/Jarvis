"""12.156 (lógica pura): convocatorias para docentes en Colombia: concursos, becas, cursos y eventos. Qué se busca, qué fecha es de verdad y cuál te sirve.

La fecha de cierre solo se da por buena si está escrita en la página; si no, queda «por confirmar». Jarvis no inscribe ni paga nada.
"""
import datetime
import json
import os
import re
import threading
import unicodedata
import urllib.parse
import uuid

import confianza

OFICIAL = ("gov.co", "edu.co", "icetex.gov.co", "cnsc.gov.co", "oei.int", "unesco.org", "becas-santander.com", "fulbright.edu.co", "colfuturo.org", "britishcouncil.co")
MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
MESES["setiembre"] = 9
TIPOS = {"concurso": "Concurso", "beca": "Beca", "curso": "Curso", "evento": "Evento", "otra": "Convocatoria"}
data = {"perfil": "", "vigila": False, "ult": "", "items": [], "fuera": []}
_lock = threading.RLock()
_path = None


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[¿?¡!«»\"“”.,;:]", " ", t)).strip()


def configure(path):
    global _path
    _path = path
    data.update(perfil="", vigila=False, ult="", items=[], fuera=[])
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for k in data:
            if isinstance(d.get(k), type(data[k])):
                data[k] = d[k]
    except (OSError, ValueError, AttributeError):
        pass


def save():
    if not _path:
        return
    try:
        with _lock, open(_path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(_path + ".tmp", _path)
    except OSError:
        pass


# ---------------------------------------------------------------- lo que se dice
_J = r"^(?:jarvis )?(?:por favor )?"
_COSA = r"(?:convocatorias?|becas?|concursos?(?: docentes?)?|cursos gratis|cursos gratuitos|cursos)"
_BUSCA = re.compile(_J + rf"(?:busca|buscame|muestrame|dime|encuentra|revisa|mira|consulta|hay|que|cuales)(?: hay)?(?: nuevas?| nuevos?)?(?: de| las| los| unas| unos)? ?({_COSA})"
                    r"(?: hay| tengo| salieron| estan abiertas| estan abiertos| abiertas| abiertos| nuevas| nuevos)*(?: (para (?:mi|docentes?|profesores|profes|maestros|educadores)\b.*|que me sirvan|docentes?\b.*|de (?:maestria|doctorado|especializacion|posgrado|ingles|formacion docente)\b.*))?$")
_VIGILA = re.compile(_J + rf"(?:vigila|sigue|estate pendiente de|avisame (?:de|cuando (?:salgan|haya|abran))) (?:las |los |nuevas |nuevos )*{_COSA}(?: (?:para (?:mi|docentes?|profesores)|que me sirvan|docentes))$")
_DEJA = re.compile(_J + rf"(?:deja de vigilar|no vigiles mas|ya no vigiles|deja de avisarme de) (?:las |los )?{_COSA}(?: para (?:mi|docentes))?$")
_PERFIL = re.compile(_J + r"(?:para (?:las )?convocatorias|mi perfil (?:para|de) (?:las )?convocatorias)(?: ten en cuenta que| es| recuerda que)? (.{8,400})$")
_VER = re.compile(_J + r"(?:abre|muestra|muestrame)(?: la)? (?:convocatoria|beca) (?:numero )?(\d{1,2})$")
_PAPEL = re.compile(_J + r"(?:prepara|preparame|arma|armame|alista|alistame|haz|hazme)(?: la lista de)?(?: los)? (?:papeles|documentos|requisitos) (?:de|para) (?:la |el )?(?:convocatoria |beca |concurso )?(?:numero )?(\d{1,2})$")
_NO = re.compile(_J + r"(?:no me sirve|descarta|quita) la (?:convocatoria|beca) (?:numero )?(\d{1,2})$")
_LISTA = re.compile(_J + r"(?:mis convocatorias|que convocatorias (?:guardaste|encontraste|tienes)|repite(?:me)? las convocatorias)$")


def pide(texto):
    n = norm(texto)
    for k, rx in (("deja", _DEJA), ("vigila", _VIGILA), ("lista", _LISTA)):
        if rx.match(n):
            return k, ""
    for k, rx in (("ver", _VER), ("papeles", _PAPEL), ("no", _NO)):
        m = rx.match(n)
        if m:
            return k, int(m.group(1))
    m = _PERFIL.match(n)
    if m:
        ws = str(texto).split()
        return "perfil", " ".join(ws[-len(m.group(1).split()):]).strip(" .")
    m = _BUSCA.match(n)
    if m and (m.group(2) or m.group(1).startswith(("convocatoria", "concurso docente", "concursos docente"))):
        c = m.group(1)
        return "busca", (c if not c.startswith("convoc") else "") + (" " + m.group(2) if m.group(2) and not m.group(2).startswith(("para mi", "que me")) else "")
    return None


# ---------------------------------------------------------------- buscar
def consultas(perfil="", pedido="", hoy=None):
    a = (hoy or datetime.date.today()).year
    if pedido.strip():
        p = pedido.strip() + ("" if "docent" in pedido or "profes" in pedido else " para docentes")
        return [f"{p} Colombia {a} convocatoria abierta", f"{p} Colombia {a} requisitos fecha de cierre inscripciones", f"{p} gov.co {a}"]
    return [f"concurso docente CNSC convocatoria {a} inscripciones", f"becas maestría docentes Colombia {a} Icetex Ministerio de Educación convocatoria",
            f"cursos gratuitos para docentes Colombia {a} inscripciones abiertas Ministerio de Educación", f"convocatoria docentes Colombia {a} requisitos fecha de cierre"]


def es_oficial(url):
    h = (urllib.parse.urlsplit(str(url or "")).hostname or "").lower()
    return any(h == d or h.endswith("." + d) for d in OFICIAL)


def ordena(res):
    vistos, out = set(), []
    for r in res:
        u = str(r.get("url") or "").split("#")[0]
        if u.startswith("http") and u not in vistos:
            vistos.add(u)
            out.append(dict(r, url=u))
    return sorted(out, key=lambda r: not es_oficial(r["url"]))


def fechas(texto):
    """Todas las fechas escritas en la página."""
    n, out = norm(texto).replace(" del ", " de "), set()

    def pon(y, m, d):
        try:
            out.add(datetime.date(int(y), int(m), int(d)))
        except ValueError:
            pass
    for m in re.finditer(r"\b(\d{1,2})(?:o)? de (" + "|".join(MESES) + r")(?: de)? (20\d\d)\b", n):
        pon(m.group(3), MESES[m.group(2)], m.group(1))
    for m in re.finditer(r"\b(20\d\d)[-/](\d{1,2})[-/](\d{1,2})\b", str(texto)):
        pon(*m.groups())
    for m in re.finditer(r"\b(\d{1,2})[-/](\d{1,2})[-/](20\d\d)\b", str(texto)):
        pon(m.group(3), m.group(2), m.group(1))
    return out


def prompt(perfil, paginas, hoy=None):
    hoy = hoy or datetime.date.today()
    cuerpo = "\n\n".join(f"PÁGINA {i} ({p['url'][:160]}):\n" + confianza.wrap(p["texto"][:3500], f"PÁGINA {i}") for i, p in enumerate(paginas, 1))
    return (f"Hoy es {hoy.isoformat()}. Saca de estas páginas las convocatorias ABIERTAS o próximas para docentes en Colombia (concursos, becas, cursos, eventos). "
            f"Perfil del docente: {perfil or 'docente de colegio en Colombia'}.\n{cuerpo}\n" + confianza.RULE +
            '\nResponde SOLO JSON: {"convocatorias": [{"pagina": número, "titulo": str, "entidad": str, "tipo": "concurso"|"beca"|"curso"|"evento"|"otra", '
            '"cierra": "AAAA-MM-DD solo si la página dice esa fecha de cierre, si no vacío", "encaje": "alto"|"medio"|"bajo", "por_que": "por qué le sirve o no a este docente, una frase", '
            '"requisitos": [str], "papeles": [str]}]}. No inventes fechas, requisitos ni valores. Una noticia vieja o una convocatoria ya cerrada no va. Máximo 8.')


def limpia(d, paginas, hoy=None):
    """Lo que devolvió la IA, comprobado contra las páginas."""
    hoy, out = hoy or datetime.date.today(), []
    for x in (d or {}).get("convocatorias") or [] if isinstance(d, dict) else []:
        try:
            p = paginas[int(x.get("pagina")) - 1]
            if int(x.get("pagina")) < 1:
                continue
        except (TypeError, ValueError, IndexError, AttributeError):
            continue
        t = str(x.get("titulo") or "").strip()[:160]
        if not t:
            continue
        try:
            c = datetime.date.fromisoformat(str(x.get("cierra") or ""))
        except ValueError:
            c = None
        if c and c not in fechas(p["texto"]):
            c = None                                    # esa fecha no está en la página: no se da por cierta
        if c and c < hoy:
            continue
        lst = lambda k: [str(s).strip()[:200] for s in (x.get(k) or []) if str(s).strip()][:12] if isinstance(x.get(k), list) else []      # noqa: E731
        out.append({"id": uuid.uuid4().hex[:8], "titulo": t, "entidad": str(x.get("entidad") or "").strip()[:80], "tipo": x.get("tipo") if x.get("tipo") in TIPOS else "otra",
                    "cierra": c.isoformat() if c else "", "encaje": x.get("encaje") if x.get("encaje") in ("alto", "medio", "bajo") else "medio", "por_que": str(x.get("por_que") or "").strip()[:240],
                    "requisitos": lst("requisitos"), "papeles": lst("papeles"), "url": p["url"], "oficial": es_oficial(p["url"])})
    out = [x for x in out if huella(x) not in data["fuera"]]
    ya, uni = set(), []
    for x in out:
        if huella(x) not in ya:
            ya.add(huella(x))
            uni.append(x)
    return sorted(uni, key=lambda x: ({"alto": 0, "medio": 1, "bajo": 2}[x["encaje"]], x["cierra"] or "9999", not x["oficial"]))


def huella(x):
    return " ".join(sorted({w for w in norm(x["titulo"]).split() if len(w) > 3}))[:120]


def guarda(items):
    """→ las que no se conocían."""
    with _lock:
        viejas = {huella(x) for x in data["items"]}
        nuevas = [x for x in items if huella(x) not in viejas]
        data["items"] = items[:12]
        save()
    return nuevas


def descarta(n):
    with _lock:
        if not 1 <= n <= len(data["items"]):
            return None
        x = data["items"].pop(n - 1)
        data["fuera"] = (data["fuera"] + [huella(x)])[-100:]
        save()
    return x


def fecha_dicha(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} de {[m for m, i in MESES.items() if i == d.month][0]}" + (f" de {d.year}" if d.year != datetime.date.today().year else "")


def linea(x):
    return (f"{x['titulo']}" + (f", de {x['entidad']}" if x["entidad"] else "") + (f"; cierra el {fecha_dicha(x['cierra'])}" if x["cierra"] else "; la fecha de cierre está por confirmar"))


def hablado(items):
    b = [x for x in items if x["encaje"] != "bajo"] or items
    s = f"Encontré {len(items)} convocatoria{'s' if len(items) != 1 else ''}. " + " ".join(f"{i}: {linea(x)}. {x['por_que']}" for i, x in enumerate(b[:3], 1))
    return s.strip() + " Confirma siempre en la página oficial. Puedes decir «prepara los papeles de la convocatoria 1»."


def escrito(items):
    return "\n".join(f"{i}. [{x['titulo']}]({x['url']}) · {TIPOS[x['tipo']]}" + (f" · {x['entidad']}" if x["entidad"] else "") +
                     (f" · cierra el {fecha_dicha(x['cierra'])}" if x["cierra"] else " · cierre por confirmar") + f" · te sirve: {x['encaje']}" + ("" if x["oficial"] else " · página no oficial")
                     for i, x in enumerate(items, 1))


def plan(x, hoy=None):
    """[(qué, para cuándo)] hacia atrás desde el cierre."""
    hoy = hoy or datetime.date.today()
    c = datetime.date.fromisoformat(x["cierra"]) if x["cierra"] else None

    def f(d):
        return max(hoy, c - datetime.timedelta(days=d)).isoformat() if c else ""
    ps = x["papeles"] or ["Documento de identidad", "Hoja de vida actualizada", "Títulos y actas de grado", "Certificados laborales"]
    return [("Leer los términos completos en la página oficial", f(15))] + [(p, f(7)) for p in ps] + [("Revisar que todo esté completo", f(3)), ("Inscribirme en la página oficial", f(2))]


def toca(hoy):
    try:
        return data["vigila"] and (not data["ult"] or (hoy - datetime.date.fromisoformat(data["ult"])).days >= 3)
    except ValueError:
        return True


__all__ = ["data", "configure", "save", "pide", "consultas", "es_oficial", "ordena", "fechas", "prompt", "limpia", "guarda", "descarta", "linea", "hablado", "escrito", "plan", "toca", "TIPOS",
           "fecha_dicha", "huella", "norm"]
