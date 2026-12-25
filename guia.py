"""Guía de lo que Jarvis sabe hacer (12.16): grupos con ejemplos, búsqueda y «¿qué puedes hacer con …?». Lógica pura."""
import functools
import re
import unicodedata

CATEGORIES = [
    ("colegio", "Colegio y clases", "🎓"), ("material", "Material y documentos", "📄"), ("pc", "El PC y las ventanas", "🖥"),
    ("dia", "Mi día", "📅"), ("dinero", "Dinero", "💰"), ("info", "Información y web", "🌐"), ("comunica", "Mensajes y celular", "💬"),
    ("casa", "Casa y música", "🏠"), ("jarvis", "Jarvis mismo", "⚙"),
]
# Palabras del nombre del grupo → categoría (el primero que coincide)
_RULES = [
    ("dinero", r"gasto|pago|dolar|cripto|presupuesto|suscrip|recibo|cuentas"),
    ("dia", r"vencim|medicam|cita|cumple|menu|viaje|mi dia|recordatorio|temporizador|rutina|lista|personal|calendario|diario|concentraci"),
    ("material", r"documento|material|boletin|presentacion|excel|generador|audio|word"),
    ("colegio", r"aula|clase|salon|recuperac|escolar|revisar trabajo|tablero|matemat|dictado|codigo"),
    ("pc", r"pc|ventana|pesta|program|mantenim|energia|navegador|pantalla|aplicacion|leer en voz|vision|medico"),
    ("info", r"web|busca|clima|noticia|sismo|internet|instante|videos y busquedas"),
    ("comunica", r"mensaj|telegram|celular|correo|whatsapp|famil"),
    ("casa", r"casa|musica|spotify|audio y musica|radio"),
]
EXTRA = [
    ("Jarvis entiende mejor 2 (12.86)", ["cara o sello", "¿qué materias tengo mañana?", "¿qué alarmas tengo?"]),
    ("Humaniza tus textos (12.85)", ["humaniza este texto: Por medio de la presente nos permitimos informarles que mañana no hay clase."]),
    ("Jarvis entiende mejor (12.83)", ["¿cuántos días faltan para vacaciones?", "¿qué es el clima organizacional?"]),
    ("Respuestas con dibujo y dictado limpio (12.81)", ["respuestas con dibujos", "dictado limpio"]),
    ("Herramientas a tu medida: cambiarlas con palabras (12.80)", ["¿qué herramientas tengo?"]),
    ("Modo salón, paneles, fotos de referencia y música (12.79)", ["¿qué paneles tengo?", "¿qué listas de música tengo?"]),
    ("Habilidades afinadas (12.78)", ["Jarvis, ¿qué ventanas hay? por favor", "voz de mujer"]),
    ("Calidad y accesibilidad (12.77)", ["revisa la accesibilidad de este documento", "hazme la versión de lectura fácil"]),
    ("Confianza, biblioteca y guía visual (12.76)", ["¿qué hay en mi biblioteca?"]),
    ("Modo ligero de la IA de tu PC (12.75)", ["¿está activo el modo ligero?"]),
    ("Estudio creativo e IA según el trabajo (12.74)", ["¿qué generadores de imágenes tengo?"]),
    ("Z.ai GLM gratis (12.73)", ["¿qué IA tengo?"]),
    ("Funciones que se encienden solas (12.72)", ["¿qué funciones tengo apagadas?"]),
    ("Más inteligente (12.71)", ["¿cómo me has entendido esta semana?"]),
    ("Fin de año y vacaciones (12.70)", ["¿estoy de vacaciones?", "¿cuándo vuelvo al colegio?"]),
    ("Ascenso, simulaciones y gráficas (12.69)", ["¿cómo voy en el simulacro de ascenso?", "qué simulaciones de física hay", "calcula mis puntos de ascenso: 8 años, zona urbana, ningún ascenso"]),
    ("Escenas 3D y voz de Fish (12.68)", ["mis escenas 3D", "usa la voz de Fish Audio"]),
    ("Juegos, mapas, lectura y pico y placa (12.67)", ["¿tengo pico y placa hoy?", "¿cuándo tengo pico y placa?", "¿cómo va la fluidez de 3A?"]),
    ("Reclamos, deudas y verdad (12.66)", ["mis reclamos", "mis deudas", "¿esto es verdad?"]),
    ("Estafas, renta y colegio (12.65)", ["¿esto es una estafa?", "¿debo declarar renta?", "evalúa esta exposición de Juan"]),
    ("Música y llamadas (12.58)", ["¿qué canción está sonando?", "llama a mi mamá"]),
    ("Pulido (12.57)", ["sube el volumen al máximo", "¿cuánta memoria RAM estoy usando?", "¿cuánto falta para el puente festivo?",
                        "pon el modo oscuro"]),
    ("Más humano (12.56)", ["pon la voz colombiana", "voz de mujer", "usa la voz con emoción", "vuelve a la voz normal",
                            "estoy muy cansado, ¿qué tengo pendiente?"]),
    ("Más rápido y al celular (12.55)", ["pon música relajante", "baja el brillo", "habla más despacio", "¿cuántas frases has aprendido?",
                                         "¿qué me mandaste al celular hoy?"]),
    ("Cierre del año (12.54)", ["prepara el acta de la comisión de evaluación de séptimo", "abre el test vocacional para 11A",
                                "resultados del test vocacional de 11A", "orientación vocacional para Ana de 11A"]),
    ("Colegio (12.53)", ["situación de convivencia: en el descanso Juan empujó a Pedro y se golpeó la rodilla; es la tercera vez",
                         "¿qué dice el SIEE sobre las recuperaciones?", "¿qué documentos del colegio tienes?", "arma mi portafolio de evidencias",
                         "¿qué reglas tengo?"]),
    ("Nuevas habilidades (12.52)", ["retroalimenta estas redacciones", "piénsalo bien: ¿cómo organizo la nivelación de 9B?",
                                    "rápido: ¿cuánto es el 15 % de 80 mil?", "modo privado", "sal del modo privado", "modo breve", "modo normal",
                                    "hazme una infografía sobre el ciclo del agua para quinto",
                                    "créame una herramienta para llevar el préstamo de calculadoras", "abre mis herramientas"]),
    ("Estudio de cine (12.50)", ["crea una película de 6 escenas sobre el ciclo del agua para quinto", "abre las escenas de la película",
                                 "arma la película"]),
    ("IA gratis (12.47-12.48)", ["compara los modelos de NVIDIA", "compara las IA gratis"]),
    ("IA local más rápida (12.41)", ["optimiza la IA local", "prueba la velocidad de la IA local", "dale visión a la IA local"]),
    ("Profesor particular (12.40)", ["quiero aprender inglés desde cero", "dame la lección de hoy", "repasa inglés", "practica inglés conmigo",
                                     "¿cómo voy en inglés?", "recuérdame practicar guitarra a las 6 de la tarde"]),
    ("Comprador inteligente (12.40)", ["quiero comprar un portátil de unos 2 millones para trabajar", "¿qué celular me recomiendas de 800 mil?",
                                       "vigila el precio del recomendado", "¿qué precios estás vigilando?"]),
    ("Más confiable (12.39)", ["investiga a fondo los portátiles para docentes durante 10 minutos", "¿cómo va la investigación?",
                               "esta noche a las 2 investiga las becas para docentes en Colombia", "¿qué tengo programado?",
                               "pasa el reporte de la mañana a las 6:45", "no me hables sin que te pregunte entre las 11 de la noche y las 6 de la mañana"]),
    ("Docente automático (12.38)", ["usa este formato para los planes de clase de séptimo", "¿qué formatos tengo?", "haz el respaldo de notas",
                                     "hazme el resumen docente de la semana", "prepárame las clases de mañana"]),
    ("Drive docente (12.37)", ["crea las carpetas docentes en Drive", "abre mi Drive docente"]),
    ("Catálogo docente (12.36)", ["¿qué puedo hacer en modo docente?", "habilidades docentes de evaluación", "exporta el catálogo docente"]),
    ("Transcribir videos de YouTube (12.35)", ["transcribe el video https://youtu.be/…", "¿puedes transcribir audios?"]),
    ("Respirar y relajarse (12.33)", ["respiración guiada", "estoy estresado, ayúdame a respirar"]),
    ("Avisos por evento y proyectos que se repiten (12.32)", ["cuando me llegue un correo de la coordinadora, avísame al celular",
                                                              "cuando aparezca una reunión nueva en el calendario, recuérdamela la víspera",
                                                              "si el dólar pasa de 4.200, avísame", "mis avisos automáticos",
                                                              "cada lunes a las 7, investiga los precios de la canasta familiar y hazme un informe"]),
    ("Consumo, privacidad y consejo de modelos (12.32)", ["¿cuánto he usado la IA hoy?", "pregúntale al consejo: ¿me conviene comprar o arrendar?"]),
    ("Proyectos con informe y tablero (12.31)", ["abre el tablero de proyectos", "¿cómo va el proyecto?", "pausa el proyecto",
                                                 "sigue con el proyecto", "cambia la parte 2 del informe: hazla más corta",
                                                 "acorta las conclusiones del informe"]),
    ("Noticias con fuente (12.31)", ["léeme las noticias", "noticias de educación"]),
    ("Conectar en 3 pasos (12.30)", ["ayúdame a conectar el WhatsApp", "conecta el correo", "abre el asistente de conexiones"]),
    ("Prueba de comprensión (12.29)", ["haz la prueba de comprensión", "haz la prueba de comprensión completa", "¿qué tan bien me entiendes?"]),
    ("Historias y textos en Word (12.28)", ["redacta una historia de un dragón en Word", "escríbeme un cuento de piratas",
                                            "me puedes escribir un poema para mi mamá", "hazme un documento sobre el reciclaje",
                                            "redacta un discurso para la graduación en PDF"]),
    ("Háblale como quieras (12.27)", ["oye, no me dejes olvidar que mañana tengo que llevar el carro al taller",
                                      "lo del súper ayer fueron como 85 lucas", "la pantalla está muy oscura",
                                      "ponme algo de música tranquila para trabajar", "me toca odontólogo el martes a las 3"]),
    ("Varios pasos de una vez (12.26)", ["busca vuelos a Cartagena y luego hazme un presupuesto del viaje", "organiza mi fin de semana",
                                         "encárgate de la fiesta de cumpleaños de mi hija", "prepárame la semana",
                                         "transcribe el audio, saca el acta y mándasela a la coordinadora"]),
    ("Textos y alarmas (12.26)", ["corrige este texto: …", "pon una alarma a las 6", "despiértame a las 5 y media",
                                  "abre el registro de fallos", "¿cuántos fallos tienes?"]),
    ("Audios del celular y subtítulos (12.25)", ["(reenvía al bot de Telegram una nota de voz) → llega el texto", "(envía un audio largo al bot) → llega el acta en Word",
                                                 "(envía un audio con el texto «acta», «transcribe» o «subtítulos»)", "(sube un video con el clip) hazle subtítulos", "hazle subtítulos"]),
    ("Audios, videos e imágenes que subes (12.23)", ["(sube un audio o video con el clip) transcríbelo", "saca el acta de la reunión", "¿qué acordaron?",
                                                     "(sube una imagen) déjala de 800 de ancho", "déjala tamaño carné", "redúcela a la mitad"]),
    ("Videos y búsquedas por modos (12.22)", ["pon el video de fracciones equivalentes", "pon el video https://youtu.be/…", "quita el video",
                                              "busca el precio de un portátil Lenovo IdeaPad", "compara el iPhone 16 con el Galaxy S25",
                                              "dame el resumen de la mañana"]),
    ("Cuentas y calendario al instante (12.21)", ["¿cuánto es el IVA de 250.000?", "80.000 con el 20% de descuento", "divide una cuenta de 180.000 entre 4 con propina",
                                                  "cuota de un préstamo de 10 millones a 24 meses al 1,8% mensual", "interés compuesto de 2 millones al 10% anual por 3 años",
                                                  "regla de tres: si 5 cuadernos cuestan 20.000, ¿cuánto cuestan 8?", "¿cuántos días hábiles faltan para el 15 de diciembre?",
                                                  "festivos de diciembre"]),
    ("Bienestar y casa (12.21)", ["hazme una pausa activa", "respiración de 2 minutos", "termina la pausa", "modo cocina arroz con pollo", "siguiente paso",
                                  "los ingredientes", "cuéntame un cuento de dragones para un niño de 6 años"]),
    ("Radio, QR e inglés (12.21)", ["pon la emisora Caracol", "pon una emisora de salsa", "apaga la radio", "crea un QR de https://mi-pagina.com",
                                    "crea un QR del wifi Casa con clave 12345678", "palabra del día en inglés", "quiz de inglés", "practiquemos inglés"]),
    ("Al instante, sin IA (12.20)", ["¿qué hora es en Tokio?", "¿cuántos días faltan para Navidad?", "¿qué día cae el 20 de diciembre?",
                                     "convierte 5 millas a kilómetros", "¿cuánto son 80 grados Fahrenheit en Celsius?", "tira un dado",
                                     "dime un número al azar entre 1 y 50", "escoge entre pizza, sushi o tacos", "deletrea murciélago",
                                     "cuéntame un chiste", "dime un dato curioso", "dame una frase motivadora", "genera una contraseña segura"]),
    ("Internet y videos (12.20)", ["mide la velocidad de internet", "¿cuál es mi IP?", "resume este video https://youtu.be/…",
                                   "¿cómo se dice buenos días en inglés?", "traduce al francés: ¿dónde queda la estación?"]),
    ("Generador de documentos (12.14)", ["abre el generador de documentos", "hazme un acta en PDF de la reunión de padres",
                                         "redacta una circular en Word sobre la salida pedagógica"]),
    ("Mis aplicaciones (12.14)", ["abre mis aplicaciones", "(di la frase de cualquier tarjeta, por ejemplo «abre el campus»)",
                                  "abre música en Chrome"]),
    ("Vencimientos (12.15)", ["el SOAT se vence el 15 de marzo", "¿qué se me vence este mes?", "ya renové el SOAT", "¿cuándo declaro renta?"]),
    ("Recibos (12.15)", ["(sube la foto con el clip y pulsa «Registrar recibo»)", "registra el recibo", "exporta mis gastos del mes a Excel"]),
    ("Medicamentos (12.15)", ["recuérdame tomar losartán a las 8 de la mañana y a las 8 de la noche", "ya me la tomé",
                              "¿qué medicamentos tengo?", "compré 30 pastillas de losartán"]),
    ("Citas médicas (12.15)", ["tengo cita con el odontólogo el 20 a las 3 de la tarde", "¿qué citas tengo?"]),
    ("Cumpleaños (12.15)", ["el cumpleaños de mi mamá es el 3 de mayo", "¿qué cumpleaños vienen?", "escríbele un mensaje de cumpleaños a mi mamá",
                            "ideas de regalo para Ana de 100 mil", "importa los cumpleaños de mis contactos"]),
    ("Presupuesto (12.15)", ["mi presupuesto de comida es de 800 mil", "¿cómo voy con el presupuesto?", "¿qué suscripciones tengo?",
                             "resumen del mes"]),
    ("Menú y mercado (12.15)", ["arma el menú de la semana para 3 personas", "¿qué cocino con arroz, pollo y tomate?"]),
    ("Documentos en audio (12.15)", ["convierte este PDF en audio", "(o pega el enlace: «convierte en audio https://…»)"]),
    ("Médico del PC (12.15)", ["revisa mi PC", "abre el médico del PC", "¿cómo está la batería?"]),
    ("Viajes (12.15)", ["me voy a Cartagena del 20 al 24 de noviembre", "mi vuelo sale a las 6 de la mañana", "mis viajes"]),
    ("Mi día (12.15)", ["abre mi día"]),
    ("Compartir con la familia (12.16)", ["mándale la lista del mercado a mi esposa", "compártele el menú a mi mamá",
                                          "avísale a mi hermana del cumpleaños de mamá"]),
    ("No molestar (12.16)", ["no me molestes por una hora", "modo no molestar", "ya puedes hablar", "¿qué me perdí?"]),
    ("Guía y autoprueba (12.16)", ["abre la guía", "¿qué puedes hacer con el presupuesto?", "haz la autoprueba"]),
]


@functools.lru_cache(maxsize=8192)                     # 12.127: la guía se normalizaba entera en cada pregunta
def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


@functools.lru_cache(maxsize=2048)
def category_of(name):
    n = norm(name)
    for cat, rx in _RULES:
        if re.search(rf"\b(?:{rx})", n):
            return cat
    return "jarvis"


def build(capabilities):
    """[{"id", "nombre", "icono", "grupos": [{"nombre", "ejemplos": [{"t", "probar"}]}]}] sin grupos repetidos."""
    seen, by = set(), {c[0]: [] for c in CATEGORIES}
    for name, examples in list(capabilities) + EXTRA:
        key = norm(re.sub(r"\(\d+\.\d+(?:\.\d+)?\)", "", name))
        if key in seen:
            continue
        seen.add(key)
        exs = [{"t": e, "probar": not e.startswith("(") and not re.search(r"«|…", e[:1])} for e in examples]
        by[category_of(name)].append({"nombre": name, "ejemplos": exs})
    return [{"id": c, "nombre": n, "icono": i, "grupos": by[c]} for c, n, i in CATEGORIES if by[c]]


def search(guide, query, limit=3):
    """Los grupos que mejor coinciden con la pregunta. → [(categoría, grupo)]."""
    words = [w for w in norm(query).split() if len(w) > 2 and w not in ("que", "con", "los", "las", "del", "para", "como", "puedes", "hacer", "sabes")]
    if not words:
        return []
    scored = []
    for cat in guide:
        for g in cat["grupos"]:
            hay = norm(g["nombre"] + " " + " ".join(e["t"] for e in g["ejemplos"]))
            s = sum(3 if re.search(rf"\b{re.escape(w)}", norm(g["nombre"])) else 1 for w in words if re.search(rf"\b{re.escape(w[:max(4, len(w) - 2)])}", hay))
            if s:
                scored.append((s, cat["nombre"], g))
    scored.sort(key=lambda x: -x[0])
    return [(c, g) for _, c, g in scored[:limit]]


def spoken(hits):
    if not hits:
        return ""
    parts = []
    for _cat, g in hits[:2]:
        exs = [e["t"] for e in g["ejemplos"] if e["probar"]][:3]
        name = re.sub(r"\s*\(\d+\.\d+(?:\.\d+)?\)", "", g["nombre"])
        parts.append(f"{name}: " + ", ".join(f"«{e}»" for e in exs))
    return "Con eso puedo ayudarte así. " + ". ".join(parts) + ". Todo está en la guía: di «abre la guía»."


_STOP = {"que", "con", "los", "las", "del", "para", "como", "por", "una", "uno", "mis", "tus", "este", "esta", "esto", "eso",
         "jarvis", "favor", "porfa", "quiero", "puedes", "podrias", "me", "mi", "el", "la", "de", "en", "y", "a"}
_SCHOOL = re.compile(r"aula|clase|salon|curso|estudiante|escolar|colegio|recuperac|boletin|icfes|saber|piar|tablero|dictado|rubrica|"
                     r"calific|periodo|docente|alumno|malla|tareas de classroom|classroom")


@functools.lru_cache(maxsize=8192)
def _words(t):
    return frozenset(w for w in norm(t).split() if len(w) > 2 and w not in _STOP)


def best_example(guide, query, min_score=0.5):
    """12.26: el ejemplo de la guía más parecido a lo que dijiste (para enseñarte la frase directa). → (grupo, ejemplo) o None."""
    q = _words(query)
    if len(q) < 2:
        return None
    best = (0.0, None)
    for cat in guide:
        for g in cat["grupos"]:
            for e in g["ejemplos"]:
                if not e["probar"]:
                    continue
                w = _words(e["t"])
                inter = len(q & w)
                if inter < 2:
                    continue
                s = inter / len(q | w)
                if s > best[0]:
                    best = (s, (re.sub(r"\s*\(\d+\.\d+(?:\.\d+)?\)", "", g["nombre"]), e["t"]))
    return best[1] if best[0] >= min_score and norm(best[1][1]) != norm(query) else None


def daily_pick(guide, seen=(), general=False, day=0):
    """12.26: la habilidad del día: un grupo que aún no te ha mostrado (en modo general, nada del colegio). → (grupo, ejemplos) o None."""
    groups = [g for c in guide for g in c["grupos"]
              if any(e["probar"] for e in g["ejemplos"]) and not (general and (c["id"] == "colegio" or _SCHOOL.search(norm(g["nombre"] + " " + " ".join(e["t"] for e in g["ejemplos"])))))]
    fresh = [g for g in groups if g["nombre"] not in set(seen)] or groups
    if not fresh:
        return None
    g = fresh[day % len(fresh)]
    return g["nombre"], [e["t"] for e in g["ejemplos"] if e["probar"]][:2]


def smart_pick(guide, used, seen=(), general=False, day=0):
    """12.77: el truco del día con criterio: un grupo cuyas frases NO has usado, de los temas que más usas.
    used: tus órdenes (normalizadas). → (grupo, ejemplo) o None."""
    used_w = [_words(u) for u in used if u]
    groups = []
    for c in guide:
        for g in c["grupos"]:
            exs = [e["t"] for e in g["ejemplos"] if e["probar"]]
            if not exs:
                continue
            blob = norm(g["nombre"] + " " + " ".join(exs))
            if general and (c["id"] == "colegio" or _SCHOOL.search(blob)):
                continue
            ws = [_words(e) for e in exs]
            if any(len(w & u) >= max(2, min(3, len(w))) for w in ws for u in used_w if w):
                continue                               # ya lo usas
            groups.append((c["id"], g["nombre"], exs[0]))
    if not groups:
        return None
    cat_hits = {}
    for c in guide:
        vocab = set()
        for g in c["grupos"]:
            vocab |= _words(g["nombre"] + " " + " ".join(e["t"] for e in g["ejemplos"]))
        cat_hits[c["id"]] = sum(1 for u in used_w if len(u & vocab) >= 2)
    fresh = [x for x in groups if x[1] not in set(seen)] or groups
    fresh.sort(key=lambda x: (-cat_hits.get(x[0], 0), x[1]))
    top = fresh[:max(3, len(fresh) // 4)]
    cid, name, ex = top[day % len(top)]
    return name, ex


def count(guide):
    return sum(len(g["ejemplos"]) for c in guide for g in c["grupos"])
