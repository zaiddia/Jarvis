"""12.101 (lógica pura): modo cine, proyectar la pantalla en la tele, sonidos para concentrarse o dormir y oficios de
la casa repartidos. Lo que toca Windows, el audio y la tele está en nucleo/velada101.py.
"""
import datetime
import re
import unicodedata

# ════════════════════════════════════════════════════════════════ 1. MODO CINE
CINE_ON = re.compile(r"\bmodo (?:cine|pelicula)\b(?!\s+(?:apagado|off))|\bnoche de (?:pelicula|cine)\b|"
                     r"\bvamos a ver (?:una|la) pelicula\b|\bhora de (?:la pelicula|ver una pelicula)\b")
CINE_OFF = re.compile(r"\b(?:se acabo|termino|ya termino|ya se acabo)\s+la pelicula\b|\b(?:sal|salir|quita|termina|apaga|desactiva)\w*\s+"
                      r"(?:del?\s+)?(?:el\s+)?modo (?:cine|pelicula)\b|\bfin del modo cine\b")
CINE_APPS = r"(netflix|youtube|disney plus|disney\+?|prime video|amazon prime|prime|max|hbo max|star plus|paramount|vix|plex)"


def cine_parse(t):
    if CINE_OFF.search(t):
        return ("salir", None)
    if CINE_ON.search(t):
        m = re.search(rf"\b(?:en|con|por)\s+{CINE_APPS}\b", t)
        return ("entrar", m.group(1) if m else None)
    return None


PROY_ON = re.compile(r"\b(?:proyecta|proyectame|duplica|manda|pasa|comparte|transmite)\w*\s+(?:mi |la )?pantalla\s+(?:del computador\s+)?"
                     r"(?:a|en|al)\s+(?:la |el )?(?:tele|televisor|tv)\b|\bproyectar (?:en|a) (?:la )?(?:tele|televisor)\b")
PROY_OFF = re.compile(r"\b(?:deja de|para de|ya no|corta|termina)\s+(?:proyectar|transmitir|duplicar)\b|\bquita la pantalla de la tele\b")
PROY_MODE = re.compile(r"\b(?:pon|deja)\s+(?:la pantalla\s+)?(duplicada|extendida|solo en la tele|solo en el computador)\b|"
                       r"\b(duplica|extiende)\s+la pantalla\b")


def proy_parse(t):
    if PROY_OFF.search(t):
        return ("parar", None)
    if PROY_ON.search(t):
        return ("proyectar", None)
    m = PROY_MODE.search(t)
    if m:
        w = m.group(1) or m.group(2)
        mode = {"duplicada": "clone", "duplica": "clone", "extendida": "extend", "extiende": "extend",
                "solo en la tele": "external", "solo en el computador": "internal"}[w]
        return ("modo", mode)
    return None


# ════════════════════════════════════════════════════════════════ 2. SONIDOS
SOUNDS = {"lluvia": "lluvia", "llovizna": "lluvia", "aguacero": "lluvia", "mar": "mar", "olas": "mar", "playa": "mar",
          "rio": "rio", "quebrada": "rio", "arroyo": "rio", "viento": "viento", "fogata": "fogata", "chimenea": "fogata",
          "fuego": "fogata", "ventilador": "ventilador", "ruido blanco": "blanco", "ruido rosa": "rosa", "ruido marron": "marron",
          "ruido cafe": "marron"}
SOUND_NAMES = {"lluvia": "lluvia", "mar": "olas del mar", "rio": "río", "viento": "viento", "fogata": "fogata",
               "ventilador": "ventilador", "blanco": "ruido blanco", "rosa": "ruido rosa", "marron": "ruido marrón"}
_SND_WORDS = "|".join(sorted(SOUNDS, key=len, reverse=True))
SND_ON = re.compile(rf"\b(?:pon|ponme|reproduce|quiero|activa)\s+(?:un |una |el |la |sonido de |sonidos de |ruido de )*(?:el |la |los )?({_SND_WORDS})\b|"
                    rf"\bsonido(?:s)? (?:de |del )?(?:la |el )?({_SND_WORDS})\b|"
                    r"\b(?:pon|ponme|quiero)\s+(?:un |unos )?(?:sonido|sonidos|ruido)\s+(?:para|de)\s+(dormir|concentrarme|estudiar|trabajar|relajarme)\b|"
                    r"\bsonidos? (?:para|de)\s+(dormir|concentrarme|estudiar|trabajar|relajarme)\b")
SND_OFF = re.compile(rf"\b(?:quita|apaga|para|deten|detener|silencia)\w*\s+(?:el |la |los )?(?:sonido|sonidos|ruido|{_SND_WORDS})\b(?!\s+de la tele)|"
                     r"\bya no (?:quiero )?(?:el )?(?:sonido|ruido)\b")
SND_VOL = re.compile(r"\b(sube|subele|baja|bajale)\s+(?:el |al )?(?:volumen (?:del |de la |de los )?)?(?:sonido|ruido|lluvia|mar|rio|fogata|ventilador|viento)\b")


def snd_minutes(t):
    m = re.search(r"\bpor\s+(\d{1,3}|una|media|dos|tres)\s+(hora|horas|minuto|minutos)\b", t)
    if m:
        n = {"una": 1, "media": 0.5, "dos": 2, "tres": 3}.get(m.group(1)) or float(m.group(1))
        return max(1, min(600, round(n * 60 if m.group(2).startswith("hora") else n)))
    if re.search(r"\bpara dormir\b", t):
        return 45
    return 0


def snd_parse(t):
    solo = re.fullmatch(r"(?:jarvis\s+)?(ruido (?:blanco|rosa|marron|cafe))(?:\s+por .+)?", t)
    if solo:
        return ("sonar", {"tipo": SOUNDS[solo.group(1)], "minutos": snd_minutes(t), "tele": False})
    if SND_OFF.search(t):
        return ("parar", None)
    m = SND_VOL.search(t)
    if m:
        return ("volumen", 1 if m.group(1).startswith("sub") else -1)
    m = SND_ON.search(t)
    if m:
        word = m.group(1) or m.group(2)
        purpose = m.group(3) or m.group(4)
        kind = SOUNDS[word] if word else ("marron" if purpose == "dormir" else "lluvia" if purpose == "relajarme" else "rosa")
        tele = bool(re.search(r"\ben (?:la )?(?:tele|televisor|tv)\b", t))
        return ("sonar", {"tipo": kind, "minutos": snd_minutes(t), "tele": tele})
    return None


def synth(kind, seconds=60, sr=22050, seed=7):
    """Genera el sonido (numpy float32, mono, entre -1 y 1) de forma que se pueda repetir sin que se note el empalme:
    todo se arma en frecuencia o con envolventes cuyo período cabe exacto en la duración."""
    import numpy as np
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    f = np.maximum(freqs, 1.0)

    def colored(power, lo=0.0, hi=None, slope=6.0):
        spec = rng.standard_normal(len(freqs)) + 1j * rng.standard_normal(len(freqs))
        shape = 1 / f ** (power / 2)
        if lo:
            shape *= 1 / (1 + (lo / f) ** slope)
        if hi:
            shape *= 1 / (1 + (f / hi) ** slope)
        shape[0] = 0
        x = np.fft.irfft(spec * shape, n)
        return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)

    t = np.arange(n) / sr

    def env(periods_s, depth=0.5, floor=0.0):
        """Envolvente lenta y periódica (los períodos se ajustan para caber exactos en la duración)."""
        e = np.zeros(n)
        for p in periods_s:
            k = max(1, round(seconds / p))
            e += np.sin(2 * np.pi * k * t / seconds + rng.uniform(0, 2 * np.pi))
        e = (e - e.min()) / (e.max() - e.min() + 1e-12)
        return floor + (1 - floor) * (1 - depth + depth * e)

    def impulses(rate, dur_ms, lo, hi, amp=1.0):
        out = np.zeros(n)
        count = int(rate * seconds)
        L = int(sr * dur_ms / 1000)
        kern_t = np.arange(L) / sr
        for pos in rng.integers(0, n, count):
            fr = rng.uniform(lo, hi)
            a = amp * rng.uniform(0.2, 1.0)
            k = a * np.exp(-kern_t * (1000 / dur_ms) * 4) * np.sin(2 * np.pi * fr * kern_t + rng.uniform(0, 6.28))
            idx = (pos + np.arange(L)) % n                          # da la vuelta: el empalme no se nota
            out[idx] += k
        return out

    if kind == "blanco":
        x = colored(0)
    elif kind == "rosa":
        x = colored(1)
    elif kind == "marron":
        x = colored(2, lo=20)
    elif kind == "lluvia":
        x = colored(0.6, lo=400, hi=9000) * env([7, 13], 0.25) + 0.9 * impulses(180, 12, 1500, 6000)
    elif kind == "mar":
        x = colored(1.6, lo=40, hi=2500) * env([9, 12, 15], 0.85, 0.08)
    elif kind == "rio":
        x = colored(0.9, lo=200, hi=4000) * env([0.7, 1.3, 2.9], 0.2) + 0.25 * impulses(40, 25, 300, 1200)
    elif kind == "viento":
        x = colored(2, lo=60, hi=1200) * env([6, 11, 17], 0.8, 0.15)
    elif kind == "fogata":
        x = 0.6 * colored(2, lo=30, hi=700) + 1.4 * impulses(6, 18, 800, 4000) + 0.5 * impulses(25, 6, 2000, 7000)
    elif kind == "ventilador":
        x = colored(1.5, lo=60, hi=3000) + 0.15 * np.sin(2 * np.pi * round(118 * seconds) / seconds * t)
    else:
        raise ValueError(kind)
    x = x / (np.max(np.abs(x)) + 1e-12) * 0.6
    return x.astype(np.float32)


def wav_bytes(samples, sr=22050):
    """float32 [-1, 1] → archivo WAV de 16 bits."""
    import io
    import wave

    import numpy as np
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


# ════════════════════════════════════════════════════════════════ 3. OFICIOS DE LA CASA
def _join_es(parts):
    parts = [str(p) for p in parts if p]
    return "" if not parts else parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " y " + parts[-1]


def _plain(s):
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower().strip()


def names_from(raw_text, norm_part):
    """«sofia, juan y ana» (normalizado) → ["Sofía", "Juan", "Ana"], con las tildes de lo que se dijo. Las comas se
    buscan en lo que se dijo (al normalizar se pierden)."""
    words = re.findall(r"[^\W\d_]+", raw_text or "")
    disp = {_plain(w): w[:1].upper() + w[1:] for w in words}
    raw = re.sub(r"[^a-z, ]", " ", _plain(raw_text))
    nw = norm_part.split()
    seg = norm_part
    if nw:
        i = raw.find(nw[0])
        j = raw.rfind(nw[-1])
        if 0 <= i <= j:
            seg = raw[i:j + len(nw[-1])]
    out = []
    for p in re.split(r"\s*(?:,|\by\b|\be\b)\s*", seg):
        p = p.strip()
        if p and p not in ("yo", "mi"):
            out.append(" ".join(disp.get(w, w.title()) for w in p.split()))
        elif p in ("yo", "mi"):
            out.append("Yo")
    return [x for x in out if x]


def period_index(freq, day):
    """Número del turno: cada día o cada semana (de lunes a domingo)."""
    return day.toordinal() if freq == "dia" else (day - datetime.timedelta(days=day.weekday())).toordinal() // 7


def whose_turn(chore, day):
    people = chore["personas"]
    if not people:
        return ""
    return people[(period_index(chore["frecuencia"], day) + chore.get("desfase", 0)) % len(people)]


def set_turn(chore, person, day):
    """«A Sofía le toca esta semana» → ajusta el desfase para que el turno de hoy sea de ella."""
    people = [_plain(p) for p in chore["personas"]]
    i = people.index(_plain(person))
    chore["desfase"] = (i - period_index(chore["frecuencia"], day)) % len(people)


def done_key(chore, day):
    return f"{_plain(chore['nombre'])}|{period_index(chore['frecuencia'], day)}"


def find_chore(chores, text):
    """El oficio que mejor coincide con lo que se dijo («la loza» → «lavar la loza»)."""
    stop = {"el", "la", "los", "las", "de", "del", "a", "al", "y", "ya", "lo", "le", "que", "oficio", "toca", "hoy", "semana", "esta", "en"}
    want = {w for w in re.findall(r"[a-z]+", _plain(text)) if w not in stop and len(w) > 2}
    best, score = None, 0
    for c in chores:
        have = {w for w in re.findall(r"[a-z]+", _plain(c["nombre"])) if w not in stop and len(w) > 2}
        s = len(want & have) + 0.5 * sum(1 for w in want for h in have if w != h and (w[:4] == h[:4]))
        if s > score:
            best, score = c, s
    return best


def find_person(people, text):
    t = _plain(text)
    return next((p for p in people if re.search(rf"\b{re.escape(_plain(p))}\b", t)), "")


OF_ADD = re.compile(r"\b(?:agrega|anade|crea|pon|anota)\s+(?:el |un )?oficio\s+(?:de\s+)?(.+?)\s+(?:para|entre|a)\s+(.+?)"
                    r"(?:\s+(cada dia|todos los dias|diario|cada semana|semanal|por semana|por dia))?$|"
                    r"^(?:jarvis\s+)?(.+?)\s+(?:se turnan|lo hacen por turnos|se rotan)\s+(.+?)(?:\s+(cada dia|todos los dias|diario|cada semana|semanal))?$")
OF_SET = re.compile(r"\ba\s+([a-z]+(?: [a-z]+)?)\s+le toca\s+(.+?)\s+(?:esta semana|hoy)\b")
OF_WHO = re.compile(r"\ba quien le toca\s+(.+?)(?:\s+(?:hoy|esta semana|manana))?$")
OF_WHAT = re.compile(r"\bque (?:oficios? )?le toca (?:hoy |esta semana )?a\s+([a-z]+)\b|\bque oficios? tiene\s+([a-z]+)\b")
OF_DONE = re.compile(r"^(?:jarvis\s+)?(?!jarvis\b)([a-z]+)\s+ya\s+(.+)$|\bya (?:se )?(?:hizo|hicieron|esta hecho|quedo hecho)\s+(?:el oficio de\s+)?(.+)$|"
                     r"\bmarca (?:como )?hecho\s+(?:el oficio de\s+)?(.+)$")
OF_LIST = re.compile(r"\bque oficios faltan\b|\boficios (?:de la casa|pendientes)\b|\bcuales son los oficios\b|\bmuestrame los oficios\b|"
                     r"\bcomo van los oficios\b")
OF_DEL = re.compile(r"\b(?:quita|borra|elimina)\s+el oficio\s+(?:de\s+)?(.+)$")


def of_parse(t):
    m = OF_DEL.search(t)
    if m:
        return ("quitar", m.group(1))
    m = OF_ADD.search(t)
    if m and ("oficio" in t or m.group(4)):
        g = m.groups()
        name, people, freq = (g[0], g[1], g[2]) if g[0] else (g[3], g[4], g[5])
        freq = "dia" if freq and ("dia" in freq) else "semana"
        return ("agregar", (name.strip(), people.strip(), freq))
    m = OF_SET.search(t)
    if m:
        return ("asignar", (m.group(1), m.group(2)))
    m = OF_WHO.search(t)
    if m:
        return ("quien", m.group(1))
    m = OF_WHAT.search(t)
    if m:
        return ("que", m.group(1) or m.group(2))
    if OF_LIST.search(t):
        return ("lista", None)
    m = OF_DONE.search(t)
    if m:
        if m.group(1):
            return ("hecho", (m.group(1), m.group(2)))
        return ("hecho", ("", m.group(3) or m.group(4)))
    return None


def of_summary(chores, done, day):
    """«Hoy: lavar la loza le toca a Sofía (falta); sacar la basura, a Juan (hecho)»."""
    if not chores:
        return "Todavía no hay oficios. Diga, por ejemplo, «agrega el oficio lavar la loza para Sofía y Juan cada día»."
    parts = []
    for c in chores:
        who = whose_turn(c, day)
        mark = "hecho" if done.get(done_key(c, day)) else "falta"
        when = "hoy" if c["frecuencia"] == "dia" else "esta semana"
        parts.append(f"{c['nombre']}, {when} le toca a {who} ({mark})")
    txt = "; ".join(parts) + "."
    return txt[:1].upper() + txt[1:]
