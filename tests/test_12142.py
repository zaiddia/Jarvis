"""12.142: escenas de IA en los documentales: solo donde falta foto, siempre marcadas y con el cupo cuidado."""
import json
import os

import numpy as np
import pytest

import collage as CG
import collagepinta as CP
import test_12140 as D
from test_12140 import estudio  # noqa: F401


@pytest.mark.parametrize("s,toma,que", [("genera con Antigravity la imagen de la toma 3", 3, ""), ("pídele a Antigravity que genere la imagen de la toma 3", 3, ""), ("Antigravity, crea la imagen de la toma dos de un arriero con su mula", 2, "un arriero con su mula"),
                                        ("crea con IA la foto de la toma 4", 4, ""), ("solicítale a antigraviti que cree la imagen de la toma 5", 5, "")])
def test_pedir_la_imagen_de_una_toma(s, toma, que):
    assert CG.orden(s) == {"op": "recrea", "toma": toma, "que": que}


@pytest.mark.parametrize("s,ia,tema", [("haz un documental con imágenes de IA sobre los arrieros", "si", "los arrieros"), ("hazme un documental con Antigravity sobre el café", "si", "el café"),
                                       ("hazme un documental solo con fotos reales sobre el café", "no", "el café"), ("haz un documental sobre la inteligencia artificial", "", "la inteligencia artificial")])
def test_cuanta_ia(s, ia, tema):
    o = CG.orden(s)
    assert (o["ia"], o["tema"]) == (ia, tema)


def tomas():
    f = {"archivo": "fotos/a.jpg"}
    return [{"tipo": "titulo", "usa": [f], "recrea": "x"}, {"tipo": "foto", "usa": []}, {"tipo": "idea"}, {"tipo": "recorte", "usa": [None]}, {"tipo": "foto", "usa": [{"mia": True}], "recrea": "y"}, {"tipo": "polaroids", "usa": []}, {"tipo": "foto", "usa": [f]}]


def test_solo_donde_falta_foto():
    assert CG.por_recrear(tomas()) == [1, 3] and CG.por_recrear(tomas(), "no") == []
    assert CG.por_recrear(tomas(), "si") == [1, 3, 0]                                 # las suyas no se cambian nunca
    muchas = [{"tipo": "foto", "usa": []}] * 12
    assert len(CG.por_recrear(muchas)) == 3 and len(CG.por_recrear(muchas, "si")) == 6


def test_el_pedido_cuida_a_las_personas_reales():
    p = CG.pedido_imagen({"tipo": "recorte", "narracion": "Mutis dibuja.", "detalle": "Mariquita"}, "Mutis", "vertical")
    assert "no se le vea el rostro" in p and "Sin letras" in p and "vertical" in p and "Mutis dibuja" in p
    import antigravity
    assert antigravity.es_imagen(p)
    assert "recrea" in CG.prompt("x") and "recrea" not in CG.prompt("x", ia="no") and "QUIERE" in CG.prompt("x", ia="si")


def test_el_letrero_no_se_quita():
    im = np.array(D.figura())
    for forma in CP.TAM:
        w, h = CP.TAM[forma]
        for t in ("titulo", "recorte", "detras", "foto"):
            d = {"tipo": t, "texto": "Arriero", "detalle": "1880", "narracion": "a b"}
            con, sin = (CP.Toma(dict(d, _imgs=[{"rgb": im, "pie": "", **x}]), 1, "archivo", w, h, 3.0) for x in ({"ia": "Antigravity"}, {}))
            assert con.ia is not None and sin.ia is None
            for s in (0.0, 2.9):
                assert np.abs(con.dibuja(s)[:60, :200].astype(int) - sin.dibuja(s)[:60, :200]).mean() > 8, (forma, t, s)


@pytest.fixture
def ia_img(jv, estudio, monkeypatch):  # noqa: F811
    """Antigravity y el generador, de mentira. e["agy"]: "ok", "cupo" o "nada"."""
    e = dict(estudio, agy="ok", encargos=[], otro=[])

    def run(pedido, adj=(), sigue=None, paso=None, aparte=""):
        e["encargos"].append(pedido)
        assert aparte and os.path.isdir(aparte)
        if e["agy"] == "cupo":
            raise ValueError("Se acabó tu cupo de Antigravity")
        p = os.path.join(aparte, "x.jpg")
        if e["agy"] == "ok":
            D.figura(color=(20, 90, 60)).save(p)
        return {"archivos": [p] if e["agy"] == "ok" else [], "dicho": "", "negado": [], "carpeta": aparte, "imagen": True}

    def make(t, folder=None, estilo=None, formato=None):
        e["otro"].append((estilo, formato))
        if e.get("sin_otro"):
            raise RuntimeError("sin cupo")
        p = os.path.join(folder, "y.png")
        D.figura().save(p)
        return p
    monkeypatch.setattr(jv, "gy133_exe", lambda: "agy")
    monkeypatch.setattr(jv, "gy133_run", run)
    monkeypatch.setattr(jv, "make_image", make)
    return e


def test_documental_con_una_escena_de_ia(jv, ia_img, monkeypatch):
    e = ia_img
    g = D.guion()
    g["tomas"][1]["foto"], g["tomas"][1]["recrea"] = "no existe", "Un botánico anónimo de espaldas en la selva"
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: json.dumps(g))
    baja = e["C"]._cg_get
    monkeypatch.setattr(e["C"], "_cg_get", lambda u, *a, **k: b"{}" if "existe" in u else baja(u, *a, **k))
    assert jv.collage140_voice("hazme un documental de 30 segundos sobre la Expedición Botánica", "x")
    assert "1 escena es de IA" in e["dichos"][-1], e["dichos"]
    d = e["C"].cg140_ultimo()
    p = json.load(open(os.path.join(d, "proyecto.json"), encoding="utf-8"))
    assert len(e["encargos"]) == 1 and "de espaldas en la selva" in e["encargos"][0] and p["tomas"][1]["usa"][0]["ia"] == "Antigravity" and not e["otro"]
    cr = open(os.path.join(d, "Créditos.txt"), encoding="utf-8").read()
    assert "Toma 2: Recreación con IA (Antigravity), no es una foto real\n" in cr


def test_sin_cupo_sigue_el_otro_y_no_insiste(jv, ia_img, tmp_path):
    e, C = ia_img, ia_img["C"]
    e["agy"] = "cupo"
    ts = [{"tipo": "foto", "narracion": "a b"} for _ in range(3)]
    assert C.cg140_recrea(ts, [0, 1, 2], "café", "horizontal", str(tmp_path)) == 3
    assert len(e["encargos"]) == 1 and e["otro"] == [("realista", "16:9")] * 3 and ts[0]["usa"][0]["ia"] == "Jarvis"
    e["sin_otro"] = True
    ts = [{"tipo": "foto", "narracion": "a b"} for _ in range(3)]
    assert C.cg140_recrea(ts, [0, 1, 2], "café", "vertical", str(tmp_path)) == 0 and len(e["otro"]) == 4 and "usa" not in ts[0]


def test_con_nombres_de_estudiantes_no_sale(jv, ia_img, monkeypatch, tmp_path):
    monkeypatch.setattr(jv, "gy133_riesgos", lambda p, a: "nombres de tus estudiantes")
    ts = [{"tipo": "foto", "narracion": "Ana ganó"}]
    assert ia_img["C"].cg140_recrea(ts, [0], "x", "vertical", str(tmp_path)) == 0 and not ia_img["encargos"] and not ia_img["otro"]


def test_cambiar_una_toma_por_voz(jv, ia_img, monkeypatch):
    e, C, hechos = ia_img, ia_img["C"], []
    d = e["dir"] / "Documentales" / "X"
    d.mkdir(parents=True)
    p = {"nombre": "X", "titulo": "X", "tema": "x", "look": "archivo", "formato": "vertical", "tomas": CG.limpia(D.guion())["tomas"], "fuente": None, "mp4": "X.mp4", "hoja": "X.jpg", "version": 1}
    (d / "proyecto.json").write_text(json.dumps(p), encoding="utf-8")
    monkeypatch.setattr(C, "cg140_pinta", lambda p, c, clips=None: hechos.append(json.loads(json.dumps(p))) or {"mp4": str(d / "X v2.mp4"), "segundos": 30, "tomas": 6, "voz": True})
    s = "Antigravity, crea la imagen de la toma 3 de un arriero con su mula"
    assert jv.collage140_voice(s, s.lower())
    assert hechos[-1]["tomas"][2]["tipo"] == "foto" and hechos[-1]["tomas"][2]["usa"][0]["ia"] == "Antigravity" and "arriero con su mula" in e["encargos"][-1]
    e["agy"], e["sin_otro"] = "nada", True
    assert jv.collage140_voice("genera con Antigravity la imagen de la toma 2", "x") and len(hechos) == 1 and "Dejé el documental como estaba" in e["dichos"][-1]


def test_no_cuenta_como_el_ultimo_trabajo(jv, monkeypatch, tmp_path):
    """Las escenas no pisan el trabajo de Antigravity que el profesor venía cambiando."""
    import inspect
    from nucleo import antigravity133 as M
    s = inspect.getsource(M.gy133_run)
    assert "if m.conv and not aparte" in s and "if not aparte" in s
