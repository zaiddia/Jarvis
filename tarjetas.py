"""12.117: tarjetas visuales en las respuestas (clima, divisas, partidos de fútbol y rutas). Lógica pura, sin Jarvis.

Como el modo de voz de ChatGPT, que muestra tarjetas para el clima, la bolsa, los deportes y los mapas: Jarvis dice la
respuesta en voz y además deja en el HUD una tarjeta con los datos. La tarjeta viaja como un bloque ```visual (12.81):
el HUD la dibuja con su propia plantilla, nada se ejecuta y todo el texto se escapa.

Fuentes (sin clave): el clima de Open-Meteo (el mismo de siempre), la TRM de datos.gov.co, el euro de open.er-api, los
partidos del marcador público de ESPN y las rutas de OSRM (OpenStreetMap). El enlace «Abrir ruta» es de Google Maps.
"""
import datetime
import json
import math
import re
import unicodedata
import urllib.parse

# ─────────────────────────────────────────────────────────────── comunes
DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")


def norm(t):
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", "".join(c for c in t if unicodedata.category(c) != "Mn"))).strip()


def block(card):
    """La tarjeta como bloque ```visual para el final de la respuesta (la voz no lo lee)."""
    return "\n\n```visual\n" + json.dumps(card, ensure_ascii=False) + "\n```"


# ─────────────────────────────────────────────────────────────── clima
ICON = {"sol": "☀️", "parcial": "⛅", "nube": "☁️", "niebla": "🌫️", "lluvia": "🌧️", "tormenta": "⛈️", "nieve": "❄️", "noche": "🌙"}


def wmo_icon(code, night=False):
    try:
        c = int(code)
    except (TypeError, ValueError):
        return ""
    if c in (0, 1):
        return "noche" if night else "sol"
    if c == 2:
        return "parcial"
    if c == 3:
        return "nube"
    if c in (45, 48):
        return "niebla"
    if c in (71, 73, 75, 77, 85, 86):
        return "nieve"
    if c >= 95:
        return "tormenta"
    if 51 <= c <= 82:
        return "lluvia"
    return "nube"


def weather_card(d, name, estados, day=0, now=None, hours=6):
    """De la respuesta de Open-Meteo → la tarjeta del clima (ahora, máx/mín, lluvia y las próximas horas)."""
    now = now or datetime.datetime.now()
    daily = d.get("daily") or {}

    def pick(key, i):
        v = (daily.get(key) or [None] * 3)
        return v[i] if i < len(v) else None
    card = {"tipo": "clima", "titulo": f"Clima en {name}" + (" · mañana" if day == 1 else ""),
            "max": pick("temperature_2m_max", day), "min": pick("temperature_2m_min", day),
            "lluvia": pick("precipitation_probability_max", day)}
    cur = d.get("current") or {}
    if day == 0 and cur:
        night = not 6 <= now.hour < 18
        card.update(temp=cur.get("temperature_2m"), sensacion=cur.get("apparent_temperature"),
                    humedad=cur.get("relative_humidity_2m"), viento=cur.get("wind_speed_10m"),
                    icono=wmo_icon(cur.get("weather_code"), night), estado=estados.get(cur.get("weather_code"), ""))
    else:
        code = pick("weather_code", day)
        card.update(icono=wmo_icon(code), estado=estados.get(code, ""))
    h = d.get("hourly") or {}
    times, temps = h.get("time") or [], h.get("temperature_2m") or []
    rains, codes = h.get("precipitation_probability") or [], h.get("weather_code") or []
    if day == 0:
        start, step = now.replace(minute=0, second=0, microsecond=0) + datetime.timedelta(hours=1), 1
    else:
        start, step = datetime.datetime.combine(now.date() + datetime.timedelta(days=day), datetime.time(7)), 3
    out = []
    for i, tx in enumerate(times):
        try:
            tm = datetime.datetime.fromisoformat(str(tx))
        except ValueError:
            continue
        if tm < start or (tm - start).seconds // 3600 % step:
            continue
        out.append({"h": _hour_label(tm), "t": temps[i] if i < len(temps) else None, "ll": rains[i] if i < len(rains) else None,
                    "i": wmo_icon(codes[i] if i < len(codes) else None, not 6 <= tm.hour < 18)})
        if len(out) >= hours:
            break
    card["horas"] = out
    return card


def _hour_label(tm):
    h = tm.hour % 12 or 12
    return f"{h} {'am' if tm.hour < 12 else 'pm'}"


# ─────────────────────────────────────────────────────────────── divisas
TRM_HIST_URL = "https://www.datos.gov.co/resource/32sa-8pi3.json?$limit=10&$order=vigenciadesde%20DESC"


def parse_trm_hist(data):
    """datos.gov.co (las últimas TRM) → [(fecha, valor)] de la más vieja a la más nueva."""
    out = []
    for row in data or []:
        try:
            out.append((str(row.get("vigenciadesde", ""))[:10], float(row["valor"])))
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out)


def money_card(trm, hist=None, euro=None):
    """La tarjeta del dólar (TRM), con la variación frente al día anterior y la tendencia de los últimos días."""
    hist = [v for _d, v in (hist or [])][-8:]
    prev = hist[-2] if len(hist) >= 2 else None
    card = {"tipo": "divisas", "titulo": "Dólar hoy (TRM)", "valor": round(float(trm), 2)}
    if prev:
        card["cambio"] = round(float(trm) - prev, 2)
        card["pct"] = round((float(trm) - prev) / prev * 100, 2)
    if len(hist) >= 3:
        card["serie"] = [round(v, 2) for v in hist]
    if euro:
        card["euro"] = round(float(euro), 2)
    return card


# ─────────────────────────────────────────────────────────────── fútbol
ESPN = "https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard"
LIGAS = ("col.1", "col.copa", "conmebol.libertadores", "conmebol.sudamericana", "fifa.worldq.conmebol", "fifa.friendly",
         "fifa.world", "conmebol.america", "esp.1", "eng.1", "ita.1", "ger.1", "fra.1", "uefa.champions", "arg.1",
         "bra.1", "usa.1", "mex.1")
ALIAS = {          # cómo se dice → cómo lo escribe el marcador
    "america": "america de cali", "el america": "america de cali", "la mechita": "america de cali",
    "cali": "deportivo cali", "el deportivo cali": "deportivo cali", "nacional": "atletico nacional", "el verde": "atletico nacional",
    "medellin": "independiente medellin", "el dim": "independiente medellin", "dim": "independiente medellin",
    "santa fe": "independiente santa fe", "millos": "millonarios", "junior": "junior", "el junior": "junior",
    "tolima": "deportes tolima", "pereira": "deportivo pereira", "bucaramanga": "atletico bucaramanga",
    "once caldas": "once caldas", "pasto": "deportivo pasto", "la seleccion": "colombia", "la seleccion colombia": "colombia",
    "real": "real madrid", "el real": "real madrid", "barca": "barcelona", "el barca": "barcelona", "psg": "paris saint germain",
    "la juve": "juventus", "el city": "manchester city", "el united": "manchester united", "boca": "boca juniors",
    "river": "river plate", "el inter": "internazionale",
}
KNOWN = set(ALIAS.values()) | {"millonarios", "colombia", "real madrid", "barcelona", "liverpool", "arsenal", "chelsea",
                               "manchester city", "manchester united", "juventus", "milan", "internazionale", "bayern munich",
                               "atletico madrid", "boca juniors", "river plate", "flamengo", "palmeiras", "inter miami",
                               "argentina", "brasil", "brazil", "uruguay", "ecuador", "peru", "chile", "paraguay", "venezuela",
                               "bolivia", "mexico", "estados unidos", "envigado", "aguilas doradas", "la equidad", "jaguares",
                               "alianza", "fortaleza", "llaneros", "boyaca chico", "union magdalena", "deportes quindio",
                               "atletico huila", "patriotas", "cucuta"}
_SPORT = re.compile(r"^(?:y )?(?:como (?:quedo|quedaron|va|van|termino|terminaron|salio)|cuanto (?:quedo|van|va)|"
                    r"(?:el |cual fue el |dame el )?(?:resultado|marcador)(?: del partido)?(?: de| del)?|"
                    r"(?:a que hora|cuando|contra quien) juega|(?:quien gano|gano)(?: el partido)?(?: de| del)?)\s+"
                    r"(?:el partido (?:de|del)\s+)?(?:el |la |los |las )?(.{2,40}?)\??$")
_SPORT_WORDS = re.compile(r"\b(?:partido|marcador|resultado|juega|gano|golea|gol(?:es)?)\b")


def sport_query(t):
    """«¿cómo quedó el América?» → "america de cali"; None si la frase no es de fútbol."""
    m = _SPORT.match(norm(t))
    if not m:
        return None
    team = norm(m.group(1))
    team = re.sub(r"^(?:partido (?:de|del) )", "", team)
    full = ALIAS.get(team) or ALIAS.get("el " + team) or team
    if full in KNOWN or _SPORT_WORDS.search(norm(t)):
        return full
    return None


def scoreboard_url(liga, today=None, back=7, ahead=7):
    today = today or datetime.date.today()
    a, b = today - datetime.timedelta(days=back), today + datetime.timedelta(days=ahead)
    return ESPN.format(liga=liga) + "?" + urllib.parse.urlencode({"dates": f"{a:%Y%m%d}-{b:%Y%m%d}", "lang": "es"})


def _team_names(team):
    return {norm(team.get(k, "")) for k in ("displayName", "shortDisplayName", "name", "location", "abbreviation") if team.get(k)}


def _matches(team_q, team):
    q = norm(team_q)
    for n in _team_names(team):
        if not n:
            continue
        if n == q or (len(q) >= 4 and (q in n.split() or q in n or n in q)):
            return True
    return False


def parse_events(data, league_name=""):
    """El marcador de ESPN → partidos [{liga, fecha, estado, local, visitante, gl, gv, detalle}]."""
    out = []
    lname = league_name or ((data or {}).get("leagues") or [{}])[0].get("name", "")
    for ev in (data or {}).get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        cs = comp.get("competitors") or []
        if len(cs) != 2:
            continue
        home = next((c for c in cs if c.get("homeAway") == "home"), cs[0])
        away = next((c for c in cs if c is not home), cs[1])
        st = ((comp.get("status") or ev.get("status") or {}).get("type") or {})
        out.append({"liga": lname, "fecha": str(ev.get("date", "")), "estado": st.get("state", "pre"),
                    "detalle": st.get("shortDetail") or st.get("detail") or "",
                    "local": home.get("team") or {}, "visitante": away.get("team") or {},
                    "gl": str(home.get("score", "")), "gv": str(away.get("score", ""))})
    return out


def find_match(events, team_q, now=None):
    """El partido que interesa: el que se juega ahora; si no, el último terminado; si no, el próximo."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    mine = [e for e in events if _matches(team_q, e["local"]) or _matches(team_q, e["visitante"])]
    if not mine:
        return None

    def when(e):
        try:
            return datetime.datetime.fromisoformat(e["fecha"].replace("Z", "+00:00"))
        except ValueError:
            return now
    live = [e for e in mine if e["estado"] == "in"]
    if live:
        return live[0]
    done = sorted((e for e in mine if e["estado"] == "post"), key=when)
    nxt = sorted((e for e in mine if e["estado"] == "pre" and when(e) >= now - datetime.timedelta(hours=3)), key=when)
    if done and (not nxt or now - when(done[-1]) < datetime.timedelta(days=4)):
        return done[-1]
    return nxt[0] if nxt else (done[-1] if done else None)


def _tname(team):
    return team.get("shortDisplayName") or team.get("displayName") or team.get("name") or "?"


def _local_time(iso, tz_hours=-5):
    try:
        d = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(datetime.timezone(datetime.timedelta(hours=tz_hours)))
    except ValueError:
        return None
    return d


def match_spoken(e, today=None):
    a, b = _tname(e["local"]), _tname(e["visitante"])
    if e["estado"] == "in":
        return f"Van {a} {e['gl']}, {b} {e['gv']} ({e['detalle'] or 'en juego'})."
    if e["estado"] == "post":
        gl, gv = _int(e["gl"]), _int(e["gv"])
        if gl is not None and gv is not None:
            if gl == gv:
                res = f"Empataron {gl} a {gv}"
            else:
                win, lose = (a, b) if gl > gv else (b, a)
                res = f"Ganó {win} {max(gl, gv)} a {min(gl, gv)} contra {lose}"
            d = _local_time(e["fecha"])
            return res + (f" ({_day_word(d.date(), today)})." if d else ".")
        return f"{a} {e['gl']}, {b} {e['gv']}."
    d = _local_time(e["fecha"])
    if d:
        return f"{a} contra {b}: {_day_word(d.date(), today)} a las {_hour_label(d)}" + (f", por {e['liga']}." if e["liga"] else ".")
    return f"{a} contra {b}: aún no empieza."


def _int(s):
    try:
        return int(s)
    except (TypeError, ValueError):
        return None


def _day_word(d, today=None):
    today = today or datetime.date.today()
    delta = (d - today).days
    if delta == 0:
        return "hoy"
    if delta == -1:
        return "ayer"
    if delta == 1:
        return "mañana"
    return f"el {DIAS[d.weekday()]} {d.day}"


def match_card(e):
    d = _local_time(e["fecha"])
    card = {"tipo": "partido", "titulo": e["liga"] or "Fútbol", "local": _tname(e["local"]), "visitante": _tname(e["visitante"]),
            "estado": e["estado"], "detalle": e["detalle"]}
    if e["estado"] != "pre":
        card.update(gl=e["gl"], gv=e["gv"])
    if d:
        card["cuando"] = f"{_day_word(d.date())} · {_hour_label(d)}"
    for side, key in (("local", "logo_l"), ("visitante", "logo_v")):
        logo = str(e[side].get("logo") or "")
        if logo.startswith("https://a.espncdn.com/"):
            card[key] = logo
    return card


# ─────────────────────────────────────────────────────────────── rutas
OSRM = "https://router.project-osrm.org/route/v1/driving/{a};{b}?overview=false"
_ROUTE = re.compile(r"^(?:y )?(?:como (?:llego|llegar|voy|ir) (?:a|al|hasta|hasta el|hasta la)|"
                    r"(?:dame |muestrame |traza |hazme )?(?:la )?ruta (?:a|al|hacia|hasta|para ir a|para llegar a)|"
                    r"a cuanto (?:queda|esta|estoy de)|(?:que tan|qué tan) lejos (?:queda|esta)|que distancia hay (?:a|hasta)|"
                    r"cuanto (?:me demoro|se demora uno|tardo|hay) (?:a|al|hasta|en llegar a)|distancia (?:a|hasta))\s+"
                    r"(?:el |la |los |las )?(.{2,60}?)\??$")


def route_query(t):
    m = _ROUTE.match(norm(t))
    return m.group(1).strip() if m else None


def maps_link(dest, origin=""):
    q = {"api": 1, "destination": dest}
    if origin:
        q["origin"] = origin
    return "https://www.google.com/maps/dir/?" + urllib.parse.urlencode(q)


def haversine_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def osrm_url(a, b):
    return OSRM.format(a=f"{a[1]:.5f},{a[0]:.5f}", b=f"{b[1]:.5f},{b[0]:.5f}")


def parse_osrm(data):
    """→ (km, minutos) o None."""
    try:
        r = (data or {})["routes"][0]
        return round(r["distance"] / 1000, 1), int(round(r["duration"] / 60))
    except (KeyError, IndexError, TypeError):
        return None


def duration_text(mins):
    if mins < 60:
        return f"{mins} minutos"
    h, m = divmod(mins, 60)
    return f"{h} hora{'s' if h > 1 else ''}" + (f" y {m} minutos" if m else "")


def route_card(dest, origin_name="", km=None, mins=None, straight=False):
    card = {"tipo": "ruta", "titulo": f"Ruta a {dest}", "destino": dest, "origen": origin_name,
            "enlace": maps_link(dest, origin_name if km is not None else "")}
    if km is not None:
        card["km"] = km
        card["recta"] = bool(straight)
    if mins is not None:
        card["min"] = mins
        card["dur"] = duration_text(mins)
    return card


__all__ = ["block", "weather_card", "wmo_icon", "ICON", "money_card", "parse_trm_hist", "TRM_HIST_URL", "LIGAS",
           "sport_query", "scoreboard_url", "parse_events", "find_match", "match_spoken", "match_card", "route_query",
           "maps_link", "haversine_km", "osrm_url", "parse_osrm", "duration_text", "route_card"]
