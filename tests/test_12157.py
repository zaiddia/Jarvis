"""12.157: respuestas de la IA que no llegan en JSON, «abre en youtube…» y copiar y pegar con el clic derecho."""
import json
import time

import pytest

import autoia as AU
import ytinvestiga as YI


# ------------------------------------------------------------------ JSON
def test_lee_json_tolera_y_habla_claro():
    assert AU.lee_json('{"a": 1}') == {"a": 1}
    assert AU.lee_json('Claro, aquí va:\n```json\n{"a": {"b": [1, 2,],},}\n```\nListo.') == {"a": {"b": [1, 2]}}
    assert AU.lee_json('<think>mm {no}</think>{"a": 1} y espero que {te} sirva') == {"a": 1}
    for malo in ("", "Lo siento, no puedo.", '{"respuesta": "se cort', None, '{"a": {"b": 1}, "c": "cort'):
        with pytest.raises(json.JSONDecodeError) as e:
            AU.lee_json(malo)
        assert "Expecting" not in str(e.value) and "incompleto" in str(e.value)


@pytest.fixture
def nube(jv, monkeypatch):
    import nucleo.ia
    monkeypatch.setattr(jv, "ai_chat", nucleo.ia.ai_chat)
    for p in jv.PROVIDERS:
        if f"{p}_api_key" in jv.settings:
            monkeypatch.setitem(jv.settings, f"{p}_api_key", "k" if p in ("gemini", "groq") else "")
    for k, v in {"ai_auto": True, "ai_provider": "gemini", "gemini_model": "g", "groq_model": "q", "ai_backup_provider": "auto", "ai_heavy_provider": "off", "ai_code_provider": "off",
                 "openai_base_url": "", "privacy_local_first": False}.items():
        monkeypatch.setitem(jv.settings, k, v)
    st = {"log": [], "da": {}}

    def go(cfg, messages, json_mode=False, image_path=None, max_tokens=None):
        st["log"].append((cfg["ai_provider"], max_tokens))
        r = st["da"][cfg["ai_provider"]]
        return r.pop(0) if len(r) > 1 else r[0]
    monkeypatch.setattr(jv, "_cloud_chat_go", go)
    monkeypatch.setattr(jv, "au155_locales", lambda: [])
    monkeypatch.setattr(jv, "motor_ready", lambda: False)
    monkeypatch.setattr(jv, "net_preflight", lambda: False)
    monkeypatch.setattr(jv, "fast_model", lambda: "")
    antes = dict(jv.net), dict(jv.ia125)
    jv.net.update(offline=False)
    for k in ("down", "why", "n"):
        jv.c73[k].clear()
    jv.au155.update(mal={}, seg={}, dicho="")
    yield st
    jv.net.update(antes[0])
    jv.ia125.update(antes[1])
    for k in ("down", "why", "n"):
        jv.c73[k].clear()
    jv.au155.update(mal={}, seg={}, dicho="")


M = [{"role": "user", "content": "compara"}]


def test_respuesta_incompleta_se_vuelve_a_pedir(jv, nube):
    nube["da"] = {"gemini": ['{"respuesta": "se cor', '{"ok": 1}'], "groq": ['{"ok": 2}']}
    assert jv.ai_chat(M, json_mode=True, max_tokens=1400) == '{"ok": 1}'
    assert [x[0] for x in nube["log"]] == ["gemini", "gemini"] and nube["log"][1][1] >= 3000      # con más espacio
    nube["log"].clear()
    nube["da"]["gemini"] = ["no sé"]
    assert jv.ai_chat(M, json_mode=True, max_tokens=1400) == '{"ok": 2}' and nube["log"][-1][0] == "groq"      # insiste en mal: otra IA
    assert not jv.c73_is_down("gemini")                                                                     # no se castiga: sí tiene cupo
    nube["da"]["groq"] = ["tampoco"]
    assert jv.ai_chat(M, json_mode=True, max_tokens=1400) == "no sé"                                        # termina, no se queda dando vueltas
    nube["log"].clear()
    assert jv.ai_chat(M, json_mode=True, max_tokens=120) == "no sé" and len(nube["log"]) == 1               # las órdenes rápidas no se repiten


# ------------------------------------------------------------------ YouTube
@pytest.mark.parametrize("frase,sale", [
    ("abre en YouTube música de vallenato", ("pon", "música de vallenato")), ("abre youtube y busca cómo hacer arepas", ("pon", "cómo hacer arepas")),
    ("busca en youtube cómo hacer arepas", ("busca", "cómo hacer arepas")), ("ahora abre en youtube videos de volcanes", ("busca", "volcanes")),
    ("abre otro video en youtube de física", ("pon", "física")), ("busca en youtube por qué el cielo es azul", ("busca", "por qué el cielo es azul")),
    ("pon en youtube a Diomedes Díaz", ("pon", "Diomedes Díaz")), ("quiero ver en youtube un documental de ballenas", ("pon", "un documental de ballenas")),
    ("abre un video de youtube sobre la célula", ("pon", "la célula")), ("busca otra cosa en youtube: recetas", ("busca", "recetas")),
    ("¿puedes abrir en YouTube el himno del Cauca?", ("pon", "el himno del Cauca")), ("quiero que me pongas en youtube salsa choke", ("pon", "salsa choke")),
    ("abre otra cosa en youtube", ("que", "")), ("abre en youtube otra cosa", ("que", "")), ("abre en youtube otra cosa de historia", ("pon", "historia"))])
def test_abre_en_youtube(frase, sale):
    assert YI.pide_ver(frase) == sale


def test_lo_que_no_es_para_abrir():
    for f in ("abre youtube", "abre youtube en brave", "abre mi canal en youtube", "abre youtube en el televisor", "resume este video de youtube", "abre el documento de ayer",
              "busca en google recetas", "sube el video a youtube", "pon música", "crea un video para youtube", "abre el video que hizo antigravity"):
        assert YI.pide_ver(f) is None, f
    assert YI.pide("busca en youtube cómo hacer arepas") == "" and YI.pide("busca en youtube cómo explican las fracciones") == "cómo explican las fracciones"
    assert YI.pide("busca en youtube cómo se explica el ciclo del agua") and YI.pide("busca en youtube qué opinan de Python")


def test_otra_cosa_pregunta_y_sigue(jv, ask, monkeypatch):
    import nucleo.youtube156 as Y
    ab = []
    monkeypatch.setattr(Y.skills, "youtube", lambda q: ab.append(q) or f"Reproduciendo «{q}» en YouTube.")
    monkeypatch.setitem(jv.yt156, "hits", [])
    assert "¿Qué abro" in ask("abre otra cosa en youtube")[1]
    ask("de volcanes")
    assert ab == ["volcanes"]
    ask("abre otra cosa en youtube")
    ask("¿qué hora es?")                                       # cambió de tema: no se busca eso
    ask("del imperio romano")
    assert ab == ["volcanes"]


def test_si_no_se_pueden_comparar_da_los_videos(jv, ask, monkeypatch):
    """Lo que salió: «No pude hacerlo: Expecting value: line 1 column 1 (char 0)»."""
    import nucleo.youtube156 as Y
    vs = [{"id": "aaaaaaaaaaa", "titulo": "Fracciones", "canal": "Alex", "seg": 300}, {"id": "bbbbbbbbbbb", "titulo": "Regletas", "canal": "", "seg": 300}]
    monkeypatch.setattr(Y, "yt156_busca", lambda q: list(vs))
    monkeypatch.setattr(Y, "yt156_subs", lambda v: ("", [(i * 20, "texto de las fracciones con papel " * 3) for i in range(20)]))
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: "")
    monkeypatch.setattr(jv, "start_job", lambda lab, fn, name="": fn())
    monkeypatch.setitem(jv.state, "ai", "ok")
    dichos, chat, ab = [], [], []
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    monkeypatch.setattr(jv, "push_chat", lambda r, t, s="": chat.append(t))
    monkeypatch.setattr(jv.webbrowser, "open", lambda u, *a: ab.append(u))
    ask("busca en youtube cómo explican las fracciones")
    assert "Expecting" not in dichos[-1] and "Encontré los videos" in dichos[-1] and "Regletas" in dichos[-1] and "watch?v=aaaaaaaaaaa" in chat[-1] and "0:00" not in chat[-1]
    ask("abre el video 2")
    assert ab[-1] == "https://www.youtube.com/watch?v=bbbbbbbbbbb"
    jv.yt156.update(hits=[], t=0.0)


# ------------------------------------------------------------------ portapapeles
def test_portapapeles_solo_para_las_ventanas_de_jarvis(jv, monkeypatch):
    import nucleo.menu157 as MN

    class Clip:
        t = "hola\nmundo"

        def paste(self):
            return self.t

        def copy(self, t):
            Clip.t = t
    monkeypatch.setattr(MN.skills, "pyperclip", Clip())
    c = jv.app.test_client()
    base, h = f"http://127.0.0.1:{jv.PORT}", {"X-Jarvis": "1"}
    assert c.post("/portapapeles", json={}, headers=h, base_url=base).get_json()["texto"] == "hola\nmundo"
    assert c.post("/portapapeles", json={"copiar": "x"}, headers=h, base_url=base).get_json()["ok"] and Clip.t == "x"
    assert c.post("/portapapeles", json={}, base_url=base).status_code == 403                                    # sin la marca
    assert c.post("/portapapeles", json={}, headers=h, base_url="http://malo.com").status_code == 403            # otro nombre apuntando aquí
    assert c.post("/portapapeles", json={}, headers=dict(h, Origin="https://malo.com"), base_url=base).status_code == 403
    assert c.post("/portapapeles", json={}, headers=h, base_url=base, environ_base={"REMOTE_ADDR": "192.168.1.9"}).status_code == 403
    assert c.get("/portapapeles", base_url=base).status_code == 405
    monkeypatch.setattr(jv, "lk_locked", lambda: True)
    assert c.post("/portapapeles", json={}, headers=h, base_url=base).status_code in (403, 423)
