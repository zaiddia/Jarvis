"""Pruebas de la 12.118: si DuckDuckGo no responde (o pide «¿eres un robot?»), Jarvis busca en Bing y en Wikipedia;
«investiga … y me avisas» va directo a la investigación; sin fuentes, responde con lo que sabe la IA, avisando."""
import base64
import json

import buscar

BING_HTML = ('<ol id="b_results"><li class="b_algo"><h2><a href="https://www.bing.com/ck/a?!&&p=x&u=a1' +
             base64.urlsafe_b64encode(b"https://www.banrepcultural.org/pacifico").decode().rstrip("=") +
             '&ntb=1">Historia del <strong>Pacífico</strong> colombiano</a></h2><div class="b_caption"><p class="b_lineclamp2">'
             'La región del Pacífico &amp; su historia…</p></div></li>'
             '<li class="b_algo"><h2><a href="https://es.wikipedia.org/wiki/Regi%C3%B3n_del_Pac%C3%ADfico_(Colombia)">Región del '
             'Pacífico (Colombia)</a></h2><p>Es una de las seis regiones…</p></li></ol>')
WIKI_JSON = json.dumps({"query": {"search": [{"title": "Región del Pacífico (Colombia)", "snippet": "La <span>región</span> del Pacífico"},
                                             {"title": "Historia de Chocó", "snippet": "…"}]}})
DDG_BLOCK = '<html><div class="anomaly-modal__title">Unfortunately, bots use DuckDuckGo too.</div></html>'


def test_lectura_de_bing_y_wikipedia():
    r = buscar.parse_bing(BING_HTML)
    assert r[0] == {"titulo": "Historia del Pacífico colombiano", "url": "https://www.banrepcultural.org/pacifico",
                    "fuente": "banrepcultural.org", "resumen": "La región del Pacífico & su historia…"}
    assert r[1]["fuente"] == "es.wikipedia.org" and len(r) == 2
    w = buscar.parse_wiki(WIKI_JSON)
    assert w[0]["url"] == "https://es.wikipedia.org/wiki/Regi%C3%B3n_del_Pac%C3%ADfico_%28Colombia%29" and "Wikipedia" in w[0]["titulo"]
    assert w[0]["resumen"] == "La región del Pacífico"
    assert buscar.blocked(DDG_BLOCK) and not buscar.blocked(BING_HTML)
    assert buscar.parse_engine("ddg", DDG_BLOCK) == []
    assert "html.duckduckgo.com" in buscar.engine_url("ddg", "x") and "bing.com/search" in buscar.engine_url("bing", "x")


def _fake_web(calls, ddg=DDG_BLOCK):
    def get(url, timeout=12):
        calls.append(url.split("?")[0])
        if "duckduckgo" in url:
            return ddg
        if "bing.com" in url:
            return BING_HTML
        if "wikipedia.org" in url:
            return WIKI_JSON
        raise OSError("no")
    return get


def test_varios_buscadores(jv, monkeypatch):
    import nucleo.novedades as N
    monkeypatch.setitem(N._ws118, "best", None)
    monkeypatch.setitem(N._ws118, "fail", {})
    calls = []
    monkeypatch.setattr(jv, "_get_text", _fake_web(calls))
    r = jv.ws118_search("historia del Pacífico")
    assert r and r[0]["fuente"] == "banrepcultural.org"
    assert calls == ["https://html.duckduckgo.com/html/", "https://lite.duckduckgo.com/lite/", "https://www.bing.com/search"]
    calls.clear()
    jv.ws118_search("otra cosa")
    assert calls == ["https://www.bing.com/search"]                             # recuerda el que funcionó
    calls.clear()
    r = jv.ws118_search("historia del Pacífico", wiki=True)
    assert calls[-1] == "https://es.wikipedia.org/w/api.php" and any("Chocó" in x["titulo"] for x in r)
    monkeypatch.setattr(jv, "_get_text", lambda url, timeout=12: (_ for _ in ()).throw(OSError("sin red")) if "wikipedia" not in url else WIKI_JSON)
    assert jv.ws118_search("x")[0]["fuente"] == "es.wikipedia.org"              # sin buscadores: al menos Wikipedia


def test_investigar_sin_fuentes_responde_con_lo_que_sabe(jv, monkeypatch):
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "_sources_for", lambda plan: [])
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, json_mode=False, max_tokens=None: "[]" if json_mode else
                        "El Pacífico colombiano fue poblado por comunidades indígenas y afrodescendientes…")
    msg = jv.research("la historia del Pacífico", sync=True)
    assert msg.startswith("Los buscadores no me respondieron") and "afrodescendientes" in msg


def test_investiga_y_me_avisas_va_a_la_investigacion(jv, ask, monkeypatch):
    got = []
    monkeypatch.setattr(jv, "research", lambda topic, **k: got.append(topic) or "")
    who, msg = ask("investiga la historia del Pacífico en Colombia y me avisas")
    assert got == ["la historia del Pacífico en Colombia"] and "lo hago aparte" not in msg
