"""Pruebas de la 12.88: el mapa de Jarvis en vivo."""
import importlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _mv():
    return importlib.import_module("nucleo.mapavivo88")


def test_build_puro():
    import mapavivo as MV
    d = MV.build(ROOT, "x")
    ids = {m["id"] for m in d["modules"]}
    assert {"jarvis", "voz", "escucha", "ia", "mapavivo"} <= ids
    assert d["stats"]["modules"] == len(d["modules"]) > 200
    assert all(m["area"] != "otros" for m in d["modules"]), [m["id"] for m in d["modules"] if m["area"] == "otros"]
    assert any(a == "jarvis" and b == "voz" for a, b, _ in d["edges"])
    assert MV.area("jarvis") == "centro" and MV.area("escucha") == "voz" and MV.area("horario") == "aula"
    assert MV.short_name("nucleo.voz") == "voz" and MV.short_name("__main__") == "jarvis"


def test_datos_que_vienen_con_el_programa_estan_al_dia():
    """El ejecutable no trae el código: usa static/mapa/datos.json. Debe tener todas las piezas de ahora."""
    import mapavivo as MV
    with open(os.path.join(ROOT, "static", "mapa", "datos.json"), encoding="utf-8") as fh:
        shipped = json.load(fh)
    now = {m["id"] for m in MV.build(ROOT)["modules"]}
    falta = now - {m["id"] for m in shipped["modules"]}
    assert not falta, f"regenere static/mapa/datos.json (faltan {sorted(falta)})"


def test_trace_sigue_la_cadena():
    import mapavivo as MV

    def inner():
        return MV.trace(sys._getframe(), {"test_1288"})
    assert MV.trace(sys._getframe(), {"nada"}) == []
    assert inner() == ["test_1288"]                          # sin repetir


def test_cerrado_no_registra(jv, monkeypatch):
    M = _mv()
    monkeypatch.setitem(M.mv88, "seen", 0.0)
    n = M.mv88["seq"]
    jv.mv_pulse("orden", "hola")
    assert M.mv88["seq"] == n and not M.mv_active()


def test_abierto_registra_cada_orden(jv, ask, monkeypatch):
    M = _mv()
    M.mv_data()
    monkeypatch.setitem(M.mv88, "seen", time.time())
    start = M.mv88["seq"]
    ask("cuánto es 2 más 2")
    evs = [e for e in M.mv88["events"] if e["seq"] > start]
    assert evs and evs[0]["kind"] == "orden" and "jarvis" in evs[0]["mods"] and "2 mas 2" in evs[0]["text"].replace("á", "a").replace("cuanto es ", "")
    assert len({e["order"] for e in evs if e["kind"] == "orden"}) == 1
    ask("qué hora es")
    orders = [e["order"] for e in M.mv88["events"] if e["seq"] > start and e["kind"] == "orden"]
    assert len(orders) == 2 and orders[1] == orders[0] + 1


def test_respuesta_real_registra_voz(jv, monkeypatch):
    import nucleo.voz
    M = _mv()
    M.mv_data()
    monkeypatch.setitem(M.mv88, "seen", time.time())
    monkeypatch.setattr(jv, "speak", lambda *a, **k: None)
    monkeypatch.setattr(jv, "push_chat", lambda *a, **k: None)
    monkeypatch.setattr(jv, "_auto_card", lambda *a, **k: None)
    start = M.mv88["seq"]
    nucleo.voz.reply("Listo, profesor.")
    ev = [e for e in M.mv88["events"] if e["seq"] > start][-1]
    assert ev["kind"] == "respuesta" and ev["mods"][-1] == "voz"


def test_rutas_locales(jv):
    c = jv.app.test_client()
    html = c.get("/mapa-vivo").get_data(as_text=True)
    assert "mapa en vivo" in html and "/mapa-vivo/eventos" in html and "cdn" not in html.lower()
    d = c.get("/mapa-vivo/datos").get_json()
    assert d["modules"] and d["areas"]
    e = c.get("/mapa-vivo/eventos?desde=0").get_json()
    assert "seq" in e and "events" in e and "count" in e
    assert c.get("/mapa-vivo/eventos?desde=abc").status_code == 200
    assert c.get("/mapa-vivo", environ_base={"REMOTE_ADDR": "192.168.1.20"}).status_code == 403
    assert c.get("/mapa-vivo/eventos", environ_base={"REMOTE_ADDR": "192.168.1.20"}).status_code == 403


def test_voz_abre_el_mapa(jv, ask, monkeypatch):
    M = _mv()
    opened = []
    monkeypatch.setattr(jv, "_open_page", lambda path, title, holder: opened.append(path))
    for p in ("Jarvis, muéstrame el mapa en vivo", "abre el mapa de Jarvis", "mapa en vivo", "cómo funcionas por dentro",
              "muéstrame tus nodos funcionando"):
        who, msg = ask(p)
        assert "mapa en vivo" in msg, p
    assert opened == ["/mapa-vivo"] * 5 and M.mv_active()
    for p in ("abre el mapa", "mapa de cali", "muéstrame el mapa de colombia"):
        assert not M._MV_OPEN.match(jv.normalize(p)), p
