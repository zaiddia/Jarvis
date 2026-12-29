"""12.154 (lógica pura): la memoria de lo que viste en el computador. «¿Dónde estaba la página de fracciones que abrí el martes?».

Un archivo por día, en este equipo y cifrado si tus datos lo están. Cada apunte: hora, programa, título, dirección y un trozo del texto.
"""
import datetime
import os
import re
import unicodedata

import datos

DIAS = 30
MAX_DIA = 500
MAX_TXT = 1500
_DIA = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
_MES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
# conversaciones y cosas privadas: no se guardan nunca
FUERA = {"whatsapp", "telegram", "signal", "messenger", "discord", "ms-teams", "teams", "1password", "bitwarden", "keepass", "keepassxc", "lastpass", "explorer", "searchhost",
         "startmenuexperiencehost", "shellexperiencehost", "lockapp", "jarvis", "python", "pythonw", "applicationframehost"}
_PRIVADO = re.compile(r"whatsapp|telegram|messenger|mensajes|chat\b|gmail|outlook|correo|inbox|bandeja de entrada|historia clinica|sura|eps\b|sanitas|medic|datacredito|dian\b|"
                      r"porn|xxx|onlyfans|tinder|badoo", re.I)
_VACIAS = set("el la los las un una unos unas de del al a en y o que con por para lo mi mis su sus se me te es era esta estaba estaban este ese esa eso donde como cual cuando pagina sitio web "
              "documento archivo articulo video cosa vi vimos abri abrimos lei leimos mire miramos estuve viendo leyendo mirando tenia tuve abierta abierto encontre busque sobre hablaba decia "
              "salia aparecia dia hora horas noche tarde manana ayer hoy antier anteayer semana pasada pasado hace dias aquella aquel jarvis ventana programa".split()) | set(_DIA)


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


def _raiz(w):
    w = re.sub(r"(?:es|s)$", "", w) if len(w) > 4 else w
    return w[:7]


def se_guarda(exe, titulo, url="", sensible=None, lista=""):
    e = re.sub(r"\.exe$", "", str(exe or "").lower())
    if not e or e in FUERA or len(norm(titulo)) < 3 or (sensible and sensible.search(f"{titulo} {url}")) or _PRIVADO.search(norm(titulo)) or _PRIVADO.search(url or ""):
        return False
    return not any(x.strip() and x.strip().lower() in f"{e} {str(titulo).lower()} {str(url).lower()}" for x in str(lista or "").split(","))


def limpia_url(u):
    """Sin lo que va detrás del «?» (ahí viajan sesiones y claves), salvo la búsqueda y el video."""
    u = str(u or "").strip()
    if not u or " " in u or "." not in u:
        return ""
    if not re.match(r"^[a-z]+://", u):
        u = "https://" + u
    if not u.startswith(("http://", "https://")):
        return ""
    base, _, q = u.split("#", 1)[0].partition("?")
    base = re.sub(r"//[^/@]*@", "//", base)
    deja = [x for x in q.split("&") if re.match(r"^(?:q|v|p|id|search_query|list)=[^&]{1,120}$", x) and not re.search(r"token|key|session", x, re.I)]
    return (base + ("?" + "&".join(deja) if deja else ""))[:400]


def _ruta(carpeta, dia):
    return os.path.join(carpeta, f"{dia.isoformat()}.json")


def lee_dia(carpeta, dia):
    try:
        d = datos.read_json(_ruta(carpeta, dia))
    except Exception:                                   # noqa: BLE001
        return []
    return d if isinstance(d, list) else []


def guarda_dia(carpeta, dia, items):
    os.makedirs(carpeta, exist_ok=True)
    datos.write_json(_ruta(carpeta, dia), items)


def anota(items, x, ahora):
    """Añade o alarga el apunte: la misma ventana seguida es uno solo, con su duración. → ¿es nuevo?"""
    h, clave = ahora.strftime("%H:%M"), (x["exe"], x["titulo"], x.get("url", ""))
    for y in items[-6:]:
        if (y["exe"], y["titulo"], y.get("url", "")) == clave:
            y["fin"] = h
            if len(x.get("txt", "")) > len(y.get("txt", "")):
                y["txt"] = x["txt"][:MAX_TXT]
            return False
    items.append({"h": h, "fin": h, "exe": x["exe"], "titulo": x["titulo"][:200], "url": x.get("url", ""), "txt": x.get("txt", "")[:MAX_TXT]})
    del items[:-MAX_DIA]
    return True


def dias_guardados(carpeta):
    try:
        L = [f[:-5] for f in os.listdir(carpeta) if re.fullmatch(r"\d{4}-\d\d-\d\d\.json", f)]
    except OSError:
        return []
    return sorted((datetime.date.fromisoformat(x) for x in L), reverse=True)


def purga(carpeta, hoy, dias=DIAS):
    n = 0
    for d in dias_guardados(carpeta):
        if (hoy - d).days > dias:
            os.remove(_ruta(carpeta, d))
            n += 1
    return n


def borra(carpeta, desde, hasta):
    """Quita lo visto entre dos momentos. → cuántos apuntes"""
    n = 0
    for d in dias_guardados(carpeta):
        if desde.date() <= d <= hasta.date():
            L = lee_dia(carpeta, d)
            q = [x for x in L if not (desde <= datetime.datetime.combine(d, datetime.time(*map(int, x["fin"].split(":")))) and
                                      datetime.datetime.combine(d, datetime.time(*map(int, x["h"].split(":")))) <= hasta)]
            n += len(L) - len(q)
            if q:
                guarda_dia(carpeta, d, q)
            else:
                os.remove(_ruta(carpeta, d))
    return n


def cuando(t, hoy):
    """«el martes», «ayer por la tarde», «hace 3 días», «el 12 de diciembre», «la semana pasada», «a las 3» → (desde, hasta, hora0, hora1, lo que queda)"""
    t, d0, d1, h0, h1 = " " + t + " ", None, None, 0, 24

    def quita(rx):
        nonlocal t
        m = re.search(rx, t)
        if m:
            t = t[:m.start()] + " " + t[m.end():]
        return m
    if (m := quita(r" (?:el )?(\d{1,2}) de (" + "|".join(_MES) + r")(?: de (\d{4}))? ")):
        a = int(m.group(3) or hoy.year)
        try:
            d0 = datetime.date(a, _MES.index(m.group(2)) + 1, int(m.group(1)))
            if d0 > hoy and not m.group(3):
                d0 = d0.replace(year=a - 1)
        except ValueError:
            d0 = None
        d1 = d0
    elif quita(r" (?:antier|anteayer|antes de ayer) "):
        d0 = d1 = hoy - datetime.timedelta(days=2)
    elif quita(r" (?:la )?semana pasada "):
        d0 = hoy - datetime.timedelta(days=hoy.weekday() + 7)
        d1 = d0 + datetime.timedelta(days=6)
    elif quita(r" esta semana "):
        d0, d1 = hoy - datetime.timedelta(days=hoy.weekday()), hoy
    elif (m := quita(r" hace (\d{1,2}|un|una|dos|tres|cuatro|cinco|seis|siete|quince) (dia|semana)s? ")):
        n = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "quince": 15}.get(m.group(1)) or int(m.group(1))
        if m.group(2) == "semana":
            d0 = hoy - datetime.timedelta(days=7 * n + 3)
            d1 = hoy - datetime.timedelta(days=7 * n - 3)
        else:
            d0 = d1 = hoy - datetime.timedelta(days=n)
    elif (m := quita(r" (?:el |este )?(" + "|".join(_DIA) + r")(?: pasado)? ")):
        d0 = d1 = hoy - datetime.timedelta(days=(hoy.weekday() - _DIA.index(m.group(1)) - 1) % 7 + 1)
    elif quita(r" ayer ") or quita(r" anoche ") and (h0 := 18):
        d0 = d1 = hoy - datetime.timedelta(days=1)
    elif quita(r" hoy "):
        d0 = d1 = hoy
    elif quita(r" (?:esta (?=manana|tarde|noche))"):
        d0 = d1 = hoy
        t = " por la " + t.strip() + " "
    if (m := quita(r" (?:en|por|de) la (manana|tarde|noche) ")):
        h0, h1 = {"manana": (4, 12), "tarde": (12, 19), "noche": (18, 24)}[m.group(1)]
    if (m := quita(r" a las? (\d{1,2}|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)(?: y media)? ")):
        n = {"una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12}.get(m.group(1)) or int(m.group(1))
        n += 12 if n < 12 and (h0 >= 12 or (h1 == 24 and h0 == 0 and n < 6)) else 0
        h0, h1 = max(0, n - 1), min(24, n + 2)
    return d0, d1, h0, h1, re.sub(r"\s+", " ", t).strip()


def busca(carpeta, consulta, hoy, desde=None, hasta=None, h0=0, h1=24, tope=12):
    """Lo más parecido: cuentan el título, la dirección y el texto; lo reciente desempata. → [apunte + «dia» + «p»]"""
    pal = [w for w in norm(consulta).split() if w not in _VACIAS and len(w) > 1]
    raices = {_raiz(w) for w in pal}
    if not raices and not desde:
        return []
    out = []
    for d in dias_guardados(carpeta):
        if desde and not desde <= d <= (hasta or desde):
            continue
        for x in lee_dia(carpeta, d):
            if not (h0 <= int(x["fin"][:2]) and int(x["h"][:2]) < h1):
                continue
            ti = {_raiz(w) for w in norm(x["titulo"] + " " + re.sub(r"[/\-_.=?]", " ", x.get("url", "")) + " " + x["exe"]).split()}
            tx = {_raiz(w) for w in norm(x.get("txt", "")).split()}
            hit = [3 if r in ti else 1 if r in tx else 0 for r in raices]
            if raices and (not any(hit) or sum(1 for h in hit if h) < len(raices) / 2):
                continue
            mins = max(0, (int(x["fin"][:2]) - int(x["h"][:2])) * 60 + int(x["fin"][3:]) - int(x["h"][3:]))
            out.append(dict(x, dia=d.isoformat(), p=round(sum(hit) + 2 * sum(1 for h in hit if h) + min(mins, 20) / 20 - (hoy - d).days * 0.02, 3)))
    out.sort(key=lambda x: (x["p"], x["dia"], x["h"]), reverse=True)
    vis, res = set(), []
    for x in out:                                                    # la misma página muchos días: una vez
        k = (x["exe"], x["titulo"], x["url"])
        if k not in vis:
            vis.add(k)
            res.append(x)
    return res[:tope]


def dia_txt(iso, hoy):
    d = datetime.date.fromisoformat(iso)
    n = (hoy - d).days
    if n <= 1:
        return ("hoy", "ayer")[max(0, n)]
    nom = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"][d.weekday()]
    return f"el {nom}" if n < 7 else f"el {nom} {d.day} de {_MES[d.month - 1]}"


def hora_txt(h):
    n = int(h[:2])
    return f"{(n - 1) % 12 + 1}:{h[3:]} {'a. m.' if n < 12 else 'p. m.'}"


_J = r"^(?:jarvis )?"
_MEM = r"(?:la |tu )?memoria (?:de (?:la |mi )?pantalla|de lo que (?:veo|vi|hago))"
_ON = re.compile(_J + rf"(?:(?:activa|enciende|prende|inicia|reanuda) {_MEM}|(?:recuerda|guarda|anota) lo que (?:veo|vaya viendo|hago)(?: en (?:el computador|el pc|la pantalla))?)$")
_OFF = re.compile(_J + rf"(?:(?:desactiva|apaga|pausa|para|deten|quita) {_MEM}|(?:deja de|no) (?:recordar|guardar|anotar|recuerdes|guardes|anotes) lo que (?:veo|hago)(?: en (?:el computador|el pc|la pantalla))?)$")
_ABRE = re.compile(_J + rf"(?:abre|abreme|muestra|muestrame|ver) (?:{_MEM}|(?:todo )?lo que (?:he visto|vi)(?: en (?:el computador|el pc|la pantalla))?)$")
_BORRA = re.compile(_J + rf"(?:borra|olvida|elimina) (?:{_MEM}|(?:todo )?lo que (?:viste|vi|he visto|has visto|guardaste de la pantalla))(?: (?:en|de|durante) (?:la|las|el|los))?(?: ?(.*))?$")
_DONDE = re.compile(_J + r"(?:(?:en )?(?:donde|que pagina|que sitio|que documento|que video|que articulo) (?:fue |era )?(?:que |donde )?(?:yo )?(?:vi|vimos|lei|leimos|abri|estaba(?: viendo| leyendo)?|encontre|mire|estuve (?:viendo|leyendo))|"
                    r"(?:busca|encuentra|encuentrame|buscame|recuerdame|vuelve a abrir|abre otra vez|abre de nuevo) (?=.*\b(?:que|donde) (?:yo )?(?:vi|vimos|lei|abri|estaba viendo|estaba leyendo|estuve viendo|mire|tenia abiert[ao]|encontre)\b))\s*(.*)$")
_QUE = re.compile(_J + r"que (?:estaba|estuve|anduve) (?:viendo|leyendo|haciendo|mirando)(?: en (?:el computador|el pc|la pantalla|internet))? ?(.*)$")


def pide(t, hoy):
    """→ ("on"|"off"|"abre",) · ("borra", desde, hasta) · ("busca", consulta, d0, d1, h0, h1) · ("dia", d0, d1, h0, h1) · None"""
    for rx, q in ((_ON, "on"), (_OFF, "off"), (_ABRE, "abre")):
        if rx.match(t):
            return (q,)
    m = _BORRA.match(t)
    if m:
        c = (m.group(1) or "").strip()
        if not c or c in ("todo", "completo", "completa"):
            return "borra", None, None
        ult = re.search(r"(?:ultima|ultimos|ultimas) ?(\d{1,3})? ?(hora|minuto|dia)s?|^(hora|media hora)$", c)
        if ult:
            u = ult.group(2) or "hora"
            return "borra", datetime.timedelta(**{{"hora": "hours", "minuto": "minutes", "dia": "days"}[u]: int(ult.group(1) or 1)}), None
        d0, d1, _a, _b, resto = cuando(c, hoy)
        return ("borra", d0, d1) if d0 else None
    m = _QUE.match(t)
    if m:
        d0, d1, h0, h1, resto = cuando(m.group(1), hoy)
        if d0 or (h0, h1) != (0, 24):
            return "dia", d0 or hoy, d1 or hoy, h0, h1
        return None
    m = _DONDE.match(t)
    if m:
        d0, d1, h0, h1, resto = cuando(m.group(1), hoy)
        pal = [w for w in norm(resto).split() if w not in _VACIAS]
        if not pal and not d0:
            return None
        return "busca", " ".join(pal), d0, d1, h0, h1
    return None
