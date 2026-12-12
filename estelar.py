"""12.95: siete experiencias más para el aula. Lógica pura (sin Jarvis).

  1. Laboratorio espacial: la Estación Espacial en vivo, el peso en otros mundos, el viaje a Marte y lo que tarda la luz.
  2. Búsqueda del tesoro con QR por el colegio.
  3. Hologramas en pirámide (las medidas de la plantilla; el dibujo vive en la página).
  4. Micro:bit o Arduino en vivo: leer lo que mandan sus sensores.
  5. Música con matemáticas: dígitos de π y de e, Fibonacci, primos y las proporciones de Pitágoras.
  6. ¿Quién quiere ser matemático?: el concurso, con respuestas comprobadas con cálculo exacto.
  7. Laboratorio de datos reales: ajustar una recta, una parábola o una exponencial a datos de verdad.
"""
import datetime
import json
import math
import random
import re
import secrets
import time
import unicodedata


def plain(t):
    t = "".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t).strip()


def num(text):
    """«3,5» «-7/2» «1.200» «2 1/2»… → float o None."""
    s = str(text or "").strip().replace("−", "-").replace(" ", "")
    if not s:
        return None
    m = re.fullmatch(r"(-?\d+)/(\d+)", s)
    if m:
        return int(m.group(1)) / int(m.group(2)) if int(m.group(2)) else None
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):                 # 1.200 → mil doscientos
        s = s.replace(".", "")
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


# ════════════════════════════════════════════════════════════════ 1. LABORATORIO ESPACIAL
R_EARTH = 6371.0                    # km
CALI = (3.4516, -76.5320)
ISS_URL = "https://api.wheretheiss.at/v1/satellites/25544"
ISS_URL_2 = "http://api.open-notify.org/iss-now.json"
BODIES = {  # gravedad en la superficie (m/s²), de la NASA (fichas planetarias)
    "mercurio": ("Mercurio", 3.70), "venus": ("Venus", 8.87), "tierra": ("la Tierra", 9.81), "luna": ("la Luna", 1.62),
    "marte": ("Marte", 3.71), "jupiter": ("Júpiter", 24.79), "saturno": ("Saturno", 10.44), "urano": ("Urano", 8.87),
    "neptuno": ("Neptuno", 11.15), "pluton": ("Plutón", 0.62), "sol": ("el Sol", 274.0)}


def iss_parse(data):
    """wheretheiss.at u open-notify → {lat, lon, alt, vel, t} (alt en km, vel en km/h)."""
    if not isinstance(data, dict):
        return None
    try:
        if "latitude" in data:
            return {"lat": float(data["latitude"]), "lon": float(data["longitude"]), "alt": float(data.get("altitude", 420)),
                    "vel": float(data.get("velocity", 27600)), "t": int(data.get("timestamp", time.time()))}
        p = data["iss_position"]
        return {"lat": float(p["latitude"]), "lon": float(p["longitude"]), "alt": 420.0, "vel": 27600.0,
                "t": int(data.get("timestamp", time.time())), "aprox": True}
    except (KeyError, TypeError, ValueError):
        return None


def orbit_minutes(alt_km, vel_kmh):
    """Lo que tarda una vuelta: la circunferencia de la órbita entre la rapidez."""
    return 2 * math.pi * (R_EARTH + alt_km) / vel_kmh * 60


def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_EARTH * math.asin(min(1.0, math.sqrt(a)))


def iss_facts(iss):
    T = orbit_minutes(iss["alt"], iss["vel"])
    d = haversine(iss["lat"], iss["lon"], *CALI)
    return {"periodo_min": T, "vueltas_dia": 24 * 60 / T, "km_s": iss["vel"] / 3600, "a_cali_km": d,
            "cali_a_la_vista": d < 2000}


def find_body(text):
    t = plain(text)
    for k in BODIES:
        if re.search(rf"\b{k}\b", t):
            return k
    return None


def weight_on(mass_kg, body):
    name, g = BODIES[body]
    n = mass_kg * g
    return {"cuerpo": name, "newtons": n, "kg_tierra": n / 9.81}


def hohmann_days(a1=1.0, a2=1.524):
    """Viaje más económico entre dos órbitas circulares alrededor del Sol (radios en UA): media vuelta de la elipse de
    transferencia. Por la tercera ley de Kepler, T = a^1,5 años."""
    return 0.5 * 365.25 * ((a1 + a2) / 2) ** 1.5


def earth_mars_au(when=None):
    """Distancia Tierra–Marte aproximada (órbitas circulares en el mismo plano)."""
    when = when or datetime.datetime.now(datetime.timezone.utc)
    d = (when - datetime.datetime(2000, 1, 1, 12, tzinfo=datetime.timezone.utc)).total_seconds() / 86400
    le, lm = math.radians(100.464 + 0.9856474 * d), math.radians(355.453 + 0.5240208 * d)
    return math.sqrt(1 + 1.524 ** 2 - 2 * 1.524 * math.cos(le - lm))


def light_minutes(au):
    return au * 149597870.7 / 299792.458 / 60


# ════════════════════════════════════════════════════════════════ 2. BÚSQUEDA DEL TESORO
TEAM_NAMES = ["Águilas", "Cóndores", "Jaguares", "Delfines", "Colibríes", "Osos", "Tiburones", "Búhos"]


def hunt_prompt(tema, n, grado=""):
    return (f"Crea {n} problemas cortos de matemáticas sobre «{str(tema)[:100]}»" + (f" para {grado}" if grado else "") +
            ", de dificultad pareja, que se resuelvan en 2 a 4 minutos con lápiz y papel. Cada respuesta debe ser UN número "
            "(entero, decimal o fracción). Si se puede, agrega «calculo»: una expresión con números y + - * / ^ sqrt que dé la "
            "respuesta (para comprobarla). Responde SOLO un JSON: [{\"problema\": \"…\", \"respuesta\": \"…\", \"calculo\": \"…\"}]")


def check_calc(calc, value):
    """¿La expresión da ese valor? (con la graficadora: lista cerrada de símbolos, sin eval). None = no se pudo revisar."""
    if not calc:
        return None
    try:
        import graficadora
        got = graficadora.evaluate(graficadora.canonical(graficadora.from_speech(str(calc)))[0], 0)
    except Exception:                                         # noqa: BLE001
        return None
    return abs(got - value) <= 1e-6 * max(1.0, abs(value))


def parse_problems(raw, n):
    m = re.search(r"\[.*\]", str(raw or ""), re.S)
    if not m:
        return []
    try:
        items = json.loads(m.group(0))
    except ValueError:
        return []
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        p, r = str(it.get("problema", "")).strip(), num(it.get("respuesta"))
        if not p or r is None or check_calc(it.get("calculo"), r) is False:
            continue                                             # sin respuesta numérica o con un cálculo que no cuadra
        out.append({"problema": p[:500], "respuesta": r, "texto": str(it.get("respuesta")).strip()[:30]})
    return out[:n]


def new_hunt(tema, problems, places=None, teams=4):
    places = [str(p).strip()[:60] for p in (places or []) if str(p).strip()]
    st = [{"id": i, "token": secrets.token_urlsafe(6), "problema": p["problema"], "respuesta": p["respuesta"], "texto": p["texto"],
           "lugar": places[i] if i < len(places) else f"la tarjeta número {i + 1}"} for i, p in enumerate(problems)]
    teams = max(1, min(len(TEAM_NAMES), int(teams)))
    return {"code": secrets.token_urlsafe(5), "tema": str(tema)[:100], "estaciones": st, "creado": time.time(), "fin": None,
            "equipos": [{"nombre": TEAM_NAMES[i], "inicio": i % max(1, len(st)), "hechas": [], "errores": 0, "t_fin": None}
                        for i in range(teams)]}


def route(hunt, team_idx):
    n = len(hunt["estaciones"])
    s = hunt["equipos"][team_idx]["inicio"]
    return [(s + k) % n for k in range(n)]


def next_station(hunt, team_idx):
    done = hunt["equipos"][team_idx]["hechas"]
    for sid in route(hunt, team_idx):
        if sid not in done:
            return sid
    return None


def station_by_token(hunt, token):
    for s in hunt["estaciones"]:
        if secrets.compare_digest(s["token"], str(token or "")):
            return s
    return None


def same_answer(given, expected):
    g = num(given)
    return g is not None and abs(g - expected) <= max(1e-6, 0.005 * abs(expected))


def submit(hunt, team_idx, token, answer):
    st = station_by_token(hunt, token)
    if st is None or not (0 <= team_idx < len(hunt["equipos"])):
        return {"ok": False, "msg": "Esta tarjeta no es de esta búsqueda."}
    team = hunt["equipos"][team_idx]
    want = next_station(hunt, team_idx)
    if want is None:
        return {"ok": True, "fin": True, "msg": "¡Ya terminaron! Vuelvan al salón."}
    if st["id"] != want:
        return {"ok": False, "msg": f"Esta no es su tarjeta todavía. Ustedes buscan: {hunt['estaciones'][want]['lugar']}."}
    if not same_answer(answer, st["respuesta"]):
        team["errores"] += 1
        return {"ok": False, "msg": "Esa no es. Revisen el procedimiento e inténtenlo otra vez."}
    team["hechas"].append(st["id"])
    nxt = next_station(hunt, team_idx)
    if nxt is None:
        team["t_fin"] = time.time()
        pos = sum(1 for t in hunt["equipos"] if t["t_fin"])
        return {"ok": True, "fin": True, "msg": f"¡Correcto! Encontraron el tesoro: llegaron de {pos}.º. Vuelvan al salón."}
    return {"ok": True, "fin": False, "msg": f"¡Correcto! Siguiente pista: vayan a {hunt['estaciones'][nxt]['lugar']}."}


def board(hunt):
    n = len(hunt["estaciones"])
    rows = [{"nombre": t["nombre"], "hechas": len(t["hechas"]), "total": n, "errores": t["errores"],
             "min": round((t["t_fin"] - hunt["creado"]) / 60, 1) if t["t_fin"] else None} for t in hunt["equipos"]]
    return sorted(rows, key=lambda r: (-r["hechas"], r["min"] if r["min"] is not None else 1e9, r["errores"]))


# ════════════════════════════════════════════════════════════════ 3. HOLOGRAMA EN PIRÁMIDE
PYRAMID = {"celular": {"base": 60, "arriba": 10, "alto": 35}, "tableta": {"base": 120, "arriba": 20, "alto": 70}}   # mm
SOLIDS = {"cubo": "cubo", "tetraedro": "tetraedro", "octaedro": "octaedro", "dodecaedro": "dodecaedro", "icosaedro": "icosaedro",
          "piramide": "piramide", "prisma": "prisma", "cilindro": "cilindro", "cono": "cono", "esfera": "esfera", "toro": "toro"}


def find_solid(text):
    t = plain(text)
    for k in SOLIDS:
        if re.search(rf"\b{k}s?\b", t):
            return k
    return None


def trapezoid_side(base, top, height):
    """El lado inclinado del trapecio de la plantilla (mm)."""
    return math.hypot((base - top) / 2, height)


# ════════════════════════════════════════════════════════════════ 4. MICRO:BIT Y ARDUINO
KNOWN_VIDS = {0x0D28: "micro:bit", 0x2341: "Arduino", 0x2A03: "Arduino", 0x1A86: "Arduino (CH340)", 0x10C4: "Arduino (CP210x)",
              0x0403: "placa con chip FTDI"}
_PAIR = re.compile(r"([A-Za-zÁÉÍÓÚáéíóúñÑ_][\wÁÉÍÓÚáéíóúñÑ]*)\s*[:=]\s*(-?\d+(?:[.,]\d+)?)")


def parse_line(line):
    """«temp:23» «luz:120,temp:23.5» «23.5» «23.5,120» → {nombre: valor}. Lo que no se entiende → {}."""
    s = str(line or "").strip()
    if not s or len(s) > 200:
        return {}
    pairs = _PAIR.findall(s)
    if pairs:
        return {k[:20]: float(v.replace(",", ".")) for k, v in pairs}
    parts = [p for p in re.split(r"[;\t ]+|,(?=\s*-?\d)", s) if p]
    vals = []
    for p in parts:
        try:
            vals.append(float(p))
        except ValueError:
            return {}
    if len(vals) == 1:
        return {"valor": vals[0]}
    return {f"v{i + 1}": v for i, v in enumerate(vals[:6])}


def pick_port(ports):
    """ports: [(device, vid, descripción)] → (device, nombre) de la placa más probable, o (None, motivo)."""
    known = [(d, KNOWN_VIDS[v]) for d, v, _ in ports if v in KNOWN_VIDS]
    if known:
        return known[0]
    if len(ports) == 1:
        return ports[0][0], ports[0][2] or "la placa"
    return None, ("no veo ninguna placa conectada" if not ports else "hay varios puertos y no sé cuál es la placa")


MICROBIT_CODE = """// micro:bit (MakeCode, JavaScript): manda temperatura, luz e inclinación cada medio segundo
basic.forever(function () {
    serial.writeValue("temp", input.temperature())
    serial.writeValue("luz", input.lightLevel())
    serial.writeValue("incl", input.rotation(Rotation.Pitch))
    basic.pause(500)
})"""
ARDUINO_CODE = """// Arduino: manda la lectura del pin A0 (por ejemplo, una fotorresistencia) cada medio segundo
void setup() { Serial.begin(115200); }
void loop() {
  Serial.print("luz:");
  Serial.println(analogRead(A0));
  delay(500);
}"""


# ════════════════════════════════════════════════════════════════ 5. MÚSICA CON MATEMÁTICAS
def _arctan_inv(x, unity):
    total = term = unity // x
    x2, n, sign = x * x, 3, -1
    while term:
        term //= x2
        total += sign * (term // n)
        sign, n = -sign, n + 2
    return total


def pi_digits(n=500):
    """Los primeros n dígitos de π (fórmula de Machin, con enteros grandes)."""
    unity = 10 ** (n + 10)
    pi = 4 * (4 * _arctan_inv(5, unity) - _arctan_inv(239, unity))
    return str(pi // 10 ** 10)[:n]


def e_digits(n=500):
    unity = 10 ** (n + 10)
    total, term, k = 0, unity, 0
    while term:
        total += term
        k += 1
        term //= k
    return str(total // 10 ** 10)[:n]


def fibonacci(n=60):
    a, b, out = 1, 1, []
    for _ in range(n):
        out.append(a)
        a, b = b, a + b
    return out


def primes(n=100):
    out, k = [], 2
    while len(out) < n:
        if all(k % p for p in out if p * p <= k):
            out.append(k)
        k += 1
    return out


PYTHAGORAS = [  # (nombre, razón de frecuencias, longitud de cuerda)
    ("Unísono", "1:1", 1.0), ("Tono", "9:8", 8 / 9), ("Cuarta", "4:3", 3 / 4), ("Quinta", "3:2", 2 / 3), ("Octava", "2:1", 1 / 2)]
MUSIC_MODES = {"pi": r"\bpi\b|\bπ\b", "e": r"\bnumero e\b|\bde e\b|\bla e\b", "fibonacci": r"fibonacci",
               "primos": r"primos?", "pitagoras": r"pitagoras|monocordio|proporciones|intervalos"}


def find_music(text):
    t = plain(text)
    for k, rx in MUSIC_MODES.items():
        if re.search(rx, t):
            return k
    return None


# ════════════════════════════════════════════════════════════════ 6. ¿QUIÉN QUIERE SER MATEMÁTICO?
LADDER = [100, 200, 500, 1000, 2000, 5000, 10000, 50000, 250000, 1000000]
SAFE = {4, 9}                       # al pasar la 5.ª y la 10.ª, esos puntos ya no se pierden


def quiz_prompt(tema, grado=""):
    return (f"Crea 10 preguntas de selección múltiple sobre «{str(tema)[:100]}»" + (f" para {grado}" if grado else "") +
            " para un concurso tipo «¿Quién quiere ser millonario?» en un colegio de Colombia. De la más fácil (1) a la más "
            "difícil (10). Cada una con 4 opciones cortas, una sola correcta y distractores creíbles (errores típicos). Si la "
            "respuesta es un número, agrega «calculo»: una expresión con números y + - * / ^ sqrt que dé ese número. "
            "Responde SOLO un JSON: {\"preguntas\": [{\"pregunta\": \"…\", \"opciones\": [\"…\", \"…\", \"…\", \"…\"], "
            "\"correcta\": 0-3, \"explicacion\": \"una frase\", \"calculo\": \"…\"}]}")


def verify_question(q):
    """Si trae «calculo», el número correcto debe estar entre las opciones: si la IA marcó otra, se corrige; si no está,
    la pregunta se descarta. → pregunta (quizá corregida) o None."""
    calc = q.get("calculo")
    if not calc:
        return q
    try:
        import graficadora
        val = graficadora.evaluate(graficadora.canonical(graficadora.from_speech(str(calc)))[0], 0)
    except Exception:                                         # noqa: BLE001
        return q
    hits = [i for i, o in enumerate(q["opciones"]) if num(re.sub(r"[^\d.,/\-−]", "", o)) is not None
            and abs(num(re.sub(r"[^\d.,/\-−]", "", o)) - val) <= 1e-6 * max(1, abs(val))]
    if not hits:
        return None if any(num(re.sub(r"[^\d.,/\-−]", "", o)) is not None for o in q["opciones"]) else q
    if q["correcta"] not in hits:
        q = dict(q, correcta=hits[0], corregida=True)
    return q


def parse_quiz(raw):
    m = re.search(r"\{.*\}", str(raw or ""), re.S)
    if not m:
        return []
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return []
    out = []
    for q in d.get("preguntas") or []:
        if not isinstance(q, dict):
            continue
        ops = [str(o).strip()[:120] for o in q.get("opciones") or []]
        try:
            ok = int(q.get("correcta"))
        except (TypeError, ValueError):
            continue
        if len(ops) != 4 or len(set(ops)) != 4 or not (0 <= ok <= 3) or not str(q.get("pregunta", "")).strip():
            continue
        qq = verify_question({"pregunta": str(q["pregunta"]).strip()[:300], "opciones": ops, "correcta": ok,
                              "explicacion": str(q.get("explicacion", "")).strip()[:300], "calculo": q.get("calculo")})
        if qq:
            out.append(qq)
    return out[:10]


def new_quiz(tema, questions):
    return {"code": secrets.token_urlsafe(5), "tema": str(tema)[:100], "preguntas": questions, "i": 0, "estado": "pregunta",
            "elegida": None, "ocultas": [], "ayudas": {"5050": True, "publico": True, "jarvis": True}, "publico": {},
            "publico_abierto": False}


def guaranteed(i):
    """Los puntos que ya no se pierden si se falla en la pregunta i (0..9)."""
    safe = [k for k in SAFE if k < i]
    return LADDER[max(safe)] if safe else 0


def fifty(q, rng=None):
    rng = rng or random.Random()
    wrong = [i for i in range(4) if i != q["correcta"]]
    return sorted(rng.sample(wrong, 2))


def answer(game, idx):
    """→ (estado, texto). Estados: «bien», «fin_mal», «ganador»."""
    q = game["preguntas"][game["i"]]
    game["elegida"] = idx
    if idx == q["correcta"]:
        if game["i"] == len(game["preguntas"]) - 1:
            game["estado"] = "ganador"
            return "ganador", f"¡Correcto! ¡Ganaron {LADDER[game['i']]:,} puntos!".replace(",", ".")
        game["estado"] = "bien"
        return "bien", f"¡Correcto! Llevan {LADDER[game['i']]:,} puntos.".replace(",", ".")
    game["estado"] = "fin_mal"
    pts = guaranteed(game["i"])
    return "fin_mal", (f"No era esa: la correcta es la {'ABCD'[q['correcta']]}, {q['opciones'][q['correcta']]}. "
                       f"Se llevan {pts:,} puntos.".replace(",", "."))


def next_question(game):
    if game["estado"] != "bien":
        return False
    game.update(i=game["i"] + 1, estado="pregunta", elegida=None, ocultas=[], publico={}, publico_abierto=False)
    return True


def walk_away(game):
    pts = LADDER[game["i"] - 1] if game["i"] > 0 else 0
    game["estado"] = "retiro"
    return pts


def audience_vote(game, device, idx):
    if not game["publico_abierto"]:
        return False, "La votación del público está cerrada."
    device = re.sub(r"[^\w-]", "", str(device or ""))[:40]
    if len(device) < 8 or not (0 <= int(idx) <= 3) or int(idx) in game["ocultas"]:
        return False, "Elige una opción."
    if device not in game["publico"] and len(game["publico"]) >= 80:
        return False, "Ya votaron demasiados celulares."
    game["publico"][device] = int(idx)
    return True, "¡Voto recibido!"


def audience_tally(game):
    c = [0, 0, 0, 0]
    for v in game["publico"].values():
        c[v] += 1
    return c


_LETTER = re.compile(r"^(?:(?:la|es la|respuesta|opcion|elegimos la|escogemos la|vamos con la|marca la)\s+)?([abcd])(?:\s+(?:respuesta\s+)?final)?$")


def letter(t):
    m = _LETTER.match(plain(t))
    return "abcd".index(m.group(1)) if m else None


# ════════════════════════════════════════════════════════════════ 7. LABORATORIO DE DATOS REALES
def parse_points(text):
    """«1 2; 2 4,5; 3 9» o una por renglón («x y» o «x;y» o «x<TAB>y»). → [(x, y)]"""
    pts = []
    for chunk in re.split(r"[;\n]+|\)\s*,?\s*\(", str(text or "")):
        nums = re.findall(r"-?\d+(?:[.,]\d+)?", chunk)
        if len(nums) >= 2:
            x, y = num(nums[0]), num(nums[1])
            if x is not None and y is not None:
                pts.append((x, y))
    return pts[:500]


def _r2(xs, ys, f):
    my = sum(ys) / len(ys)
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - f(x)) ** 2 for x, y in zip(xs, ys))
    return 1 - ss_res / ss_tot if ss_tot > 0 else 1.0


def _solve3(a, b):
    """Gauss con pivote para 3×3."""
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-12:
            return None
        m[c], m[p] = m[p], m[c]
        for r in range(3):
            if r != c:
                k = m[r][c] / m[c][c]
                m[r] = [x - k * y for x, y in zip(m[r], m[c])]
    return [m[i][3] / m[i][i] for i in range(3)]


def fits(pts):
    """Recta, parábola y exponencial por mínimos cuadrados. → {modelo: {coef, r2, texto}}"""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    n = len(xs)
    out = {}
    if n < 2:
        return out
    sx, sy, sxx, sxy = sum(xs), sum(ys), sum(x * x for x in xs), sum(x * y for x, y in zip(xs, ys))
    den = n * sxx - sx * sx
    if abs(den) > 1e-12:
        m = (n * sxy - sx * sy) / den
        b = (sy - m * sx) / n
        out["lineal"] = {"coef": [m, b], "r2": _r2(xs, ys, lambda x: m * x + b), "texto": f"y = {_f(m)}x {_s(b)}"}
    if n >= 3:
        s = [sum(x ** k for x in xs) for k in range(5)]
        t = [sum(y * x ** k for x, y in zip(xs, ys)) for k in range(3)]
        sol = _solve3([[s[4], s[3], s[2]], [s[3], s[2], s[1]], [s[2], s[1], s[0]]], [t[2], t[1], t[0]])
        if sol:
            a, b, c = sol
            out["cuadratica"] = {"coef": [a, b, c], "r2": _r2(xs, ys, lambda x: a * x * x + b * x + c),
                                 "texto": f"y = {_f(a)}x² {_s(b)}x {_s(c)}"}
    if all(y > 0 for y in ys):
        ly = [math.log(y) for y in ys]
        sly, sxly = sum(ly), sum(x * v for x, v in zip(xs, ly))
        if abs(den) > 1e-12:
            k = (n * sxly - sx * sly) / den
            a = math.exp((sly - k * sx) / n)
            out["exponencial"] = {"coef": [a, k], "r2": _r2(xs, ys, lambda x: a * math.exp(k * x)),
                                  "texto": f"y = {_f(a)}·e^({_f(k)}x)"}
    return out


def predict(model, coef, x):
    if model == "lineal":
        return coef[0] * x + coef[1]
    if model == "cuadratica":
        return coef[0] * x * x + coef[1] * x + coef[2]
    return coef[0] * math.exp(coef[1] * x)


_PARAMS = {"lineal": 2, "cuadratica": 3, "exponencial": 2}


def best_fit(f, n=None):
    """El modelo que mejor explica los datos sin «hacer trampa»: se compara con el R² ajustado (la parábola tiene un
    coeficiente más y siempre se acomoda un poco mejor, aunque los datos sean una recta)."""
    if not f:
        return None
    if not n:
        return max(f, key=lambda k: f[k]["r2"])

    def adj(k):
        p = _PARAMS[k] - 1
        return f[k]["r2"] if n - p - 1 <= 0 else 1 - (1 - f[k]["r2"]) * (n - 1) / (n - p - 1)
    return max(f, key=adj)


def _f(v):
    return f"{v:.4g}".replace(".", ",")


def _s(v):
    return ("+ " if v >= 0 else "− ") + _f(abs(v))


WEATHER_URL = ("https://api.open-meteo.com/v1/forecast?latitude=3.45&longitude=-76.53&daily=temperature_2m_max,temperature_2m_min"
               "&past_days=30&forecast_days=1&timezone=America%2FBogota")
TRM_HIST_URL = "https://www.datos.gov.co/resource/32sa-8pi3.json?$limit=45&$order=vigenciadesde%20DESC"


def weather_points(data):
    d = (data or {}).get("daily") or {}
    days, tmax = d.get("time") or [], d.get("temperature_2m_max") or []
    pts = [(i + 1, float(v)) for i, v in enumerate(tmax[:len(days)]) if v is not None]
    return {"titulo": "Temperatura máxima en Cali (°C)", "x": "día", "y": "°C", "puntos": pts,
            "etiquetas": [str(x)[5:] for x in days[:len(pts)]]}


def trm_points(rows):
    rows = sorted([r for r in rows or [] if isinstance(r, dict) and r.get("valor")], key=lambda r: str(r.get("vigenciadesde", "")))
    pts = [(i + 1, float(r["valor"])) for i, r in enumerate(rows)]
    return {"titulo": "Dólar en Colombia: TRM (pesos)", "x": "día", "y": "pesos", "puntos": pts,
            "etiquetas": [str(r.get("vigenciadesde", ""))[5:10] for r in rows]}


__all__ = [n for n in dir() if not n.startswith("_") and n not in ("datetime", "json", "math", "random", "re", "secrets", "time",
                                                                      "unicodedata")]
