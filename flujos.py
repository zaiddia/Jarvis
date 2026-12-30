"""12.154 (lógica pura): automatizaciones que se ven: cuándo empieza, qué la limita y qué hace, bloque por bloque.

«Cuando llegue un correo de la coordinadora, guárdalo, resúmelo y avísame al celular» · «cuando se descargue un PDF, muévelo a la carpeta Talleres» ·
«15 minutos antes de cada clase, abre la lista de asistencia». Jarvis la dibuja apagada y tú la activas.
"""
import datetime
import json
import os
import re
import threading
import unicodedata
import uuid

import maneras as MA
import repaso
import rutinas

SI = {"correo": "Llega un correo", "archivo": "Aparece un archivo", "hora": "A una hora", "clase": "Antes de una clase", "evento": "Antes de un evento", "app": "Se abre un programa",
      "wifi": "Me conecto a un Wi-Fi", "cargador": "Conecto o quito el cargador", "encender": "Enciendo Jarvis"}
HAZ = {"avisar": "Avisarme", "guardar": "Guardar", "resumir": "Resumir con la IA", "borrador": "Preparar la respuesta", "pendiente": "Anotar un pendiente", "orden": "Hacer una orden", "esperar": "Esperar"}
CAMPOS_SI = {"correo": ("de", "asunto"), "archivo": ("carpeta", "contiene", "ext"), "hora": ("cuando",), "clase": ("min", "curso"), "evento": ("min", "contiene"), "app": ("nombre",), "wifi": ("red",),
             "cargador": ("como",), "encender": ()}
CAMPOS_HAZ = {"avisar": ("texto", "donde", "filtro"), "guardar": ("carpeta", "como"), "resumir": (), "borrador": ("idea",), "pendiente": ("texto",), "orden": ("texto",), "esperar": ("min",)}
_lock = threading.RLock()
_path = None
data = {"flujos": [], "vistos": {}}


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[¿?¡!«»\"“”]", " ", t)).strip(" .,;")


def configure(path):
    global _path
    _path = path
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        data["flujos"] = [y for y in (valida(x) for x in d.get("flujos") or []) if y]
        data["vistos"] = {str(k): list(v)[-300:] for k, v in (d.get("vistos") or {}).items() if isinstance(v, list)}
    except (OSError, ValueError, AttributeError):
        data.update(flujos=[], vistos={})


def save():
    if not _path:
        return
    with _lock:
        try:
            with open(_path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            os.replace(_path + ".tmp", _path)
        except OSError:
            pass


def _num(v, lo, hi, de):
    try:
        return max(lo, min(hi, int(float(v))))
    except (TypeError, ValueError):
        return de


def valida(x):
    """Lo que viene del archivo, de la pantalla o de la IA, limpio. → el flujo, o None si no sirve."""
    if not isinstance(x, dict) or not isinstance(x.get("si"), dict) or x["si"].get("tipo") not in SI:
        return None
    t = x["si"]["tipo"]
    si = {"tipo": t, **{k: str(x["si"].get(k) or "").strip()[:160] for k in CAMPOS_SI[t]}}
    if "min" in si:
        si["min"] = _num(si["min"], 1, 240, 10)
    if t == "hora":
        w = rutinas.parse_when(si["cuando"])
        if not w or w["kind"] != "hora":
            return None
        si["cuando"] = w["text"]
    if t == "cargador":
        si["como"] = "off" if si["como"] == "off" else "on"
    if t == "archivo":
        si["ext"] = re.sub(r"[^a-z0-9,]", "", si["ext"].lower())[:40]
        si["carpeta"] = si["carpeta"] or "Descargas"
    if t in ("app", "wifi") and not si["nombre" if t == "app" else "red"]:
        return None
    haz = []
    for a in x.get("haz") or []:
        if not isinstance(a, dict) or a.get("tipo") not in HAZ:
            continue
        b = {"tipo": a["tipo"], **{k: str(a.get(k) or "").strip()[:300] for k in CAMPOS_HAZ[a["tipo"]]}}
        if b["tipo"] in ("orden", "pendiente") and not b["texto"]:
            continue
        if b["tipo"] == "avisar" and b["donde"] not in ("pc", "celular", "ambos"):
            b["donde"] = "pc"
        if b["tipo"] == "avisar" and b["filtro"] not in ("", "urgente", "cambia"):      # 12.156
            b["filtro"] = ""
        if b["tipo"] == "guardar":
            b["como"] = "copiar" if b["como"] == "copiar" else "mover"
        if b["tipo"] == "esperar":
            b["min"] = _num(b["min"], 1, 180, 5)
        haz.append(b)
    if not haz:
        return None
    c = x.get("solo") if isinstance(x.get("solo"), dict) else {}
    hm = lambda v: v if re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", str(v or "")) else ""      # noqa: E731
    solo = {"dias": sorted({int(d) for d in c.get("dias") or [] if str(d).isdigit() and 0 <= int(d) <= 6}), "desde": hm(c.get("desde")), "hasta": hm(c.get("hasta"))}
    return {"id": re.sub(r"\W", "", str(x.get("id") or ""))[:12] or uuid.uuid4().hex[:8], "nombre": (str(x.get("nombre") or "").strip() or titulo(si, haz))[:80], "on": bool(x.get("on")),
            "si": si, "solo": solo, "haz": haz[:12], "hist": [h for h in x.get("hist") or [] if isinstance(h, dict)][-15:]}


def pon(x):
    """Guarda (o reemplaza) un flujo. → el guardado, o None"""
    y = valida(x)
    if not y:
        return None
    with _lock:
        for i, z in enumerate(data["flujos"]):
            if z["id"] == y["id"]:
                y["hist"] = z["hist"]
                data["flujos"][i] = y
                break
        else:
            data["flujos"].append(y)
            del data["flujos"][:-60]
        save()
    return y


def quita(fid):
    with _lock:
        x = next((z for z in data["flujos"] if z["id"] == fid), None)
        if x:
            data["flujos"].remove(x)
            data["vistos"].pop(fid, None)
            save()
    return x


def busca(ref):
    n = norm(ref)
    L = data["flujos"]
    exacto = next((x for x in L if x["id"] == ref), None)      # 12.158: un código puede salir solo con números
    if exacto:
        return exacto
    if n.isdigit():
        return L[int(n) - 1] if 0 < int(n) <= len(L) else None
    return next((x for x in L if x["id"] == ref), None) or next((x for x in L if n and n in norm(x["nombre"])), None)


# ---------------------------------------------------------------- decirlo
def dice_si(si):
    t = si["tipo"]
    if t == "correo":
        return "Llega un correo" + (f" de {si['de']}" if si["de"] else "") + (f" que habla de «{si['asunto']}»" if si["asunto"] else "")
    if t == "archivo":
        return f"Aparece un {si['ext'].split(',')[0].upper() if si['ext'] else 'archivo'} en {si['carpeta']}" + (f" con «{si['contiene']}» en el nombre" if si["contiene"] else "")
    if t == "hora":
        w = rutinas.parse_when(si["cuando"]) or {"at": (0, 0), "text": si["cuando"]}
        d = si["cuando"].split(" ", 1)[1] if " " in si["cuando"] else ""
        return f"A las {w['at'][0]:02d}:{w['at'][1]:02d}" + (", " + {"lun-vie": "de lunes a viernes", "sab,dom": "los fines de semana"}.get(d, d) if d else ", todos los días")
    if t == "clase":
        return f"{si['min']} minutos antes de cada clase" + (f" de {si['curso']}" if si["curso"] else "")
    if t == "evento":
        return f"{si['min']} minutos antes de un evento" + (f" que diga «{si['contiene']}»" if si["contiene"] else "")
    return {"app": f"Se abre {si.get('nombre')}", "wifi": f"Me conecto al Wi-Fi {si.get('red')}", "cargador": "Quito el cargador" if si.get("como") == "off" else "Conecto el cargador",
            "encender": "Se enciende Jarvis"}[t]


def dice_haz(a, si=None):
    t = a["tipo"]
    if t == "avisar":
        return {"pc": "Avisarte aquí", "celular": "Avisarte al celular", "ambos": "Avisarte aquí y al celular"}[a["donde"]] + (f": «{a['texto']}»" if a["texto"] else "") + {"urgente": ", solo si es urgente", "cambia": ", solo si cambió"}.get(a.get("filtro"), "")
    if t == "guardar":
        v = "Guardarlo" if not si or si["tipo"] != "archivo" else "Copiarlo" if a["como"] == "copiar" else "Moverlo"
        return f"{v} {'a' if v == 'Moverlo' else 'en'} la carpeta {a['carpeta'] or 'Automatizaciones'}"
    return {"resumir": "Hacer un resumen", "borrador": "Dejar lista la respuesta para que la apruebes", "pendiente": f"Anotar «{a.get('texto')}»", "orden": f"Hacer «{a.get('texto')}»", "esperar": f"Esperar {a.get('min')} min"}[t]


def titulo(si, haz):
    v = {"avisar": "avisar", "guardar": "guardar" if si["tipo"] != "archivo" else "mover", "resumir": "resumir", "borrador": "responder", "pendiente": "anotar", "esperar": "esperar"}
    s = {"correo": "Correo" + (f" de {si.get('de')}" if si.get("de") else f" sobre {si.get('asunto')}" if si.get("asunto") else ""), "archivo": dice_si(si).replace("Aparece un ", "").replace("archivo", "Archivo"),
         "clase": "Antes de clase", "evento": "Antes de un evento"}.get(si["tipo"]) or dice_si(si)
    return (s[:44] + ": " + ", ".join(a["texto"][:26] if a["tipo"] == "orden" else v[a["tipo"]] for a in haz[:4]))[:80]


def describe(x):
    hs = [dice_haz(a, x["si"]) for a in x["haz"]]
    hs = [h[0].lower() + h[1:] for h in hs]
    s = dice_si(x["si"])
    return (s if x["si"]["tipo"] in ("hora", "clase", "evento") else "Si " + s[0].lower() + s[1:]).replace("Si me conecto", "Si te conectas").replace("Si conecto", "Si conectas").replace("Si quito", "Si quitas") + ", voy a " + (", ".join(hs[:-1]) + " y " + hs[-1] if len(hs) > 1 else hs[0])


# ---------------------------------------------------------------- entender la frase
_MIN = r"(\d{1,3}|un|una|cinco|diez|quince|veinte|treinta|media)"
_PIDE = re.compile(r"^(?:jarvis )?(?:(?:crea|creame|haz|hazme|arma|armame|dibuja|prepara|programa|quiero|necesito)(?: con)? (?:una|la) (?:automatizacion|regla|receta)(?: nueva)?(?: (?:que|para que|para|donde|de))?|automatiza(?:me)?(?: que| esto)?)\s*[:,]?\s*(.*)$")
_ABRE = re.compile(r"^(?:jarvis )?(?:abre|abreme|muestra|muestrame|ver|ensename) (?:las |mis )?automatizaciones$")
_CTL = re.compile(r"^(?:jarvis )?(activa|enciende|pausa|apaga|desactiva|borra|elimina|quita|prueba|ejecuta) (?:la )?automatizacion(?: (?:numero |de |del )?(.+))?$")


def _n(v):
    return {"un": 1, "una": 1, "cinco": 5, "diez": 10, "quince": 15, "veinte": 20, "treinta": 30, "media": 30}.get(v) or int(v)


def _disparo(t):
    """El comienzo de la frase (sin tildes) → (si, lo que queda) o (None, t)."""
    corte = r"(?:\s*,\s*|\s+(?=(?:" + "|".join(sorted({re.escape(k) for k in _VERBOS}, key=len, reverse=True)) + r")\b))"
    pre = r"^(?:cuando|cada vez que|siempre que|si|apenas|en cuanto)\s+"
    m = re.match(pre + r"(?:me\s+)?(?:llegue|llega|reciba|recibo|entre|entra|mande|manden|escriba|escriban|envien)\s+(?:un\s+|algun\s+)?(?:correo|email|mail)(?:\s+nuevo)?(?:\s+(?:de|del|desde)\s+(?:la\s+|el\s+|mi\s+)?(.+?))?"
                 r"(?:\s+(?:sobre|que (?:hable|diga|trate) (?:de |sobre )?|con (?:el asunto|la palabra))\s*(.+?))?" + corte + r"(.+)$", t)
    if m:
        return {"tipo": "correo", "de": m.group(1) or "", "asunto": m.group(2) or ""}, m.group(3)
    m = re.match(pre + r"(?:se\s+)?(?:descargue|descarga|descargo|baje|bajo|aparezca|aparece|llegue|guarde|guardo|haya)\s+(?:un\s+|una\s+|algun\s+)?(?:nuevo\s+|nueva\s+)?(archivo|documento|pdf|word|excel|imagen|foto|video|powerpoint|presentacion|zip)s?(?:\s+nuev[oa])?"
                 r"(?:\s+(?:que (?:diga|se llame|contenga)|con)\s+(.+?))?(?:\s+(?:en|a)\s+(?:la\s+carpeta\s+|la\s+|el\s+|mis\s+)?(.+?))?" + corte + r"(.+)$", t)
    if m:
        ext = {"pdf": "pdf", "word": "docx,doc", "excel": "xlsx,xls", "imagen": "jpg,png,jpeg,webp", "foto": "jpg,jpeg,png,heic", "video": "mp4,mkv,mov", "powerpoint": "pptx,ppt", "presentacion": "pptx,ppt", "zip": "zip"}.get(m.group(1), "")
        return {"tipo": "archivo", "ext": ext, "contiene": m.group(2) or "", "carpeta": (m.group(3) or "Descargas").strip().capitalize()}, m.group(4)
    m = re.match(_MIN + r"\s+(?:minutos?|hora)\s+antes\s+de\s+(?:cada\s+|una\s+|la\s+|el\s+|un\s+|mi\s+|mis\s+)?(clases?|eventos?|reunion(?:es)?|citas?)(?:\s+(?:de|del|con|en)\s+(.+?))?" + corte + r"(.+)$", t)
    if m:
        n = _n(m.group(1))
        if m.group(2).startswith("clase"):
            return {"tipo": "clase", "min": n, "curso": m.group(3) or ""}, m.group(4)
        c = " ".join(x for x in ("" if m.group(2).startswith("event") else re.sub(r"(?:es|s)$", "", m.group(2)), m.group(3) or "") if x)
        return {"tipo": "evento", "min": n, "contiene": c}, m.group(4)
    m = re.match(pre + r"(?:yo\s+)?(?:conecte|conecto|enchufe|enchufo|desconecte|desconecto|desenchufe|quite|quito)\s+(?:el\s+)?cargador" + corte + r"(.+)$", t)
    if m:
        return {"tipo": "cargador", "como": "off" if re.search(r"\b(?:des|qui)", t[:40]) else "on"}, m.group(1)
    m = re.match(pre + r"(?:encienda|prenda|enciendo|prendo|abra|abro)\s+(?:el\s+|a\s+)?(?:pc|computador|portatil|equipo|jarvis)" + corte + r"(.+)$", t)
    if m:
        return {"tipo": "encender"}, m.group(1)
    m = re.match(pre + r"(?:me\s+)?(?:conecte|conecto|llegue|entre)\s+(?:a\s+la\s+red|al\s+wi\s?-?fi|a\s+la\s+wifi)\s+(?:del?\s+|de\s+la\s+)?(.+?)" + corte + r"(.+)$", t)
    if m:
        return {"tipo": "wifi", "red": m.group(1)}, m.group(2)
    m = re.match(pre + r"(?:abra|abro|inicie|se\s+abra)\s+(?:el\s+|la\s+)?(.+?)" + corte + r"(.+)$", t)
    if m:
        return {"tipo": "app", "nombre": m.group(1)}, m.group(2)
    m = re.match(r"^((?:(?:cada|todos los|todas las|los|las|de)\s+(?:dias?|lunes|martes|miercoles|jueves|viernes|sabados?|domingos?|mananas|tardes|noches)(?:\s+(?:a|y)\s+\w+)?|entre semana|los fines de semana)?\s*,?\s*a\s+las?\s+\d{1,2}(?:[: ]\d{2})?"
                 r"(?:\s*(?:am|pm|a\.?m\.?|p\.?m\.?|de la manana|de la tarde|de la noche))?(?:\s+(?:de lunes a viernes|entre semana|todos los dias))?)" + corte + r"(.+)$", t)
    if m:
        w = rutinas.parse_when(re.sub(r"\ba las? ", "", m.group(1)))
        if w and w["kind"] == "hora":
            return {"tipo": "hora", "cuando": w["text"]}, m.group(2)
    return None, t


_VERBOS = {f for f, (_i, c) in MA.FORMAS.items() if c == "tu" and len(f) > 2} | {"avisame", "avisar", "guardalo", "guardala", "guardame", "resumelo", "resumemelo", "resumeme", "muevelo", "muevela", "copialo",
           "copiala", "mandame", "mandamelo", "dime", "dimelo", "anotalo", "anota", "contestale", "respondele", "preparame", "prepara", "hazme", "ponlo", "modo", "archivalo", "recuerdame", "alertame", "notificame", "pasalo", "llevalo", "di"}


def _accion(p, si):
    """Un trozo de la frase → la acción."""
    n = norm(p)
    cel = bool(re.search(r"\b(?:celular|telefono|telegram|whatsapp|movil)\b", n))
    if re.match(r"^(?:avisame|avisar|alertame|notificame|dimelo|mandamelo|mandame(?: un)? (?:aviso|mensaje)|dime)\b", n):
        m = re.search(r"(?:que diga|diciendo(?: que)?|con el mensaje|:)\s*(.+)$", p)
        return {"tipo": "avisar", "donde": "ambos" if cel and re.search(r"aqui|computador|pc", n) else "celular" if cel else "pc", "texto": m.group(1) if m else ""}
    m = re.match(r"^(?:(?:guarda|mueve|copia|archiva|pasa|lleva|pon)(?:lo|la|me)?(?:melo)?)\b(?: (?:el|la|ese|esa) (?:correo|archivo|documento|pdf))?(?:.*?\b(?:en|a) (?:la |mi )?(?:carpeta (?:de |llamada )?)?(.+))?$", n)
    if m and (re.match(r"^\w+(?:lo|la)\b", n) or "carpeta" in n or re.search(r"\b(?:el|ese) (?:correo|archivo|documento|pdf)\b", n) or n == "guarda"):
        c = m.group(1) or ""
        i = norm(p).rfind(c) if c else -1
        c = (p[i:].strip(" .") if c and len(norm(p)) == len(p) else c).strip()
        return {"tipo": "guardar", "carpeta": c[:1].upper() + c[1:], "como": "copiar" if n.startswith("copia") else "mover"}
    if re.match(r"^(?:resum\w+|haz(?:me)? (?:un|el) resumen|saca(?:me)? (?:un|el) resumen)\b", n) and len(n.split()) <= 5:
        return {"tipo": "resumir"}
    m = re.match(r"^(?:(?:prepara|redacta|escribe|haz|deja)(?:me|le)?(?: (?:lista|listo))? (?:una |la |un )?(?:respuesta|borrador)|(?:contesta|responde)le)\b(?: (?:que|diciendo(?: que)?|para que) (.+))?", n)
    if m:
        return {"tipo": "borrador", "idea": m.group(1) or ""}
    m = re.match(r"^(?:anota(?:lo|la|me)?|apunta(?:lo|la|me)?)\b(?: (?:en|como) (?:mis |un |los )?pendientes?)?(?: que)?(?: (.+))?$", n)
    if m and si["tipo"] in ("correo", "archivo", "evento", "clase"):
        return {"tipo": "pendiente", "texto": m.group(1) or {"correo": "Revisar el correo de {de}: {asunto}", "archivo": "Revisar {archivo}"}.get(si["tipo"], "{titulo}")}
    m = re.match(rf"^espera {_MIN} minutos?$", n)
    if m:
        return {"tipo": "esperar", "min": _n(m.group(1))}
    return {"tipo": "orden", "texto": p.strip(" .,")}


def _trozos(resto):
    out = []
    for a in re.split(r"\s*[,;]\s*(?:y\s+|luego\s+|despues\s+)?", resto):
        out += repaso.pasos(a) if a.strip() else []
    fin = []
    for a in out:                                                    # «una lista de pan y leche»: lo que no empieza con verbo es del anterior
        b = re.sub(r"^(?:y|luego|despues|tambien)\s+", "", a.strip())
        if fin and norm(b).split() and norm(b).split()[0] not in _VERBOS and not MA.verbo(norm(b).split()[0]):
            fin[-1] += ", " + b
        else:
            fin.append(b)
    seg = []
    for a in fin:                                                    # «guárdalo y avísame»: los verbos con pronombre también cortan
        pal, act = a.split(), []
        for i, w in enumerate(pal):
            if act and norm(w) == "y" and i + 1 < len(pal) and norm(pal[i + 1]) in _VERBOS:
                seg.append(" ".join(act))
                act = []
                continue
            act.append(w)
        if act:
            seg.append(" ".join(act))
    return [s for s in seg if s.strip()]


def entiende(texto):
    """→ (flujo sin guardar, ¿lo pidió como automatización?) · (None, True) si lo pidió pero no lo entendí · (None, False)"""
    crudo = re.sub(r"^\s*jarvis[ ,]+", "", str(texto or "").strip(), flags=re.I)
    n = norm(crudo)
    m = _PIDE.match(n)
    pedido = bool(m)
    if m:
        n = m.group(1).strip(" ,:")
        crudo = crudo[len(crudo) - len(n):] if len(norm(crudo)) == len(crudo.strip(" .,;")) else n
        crudo = " ".join(str(texto).split()[-len(n.split()):]) if n else ""
        if not n:
            return None, True
        if re.match(r"^(?:me |se )?(?:llegue|reciba|avise|guarde|descargue)", n) and not n.startswith("cuando"):
            n = "cuando " + n
    si, resto = _disparo(n)
    if not si:                                                       # «avísame cuando llegue un correo…»: la orden al principio
        k = re.search(r"\b(?:cuando|cada vez que|apenas)\b|\b\d{1,3} minutos antes de\b", n)
        if k and k.start() > 3:
            si, resto = _disparo(n[k.start():].rstrip(" ,") + ", " + n[:k.start()].strip(" ,"))
            for c in ("de", "asunto", "contiene", "curso"):
                if si and si.get(c):
                    si[c] = re.sub(r"\s+y$", "", si[c])
    if not si:
        return None, pedido
    con = " ".join(str(texto).split()[-len(resto.split()):])         # con sus tildes y mayúsculas
    resto = con if norm(con) == norm(resto) else resto
    haz = [_accion(p, si) for p in _trozos(resto)]
    x = valida({"si": si, "haz": haz})
    return x, pedido


def me_toca(x, pedido):
    """¿Va por aquí, o lo atienden los avisos y disparadores de siempre (una sola cosa sencilla)?"""
    if not x:
        return False
    if x["si"]["tipo"] == "hora":                                    # «cada lunes a las 7 investiga…» ya son tareas y proyectos programados
        return pedido
    return pedido or len(x["haz"]) > 1 or bool(x["si"].get("asunto")) or x["si"]["tipo"] in ("archivo", "clase", "evento") or x["haz"][0]["tipo"] in ("guardar", "resumir", "borrador", "pendiente") and x["si"]["tipo"] == "correo"


def prompt(texto):
    return ("Convierte lo que pide la persona en una automatización de un asistente de computador. Responde SOLO JSON con esta forma:\n"
            '{"nombre": "…", "si": {"tipo": "…", …}, "solo": {"dias": [0-6, lunes=0], "desde": "HH:MM", "hasta": "HH:MM"}, "haz": [{"tipo": "…", …}]}\n'
            "Tipos de «si»: " + "; ".join(f"{k} ({SI[k]}; campos: {', '.join(CAMPOS_SI[k]) or 'ninguno'})" for k in SI) + ". En «hora», «cuando» es como «07:30 lun-vie» o «18:00 lun,mie». «min» es un número.\n"
            "Tipos de «haz»: " + "; ".join(f"{k} ({HAZ[k]}; campos: {', '.join(CAMPOS_HAZ[k]) or 'ninguno'})" for k in HAZ) + ". En «avisar», «donde» es pc, celular o ambos, y «filtro» va vacío, o urgente (solo si es urgente) o cambia (solo si dice algo nuevo). En «orden» va una orden corta y directa para el asistente («abre Word», «pon música suave»).\n"
            "Si no hay un momento claro para empezar, o pide algo que estos tipos no cubren, responde {\"no\": \"qué falta, en una frase\"}. No inventes nombres, horas ni carpetas.\n"
            f"Pide: «{texto[:600]}»")


# ---------------------------------------------------------------- cuándo toca
def permitido(x, ahora):
    s = x["solo"]
    if s["dias"] and ahora.weekday() not in s["dias"]:
        return False
    h = ahora.strftime("%H:%M")
    if s["desde"] and s["hasta"] and s["desde"] > s["hasta"]:
        return h >= s["desde"] or h <= s["hasta"]
    return not (s["desde"] and h < s["desde"] or s["hasta"] and h > s["hasta"])


def visto(fid, k):
    """¿Ya se había visto esto en esta automatización? Lo anota."""
    with _lock:
        v = data["vistos"].setdefault(fid, [])
        if k in v:
            return True
        v.append(k)
        del v[:-300]
    return False


def casa_correo(si, m):
    de, a = norm(si["de"]), norm(si["asunto"])
    quien, que = norm(f"{m.get('de_nombre', '')} {m.get('de', '')}"), norm(f"{m.get('asunto', '')} {str(m.get('texto', ''))[:2000]}")
    return (not de or all(w in quien for w in de.split() if w not in ("de", "la", "el", "del"))) and (not a or a in que)


def casa_archivo(si, nombre):
    b, e = os.path.splitext(nombre)
    e = e.lower().lstrip(".")
    if e in ("crdownload", "part", "tmp", "partial", "download") or nombre.startswith(("~$", ".")):
        return False
    return (not si["ext"] or e in si["ext"].split(",")) and (not si["contiene"] or all(w in norm(nombre) for w in norm(si["contiene"]).split()))


def toca_hora(si, ahora):
    w = rutinas.parse_when(si["cuando"])
    if not w or w["kind"] != "hora" or not w["days"][ahora.weekday()]:
        return False
    d = ahora - ahora.replace(hour=w["at"][0], minute=w["at"][1], second=0, microsecond=0)
    return datetime.timedelta(0) <= d < datetime.timedelta(minutes=10)


def rellena(texto, ctx):
    return re.sub(r"\{(\w+)\}", lambda m: str(ctx.get(m.group(1), "")), str(texto or "")).strip()


def ejemplo(si):
    """Datos de mentira para probarla sin esperar a que pase."""
    return {"correo": {"de": si.get("de") or "coordinación", "asunto": si.get("asunto") or "Reunión de área", "texto": "Mañana a las 10 hay reunión de área. Por favor, traer el plan de aula.", "titulo": "correo de prueba"},
            "archivo": {"archivo": "Taller de prueba." + ((si.get("ext") or "pdf").split(",")[0]), "titulo": "archivo de prueba"}}.get(si["tipo"], {"titulo": dice_si(si)})


def nota(x, ok, texto, ahora=None):
    with _lock:
        x["hist"] = (x["hist"] + [{"t": (ahora or datetime.datetime.now()).isoformat(timespec="minutes"), "ok": bool(ok), "txt": str(texto)[:240]}])[-15:]
        save()


def pide(t):
    if _ABRE.match(t):
        return ("abre",)
    m = _CTL.match(t)
    if m:
        return ({"activa": "on", "enciende": "on", "pausa": "off", "apaga": "off", "desactiva": "off", "borra": "quita", "elimina": "quita", "quita": "quita", "prueba": "prueba", "ejecuta": "prueba"}[m.group(1)], (m.group(2) or "").strip())
    return None
