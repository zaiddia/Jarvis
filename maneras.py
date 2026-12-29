"""12.152 (lógica pura): la misma orden dicha de otra manera.

«¿me lo puedes mostrar?», «quiero que me abras el taller», «muestra me lo», «hágame un quiz», «mostrame la guía» y «ábremelo pues» son
«muéstramelo», «ábreme el taller», «hazme un quiz»… Jarvis primero busca la frase tal como la dijiste; solo si ninguna regla la reconoce
prueba con estas formas, antes de preguntarle a la IA. Lo que va después del verbo no se toca (conserva tildes y mayúsculas).
"""
import re
import unicodedata


def norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s/+:]", " ", t)).strip()


# infinitivo → (orden de tú, forma de usted / «que tú…» sin la s). Los regulares salen solos.
_IRREG = {"mostrar": ("muestra", "muestre"), "hacer": ("haz", "haga"), "poner": ("pon", "ponga"), "decir": ("di", "diga"), "cerrar": ("cierra", "cierre"),
          "encender": ("enciende", "encienda"), "reproducir": ("reproduce", "reproduzca"), "traducir": ("traduce", "traduzca"), "enviar": ("envia", "envie"),
          "recordar": ("recuerda", "recuerde"), "contar": ("cuenta", "cuente"), "empezar": ("empieza", "empiece"), "comenzar": ("comienza", "comience"),
          "convertir": ("convierte", "convierta"), "corregir": ("corrige", "corrija"), "repetir": ("repite", "repita"), "pedir": ("pide", "pida"),
          "seguir": ("sigue", "siga"), "elegir": ("elige", "elija"), "mover": ("mueve", "mueva"), "volver": ("vuelve", "vuelva"), "devolver": ("devuelve", "devuelva"),
          "resolver": ("resuelve", "resuelva"), "traer": ("trae", "traiga"), "salir": ("sal", "salga"), "ir": ("ve", "vaya"), "detener": ("deten", "detenga"),
          "dar": ("da", "de"), "construir": ("construye", "construya"), "despertar": ("despierta", "despierte"), "conectar": ("conecta", "conecte"),
          "recomendar": ("recomienda", "recomiende"), "unir": ("une", "una"), "sugerir": ("sugiere", "sugiera"), "medir": ("mide", "mida"),
          "ver": ("mira", "vea"), "proponer": ("propon", "proponga"), "leer": ("lee", "lea"), "renovar": ("renueva", "renueve")}
_REG = ("abrir subir describir escribir añadir compartir resumir imprimir comprimir responder vender esconder ensenar crear generar preparar armar elaborar realizar disenar "
        "dibujar ilustrar pintar programar buscar averiguar investigar consultar revisar analizar comparar explicar calcular graficar factorizar derivar simplificar "
        "activar desactivar apagar prender pausar parar cancelar terminar finalizar acabar iniciar arrancar lanzar bajar aumentar disminuir silenciar cambiar quitar borrar "
        "eliminar agregar guardar anotar apuntar registrar mandar pasar llevar copiar pegar mirar observar leer tomar sacar grabar transcribir doblar cortar recortar "
        "minimizar maximizar proyectar presentar ordenar organizar planear agendar avisar llamar marcar instalar desinstalar actualizar limpiar liberar bloquear "
        "desbloquear reiniciar cargar descargar exportar importar conectar desconectar calificar evaluar sortear escoger seleccionar usar utilizar mejorar arreglar "
        "ajustar completar continuar retomar ayudar probar verificar comprobar encontrar ubicar localizar enfocar ampliar acercar alejar rotar girar animar editar montar "
        "publicar redactar dictar olvidar jugar escuchar tocar colocar regalar encargar solicitar acomodar posponer aplazar tachar").split()


def _formas():
    out = {}

    def pone(f, imp, clase):
        out.setdefault(f, (imp, clase))
    for inf in dict.fromkeys(list(_IRREG) + _REG):
        inf = norm(inf)
        if inf in _IRREG:
            imp, ust = _IRREG[inf]
        elif inf.endswith("ar"):
            r = inf[:-2]
            imp = r + "a"
            ust = (r[:-1] + "qu" if r.endswith("c") else r + "u" if r.endswith("g") else r[:-1] + "c" if r.endswith("z") else r) + "e"
        else:
            r = inf[:-2]
            imp, ust = r + "e", (r[:-1] + "j" if r.endswith("g") else r) + "a"
        pone(imp, imp, "tu")
        pone(inf, imp, "inf")
        pone(ust, imp, "usted")
        pone(ust + ("s" if len(ust) > 2 else "s"), imp, "que")          # que me muestres
        pone(ust + "n", imp, "usted")                                    # muestren
        pone({"haz": "haces", "pon": "pones", "di": "dices", "sal": "sales", "ve": "vas", "deten": "detienes"}.get(imp, imp + "s"), imp, "pres")
        pone({"hacer": "hicieras", "poner": "pusieras", "decir": "dijeras", "traer": "trajeras", "traducir": "tradujeras", "reproducir": "reprodujeras", "ir": "fueras", "dar": "dieras"}.get(
            inf, inf + "as" if inf.endswith("ar") else inf[:-2] + "ieras"), imp, "que")     # que me mostraras
        pone(inf[:-1], imp, "vos")                                       # mostrá, abrí, poné
    for f in ("para", "una", "de", "vea", "ve", "sal", "cuenta", "cuentas", "marca", "copia", "nota", "vas", "da", "das"):       # también son otras palabras: solo con pronombre o envoltura
        if f in out:
            out[f] = (out[f][0], "duda")
    return out


FORMAS = _formas()
_CL = re.compile(r"^(.{2,}?)((?:me|te|se|nos|le|les)?(?:lo|la|los|las)|me|te|se|nos|le|les)$")


def verbo(w):
    """«mostrármelo» → ("muestra", "melo", "inf"); None si no es un verbo de los que uso."""
    if w in FORMAS:
        return FORMAS[w][0], "", FORMAS[w][1]
    for n in (5, 4, 3, 2):                                               # el pronombre pegado, del más largo al más corto
        if len(w) <= n + 1:
            continue
        a, c = w[:-n], w[-n:]
        if re.fullmatch(r"(?:me|te|se|nos|le|les)?(?:lo|la|los|las)|me|te|se|nos|le|les", c) and a in FORMAS and FORMAS[a][1] in ("tu", "inf", "usted", "vos", "duda"):
            return FORMAS[a][0], c, FORMAS[a][1] if FORMAS[a][1] != "duda" else "tu"
    return None


_SALUDO = re.compile(r"^(?:oye|oiga|mira(?=\s+(?:me|quiero|necesito|puedes|podrias|abre|muestra|haz|pon))|hola|ey|hey|bueno|listo|vale|ok|okay|pues|entonces|y|ahora(?: si)?|tambien|jarvis|profe|parce|hermano|amigo|a ver|ven|"
                     r"por favor|porfa|porfavor|please|de una(?: vez)?|rapido|rapidito|si|perfecto|gracias|excelente|muy bien|bien)\s+(?=\S)")
_COLA = re.compile(r"\s+(?:pues|porfa|por favor|porfavor|jarvis|gracias|si puedes|cuando puedas|si eres tan amable|de una(?: vez)?|ya mismo|ahora mismo|ahorita|rapidito|si|parce|hermano|un momento|un momentico|listo|vale|ok|quieres)$")
_PUEDE = r"(?:puedes|puede|podrias|podria|podes|podras|podra|pudieras|pudiera)"
_FAVOR = r"(?:(?:haz|haga|hagas|haces|hace|hacer|harias|haria|hagan)(?:me|nos)?|me (?:haces|hace|harias|haria)) (?:el|un) favor (?:de|y)(?: que)?"
_ENV_INF = re.compile(rf"^(?:{_FAVOR}|(?:sera (?:que )?)?{_PUEDE}(?: por favor)?|(?:es|seria|sera) posible(?: que)?|serias (?:capaz|tan amable) de|(?:yo )?(?:quiero|necesito|quisiera|me gustaria|ocupo|te pido|tengo que|toca|hay que|"
                      rf"vamos a|vas a|quieres|quisieras|me ayudas a|ayudame a|ayudeme a|me ayudarias a|intenta|trata de|procede a|puedo pedirte|como (?:hago para|puedo)))\s+(?=\S)")
_ENV_QUE = re.compile(r"^(?:(?:yo )?(?:quiero|necesito|quisiera|me gustaria|ocupo|te pido(?: el favor de)?|le pido|pido|espero|prefiero|sera|es necesario|seria bueno|solicito|te solicito) )?que\s+(?=\S)")
_AVER = re.compile(r"^(?:(?:oye|jarvis|bueno|listo|y|ahora) )*a ver (?=(?:el|la|los|las|lo que|mi|mis|ese|esa) )")
_VER = re.compile(r"^(?:(?:me )?(?:dejas|dejame|deja|dejeme|permiteme|permite|permitame) |(?:quiero|necesito|quisiera|me gustaria|(?:ya )?puedo|podemos|se puede|podria|como (?:hago para|puedo)|donde (?:lo |la )?puedo) (?:volver a )?)?ver(lo|la|los|las)?(?=\s|$)")
# con estos, «me» cambia lo que se pide: no se quita («escríbeme un poema» no es «escribe…», que teclea)
_FIJOS = {"escribe", "cuenta", "di", "lee", "explica", "da", "recuerda", "avisa", "despierta", "ensena", "ayuda", "dicta", "toca", "pide", "encarga", "responde", "regala", "manda", "envia"}
_IGUAL = [("haz", "crea", "genera"), ("pon", "coloca"), ("inicia", "empieza", "comienza"), ("termina", "finaliza"), ("busca", "encuentra"), ("quita", "elimina", "borra")]
_A = {"elabora": "haz", "realiza": "haz", "comienza": "empieza", "arranca": "inicia", "coloca": "pon", "finaliza": "termina", "acaba": "termina", "utiliza": "usa", "encuentra": "busca",
      "ubica": "busca", "localiza": "busca", "crea": "haz", "genera": "haz", "prende": "enciende", "observa": "mira", "aumenta": "sube", "disminuye": "baja", "elimina": "borra", "agenda": "agenda"}
_FIN = re.compile(r"^(?:$|aqui\b|ya\b|ahora\b|otra vez|de nuevo|por\b|en (?:la )?pantalla|rapido|completo|completa)")


def principal(texto):
    """→ (orden con el verbo en «tú», verbo, pronombres, resto) · None si no hay nada que cambiar o no es una petición."""
    pal = str(texto or "").strip().split()
    nor = [norm(w).replace(" ", "_") for w in pal]                       # «2x+3=7» es una sola palabra
    par = [(p, n) for p, n in zip(pal, nor) if n]
    if not par or len(par) > 60:
        return None
    t = " ".join(n for _, n in par)
    preg = "?" in str(texto)
    ini = 0                                                              # cuántas palabras ya se leyeron

    def quita(m):
        nonlocal ini, t
        k = len(t[:m.end()].split())
        ini += k
        t = " ".join(t.split()[k:])
    fin = len(par)
    while True:
        m = _COLA.search(t)
        if not m or not t[:m.start()].strip():
            break
        fin -= len(m.group(0).split())
        t = t[:m.start()]
    if (m := _AVER.match(t)):                                            # «a ver el video»
        quita(m)
        r = " ".join(p for p, _ in par[ini:fin]).strip(" ?¿")
        return (f"muestrame {r}", "muestra", "me", r)
    while (m := _SALUDO.match(t)):
        quita(m)
    env, clit, que = False, "", False
    v = _VER.match(t)
    if v and (v.group(1) or t.split()[len(v.group(0).split()):] or v.group(0).strip() != "ver"):
        resto = par[ini + len(v.group(0).split()):fin]
        if not resto and not v.group(1):
            return ("muestramelo", "muestra", "melo", "") if v.group(0).strip() != "ver" else None
        c = "me" + (v.group(1) or "")
        r = " ".join(p for p, _ in resto).rstrip(" ?")
        return (f"muestra{c} {r}".strip(), "muestra", c, r)
    for _ in range(7):                                                   # «será que me puedes hacer el favor de…»
        if (m := re.match(r"^(?:por favor|porfa|porfavor)\s+(?=\S)", t)):
            quita(m)
        elif (m := _ENV_QUE.match(t)):
            quita(m)
            env = que = True
            if t.startswith("no "):
                return None
        elif (m := re.match(r"^((?:me|te|se|nos)(?:lo|la|los|las)|(?:me|te|se|nos|le|les)?\s?(?:lo|la|los|las)?)\s+(?=\S)", t)) and m.group(1) and _sigue(t[m.end():]):
            clit += m.group(1).replace(" ", "")
            quita(m)
        elif (m := _ENV_INF.match(t)):
            env, que = True, bool(re.search(r"\by $|\bque $", m.group(0)))      # «el favor de abrir…» · «el favor y me muestras…»
            quita(m)
        else:
            break
    if not t:
        return None
    w = t.split()[0]
    x = verbo(w)
    if not x:
        return None
    imp, c, clase = x
    if clase == "que" and not que or clase in ("pres", "duda") and not (env or clit or (preg and clase == "pres")) or que and clase not in ("que", "usted", "pres"):
        return None
    if que and w == "mires":
        imp = "mira"
    ini += 1
    c = clit + c
    resto = par[ini:fin]
    rn = [n for _, n in resto]
    if not c and rn:                                                     # «muestra me lo», «abre lo», «haz me un quiz»
        if re.fullmatch(r"(?:me|nos|se)(?:lo|la|los|las)", rn[0]):
            c, resto = rn[0], resto[1:]
        elif rn[0] in ("me", "nos", "te", "le", "les"):
            c, resto = rn[0], resto[1:]
            if resto and resto[0][1] in ("lo", "la", "los", "las") and _FIN.match(" ".join(n for _, n in resto[1:])):
                c, resto = c + resto[0][1], resto[1:]
        elif rn[0] in ("lo", "la", "los", "las") and _FIN.match(" ".join(rn[1:])):
            c, resto = rn[0], resto[1:]
    r = " ".join(p for p, _ in resto).rstrip(" ?")
    return (f"{imp}{c} {r}".strip(), imp, c, r)


def _sigue(t):
    """¿Tras los pronombres viene un verbo o una envoltura? («la luz» no; «lo abres» sí)"""
    if _ENV_INF.match(t) or re.match(r"^(?:puedes|podrias|haces|hace|harias|ayudas)\b", t):
        return True
    x = verbo((t.split() or [""])[0])
    return bool(x) and x[2] in ("pres", "que", "usted", "duda", "tu")


# con estos el «me» sobra siempre: primero sin él, o una regla general («cierra…» → cerrar un programa) se la lleva antes que la suya
_SOBRA = {"cierra", "pon", "quita", "abre", "activa", "desactiva", "baja", "sube", "resuelve", "apaga", "enciende", "prende", "cancela", "borra", "para", "pausa", "termina"}


def sin_me(p):
    """La orden y, si el «me» sobra, la misma sin él."""
    frase, imp, c, resto = p
    if c not in ("me", "nos") or imp in _FIJOS or not resto:
        return [frase]
    return [f"{imp} {resto}", frase] if imp in _SOBRA else [frase, f"{imp} {resto}"]


def variantes(texto, tope=5):
    """Las formas que vale la pena probar, de la más parecida a la más distinta. [] si la frase ya es una orden directa o no es una orden."""
    p = principal(texto)
    if not p:
        return []
    frase, imp, c, resto = p
    out = sin_me(p)
    if not c and resto and imp in ("haz", "muestra", "crea", "busca", "arma", "prepara", "genera"):
        out.append(f"{imp}me {resto}")
    if imp in _A and resto:
        out.append(f"{_A[imp]}{'me' if c == 'me' else ''} {resto}")
        if c == "me":
            out.append(f"{_A[imp]} {resto}")
    elif imp == "haz" and resto:
        out += [f"crea{'me' if c == 'me' else ''} {resto}", f"crea {resto}"]
    yo = norm(texto)
    vistos, fin = {yo}, []
    for o in out:
        n = norm(o)
        if n not in vistos:
            vistos.add(n)
            fin.append(o)
    return fin[:tope]


__all__ = ["norm", "verbo", "principal", "sin_me", "variantes", "FORMAS"]
