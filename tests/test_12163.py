"""12.163: el celular califica con su cámara y guarda su copia en el PC."""
import base64
import os

import pytest


@pytest.fixture
def cel(jv, monkeypatch, tmp_path):
    import aula
    import examenes
    import seguimiento
    monkeypatch.setattr(examenes, "_path", str(tmp_path / "ex.json"))
    monkeypatch.setattr(examenes, "data", {"examenes": {}})
    monkeypatch.setattr(seguimiento, "_path", str(tmp_path / "se.json"))
    monkeypatch.setattr(seguimiento, "data", {})
    monkeypatch.setitem(aula.data, "cursos", {"7A": ["Ana Ruiz", "Juan Pérez"]})
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    jv.llega163.clear()
    yield jv


def _ex(**x):
    return dict({"code": 777, "titulo": "Quiz de fracciones", "curso": "7A", "clave": [0, 1, 2, 3], "n_opt": 4, "estudiantes": {"1": "Ana Ruiz", "2": "Juan Pérez"}}, **x)


def test_evaluacion_hecha_en_el_celular(cel):
    import examenes
    r = cel.cel163_examenes({"nuevas": [_ex()], "resultados": [{"code": 777, "student": 2, "answers": [0, 1, 2, 0]}, {"code": 777, "student": 0, "nombre": "ana ruiz", "answers": [0, 1, 2, 3]},
                                                            {"code": 777, "student": 0, "nombre": "Nuevo Gil", "answers": ["multi", None, 9, True]}, {"code": 5, "student": 1, "answers": []}]})
    assert r["ok"] and r["recibidos"] == 3 and not r["malas"]
    e = examenes.get(777)
    assert e["resultados"]["2"]["nota"] == 4.0 and e["resultados"]["1"]["nota"] == 5.0 and e["resultados"]["s1"]["nombre"] == "Nuevo Gil" and e["resultados"]["s1"]["nota"] == 1.0
    cel.cel163_examenes({"resultados": [{"code": 777, "student": 0, "nombre": "Nuevo Gil", "answers": [0, 1, 0, 0]}]})      # la misma, otra vez
    assert len(e["resultados"]) == 3 and r["examenes"][0]["hechos"]["2"] == 4.0
    assert not cel.cel163_examenes({"nuevas": [_ex()]})["malas"]                         # repetida: no pasa nada
    assert "otra evaluación" in cel.cel163_examenes({"nuevas": [_ex(titulo="Otra")]})["malas"][0]["motivo"]
    assert cel.cel163_examenes({"nuevas": [_ex(code=9, clave=[7]), "x", _ex(code=99999)]})["malas"] and len(examenes.data["examenes"]) == 1


def test_versiones_se_pasan_al_orden_original(cel):
    import examenes
    import versiones
    ex = examenes.new("V", "7A", [0, 1, 2, 3], 4, [], {"1": "Ana Ruiz"})
    ex["versiones"] = versiones.make([4] * 4, 2, seed=3)
    ex["vmap"] = {"1": "B"}
    f = cel.cel163_examenes({})["examenes"][0]
    b = f["versiones"][1]
    cel.cel163_examenes({"resultados": [{"code": ex["code"], "student": 1, "answers": versiones.key_for(b, ex["clave"])}]})
    assert ex["resultados"]["1"]["nota"] == 5.0 and ex["resultados"]["1"]["answers"] == ex["clave"]


def test_no_anota_dos_veces(cel):
    import seguimiento
    cel.cel163_examenes({"nuevas": [_ex()], "resultados": [{"code": 777, "student": 2, "answers": [0, 1, 2, 0]}, {"code": 777, "student": 1, "answers": [0, 1, 2, 3]}]})
    seguimiento.data["7A"] = {"Juan Pérez": [{"actividad": "Quiz de fracciones", "nota": 3.0, "fecha": "2027-01-02", "origen": "celular"}]}
    import examenes
    cel.record_grades(examenes.get(777))
    assert [x["nota"] for x in seguimiento.data["7A"]["Juan Pérez"]] == [4.0] and len(seguimiento.data["7A"]["Ana Ruiz"]) == 1


def _sube(cel, datos, eq="cel-1", trozo=1000):
    va = 0
    for _ in range(99):
        r = cel.cel163_copia({"accion": "guarda", "equipo": eq, "modelo": "Moto G/54", "total": len(datos), "desde": va, "datos": base64.b64encode(datos[va:va + trozo]).decode()})
        assert r["ok"], r
        if r["lista"]:
            return r
        va = r["bytes"]


def test_copia_ida_y_vuelta_cifrada(cel, tmp_path, monkeypatch):
    datos = os.urandom(3000) + b"Ana Ruiz"
    _sube(cel, datos)
    l = cel.cel163_copia({"accion": "lista"})["copias"]
    assert len(l) == 1 and l[0]["modelo"] == "Moto G54" and l[0]["equipo"] == "cel-1"
    assert b"Ana Ruiz" not in (tmp_path / "copias_celular" / l[0]["id"]).read_bytes()
    r = cel.cel163_copia({"accion": "baja", "id": l[0]["id"], "desde": 0})
    assert r["total"] == len(datos) and base64.b64decode(r["datos"]) == datos
    assert not cel.cel163_copia({"accion": "baja", "id": "../ex.json"})["ok"]
    import time
    t = [time.time()]
    monkeypatch.setattr("nucleo.celular163.time.time", lambda: t[0])
    for _ in range(7):
        t[0] += 60
        _sube(cel, datos)
    assert len(cel.cel163_copia({"accion": "lista"})["copias"]) == 5                    # guarda las 5 últimas
    assert cel.cel163_copia({"accion": "borra", "id": cel.cel163_copia({"accion": "lista"})["copias"][0]["id"]})["ok"]


def test_copia_cortada_sigue_y_no_acepta_basura(cel):
    r = cel.cel163_copia({"accion": "guarda", "equipo": "a", "total": 10, "desde": 4, "datos": ""})
    assert r == {"ok": True, "bytes": 0, "lista": False}                               # se reinició el PC a la mitad: vuelve a empezar
    assert not cel.cel163_copia({"accion": "guarda", "equipo": "a", "total": 9e12, "desde": 0})["ok"]
    assert not cel.cel163_copia({"accion": "guarda"})["ok"] and not cel.cel163_copia({"accion": "x"})["ok"]


def test_solo_por_el_sobre(cel):
    from test_12162 import _sobre
    cel.settings["mobile_token"], antes = "codigo123456abcdef", cel.settings["mobile_token"]
    try:
        cel.mobile["fails"].clear()
        with cel.mobile_app.test_client() as c:
            r = c.post("/api/sobre", json=_sobre("/api/copia", {"accion": "lista"}))
            assert r.status_code == 200 and cel.sobre_abrir(r.get_json())["copias"] == []
            assert c.post("/api/copia", json={}).status_code == 404
    finally:
        cel.settings["mobile_token"] = antes


def test_voz(cel, ask):
    assert "Todavía no hay copias" in ask("¿hay copias del celular?")[1]
    _sube(cel, b"x" * 50)
    assert "hace un momento" in ask("¿tengo copia de seguridad del celular?")[1]
