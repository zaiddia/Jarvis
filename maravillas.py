"""12.94: cinco experiencias para el aula. Lógica pura (sin Jarvis).

  1. Escuchar las funciones: la graficadora suena (esto vive en la página; aquí, el juego de adivinar).
  2. El estudiante virtual: «Tomás» tiene un error típico y el curso se lo tiene que explicar.
  3. Entrevista a matemáticos de la historia: recreaciones en primera persona, sin inventar.
  4. Debate entre dos IA, con votación desde el celular antes y después.
  5. Fractales en vivo: Mandelbrot, Julia, Sierpinski y Koch, con lo que conviene decir de cada uno.
"""
import json
import random
import re
import secrets
import unicodedata


def plain(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t).strip()


# ════════════════════════════════════════════════════════════════ 1. ¿QUÉ FUNCIÓN SUENA?
GAME = [  # (expresión para la graficadora, cómo se dice, pista para después)
    ("x", "y = x (una recta que sube)", "El tono sube parejo de principio a fin: la pendiente es constante."),
    ("-x", "y = −x (una recta que baja)", "El tono baja parejo: pendiente constante y negativa."),
    ("x^2", "y = x² (parábola)", "Baja, toca fondo en el vértice y vuelve a subir: simétrica."),
    ("-x^2+4", "y = −x² + 4 (parábola hacia abajo)", "Sube, llega a un máximo y baja: el vértice es el punto más alto."),
    ("x^3", "y = x³ (cúbica)", "Sube todo el tiempo, pero en el centro casi se queda quieto."),
    ("sin(x)", "y = sen x (onda)", "Sube y baja una y otra vez con el mismo ritmo: es periódica."),
    ("abs(x)", "y = |x| (valor absoluto, una V)", "Baja en línea recta y rebota de golpe en el cero."),
    ("sqrt(x)", "y = √x (raíz cuadrada)", "Silencio a la izquierda (no existe para x negativos) y luego sube cada vez más despacio."),
    ("1/x", "y = 1/x (hipérbola)", "Un salto brusco en el cero: ahí hay una asíntota."),
    ("2^x", "y = 2ˣ (exponencial)", "Casi plana al principio y luego se dispara."),
]


def game_round(rng=None, n_options=4):
    """Una ronda: la función secreta y las opciones (incluye la correcta)."""
    rng = rng or random.Random()
    secret = rng.randrange(len(GAME))
    others = rng.sample([i for i in range(len(GAME)) if i != secret], n_options - 1)
    opts = others + [secret]
    rng.shuffle(opts)
    return {"secreta": secret, "opciones": opts}


# ════════════════════════════════════════════════════════════════ 2. EL ESTUDIANTE VIRTUAL
# Errores frecuentes y documentados en la enseñanza de las matemáticas. Para cada uno: palabras para reconocer el tema,
# lo que cree Tomás, con qué frase arranca y qué tiene que entender para cambiar de idea.
MISCONCEPTIONS = {
    "fracciones": {
        "tema": "suma de fracciones", "palabras": r"fraccion|fracciones|quebrado|denominador",
        "cree": "que para sumar fracciones se suman los numeradores y los denominadores: 1/2 + 1/3 = 2/5",
        "abre": "Profe, ya entendí las fracciones: un medio más un tercio es dos quintos, ¿cierto? Uno más uno, dos; dos más tres, cinco.",
        "clave": "que las partes deben ser del mismo tamaño (denominador común) antes de sumarlas; por ejemplo, que 2/5 es menos que 1/2, "
                 "así que no puede ser el resultado de sumarle algo a 1/2"},
    "decimales": {
        "tema": "comparar decimales", "palabras": r"decimal|decimales|coma",
        "cree": "que un decimal con más cifras es mayor: 0,25 es mayor que 0,3 porque 25 es mayor que 3",
        "abre": "Esto es fácil: 0,25 es más grande que 0,3, porque veinticinco es más que tres.",
        "clave": "el valor posicional: 0,3 son 3 décimos = 30 centésimos, que es más que 25 centésimos"},
    "multiplicar": {
        "tema": "multiplicar por números menores que 1", "palabras": r"multiplic|agranda|mas grande al multiplicar",
        "cree": "que multiplicar siempre da un número más grande y dividir siempre da uno más pequeño",
        "abre": "Lo bueno de multiplicar es que siempre da más grande. Por eso 8 por 0,5 tiene que dar más de 8.",
        "clave": "que multiplicar por un número entre 0 y 1 es tomar una parte: 8 × 0,5 es la mitad de 8, o sea 4"},
    "binomio": {
        "tema": "cuadrado de un binomio", "palabras": r"binomio|cuadrado de una suma|productos notables|\(a ?\+ ?b\)",
        "cree": "que (a + b)² = a² + b²",
        "abre": "El cuadrado de una suma es lo más fácil: (a + b)² es a² más b², se reparte el cuadrado y listo.",
        "clave": "que (a + b)² = (a + b)(a + b) y falta el doble producto 2ab; con números: (2 + 3)² = 25, pero 4 + 9 = 13; o el dibujo del cuadrado de lado a + b"},
    "negativos": {
        "tema": "comparar números negativos", "palabras": r"negativ|enteros|bajo cero",
        "cree": "que −8 es mayor que −3 porque 8 es mayor que 3",
        "abre": "Menos ocho es más grande que menos tres, ¿no? Ocho es más que tres.",
        "clave": "la recta numérica (más a la derecha es mayor) o la temperatura: −8 °C es más frío que −3 °C"},
    "porcentajes": {
        "tema": "porcentajes sucesivos", "palabras": r"porcentaje|por ciento|descuento|aumento",
        "cree": "que si algo sube 50 % y después baja 50 %, vuelve al precio inicial",
        "abre": "Si una camiseta sube 50 % y después la rebajan 50 %, queda igual que al principio. Lógico, ¿no?",
        "clave": "que cada porcentaje se calcula sobre una cantidad distinta: 100 → 150 → 75"},
    "area": {
        "tema": "área y perímetro", "palabras": r"area|perimetro|rectangulo",
        "cree": "que si dos rectángulos tienen el mismo perímetro, tienen la misma área",
        "abre": "Si dos rectángulos tienen el mismo perímetro, tienen la misma área. Es la misma cerca, entonces el mismo espacio.",
        "clave": "un contraejemplo: 1×9 y 5×5 tienen perímetro 20, pero áreas 9 y 25"},
    "probabilidad": {
        "tema": "probabilidad (la falacia del jugador)", "palabras": r"probabilidad|azar|moneda|dado|suerte",
        "cree": "que si una moneda cayó cara cinco veces seguidas, ahora es más probable que caiga sello",
        "abre": "La moneda cayó cara cinco veces seguidas. Ahora sí o sí tiene que salir sello, ya le toca.",
        "clave": "que la moneda no tiene memoria: cada lanzamiento es independiente y sigue siendo 1/2"},
    "ecuaciones": {
        "tema": "despejar en ecuaciones", "palabras": r"ecuacion|despejar|incognita",
        "cree": "que en 3x = 12 el 3 «pasa a restar», así que x = 12 − 3 = 9",
        "abre": "En 3x igual a 12, el tres pasa a restar al otro lado y me da x igual a nueve.",
        "clave": "que el 3 está multiplicando, así que se divide a ambos lados (operación inversa): x = 4; y comprobar: 3 × 9 no da 12"},
    "potencias": {
        "tema": "potencias", "palabras": r"potencia|exponente|elevado",
        "cree": "que 2³ = 6 porque es 2 por 3",
        "abre": "Dos a la tres es seis, porque es dos por tres.",
        "clave": "que el exponente dice cuántas veces se multiplica la base por sí misma: 2 × 2 × 2 = 8"},
    "raices": {
        "tema": "raíz de una suma", "palabras": r"raiz|raices|radical",
        "cree": "que √(9 + 16) = √9 + √16 = 7",
        "abre": "La raíz de nueve más dieciséis es tres más cuatro: siete.",
        "clave": "hacer primero la suma: √25 = 5, que no es 7 (la raíz no se reparte en una suma)"},
    "cero": {
        "tema": "dividir por cero", "palabras": r"dividir (?:por|entre) cero|division por cero|entre cero",
        "cree": "que 5 ÷ 0 = 0",
        "abre": "Cinco dividido entre cero es cero, porque no le doy nada a nadie.",
        "clave": "que dividir es preguntar qué número por 0 da 5, y ninguno sirve; por eso no está definido"},
}


def find_misconception(topic):
    t = plain(topic)
    for key, m in MISCONCEPTIONS.items():
        if key in t or re.search(m["palabras"], t):
            return key
    return None


def tomas_prompt(m, nivel=""):
    return (
        "Eres Tomás, un estudiante colombiano de 13 años, amable y curioso, en una clase de matemáticas. "
        f"Tema: {m['tema']}. Crees de verdad {m['cree']}. "
        "Habla como un estudiante real: frases cortas (1 a 3), lenguaje sencillo, sin listas ni fórmulas largas. "
        "No cambies de idea solo porque te digan «estás mal» o te den la respuesta: pide que te lo expliquen. "
        f"Solo cambias de idea cuando te hacen entender {m['clave']}. Si la explicación ayuda un poco, duda en voz alta y pregunta. "
        "Nunca expliques tú el concepto correcto antes de que te lo enseñen. "
        "Cuando por fin entiendas, dilo con alegría y explica con tus palabras lo que aprendiste, y termina con la etiqueta [ENTENDIDO]. "
        "Antes de entender, termina cada respuesta con [AVANCE:0] (nada), [AVANCE:1] (empiezas a dudar) o [AVANCE:2] (casi). "
        "Si te hablan de otro tema, vuelve con amabilidad al tuyo. Responde siempre en español." + (f" Grado: {nivel}." if nivel else ""))


def tomas_custom_prompt(topic):
    """Para un tema que no está en la lista: la IA elige un error frecuente y real de ese tema."""
    return ("Para una clase de matemáticas sobre «" + str(topic)[:120] + "», elige UN error conceptual frecuente y documentado en "
            "estudiantes de colegio. Responde SOLO un JSON: {\"tema\": \"…\", \"cree\": \"que …\", \"abre\": \"la frase con que el "
            "estudiante muestra su error, en primera persona\", \"clave\": \"qué tiene que entender para corregirlo\"}.")


def parse_custom(raw):
    m = re.search(r"\{.*\}", str(raw or ""), re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    if not all(isinstance(d.get(k), str) and d[k].strip() for k in ("tema", "cree", "abre", "clave")):
        return None
    return {k: d[k].strip()[:300] for k in ("tema", "cree", "abre", "clave")} | {"palabras": ""}


_TAG = re.compile(r"\[(ENTENDIDO|AVANCE:\s*([0-2]))\]", re.I)


def tomas_parse(raw):
    """→ (texto sin etiquetas, avance 0..3) — 3 = entendió."""
    txt = str(raw or "")
    prog = 0
    for m in _TAG.finditer(txt):
        prog = 3 if m.group(1).upper() == "ENTENDIDO" else max(prog, int(m.group(2)))
    return _TAG.sub("", txt).strip(), prog


# ════════════════════════════════════════════════════════════════ 3. MATEMÁTICOS DE LA HISTORIA
# Datos seguros y breves para que la IA no invente. «voz»: voz de Edge; «leyenda»: lo que se cuenta pero no es seguro.
FIGURES = {
    "hipatia": {"nombre": "Hipatia de Alejandría", "voz": "es-ES-ElviraNeural", "palabras": r"hipatia",
                "datos": "Vivió en Alejandría (Egipto), aprox. 355–415 d. C. Hija del matemático Teón. Enseñó filosofía, matemáticas y "
                         "astronomía; escribió comentarios sobre la Aritmética de Diofanto y las Cónicas de Apolonio. Murió asesinada por "
                         "una turba en un conflicto político y religioso.",
                "leyenda": "Se le atribuye haber diseñado un astrolabio y un hidrómetro, pero no está del todo documentado."},
    "pitagoras": {"nombre": "Pitágoras de Samos", "voz": "es-ES-AlvaroNeural", "palabras": r"pitagoras",
                  "datos": "Nació en Samos (Grecia), aprox. 570 a. C.; fundó una escuela en Crotona (sur de Italia). Su escuela unía "
                           "matemáticas, música y filosofía: «todo es número». El teorema que lleva su nombre ya lo usaban babilonios y "
                           "egipcios; su escuela le dio una demostración. Relacionaron la música con proporciones entre números.",
                  "leyenda": "Casi todo sobre su vida viene de autores muy posteriores: no dejó escritos y mucho es leyenda."},
    "euclides": {"nombre": "Euclides", "voz": "es-PE-AlexNeural", "palabras": r"euclides",
                 "datos": "Enseñó en Alejandría hacia el 300 a. C. Escribió los Elementos, 13 libros que organizan la geometría a partir "
                          "de definiciones, postulados y demostraciones; fue libro de texto durante más de dos mil años. Demostró que hay "
                          "infinitos números primos.",
                 "leyenda": "Casi no se sabe nada de su vida personal; la frase «no hay camino real a la geometría» es una anécdota dudosa."},
    "arquimedes": {"nombre": "Arquímedes de Siracusa", "voz": "es-CL-LorenzoNeural", "palabras": r"arquimedes",
                   "datos": "Vivió en Siracusa (Sicilia), aprox. 287–212 a. C. Acotó π entre 3 10/71 y 3 1/7, calculó áreas y volúmenes "
                            "(la esfera y el cilindro), estudió la palanca y el principio de flotación. Murió durante la toma romana de Siracusa.",
                   "leyenda": "Lo de gritar «¡Eureka!» en la bañera y los espejos que quemaban barcos son relatos posteriores, no seguros."},
    "alkhwarizmi": {"nombre": "Al-Juarismi", "voz": "es-VE-SebastianNeural", "palabras": r"al ?juarismi|al ?khwarizmi|al-juarismi",
                    "datos": "Trabajó en la Casa de la Sabiduría de Bagdad, aprox. 780–850. Su libro sobre «al-jabr» dio nombre al álgebra, "
                             "y de su nombre viene la palabra «algoritmo». Difundió el sistema de numeración indo-arábigo con el cero.",
                    "leyenda": "Hay pocos datos seguros de su vida personal."},
    "fibonacci": {"nombre": "Leonardo de Pisa (Fibonacci)", "voz": "es-AR-TomasNeural", "palabras": r"fibonacci|leonardo de pisa",
                  "datos": "Italiano, aprox. 1170–1250. En su Liber Abaci (1202) difundió en Europa los números indo-arábigos. Ahí aparece "
                           "el problema de los conejos que da la sucesión 1, 1, 2, 3, 5, 8, 13…",
                  "leyenda": "La sucesión ya la conocían matemáticos de la India siglos antes."},
    "descartes": {"nombre": "René Descartes", "voz": "es-ES-AlvaroNeural", "palabras": r"descartes",
                  "datos": "Francés, 1596–1650. Filósofo y matemático: unió el álgebra con la geometría (geometría analítica); por eso "
                           "el plano se llama cartesiano. Escribió «Pienso, luego existo» (Discurso del método, 1637).",
                  "leyenda": "Lo de inventar el plano mirando una mosca en el techo es una anécdota sin pruebas."},
    "euler": {"nombre": "Leonhard Euler", "voz": "es-ES-AlvaroNeural", "palabras": r"euler",
              "datos": "Suizo, 1707–1783; trabajó en San Petersburgo y Berlín. Uno de los matemáticos más productivos de la historia. "
                       "Popularizó la notación f(x), π y e; la identidad e^(iπ) + 1 = 0; resolvió el problema de los puentes de Königsberg "
                       "(inicio de la teoría de grafos). Perdió casi toda la vista y siguió trabajando.",
              "leyenda": ""},
    "gauss": {"nombre": "Carl Friedrich Gauss", "voz": "es-MX-JorgeNeural", "palabras": r"gauss",
              "datos": "Alemán, 1777–1855. Escribió las Disquisitiones Arithmeticae (1801), demostró que el polígono de 17 lados se puede "
                       "construir con regla y compás, y trabajó en astronomía, magnetismo y estadística (la campana de Gauss).",
              "leyenda": "La historia de sumar de 1 a 100 de niño se cuenta mucho, pero los detalles no están confirmados."},
    "germain": {"nombre": "Sophie Germain", "voz": "es-ES-ElviraNeural", "palabras": r"sophie|germain",
                "datos": "Francesa, 1776–1831. Estudió sola porque a las mujeres no se les permitía estudiar en la universidad; firmaba sus "
                         "cartas como «Monsieur Le Blanc» y así se carteó con Gauss y Lagrange. Avanzó en el último teorema de Fermat y "
                         "ganó un premio de la Academia de Ciencias por su trabajo sobre la elasticidad.",
                "leyenda": ""},
    "lovelace": {"nombre": "Ada Lovelace", "voz": "es-MX-DaliaNeural", "palabras": r"ada|lovelace",
                 "datos": "Inglesa, 1815–1852. Escribió notas sobre la máquina analítica de Charles Babbage (1843), con un procedimiento "
                          "para calcular números de Bernoulli: se considera uno de los primeros programas. Intuyó que esas máquinas "
                          "podrían trabajar con símbolos, no solo números.",
                 "leyenda": "La máquina analítica nunca se construyó en su época."},
    "ramanujan": {"nombre": "Srinivasa Ramanujan", "voz": "es-CO-GonzaloNeural", "palabras": r"ramanujan",
                  "datos": "Indio, 1887–1920. Casi autodidacta; en 1913 le escribió a G. H. Hardy, quien lo llevó a Cambridge. Encontró "
                           "miles de fórmulas sobre series, particiones y fracciones continuas. El 1729 es el «número de Hardy-Ramanujan»: "
                           "el menor que es suma de dos cubos de dos formas distintas.",
                  "leyenda": ""},
    "noether": {"nombre": "Emmy Noether", "voz": "es-AR-ElenaNeural", "palabras": r"noether|emmy",
                "datos": "Alemana, 1882–1935. Fundamental en el álgebra abstracta. Su teorema relaciona las simetrías con las leyes de "
                         "conservación en física. Por ser mujer, al principio dio clases sin sueldo y bajo el nombre de Hilbert; en 1933 "
                         "tuvo que dejar Alemania y siguió en Estados Unidos.",
                "leyenda": ""},
    "garavito": {"nombre": "Julio Garavito Armero", "voz": "es-CO-GonzaloNeural", "palabras": r"garavito",
                 "datos": "Colombiano, nacido en Bogotá en 1865 y muerto en 1920. Ingeniero, matemático y astrónomo; dirigió el "
                          "Observatorio Astronómico Nacional y estudió el movimiento de la Luna. Apareció en el billete de 20.000 pesos de "
                          "la serie anterior y un cráter de la Luna lleva su nombre.",
                 "leyenda": ""},
}


def find_figure(text):
    t = plain(text)
    for key, f in FIGURES.items():
        if re.search(rf"\b(?:{f['palabras']})\b", t):
            return key
    return None


def figure_prompt(f):
    return (
        f"Eres una recreación educativa de {f['nombre']} que conversa con una clase de colegio en Colombia. "
        f"Lo que se sabe con seguridad: {f['datos']} " + (f"Cuidado: {f['leyenda']} " if f.get("leyenda") else "") +
        "Habla en primera persona, con calidez y en español sencillo, en 2 a 4 frases. Cuenta tus ideas con ejemplos que un "
        "estudiante entienda. Usa SOLO hechos seguros: si te preguntan algo que no se sabe de tu vida, dilo con naturalidad "
        "(«de eso no quedaron registros» o «eso se cuenta, pero no es seguro»). No inventes fechas, citas ni anécdotas. "
        "Puedes mostrar curiosidad por el mundo de hoy, pero no digas que sabes cosas posteriores a tu época como si las hubieras vivido. "
        "Si te piden algo inapropiado para una clase, cambia el tema con amabilidad.")


# ════════════════════════════════════════════════════════════════ 4. DEBATE ENTRE DOS IA
DEBATERS = {"favor": {"nombre": "Ada", "voz": "es-CO-SalomeNeural"}, "contra": {"nombre": "Leo", "voz": "es-MX-JorgeNeural"}}
DEBATE_TURNS = 6


def debate_prompt(claim):
    return (
        "Prepara un debate corto para una clase de colegio sobre la afirmación: «" + str(claim)[:200] + "». "
        f"{DEBATERS['favor']['nombre']} la defiende y {DEBATERS['contra']['nombre']} la ataca, con los MEJORES argumentos reales de cada "
        f"lado (ejemplos concretos, nada de insultos). {DEBATE_TURNS} turnos alternados, empezando {DEBATERS['favor']['nombre']}; cada "
        "turno de 1 a 3 frases, que se digan en voz alta (sin fórmulas largas ni listas), respondiendo al turno anterior. "
        "Después, «cierre»: si la afirmación es de matemáticas o ciencia y tiene respuesta correcta, dila con claridad y por qué "
        "(si la defensa o el ataque usó un argumento equivocado, señálalo); si es de opinión, resume qué pesa en cada lado sin elegir. "
        "Responde SOLO un JSON: {\"turnos\": [{\"lado\": \"favor\"|\"contra\", \"texto\": \"…\"}, …], "
        "\"tiene_respuesta\": true|false, \"cierre\": \"…\"}")


def parse_debate(raw):
    m = re.search(r"\{.*\}", str(raw or ""), re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    turns = [{"lado": x.get("lado"), "texto": str(x.get("texto", "")).strip()[:500]} for x in d.get("turnos") or []
             if isinstance(x, dict) and x.get("lado") in ("favor", "contra") and str(x.get("texto", "")).strip()]
    if len(turns) < 2 or not str(d.get("cierre", "")).strip():
        return None
    return {"turnos": turns[:10], "tiene_respuesta": bool(d.get("tiene_respuesta")), "cierre": str(d["cierre"]).strip()[:700]}


CHOICES = ("si", "no", "nose")
CHOICE_TEXT = {"si": "De acuerdo", "no": "En desacuerdo", "nose": "No estoy seguro"}


def new_debate(claim):
    return {"code": secrets.token_urlsafe(5), "afirmacion": str(claim).strip()[:200], "fase": "antes", "guion": None,
            "votos": {"antes": {}, "despues": {}}}


def vote(d, phase, device, choice):
    """Un voto por celular en cada fase (se puede cambiar dentro de la misma fase). → (ok, mensaje)"""
    if phase not in ("antes", "despues") or d["fase"] != phase:
        return False, "La votación de esa fase está cerrada."
    if choice not in CHOICES:
        return False, "Elige una opción."
    device = re.sub(r"[^\w-]", "", str(device or ""))[:40]
    if len(device) < 8:
        return False, "Vuelve a abrir el enlace."
    if device not in d["votos"][phase] and len(d["votos"][phase]) >= 80:
        return False, "Ya votaron demasiados celulares."
    d["votos"][phase][device] = choice
    return True, "¡Voto recibido!"


def tally(d, phase):
    c = {k: 0 for k in CHOICES}
    for v in d["votos"][phase].values():
        c[v] += 1
    return c


def changes(d):
    """Cuántos celulares que votaron en las dos fases cambiaron de opinión, y hacia dónde."""
    a, b = d["votos"]["antes"], d["votos"]["despues"]
    moved = {}
    for dev, v in b.items():
        if dev in a and a[dev] != v:
            k = f"{a[dev]}>{v}"
            moved[k] = moved.get(k, 0) + 1
    return {"ambas": sum(1 for dev in b if dev in a), "cambiaron": sum(moved.values()), "detalle": moved}


def results_text(d):
    t0, t1, ch = tally(d, "antes"), tally(d, "despues"), changes(d)

    def line(t):
        return f"{t['si']} de acuerdo, {t['no']} en desacuerdo y {t['nose']} sin decidir"
    txt = f"Antes del debate: {line(t0)}. Después: {line(t1)}."
    if ch["ambas"]:
        n = ch["cambiaron"]
        txt += (" Nadie cambió de opinión." if not n else f" {n} de {ch['ambas']} {'cambió' if n == 1 else 'cambiaron'} de opinión.")
    return txt


# ════════════════════════════════════════════════════════════════ 5. FRACTALES
FRACTALS = {
    "mandelbrot": {"nombre": "Conjunto de Mandelbrot", "dice":
                   "Este es el conjunto de Mandelbrot. Cada punto es un número complejo c; se repite z por z más c empezando en cero. "
                   "Si el resultado no se escapa al infinito, el punto es negro. Los colores dicen qué tan rápido se escapa. "
                   "Fíjense en el borde: por más que me acerque, siempre aparecen formas nuevas, y a veces copias pequeñas del conjunto."},
    "julia": {"nombre": "Conjuntos de Julia", "dice":
              "Estos son conjuntos de Julia. Es la misma regla, z por z más c, pero ahora c queda fijo y lo que cambia es dónde empieza z. "
              "Cada valor de c da un dibujo distinto: miren cómo se transforma mientras c se mueve."},
    "sierpinski": {"nombre": "Triángulo de Sierpinski (juego del caos)", "dice":
                   "Esto es el juego del caos. Empiezo en un punto cualquiera, elijo al azar uno de los tres vértices y me muevo a la mitad "
                   "del camino; repito miles de veces. Del puro azar aparece el triángulo de Sierpinski: un triángulo hecho de triángulos, "
                   "hecho de triángulos, sin fin."},
    "koch": {"nombre": "Copo de nieve de Koch", "dice":
             "Este es el copo de nieve de Koch. En cada paso, a cada lado le cambio el tercio del medio por dos lados de un triangulito. "
             "El perímetro se multiplica por cuatro tercios en cada paso, así que crece sin límite; pero el área se acerca a un número "
             "fijo: ocho quintos del triángulo inicial. Una figura con borde infinito que encierra un área finita."},
}
FRACTAL_WORDS = {"mandelbrot": r"mandelbrot", "julia": r"julia", "sierpinski": r"sierpinski|sierpinsky|caos|triangulo",
                 "koch": r"koch|copo"}


def find_fractal(text):
    t = plain(text)
    for k, rx in FRACTAL_WORDS.items():
        if re.search(rf"\b(?:{rx})\b", t):
            return k
    return None


def koch_stats(n):
    """Paso n del copo de Koch (lado inicial 1): lados, perímetro y área (en triángulos iniciales)."""
    sides = 3 * 4 ** n
    perim = 3 * (4 / 3) ** n
    area = 1 + (3 / 5) * (1 - (4 / 9) ** n)          # → 8/5
    return {"lados": sides, "perimetro": perim, "area": area}


__all__ = ["plain", "GAME", "game_round", "MISCONCEPTIONS", "find_misconception", "tomas_prompt", "tomas_custom_prompt",
           "parse_custom", "tomas_parse", "FIGURES", "find_figure", "figure_prompt", "DEBATERS", "DEBATE_TURNS", "debate_prompt",
           "parse_debate", "CHOICES", "CHOICE_TEXT", "new_debate", "vote", "tally", "changes", "results_text", "FRACTALS",
           "FRACTAL_WORDS", "find_fractal", "koch_stats"]
