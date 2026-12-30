"""12.156: automatizaciones que se revisan solas, YouTube por dentro, convocatorias, preguntar en el pódcast, el mapa de lo que sé y el «shhh»."""
import datetime
import json
import os
import re
import wave

import pytest

import autorevisa as AR
import convocatorias as CV
import flujos as FL
import guiaviva
import sabermapa as SM
import tareas
import ytinvestiga as YI

np = pytest.importorskip("numpy")
RATE = 16000


@pytest.fixture(autouse=True)
def limpio(jv, monkeypatch, tmp_path):
    import aprobaciones
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "conf"))
    os.makedirs(jv.CONFIG_DIR)
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path / "doc"))
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setattr(jv, "_idle_seconds", lambda: 0)
    antes, tk, gd = list(aprobaciones.items), list(tareas.tasks), dict(guiaviva.data)
    AR.configure(str(tmp_path / "rev.json"))
    CV.configure(str(tmp_path / "conv.json"))
    FL.configure(str(tmp_path / "fl.json"))
    monkeypatch.setattr(tareas, "save", lambda: None)
    monkeypatch.setattr(guiaviva, "save", lambda: None)
    jv.rv156.update(k="", t=0.0, hasta=0.0, dia="", ult="")
    jv.yt156.update(hits=[], t=0.0)
    yield
    aprobaciones.items[:] = antes
    tareas.tasks[:] = tk
    guiaviva.data.clear()
    guiaviva.data.update(gd)
    for m, n in ((AR, "a"), (CV, "b"), (FL, "c")):
        m.configure(str(tmp_path / n))


# ------------------------------------------------------------------ «shhh»
def _pcm(x):
    return (np.clip(x, -1, 1) * 32767).astype("int16").tobytes()


def _soplo(seg, fuerza, lo=2500, hi=7000, semilla=1):
    r = np.random.default_rng(semilla).standard_normal(int(seg * RATE))
    f = np.fft.rfft(r)
    q = np.fft.rfftfreq(len(r), 1 / RATE)
    f[(q < lo) | (q > hi)] = 0
    x = np.fft.irfft(f, len(r))
    return x / np.abs(x).max() * fuerza


def _voz(seg, fuerza=0.3):
    """Algo parecido a hablar: vocales con armónicos y eses cortas de 120 ms."""
    t = np.arange(int(seg * RATE)) / RATE
    v = sum(np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 20)) * (0.5 + 0.5 * np.sin(2 * np.pi * 4 * t))
    v = v / np.abs(v).max() * fuerza
    for i in range(int(seg / 0.5)):
        a = int((i * 0.5 + 0.2) * RATE)
        n = int(0.12 * RATE)
        v[a:a + n] = _soplo(0.12, fuerza * 0.6, 3500, 7500, i)[:len(v[a:a + n])]
    return v


def _oye(x):
    import chist
    o, hits = chist.Oido(), 0
    b = _pcm(x)
    for i in range(0, len(b), 8000):
        hits += o.feed(b[i:i + 8000])
    return hits


def test_shhh_si_y_lo_demas_no():
    ruido = np.random.default_rng(3).standard_normal(RATE * 2) * 0.002
    assert _oye(np.concatenate([ruido, _soplo(0.9, 0.2), ruido])) == 1
    assert _oye(np.concatenate([ruido, _soplo(0.9, 0.05), ruido])) == 1                       # suave
    voz = _voz(4)
    assert _oye(voz) == 0                                                                    # hablar, con sus eses
    con = voz * 0.08
    con[RATE:RATE + int(0.9 * RATE)] += _soplo(0.9, 0.25)
    assert _oye(con) == 1                                                                    # con su propia voz saliendo por los parlantes
    assert _oye(np.concatenate([ruido, _soplo(0.2, 0.3), ruido])) == 0                        # una «s» larga
    assert _oye(np.concatenate([ruido, 0.3 * np.sin(2 * np.pi * 3500 * np.arange(RATE) / RATE), ruido])) == 0      # un pitido
    t = np.arange(RATE * 2) / RATE
    assert _oye(0.3 * np.sin(2 * np.pi * 220 * t)) == 0                                       # música
    assert _oye(_soplo(12, 0.1)) <= 1                                                        # lluvia: como mucho una vez, no todo el rato


def test_shhh_lo_calla(jv, monkeypatch):
    cortes = []
    monkeypatch.setattr(jv, "stop_speech", lambda log=True: cortes.append(1))
    jv.ch156.update(oido=None, roto=False)
    b = _pcm(np.concatenate([np.zeros(RATE // 2) + 1e-4, _soplo(0.9, 0.2)]))
    assert sum(jv.ch156_calla(b[i:i + 8000]) for i in range(0, len(b), 8000)) == 1 and cortes == [1]
    monkeypatch.setitem(jv.settings, "shh_stop", False)
    assert not jv.ch156_calla(b)


# ------------------------------------------------------------------ automatizaciones que se revisan
def _flujo(on=True):
    return FL.pon({"nombre": "Correo de Ana", "on": on, "si": {"tipo": "correo", "de": "ana"}, "haz": [{"tipo": "avisar", "donde": "pc", "texto": ""}]})


def test_propone_con_razon():
    todo = {"pausar", "urgente", "cambia", "celular"}
    for i in range(4):
        AR.corrio("f:1", True, f"texto {i}")
        AR.opina("f:1", False)
    assert AR.propone("f:1", todo) is None                              # con cuatro veces no opina
    AR.corrio("f:1", True, "otro")
    p = AR.propone("f:1", todo)
    assert p["que"] == "urgente" and "callaste" in p["porque"]
    AR.rechaza(p)
    assert AR.propone("f:1", todo)["que"] == "pausar"                   # esa no; la siguiente que sirve
    assert AR.propone("f:1", todo, datetime.datetime.now() + datetime.timedelta(days=40))["que"] == "urgente"
    for i in range(6):
        AR.corrio("t:2", True, "No hay correos nuevos.")
    assert AR.propone("t:2", todo)["que"] == "cambia"
    for i in range(6):
        AR.corrio("t:3", i < 2, f"falla {i}")
    assert AR.propone("t:3", todo)["que"] == "pausar"
    for i in range(6):
        AR.corrio("t:4", True, f"clima {i}", ausente=True)
    assert AR.propone("t:4", todo)["que"] == "celular" and AR.propone("t:4", {"pausar"}) is None
    for i in range(8):
        AR.corrio("t:5", True, f"todo bien {i}")
    assert AR.propone("t:5", todo) is None


def test_aplica_filtra_y_deshace(jv, ask, monkeypatch):
    pedidas = []
    monkeypatch.setattr(jv, "request_approval", lambda tipo, titulo, detalle="", on_ok=None, on_no=None, **k: pedidas.append((detalle, on_ok, on_no)))
    dichos = []
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    x = _flujo()
    ctx = {"de": "Ana", "asunto": "Fotos del paseo", "texto": "Te mando las fotos.", "correo": {"x": 1}, "titulo": "correo de Ana"}
    for i in range(5):
        jv.fl154_corre(x, dict(ctx, asunto=f"Fotos {i}"))
        jv.rv156_corte()                                                # lo callas cada vez
    ask("revisa mis automatizaciones")
    assert "Correo de Ana" in pedidas[0][0] and "urgente" in pedidas[0][0]
    pedidas[0][1]()
    y = FL.busca(x["id"])
    assert y["haz"][0]["filtro"] == "urgente" and "solo si es urgente" in FL.describe(y)
    n = len(dichos)
    assert "no es urgente" in jv.fl154_corre(y, dict(ctx))[0][1] and len(dichos) == n
    jv.fl154_corre(y, dict(ctx, texto="El plazo vence mañana."))
    assert len(dichos) == n + 1
    assert "como estaba" in ask("deja la automatización como estaba")[1]
    assert FL.busca(x["id"])["haz"][0]["filtro"] == ""
    assert "nada que cambiar" in ask("¿cómo van mis automatizaciones?")[1]


def test_tarea_que_repite_y_una_al_dia(jv, monkeypatch):
    monkeypatch.setattr(jv, "telegram_run", lambda o: "No tienes correos nuevos.")
    dichos = []
    monkeypatch.setattr(jv, "reply", lambda t, o="": dichos.append(t))
    t = {"id": "t1", "orden": "lee mis correos", "cuando": "07:00", "entrega": "voz", "activa": True, "ultima": ""}
    tareas.tasks[:] = [t]
    for _ in range(5):
        jv.run_task(t)
    assert len(dichos) == 5
    pedidas = []
    monkeypatch.setattr(jv, "request_approval", lambda tipo, titulo, detalle="", on_ok=None, on_no=None, **k: pedidas.append((k, on_ok)))
    a = datetime.datetime.now().replace(hour=10)
    assert "distinto a la vez anterior" in jv.rv156_tick(a) and jv.rv156_tick(a) == "" and pedidas[0][0]["quiet"]
    pedidas[0][1]()
    dichos.clear()
    jv.run_task(t)                                                      # la primera con el cambio se dice; la repetida no
    jv.run_task(t)
    assert t["filtro"] == "cambia" and len(dichos) == 1
    jv.rv156["dia"] = ""
    assert jv.rv156_tick(a.replace(hour=3)) == ""


def test_eso_no_me_sirve(jv, ask):
    jv.av126["t"] = 0.0
    AR.corrio("f:9", True, "x")
    jv.rv156.update(k="f:9", t=__import__("time").time())
    assert "Anotado" in ask("eso no me sirve")[1] and AR.data["veces"]["f:9"][-1]["op"] == -1


# ------------------------------------------------------------------ YouTube
def _pagina(vs):
    c = [{"videoRenderer": {"videoId": i, "title": {"runs": [{"text": t}]}, "ownerText": {"runs": [{"text": "Profe Alex"}]}, "lengthText": {"simpleText": d}}} for i, t, d in vs]
    return "<script>var ytInitialData = " + json.dumps({"contents": {"x": [{"itemSectionRenderer": {"contents": c}}]}}) + ";</script>"


@pytest.mark.parametrize("frase,tema", [
    ("busca en YouTube cómo explican las fracciones con material concreto", "cómo explican las fracciones con material concreto"),
    ("investiga en youtube sobre la fotosíntesis", "la fotosíntesis"), ("Jarvis, compara videos sobre el ciclo del agua", "el ciclo del agua"),
    ("¿qué dicen en YouTube sobre el teorema de Pitágoras?", "el teorema de Pitágoras"), ("busca un video que explique bien la división", "la división"),
    ("encuentra el minuto donde explican el mínimo común múltiplo en youtube", "el mínimo común múltiplo")])
def test_pide_youtube(frase, tema):
    assert YI.pide(frase) == tema


def test_lo_demas_de_youtube_sigue_igual():
    for f in ("busca en youtube a Shakira", "pon en youtube música relajante", "abre youtube", "resume este video https://youtu.be/abcdefghijk", "compara videos de mi celular",
              "revisa los videos de mi galería", "busca el video que hizo Antigravity"):
        assert YI.pide(f) == "", f


def test_youtube_completo(jv, ask, monkeypatch):
    vs = [("aaaaaaaaaaa", "Fracciones con tiras", "12:30"), ("bbbbbbbbbbb", "Fracciones rápido", "0:40"), ("ccccccccccc", "Regletas y fracciones", "8:00")]
    monkeypatch.setattr(jv, "_get_text", lambda u, timeout=12: _pagina(vs))
    assert [v["id"] for v in jv.yt156_busca("fracciones")] == ["aaaaaaaaaaa", "ccccccccccc", "bbbbbbbbbbb"]      # los muy cortos, al final

    def subs(v):
        if v == "bbbbbbbbbbb":
            raise ValueError("sin subtítulos")
        return "", [(i * 21, f"explicación número {i} de las fracciones con papel y tijeras") for i in range(20)]
    import nucleo.youtube156 as Y
    monkeypatch.setattr(Y, "yt156_subs", subs)
    pedido = []

    def ia(m, **k):
        pedido.append(m[0]["content"])
        return json.dumps({"respuesta": "Los dos usan material.", "coinciden": "Empiezan doblando papel.", "difieren": "", "mejor": 2,
                           "videos": [{"n": 1, "idea": "usa tiras", "minuto": "01:24"}, {"n": 2, "idea": "usa regletas", "minuto": "59:00"}, {"n": 7, "idea": "no existe", "minuto": "00:01"}]})
    monkeypatch.setattr(jv, "ai_chat", ia)
    monkeypatch.setattr(jv, "start_job", lambda lab, fn, name="": fn())
    monkeypatch.setitem(jv.state, "ai", "ok")
    ab, chat, dichos = [], [], []
    monkeypatch.setattr(jv.webbrowser, "open", lambda u, *a: ab.append(u))
    monkeypatch.setattr(jv, "push_chat", lambda r, t, s="": chat.append(t))
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    ask("busca en YouTube cómo explican las fracciones con material concreto")
    assert "Regletas y fracciones" in dichos[-1] and len(jv.yt156["hits"]) == 2
    assert jv.yt156["hits"][0]["seg"] == 399 and jv.yt156["hits"][1]["seg"] == 84        # un minuto que no existe se ajusta al más cercano de verdad
    assert "&t=84s" in chat[-1] and "TRANSCRIPCIÓN 1" in pedido[0]
    ask("abre el mejor")
    assert ab[-1].endswith("v=ccccccccccc&t=399s")
    ask("abre el video 2")
    assert ab[-1].endswith("v=aaaaaaaaaaa&t=84s")


def test_trozos_del_tema():
    segs = [(i * 20, "hablemos de otra cosa sin relación " * 6 if i != 50 else "aquí va la fotosíntesis de las plantas " * 5) for i in range(120)]
    t = YI.trozos(segs, "la fotosíntesis", 2500)
    assert "fotosíntesis" in t and len(t) <= 2600 and "[16:40]" in t


# ------------------------------------------------------------------ convocatorias
HOY = datetime.date(2026, 12, 29)


def test_frases_convocatorias():
    si = {"busca convocatorias para mí": "busca", "¿qué becas hay para docentes?": "busca", "busca becas de maestría": "busca", "¿qué convocatorias hay abiertas?": "busca",
          "vigila convocatorias para mí": "vigila", "avísame cuando salgan becas para docentes": "vigila", "deja de vigilar convocatorias": "deja",
          "prepara los papeles de la convocatoria 1": "papeles", "abre la convocatoria 2": "ver", "no me sirve la convocatoria 3": "no",
          "para convocatorias, soy licenciado en matemáticas y me interesan becas": "perfil", "mis convocatorias": "lista"}
    for f, k in si.items():
        assert (CV.pide(f) or ("",))[0] == k, f
    for f in ("busca cursos de cocina", "¿qué becas ganó Juan?", "abre la 2", "carta para la beca de Ana Ruiz de 11A", "avísame cuando haya novedades sobre el concurso docente", "muéstrame mis cursos"):
        assert CV.pide(f) is None, f


def test_fecha_solo_si_esta_en_la_pagina():
    assert CV.fechas("Cierre: 15 de enero de 2027 y 2027-02-01, o 3/03/2027. El 31 de febrero de 2027 no existe") == {datetime.date(2027, 1, 15), datetime.date(2027, 2, 1), datetime.date(2027, 3, 3)}
    pags = [{"url": "https://www.icetex.gov.co/becas", "texto": "Beca de maestría. Cierra el 15 de enero de 2027."}, {"url": "https://blog.com/x", "texto": "Concurso, cerró el 3 de marzo de 2026"}]
    d = {"convocatorias": [
        {"pagina": 1, "titulo": "Beca de maestría para docentes", "entidad": "Icetex", "tipo": "beca", "cierra": "2027-01-15", "encaje": "medio", "por_que": "Eres licenciado.", "papeles": ["Diploma"]},
        {"pagina": 1, "titulo": "Curso de robótica", "tipo": "curso", "cierra": "2027-05-05", "encaje": "alto"},
        {"pagina": 2, "titulo": "Concurso viejo", "cierra": "2026-03-03"}, {"pagina": 9, "titulo": "Inventada"}, {"pagina": 0, "titulo": "Otra"}]}
    r = CV.limpia(d, pags, HOY)
    assert [(x["titulo"], x["cierra"], x["oficial"]) for x in r] == [("Curso de robótica", "", True), ("Beca de maestría para docentes", "2027-01-15", True)]
    assert not CV.es_oficial("https://gov.co.estafa.com/x") and CV.es_oficial("https://www.semcali.gov.co/a")


def test_convocatorias_completo(jv, ask, monkeypatch):
    import nucleo.convocatorias156 as C
    futura = datetime.date.today() + datetime.timedelta(days=30)
    texto = f"<html><body><p>Beca para docentes. Cierre de inscripciones: {futura.isoformat()}.</p><p>{'Requisitos: ser docente. ' * 30}</p></body></html>"
    monkeypatch.setattr(jv, "ws118_search", lambda q, limit=6, wiki=False: [{"url": "https://www.icetex.gov.co/b", "titulo": "Beca", "fuente": "", "resumen": ""}])
    monkeypatch.setattr(jv, "_get_public", lambda u, timeout=12: texto)
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: json.dumps({"convocatorias": [{"pagina": 1, "titulo": "Beca para docentes", "entidad": "Icetex", "tipo": "beca", "cierra": futura.isoformat(), "encaje": "alto",
                                                                                     "por_que": "Eres docente.", "papeles": ["Diploma de licenciatura"], "requisitos": ["Ser docente"]}]}))
    monkeypatch.setattr(jv, "start_job", lambda lab, fn, name="": fn())
    dichos = []
    monkeypatch.setattr(jv, "notify", lambda t, o="": dichos.append(t))
    monkeypatch.setattr(jv, "push_chat", lambda *a: None)
    monkeypatch.setattr(jv, "_open_doc", lambda p: None)
    comp = []
    monkeypatch.setattr(C.compromisos, "add", lambda t, o="voz", now=None: comp.append(t))
    ask("busca convocatorias para mí")
    assert "Beca para docentes, de Icetex" in dichos[-1] and "página oficial" in dichos[-1]
    r = ask("prepara los papeles de la convocatoria 1")[1]
    f = os.listdir(os.path.join(jv.settings["output_dir"], "Convocatorias"))
    assert "La inscripción la haces tú" in r and f == ["Beca para docentes.docx"] and "Inscribirme en Beca" in comp[0]
    n = len(dichos)
    C._cv_trabaja156("", True)                                          # al vigilar, lo que ya conoces no se repite
    assert len(dichos) == n
    ask("no me sirve la convocatoria 1")
    C._cv_trabaja156("", False)
    assert "No encontré" in dichos[-1]
    ask("vigila becas para docentes")
    assert CV.data["vigila"] and not CV.toca(datetime.date.today()) and CV.toca(datetime.date.today() + datetime.timedelta(days=3))


# ------------------------------------------------------------------ pódcast
def _pod(jv):
    guiaviva.data["podcasts"] = {"abc": {"titulo": "Fracciones", "curso": "7A · Matemáticas", "tema": "fracciones", "mp3": "", "creado": "2026-12-29 10:00",
                                         "guion": {"titulo": "Fracciones", "lineas": [{"quien": "Laura", "texto": f"Línea {i} <b>x</b>"} for i in range(10)]}}}
    jv.pc156["ip"].clear()
    return jv.mobile_app.test_client()


def test_preguntar_en_el_podcast(jv, ask, monkeypatch):
    c = _pod(jv)
    h = c.get("/a/abc").get_data(as_text=True)
    assert "Tengo una pregunta" in h and "&lt;b&gt;" in h
    pedido = []

    def ia(m, **k):
        pedido.append(m[0]["content"])
        return json.dumps({"lineas": [{"quien": "Mateo", "texto": "Buena *pregunta*."}, {"quien": "Laura", "texto": "Mira la mitad."}], "del_tema": True})
    monkeypatch.setattr(jv, "practice_chat", ia)

    def graba(s, p):
        open(p, "wb").write(b"mp3")
        return p
    monkeypatch.setattr(jv, "synth_podcast", graba)
    r = c.post("/a/abc/pregunta", json={"texto": "¿Por qué se voltea la fracción?", "parte": 0.5}).get_json()
    assert r["ok"] and r["lineas"][0] == {"quien": "Mateo", "texto": "Buena pregunta."} and c.get(r["mp3"]).data == b"mp3"
    assert "Línea 4" in pedido[0] and "PREGUNTA" in pedido[0]
    assert c.post("/a/abc/pregunta", json={"texto": "por que se voltea la fraccion"}).get_json()["ok"] and len(pedido) == 1      # la misma: sin gastar IA
    assert "2 veces" in ask("¿qué preguntaron en el pódcast?")[1]
    for i in range(5):
        c.post("/a/abc/pregunta", json={"texto": f"pregunta distinta {i}"})
    assert "varias preguntas" in c.post("/a/abc/pregunta", json={"texto": "otra más por favor"}).get_json()["msg"]
    assert c.get("/a/abc/r/../../x.mp3").status_code == 404 and c.get("/a/abc/r/0123456789ab.mp3").status_code == 404
    ask("cierra las preguntas del pódcast")
    assert "Tengo una pregunta" not in c.get("/a/abc").get_data(as_text=True)
    assert not c.post("/a/abc/pregunta", json={"texto": "hola a todos"}).get_json()["ok"]
    jv.settings["podcast_ask"] = True


def test_podcast_sin_ia_queda_anotada(jv, monkeypatch):
    c = _pod(jv)
    monkeypatch.setattr(jv, "practice_chat", lambda *a, **k: (_ for _ in ()).throw(jv.AIError("x")))
    r = c.post("/a/abc/pregunta", json={"texto": "¿qué es un denominador?"}).get_json()
    assert not r["ok"] and "anotada" in r["msg"] and guiaviva.data["podcasts"]["abc"]["preguntas"][0]["q"] == "¿qué es un denominador?"


# ------------------------------------------------------------------ el mapa
def test_mapa_une_y_no_exagera():
    N = SM.nodo
    ns = [N("a", "ti", "Enseño robótica"), N("b", "temas", "robótica educativa"), N("c", "biblioteca", "Manual de convivencia"), N("p", "personas", "Rosa"), N("h", "personas", "Trabaja de noche", padre="p")]
    m = SM.arma(ns)
    assert ["p", "h", "de", ""] in m["lazos"] and any({"a", "b"} == set(x[:2]) for x in m["lazos"]) and m["grupos"]["personas"]["n"] == 2
    m = SM.arma([N(str(i), "ti" if i % 2 else "temas", "palabra comun") for i in range(300)])
    assert len(m["nodos"]) == SM.MAX_NODOS and not m["lazos"]


def test_mapa_corrige_y_borra(jv, ask, monkeypatch):
    import perfil
    monkeypatch.setattr(perfil, "save", lambda: None)
    antes = list(perfil.facts)
    try:
        perfil.facts[:] = [{"id": "z1", "texto": "vivo en Cali", "fecha": "2026-12-01"}]
        r = jv.handle_saber156({})
        n = next(x for x in r["nodos"] if x["id"] == "pf:z1")
        assert n["t"] == "vives en Cali" and "borrar" in n["puede"]
        assert jv.handle_saber156({"accion": "corregir", "id": "pf:z1", "texto": "vivo en Palmira"})["msg"] == "Corregido." and perfil.facts[0]["texto"] == "vivo en Palmira"
        assert "ya no lo recuerdo" in jv.handle_saber156({"accion": "borrar", "id": "pf:z1"})["msg"] and not perfil.facts
        assert "ya no está" in jv.handle_saber156({"accion": "borrar", "id": "pf:z1"})["msg"]
    finally:
        perfil.facts[:] = antes
    ab = []
    monkeypatch.setattr(jv, "open_window", lambda p, t: ab.append(p))
    for f in ("muéstrame el mapa de lo que sabes", "abre el mapa de tu memoria", "muestra lo que sabes en un mapa"):
        ask(f)
    assert ab == ["/lo-que-se"] * 3
    assert jv.app.test_client().get("/lo-que-se").status_code == 200
    assert jv.app.test_client().get("/lo-que-se", environ_base={"REMOTE_ADDR": "192.168.1.5"}).status_code == 403
