"""12.143 (lógica pura): doblar un video al español. De los subtítulos con tiempo a la voz de Jarvis, frase por frase, sin atropellarse."""
import re

import agenteweb as AW
import confianza

norm = AW.norm
MAX_VEL, SR = 1.35, 44100
_ORD = re.compile(r"^(?:jarvis )?(?:dobla|doblame|doblar|traduce|traduceme|pasa|pasame|pon|ponme) (?:el |este |ese |un |mi )?(?:video|pelicula|documental)(?: (?:que se llama |llamado |de |del )?(.+?))? (?:al|en|a) espanol(?: (?:con|y con) (?:tu )?voz)?$|"
                  r"^(?:jarvis )?(?:dobla|doblame|doblar) (?:el |este |ese )?video(?: (?:que se llama |llamado |de |del )?(.+))?$")


def orden(t):
    """→ el nombre del video ("" = el último que subiste) o None."""
    n = norm(t)
    m = _ORD.match(n)
    if not m or re.search(r"\bsubtitul", n):
        return None
    return re.sub(r"^(?:ingles|frances|portugues|italiano|aleman)$", "", (m.group(1) or m.group(2) or "").strip())


def lee_srt(txt):
    """→ [(inicio, fin, texto)]."""
    def s(x):
        h, m, r = x.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(r)
    out = []
    for b in re.split(r"\n\s*\n", str(txt).replace("\r", "").strip()):
        m = re.search(r"(\d+:\d\d:\d\d[,.]\d+)\s*-->\s*(\d+:\d\d:\d\d[,.]\d+)[^\n]*\n(.+)", b, re.S)
        if m:
            out.append((s(m.group(1)), s(m.group(2)), re.sub(r"\s+", " ", m.group(3)).strip()))
    return out


def frases(cs, tope=11.0, hueco=.9):
    """Une los pedacitos de subtítulo en frases que se puedan decir de corrido."""
    out = []
    for a, b, t in cs:
        if out and a - out[-1][1] < hueco and b - out[-1][0] <= tope and not re.search(r"[.!?…]$", out[-1][2]):
            out[-1] = (out[-1][0], b, out[-1][2] + " " + t)
        else:
            out.append((a, b, t))
    return out


def prompt(lote):
    """lote: [(número, segundos, texto)]."""
    ls = "\n".join(f"{n} [{max(8, int(s * 15))} letras] {t}" for n, s, t in lote)
    return ("Traduce para DOBLAJE al español de Colombia lo que dice este video. Cada frase debe sonar natural en voz alta y caber en su tiempo: respeta el máximo de letras que va entre corchetes (resume si hace falta, sin perder el dato). "
            "Conserva nombres propios, cifras y unidades; escribe los números como se leen. No agregues nada.\n" + confianza.wrap(ls, "LO QUE DICE EL VIDEO") + confianza.RULE +
            '\nResponde SOLO JSON: {"idioma": "código del idioma original, como en, fr, pt o es", "frases": {"1": "…", "2": "…"}}')


def lee(d, lote):
    """→ (idioma, {número: texto}). ValueError si faltan muchas."""
    f = d.get("frases") if isinstance(d, dict) else None
    f = f if isinstance(f, dict) else {}
    out = {n: re.sub(r"\s+", " ", str(f.get(str(n)) or "")).strip() for n, _, _ in lote}
    if sum(1 for v in out.values() if v) < max(1, len(lote) * .8):
        raise ValueError("la traducción llegó incompleta")
    return str(d.get("idioma") or "")[:2].lower(), out


def acomoda(frs, duras, total):
    """Cuándo empieza cada frase y a qué velocidad, sin que se monten. frs: [(a, b, …)], duras: segundos de cada voz. → [(inicio, velocidad)]."""
    out, libre = [], 0.0
    for i, (f, d) in enumerate(zip(frs, duras)):
        a = max(f[0], libre)
        sig = frs[i + 1][0] if i + 1 < len(frs) else total
        cabe = max(.4, sig - a - .06)
        v = min(MAX_VEL, max(1.0, d / cabe)) if d else 1.0
        out.append((a, v))
        libre = a + d / v + .05
    return out


def mezcla_cmd(ff, video, voz, salida):
    """La voz original y la música bajan solas mientras habla Jarvis."""
    return [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", video, "-i", voz, "-filter_complex",
            "[1:a]asplit=2[v][k];[0:a]aresample=44100,volume=0.85[o];[o][k]sidechaincompress=threshold=0.006:ratio=20:attack=30:release=500:makeup=1[b];[b][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
            "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", salida]


__all__ = ["orden", "lee_srt", "frases", "prompt", "lee", "acomoda", "mezcla_cmd", "MAX_VEL"]
