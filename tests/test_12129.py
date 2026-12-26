"""12.129: solo tu voz, ¿cómo le respondo?, dictar en cualquier programa, comparar documentos, trámites aprendidos y hábitos."""
import datetime
import json
import os
import threading
import time

import numpy as np
import pytest

import aprobaciones
import comparadoc as CD
import dictado as DI
import habitos as HB
import responder as RE
import vozid as V
from test_12128 import COPIA, PLAN, espera, si, tramite  # noqa: F401  (tramite es un fixture)

AQUI = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def voces():
    z = np.load(os.path.join(AQUI, "voces", "voces.npz"))
    out = {}
    for k in z.files:
        y = z[k].astype(np.float32) / 127.5 - 1
        out.setdefault(k.split("_")[0], []).append((np.sign(y) * (np.power(256.0, np.abs(y)) - 1) / 255 * 32767).astype("<i2").tobytes())
    return out


@pytest.fixture(autouse=True)
def _limpio(jv, monkeypatch, tmp_path):
    antes, d = list(aprobaciones.items), aprobaciones._dir
    aprobaciones.items[:] = []
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path / "docs"))
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "conf"))
    monkeypatch.setattr(jv, "save_settings_file", lambda *a, **k: None)
    monkeypatch.setitem(jv.settings, "voice_only", False)
    for x, k in ((jv.vz129, "d"), (jv.vz129, "aprende"), (jv.hb129, "d"), (jv.ap129, "d"), (jv.dk129, "dic"), (jv.re129, "d")):
        monkeypatch.setitem(x, k, None)
    monkeypatch.setitem(jv.vz129, "si", 0.0)
    monkeypatch.setitem(jv.vz129, "sumada", 0.0)
    monkeypatch.setitem(jv.vz129, "rechazos", [])
    monkeypatch.setitem(jv.vz129, "buf", bytearray())
    yield
    aprobaciones.items[:], aprobaciones._dir = antes, d


@pytest.fixture
def avisos(jv, monkeypatch):
    out = []
    monkeypatch.setattr(jv, "notify", lambda t, o="JARVIS": None if jv.en128_take(t) else out.append(t))
    return out


# ============================================================================ SOLO TU VOZ (con voces de verdad)
def test_distingue_personas_de_verdad(voces):
    V.cargar(os.path.join(os.path.dirname(AQUI), "recursos", "vozid.npz"))
    vs = {s: [V.variantes(x) for x in u[:2]] for s, u in voces.items()}
    pf = {s: {k: V.perfil([x[k] for x in v]) for k in v[0]} for s, v in vs.items()}
    for s, u in voces.items():
        for x in u[2:]:
            for quien, p in pf.items():
                r, seg = V.quien(x, p)
                assert (r >= V.UMBRAL) == (quien == s), (s, quien, r)
                assert seg > 2
        otro = next(k for k in voces if k != s)
        a, b = np.frombuffer(u[2], "<i2").astype(float), np.frombuffer(voces[otro][3], "<i2").astype(float)
        b *= np.sqrt((a ** 2).mean() / (b ** 2).mean()) / 10 ** 0.5             # otra persona de fondo, 10 dB más bajo
        assert V.quien((a + b).clip(-32768, 32767).astype("<i2").tobytes(), pf[s])[0] >= V.UMBRAL
    assert V.quien(b"\0" * 64000, pf[s]) == (0.0, 0.0)


@pytest.fixture
def mi_voz(jv, voces, monkeypatch):
    """La persona 2609 es el dueño."""
    jv._rec.clear()
    monkeypatch.setitem(jv.vz129, "path", None)
    jv.vz129_load()
    jv._vz = voces["2609"]
    jv.vz129["aprende"] = {"limpia": [], "bulla": [], "t": time.time(), "raras": 0}
    for i in (0, 1, 0, 1, 0):
        assert jv.vz129_learning(voces["2609"][i])
    assert jv.settings["voice_only"] and "ya reconozco tu voz" in jv._rec.said()
    return voces


def test_aprende_y_guarda_solo_numeros(jv, mi_voz):
    crudo = open(jv.vz129["path"], "rb").read()
    assert len(crudo) < 120000 and jv.vz129["aprende"] is None
    jv.vz129["d"] = None
    assert jv.vz129_check(mi_voz["2609"][2]) is True and jv.vz129_check(mi_voz["3331"][2]) is False


def test_al_aprender_rechaza_otra_persona_y_frases_cortas(jv, voces):
    jv._rec.clear()
    jv.vz129_load()
    jv.vz129["aprende"] = {"limpia": [], "bulla": [], "t": time.time(), "raras": 0}
    jv.vz129_learning(voces["2609"][0][:32000])
    assert "Muy corto" in jv._rec.said()
    jv.vz129_learning(voces["2609"][0])
    jv.vz129_learning(voces["1998"][1])
    assert "sonó distinta" in jv._rec.said() and len(jv.vz129["aprende"]["limpia"]) == 1


def test_no_obedece_a_otro_pero_cualquiera_lo_calla(jv, mi_voz, monkeypatch):
    hechas = []
    monkeypatch.setattr(jv, "submit_command", lambda t, o="": hechas.append(t))
    monkeypatch.setattr(jv, "refine_speech", lambda raw, fb: fb)
    monkeypatch.setattr(jv, "live_mode", lambda: "clasico")
    monkeypatch.setattr(jv, "convo", dict(jv.convo))
    monkeypatch.setattr(jv, "wake_until", 0.0)
    jv.handle_voice("jarvis abre word", mi_voz["3331"][2])
    assert hechas == []
    jv.handle_voice("jarvis abre word", mi_voz["2609"][2])
    assert hechas == ["abre word"]
    assert not jv.vz129_block(mi_voz["3331"][2], "jarvis cállate") and not jv.vz129_block(mi_voz["3331"][2], "parada de emergencia")
    assert not jv.vz129_block(b"\0" * 9000, "jarvis")                     # llamarlo a secas sí; la orden se comprueba después
    jv.vz129["si"] = 0
    assert jv.vz129_block(b"\0" * 9000, "jarvis abre word")
    monkeypatch.setitem(jv.settings, "voice_only", False)
    assert not jv.vz129_block(mi_voz["3331"][2], "jarvis abre word")


def test_en_vivo_no_ejecuta_lo_de_otro(jv, mi_voz, monkeypatch):
    hechas = []
    monkeypatch.setattr(jv, "live_run_order", lambda o: hechas.append(o) or {"result": "ok"})
    c = [{"id": "1", "name": "ejecutar_orden", "args": {"orden": "abre word"}}]
    jv.vz129_feed(mi_voz["1998"][2])
    assert "error" in jv._live_tools(c)[0]["response"] and not hechas
    jv.vz129["buf"].clear()
    jv.vz129_feed(mi_voz["2609"][3])
    assert jv._live_tools(c)[0]["response"] == {"result": "ok"}


def test_si_la_red_falla_no_queda_sordo(jv, mi_voz, monkeypatch):
    monkeypatch.setattr(V, "quien", lambda *a: 1 / 0)
    assert not jv.vz129_block(mi_voz["3331"][2], "jarvis abre word")


def test_ordenes_de_voz_propia(jv, ask, monkeypatch):
    assert "Primero tengo que conocer tu voz" in ask("solo hazme caso a mí")[1]
    assert "frente al computador" in ask("aprende mi voz", phone=True)[1]
    assert "Todavía no conozco" in ask("¿reconoces mi voz?")[1]


# ============================================================================ ¿CÓMO LE RESPONDO?
@pytest.mark.parametrize("s,p", [("¿Cómo le respondo?", ""), ("ayúdame a responder este mensaje: Hola profe", "Hola profe"), ("¿cómo le respondo a esta señora?", ""), ("cómo respondo un examen", None),
                                 ("qué le contesto a mi jefe sobre el aumento", None), ("cómo respondo la pregunta 5", None)])
def test_pedido_de_respuesta(s, p):
    assert RE.pedido(s) == p


RESP = {"quien": "acudiente", "quiere": "Entender por qué perdió", "tono": "molesto", "riesgo": "medio", "porque": "puede escalar", "cuidado": "no prometas cambiar la nota",
        "respuestas": [{"estilo": "Cordial", "texto": "Buenas tardes, le explico."}, {"estilo": "Breve", "texto": "Hablemos el [día]."}, {"estilo": "Firme", "texto": "La nota es la que obtuvo."}]}


def test_responder_y_usar(jv, ask, monkeypatch, avisos):
    pedidos, pegado, enviadas = [], [], []
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: pedidos.append(m[0]["content"]) or json.dumps(RESP))
    monkeypatch.setattr(jv, "show", lambda t, o: enviadas.append(t))
    ask("ayúdame a responder este mensaje: Profe, ¿por qué mi hijo perdió?")
    assert espera(lambda: enviadas)
    assert "Qué quiere: Entender por qué perdió" in enviadas[0] and "2. Breve" in enviadas[0] and "141" not in enviadas[0]
    monkeypatch.setattr(jv.skills, "target_window", lambda: 5)
    monkeypatch.setattr(jv.skills, "focus_window", lambda h: None)
    monkeypatch.setattr(jv.skills, "_paste_type", pegado.append)
    said = ask("usa la 2")[1]
    assert pegado == ["Hablemos el [día]."] and "sin enviarla" in said and "corchetes" in said
    ask("hazlas más cortas")
    assert espera(lambda: len(enviadas) == 2) and "Esta vez las quiere: cortas" in pedidos[1]


def test_senales_de_peligro_no_dependen_de_la_ia(jv, monkeypatch, avisos):
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: "no es json")
    jv.re129_make("Profe, mi papá me pega y ya no quiero vivir")
    assert "ruta de atención" in avisos[0] and "141" in avisos[0] and "123" in avisos[0]
    assert not RE.alerta("Buenos días, el niño amaneció enfermo")


def test_no_lee_claves_copiadas(jv, ask, monkeypatch):
    import nucleo.responder129 as M
    monkeypatch.setattr(M, "re129_leer", lambda: "password: abc12345")
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: pytest.fail("la mandó a la IA"))
    assert "parece una clave" in ask("¿cómo le respondo?")[1]


# ============================================================================ DICTAR
class Motor:
    def __init__(self):
        self.n = 0

    def feed(self, data, peak):
        self.n += 1
        return "hola pues zeti coma eh ya quedo" if data.count(0) == len(data) and self.n > 3 else None

    def reset(self):
        pass


@pytest.mark.parametrize("suelta", [True, False])
def test_dictar_con_la_tecla(jv, monkeypatch, suelta):
    monkeypatch.setitem(jv.settings, "mic_enabled", True)
    monkeypatch.setitem(jv.state, "mic", "on")
    monkeypatch.setitem(jv.dk129, "dic", {"zeti": "Zeti"})
    monkeypatch.setattr(jv, "refine_speech", lambda raw, fb: fb)
    pegado, m = [], Motor()
    monkeypatch.setattr(jv.skills, "_paste_type", pegado.append)
    fin = threading.Event()

    def mic():
        while not fin.is_set():
            if jv.dk129["on"]:
                jv.dk129_feed(m, b"\x01\x02" * 4000, 0.3)
            time.sleep(0.01)
    threading.Thread(target=mic, daemon=True).start()
    try:
        t0 = time.time()
        jv.dk129_key(lambda k=0x44: k == 0x44 and time.time() - t0 < (0.7 if suelta else 0.05))
        if not suelta:                                  # toque corto: sigue abierto hasta el segundo toque
            assert jv.dk129["on"] and not pegado
            time.sleep(0.2)
            jv.dk129_key(lambda k=0: False)
        assert pegado == ["Hola pues Zeti, ya quedo "] and not jv.dk129["on"]
    finally:
        fin.set()


def test_diccionario(jv, ask):
    assert "escribo «profe@colegio.edu.co»" in ask("cuando dicte mi correo escribe profe@colegio.edu.co")[1]
    assert DI.aplicar("Escribe a mi Correo.", jv.dk129_dic()) == "Escribe a profe@colegio.edu.co."
    assert DI.aplicar("zetita", {"zeti": "Z"}) == "zetita"
    assert "Quité" in ask("quita mi correo de mi diccionario")[1] and jv.dk129_dic() == {}


# ============================================================================ COMPARAR
A = "Circular 5\nLa reunión es el viernes 3 de marzo a las 7 a. m.\nTraer el cuaderno.\nEste párrafo cambia de lugar en la hoja.\nAtentamente, rectoría"
B = "Circular 5\nEste párrafo cambia de lugar en la hoja.\nLa reunión es el viernes 10 de marzo a las 8 a. m.\nTraer el cuaderno.\nEl uniforme es obligatorio.\nAtentamente, rectoría"


def test_comparar_textos():
    r = CD.comparar(A, B)
    assert sorted(c["tipo"] for c in r) == ["cambió", "movido", "nuevo"] and [c for c in r if c["dato"]][0]["tipo"] == "cambió"
    assert CD.comparar(A, A) == []


def test_comparar_word_y_excel(jv, ask, tmp_path, avisos, monkeypatch):
    import adjuntos
    import docx
    import openpyxl
    monkeypatch.setattr(adjuntos, "items", [])
    for i, t in enumerate((A, B)):
        d = docx.Document()
        for p in t.split("\n"):
            d.add_paragraph(p)
        p = tmp_path / f"v{i}.docx"
        d.save(p)
        adjuntos.items.append({"id": str(i), "nombre": p.name, "tipo": adjuntos.kind_of(p.name), "ruta": str(p), "ext": ".docx", "t": time.time() + i / 100, "bytes": 1, "paginas": 1})
    ask("compara estos dos documentos")
    assert espera(lambda: avisos)
    assert "1 párrafo cambiado" in avisos[0] and "números o fechas" in avisos[0]
    f = os.path.join(jv.settings["output_dir"], "Comparaciones", os.listdir(os.path.join(jv.settings["output_dir"], "Comparaciones"))[0])
    runs = [(r.text.strip(), r.font.strike) for p in docx.Document(f).paragraphs for r in p.runs]
    assert ("3", True) in runs and ("10", None) in runs
    ps = []
    for i, n in enumerate((3.0, 3.5)):
        wb = openpyxl.Workbook()
        wb.active.append(["Nombre", "Final"])
        wb.active.append(["Ana", n])
        ps.append({"nombre": f"n{i}.xlsx", "ruta": str(tmp_path / f"n{i}.xlsx"), "tipo": "excel"})
        wb.save(ps[-1]["ruta"])
    assert jv.cd129_run(*ps) and "1 diferencia." in avisos[1]
    assert jv.cd129_run(ps[0], ps[0]) == "" and "dicen lo mismo" in avisos[2]


# ============================================================================ TRÁMITES APRENDIDOS
def test_tramite_aprendido_se_repite_sin_ia(jv, ask, tramite, avisos, monkeypatch):      # noqa: F811
    monkeypatch.setitem(jv.tw128, "on", False)
    tramite.xl.h["planilla.xlsx"][2][2] = None           # nada que pisar
    tramite.guion += [{"accion": "excel_ver", "libro": "notas"}, COPIA, {"accion": "final", "respuesta": "Copié las definitivas."}]
    jv.tw128_run("copia la columna final de notas a la planilla", PLAN)
    assert len(jv.ap129_items()) == 1 and [p["accion"] for p in jv.ap129_items()[0]["pasos"]] == ["excel_copiar"]
    tramite.vistos.clear()
    assert "1, copia la columna final" in ask("mis trámites de Windows")[1]
    ask("repite el trámite de la planilla")
    assert not tramite.xl.hecho[1:]                      # pide permiso otra vez
    si(jv)
    assert espera(lambda: len(tramite.xl.hecho) == 2 and len(avisos) == 2)
    assert "repetí el trámite" in avisos[1] and tramite.vistos == []      # sin una sola pregunta a la IA


def test_si_la_ventana_cambio_sigue_la_ia(jv, tramite, avisos):      # noqa: F811
    tramite.guion += [{"accion": "final", "respuesta": "No veo ese botón."}]
    jv.tw128_run("pulsa publicar", PLAN, [{"accion": "pulsar", "_nombre": "Publicar", "_tipo": "botón"}])
    assert avisos == ["No veo ese botón."] and len(tramite.vistos) == 1 and not tramite.hechos


def test_lo_grave_vuelve_a_pedir_permiso_al_repetir(jv, tramite, avisos):      # noqa: F811
    th = threading.Thread(target=jv.tw128_run, args=("manda el correo", PLAN, [{"accion": "pulsar", "_nombre": "Enviar", "_tipo": "botón"}]))
    th.start()
    assert espera(lambda: aprobaciones.pending()) and not tramite.hechos
    jv.resolve_approval(aprobaciones.pending()[0]["id"], False)
    th.join(5)
    assert not tramite.hechos


# ============================================================================ HÁBITOS
@pytest.mark.parametrize("s,n", [("nuevo hábito: caminar 30 minutos de lunes a viernes", ("Caminar 30 minutos", [0, 1, 2, 3, 4], 0)), ("quiero crear el hábito de leer todos los días", ("Leer", list(range(7)), 0)),
                                 ("crea un hábito: ejercicio 3 veces por semana", ("Ejercicio", list(range(7)), 3)), ("nuevo hábito tomar agua los martes y jueves", ("Tomar agua", [1, 3], 0))])
def test_leer_habito(s, n):
    h = HB.leer_nuevo(s)
    assert (h["nombre"], h["dias"], h["veces"]) == n


def test_racha():
    D = datetime.date
    h = {"nombre": "Caminar", "dias": [0, 1, 2, 3, 4], "veces": 0, "desde": "2026-12-01", "hechos": ["2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22"]}
    assert HB.racha(h, D(2026, 12, 22)) == 4 and HB.racha(h, D(2026, 12, 23)) == 4 and HB.racha(h, D(2026, 12, 24)) == 0      # el fin de semana no la rompe; hoy sin hacer tampoco
    s = {"nombre": "Nadar", "dias": list(range(7)), "veces": 2, "desde": "2026-12-01", "hechos": ["2026-12-08", "2026-12-10", "2026-12-15", "2026-12-19", "2026-12-21"]}
    assert HB.racha(s, D(2026, 12, 22)) == 2 and HB.pendiente(s, D(2026, 12, 22))


def test_habitos_por_voz(jv, ask, avisos):
    assert ask("ya caminé")[0] != "HÁBITOS"
    assert "de lunes" not in ask("nuevo hábito: caminar 30 minutos")[1]
    assert "racha de 1 día" in ask("ya caminé")[1]
    assert "Ya lo tenía" in ask("marca caminar")[1]
    ask("nuevo hábito: leer")
    assert "Leer: falta hoy" in ask("¿cómo van mis hábitos?")[1]
    hoy = datetime.datetime.combine(datetime.date.today(), datetime.time(19, 5))
    jv.habitos129_tick(hoy)
    jv.habitos129_tick(hoy)
    assert avisos == ["De tus hábitos falta hoy: leer."]
    assert "Quité" in ask("borra el hábito de leer")[1]


def test_lo_nuevo_esta_en_la_guia(jv):
    assert sum("(12.129)" in n for n, _ in jv.CAPABILITIES) == 6
