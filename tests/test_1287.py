"""Pruebas de la 12.87: modo intérprete y «mira esto con la cámara»."""
import importlib


def _ip():
    return importlib.import_module("nucleo.interprete87")


def test_puro(jv):
    IP = _ip()
    assert IP._IP_ON.match("se mi interprete al ingles") and IP._IP_ON.match("modo interprete al portugues")
    assert IP._IP_ON.match("traduce todo lo que diga al frances") and IP._IP_ON.match("interprete entre espanol e ingles")
    assert IP._IP_OFF.match("para el interprete") and IP._IP_OFF.match("deja de traducir")
    assert IP.ip87_parse("[ES] Buenos días.") == ("Buenos días.", True)
    assert IP.ip87_parse("[XX] Good morning.") == ("Good morning.", False)
    assert IP.ip87_parse("«Good morning, everyone.»") == ("Good morning, everyone.", False)
    assert "SOLO con la traducción" in IP.ip87_prompt("inglés", False) and "[ES]" in IP.ip87_prompt("inglés", True)


def test_interprete_por_voz(jv, ask, monkeypatch):
    IP = _ip()
    monkeypatch.setitem(jv.state, "ai", "ok")
    said, pushed, seen = [], [], []
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: seen.append(msgs) or "Tomorrow there is no class.")
    monkeypatch.setattr(jv, "speak", lambda text, **k: said.append((text, k.get("voice"))))
    monkeypatch.setattr(jv, "push_chat", lambda role, text, src="": pushed.append(text))
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "edge_tts", object())
    try:
        who, msg = ask("Jarvis, sé mi intérprete al inglés")
        assert who == "INTÉRPRETE" and "Modo intérprete al inglés" in msg
        ask("mañana no hay clase")                       # ni el calendario ni otra función: se traduce
        assert said[-1] == ("Tomorrow there is no class.", "en-US-GuyNeural")
        assert "«mañana no hay clase»" in pushed[-1] and "Tomorrow" in pushed[-1]
        ask("abre word")                                # en modo intérprete, todo se traduce
        assert len(seen) == 2
        who, msg = ask("para el intérprete")
        assert "dejé de interpretar" in msg and "Traduje 2 frases" in msg
        assert ask("mañana hay clase")[0] == "CALENDARIO"   # vuelve a lo normal
    finally:
        IP.ip87.update(on=False)


def test_doble_via_y_sin_ia(jv, ask, monkeypatch):
    IP = _ip()
    monkeypatch.setitem(jv.state, "ai", "ok")
    said = []
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: "[ES] ¿Dónde queda el baño?")
    monkeypatch.setattr(jv, "speak", lambda text, **k: said.append((text, k.get("voice"))))
    monkeypatch.setattr(jv, "push_chat", lambda *a, **k: None)
    try:
        assert "entre español e inglés" in ask("intérprete entre español e inglés")[1]
        ask("where is the bathroom")
        assert said[-1] == ("¿Dónde queda el baño?", None)            # al español, con la voz de siempre
    finally:
        IP.ip87.update(on=False)
    monkeypatch.setitem(jv.state, "ai", "off")
    assert "necesito la IA" in ask("sé mi intérprete al inglés")[1] and not IP.ip87["on"]


def test_se_apaga_solo(jv, ask, monkeypatch):
    IP = _ip()
    IP.ip87.update(on=True, lang="ingles", both=False, last=0.0, n=0)
    try:
        assert ask("mañana hay clase")[0] == "CALENDARIO" and not IP.ip87["on"]
    finally:
        IP.ip87.update(on=False)


def test_mira_con_la_camara(jv, ask, monkeypatch):
    seen = []
    monkeypatch.setattr(jv, "ip87_camera", lambda q: seen.append(q))
    for p in ["mira esto con la cámara", "¿qué ves por la cámara?", "léeme esta hoja con la cámara"]:
        ask(p)
    assert len(seen) == 3
    assert ask("qué hay en mi pantalla")[0] != "CÁMARA"
