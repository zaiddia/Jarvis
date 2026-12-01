"""12.79: listas de música descritas («música para que los niños trabajen concentrados»). Lógica pura.

La IA escoge las canciones (aptas para el salón si estás en modo docente), Jarvis busca cada una en YouTube y las pone
seguidas en una lista temporal de YouTube (watch_videos), sin cuenta y sin descargar nada.
"""
import re
import urllib.parse

MAX_SONGS = 15


def prompt(desc, school=False, n=12):
    return (f"Arma una lista de {n} canciones para: «{str(desc)[:300]}». " +
            ("Es para un salón de clase en Colombia: letras limpias, sin groserías ni contenido adulto; si piden música "
             "para concentrarse, prefiere instrumental. " if school else "") +
            "Canciones reales y conocidas que estén en YouTube, variadas (no todas del mismo artista). Responde SOLO JSON: "
            "{\"nombre\": \"nombre corto de la lista\", \"canciones\": [{\"titulo\": \"…\", \"artista\": \"…\"}]}.")


def validate(d):
    d = d if isinstance(d, dict) else {}
    songs, seen = [], set()
    for s in d.get("canciones") or []:
        if not isinstance(s, dict):
            continue
        t, a = str(s.get("titulo") or "").strip()[:100], str(s.get("artista") or "").strip()[:80]
        k = (t.lower(), a.lower())
        if t and k not in seen:
            seen.add(k)
            songs.append({"titulo": t, "artista": a})
    if not songs:
        raise ValueError("la IA no devolvió canciones")
    return {"nombre": str(d.get("nombre") or "Mi lista").strip()[:60], "canciones": songs[:MAX_SONGS]}


def query(song):
    return f"{song['titulo']} {song['artista']}".strip() + (" audio" if song.get("artista") else "")


def watch_url(ids):
    ids = [i for i in ids if re.fullmatch(r"[\w-]{11}", str(i))][:50]
    return "https://www.youtube.com/watch_videos?video_ids=" + urllib.parse.quote(",".join(ids), safe=",") if ids else ""


__all__ = ["MAX_SONGS", "prompt", "validate", "query", "watch_url"]
