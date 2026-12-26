"""12.137 (lógica pura): recortar un video o un audio, sacarle el audio, aligerarlo o sacar una foto de un momento, con el ffmpeg que ya trae Jarvis.

El original no se toca: siempre sale un archivo nuevo. La idea está en ULTRON (CC BY-NC); este código es propio.
"""
import re

from agenteweb import norm

_N = {"cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "quince": 15, "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50,
      "medio": 30}
_K = r"\d{1,4}|" + "|".join(sorted(_N, key=len, reverse=True))
_T = (r"(?:(?:el |los |la )?(?:(?P<h§>\d{1,2}):(?P<hm§>\d{2}):(?P<hs§>\d{2})|(?P<m§>\d{1,3}):(?P<s§>\d{2})"
      r"|minutos? (?P<w§>K)(?: (?:y |con )?(?P<x§>K)(?: segundos?)?)?|(?P<a§>K) minutos?(?: (?:y |con )?(?P<b§>K)(?: segundos?)?)?|segundos? (?P<g§>K)|(?P<c§>K) segundos?|(?P<p§>principio|inicio|comienzo)|(?P<f§>final|fin)|(?P<n§>\d{1,3}))"
      r"(?: minutos?| segundos?)?)").replace("K", _K)


def _limpia(t):
    s = re.sub(r"(\d):(?=\d{2})", r"\1ƒ", str(t or ""))
    return norm(s).replace("ƒ", ":")


def _seg(m, k, minutos=True):
    """Segundos de la marca k · None = hasta el final."""
    g = lambda n: m.groupdict().get(n + k)                   # noqa: E731
    v = lambda x: int(x) if x and x.isdigit() else _N.get(x or "", 0)      # noqa: E731
    if g("h"):
        return v(g("h")) * 3600 + v(g("hm")) * 60 + v(g("hs"))
    if g("m"):
        return v(g("m")) * 60 + v(g("s"))
    if g("w"):
        return v(g("w")) * 60 + v(g("x"))
    if g("a"):
        return v(g("a")) * 60 + v(g("b"))
    if g("g") or g("c"):
        return v(g("g") or g("c"))
    return 0 if g("p") else v(g("n")) * (60 if minutos else 1) if g("n") else None


_QUE = r"(?: (?:este|esta|ese|esa|el|la|al|del|de la|un))?(?: (?P<tipo>video|audio|grabacion|cancion|nota de voz|mp3|mp4))?"
_CORTA = re.compile(r"^(?:jarvis )?(?:recorta|recortame|corta|cortame|recortalo|cortalo|deja solo|dejame solo|saca|sacame)" + _QUE + r"(?: (?:solo|el pedazo|la parte))? (?:del|desde|de|entre) " + _T.replace("§", "1") + r" (?:al|a|hasta|y) "
                    + _T.replace("§", "2") + r"(?: (?:del|de la|de este|de ese) (?:video|audio|grabacion))?$")
_AUDIO = re.compile(r"^(?:jarvis )?(?:saca|sacale|extrae|extraele|separa|dejame)(?: solo)? el (?:audio|sonido)(?: (?:a|al|del|de)(?: (?:este|ese|el))? video)?(?: en mp3)?$|^(?:jarvis )?(?:convierte|pasa)(?: (?:este|ese|el))? video a (?:mp3|audio)$")
_PESO = re.compile(r"^(?:jarvis )?(?:comprime|aligera|achica|reduce|baja)(?:le|me)?(?: el (?:peso|tamano) (?:a|al|del|de))?(?: (?:este|ese|el))? video(?: para (?:mandarlo|enviarlo|compartirlo)(?: por \w+)?)?$")
_FOTO = re.compile(r"^(?:jarvis )?(?:saca|sacame|toma|extrae|dame)(?:le)? (?:una |la )?(?:foto|imagen|captura|fotograma)(?: (?:al|del|de(?: este| ese)?) video)? (?:del|en el|en|al|de) " + _T.replace("§", "1") + r"(?: (?:del|de este|de ese) video)?$")


def orden(t):
    """→ {"op": "corta"|"audio"|"peso"|"foto", "tipo", "de", "a"} o None."""
    n = _limpia(t)
    m = _CORTA.match(n)
    if m:
        a = _seg(m, "1")
        b = _seg(m, "2", not (m.group("g1") or m.group("c1")))      # «del segundo 10 al 45»: los dos en segundos
        if a is None or (b is not None and b <= a):
            return {"op": "mal", "tipo": "", "de": a, "a": b}
        return {"op": "corta", "tipo": m.group("tipo") or "", "de": a, "a": b}
    if _AUDIO.match(n):
        return {"op": "audio", "tipo": "video", "de": 0, "a": None}
    if _PESO.match(n):
        return {"op": "peso", "tipo": "video", "de": 0, "a": None}
    m = _FOTO.match(n)
    return {"op": "foto", "tipo": "video", "de": _seg(m, "1") or 0, "a": None} if m else None


def comando(ff, o, src, dst, es_video):
    c = [ff, "-hide_banner", "-loglevel", "error", "-nostdin", "-n"]
    if o["op"] == "corta":
        c += ["-ss", str(o["de"]), "-i", src] + (["-t", str(o["a"] - o["de"])] if o["a"] is not None else [])
        return c + (["-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:a", "aac", "-b:a", "160k",
                     "-movflags", "+faststart", dst] if es_video else ["-vn", "-c:a", "libmp3lame", "-q:a", "3", dst])
    if o["op"] == "audio":
        return c + ["-i", src, "-vn", "-c:a", "libmp3lame", "-q:a", "3", dst]
    if o["op"] == "foto":
        return c + ["-ss", str(o["de"]), "-i", src, "-frames:v", "1", "-q:v", "2", dst]
    return c + ["-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p", "-vf",
                "scale=w='min(1280,trunc(iw/2)*2)':h=-2", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", dst]


def reloj(s):
    s = int(s)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


__all__ = ["orden", "comando", "reloj"]
