"""12.136: el superagente guarda, espera, retoma y cambia de rumbo; y las notas con tu criterio."""
import json
import os
import threading
import time

import openpyxl
import pytest

import aprobaciones
import aula
import criterio as CR
import revision
import seguimiento
import superagente as SA
from test_104 import prof  # noqa: F401
from test_12128 import espera, si
from test_12132 import PLAN, _limpio, avisos, corre, ia, paso  # noqa: F401


# ============================================================================ SUPERAGENTE
@pytest.mark.parametrize("s,o", [("Superagente, mejor que sea para 9A", "mejor que sea para 9A"), ("dile al superagente que use letra grande", "use letra grande"), ("superagente: agrega las respuestas", "agrega las respuestas"),
                                 ("superagente: compara estos dos PDF", ""), ("superagente: haz un taller", ""), ("mejor que sea para 9A", "")])
def test_cambio_de_rumbo_frases(s, o):
    assert SA.cambio(s) == o


@pytest.mark.parametrize("s,ok", [("sigue el superagente", 1), ("continúa con el encargo", 1), ("sigue el superagente, pero para 9A", 1), ("sigue", 0), ("siguiente", 0)])
def test_frases_de_retomar(s, ok):
    assert bool(SA.SIGUE.match(SA.norm(s))) == bool(ok)


def test_cuanto_esperar():
    assert SA.espera_de("net", "", 3) == 20 and SA.espera_de("key", "", 0) == 0 and SA.espera_de("balance", "", 0) == 0
    assert SA.espera_de("quota", "Please retry in 34.2s", 0) == 36.2 and SA.espera_de("quota", "retry in 5m", 0) == 302 and SA.espera_de("quota", "", 9) == 3600


def test_se_apaga_y_retoma_donde_iba(jv, ask, ia, avisos, monkeypatch):      # noqa: F811
    hechas = []
    monkeypatch.setattr(jv, "cx104_compute", lambda s: (hechas.append(s) or f"resultado de {s}", ""))

    class Apagon(BaseException):
        pass

    def corta(v):
        raise Apagon
    with pytest.raises(Apagon):
        corre(jv, ia, "calcula las notas", paso("calcular", "uno"), paso("calcular", "dos"), corta)
    d = jv.sa136_guardado()
    assert d["n"] == 2 and len(d["hist"]) == 2 and "superagente.json" in os.listdir(jv.CONFIG_DIR)
    jv.sa136_inicio()
    assert "quedó a medias" in avisos[0] and "paso 2" in ask("¿cómo va el superagente?")[1]
    avisos.clear()
    ia[:] = [paso("final", "Listo, ya calculé todo."), {"ok": True}]
    assert "Sigo donde iba, en el paso 2" in ask("sigue el superagente, pero redondea")[1]
    assert espera(lambda: avisos, 10) and avisos[0] == "Listo, ya calculé todo." and hechas == ["uno", "dos"]
    v = ia.vistos[-2]
    assert "resultado de uno" in v and "resultado de dos" in v and "CAMBIÓ EL PEDIDO: «redondea»" in v
    assert jv.sa136_guardado() is None and "No tengo un encargo a medias" in ask("sigue el superagente")[1]


def test_una_orden_cortada_no_se_repite(jv, ia, monkeypatch):      # noqa: F811
    class Apagon(BaseException):
        pass

    def orden(o):
        raise Apagon
    monkeypatch.setattr(jv, "process_command", orden)
    with pytest.raises(Apagon):
        corre(jv, ia, "recuérdame mañana imprimir la lista", paso("orden", "recuérdame mañana imprimir la lista"))
    d = jv.sa136_guardado()
    assert d["en_curso"]["herramienta"] == "orden"
    monkeypatch.setattr(jv, "process_command", lambda o: pytest.fail("la repitió"))
    ia[:] = [paso("orden", "recuérdame mañana imprimir la lista"), paso("final", "Compruébalo."), {"ok": True}]
    jv.sa132.update(on=True, stop=False, t=time.time())
    try:
        assert jv.sa132_run(d["meta"], d["t"], d) == "Compruébalo."
    finally:
        jv.sa132["on"] = False
    assert "NO lo repitas" in ia.vistos[-2]


def test_sin_internet_espera_y_sigue(jv, ia, avisos, monkeypatch):      # noqa: F811
    fallas = [jv.AIError("sin red", kind="net")] * 4 + [jv.AIError("cupo", kind="quota")]
    monkeypatch.setattr(SA, "espera_de", lambda k, w, v: 0.05 if k in ("net", "quota") else 0)

    def cae(v):
        if fallas:
            ia.insert(0, cae)
            raise fallas.pop()
        return json.dumps(paso("final", "Terminé."))
    assert corre(jv, ia, "haz algo largo", cae) == "Terminé." and not fallas
    assert any("esperando a que" in x and "sigo solo" in x for x in avisos)
    with pytest.raises(jv.AIError):                      # una clave mala no se arregla esperando
        def mala(v):
            raise jv.AIError("clave", kind="key")
        corre(jv, ia, "otra cosa", mala)


def test_parar_mientras_espera(jv, ia, monkeypatch):      # noqa: F811
    monkeypatch.setattr(SA, "espera_de", lambda k, w, v: 30)

    def cae(v):
        ia.insert(0, cae)
        raise jv.AIError("sin red", kind="net")
    out = []
    th = threading.Thread(target=lambda: out.append(corre(jv, ia, "haz algo", cae)))
    th.start()
    assert espera(lambda: "Espera a que vuelva" in jv.sa132["paso"])
    jv.sa132_stop()
    th.join(5)
    assert out and out[0].startswith("Paré el superagente.")


def test_cambio_a_mitad_de_camino(jv, ask, ia, avisos, monkeypatch):      # noqa: F811
    ev = threading.Event()
    monkeypatch.setattr(jv, "cx104_compute", lambda s: (ev.wait(5) and "4" or "4", ""))
    ia += [PLAN, paso("calcular", "2+2"), paso("final", "Hecho para 9A."), {"ok": True}]
    ask("superagente: organiza las notas de 8A")
    assert espera(lambda: jv.sa132["n"] == 1)
    assert "Anotado" in ask("superagente, mejor que sea para 9A")[1]
    ev.set()
    assert espera(lambda: avisos, 10) and avisos[0] == "Hecho para 9A."
    assert "mejor que sea para 9A" in ia.vistos[2]


def test_un_historial_largo_no_crece_sin_parar():
    h = [(paso("buscar", str(i)), "x" * 9000) for i in range(60)]
    assert len(json.dumps(SA.mensajes("m", {"pasos": ["a"], "listo": []}, h, ""))) < 38000


# ============================================================================ CRITERIO
@pytest.fixture
def crit(jv, prof, monkeypatch, tmp_path):      # noqa: F811
    CR.configure(str(tmp_path / "cr"))
    jv.cr136.update(on=False, ult=None, aprob=None, lote=None, stop=False)
    monkeypatch.setattr(jv, "_vision_cfg", lambda: ({"kind": "cloud"}, ""))
    monkeypatch.setattr(jv, "_need_key", lambda c: None)
    monkeypatch.setattr(jv, "vision_fina", lambda c: c)
    monkeypatch.setattr(jv, "_with_fallback", lambda cfg, fn: fn(cfg))
    monkeypatch.setitem(jv.settings, "subject_current", "Matemáticas")
    jv.crit = {"notas": [], "vistos": []}

    def nube(c, msgs, **k):
        jv.crit["vistos"].append(msgs[0]["content"])
        n = jv.crit["notas"].pop(0)
        n = n if isinstance(n, dict) else {"nota": n}
        return json.dumps({"legible": True, "que_es": "taller de fracciones", "resumen": "Juan Pérez sumó fracciones", "aciertos": ["a"], "errores": [{"que_esta_mal": "no simplifica"}], "justificacion_nota": "faltó simplificar",
                           "retroalimentacion": "Bien", "evidencias": [{"dice": "1/2 + 1/3 = 2/5", "cuenta": "resta", "por_que": "sumó denominadores"}], "seguridad": "alta", **n})
    monkeypatch.setattr(jv, "_cloud_chat", nube)
    from PIL import Image
    Image.new("RGB", (30, 30), "white").save(tmp_path / "t.png")
    from nucleo.clase import start_review

    def revisa(*notas, quien="Juan Pérez"):
        jv.crit["notas"] += notas
        jv.cr136["ult"] = None
        jv.review_state.update(path=str(tmp_path / "t.png"), paths=[], busy=False)
        start_review("actual", estudiante=quien, asignatura="Matemáticas", curso="7A")
        assert espera(lambda: jv.cr136["ult"] and not jv.review_state["busy"])
        return jv._rec.said()
    yield revisa
    CR.data.clear()
    jv.cr136.update(on=False, ult=None)


@pytest.mark.parametrize("s,p,o", [("Le pongo 3,5 porque no mostró el Procedimiento", 0, (3.5, "no mostró el Procedimiento")), ("yo le pondría un 4", 0, (4.0, "")), ("3,8", 1, (3.8, "")), ("3,8", 0, None), ("cinco por ocho", 1, None), ("un 4 porque le faltó algo", 1, (4.0, "le faltó algo")), ("un 4", 0, None),
                                   ("le pongo 6", 1, None), ("ponle 3,5 a Juan Pérez en el quiz de 7A", 0, None), ("le pongo música", 0, None)])
def test_tu_nota(s, p, o):
    assert CR.nota_tuya(s, bool(p)) == o


@pytest.mark.parametrize("s,ok", [("califica los trabajos de la carpeta Fracciones de 7A", 1), ("califica estos trabajos", 1), ("revisa los talleres de 8B", 1), ("califica los trabajos que subí", 1),
                                  ("calificar los talleres me toma 40 minutos", 0), ("calificar los talleres de 7A", 0), ("revisa las tareas pendientes", 0), ("revisa las tareas de Classroom", 0)])
def test_frases_de_lote(s, ok):
    assert ((CR.orden(s) or [""])[0] == "lote") == bool(ok)


def test_aprende_sin_adelantar_su_nota(jv, ask, crit):
    ask("aprende a calificar como yo en matemáticas")
    for mia, tuya in ((4.0, "le pongo 3,5 porque no mostró el procedimiento"), (3.8, "3,5"), (4.6, "un 4 porque le faltó simplificar")):
        dicho = crit(mia)
        assert "¿cuál le pones tú y por qué?" in dicho and CR.coma(mia) not in dicho
        r = ask(tuya)[1]
        assert CR.coma(mia) in r                         # ya dijiste la tuya: ahora sí
    assert "desde ahora reviso con tu criterio en Matemáticas" in r and "En 2 de 3 trabajos" in r and "0,5 más que tú" in r and "Son pocos" in r
    assert not aprobaciones.pending() and not [f for _d, _s, fs in os.walk(jv.settings["output_dir"]) for f in fs if f.endswith(".docx")]
    ask("no más ejemplos")
    crit(4.0)
    v = jv.crit["vistos"][-1]
    assert "ASÍ CALIFICA ESTE DOCENTE" in v and "El docente le puso 3,5, porque no mostró el procedimiento" in v and "Juan" not in v.split("ASÍ CALIFICA")[1]
    assert "ASÍ CALIFICA" not in jv.cr136_ctx("Tecnología e Informática")      # cada asignatura, lo suyo
    assert "2 de 3" in ask("¿qué tanto coincides conmigo en matemáticas?")[1]


def test_corregir_la_nota_ensena_y_cambia_lo_que_se_anota(jv, ask, crit):
    crit(4.2)
    assert "4,2" in aprobaciones.pending()[-1]["titulo"]
    assert "«1/2 + 1/3 = 2/5»" in ask("¿por qué esa nota?")[1]
    ask("yo le pondría 3,6 porque no simplificó")
    ps = aprobaciones.pending()
    assert len(ps) == 1 and "Anotar 3,6 a Juan Pérez" in ps[0]["titulo"] and CR.ejemplos("Matemáticas")[0]["tuya"] == 3.6
    si(jv)
    assert espera(lambda: any(x["nota"] == 3.6 for v in seguimiento.data.values() for x in v.get("Juan Pérez", [])))
    assert len(CR.ejemplos("Matemáticas")) == 1


def test_lo_dudoso_se_revisa_dos_veces(jv, crit):
    crit(2.9, 3.1)
    assert jv.cr136["ult"]["res"]["nota"] == 3.0 and len(jv.crit["vistos"]) == 2 and "independiente" in jv.crit["vistos"][1]
    aprobaciones.items[:] = []
    dicho = crit({"nota": 4.0, "seguridad": "baja"}, 2.8)
    assert "en una revisión me dio 2,8 y en otra 4,0" in dicho and not aprobaciones.pending()      # decide el docente
    crit(4.5)
    assert len(jv.crit["vistos"]) == 5                   # lo claro, una sola vez


def test_califica_una_carpeta(jv, ask, crit, avisos, monkeypatch, tmp_path):      # noqa: F811
    from PIL import Image
    d = tmp_path / "Documentos" / "Fracciones"
    d.mkdir(parents=True, exist_ok=True)
    nombres = aula.students("7A")[:2]
    for n in [*nombres, "Marciano Desconocido"]:
        Image.new("RGB", (30, 30), "white").save(d / f"{n}.jpg")
    monkeypatch.setattr(jv, "ar124_folders", lambda: [str(tmp_path / "Documentos")])
    jv.crit["notas"] += [4.0, {"nota": 4.4, "seguridad": "baja"}, 2.0, {"nota": 4.1, "retroalimentacion": "=HYPERLINK(1)"}]
    antes = json.dumps(seguimiento.data)
    assert "Reviso 3 trabajos de 7A en Matemáticas" in ask("califica los trabajos de la carpeta Fracciones de 7A")[1]
    assert espera(lambda: avisos, 15) and "Revisé 3 trabajos: 2 con nota sugerida, 1 para que decidas tú" in avisos[0]
    x = next(os.path.join(a, f) for a, _s, fs in os.walk(jv.settings["output_dir"]) for f in fs if f.endswith(".xlsx") and f.startswith("Trabajos"))
    filas = list(openpyxl.load_workbook(x).active.iter_rows(values_only=True))
    assert filas[1][3] == "Dudosa: 2,0 o 4,4" and filas[1][1] is None and "«1/2 + 1/3 = 2/5»" in filas[2][4] and len(filas) == 4
    assert not any(str(c).startswith("=") for f in filas for c in f)
    p = aprobaciones.pending()
    assert json.dumps(seguimiento.data) == antes and len(p) == 1 and "Marciano" not in p[0]["detalle"] and "Anotar 1 nota de" in p[0]["titulo"]


def test_revision_vieja_sin_evidencias_sigue_sirviendo():
    r = revision.validate({"legible": True, "nota": 4})
    assert r["evidencias"] == [] and r["seguridad"] == "" and not CR.dudosa(r) and "Nota sugerida: 4,0" in revision.spoken_summary(r)


def test_criterio_danado_no_se_pisa(tmp_path):
    p = tmp_path / "criterio.json"
    p.write_text("{roto")
    CR.configure(str(tmp_path))
    CR.aprende("X", {"ia": 3}, 4)
    assert p.read_text() == "{roto"
    CR.data.clear()
