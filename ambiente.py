"""12.143 (lógica pura): pódcast con ambiente: varias voces, el sonido del lugar, efectos y música, mezclados en estéreo.

Todos los sonidos se fabrican aquí con números: no hay grabaciones de nadie ni descargas. numpy se carga solo al producir.
"""
import functools
import re

import agenteweb as AW
import confianza

norm = AW.norm
SR = 44100
AMBIENTES = ("lluvia", "tormenta", "mar", "rio", "selva", "campo", "noche", "viento", "ciudad", "multitud", "fuego", "laboratorio", "espacio", "ninguno")
EFECTOS = ("puerta", "pasos", "campana", "trueno", "aplausos", "caballo", "canon", "reloj", "magia", "pagina", "chapuzon", "latido")
MUSICAS = ("suspenso", "alegre", "calma", "epica", "misterio", "triste", "ninguna")
COMO = ("normal", "lejos", "radio", "pensando")
NARRA = "es-CO-SalomeNeural"
VOCES = {"mujer": ("es-MX-DaliaNeural", "es-ES-ElviraNeural", "es-AR-ElenaNeural", "es-PE-CamilaNeural"),
         "hombre": ("es-CO-GonzaloNeural", "es-MX-JorgeNeural", "es-ES-AlvaroNeural", "es-AR-TomasNeural")}
AVISO = "Lo que vas a oír es una dramatización: los hechos son reales, pero los diálogos son imaginados."
_G = r"(?:el )?(?:grado )?(?:\d{1,2}(?: ?[a-h])?|sexto|septimo|octavo|noveno|decimo|undecimo|once)(?: [a-h])?"
_COMO = r"(?:con (?:ambiente|efectos|sonidos|musica|voces|personajes|actores)(?: (?:de sonido|sonoros?|y|e|con|ambiente|efectos|musica|sonidos|voces|personajes|varias))*|inmersivo|dramatizado|teatral|tipo (?:radionovela|pelicula|cine)|como (?:una )?(?:radionovela|pelicula))"
_ORD = re.compile(rf"^(?:jarvis )?(?:haz|hazme|crea|creame|genera|prepara|preparame|graba|grabame) (?:un )?(?:podcast(?: de repaso)? {_COMO}|podcast {_COMO}) (?:sobre|de|acerca de) (.+?)(?: para (?:los de )?({_G}))?$|"
                  rf"^(?:jarvis )?(?:haz|hazme|crea|creame|genera|prepara|preparame|graba|grabame) (?:una )?(?:radionovela|audionovela|dramatizacion en audio|historia en audio) (?:sobre|de|acerca de) (.+?)(?: para (?:los de )?({_G}))?$|"
                  rf"^(?:jarvis )?(?:haz|hazme|crea|creame|genera|prepara|preparame|graba|grabame) (?:un )?podcast (?:sobre|de|acerca de) (.+?)(?: para (?:los de )?({_G}))? {_COMO}$")


def orden(t):
    """→ {"tema", "grado"} o None."""
    m = _ORD.match(norm(t))
    if not m:
        return None
    g = m.groups()
    return {"tema": (g[0] or g[2] or g[4]).strip(), "grado": (g[1] or g[3] or g[5] or "").strip()}


def prompt(tema, grado="", fuente=""):
    p = f"""Escribe el guion de un episodio de audio dramatizado de unos 4 minutos (550 a 700 palabras habladas) para estudiantes de {'grado ' + str(grado) if grado else 'bachillerato'} en Colombia sobre: {tema}.
Que se sienta como estar ahí: una narradora breve y 2 a 4 personajes que hablan entre ellos, con curiosidad y algo de humor. La clase se aprende por lo que les pasa. 3 a 5 escenas. Cierra con la narradora recordando las 2 o 3 ideas clave y una pregunta para pensar.

Reglas:
- Los hechos, fechas y cifras deben ser ciertos. No inventes citas de personas reales: si aparece una, que hable de forma sencilla de lo que sí hizo; mejor que los protagonistas sean personajes inventados.
- Frases cortas, para el oído: nada de fórmulas escritas; di «equis al cuadrado».
- El ambiente y los efectos solo cuando ayudan (máximo 2 efectos por escena).
"""
    if fuente:
        p += "\nLos datos deben salir de aquí:\n" + confianza.wrap(fuente[:9000], "ARTÍCULO DE WIKIPEDIA") + confianza.RULE + "\n"
    return p + f"""
Responde SOLO JSON: {{"titulo": "…", "personajes": [{{"nombre": "Lucía", "voz": "mujer" | "hombre", "edad": "nina" | "joven" | "mayor"}}],
"escenas": [{{"ambiente": {" | ".join(AMBIENTES)}, "musica": {" | ".join(MUSICAS)},
 "lineas": [{{"quien": "Narradora" o el nombre de un personaje, "texto": "…", "como": {" | ".join(COMO)}, "efecto": "" | {" | ".join(EFECTOS)}}}]}}]}}
El efecto suena justo antes de su línea."""


def _t(v, n):
    return re.sub(r"\s+", " ", re.sub(r"[*_#`]|\([^)]{0,60}\)|\[[^\]]{0,60}\]", "", str(v or ""))).strip()[:n]


def limpia(d):
    """El guion validado, con la voz de cada personaje. ValueError si quedó muy corto."""
    if not isinstance(d, dict):
        raise ValueError("el guion no es un JSON")
    reparto, usados = {}, {"mujer": 0, "hombre": 0}
    for p in (d.get("personajes") or [])[:6]:
        n = _t(p.get("nombre"), 40) if isinstance(p, dict) else ""
        if not n or norm(n) in reparto or norm(n).startswith("narrador"):
            continue
        g = "hombre" if norm(p.get("voz")).startswith(("h", "m asc", "masc")) else "mujer"
        e = norm(p.get("edad"))
        reparto[norm(n)] = {"nombre": n, "voz": VOCES[g][usados[g] % 4], "tono": 38 if e.startswith("nin") else -14 if e == "mayor" else 0, "ritmo": -8 if e == "mayor" else 0}
        usados[g] += 1
    lados = (0.0, -.42, .42, -.22, .22, .6)
    for i, p in enumerate(reparto.values()):
        p["lado"] = lados[(i + 1) % 6]
    nar = {"nombre": "Narradora", "voz": NARRA, "tono": 0, "ritmo": 0, "lado": 0.0}
    esc, n = [], 0
    for e in (d.get("escenas") or [])[:7]:
        if not isinstance(e, dict):
            continue
        ls = []
        for x in (e.get("lineas") or [])[:30]:
            tx = _t(x.get("texto"), 700) if isinstance(x, dict) else ""
            if not tx or n >= 80:
                continue
            q, c, f = norm(x.get("quien")), norm(x.get("como")), norm(x.get("efecto"))
            ls.append({"p": reparto.get(q) or next((v for k, v in reparto.items() if q and k.split()[0] == q.split()[0]), nar), "texto": tx, "como": c if c in COMO else "normal", "efecto": f if f in EFECTOS else ""})
            n += 1
        if ls:
            a, m = norm(e.get("ambiente")), norm(e.get("musica"))
            esc.append({"ambiente": a if a in AMBIENTES else "ninguno", "musica": m if m in MUSICAS else "ninguna", "lineas": ls})
    if n < 6 or sum(len(x["texto"].split()) for e in esc for x in e["lineas"]) < 60:
        raise ValueError("el guion llegó muy corto")
    if len({x["p"]["nombre"] for e in esc for x in e["lineas"]} - {"Narradora"}):
        esc[0]["lineas"].insert(0, {"p": nar, "texto": AVISO, "como": "normal", "efecto": ""})
    return {"titulo": _t(d.get("titulo"), 110) or "Pódcast de la clase", "escenas": esc}


def lineas(g):
    """Como las guarda la página del pódcast."""
    return [{"quien": x["p"]["nombre"], "texto": x["texto"]} for e in g["escenas"] for x in e["lineas"]]


# ============================================================================ SONIDOS
def _ruido(n, lo, hi, seed):
    import numpy as np
    f = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    q = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(f / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4), n)
    return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)


def _onda(n, seed, lento=.4, piso=0.0):
    """Una intensidad que sube y baja sola."""
    import numpy as np
    k = max(4, int(n / SR / lento))
    v = np.random.default_rng(seed).random(k + 1)
    v[-1] = v[0]
    u = np.linspace(0, k, n)
    i = np.minimum(u.astype(int), k - 1)
    p = u - i
    p = p * p * (3 - 2 * p)
    return (piso + (1 - piso) * (v[i] * (1 - p) + v[i + 1] * p)).astype(np.float32)


def _siembra(x, golpe, veces, seed, g=(.4, 1.0)):
    """Pone un sonido corto muchas veces, repartido entre los dos oídos."""
    import numpy as np
    r = np.random.default_rng(seed)
    for _ in range(veces):
        y = golpe(r)
        i = int(r.integers(0, x.shape[0] - len(y)))
        p, v = r.random(), r.uniform(*g)
        x[i:i + len(y), 0] += y * v * (1 - p) ** .5
        x[i:i + len(y), 1] += y * v * p ** .5


@functools.lru_cache(maxsize=16)
def fondo(tipo, dura=22):
    """El sonido del lugar en estéreo, listo para repetirse sin que se note la unión."""
    import numpy as np
    n, m = int(dura * SR), int(2 * SR)
    N = n + m
    x = np.zeros((N, 2), np.float32)

    def lados(f, g=1.0):
        for c in (0, 1):
            x[:, c] += f(c) * g

    def trino(r):
        d = r.uniform(.05, .14)
        t = np.arange(int(d * SR)) / SR
        a, b = r.uniform(2400, 4600), r.uniform(-9000, 9000)
        y = np.sin(2 * np.pi * (a * t + b * t * t / 2)) * np.sin(np.pi * t / d) ** 2
        k = int(r.integers(1, 5))
        return np.concatenate([np.concatenate([y, np.zeros(int(.05 * SR))]) for _ in range(k)]).astype(np.float32) * .3

    def grillo(r):
        t = np.arange(int(.5 * SR)) / SR
        return (np.sin(2 * np.pi * r.uniform(4100, 4700) * t) * (np.sin(2 * np.pi * 28 * t) > .2) * (t % .17 < .1) * np.sin(np.pi * t / .5)).astype(np.float32) * .16

    def gota(r):
        t = np.arange(int(.03 * SR)) / SR
        return (np.sin(2 * np.pi * r.uniform(1500, 5200) * t) * np.exp(-t * 220)).astype(np.float32) * .3

    def chispa(r):
        t = np.arange(int(.02 * SR)) / SR
        return (r.standard_normal(len(t)) * np.exp(-t * r.uniform(250, 900))).astype(np.float32) * .6

    def silaba(r):
        d = r.uniform(.12, .3)
        t = np.arange(int(d * SR)) / SR
        f = r.uniform(110, 240) * (1 + r.uniform(-.15, .15) * t / d)
        y = sum(np.sin(2 * np.pi * f * k * t) / k * np.exp(-((f * k - r.uniform(400, 1300)) / 500) ** 2) for k in range(1, 9))
        return (y * np.sin(np.pi * t / d)).astype(np.float32) * .3
    if tipo in ("lluvia", "tormenta"):
        lados(lambda c: _ruido(N, 700, 7000, c + 1), .42)
        lados(lambda c: _ruido(N, 120, 500, c + 5) * _onda(N, c + 3, 2, .4), .28)
        _siembra(x, gota, 380, 4)
        if tipo == "tormenta":
            for k, a in enumerate((4, 14)):
                y = efecto("trueno")[:N - a * SR] * .55
                x[a * SR:a * SR + len(y), k] += y
                x[a * SR:a * SR + len(y), 1 - k] += y * .6
    elif tipo == "mar":
        e = np.clip(np.sin(2 * np.pi * np.arange(N) / N * 3 - 1.2), 0, 1) ** 1.6
        lados(lambda c: _ruido(N, 250, 3800, c + 11) * (e * .8 + .1), .6)
        lados(lambda c: _ruido(N, 40, 260, c + 13) * (e * .5 + .5), .4)
    elif tipo == "rio":
        lados(lambda c: _ruido(N, 350, 2600, c + 21) * _onda(N, c + 22, .09, .45), .5)
        _siembra(x, gota, 260, 23)
    elif tipo in ("selva", "campo"):
        lados(lambda c: _ruido(N, 200, 1500, c + 31) * _onda(N, c + 32, 2.5, .2), .14)
        _siembra(x, trino, 46 if tipo == "selva" else 22, 33, (.2, .8))
        if tipo == "selva":
            _siembra(x, grillo, 40, 34, (.2, .7))
    elif tipo == "noche":
        lados(lambda c: _ruido(N, 100, 600, c + 41), .08)
        _siembra(x, grillo, 70, 42, (.3, 1))
    elif tipo == "viento":
        lados(lambda c: _ruido(N, 180, 700, c + 51) * _onda(N, c + 52, 1.8, .1) + _ruido(N, 700, 1300, c + 53) * _onda(N, c + 54, 1.4) ** 2 * .6, .7)
    elif tipo == "ciudad":
        lados(lambda c: _ruido(N, 40, 320, c + 61), .5)
        for k, a in enumerate((2, 8, 14, 18)):                 # carros que pasan
            t = np.arange(5 * SR) / SR
            y = _ruido(len(t), 120, 900, 63 + k) * np.exp(-((t - 2.5) / .9) ** 2) * .6
            p = np.clip(t / 5, 0, 1) if k % 2 else 1 - np.clip(t / 5, 0, 1)
            i = a * SR
            y, p = y[:N - i], p[:N - i]
            x[i:i + len(y), 0] += y * (1 - p) ** .5
            x[i:i + len(y), 1] += y * p ** .5
    elif tipo == "multitud":
        lados(lambda c: _ruido(N, 180, 1100, c + 71) * _onda(N, c + 72, .25, .5), .2)
        _siembra(x, silaba, 700, 73, (.1, .55))
    elif tipo == "fuego":
        lados(lambda c: _ruido(N, 60, 420, c + 81) * _onda(N, c + 82, .2, .4), .4)
        _siembra(x, chispa, 240, 83, (.1, .9))
    elif tipo in ("laboratorio", "espacio"):
        t = np.arange(N) / SR
        fs = (60, 120, 180.5) if tipo == "laboratorio" else (55, 82.4, 110.3, 164.6)
        lados(lambda c: sum(np.sin(2 * np.pi * f * t + c * k) * (.6 + .4 * np.sin(2 * np.pi * (.05 + .03 * k) * t + c)) / (k + 1) for k, f in enumerate(fs)).astype(np.float32), .3)
        if tipo == "laboratorio":
            lados(lambda c: _ruido(N, 500, 3000, c + 91), .06)
            _siembra(x, lambda r: (np.sin(2 * np.pi * r.choice((880, 1320)) * np.arange(int(.09 * SR)) / SR) * .22).astype(np.float32), 9, 92)
        else:
            lados(lambda c: _ruido(N, 300, 900, c + 93) * _onda(N, c + 94, 3), .14)
    u = np.linspace(0, np.pi / 2, m, dtype=np.float32)[:, None]
    x[:m] = x[:m] * np.sin(u) + x[n:] * np.cos(u)
    x = x[:n]
    return x / (np.abs(x).max() + 1e-9) if np.abs(x).max() > 0 else x


@functools.lru_cache(maxsize=16)
def efecto(tipo):
    import numpy as np

    def T(d):
        return np.arange(int(d * SR)) / SR

    def golpe(f, d, r, k=1.0):
        t = T(d)
        return np.sin(2 * np.pi * f * t) * np.exp(-t * r) + _ruido(len(t), 60, 1200, int(f)) * np.exp(-t * r * 2.2) * k

    def serie(partes, d):
        y = np.zeros(int(d * SR))
        for a, g, z in partes:
            i = int(a * SR)
            z = z[:len(y) - i]
            y[i:i + len(z)] += z * g
        return y
    if tipo == "puerta":
        t = T(.9)
        f = 170 + 90 * np.sin(2 * np.pi * 1.1 * t) + 30 * np.sin(2 * np.pi * 7 * t)
        cruje = (np.cumsum(f) / SR % 1 - .5) * np.sin(np.pi * t / .9) * _onda(len(t), 3, .03, .1) * .35
        y = serie([(0, 1, cruje), (.95, 1, golpe(85, .5, 13))], 1.6)
    elif tipo == "pasos":
        y = serie([(k * .52, (1, .8)[k % 2], golpe(95 + 18 * (k % 2), .2, 34, 1.4)) for k in range(5)], 2.8)
    elif tipo == "campana":
        t = T(3.2)
        y = sum(np.sin(2 * np.pi * 330 * r * t) * np.exp(-t * d) * g for r, d, g in ((1, 1.1, 1), (2, 1.6, .6), (2.4, 2.1, .5), (3, 2.6, .3), (4.5, 3.6, .25), (.5, .8, .4)))
    elif tipo == "trueno":
        n = int(4.5 * SR)
        t = np.arange(n) / SR
        y = _ruido(n, 25, 220, 7) * np.exp(-t * .9) * _onda(n, 8, .25, .35) + _ruido(n, 200, 2500, 9) * np.exp(-t * 7) * .6
        y *= np.minimum(1, t / .02)
    elif tipo == "aplausos":
        r = np.random.default_rng(5)
        y = np.zeros(int(3.4 * SR))
        for _ in range(900):
            c = r.standard_normal(500) * np.exp(-np.arange(500) / r.uniform(40, 110))
            i = int(r.integers(0, len(y) - 500))
            y[i:i + 500] += c * r.random()
        y = np.convolve(y, [1, -.6], "same") * np.minimum(1, T(3.4) / .4) * np.minimum(1, (3.4 - T(3.4)) / 1.3)
    elif tipo == "caballo":
        y = serie([(j * .56 + a, g, golpe(f, .09, 60, 1.6)) for j in range(5) for a, g, f in ((0, .8, 420), (.12, .6, 520), (.26, 1, 380))], 3.1)
    elif tipo == "canon":
        t = T(2.6)
        y = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.6) + _ruido(len(t), 40, 900, 12) * np.exp(-t * 3.4)
    elif tipo == "reloj":
        y = serie([(k * .5, (1, .7)[k % 2], golpe(1900 - 400 * (k % 2), .05, 130, .6)) for k in range(7)], 3.6)
    elif tipo == "magia":
        y = serie([(k * .075, 1 - k * .06, np.sin(2 * np.pi * f * T(1.2)) * np.exp(-T(1.2) * 4)) for k, f in enumerate((1047, 1319, 1568, 2093, 2637, 3136, 4186))], 1.8)
    elif tipo == "pagina":
        t = T(.45)
        y = _ruido(len(t), 900, 6500, 14) * (np.exp(-((t - .12) / .06) ** 2) + .7 * np.exp(-((t - .28) / .05) ** 2))
    elif tipo == "chapuzon":
        t = T(1.3)
        y = _ruido(len(t), 250, 4500, 15) * np.exp(-t * 4.5) * np.minimum(1, t / .015) + np.sin(2 * np.pi * np.cumsum(260 + 700 * t) / SR) * np.exp(-((t - .3) / .1) ** 2) * .3
    else:                                                     # latido
        y = serie([(k * .85 + a, g, golpe(52, .22, 20, .2)) for k in range(4) for a, g in ((0, 1), (.27, .7))], 3.6)
    return (y / (np.abs(y).max() + 1e-9)).astype(np.float32)


_NOTA = {"suspenso": (.5, (40, 41, 40, 43), (0, 7, 12, 13), 3.4), "alegre": (.27, (60, 65, 67, 60), (0, 4, 7, 12, 7, 4), 5), "calma": (.62, (57, 53, 60, 55), (0, 7, 12, 16), 2.2),
         "epica": (.32, (45, 41, 48, 43), (0, 0, 7, 12, 7, 12), 4), "misterio": (.55, (50, 51, 50, 46), (0, 6, 12, 15), 2.6), "triste": (.7, (57, 52, 53, 50), (0, 7, 12, 15), 2)}


@functools.lru_cache(maxsize=8)
def musica(tipo):
    """Una pieza corta que se repite: arpegio de cuerda pulsada, bajo y un fondo largo."""
    import numpy as np
    paso, bajos, dibujo, cae = _NOTA[tipo]
    por = 8
    n = int(paso * por * len(bajos) * SR)
    x = np.zeros((n + 3 * SR, 2), np.float32)

    def nota(m, d, r):
        t = np.arange(int(d * SR)) / SR
        f = 440 * 2 ** ((m - 69) / 12)
        return sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * r * k ** .6) / k ** 1.5 for k in range(1, 6)) * np.minimum(1, t / .006)
    for c, b in enumerate(bajos):
        t0 = c * por * paso
        for k in range(por):
            y = nota(b + 12 + dibujo[k % len(dibujo)], 2.2, cae) * (.55 if k % 2 else .75)
            i, p = int((t0 + k * paso) * SR), .5 + .32 * (-1) ** k
            x[i:i + len(y), 0] += y * (1 - p) ** .5
            x[i:i + len(y), 1] += y * p ** .5
        d = por * paso
        t = np.arange(int((d + .8) * SR)) / SR
        z = sum(np.sin(2 * np.pi * 440 * 2 ** ((b + s - 69) / 12) * (1 + e) * t) / (j + 1.4) for j, (s, e) in enumerate(((0, 0), (7, .001), (12, -.001)))) * np.minimum(1, t / .8) * np.clip((t[-1] - t) / .8, 0, 1) * .5
        i = int(t0 * SR)
        x[i:i + len(z)] += z[:, None].astype(np.float32)
    x[:3 * SR] += x[n:]
    x = x[:n]
    return x / np.abs(x).max()


def _repite(x, n):
    import numpy as np
    return np.tile(x, (n // len(x) + 1, 1))[:n]


def voz_como(x, como):
    """La voz tal como se oye en el lugar: de lejos, por un radio, en la cabeza."""
    import numpy as np
    if como == "normal" or not len(x):
        return x
    f = np.fft.rfft(x)
    q = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1)
    lo, hi, g = {"radio": (450, 2600, 1.0), "lejos": (250, 2400, .6), "pensando": (90, 5200, .85)}[como]
    y = np.fft.irfft(f / (1 + (lo / q) ** 4) / (1 + (q / hi) ** 4), len(x)).astype(np.float32)
    if como == "radio":
        y = np.tanh(y * 5) * .22 + _ruido(len(y), 900, 2600, 3) * .006
    else:
        out = np.concatenate([y, np.zeros(int(.7 * SR), np.float32)])
        for k in range(1, 6):
            d = int(k * (.083 if como == "lejos" else .12) * SR)
            out[d:d + len(y)] += y * (.42 ** k) * (1.2 if como == "lejos" else .8)
        y = out
    return y * g


def monta(g, voces):
    """voces: una onda por línea, en orden. → estéreo int16 y los segundos."""
    import numpy as np
    plan, t, k, esc = [], 0.0, 0, []
    for e in g["escenas"]:
        ini = t
        t += 2.6 if e["musica"] != "ninguna" else 1.4 if e["ambiente"] != "ninguno" else .4
        for x in e["lineas"]:
            if x["efecto"]:
                plan.append((t, x["efecto"], None))
                t += min(1.5, len(efecto(x["efecto"])) / SR * .6)
            v = voces[k]
            k += 1
            if v is not None and len(v):
                r = float(np.sqrt(np.mean(np.square(v[np.abs(v) > .02])))) if np.any(np.abs(v) > .02) else 1.0
                v = voz_como(v * min(.13 / max(r, 1e-4), .95 / (float(np.abs(v).max()) + 1e-6)), x["como"])
                plan.append((t, v, x["p"]["lado"]))
                t += len(v) / SR + (.28 if x["texto"].endswith("?") else .38)
        t += 1.0
        esc.append((ini, t, e))
        t += .25
    n = int((t + 1.5) * SR)
    voz, otro = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
    for a, x, lado in plan:
        i = int(a * SR)
        if lado is None:
            y = efecto(x)[:n - i] * .3
            otro[i:i + len(y)] += y[:, None]
        else:
            x = x[:n - i]
            p = (lado + 1) / 2
            voz[i:i + len(x), 0] += x * (1 - p) ** .5 * 1.414
            voz[i:i + len(x), 1] += x * p ** .5 * 1.414
    paso = 441
    h = np.abs(voz).max(1)
    h = h[:len(h) // paso * paso].reshape(-1, paso).max(1) > .01
    h = np.convolve(h.astype(np.float32), np.ones(45) / 45, "same")
    habla = np.interp(np.arange(n), np.arange(len(h)) * paso, np.clip(h * 1.6, 0, 1)).astype(np.float32)
    for a, b, e in esc:
        i, j = int(a * SR), min(n, int((b + .9) * SR))
        m = j - i
        env = np.minimum(1, np.minimum(np.arange(m) / (1.1 * SR), np.arange(m)[::-1] / (1.3 * SR))).astype(np.float32)[:, None]
        baja = habla[i:j, None]
        if e["ambiente"] != "ninguno":
            otro[i:j] += _repite(fondo(e["ambiente"]), m) * env * .26 * (1 - .5 * baja)
        if e["musica"] != "ninguna":
            otro[i:j] += _repite(musica(e["musica"]), m) * env * .3 * (1 - .8 * baja)
    return (np.tanh((voz + otro) * 1.15) * 31000).astype(np.int16), n / SR


__all__ = ["orden", "prompt", "limpia", "lineas", "fondo", "efecto", "musica", "voz_como", "monta", "AMBIENTES", "EFECTOS", "MUSICAS", "SR"]
