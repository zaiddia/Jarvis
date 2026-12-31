"""12.160: explicar en la pizarra dibujando, intérprete simultáneo, decisor para entender órdenes y «¿te lo recuerdo?»."""
import datetime
import json
import time

import pytest

import recordable as RE
import tablerotutor as TT


def _t(t, x, y, tam=50, **k):
    return {"op": "texto", "x": x, "y": y, "t": t, "tam": tam, **k}


LEC = {"pasos": [
    {"di": "Partimos una barra en cuatro y pintamos tres: eso es 3/4.", "dibuja": [{"op": "barra", "x": 100, "y": 200, "w": 600, "h": 80, "partes": 4, "llenas": 3}, _t("3/4", 100, 300, color="amarillo")]},
    {"di": "Sumamos un cuarto más.", "dibuja": [_t("3/4 + 1/4 = 1", 100, 310), {"op": "flecha", "x1": 700, "y1": 400, "x2": 900, "y2": 300}]},
    {"di": "Y da un entero.", "dibuja": []}]}


# ---------------------------------------------------------------- la pizarra
def test_lee_y_limpia():
    p = TT.lee({"pasos": [{"di": "**Hola** $x$", "dibuja": [_t("$a$ \\ b" * 20, 10, 10), {"op": "virus"}, {"op": "caja", "x": 1}, {"op": "barra", "x": 0, "y": 0, "w": 99999, "h": 50, "partes": 0, "llenas": 1}, {"op": "recta", "x": 0, "y": 0, "w": 900, "desde": 0, "hasta": 9999}]}]})
    assert p[0]["di"] == "Hola x" and [o["op"] for o in p[0]["dibuja"]] == ["texto"] and len(p[0]["dibuja"][0]["t"]) <= 60
    assert TT.lee("nada") == [] and TT.lee({"pasos": ["x"]}) == []


def test_fallas():
    assert TT.fallas(TT.lee(LEC)) == []
    mal = TT.lee({"pasos": [{"di": "Esto es 1/2.", "dibuja": [{"op": "pastel", "x": 300, "y": 300, "r": 100, "partes": 4, "llenas": 3}, _t("2 + 2 = 5", 10, 10)]}, {"di": "", "dibuja": [{"op": "plano", "x": 0, "y": 0, "w": 400, "h": 300, "f": "import os"}, _t("3 × 4 = 12", 900, 10)]}]})
    f = TT.fallas(mal)
    assert len(f) == 3 and "3/4" in f[0] and "2 + 2 = 5" in f[1] and "paso 2" in f[2]
    assert TT.fallas(TT.lee({"pasos": [{"di": "2/4 es lo mismo que 1/2", "dibuja": [{"op": "barra", "x": 0, "y": 0, "w": 400, "h": 60, "partes": 4, "llenas": 2}]}]})) == []


def test_acomoda_nada_encima():
    p = TT.acomoda(TT.lee({"pasos": [{"di": "a", "dibuja": [_t("Uno dos tres", 100, 100), _t("Encima del otro", 110, 105), _t("Se sale por la derecha", 1500, 880), {"op": "barra", "x": 90, "y": 90, "w": 500, "h": 80, "partes": 3, "llenas": 1}]}]}))
    zs = [TT.zona(o) for o in p[0]["dibuja"]]
    assert all(z[0] >= 0 and z[1] >= 0 and z[2] <= TT.W and z[3] <= TT.H for z in zs)
    assert not any(TT._choca(a, b) for i, a in enumerate(zs) for b in zs[i + 1:])
    assert "x de" in TT.espacio(p[0]["dibuja"]) and TT.espacio([{"op": "caja", "x": 0, "y": 0, "w": 1600, "h": 900}]) == ""


def test_trazos_dentro_del_lienzo():
    for o in ({"op": "barra", "x": 100, "y": 100, "w": 600, "h": 80, "partes": 4, "llenas": 3}, {"op": "pastel", "x": 300, "y": 300, "r": 120, "partes": 5, "llenas": 2}, {"op": "recta", "x": 100, "y": 300, "w": 900, "desde": -3, "hasta": 3, "marcas": [2]},
              {"op": "plano", "x": 100, "y": 100, "w": 500, "h": 400, "f": "x**2 - 4", "desde": -4, "hasta": 4}, {"op": "poligono", "x": 400, "y": 400, "r": 100, "lados": 6}, {"op": "flecha", "x1": 10, "y1": 10, "x2": 200, "y2": 100}, {"op": "encierra", "x": 100, "y": 100, "w": 200, "h": 80}):
        q = TT.lee({"pasos": [{"di": "x", "dibuja": [o]}]})[0]["dibuja"][0]
        ts = [TT.normal(t) for t in TT.trazos(q)]
        assert ts and all(-0.05 <= v <= 1.05 for t in ts for p in t["p"] for v in p), o["op"]
    pastel = TT.trazos({"op": "barra", "x": 0, "y": 0, "w": 400, "h": 50, "partes": 4, "llenas": 3, "color": "azul"})
    assert sum(t["w"] == 5 for t in pastel) == 3                       # tres partes pintadas, ni una más


@pytest.mark.parametrize("d,x", [("explícame las fracciones en la pizarra", ("las fracciones", "")), ("explica en la pizarra cómo se suman fracciones para séptimo", ("cómo se suman fracciones", "septimo")),
                                 ("dibújame en la pizarra un triángulo", ("un triángulo", "")), ("muestra la pizarra a los estudiantes", None), ("reconoce lo que escribí en la pizarra", None), ("abre la pizarra", None), ("explícame las fracciones", None)])
def test_pide(d, x):
    assert TT.pide(d) == x


def test_en_leccion():
    assert TT.en_leccion("¿por qué el denominador no cambia?", True)[0] == "pregunta" and TT.en_leccion("¿por qué el denominador no cambia?", False) is None
    assert TT.en_leccion("tengo una pregunta: ¿y si son tercios?", False) == ("pregunta", "¿y si son tercios?")
    assert TT.en_leccion("sigue", True) == ("sigue", "") and TT.en_leccion("para la explicación", True) == ("para", "")
    for d in ("sube el volumen", "qué hora es", "¿cómo está el clima hoy?"):
        assert TT.en_leccion(d, True) is None


@pytest.fixture
def leccion(jv, monkeypatch):
    import nucleo.tutor160 as T
    resp = {"q": []}

    def ai(msgs, **k):
        x = msgs[0]["content"]
        resp["q"].append(x)
        if x.startswith("Revisa"):
            return '{"ok": true}'
        if "interrumpe" in x:
            return json.dumps({"pasos": [{"di": "Porque son partes del mismo tamaño.", "dibuja": [{"op": "encierra", "x": 100, "y": 300, "w": 80, "h": 60}]}]})
        return json.dumps(LEC)
    monkeypatch.setattr(jv, "ai_chat", ai)
    monkeypatch.setattr(jv, "start_job", lambda l, f, n="", **k: f())
    monkeypatch.setattr(jv, "open_window", lambda *a: None)
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "speak", lambda *a, **k: None)
    monkeypatch.setattr(T, "_tu_habla160", lambda: False)
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setitem(jv.settings, "tts_enabled", True)
    yield resp
    jv.tu160_para()
    jv.tu160.update(pasos=[], i=0, hay=[], fin=0.0, busy=False, di="")
    jv.board["pages"][:] = [{"strokes": [], "items": []}]
    jv.board["page"] = 0


def _hasta(f, s=20):
    t = time.time() + s
    while time.time() < t and not f():
        time.sleep(0.05)
    return f()


def test_leccion_completa_y_pregunta(jv, ask, leccion):
    ask("explícame las fracciones en la pizarra")
    assert _hasta(lambda: jv.tu160["i"] >= 1)
    ask("¿por qué el denominador no cambia?")                           # interrumpe, contesta y sigue
    assert any("interrumpe" in q for q in leccion["q"])
    assert _hasta(lambda: not jv.tu160["on"] and jv.tu160["i"] >= len(jv.tu160["pasos"]))
    tr = jv.board["pages"][jv.board["page"]]["strokes"]
    assert any(s.get("t") == "3/4 + 1/4 = 1" for s in tr) and any(not s.get("t") and len(s["p"]) > 10 for s in tr)
    from PIL import Image  # noqa: F401
    assert jv.save_pdf().endswith(".pdf")


def test_leccion_pausa_y_para(jv, ask, leccion):
    ask("explícame las fracciones en la pizarra")
    assert _hasta(lambda: jv.tu160["on"])
    jv.handle_tutor160({"a": "pausa"})
    n = len(jv.board["pages"][jv.board["page"]]["strokes"])
    time.sleep(0.4)
    assert jv.tu160["pausa"] and len(jv.board["pages"][jv.board["page"]]["strokes"]) <= n + 1
    jv.handle_tutor160({"a": "sigue"})
    assert not jv.tu160["pausa"]
    ask("para la explicación")
    assert not jv.tu160["on"]


# ---------------------------------------------------------------- el intérprete
class _Ses:
    todas = []

    def __init__(self, key, url="", **cb):
        self.cb, self.audio, self.cerrada = cb, [], False
        _Ses.todas.append(self)

    def start(self, at):
        self.at = at
        return at[0][0], ""

    def send_audio(self, d):
        self.audio.append(d)

    def close(self, why=""):
        self.cerrada = True


class _Pl:
    def __init__(self):
        self.b, self.suena = b"", False

    def write(self, p):
        self.b += p

    def playing(self):
        return self.suena

    def close(self):
        pass


@pytest.fixture
def simul(jv, monkeypatch):
    import nucleo.simultaneo160 as S
    _Ses.todas = []
    monkeypatch.setattr(S.envivo, "LiveSession", _Ses)
    monkeypatch.setattr(S.envivo, "Player", _Pl)
    monkeypatch.setattr(jv, "_live_key", lambda p: "k")
    monkeypatch.setattr(jv, "_ws_installed", lambda: True)
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setitem(jv.state, "ai", "ok")
    jv.si160["sin"] = 0.0
    yield _Ses
    jv.ip87_stop()


def test_simultaneo(jv, ask, simul):
    assert "mientras hablas" in ask("sé mi intérprete al inglés")[1]
    assert _hasta(lambda: jv.si160["on"], 3) and len(simul.todas) == 1
    s = simul.todas[0]
    tc = s.at[0][2]["setup"]["generationConfig"]["translationConfig"]
    assert tc == {"targetLanguageCode": "en", "echoTargetLanguage": False} and s.at[0][0] == "gemini-4-live-translate"
    jv.si160_feed(b"\x01\x02")
    assert s.audio == [b"\x01\x02"]
    s.cb["on_audio"](b"zz")
    s.cb["on_input_text"]("Buenos días")
    s.cb["on_output_text"]("Good morning")
    assert jv.si160["player"].b == b"zz" and _hasta(lambda: jv.ip87["n"] == 1, 4)
    s.cb["on_input_text"]("Para el intérprete.")
    assert _hasta(lambda: not jv.ip87["on"] and s.cerrada, 3)


def test_simultaneo_dos_direcciones_no_se_oye(jv, simul):
    jv.ip87_start("ingles", both=True)
    assert jv.si160_abre("ingles", True) and [s.at[0][2]["setup"]["generationConfig"]["translationConfig"]["targetLanguageCode"] for s in simul.todas] == ["en", "es"]
    jv.si160["player"].suena = True
    jv.si160_feed(b"\x05\x05")
    assert all(s.audio == [b"\x00\x00"] for s in simul.todas)
    simul.todas[0].cb["on_closed"]("quota exceeded")                    # sin cupo: queda el intérprete de siempre
    assert _hasta(lambda: not jv.si160["on"], 3) and jv.ip87["on"] and not jv.si160_puede("ingles")


# ---------------------------------------------------------------- el decisor
def test_decisor(jv, monkeypatch):
    import nucleo.decide160 as D
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "_gemini_for_stt", lambda: {"key": "k"})
    monkeypatch.setattr(jv, "_is_local_ai", lambda *a: False)
    monkeypatch.setattr(jv, "privacy_names_in", lambda x: "Juan" in x)
    monkeypatch.setattr(jv, "nl_catalog", lambda x: (["activa el bluetooth", "gasté 20 mil en almuerzo"], ["limpia los temporales"]))
    monkeypatch.setitem(jv.settings, "nl_decide", True)
    vio, ans = [], {}

    def pide(c, key):
        vio.append(c)
        return {"answers": {"orden": {"type": "choice", "probabilities": ans}}}
    monkeypatch.setattr(D, "_de_pide160", pide)
    jv.de160["sin"] = 0.0
    ans.update(o0=.95, o1=.03, ninguna=.02)
    d = jv.de160_dict("prende esa cosa de los audífonos sin cable", "x")
    assert d["orden"] == "activa el bluetooth" and set(vio[0]["questions"]["orden"]["criteria"]) == {"o0", "o1", "o2", "ninguna"}
    ans.clear()
    ans.update(o1=.9, o0=.05)
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: '{"tipo":"orden","orden":"gasté 85 mil en mercado","seguro":true}')
    assert jv.de160_dict("lo del súper fueron 85 lucas", "x")["orden"] == "gasté 85 mil en mercado"
    ans.clear()
    ans.update(ninguna=.9, o0=.1)
    assert jv.de160_dict("qué bonito día", "x") is None
    n = len(vio)
    assert jv.de160_dict("anota lo de Juan", "x") is None and len(vio) == n      # con nombres de estudiantes no sale nada
    assert not jv.de160_fija("limpia los temporales", "x") and not jv.de160_fija("modo concentración <N> minutos", "x")
    monkeypatch.setattr(D, "_de_pide160", lambda c, k: 1 / 0)
    assert jv.de160_mira("otra cosa") == [] and jv.de160["sin"] > time.time()
    jv.de160["sin"] = 0.0


# ---------------------------------------------------------------- ¿te lo recuerdo?
AHORA = datetime.datetime(2026, 12, 29, 10)


@pytest.mark.parametrize("d,que,op", [
    ("el viernes tengo que entregar el informe", "entregar el informe", "recuérdame el 1 de enero de 2027 a las 7:00 entregar el informe"),
    ("mañana tengo cita con el odontólogo a las 3", "cita con el odontólogo", "recuérdame el 30 de diciembre de 2026 a las 15:00 cita con el odontólogo"),
    ("me toca presentar el proyecto el 20 de febrero", "presentar el proyecto", "recuérdame el 20 de febrero de 2027 a las 7:00 presentar el proyecto"),
    ("oye, el lunes hay reunión de área y no he preparado nada", "reunión de área", "recuérdame el 4 de enero de 2027 a las 7:00 reunión de área")])
def test_propone(d, que, op):
    p = RE.propone(d, AHORA)
    assert p["que"] == que and p["opciones"][0]["orden"] == op


@pytest.mark.parametrize("d", ["tengo que comprar leche", "¿qué tengo el viernes?", "recuérdame el viernes pagar la luz", "ayer tuve cita con el médico", "los martes tengo clase de inglés", "hazme un quiz para el viernes que tengo clase", "abre Word"])
def test_no_propone(d):
    assert RE.propone(d, AHORA) is None


def test_recuerda_en_jarvis(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "guide_mute", "")
    monkeypatch.setitem(jv.settings, "remind_offer", True)
    jv.ra160_oye("en dos días no hago nada")
    d = datetime.date.today() + datetime.timedelta(days=20)
    mes = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()[d.month - 1]
    jv.ra160_oye(f"el {d.day} de {mes} tengo que entregar el informe")
    assert jv.ra160["p"]["que"] == "entregar el informe"
    assert "entregar el informe" in ask("sí, recuérdamelo")[1] and jv.ra160["p"] is None
    jv.ra160.update(p=None)
    monkeypatch.setitem(jv.settings, "remind_offer", False)
    jv.ra160_oye(f"el {d.day} de {mes} tengo que entregar el informe")
    assert jv.ra160["p"] is None
