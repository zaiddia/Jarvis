"""Pruebas de la 12.107: entender y responder en una sola llamada a la IA."""
import importlib
import json

import pytest

import unallamada as UNA


# ─────────────────────────────────────────────── lógica pura
@pytest.mark.parametrize("txt,wait", [("", True), ("OR", True), ("ORDEN", True), ("**ACLA", True), ("La ", False),
                                      ("Orden del día", False), ("O sea", False), ("ORDEN: brillo al 90", False)])
def test_espera_mientras_puede_ser_marca(txt, wait):
    assert UNA.maybe_mark(txt) == wait


def test_marca_y_lectura():
    assert UNA.is_marked("  ORDEN: brillo al 90") and UNA.is_marked("**ACLARAR: a | b") and not UNA.is_marked("La orden es")
    assert UNA.parse_marked("ORDEN: «brillo al 90».") == {"tipo": "orden", "orden": "brillo al 90", "opciones": [], "seguro": True}
    assert UNA.parse_marked("ACLARAR: «pon música» | «pon la radio»")["opciones"] == ["pon música", "pon la radio"]
    assert UNA.parse_marked("ACLARAR: solo una")["tipo"] == "orden"
    assert UNA.parse_marked("ORDEN:   ") is None and UNA.parse_marked("Hola") is None
    assert UNA.strip_mark("ORDEN: ") == ""
    r = UNA.rule(["brillo al 90", "gasté 3500 en tinto"], ["pon música"])
    assert "- brillo al 90" in r and "pon música" in r and "ORDEN:" in r


# ─────────────────────────────────────────────── en Jarvis
@pytest.fixture()
def nube(jv, monkeypatch):
    """Una IA de internet, con la función real de responder en streaming."""
    ia = importlib.import_module("nucleo.ia")
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setitem(jv.settings, "one_call", True)
    monkeypatch.setattr(jv, "_is_local_ai", lambda *a: False)
    monkeypatch.setattr(jv, "net_preflight", lambda: False)
    monkeypatch.setattr(jv, "bat_cloud", lambda cfg: None)
    monkeypatch.setattr(jv, "facts_ctx", lambda p: "")
    monkeypatch.setattr(jv, "c71_facts", lambda p: "")
    monkeypatch.setattr(jv, "r55_memo_try", lambda *a: False)
    monkeypatch.setattr(jv, "rc_get", lambda p: None)
    monkeypatch.setattr(jv, "_ai_cfg", lambda *a: {"kind": "gemini", "provider": "gemini", "ai_provider": "gemini", "model": "flash", "key": "k", "label": "Gemini"})
    monkeypatch.setattr(jv, "answer_question_streaming", ia.answer_question_streaming)
    calls = {"chat": 0, "sys": []}

    def chat(msgs, **k):
        calls["chat"] += 1
        return json.dumps({"tipo": "pregunta", "orden": "", "opciones": []})
    monkeypatch.setattr(jv, "ai_chat", chat)
    spoken = []
    monkeypatch.setattr(jv, "speak", lambda text, *a, **k: spoken.append(text))

    def stream(parts):
        def f(cfg, msgs):
            calls["sys"].append(msgs[0]["content"])
            return iter(parts)
        monkeypatch.setattr(jv, "_stream_chunks", f)
    return calls, spoken, stream


def test_pregunta_en_una_sola_llamada(jv, ask, nube):
    calls, spoken, stream = nube
    stream(["La fotosíntesis es ", "como las plantas hacen su comida con la luz del sol. ", "Usan agua y aire."])
    ask("¿puedes explicarme la fotosíntesis?")
    assert calls["chat"] == 0                                         # sin la llamada aparte para entender
    assert len(calls["sys"]) == 1 and "ÓRDENES DE JARVIS" in calls["sys"][0]
    assert any("fotosíntesis" in s for s in spoken)
    assert jv.nl_state["last"].get("una_llamada")


def test_orden_marcada_no_se_dice_y_se_hace(jv, ask, nube, monkeypatch):
    calls, spoken, stream = nube
    stream(["ORD", "EN: brillo", " al 90"])
    done = []
    comp = importlib.import_module("nucleo.comprension")
    monkeypatch.setattr(comp, "nl_run", lambda orden: done.append(orden) or True)
    monkeypatch.setattr(jv, "r55_memo_put", lambda *a: None)
    ask("la pantalla está muy oscura, no veo nada bien")
    assert done == ["brillo al 90"]
    assert not any("ORDEN" in s.upper() for s in spoken)
    assert calls["chat"] == 0


def test_orden_delicada_pide_permiso(jv, ask, nube, monkeypatch):
    calls, spoken, stream = nube
    stream(["ORDEN: apaga el equipo"])
    asked = []
    monkeypatch.setattr(jv, "request_approval", lambda *a, **k: asked.append(a[1]))
    comp = importlib.import_module("nucleo.comprension")
    done = []
    monkeypatch.setattr(comp, "nl_run", lambda orden: done.append(orden) or True)
    ask("ya terminé por hoy, me voy a dormir tranquilo")
    assert asked and "apaga el equipo" in asked[0] and not done


def test_duda_entre_dos(jv, ask, nube):
    calls, spoken, stream = nube
    stream(["ACLARAR: pon música relajante | pon ruido blanco"])
    who, msg = ask("estoy tratando de concentrarme y hay demasiado ruido en esta casa")
    assert "¿Cuál de estas?" in jv._rec.said() and "pon ruido blanco" in jv._rec.said()


def test_sin_la_opcion_vuelve_a_dos_llamadas(jv, ask, nube, monkeypatch):
    calls, spoken, stream = nube
    monkeypatch.setitem(jv.settings, "one_call", False)
    stream(["La fotosíntesis es como las plantas hacen su comida."])
    ask("¿puedes explicarme la fotosíntesis?")
    assert calls["chat"] == 1 and "ÓRDENES DE JARVIS" not in (calls["sys"][0] if calls["sys"] else "")


@pytest.mark.parametrize("cambio", ["remoto", "vivo", "local", "nombres", "revisar"])
def test_cuando_no_se_usa(jv, nube, monkeypatch, cambio):
    t = jv.normalize("¿puedes explicarme la fotosíntesis?")
    assert jv.un107_ok("¿puedes explicarme la fotosíntesis?", t)
    if cambio == "remoto":
        monkeypatch.setattr(jv._tl, "remote", True, raising=False)
    elif cambio == "vivo":
        monkeypatch.setattr(jv._tl, "live", True, raising=False)
    elif cambio == "local":
        monkeypatch.setattr(jv, "_is_local_ai", lambda *a: True)
    elif cambio == "nombres":
        monkeypatch.setattr(jv, "privacy_names_in", lambda x: ["Ana"])
    else:
        monkeypatch.setattr(jv, "c71_review_topic", lambda x: "salud")
    assert not jv.un107_ok("¿puedes explicarme la fotosíntesis?", t)


def test_el_modelo_rapido_puede_escalar_igual(jv, ask, nube, monkeypatch):
    calls, spoken, stream = nube
    seq = iter([["ESCALAR"], ["La relatividad dice que el tiempo depende de quién lo mida."]])
    monkeypatch.setattr(jv, "_stream_chunks", lambda cfg, msgs: (calls["sys"].append(msgs[0]["content"]), iter(next(seq)))[1])
    monkeypatch.setattr(jv, "_ai_cfg", lambda *a: {"kind": "gemini", "provider": "gemini", "ai_provider": "gemini", "model": "flash", "key": "k", "label": "Gemini",
                                                   "fast": bool(getattr(jv._tl, "fast_model", ""))})
    monkeypatch.setattr(jv, "brain_for", lambda t: "flash-lite")
    ask("¿me puedes explicar la teoría de la relatividad de Einstein?")
    assert any("relatividad" in s for s in spoken) and len(calls["sys"]) == 2
    assert all("ÓRDENES DE JARVIS" in s for s in calls["sys"])


# ─────────────────────────────────────────────── calculadora siempre lista
def test_no_se_pueden_cambiar_atributos():
    import calcexacto as CX
    for code in ("import sympy as sp\nsp.Symbol.foo = 1\nprint(1)", "import math\ndel math.pi\nprint(1)"):
        with pytest.raises(ValueError):
            CX.check(code)


@pytest.fixture()
def calc(jv, monkeypatch):
    c = importlib.import_module("nucleo.cerebro104")
    monkeypatch.setitem(jv.settings, "calc_warm", True)
    c.cxw_stop()
    c.cxw["fails"] = 0
    yield c
    c.cxw_stop()


def test_proceso_caliente_reutilizado(jv, calc):
    import time
    t0 = time.time()
    out, err = jv.cx104_run("from sympy import primepi\nprint(primepi(9999))")
    first = time.time() - t0
    assert (out.strip(), err) == ("1229", "")
    pid = calc.cxw["proc"].pid
    t0 = time.time()
    out, err = jv.cx104_run("import statistics as st\nprint(round(st.stdev([3, 7, 8, 12, 15]), 4))")
    second = time.time() - t0
    assert out.strip() == "4.6368" and calc.cxw["proc"].pid == pid and calc.cxw["runs"] == 2
    assert second < first                                             # la segunda ya no carga nada
    out, err = jv.cx104_run("import sympy as sp\nprint(sp.solve('x**2-1'))")
    assert "no lee texto" in err                                      # el mismo encierro que antes


def test_proceso_caliente_se_cambia_si_tarda(jv, calc, monkeypatch):
    import calcexacto as CX
    monkeypatch.setattr(CX, "TIMEOUT", 2)
    jv.cx104_run("print(1)")
    pid = calc.cxw["proc"].pid
    out, err = jv.cx104_run("while True:\n    pass\nprint(1)")
    assert "tardó demasiado" in err and calc.cxw["proc"] is None
    out, err = jv.cx104_run("print(6*7)")
    assert out.strip() == "42" and calc.cxw["proc"].pid != pid       # abrió uno nuevo


def test_si_no_abre_usa_uno_por_cuenta(jv, calc, monkeypatch):
    monkeypatch.setattr(calc, "_cxw_cmd", lambda port, key: ["no-existe-este-programa-xyz"])
    out, err = jv.cx104_run("print(2+3)")
    assert out.strip() == "5" and calc.cxw["proc"] is None
