"""12.133 (lógica pura): encargarle trabajos a Google Antigravity con su programa oficial de línea de comandos («agy»).

Jarvis abre el Antigravity original que TÚ instalaste, con la sesión que tú iniciaste, y le pasa un trabajo; no toca su clave ni lo usa como motor
de IA (los términos de Google permiten lo primero y prohíben lo segundo). Trabaja en una carpeta nueva y en el modo que solo deja editar archivos:
lo que no esté aprobado, como ejecutar comandos o leer otras carpetas, Antigravity lo niega solo.
"""
import json
import os
import re
import unicodedata

MAX_SEG = 1200
ABIERTOS = ("always-proceed", "proceed-in-sandbox")     # permisos que Jarvis no acepta
SE_ABRE = (".html", ".htm", ".pdf", ".docx", ".pptx", ".xlsx", ".csv", ".txt", ".md", ".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif", ".mp4", ".webm", ".mov", ".mp3", ".wav")
_SALTA = {"node_modules", ".git", ".agents", ".gemini", "__pycache__", ".venv"}


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


# ============================================================================ QUÉ SE PIDE
_N = r"(?:google )?anti ?gravity"
_OIDO = re.compile(r"(?i)\b(?:h?ant[iye])[\s-]?(?:gra[vb]it[iyt]+|gra[vb]it|gra[vb][ei]d[iy]|gra[vb]ety|cra[vb]ity)\b")
_OIDO2 = re.compile(r"(?i)\b((?:p[ií]d|ped|d[ií]l|d[ií]g|dec|solic|enc[aá]rg|us[ae])\w*(?:\s+(?:a|que))?\s+)(?:la\s+)?anti\s?gravedad\b")


def nombre_bien(t):
    """12.141: «antigraviti», «anti grabity» o «pídele a antigravedad»: así lo escribe a veces el micrófono."""
    return _OIDO2.sub(r"\1Antigravity", _OIDO.sub("Antigravity", str(t or "")))


_PRE = re.compile(rf"^(?:jarvis[\s,]+)?(?:(?:usa|abre|pidele a|dile a|encargale a|con) {_N}(?: para| que)?|{_N})\b[\s,:]*(?:que )?(?=\S)")
_POST = re.compile(rf"[\s,]*\b(?:con|usando|en|por medio de) {_N}\s*$")
_VERBO = re.compile(r"^(?:haz\w*|hace\w*|crea\w*|arma\w*|programa\w*|construy\w*|diseña\w*|disena\w*|escrib\w*|desarroll\w*|prepara\w*|genera\w*|mejora\w*|corrig\w*|corrij\w*|arregl\w*|cambi\w*|agreg\w*|añad\w*|anad\w*|pon\w*|quit\w*|revis\w*|explic\w*|convi\w*|sig\w*|haga\w*|cree\w*|inclu\w*|adicion\w*|sum\w*|coloc\w*|insert\w*|reempla\w*|aumenta\w*|elimin\w*|borr\w*|dibuj\w*|ilustr\w*|pint[ae]\w*|redact\w*|elabor\w*|realic\w*|realiza\w*|invent[ae]\w*|produ[cz]\w*|gener\w*)\b")
_AJUSTE = re.compile(r"^(?:cambi\w*|corrig\w*|corrij\w*|arregl\w*|agreg\w*|añad\w*|anad\w*|inclu[iy]\w*|adicion\w*|sum(?:a|ale|e|ele)|coloc\w*|insert\w*|reempla\w*|aument\w*|elimin\w*|borr\w*|pon(?:le|lo|la|les)?|quit\w*|mejora(?:lo|la|le)|sig(?:ue|a)|haz(?:lo|la|le)|que (?:sea|tenga|quede|funcione|se vea))\b")
_ESTADO = re.compile(rf"^(?:jarvis )?(?:esta (?:listo|lista|instalado|conectado) {_N}|{_N} esta (?:listo|instalado|conectado)|estas conectado (?:con|a) {_N}|tengo {_N}|como va {_N}|revisa {_N})$")
_CUPO = re.compile(rf"^(?:jarvis )?(?:cuanto (?:me )?queda (?:de|en) {_N}|(?:que )?cupo (?:tengo |me queda )?(?:de|en) {_N}|cuanto (?:he usado|llevo usado) de {_N})$")
_PARA = re.compile(rf"^(?:jarvis )?(?:para|deten|cancela|frena) (?:a )?{_N}$")
_OTRO = re.compile(r"^(?:super ?agente|encargate|busca|investiga|averigua|que es|como (?:se|puedo|funciona|instalo)|para que|cuanto|instala|desinstala|actualiza|cierra)\b")


_POST_CREA = re.compile(r"^(?:haz|crea)\b")


# 12.141: «solicítale a Antigravity que genere…», «quiero que le pidas a Antigravity…», «crea con Antigravity una imagen de…»
_CORTES = r"^[\s¿¡]*(?:(?:jarvis|oye|hola|por favor|porfa|ahora|y|tambien|entonces|vale|bueno|listo|ok)[\s,]+)*(?:(?:quiero|necesito|quisiera|me gustaria|te pido|te solicito|puedes|podrias|puede|podria|hazme el favor|haz el favor|ayudame|ve|que(?= ))(?:\s+(?:que|de|a|y|por favor))*[\s,]+)*"
_RELLENO = r"[\s,:]*(?:(?:que|para|por favor|si|puede|podria|y|a|te|me|nos|le|les|se|lo)[\s,]+)*"
_PIDE = re.compile(rf"{_CORTES}(?:(?:le|me)\s+)?(?:pid[ae]\w*|pedir\w*|solicit\w+|di|dile|diga\w*|decir\w*|encarg\w+|orden[ae]\w*|mand[ae]\w*|us[ae]\w*|utili[cz]\w+)(?:\s+(?:por favor|a|al|con))*\s+{_N}\b{_RELLENO}")
_SUJETO = re.compile(rf"{_CORTES}{_N}\b{_RELLENO}")
_MEDIO = re.compile(rf"{_CORTES}(?P<a>(?:haz|crea|genera|dibuja|disena|diseña|arma|construye|programa|prepara|escribe|redacta|elabora|realiza|hacer|crear|generar)\w*\b.*?)[\s,]*\b(?:con|usando|utilizando|mediante|desde|en|a traves de|por medio de) {_N}\b[\s,:]*(?P<b>.*)$")
_COSAS = re.compile(r"^(?:una?|unos|unas|otra|otro|dos|tres|cuatro|\d) \w+")
_DE_JARVIS = re.compile(r"\b(?:recordatorios?|alarmas?|tareas?|eventos?|citas?|notas?|reunion|temporizador)\b")
_PARE = re.compile(r"^(?:par[ae]|detenga|detente|cancele|frene)(?: (?:ya|todo|eso|el trabajo))?$")


def _amplia(crudo, t):
    """Las demás formas de pedirlo. crudo y t tienen las mismas posiciones. → como orden()."""
    m = _PIDE.match(t) or _SUJETO.match(t)
    if m:
        p = crudo[m.end():].strip(" ,:.!¡?¿")
        n = norm(p)
        if _PARE.match(n):
            return ("para",)
        if _COSAS.match(n) and not _DE_JARVIS.search(n[:40]):
            p, n = "crea " + p, "crea " + n
        if not _VERBO.match(n) and not _AJUSTE.match(n):
            return None
    else:
        m = _MEDIO.match(t.rstrip(" .!?"))
        if not m or _DE_JARVIS.search(m.group("a")):
            return None
        p = re.sub(r"\s+", " ", crudo[m.start("a"):m.end("a")] + " " + crudo[m.start("b"):m.end("b")]).strip(" ,:.")
    return ("ajusta" if _AJUSTE.match(norm(p)) else "haz", p) if len(p) > 8 else None


_IMAGEN = re.compile(r"^(?:\w+ )(?:(?:me|nos|le) )?(?:(?:una?|unas|unos|otra|otro|la|el|dos|tres|cuatro|\d) )?(?:\w+ ){0,3}?(?:imagen(?:es)?|fotos?|fotografias?|ilustracion(?:es)?|dibujos?|retratos?|pinturas?|posters?|logos?|fondos? de pantalla)\b")


def es_imagen(pedido):
    """¿Lo que se pide es una imagen (y no un juego o una página que lleve imágenes)?"""
    n = norm(pedido)
    m = _IMAGEN.match(n)
    return bool(m) and not re.search(r"\b(?:juego|pagina|programa|quiz|presentacion|con|para)\b", m.group(0)) or bool(re.match(r"^(?:dibuj|ilustr|pint)\w* ", n))


def prompt_imagen(pedido, ajuste=False):
    return ((f"Cambio que pide el usuario sobre la última imagen de esta conversación: «{pedido}». Edítala y entrega la nueva.\n" if ajuste else f"Imagen que pide un docente de Colombia: «{pedido}».\n") +
            "Créala con tu herramienta de generar imágenes. No la dibujes con código, SVG ni HTML.\n"
            "Si pide que sea realista: como una fotografía de verdad, con luz natural, texturas y proporciones correctas. Sin letras ni marcas de agua, salvo que las pida.\n"
            "Déjala donde la guarda tu herramienta: no la copies, no la muevas y no ejecutes comandos; Jarvis la recoge.\n"
            "Si no puedes generar imágenes, dilo con claridad y no entregues otra cosa. Al final di en una frase, en español, qué se ve en la imagen.")


def imagenes_de(casa, conv, desde, video=False):
    """Las imágenes que Antigravity dejó en su carpeta interna durante este trabajo (solo las de esta conversación). → [(ruta, extensión de verdad)]."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,80}", str(conv or "")):
        return []
    out = []
    try:
        apps = [d for d in os.listdir(os.path.join(casa, ".gemini")) if d.lower().startswith("antigravity")]
    except OSError:
        return []
    for a in apps:
        for sub_ in ("brain", "scratch"):
            for p in archivos(os.path.join(casa, ".gemini", a, sub_, conv)):
                try:
                    if os.path.getmtime(p) < desde - 2 or not 4000 < os.path.getsize(p) < (600_000_000 if video else 60_000_000) or re.search(r"(?i)thumb|preview", os.path.basename(p)):
                        continue
                    with open(p, "rb") as f:
                        c = f.read(12)
                except OSError:
                    continue
                if video:                                # 12.152: los videos que hizo con su herramienta
                    ext = ".mp4" if c[4:8] == b"ftyp" else ".webm" if c.startswith(b"\x1aE\xdf\xa3") else ""
                    if ext:
                        out.append((os.path.getmtime(p), p, ext))
                    continue
                ext = ".png" if c.startswith(b"\x89PNG") else ".jpg" if c.startswith(b"\xff\xd8\xff") else ".webp" if c[:4] == b"RIFF" and c[8:12] == b"WEBP" else ""
                if ext:
                    out.append((os.path.getmtime(p), p, ext))
    return [(p, e) for _, p, e in sorted(out)]


def _sin(crudo, t):
    """La frase original sin el «al último trabajo de Antigravity» (mismas posiciones que t)."""
    m = _LUGAR_RX.search(t)
    return crudo[:m.start()] + " " + crudo[m.end():] if m else crudo


def orden(texto):
    """→ ("haz"|"ajusta", pedido) · ("estado",) · ("cupo",) · ("para",) · None"""
    crudo = re.sub(r"\s+", " ", unicodedata.normalize("NFC", nombre_bien(texto))).strip()
    t = norm(crudo)
    limpio = re.sub(r"[¿?¡!.,]", "", t).strip()
    if "gravity" not in t:
        return None
    for rx, k in ((_PARA, "para"), (_ESTADO, "estado"), (_CUPO, "cupo"), (_ABRE, "abre")):
        if rx.match(limpio):
            return (k,)
    igual = len(t) == len(crudo)                        # sin tildes combinadas raras: las posiciones coinciden
    if _OTRO.match(re.sub(r"^jarvis[\s,]+", "", limpio)):
        return None
    limpio2 = re.sub(r"^(?:jarvis |y |ahora |tambien |por favor )+", "", limpio)
    donde = _LUGAR_RX.search(t)
    if donde and re.search(r"\b(?:a|al|en|del|de|sobre|con|que)\b", donde.group(0)) and not _POST_CREA.search(limpio2) and (_AJUSTE.match(limpio2) or donde.start() < 3):
        # 12.135: «agrega dos restas al último trabajo de Antigravity», «en Antigravity cambia el título»
        p = _sin(crudo if igual else t, t)
        p = re.sub(r"(?i)^(?:(?:jarvis|y|ahora|tambi[eé]n|por favor)[\s,]+)+", "", re.sub(r"\s+", " ", p).strip()).strip(" ,:.")
        if _AJUSTE.match(norm(p)) and len(p) > 5:
            return "ajusta", p
    m = _PRE.match(t)
    if m:
        p = (crudo if igual else t)[m.end():]
        n = norm(p)
        if not _VERBO.match(n) and not _AJUSTE.match(n):
            return _amplia(crudo if igual else t, t)
    else:
        base = t.rstrip(" .!")
        m = _POST.search(base)
        if not m:
            return _amplia(crudo if igual else t, t)
        p = re.sub(r"^\s*jarvis[\s,]+", "", (crudo if igual else t)[:m.start()], flags=re.I)
        if not _VERBO.match(norm(p)):
            return _amplia(crudo if igual else t, t)
    p = p.strip(" ,:.")
    return ("ajusta" if _AJUSTE.match(norm(p)) else "haz", p) if len(p) > 5 else None


_LUGAR_RX = re.compile(rf"[\s,]*(?:\b(?:a|al|en|del|de|sobre)\s+)?(?:\b(?:el|la|ese|esa|este|esta|mi)\s+)?(?:\b(?:mism[oa]|ultim[oa]|anterior)\s+)*(?:\b(?:trabajo|proyecto|pagina|juego|archivo|programa|actividad|taller)\s+)?"
                       rf"(?:\b(?:anterior|pasad[oa])\s+)?(?:\bque\s+)?(?:\b(?:hizo|creo|hiciste|creaste|hicimos)\s+)?(?:\b(?:de|del|en|con|a|al)\s+)?\b{_N}\b[\s,:]*")
_ABRE = re.compile(rf"^(?:jarvis )?(?:abre|abreme|muestra|muestrame|ensename|quiero ver|ver)(?:me)? .*\b(?:trabajo|proyecto|pagina|juego|actividad|resultado|lo que (?:hizo|creo))\b.*\b{_N}$|^(?:jarvis )?(?:abre|muestrame) lo (?:ultimo )?(?:de|que hizo) {_N}$")


def con_archivos(pedido):
    """¿Habla de lo que subiste al chat?"""
    return bool(re.search(r"\b(?:est[aeo]s?|es[aeo]s?|mi|mis|el|la) (?:archivos?|codigo|programa|pagina|juego|proyecto|imagen(?:es)?|documentos?)\b.{0,30}(?:que (?:subi|te pase|adjunte))?|\badjunt", norm(pedido))
                and re.search(r"\b(?:este|esta|esto|estos|estas|ese|esa|esos|esas|subi|pase|adjunt\w*)\b", norm(pedido)))


# ============================================================================ 12.134: LA CONEXIÓN QUE SE QUEDA
_CON = re.compile(rf"^(?:jarvis )?(?:(?:conectate|conecta|quedate conectado|mantente conectado|deja la conexion abierta|abre (?:una |la )?(?:sesion|conexion))(?: siempre| permanentemente| de forma permanente)? (?:con|a|de) {_N}|deja {_N} conectado)(?: siempre| permanentemente| de forma permanente)?$")
_DES = re.compile(rf"^(?:jarvis )?(?:desconectate|desconecta|cierra (?:la )?(?:sesion|conexion))(?: de| con| a)? {_N}$")
_DES_CORTO = re.compile(r"^(?:jarvis )?desconectate$")
_PUENTE = re.compile(rf"^(?:jarvis )?(?:deja|permite)(?:le)? (?:que |a )?{_N}(?: que)? (?:use|usar|usarte|controle|le hable|hablar|te use|te hable|te de ordenes|darte ordenes)(?: a| con)?(?: jarvis)?$")
_SIN_PUENTE = re.compile(rf"^(?:jarvis )?(?:no (?:dejes|permitas) que {_N} (?:use a jarvis|te use|te hable|te de ordenes)|quita a jarvis de {_N})$")
_CLITICO = re.compile(r"^(?:ponle|agregale|anadele|quitale|cambiale|corrigele|arreglale|hazle|hazl[oa] mas|que (?:sea|tenga|quede|funcione|se vea))\b")
_COSA = re.compile(r"\b(?:titulos?|color(?:es)?|fondo|boton(?:es)?|sonidos?|letras?|pagina|juego|preguntas?|nivel(?:es)?|textos?|imagen(?:es)?|dibujos?|menu|puntajes?|puntos|cronometro|animacion(?:es)?|tamano|respuestas?|instrucciones|index|programa|codigo|restas?|multiplicaciones|divisiones|operaciones|fracciones|ejercicios?|problemas?|ejemplos?|opciones|enunciados?|palabras?|tablas?|graficos?|videos?|enlaces?|cartas?|casillas?|jugadores?|vidas?)\b")
_AJENO = re.compile(r"\b(?:volumen|brillo|musica|cancion|temporizador|alarma|recordatorio|notas?|agenda|lista|microfono|fondo de pantalla|quiz|taller|word|excel|presentacion|diapositivas?|correo|voz|tareas?|curso|estudiantes?)\b")


def orden_sesion(texto, fija=False, cerca=False):
    """→ "conecta" · "desconecta" · "puente" · "sin_puente" · ("ajusta", pedido) · None.
    fija: hay conexión puesta. cerca: lo último de lo que hablaron fue un trabajo de Antigravity; solo así un cambio sin nombrarlo es para él
    (12.135: aunque no hayas puesto la conexión)."""
    crudo = re.sub(r"\s+", " ", unicodedata.normalize("NFC", nombre_bien(texto))).strip()
    t = re.sub(r"[¿?¡!.,]", "", norm(crudo)).strip()
    for rx, k in ((_CON, "conecta"), (_DES, "desconecta"), (_PUENTE, "puente"), (_SIN_PUENTE, "sin_puente")):
        if rx.match(t):
            return k
    if fija and _DES_CORTO.match(t):
        return "desconecta"
    if not cerca or "gravity" in t or len(t) > 600 or crudo.endswith("?"):
        return None
    n = re.sub(r"^(?:jarvis |y |ahora |tambien |y ahora |mejor )+", "", t)
    if _CLITICO.match(n) or _AJUSTE.match(re.sub(r"^mejora\b", "cambia", n)) and _COSA.search(n) and not _AJENO.search(n):
        p = re.sub(r"(?i)^(?:(?:jarvis|y|ahora|tambi[eé]n|mejor)[\s,]+)+", "", crudo).strip(" ,.")
        return ("ajusta", p) if len(p) > 5 else None
    return None


def comando_sesion(exe, ver=(0, 0, 0), conversacion=""):
    """El mismo modo y los mismos permisos que un trabajo suelto, pero atendiendo un pedido tras otro."""
    c = comando(exe, "", ver, conversacion)
    i = c.index("--print-timeout")
    del c[i:i + 2]                                      # el tiempo de cada pedido lo cuida Jarvis
    return [c[0], "--input-format", "stream-json", *c[3:]]


def linea_pedido(txt):
    return (json.dumps({"event": "user", "message": {"content": txt}}, ensure_ascii=False) + "\n").encode("utf-8")


def definitiva(why):
    """¿Esa falla no se arregla abriendo otra vez?"""
    return any(x in why for x in ("cupo", "suspendido", "versión de Antigravity es vieja"))


def config_mcp(texto, entrada):
    """El archivo de conectores de Antigravity con Jarvis puesto (o quitado, si entrada es None) y lo demás igual. Lanza ValueError si no se entiende."""
    d = json.loads(texto) if str(texto or "").strip() else {}
    if not isinstance(d, dict) or not isinstance(d.get("mcpServers", {}), dict):
        raise ValueError("no es una lista de conectores")
    s = dict(d.get("mcpServers") or {})
    if entrada is None:
        s.pop("jarvis", None)
    else:
        s["jarvis"] = {**(s.get("jarvis") if isinstance(s.get("jarvis"), dict) else {}), **entrada}
    return json.dumps({**d, "mcpServers": s}, ensure_ascii=False, indent=2) + "\n"


# ============================================================================ CÓMO SE ABRE
def buscar_exe(which, existe=os.path.isfile, env=os.environ, win=os.name == "nt"):
    """El programa oficial donde lo dejan sus instaladores. En Windows solo un .exe (un .cmd interpretaría lo que se le escribe)."""
    cand = []
    if win:
        la = env.get("LOCALAPPDATA") or ""
        if la:
            cand = [os.path.join(la, "agy", "bin", "agy.exe"), os.path.join(la, "Microsoft", "WinGet", "Links", "agy.exe")]
    else:
        cand = [os.path.join(os.path.expanduser("~"), ".local", "bin", "agy")]
    for c in cand:
        if existe(c):
            return c
    w = which("agy") or ""
    if w and os.path.isabs(w) and (not win or w.lower().endswith(".exe")) and os.path.normcase(os.path.dirname(w)) != os.path.normcase(os.getcwd()):
        return w
    return ""


def version(txt):
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", str(txt or ""))
    return tuple(int(x or 0) for x in m.groups()) if m else (0, 0, 0)


def comando(exe, prompt, ver=(0, 0, 0), conversacion=""):
    c = [exe, "-p", prompt, "--mode", "accept-edits", "--sandbox", "--output-format", "stream-json", "--print-timeout", f"{MAX_SEG // 60}m", "--disable-slash-commands"]
    if ver >= (1, 6, 0):
        c.append("--no-server")                         # así, al pararlo, se para de verdad
    if conversacion and re.fullmatch(r"[A-Za-z0-9_-]{6,80}", conversacion):
        c += ["--conversation", conversacion]
    return c


def entorno(env):
    """Sin las claves que haya en el equipo: Antigravity usa la sesión que tú iniciaste."""
    return {k: v for k, v in env.items() if not re.search(r"(?i)api_?key|token|secret|passw|credential", k)}


_CONTRATO = ("La animación se convierte sola en video .mp4: Jarvis la filma cuadro por cuadro y le pone la voz, los subtítulos y la música. Por eso no necesitas ninguna herramienta de video: no digas que no puedes hacer "
             "videos ni expliques cómo grabar la pantalla. Cumple esto:\n"
             "- index.html es la animación completa: ocupa toda la ventana en 16:9 (1280x720), sin barras de desplazamiento, y empieza sola al abrir. Sin botones, controles ni textos de «haz clic».\n"
             "- Todo en esa carpeta y sin internet: HTML, CSS, SVG o canvas propios. El movimiento, con requestAnimationFrame (usa el tiempo que recibe, no cuentes cuadros) o con animaciones de CSS.\n"
             "- En el código pon window.DURACION = los segundos que dura (entre 15 y 90, o lo que pida).\n"
             "- guion.json, con esta forma: {\"duracion\": 40, \"musica\": \"calma\", \"escenas\": [{\"inicio\": 0, \"fin\": 7, \"texto\": \"Lo que dice la voz\"}]}. Los tiempos en segundos coinciden con lo que se ve, sin pisarse; "
             "unas 2 palabras por segundo, en español de Colombia. musica: alegre, calma, epica, misterio, suspenso, triste, o vacía.\n"
             "- No escribas la narración en pantalla (los subtítulos los pone Jarvis): solo títulos y rótulos cortos y grandes. No pongas sonido en la página.\n"
             "- Hazla bonita y con movimiento todo el tiempo: varias escenas con transiciones, fondos con profundidad, personajes u objetos dibujados con detalle, luces, partículas, cámara que se acerca. Nada de figuras sueltas sobre un fondo liso.\n")


def prompt(pedido, archivos=(), ajuste=False, video=False):
    if ajuste and video:
        return (f"Cambio que pide el usuario sobre la animación de esta carpeta: «{pedido}». Haz solo ese cambio y conserva lo demás. No puedes ejecutar comandos.\n" + _CONTRATO +
                "Al final di en dos frases, en español, qué cambiaste. No hables de archivos.")
    if video:
        return (f"Video que pide un docente de Colombia: «{pedido}».\n" + (f"En esta carpeta están sus archivos: {', '.join(archivos)}.\n" if archivos else "") +
                "Trabaja solo dentro de la carpeta actual. No puedes ejecutar comandos ni instalar nada: entrega archivos ya terminados y revísalos leyéndolos.\n" + _CONTRATO +
                "No inventes datos de personas ni pidas claves. Los datos de la clase, correctos.\nAl final di en dos frases, en español, de qué trata el video. No hables de archivos.")
    if ajuste:
        return (f"Cambio que pide el usuario sobre lo que hiciste en esta carpeta: «{pedido}». Haz solo ese cambio y conserva lo demás. No puedes ejecutar comandos. "
                "Al final di en dos frases, en español, qué cambiaste.")
    return (f"Trabajo que pide un docente de Colombia: «{pedido}».\n" + (f"En esta carpeta están sus archivos: {', '.join(archivos)}.\n" if archivos else "") +
            "Condiciones:\n- Trabaja solo dentro de la carpeta actual y deja ahí todos los archivos.\n"
            "- No puedes ejecutar comandos ni instalar nada: entrega archivos ya terminados y revísalos leyéndolos.\n"
            "- Si es una página, un juego o una herramienta interactiva: que abra con doble clic en index.html, sin internet ni librerías externas, que se vea bien en proyector y en celular, y con los textos en español.\n" +
            "- Si es un programa, incluye un LEEME.txt corto que diga cómo se usa.\n"
            "- No inventes datos de personas ni pidas claves.\n"
            "Al final di en dos o tres frases sencillas, en español, qué hiciste y qué archivo hay que abrir.")


# ============================================================================ LO QUE VA DICIENDO
class Marcha:
    """Lee los avisos de Antigravity, una línea JSON a la vez."""
    def __init__(self):
        self.conv, self.permiso, self.paso, self.res, self.negado = "", "", "", None, []

    def linea(self, s):
        """→ True si algo cambió para mostrar."""
        try:
            d = json.loads(s)
        except ValueError:
            return False
        if not isinstance(d, dict):
            return False
        ev = d.get("event")
        x = d.get(ev) if isinstance(d.get(ev), dict) else d
        self.conv = str(x.get("conversation_id") or d.get("conversation_id") or self.conv)
        if ev == "init":
            self.permiso = str(x.get("permission_mode") or "")
            return self._pon("Leyendo el encargo")
        if ev == "step_update":
            k = x.get("step_type")
            if k == "tool":
                return self._pon(self._tool(x))
            if k == "agent_response" and x.get("state") == "ACTIVE":
                return self._pon("Pensando")
            return False
        if ev == "result":
            self.res = x
            self.negado = [str(a.get("display_name") or a.get("action") or "") for a in x.get("denied_actions") or [] if isinstance(a, dict)]
            return True
        return False

    def _pon(self, t):
        cambia, self.paso = t != self.paso, t
        return cambia

    @staticmethod
    def _tool(x):
        i = x.get("tool_info") if isinstance(x.get("tool_info"), dict) else {}
        n = norm(x.get("tool_name") or i.get("name"))
        p = i.get("parameters") if isinstance(i.get("parameters"), dict) else {}
        f = next((os.path.basename(str(v).replace("\\", "/")) for k, v in p.items() if isinstance(v, str) and re.search(r"(?i)path|file", k) and v), "")[:40]
        if "image" in n:
            return "Creando la imagen"
        if re.search(r"write|edit|replace|create|patch", n):
            return f"Escribiendo {f or 'un archivo'}"
        if re.search(r"view|read|list|grep|search|find", n):
            return f"Revisando {f or 'los archivos'}"
        return "Trabajando"


def falla(res, codigo, err):
    """Por qué no salió, en palabras sencillas. "" si salió bien."""
    e = str((res or {}).get("error") or "") + " " + str(err or "")
    st = str((res or {}).get("status") or "")
    if res and st == "SUCCESS" and not codigo:
        return ""
    n = norm(e)
    if re.search(r"authenticat|not signed in|login|unauthorized|\b401\b", n):
        return "no has entrado con tu cuenta. Abre PowerShell, escribe agy, entra con Google y vuelve a pedírmelo"
    if re.search(r"quota|rate limit|resource exhausted|\b429\b", n):
        m = re.search(r"(?i)reset[^.\n]{0,80}", e)
        return "se acabó tu cupo de Antigravity" + (f" ({m.group(0).strip()})" if m else "") + ". Prueba más tarde"
    if re.search(r"terms of service|suspended|service has been disabled", n):
        return "Google tiene suspendido Antigravity en tu cuenta. Revísalo en la aplicación de Antigravity"
    if re.search(r"unknown flag|flag provided|unknown command", n):
        return "tu versión de Antigravity es vieja. En PowerShell escribe agy update"
    corto = re.sub(r"\s+", " ", e).strip()[:180]
    return f"Antigravity se detuvo ({corto or st or f'código {codigo}'})"


def cupo(txt):
    """Lo que queda, de la respuesta de «agy usage --json». → frase o "" si no se entiende."""
    out = []

    def mira(x, nombre=""):
        if isinstance(x, dict):
            n = str(x.get("display_name") or x.get("name") or x.get("label") or nombre)
            if isinstance(x.get("remaining_fraction"), (int, float)):
                v = {"weekly": "esta semana", "5h": "en estas 5 horas", "daily": "hoy"}.get(str(x.get("window")), str(x.get("window") or ""))
                out.append(f"{nombre or n}: {round(100 * x['remaining_fraction'])} % {v}".strip())
            for v in x.values():
                if isinstance(v, (dict, list)):
                    mira(v, n)
        elif isinstance(x, list):
            for v in x:
                mira(v, nombre)
    try:
        mira(json.loads(txt))
    except (ValueError, TypeError):
        return ""
    return "; ".join(dict.fromkeys(out))[:500]


def archivos(carpeta, limite=300):
    out = []
    for d, subs, fs in os.walk(carpeta):
        subs[:] = [s for s in subs if s not in _SALTA and not s.startswith(".")]
        for f in fs:
            p = os.path.join(d, f)
            if not f.startswith(".") and not os.path.islink(p):
                out.append(p)
        if len(out) >= limite:
            break
    return sorted(out)[:limite]


_VIDEO = re.compile(r"\b(?:videos?|clips?|peliculas?|cortos?|cortometrajes?|animacion(?:es)?|documental(?:es)?|mp4)\b")


def es_video(pedido):
    """12.152: ¿lo que se pide es un video?"""
    return bool(_VIDEO.search(norm(pedido)[:90])) and not re.search(r"\b(?:juego|quiz)\b", norm(pedido)[:60])


def principal(rutas, video=False):
    """Lo que se abre: nunca un programa, solo páginas, documentos, imágenes, videos y audios. video: si pidió un video, primero el video."""
    r = [p for p in rutas if p.lower().endswith(SE_ABRE)]
    if video and any(p.lower().endswith((".mp4", ".webm", ".mov")) for p in r):
        return max((p for p in r if p.lower().endswith((".mp4", ".webm", ".mov"))), key=lambda p: (os.path.getmtime(p) if os.path.exists(p) else 0, p))
    return min(r, key=lambda p: (os.path.basename(p).lower() != "index.html", not p.lower().endswith((".html", ".htm")), SE_ABRE.index(os.path.splitext(p)[1].lower()), p.count(os.sep), p)) if r else ""
