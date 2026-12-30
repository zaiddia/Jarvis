"""12.156: «busca en YouTube cómo explican las fracciones con material concreto»: lee varios videos, los compara y te lleva al minuto.

Usa los subtítulos públicos; si un video no los deja leer, Gemini lo ve (con tu clave). La lógica está en ytinvestiga.py.
Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import videos
import ytinvestiga as YI
from nucleo import J

yt156 = {"hits": [], "t": 0.0}
_O156Y = "VIDEO"


def yt156_busca(tema):
    """→ [{id, titulo, canal, seg}]"""
    try:
        vs = YI.resultados(J._get_text("https://www.youtube.com/results?" + urllib.parse.urlencode({"search_query": tema, "hl": "es", "gl": "CO"}), timeout=15))
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"YouTube no dejó leer sus resultados ({str(e)[:80]}); uso el buscador.", "AVISO")
        vs = []
    return YI.ordena(vs or YI.de_enlaces(J.ws118_search(f"youtube.com watch {tema}", limit=10)))


def yt156_subs(vid):
    """(título, [(segundo, texto)]). Por la página del video y, si no, como lo pide la app. ValueError si no hay."""
    try:
        return J.video_transcript(vid)
    except Exception:                                   # noqa: BLE001
        pass
    d = J._http("POST", "https://www.youtube.com/youtubei/v1/player?prettyPrint=false", {},
                {"context": {"client": {"clientName": "ANDROID", "clientVersion": "20.10.38", "hl": "es", "gl": "CO"}}, "videoId": vid}, timeout=15)
    tr = ((d.get("captions") or {}).get("playerCaptionsTracklistRenderer") or {}).get("captionTracks") or []
    p = videos.pick_track([{"lang": t.get("languageCode", ""), "url": t.get("baseUrl", ""), "auto": t.get("kind") == "asr"} for t in tr
                           if str(t.get("baseUrl", "")).startswith("https://www.youtube.com/")])
    segs = videos.parse_timedtext(J._get_text(p["url"], timeout=15)) if p else []
    if not segs:
        raise ValueError("sin subtítulos")
    return (d.get("videoDetails") or {}).get("title", ""), segs


def _lee156(v, tema):
    try:
        t, segs = yt156_subs(v["id"])
    except Exception:                                   # noqa: BLE001
        return None
    return dict(v, titulo=v["titulo"] or t, texto=YI.trozos(segs, tema))


def yt156_investiga(tema):
    """→ el resultado limpio. ValueError o AIError si no se pudo."""
    cand = yt156_busca(tema)[:8]
    if not cand:
        raise ValueError("YouTube no me dio resultados en este momento")
    with ThreadPoolExecutor(4) as ex:
        leidos = [x for x in ex.map(lambda v: _lee156(v, tema), cand) if x and len(x["texto"]) > 200][:YI.MAX_VIDEOS]
    if len(leidos) < 2 and J._gemini_for_stt():         # sin subtítulos que leer: Gemini ve los dos primeros
        for v in [c for c in cand if all(c["id"] != x["id"] for x in leidos)][:2]:
            try:
                s = J.youtube_summary(f"https://www.youtube.com/watch?v={v['id']}",
                                      f"Di qué explica este video sobre «{tema}», en 6 a 10 líneas. Cada línea empieza con el minuto exacto en formato mm:ss y sigue con lo que dice ahí.")
                segs = videos.parse_pasted(s)
                if segs:
                    leidos.append(dict(v, texto=YI.trozos(segs, tema)))
            except Exception as e:                      # noqa: BLE001
                J.log_terminal(f"Video {v['id']}: {str(getattr(e, 'why', e))[:100]}", "AVISO")
    if not leidos:
        raise ValueError("encontré videos, pero ninguno tiene subtítulos que pueda leer")
    raw = J.ai_chat([{"role": "user", "content": YI.prompt(tema, leidos)}], json_mode=True, max_tokens=1400)
    return YI.limpia(J._extract_json(raw), leidos)


def youtube156_voice(text, t):
    n = YI.abre(text) if yt156["hits"] and time.time() - yt156["t"] < 900 else None
    if n is not None:
        i = max(0, n - 1)
        if i >= len(yt156["hits"]):
            J.reply(f"Solo encontré {len(yt156['hits'])}.", _O156Y)
            return True
        v = yt156["hits"][i]
        J.webbrowser.open(YI.url(v))
        J.reply(f"Abrí «{v['titulo']}» en el minuto {videos.mmss(v['seg'])}.", _O156Y)
        return True
    tema = YI.pide(text)
    if not tema:
        return False
    if J.is_offline():
        J.reply("Para buscar en YouTube necesito internet, y ahora no hay.", _O156Y)
        return True
    if J.state.get("ai") == "error":
        J.reply("Para leer y comparar los videos necesito la IA conectada.", _O156Y)
        return True
    J.reply(f"Busco en YouTube y leo varios videos sobre «{tema}». Te cuento en un momento.", _O156Y)

    def work():
        try:
            r = yt156_investiga(tema)
        except J.AIError as e:
            J.notify(J.ai_error_reply(e), _O156Y)
            return
        except Exception as e:                          # noqa: BLE001
            J.notify(f"No pude hacerlo: {str(e)[:160]}.", _O156Y)
            return
        yt156.update(hits=r["videos"], t=time.time())
        J.notify(YI.hablado(r), _O156Y)
        if r["videos"]:
            J.push_chat("jarvis", YI.escrito(r), _O156Y)
    if getattr(J._tl, "capture", None) is not None:
        work()
    else:
        J.start_job("Leyendo videos de YouTube", work, "youtube")
    return True


__all__ = ["yt156", "yt156_busca", "yt156_subs", "yt156_investiga", "youtube156_voice"]
