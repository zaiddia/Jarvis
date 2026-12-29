"""12.154 (lógica pura): cómo pide la gente las cosas de todos los días, sin gastar IA ni esperar.

«Se me fueron 12 mil en el bus», «está muy duro, bájale», «mañana a las seis tengo que estar despierto», «en qué se me está yendo la plata». Cada forma se
pasa a la orden de Jarvis que ya existe. Solo se prueba cuando ninguna regla reconoció la frase; si aquí tampoco calza, sigue la IA como siempre.
"""
import re
import unicodedata

_NUM = {"una": 1, "un": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12}
_H = r"(\d{1,2}(?::\d{2})?|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)(?: y (media|cuarto))?(?: (?:de la )?(manana|tarde|noche|am|pm))?"
_PLATA = r"((?:como |unos |unas |casi )?\$?\d[\d.,]*(?: ?(?:mil|lucas|barras|luquitas|k|pesos))?)"
_DIA = r"(hoy|manana|pasado manana|el (?:lunes|martes|miercoles|jueves|viernes|sabado|domingo)|esta (?:tarde|noche))"
_OYE = re.compile(r"^(?:(?:jarvis|oye|oiga|ey|hey|mira|bueno|pues|uy|ay|porfa|por favor|parce|hermano|es que|resulta que|fijate que|vea|hola)\s+)+(?=\S)")
_FIN = re.compile(r"\s+(?:porfa|por favor|pues|parce|hermano|gracias|jarvis|si o si|que no se me (?:olvide|pase)|no me dejes olvidar(?:lo)?|ya mismo|rapidito)$")
_CAT = {"bus": "transporte", "taxi": "transporte", "uber": "transporte", "didi": "transporte", "super": "mercado", "d1": "mercado", "ara": "mercado", "exito": "mercado"}


def hora(m1, media, parte):
    s = str(_NUM.get(m1, m1))
    if media and ":" not in s:
        s += ":30" if media == "media" else ":15"
    return s + ({"manana": " de la mañana", "tarde": " de la tarde", "noche": " de la noche", "am": " am", "pm": " pm"}.get(parte or "", ""))


def _plata(s):
    s = re.sub(r"^(?:como|unos|unas|casi) ", "", s.strip())
    return re.sub(r" ?(?:lucas|barras|luquitas|k)$", " mil", s)


def _que(s):
    return _CAT.get(re.sub(r"^(?:el|la|los|las|un|una|unos|unas) ", "", s.strip()), re.sub(r"^(?:el|la|los|las|un|una|unos|unas) ", "", s.strip()))


def _rec(dia, h, que):
    d = {"hoy": "hoy", "manana": "mañana", "pasado manana": "pasado mañana", "esta tarde": "hoy", "esta noche": "hoy"}.get(dia or "", dia or "hoy")
    if not h:
        h = {"esta tarde": "3 de la tarde", "esta noche": "7 de la noche", "hoy": "", None: ""}.get(dia, "7 de la mañana")
    return f"recuérdame {d}" + (f" a las {h}" if h else "") + f" {que}"


def _dias(m):
    return m.group(1)


R = []


def _r(rx):
    c = re.compile(rf"^(?:{rx})$")

    def deco(fn):
        R.append((c, fn if callable(fn) else (lambda m, s=fn: s)))
        return fn
    return deco


def _f(rx, orden):
    _r(rx)(orden)


# ---------------------------------------------------------------- volumen, brillo y sonido
_f(r"(?:esta |suena |se oye )?(?:muy |demasiado |re )(?:duro|alto|fuerte|bullosa?|ruidoso)(?: (?:la musica|el volumen|eso|el sonido))?(?: (?:bajale|baja(?:lo|la)?|bajalo un poco|bajale un poco))?", "baja el volumen")
_f(r"(?:no (?:se )?(?:oye|escucha|oigo|escucho)(?: (?:bien|nada|casi nada|muy bien))?|(?:esta |suena |se oye )?(?:muy |demasiado )(?:bajo|pasito|suave)(?: (?:el volumen|la musica|el sonido))?)(?: (?:subele|sube(?:lo|la)?)(?: un poco| un poquito)?)?", "sube el volumen")
_f(r"(?:sube|subi)le (?:un (?:poco|poquito|toque|pelin)|mas|otro poco|otro poquito)?(?: ?(?:mas )?(?:al|a) (?:volumen|la musica|sonido|eso))?|mas (?:duro|alto|volumen)", "sube el volumen")
_f(r"(?:baja|baje)le (?:un (?:poco|poquito|toque|pelin)|mas|otro poco|otro poquito)?(?: ?(?:mas )?(?:al|a) (?:volumen|la musica|sonido|eso))?|mas (?:pasito|bajito|suave)|menos volumen", "baja el volumen")
_f(r"quita(?:le)? el (?:sonido|volumen|audio)(?: (?:a todo|del todo|al (?:pc|computador)))?|(?:deja|pon)(?:lo)? (?:todo )?(?:en silencio|mudo|sin sonido)|que no suene nada", "silencio")
_f(r"(?:la pantalla (?:esta|se ve) (?:muy |demasiado )?(?:oscura|apagada|bajita)|no veo (?:bien )?la pantalla|(?:sube|subi)le (?:un poco |un poquito )?(?:al|el) brillo)(?: subele.*)?", "brillo al 90")
_f(r"(?:la pantalla (?:esta|se ve) (?:muy |demasiado )?(?:brillante|clara|fuerte)|(?:me )?(?:arden|duelen|molestan) los ojos(?: (?:con|de) la pantalla)?|esta pantalla (?:encandila|me encandila)|(?:baja|baje)le (?:un poco |un poquito )?(?:al|el) brillo)(?: bajale.*)?", "brillo al 40")


# ---------------------------------------------------------------- música
@_r(r"(?:quiero|quisiera|me gustaria|tengo ganas de|antojo de) (?:oir|escuchar) (?:algo de |un poco de |musica de |unas canciones de )?(.+)")
def _musica(m):
    q = m.group(1).strip()
    return "pon música" if q in ("musica", "algo", "algo de musica") else None if re.search(r"\b(?:noticia|pantalla|texto|correo|mensaje|podcast)s?\b", q) else f"pon {q} en Spotify"


_f(r"(?:quita|apaga|para|deten) (?:esa |la )?(?:musica|cancion)|(?:ya )?no quiero (?:mas )?musica", "pausa la música")
_f(r"(?:esta|esa) (?:cancion|musica) (?:no me gusta|esta fea|es muy fea)|(?:otra|cambia(?:la)?(?: de)?(?: esa| la| esta)?) (?:cancion|musica)|pasa(?:la)?(?: la| esa| esta)? cancion|quita esa y pon otra", "siguiente canción")


# ---------------------------------------------------------------- plata
@_r(rf"(?:se me fueron|gaste|me gaste|pague|solte|me costo|me salio en|me cobraron|deje|se fueron|me sacaron) {_PLATA} (?:en|por|de|del|para) (.+?)(?: (?:hoy|ayer|esta semana|este mes))?")
def _gasto(m):
    return f"gasté {_plata(m.group(1))} en {_que(m.group(2))}"


@_r(rf"(?:lo |la )?(?:del?|de la|de los) (?:el |la )?(.+?) (?:de )?(hoy |ayer |esta manana |anoche )?(?:fueron|fue|me costo|costo|salio en|me salio en|valio) {_PLATA}")
def _gasto2(m):
    return f"gasté {_plata(m.group(3))} en {_que(m.group(1))}"


@_r(rf"(?:me (?:tome|comi|compre|pedi|lleve)|compre|almorce|desayune|tanquee)(?: (?:un|una|unos|unas|el|la|los|las))?(?: (.+?))? (?:de|por|en|a) {_PLATA}")
def _gasto3(m):
    return f"gasté {_plata(m.group(2))} en {_que(m.group(1) or 'comida')}" if re.search(r"mil|lucas|barras|k$|pesos|\d{4}|\d\.\d{3}", m.group(2)) else None


_f(r"(?:en )?que se me (?:esta yendo|va|ha ido|fue|esta llendo) (?:toda )?la plata(?: (?:este|en el) mes)?|(?:adonde|donde|para donde) se (?:me )?(?:va|fue|esta yendo) (?:toda )?(?:la|mi) plata(?: este mes)?", "resumen del mes")


@_r(r"cuanta? (?:plata|dinero) (?:he gastado|gaste|llevo gastad[ao]|se me ha ido|llevo)(?: (?:en|de) (.+?))?(?: (?:este mes|en el mes))?")
def _cuanto(m):
    return "cuánto he gastado este mes" if not m.group(1) else f"cuánto he gastado en {_que(m.group(1))}"


@_r(rf"(?:no )?(?:quiero|quisiera|puedo|voy a) gastar(?:me)? (?:maximo|como mucho|mas de|hasta|solo|solamente)? ?{_PLATA} (?:en|de) (.+?)(?: (?:al|por|cada|este) mes| mensuales)?")
def _presu(m):
    return f"mi presupuesto de {_que(m.group(2))} es de {_plata(m.group(1))}"


@_r(r"(?:(?:todos los|cada) mes(?:es)? )?(?:tengo que|me toca|debo|hay que) pagar (?:el |la |los |las )?(.+?) (?:el|los|cada) (?:dia )?(\d{1,2})(?: de cada mes| todos los meses| cada mes)?(?: .*)?")
def _pago(m):
    return f"recuérdame pagar {m.group(1)} el {m.group(2)} de cada mes"


@_r(r"ya (?:le )?(?:pague|cancele) (?:lo |el recibo |la factura )?(?:de |del )?(?:la |el |los |las )?(.+)")
def _pagado(m):
    return f"ya pagué {m.group(1)}"


@_r(rf"entre (\d+|{'|'.join(_NUM)}) (?:como|cuanto) (?:dividimos|partimos|pagamos|nos toca|toca)(?: (?:de )?(?:una |la )?cuenta)?(?: de)? {_PLATA}( con (?:la )?propina)?|"
    rf"(?:somos|eramos|fuimos) (\d+|{'|'.join(_NUM)}) y la cuenta (?:fue|es|salio|dio)(?: de| en| por)? {_PLATA}( con (?:la )?propina)?(?: (?:cuanto|como) .*)?")
def _divide(m):
    g = [x for x in m.groups() if x is not None]
    n = _NUM.get(g[0], g[0])
    return f"divide una cuenta de {_plata(g[1])} entre {n}" + (" con propina" if len(g) > 2 else "")


# ---------------------------------------------------------------- recordar
@_r(rf"(?:no me dejes|no vaya a) olvidar(?:me)?(?: de)?(?: que)?(?: {_DIA})?(?: a las? {_H})?(?: temprano)?(?: (?:tengo que|debo|toca|hay que))? (.+?)(?: {_DIA})?(?: a las? {_H})?(?: temprano)?")
def _olvido(m):
    d, h = m.group(1) or m.group(6), hora(*m.group(2, 3, 4)) if m.group(2) else hora(*m.group(7, 8, 9)) if m.group(7) else ""
    return _rec(d or ("hoy" if h else "manana"), h, m.group(5)) if d or h else None


@_r(r"(?:acuerdame|recuerdame|avisame|dime) (?:en|dentro de) (?:un (?:ratico|ratito|rato|momentico)|unos minutos)(?: (?:de|que|para))?(?: (?:tengo que|debo))? (.+)")
def _rato(m):
    return f"recuérdame en 20 minutos {m.group(1)}"


@_r(rf"(?:{_DIA} )?(?:a las? {_H} )?(?:tengo que|necesito|debo|quiero|me toca) (?:estar (?:despiert[oa]|levantad[oa]|en pie)|levantarme|despertarme|madrugar)(?: {_DIA})?(?: a las? {_H})?")
def _despierta(m):
    h = hora(*m.group(2, 3, 4)) if m.group(2) else hora(*m.group(6, 7, 8)) if m.group(6) else ""
    return f"despiértame a las {h + ('' if 'de la' in h or 'm' in h[-2:] else ' de la mañana')}" if h else None


@_r(rf"(?:tengo que|debo|me toca|me mandaron(?: a)?|me recetaron) tomar(?:me)? (?:la |el |las |los |una |un )?(.+?) a las? {_H}(?: y (?:a las? )?(?:{_H}|de la noche|en la noche|por la noche))?")
def _pasta(m):
    a = hora(*m.group(2, 3, 4))
    if m.group(5):
        a += f" y a las {hora(*m.group(5, 6, 7))}"
    elif re.search(r" y (?:de|en|por) la noche$", m.group(0)):
        a += f" y a las {_NUM.get(m.group(2), m.group(2))} de la noche"
    return f"recuérdame tomar {m.group(1)} a las {a}"


_f(r"que (?:pastas|pastillas|remedios|medicinas|medicamentos|drogas) (?:me tocan|tengo que tomar(?:me)?|me toca tomar|debo tomar|me tomo)(?: hoy| ahora)?", "qué medicamentos tengo hoy")
# ---------------------------------------------------------------- agenda y listas
_f(r"(?:que (?:cosas )?(?:tengo|hay) (?:pendientes?|para hacer|por hacer)|que me toca(?: hacer)?|como (?:tengo|esta|viene|pinta) (?:el |mi )?dia|tengo algo) ?(?:para |de )?hoy|como (?:tengo|esta) (?:el|mi) dia(?: de hoy)?|que me espera hoy", "qué tengo hoy")
_f(r"(?:tengo algo|que me toca|como (?:tengo|esta) (?:el dia de )?|que me espera|hay algo|que hay)(?: para)? ?manana", "qué tengo mañana")
_f(r"(?:como (?:tengo|esta|viene|pinta) (?:la|mi|esta) semana|que me espera (?:en |para )?(?:la|esta) semana|tengo algo esta semana)", "qué tengo esta semana")


@_r(r"(?:falta|faltan|se acabo|se acabaron|no hay|ya no hay|hay que comprar|toca comprar|hace falta|necesitamos|se nos acabo) (?:el |la |los |las )?(.+?),? (?:(?:apunta|anota|agrega|pon|mete|echa)(?:la|lo|las|los|me)?) (?:en|a) (?:lo |la lista )?(?:del?|de la) (.+)|"
    r"(?:se acabo|se acabaron|hay que comprar|toca comprar|se nos acabo) (?:el |la |los |las )?(.+)")
def _falta(m):
    q = m.group(1) or m.group(3)
    return None if len(q.split()) > 8 or re.search(r"\b(?:tiempo|clase|bateria|internet|luz|agua|espacio|memoria|tinta|paciencia|vida)\b", q) else f"agrega {q} a la lista del {m.group(2) or 'mercado'}"


_f(r"ya (?:compre|compramos|traje|hice) (?:todo )?(?:lo del|el) mercado", "vacía la lista del mercado")


@_r(r"(?:dime )?que (?:puedo cocinar|cocino|hago de (?:comer|almuerzo|comida|cena)|preparo)(?: hoy)?(?: que)? (?:tengo|con|si tengo|solo tengo) (.+)")
def _cocina(m):
    p = m.group(1).split()
    q = m.group(1) if " y " in m.group(1) or "," in m.group(1) or len(p) > 4 else ", ".join(p[:-1]) + " y " + p[-1] if len(p) > 1 else p[0]
    return "qué cocino con " + re.sub(r" y,? y ", " y ", q)


@_r(r"(?:ayudame a )?(?:planear|planea|organiza|organizar|arma) (?:que (?:vamos a )?comer|las comidas|el menu)(?: (?:de |para )?(?:la|esta) semana)(?: (?:para|somos) (\d+|" + "|".join(_NUM) + r")(?: personas)?)?")
def _menu(m):
    return "arma el menú de la semana" + (f" para {_NUM.get(m.group(1), m.group(1))} personas" if m.group(1) else "")


# ---------------------------------------------------------------- el tiempo y el computador
_f(r"como (?:esta|amanecio|va a estar) (?:el dia )?(?:afuera|alla afuera|la calle)|(?:esta|va a) (?:lloviendo|llover|haciendo sol)(?: (?:hoy|afuera))?|(?:necesito|llevo|saco) (?:el )?paraguas(?: hoy)?|hace (?:frio|calor) afuera", "cómo está el clima")
_f(r"(?:el |este )?(?:pc|computador|portatil|equipo) (?:esta|anda|va) (?:muy |re |super |demasiado )?(?:lent\w+|pegad[oa]|trabad[oa]|pesado)(?: (?:que (?:pasa|le pasa|tiene)|por que))?|(?:por que|que le pasa que) (?:esta|anda) (?:tan )?(?:lento|pesado) (?:el|este) (?:pc|computador|portatil|equipo)", "qué está poniendo lento el PC")
_f(r"cuanto (?:disco|espacio|almacenamiento|cupo) (?:me )?(?:queda|falta|hay|libre)(?: (?:libre|en el disco|en el (?:pc|computador)))?|(?:esta|ya esta) lleno el disco", "cuánto espacio tengo")
_f(r"(?:como (?:va|anda)|cuanta?(?: carga)?(?: le)? queda (?:de|a)|cuanto (?:le )?(?:queda|falta) (?:de|a)) (?:la )?(?:bateria|carga)", "cómo está la batería")
_f(r"(?:pon|deja|mete)(?:lo|la)? (?:el |al )?(?:pc |computador |portatil |equipo )?(?:en (?:modo )?)?ahorro(?: de (?:bateria|energia))?(?: .*)?|se me (?:va a )?(?:acaba|acabar|esta acabando|descarga) (?:la )?bateria", "activa el ahorro de batería")
_f(r"(?:a )?que (?:internet|red|wifi) (?:estoy (?:conectado|usando|pegado)|tengo(?: conectad[oa])?|uso)", "a qué wifi estoy conectado")
_f(r"actualiza(?:me)?(?: (?:el pc|el computador|los programas|mis programas))?(?: todo| todos)|pon(?:me)? (?:al dia|todo al dia) (?:los programas|el pc|el computador)?", "actualiza todos mis programas")
_f(r"(?:toma|saca|haz)(?:me|le)? (?:una |un )?(?:foto|pantallazo|imagen|captura|capture|screenshot)(?: (?:de|a|en) (?:la |mi )?pantalla)|(?:toma|saca|haz)(?:me)? un (?:pantallazo|capture|screenshot)", "captura de pantalla")


@_r(r"(?:necesito|quiero|me falta|ocupo|quisiera) (?:tener )?(?:el |la )?([\w+.-]+(?: [\w+.-]+)?) instalad[oa](?: en (?:el|este) (?:pc|computador))?")
def _instala(m):
    return f"instala {m.group(1).upper() if len(m.group(1)) <= 3 else m.group(1)}"


@_r(r"(?:quiero|necesito|voy a|quisiera) (?:escribir|redactar|trabajar|hacer|abrir)(?: (?:algo|un documento|una carta|una hoja|un trabajo))? en (word|excel|powerpoint|el bloc de notas|paint|canva|chrome)")
def _abre(m):
    return f"abre {m.group(1).replace('el ', '').capitalize()}"


# ---------------------------------------------------------------- estudio, comparar, descansar, saber
@_r(r"(?:cuentame|ponme|dame|necesito|quiero) (\d{1,3}) minutos (?:que voy a|para|de) (?:estudiar|estudio|trabajar|trabajo|concentrarme|leer|concentracion)(?: .*)?|(?:voy a|necesito|quiero) (?:estudiar|trabajar|concentrarme)(?: (?:por|durante|unos))? (\d{1,3}) minutos")
def _conc(m):
    return f"modo concentración {m.group(1) or m.group(2)} minutos"


_f(r"(?:ya )?no (?:quiero|voy a|necesito) (?:concentrarme|estudiar|trabajar|seguir (?:concentrad[oa]|estudiando))(?: mas| por hoy)?|ya termine de (?:estudiar|concentrarme)", "termina la concentración")


@_r(r"(?:que|cual) (?:es|sale|me conviene|es la) (?:mejor|mas|mas barato|comprar)(?: comprar)?,? (?:el |la |un |una )?(.+?) o (?:el |la |un |una )?(.+)")
def _compara(m):
    return f"compara {m.group(1).strip(' ,')} con {m.group(2)}"


_f(r"(?:necesito|quiero|me toca|deberia) (?:estirarme|descansar|un descanso|moverme|parar)(?: (?:un (?:rato|momento|poco|ratico)|tantico))?|estoy (?:muy )?(?:tieso|entumid[oa]|cansad[oa] de estar sentad[oa])|me duele (?:la espalda|el cuello)(?: de estar sentad[oa])?", "pausa activa")


@_r(r"(?:escribele|mandale|dile por correo|enviale) a (?:la |el |mi )?(coordinadora|coordinador|rectora|rector|secretaria|jefe|jefa) (?:un correo )?(?:que|diciendo que|diciendole que) (.+)")
def _correo(m):
    art = "la" if m.group(1).endswith("a") else "el"
    return f"escríbele un correo a {art} {m.group(1)} diciendo que {m.group(2)}".replace("a el ", "al ")


_f(r"(?:ensename|muestrame|dime|cuentame) (?:todo )?(?:lo que|que|que cosas) (?:sabes|puedes) hacer|(?:que|cuales) (?:son tus )?(?:habilidades|cosas) (?:tienes|sabes)|para que sirves|que sabes hacer", "abre la guía")
_f(r"(?:revisa|mira|verifica|fijate)(?: que| si)? todo (?:este|esta) (?:funcionando(?: bien)?|bien|en orden|ok)", "haz la autoprueba")


# ---------------------------------------------------------------- lo que antes hacía otra cosa (12.154)
_f(r"(?:quita|apaga|desactiva|sal de(?:l)?|quitame) (?:el )?(?:modo|tema) (?:oscuro|noche|nocturno)|(?:pon|activa) (?:todo )?(?:mas )?claro", "pon el modo claro")
_f(r"(?:quita|apaga|desactiva) (?:el )?(?:modo|tema) (?:claro|dia)", "pon el modo oscuro")
_f(r"(?:cierra|apaga|deten|calla) (?:la )?musica|cierra spotify y la musica", "pausa la música")
_f(r"(?:ponle|dale|dele|pon) play(?: (?:a eso|al video|a la musica|otra vez))?|(?:continua|sigue|reanuda|continuar) (?:con )?(?:la musica|el video|la cancion)", "reproduce la música")
_f(r"(?:para|deten|quita|apaga|calla) (?:el |ese |los )?(?:temporizador(?:es)?|conteo)", "cancela el temporizador")
_f(r"(?:pon|deja|muestra)(?:me|lo|la)? (?:el video |esto |eso |la ventana |el documento )?(?:en |a )pantalla completa|agranda (?:el video|esto|la ventana)", "pantalla completa")
_f(r"habla(?:me)? (?:mas )?(?:duro|fuerte|alto)|no te (?:oigo|escucho)(?: bien| nada)?|sube(?:le)? (?:a )?(?:tu|la) voz", "sube el volumen")
_f(r"habla(?:me)? (?:mas )?(?:pasito|bajito|suave|bajo)|baja(?:le)? (?:a )?(?:tu|la) voz", "baja el volumen")
_f(r"(?:habla|ponte|usa)(?:me)? (?:como|con|una)? ?(?:voz de )?(?:una )?(?:mujer|chica|femenina)", "voz de mujer")
_f(r"(?:habla|ponte|usa)(?:me)? (?:como|con|un)? ?(?:voz de )?(?:un )?(?:hombre|chico|masculina)", "voz de hombre")
_f(r"no me (?:escuches|oigas)(?: mas| un rato| por ahora)?|deja de (?:escucharme|oirme)|duermete|vete a dormir|(?:tomate|toma) un descanso", "descansa")
_f(r"(?:muestrame|ensename|abre|dime|cuales son|lee) (?:mis|las|los) (?:tareas|pendientes|cosas por hacer|recordatorios)(?: (?:pendientes|de hoy))?", "qué tengo pendiente")
_f(r"(?:muestrame|ensename|abre|dime|cual es|ver) (?:mi|el) horario(?: (?:de hoy|de clases))?", "qué clases tengo hoy")
_f(r"(?:guarda|guardame) (?:este|el|mi|los cambios(?: en el| del)?) ?(?:documento|archivo|trabajo|cambios)?", "guarda el archivo")
_f(r"que me (?:pongo|visto)(?: hoy)?|como me visto(?: hoy)?", "cómo está el clima")
_f(r"muestra(?:me)? (?:el (?:codigo )?qr|como conectar)(?: (?:de|del|para) (?:mi |el )?(?:celular|telefono))", "conecta el celular")


@_r(r"(?:muestrame|dime|ensename|ver|abre) las (?:notas|calificaciones|valoraciones) (?:de|del) (\d{1,2} ?-?[a-z]?\d?)")
def _notas(m):
    return f"promedio de {m.group(1).upper()}"


@_r(r"(?:que|cuales|cuantos) (?:estudiantes|alumnos|ninos|muchachos|chicos) (?:faltaron|no vinieron|no fueron|estan ausentes)(?: hoy)? (?:en|de|a) (?:el |la )?(\d{1,2} ?-?[a-z]?\d?)(?: hoy)?")
def _faltas(m):
    return f"quiénes faltaron hoy en {m.group(1).upper()}"


@_r(r"(?:busca|encuentra|ubica)(?:me)? (?:en (?:mis|los) (?:documentos|archivos|carpetas|papeles)(?: del (?:pc|computador))?) (?:el |la |los |las |un |una |lo de |algo (?:de|sobre) )?(.+)")
def _doc(m):
    return f"busca el archivo {m.group(1)}"


@_r(r"(?:busca|encuentra|donde (?:esta|deje|quedo))(?:me)? (?:la|mi) carpeta (?:de |del |de la )?(.+)")
def _carpeta(m):
    return f"busca el archivo {m.group(1)}"


@_r(r"(?:busca|encuentra|muestrame|abre)(?:me)? el correo de (?:la |el )?(.+)")
def _lee_correo(m):
    return f"lee el correo de {m.group(1)}"


@_r(r"(?:necesito|quiero|quisiera|me hace falta|ocupo|dame|regalame) (un|una) (quiz|taller|examen|evaluacion|guia|rubrica|presentacion|plan de clase|crucigrama|sopa de letras|mapa conceptual|juego)( .+)")
def _material(m):
    return f"hazme {m.group(1)} {m.group(2)}{m.group(3)}"


@_r(r"pon(?:me|le)? (?:algo|alguito|una cancion|canciones|musica|lo ultimo|un tema|temas) de ([a-z][\w .&]{1,40})")
def _artista(m):
    return None if re.search(r"\b(?:tele|televisor|television|tv|youtube)\b", m.group(1)) or re.match(r"(?:musica|canciones|fondo|estudio|relajacion|dormir|la|el|los|clase|comer|trabajo)\b", m.group(1)) else f"pon {m.group(1)} en Spotify"


@_r(r"(?:suma|sumame|cuanto suman|cuanto es la suma de) ((?:\d[\d.,]*(?: (?:mil|millones))?(?:,? (?:y |mas )?|, ))+\d?[\d.,]*(?: (?:mil|millones))?)")
def _suma(m):
    n = re.findall(r"\d+(?:[.,]\d+)*(?: (?:mil|millones))?", m.group(1))
    return "cuánto es " + " + ".join(x.strip(" ,") for x in n) if len(n) > 1 else None


_f(r"(?:selecciona|marca) todo y copi(?:alo|a|a eso|a todo)", "selecciona todo ⏵ copia eso")
_f(r"(?:selecciona|marca) todo y borr(?:alo|a|a todo)", "selecciona todo")
_f(r"(?:abre|muestrame|ver) (?:mis|las) (?:fotos|imagenes)", "abre la carpeta imágenes")
_f(r"(?:abre|crea|empieza) (?:un |una )?(?:documento|hoja|archivo de word|word) (?:nuev[oa]|en blanco)", "abre Word")
_f(r"(?:pasa|convierte|vuelve)(?:me)? (?:ese|este|el) (?:archivo|documento|word) (?:a|en) pdf", "pásalo a PDF")


@_r(r"(?:cambiate|pasate|cambia|pasa|usa|responde con|quiero usar) (?:a |con )?(?:la ia )?(?:de )?(gemini|groq|claude|chatgpt|chat gpt|gpt|ollama|nvidia|mistral|deepseek|openrouter|qwen|grok|cerebras)(?: (?:para (?:hablar|responder|conversar)|como ia))?")
def _ia(m):
    return f"cambia a la IA {m.group(1)}"


@_r(rf"cuanto me queda(?:n|ria)? si (?:me )?(?:gasto|quito|pago|saco|doy) {_PLATA} (?:de|a|y tengo) {_PLATA}|(?:si )?tengo {_PLATA} y (?:me )?(?:gasto|pago|saco) {_PLATA},? cuanto (?:me )?queda")
def _queda(m):
    a, b = (m.group(2), m.group(1)) if m.group(1) else (m.group(3), m.group(4))
    return f"cuánto es {_plata(a)} - {_plata(b)}"


def limpia(t):
    a = None
    while a != t:
        a = t
        t = _FIN.sub("", _OYE.sub("", t)).strip()
    return t


# estas dependen de lo que esté pasando (una receta, una guía, un video recién hecho, las imágenes): primero las reglas de siempre
CONTEXTO = re.compile(r"^(?:repite|que (?:me )?dijiste|que fue lo que|como dijiste|dilo|no (?:te )?(?:oi|entendi|escuche)|(?:ponle|dale|dele|pon) play|continua|sigue|reanuda|usa|cambia|pasa|convierte|vuelve|otra|quita esa|esta cancion|esa cancion|se (?:nos )?acab\w+|falta|faltan|no hay|ya no hay|que hay)\b")


def _norm(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s$.,:]|[.,:](?!\d)", " ", t)).strip()


def _tildes(orden, texto):
    """Devuelve a la orden las tildes y mayúsculas que la frase traía («manana llego» → «mañana llego», «iphone» → «iPhone»)."""
    d = {}
    for w in re.findall(r"[^\s,.;:¿?¡!]+", texto):
        d.setdefault(_norm(w), w)
    ini, *resto = orden.split(" ")
    return " ".join([ini] + [d.get(w, w) if w == _norm(w) else w for w in resto])


def traduce(texto):
    """Lo que dijo la persona → la orden de Jarvis, o None."""
    t = limpia(_norm(texto))
    if not 2 <= len(t.split()) <= 26:
        return None
    for rx, fn in R:
        m = rx.match(t)
        if m:
            o = fn(m)
            if o:
                return _tildes(o, str(texto))
    return None
