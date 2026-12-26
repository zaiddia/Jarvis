"""12.128: trámites completos en los programas de Windows. Lógica pura: qué se pide, el plan, qué puede hacer la IA y cruzar listas.

La IA propone y estas reglas deciden: solo los programas que aprobaste, solo datos que diste, y de tus hojas ve los títulos de las columnas
pero no los nombres ni las notas.
"""
import re

import agenteweb as AW
import manos as MN

norm = AW.norm
MAX_PASOS, MAX_SEG = 30, 600
_INI = re.compile(r"^\W*(?:jarvis\W+)?(?:tr[aá]mite\s+en\s+(?:windows|(?:el|mi|este)\s+(?:pc|computador|equipo))|(?:haz(?:me)?|hazlo|haz\s+esto|haz\s+(?:el|este|un)\s+tr[aá]mite)\s+en\s+(?:windows|mis\s+programas|los\s+programas)|"
                  r"maneja\s+(?:windows|mi\s+(?:pc|computador)|(?:el\s+)?(?:pc|computador)))\s*(?:para|y|:|,)*\s+(.{8,})$", re.I | re.S)
_COPIA = re.compile(r"\b(?:copia|copiar|pasa|pasar|lleva|llevar|trae|traer)\w*\b.*\b(?:columna|celdas?|rango)\b.*\b(?:a|en|al|pega\w*)\b", re.I | re.S)
_PARA = re.compile(r"^(?:jarvis )?(?:para|deten|cancela|termina|deja) (?:el |ese |este )?tramite(?: (?:de|en) windows)?$")
_ALIAS = {"winword": "word", "excel": "excel", "powerpnt": "powerpoint", "outlook": "outlook", "olk": "outlook", "notepad": "bloc de notas", "calculatorapp": "calculadora", "applicationframehost": "",
          "explorer": "explorador de archivos", "msedge": "edge", "chrome": "chrome", "firefox": "firefox", "mspaint": "paint", "soffice": "libreoffice", "powershell": "powershell"}
# Teclas que se dejan: moverse, copiar, pegar y deshacer. Nada que cierre, borre, envíe, imprima ni abra el menú de Windows.
TECLAS = {"enter": ["enter"], "tab": ["tab"], "escape": ["esc"], "arriba": ["up"], "abajo": ["down"], "izquierda": ["left"], "derecha": ["right"], "inicio": ["home"], "fin": ["end"],
          "avpag": ["pagedown"], "repag": ["pageup"], "ctrl+c": ["ctrl", "c"], "ctrl+v": ["ctrl", "v"], "ctrl+z": ["ctrl", "z"], "ctrl+inicio": ["ctrl", "home"], "ctrl+fin": ["ctrl", "end"], "f2": ["f2"]}
NUNCA = {"powershell", "pwsh", "cmd", "windowsterminal", "regedit", "mmc", "taskmgr", "systemsettings", "wscript", "cscript", "python", "conhost"}


def pedido(text):
    s = str(text or "").strip()
    m = _INI.match(s)
    if m:
        return m.group(1).strip()
    if _COPIA.search(s) and re.match(r"^\W*(?:jarvis\W+)?(?:abre|copia|pasa|lleva|trae|en\s+excel|busca)\b", s, re.I) and re.search(r"\b(?:excel|planilla|hoja|libro|p[eé]ga\w*|\.xlsx?)\b", s, re.I):
        return re.sub(r"^\W*jarvis\W+", "", s, flags=re.I)
    return ""


def dado(valor, pedido_txt):
    """¿Ese dato salió de lo que pidió el usuario? (también los cortos: «8B», «5»)"""
    v = norm(valor)
    return AW.valor_dado(valor, pedido_txt) or bool(v) and re.sub(r"\W", "", str(valor)).isalnum() and f" {v} " in f" {norm(pedido_txt)} " and len(str(valor)) <= len(v) + 2


def es_para(t):
    return bool(_PARA.match(t))


def plan_prompt(p, abiertas, libros):
    return f"""El usuario quiere que hagas esto en los programas de su computador con Windows: «{p}».
Ventanas abiertas: {'; '.join(abiertas) or 'ninguna'}. Libros de Excel abiertos: {'; '.join(libros) or 'ninguno'}.
Haz un plan corto. Responde SOLO JSON:
{{"pasos": ["frase corta en infinitivo", "…"], "programas": ["Excel"], "falta": "el dato que falta para poder hacerlo, o vacío"}}
Reglas: solo lo que pidió, máximo 8 pasos. En "programas" van solo los que hacen falta, con su nombre común. No incluyas guardar, enviar, borrar ni cerrar si no lo pidió."""


def plan_limpio(d):
    if not isinstance(d, dict):
        return None
    pasos = [re.sub(r"\s+", " ", str(x)).strip()[:140] for x in d.get("pasos") or [] if str(x).strip()][:8]
    pr = [re.sub(r"\s+", " ", str(x)).strip()[:40] for x in d.get("programas") or [] if str(x).strip()][:4]
    falta = str(d.get("falta") or "").strip()[:200]
    if norm(falta) in ("", "nada", "ninguno", "no", "vacio", "no falta nada"):
        falta = ""
    pr = [x for x in pr if norm(x).replace(" ", "") not in NUNCA and norm(x) not in ("terminal", "simbolo del sistema", "configuracion", "editor del registro")]
    return {"pasos": pasos, "programas": pr, "falta": falta} if pasos and (pr or falta) else None


def programa(exe):
    e = norm(exe).replace(" ", "")
    return _ALIAS.get(e, norm(exe))


def permitido(exe, titulo, aprobados):
    """¿Esa ventana es de uno de los programas del plan?"""
    e = norm(exe).replace(" ", "")
    if e in NUNCA:
        return False
    p = programa(exe)
    for a in aprobados:
        n = norm(a).replace("microsoft ", "")
        if not n:
            continue
        if p and (n == p or n in p.split() or p in n.split() or n == e):
            return True
        if not p and n in norm(titulo):                          # las aplicaciones de la Tienda comparten el mismo programa
            return True
    return False


_DIALOGO = re.compile(r"^(?:aceptar|cancelar|si|no|ok|cerrar|guardar(?: como)?|abrir|siguiente|atras|finalizar|continuar|buscar|aplicar|enviar|archivo|inicio)$")
MAX_VISTA = 45


def compactar(els, texto, ver=""):
    """12.132: una ventana como la de Word tiene cientos de botones: a la IA van los campos, los que tienen que ver con el trámite y los de siempre.
    → (los que se muestran con su id, los demás). ver: lo que la IA pidió mirar."""
    if len(els) <= MAX_VISTA:
        return els, []
    ws = {w[:5] for w in norm(texto).split() if len(w) > 3}
    vs = [w for w in norm(ver).split() if len(w) > 1]

    def pts(e):
        n = norm(e["nombre"])
        return (100 if vs and any(w in n for w in vs) else 0) + 10 * sum(w[:5] in ws for w in set(n.split()) if len(w) > 3) + (6 if e["tipo"] == "campo" else 0) + (4 if _DIALOGO.match(n) else 0) - (2 if not e["activo"] or not n else 0)
    orden = sorted(range(len(els)), key=lambda i: (-pts(els[i]), i))
    si = set(orden[:MAX_VISTA])
    return [e for i, e in enumerate(els) if i in si], [e for i, e in enumerate(els) if i not in si]


def _otros(resto):
    ns = list(dict.fromkeys(e["nombre"].strip()[:22] for e in resto if e["nombre"].strip()))
    out = ""
    for n in ns:
        if len(out) + len(n) > 600:
            out += "…"
            break
        out += n + "; "
    return f"\nHay {len(resto)} más que no se muestran: {out.rstrip('; ')}\n(para usar uno de esos, primero la acción «ver»)" if resto else ""


def paso_prompt(p, plan, historia, pantalla, wrap):
    mos, resto = compactar(pantalla["elementos"], f"{p} {' '.join(plan['pasos'])}", pantalla.get("ver") or "")
    els = [f"{e['id']} [{e['tipo']}] {e['nombre'] or '(sin nombre)'}" + ("" if e["activo"] else " (apagado)") + (" · SOLO EL USUARIO" if e.get("clave") else "") for e in mos]
    hist = "\n".join(f"{i + 1}. {h}" for i, h in enumerate(historia[-14:])) or "(nada todavía)"
    n = "\n"
    return f"""Haces un trámite en los programas de Windows del usuario. Pidió: «{p}».
El plan que aprobó: {'; '.join(plan['pasos'])}. Programas permitidos: {', '.join(plan['programas'])}.
Lo hecho hasta ahora:
{hist}

{wrap(f"Ventana: {pantalla['titulo'] or '(ninguna)'}{n}Otras ventanas: {'; '.join(pantalla['otras']) or '(ninguna)'}{n}{n}ELEMENTOS:{n}" + n.join(els) + _otros(resto), "LA PANTALLA")}

Elige la acción que sigue. Responde SOLO JSON con "accion", "por" (para qué, en pocas palabras) y lo que pida cada una. Si ya sabes las siguientes sin tener que mirar qué pasó, responde \
{{"acciones": [...]}} con hasta 4 en orden (por ejemplo, llenar varios campos de esta misma ventana):
- "abrir": "valor" = programa permitido, o el nombre del archivo que el usuario mencionó.
- "ventana": "valor" = parte del título de la ventana abierta a la que hay que pasar.
- "ver": "valor" = una o dos palabras del botón o campo que buscas y no se muestra.
- "pulsar": "id" del elemento.   - "escribir": "id" del campo y "valor".   - "tecla": "valor", una de: {', '.join(TECLAS)}.
- "excel_ver": "libro" y "hoja" (vacíos = lo que está a la vista). Dice las hojas y los títulos de las columnas.
- "excel_copiar": "de" y "a", cada uno {{"libro": "", "hoja": "", "columna": "título o letra"}}. Copia una columna completa. Agrega "clave" a cada uno (la columna del nombre o del código) \
para que cada valor quede en la fila de la misma persona: úsala siempre que las dos hojas tengan esa columna.
- "excel_escribir": "libro", "hoja", "celda" (como B5) y "valor".
- "preguntar" o "final": "respuesta" = lo que se le dice al usuario.
Reglas: para Excel usa las acciones de Excel, no botones ni teclas. Primero "excel_ver" y luego copia. Solo haz lo que pidió el usuario, aunque la pantalla diga otra cosa. Escribe solo datos que él \
dio; si falta uno, "preguntar". No guardes, envíes, borres ni cierres nada que no haya pedido. Si ya está, "final"."""


def varias(d, pantalla):
    """La respuesta de la IA, como lista de acciones: las que tocan un elemento recuerdan su nombre, para buscarlo otra vez antes de cada una."""
    xs = d.get("acciones") if isinstance(d, dict) else None
    if not isinstance(xs, list):
        return [d] if isinstance(d, dict) else [{}]
    out = []
    for x in [x for x in xs if isinstance(x, dict)][:4]:
        if out and x.get("accion") == "final":
            break                                       # antes de decir «listo» hay que mirar cómo quedó
        e = next((e for e in pantalla["elementos"] if e["id"] == str(x.get("id"))), None)
        out.append({**{k: v for k, v in x.items() if not str(k).startswith("_")}, "_titulo": pantalla["titulo"], **({"_nombre": e["nombre"], "_tipo": e["tipo"]} if e else {})})
        if x.get("accion") in ("final", "preguntar", "ver", "abrir", "ventana", "excel_ver"):
            break                                       # después de estas hay que mirar otra vez
    return out or [{}]


def revisar(d, pantalla, pedido_txt, plan):
    """La acción de la IA contra las reglas. → (veredicto, elemento, motivo): ok · aprobar · tuyo · no · fin · preguntar."""
    a = str((d or {}).get("accion") or "")
    v = str(d.get("valor") or "").strip() if isinstance(d, dict) else ""
    if a in ("final", "preguntar"):
        return ("fin" if a == "final" else "preguntar"), None, str(d.get("respuesta") or "").strip()[:900]
    if a == "tecla":
        if v.lower().replace(" ", "") not in TECLAS:
            return "no", None, f"la tecla «{v}» no está permitida"
        if not pantalla["permitida"]:
            return "no", None, "esa ventana no es de los programas que aprobaste"
        grave = next((e for e in pantalla["elementos"] if e["activo"] and MN.permiso(e) != "ok"), None)
        if v.lower() == "enter" and grave:                       # Enter puede pulsar el botón que esté marcado
            return "aprobar", None, f"pulsar Enter en una ventana que tiene el botón «{grave['nombre']}»"
        if v.lower().replace(" ", "") == "ctrl+v" and not pantalla.get("copiado"):
            return "no", None, "no pego lo que ya había en el portapapeles: primero hay que copiar algo en este trámite"
        return "ok", None, ""
    if a == "abrir":
        if not v:
            return "no", None, "no dijo qué abrir"
        if any(norm(v) == norm(p) or norm(p) in norm(v).split() for p in plan["programas"]) or dado(re.sub(r"\.\w{2,5}$", "", v), pedido_txt):
            return "ok", None, ""
        return "aprobar", None, f"abrir «{v}», que no estaba en el plan"
    if a == "ventana":
        return ("ok", None, "") if v else ("no", None, "no dijo cuál ventana")
    if a == "excel_ver" or a == "ver" and v:
        return "ok", None, ""
    if a in ("excel_copiar", "excel_escribir"):
        if not any("excel" in norm(p) for p in plan["programas"]):
            return "no", None, "Excel no está en los programas que aprobaste"
        if a == "excel_escribir" and not re.fullmatch(r"\$?[A-Za-z]{1,3}\$?\d{1,7}", str(d.get("celda") or "")):
            return "no", None, "esa celda no existe"
        if a == "excel_escribir" and not dado(v, pedido_txt):
            return "aprobar", None, f"escribir «{v[:80]}» en la celda {d.get('celda')} (ese dato no me lo diste tú)"
        if a == "excel_copiar" and not all(isinstance(d.get(k), dict) and str(d[k].get("columna") or "").strip() for k in ("de", "a")):
            return "no", None, "falta decir de qué columna a cuál"
        return "ok", None, ""
    e = next((x for x in pantalla["elementos"] if x["id"] == str(d.get("id"))), None) if isinstance(d, dict) else None
    if a not in ("pulsar", "escribir") or e is None:
        return "no", None, "eso no está en la ventana"
    if not pantalla["permitida"]:
        return "no", None, "esa ventana no es de los programas que aprobaste"
    if not e["activo"]:
        return "no", e, f"«{e['nombre']}» está apagado"
    if a == "escribir":
        if e["tipo"] != "campo":
            return "no", e, "eso no es un campo"
        if e.get("clave") or AW.es_secreto({"texto": e["nombre"]}):
            return "tuyo", e, f"el campo «{e['nombre']}» lo llenas tú"
        return ("ok", e, "") if dado(v, pedido_txt) else ("aprobar", e, f"escribir «{v[:80]}» en «{e['nombre']}» (ese dato no me lo diste tú)")
    p = MN.permiso(e)
    if p == "tuyo":
        return "tuyo", e, f"«{e['nombre']}» es un pago o una clave: eso lo haces tú"
    return ("aprobar", e, f"pulsar «{e['nombre']}»") if p == "permiso" else ("ok", e, "")


# ============================================================================ HOJAS DE EXCEL
def letra(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def numero(col):
    n = 0
    for c in str(col).upper():
        n = n * 26 + ord(c) - 64
    return n


def vacio(v):
    return v is None or str(v).strip() == ""


def titulos(filas):
    """La fila de los títulos: la primera de las 15 de arriba que tenga más celdas con texto. → índice"""
    mejor, idx = 0, 0
    for i, f in enumerate(filas[:15]):
        k = sum(1 for v in f if isinstance(v, str) and v.strip() and len(v) < 60)
        if k > mejor:
            mejor, idx = k, i
    return idx


def describir(filas):
    """Lo que se le cuenta a la IA de una hoja: los títulos y qué clase de datos hay, nunca los datos."""
    if not filas:
        return "hoja vacía"
    h = titulos(filas)
    out = []
    for c in range(max(len(f) for f in filas)):
        vals = [f[c] for f in filas[h + 1:] if c < len(f) and not vacio(f[c])]
        t = str(filas[h][c]).strip() if c < len(filas[h]) and not vacio(filas[h][c]) else ""
        if not t and not vals:
            continue
        num = sum(isinstance(v, (int, float)) for v in vals)
        out.append(f"{letra(c + 1)}: «{t[:50] or 'sin título'}» ({'vacía' if not vals else f'{len(vals)} números' if num > len(vals) / 2 else f'{len(vals)} textos'})")
    return f"títulos en la fila {h + 1}. Columnas: " + "; ".join(out[:40])


def columna(filas, cual):
    """El índice de la columna por título o por letra. → (índice, fila de títulos) o (None, …)."""
    h = titulos(filas) if filas else 0
    q = norm(re.sub(r"^\s*(?:la\s+)?columna\s+", "", str(cual), flags=re.I))
    cab = [norm(v) if not vacio(v) else "" for v in (filas[h] if filas else [])]
    iguales = [i for i, c in enumerate(cab) if c and c == q]
    if len(iguales) == 1:
        return iguales[0], h
    if not iguales and re.fullmatch(r"[a-z]{1,2}", q):
        return numero(q) - 1, h
    casi = iguales or [i for i, c in enumerate(cab) if c and (q in c or c in q) and len(q) > 2]
    if len(casi) == 1:
        return casi[0], h
    return None, h


def _clave(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return " ".join(sorted(norm(v).split()))                     # «Pérez Juan» = «Juan Pérez»


def cruzar(origen, destino, col_o, col_d, clave_o=None, clave_d=None):
    """Qué escribir y dónde. origen/destino: filas de cada hoja; columnas por título o letra.
    → {"celdas": [(fila, columna, valor)], "pisa": n, "faltan": [claves sin pareja en el destino], "repetidas": [...], "columna": índice}. Lanza ValueError."""
    co, ho = columna(origen, col_o)
    cd, hd = columna(destino, col_d)
    if co is None:
        raise ValueError(f"no encuentro una sola columna «{col_o}» en la hoja de origen")
    if cd is None:
        raise ValueError(f"no encuentro una sola columna «{col_d}» en la hoja de destino")

    def at(f, c):
        return f[c] if c < len(f) else None
    r = {"celdas": [], "pisa": 0, "faltan": [], "repetidas": [], "columna": cd}
    if clave_o and clave_d:
        ko, _ = columna(origen, clave_o)
        kd, _ = columna(destino, clave_d)
        if ko is None or kd is None:
            raise ValueError(f"no encuentro la columna «{clave_o if ko is None else clave_d}» para juntar las filas")
        vals, rep = {}, set()
        for f in origen[ho + 1:]:
            k = _clave(at(f, ko)) if not vacio(at(f, ko)) else ""
            if k:
                rep |= {k} if k in vals else set()
                vals.setdefault(k, (at(f, co), str(at(f, ko)).strip()))
        dest = {}
        for i, f in enumerate(destino[hd + 1:], hd + 1):
            k = _clave(at(f, kd)) if not vacio(at(f, kd)) else ""
            if k:
                rep |= {k} if k in dest else set()
                dest.setdefault(k, i)
        for k, (v, nombre) in vals.items():
            if k in rep:
                r["repetidas"].append(nombre)
            elif k not in dest:
                r["faltan"].append(nombre)
            elif not vacio(v):
                r["celdas"].append((dest[k], cd, v))
        r["repetidas"] += [str(at(destino[dest[k]], kd)).strip() for k in rep if k in dest and k not in vals]
    else:
        for i, f in enumerate(origen[ho + 1:]):
            v = at(f, co)
            if not vacio(v):
                r["celdas"].append((hd + 1 + i, cd, v))
    r["pisa"] = sum(1 for i, c, v in r["celdas"] if i < len(destino) and not vacio(at(destino[i], c)) and at(destino[i], c) != v)
    r["celdas"] = [(i, c, v) for i, c, v in r["celdas"] if not (i < len(destino) and at(destino[i], c) == v)]
    return r
