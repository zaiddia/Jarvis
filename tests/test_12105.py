"""Pruebas de la 12.105: cine y planes, de una foto a la lista del mercado, y fuentes a la vista."""
import datetime
import json

import pytest

import planes as PL

HOY = datetime.date(2026, 12, 17)       # jueves


@pytest.fixture(autouse=True)
def _sync(jv, monkeypatch):
    """Que los trabajos corran aquí mismo: nada queda andando para la prueba siguiente."""
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())


# ─────────────────────────────────────────────── lógica pura
@pytest.mark.parametrize("frase,kind", [
    ("¿qué hay en cine hoy?", "cine"), ("¿qué películas hay en cartelera?", "cine"), ("cartelera de cine en Cali", "cine"),
    ("¿qué planes hay este fin de semana en Cali?", "planes"), ("¿qué eventos hay mañana?", "planes"),
    ("conciertos en Cali", "planes"), ("¿qué hacer este fin de semana?", "planes"),
    ("¿qué tengo en mi agenda este fin de semana?", None), ("activa el modo cine", None), ("¿qué es un plan de clase?", None),
    ("usa este formato para los planes de clase", None), ("hazme un plan de recuperación de matemáticas", None),
    ("planes para el fin de semana", "planes"),
])
def test_pedidos(jv, frase, kind):
    assert PL.plans_request(jv.normalize(frase)) == kind


def test_ciudad_y_fechas():
    assert PL.city_in("que planes hay en medellin") == "Medellín"
    assert PL.city_in("que planes hay", "Palmira") == "Palmira"
    assert PL.date_range("que hay hoy", HOY)[:2] == (HOY, HOY)
    d, e, w = PL.date_range("planes este fin de semana", HOY)
    assert (d, e, w) == (datetime.date(2026, 12, 18), datetime.date(2026, 12, 20), "este fin de semana")
    d, e, _ = PL.date_range("eventos para manana", HOY)
    assert d == e == datetime.date(2026, 12, 18)
    d, e, _ = PL.date_range("planes este fin de semana", datetime.date(2026, 12, 19))   # ya es sábado
    assert (d, e) == (datetime.date(2026, 12, 19), datetime.date(2026, 12, 20))


def test_lo_que_dice_la_ia_se_valida():
    data = {"items": [
        {"titulo": "Concierto de Niche", "tipo": "concierto", "fecha": "2026-12-19", "hora": "20:00", "lugar": "Coliseo El Pueblo", "fuente": "elpais.com.co"},
        {"titulo": "Feria del año pasado", "fecha": "2025-12-26"},
        {"titulo": "concierto de niche", "fecha": "2026-12-19"},
        {"titulo": "Teatro sin fecha", "hora": "8pm"},
        {"titulo": ""}, "basura"]}
    items = PL.parse_items(data, datetime.date(2026, 12, 18), datetime.date(2026, 12, 20), "planes")
    assert [i["titulo"] for i in items] == ["Concierto de Niche", "Teatro sin fecha"]
    assert items[1]["hora"] == ""
    s = PL.say_items(items, "planes", "Cali", "este fin de semana")
    assert "sábado 19 de diciembre a las 8 de la noche en Coliseo El Pueblo" in s
    assert PL.agenda_text(items[0]) == "Concierto de Niche en Coliseo El Pueblo el 19 de diciembre a las 20:00"
    assert "No encontré" in PL.say_items([], "cine", "Cali", "hoy")


def test_lo_agendado_lo_entiende_la_agenda():
    import notas
    dia = datetime.date.today() + datetime.timedelta(days=10)          # siempre en el futuro (no se vence)
    d, h = notas.parse_when(PL.agenda_text({"titulo": "Concierto", "lugar": "Coliseo", "fecha": dia.isoformat(), "hora": "20:00"}))
    assert d == dia and h == "20:00"


@pytest.mark.parametrize("frase,si", [
    ("mira esta foto de la nevera y agrega lo que falta a la lista del mercado", True),
    ("pasa los ingredientes de esta receta a la lista del mercado", True),
    ("agrega a la lista del mercado lo de esta foto", True),
    ("agrega leche a la lista del mercado", False),
    ("mira esta foto", False),
])
def test_foto_al_mercado_frases(jv, frase, si):
    assert bool(PL.PHOTO_LIST_RX.search(jv.normalize(frase))) == si


def test_foto_limpia():
    tipo, que, items = PL.parse_photo({"tipo": "Receta", "que_es": "sancocho", "items": ["Yuca", "yuca ", "• 2 libras de papa", "", "x" * 90]})
    assert (tipo, que, items) == ("receta", "sancocho", ["yuca", "2 libras de papa"])
    assert PL.parse_photo(None) == ("otro", "", [])


def test_linea_de_fuentes():
    assert PL.sources_line(["El Tiempo", "el tiempo", "", "calculado con un programa"]) == "Fuentes: El Tiempo · calculado con un programa"
    assert PL.sources_line([]) == ""


# ─────────────────────────────────────────────── en Jarvis
def test_planes_por_voz_y_agendar(jv, ask, monkeypatch, tmp_path):
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "_get_public", lambda url, timeout=12: "<html><p>" + "Concierto de Niche el sábado en el Coliseo. " * 3 + "</p></html>")
    monkeypatch.setattr(jv, "_web_results", lambda q: [{"titulo": "Agenda Cali", "url": "u1", "fuente": "elpais.com.co", "resumen": "Niche el sábado"}])
    fin = PL.date_range("fin de semana", datetime.date.today())
    sab = fin[0].isoformat()
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps({"items": [
        {"titulo": "Concierto de Niche", "tipo": "concierto", "fecha": sab, "hora": "20:00", "lugar": "Coliseo"}]}))
    opened = []
    monkeypatch.setattr(jv, "open_window", lambda *a, **k: opened.append(a[0]))
    who, msg = ask("¿qué planes hay este fin de semana en Cali?")
    assert "Busco planes en Cali" in msg
    assert "Concierto de Niche" in jv._rec.said() and opened == ["/planes"]
    c = jv.app.test_client()
    page = c.get("/planes", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert "Concierto de Niche" in page and "Agendar" in page and "_aurora" not in page
    assert c.get("/planes", environ_base={"REMOTE_ADDR": "192.168.1.9"}).status_code == 403
    added = []
    monkeypatch.setattr(jv.notas if hasattr(jv, "notas") else __import__("notas"), "add", lambda s: added.append(s) or {"texto": s})
    monkeypatch.setattr(jv, "_notes_changed", lambda: None)
    r = c.post("/planes/agendar", json={"i": 0}, environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_json()
    assert r["ok"] and added and added[0].startswith("Concierto de Niche en Coliseo el ")
    assert not c.post("/planes/agendar", json={"i": 7}, environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_json()["ok"]


def test_foto_al_mercado(jv, ask, monkeypatch, tmp_path):
    import adjuntos
    import vidadiaria as vd
    img = tmp_path / "nevera.jpg"
    img.write_bytes(b"x")
    monkeypatch.setattr(adjuntos, "items", [{"id": 1, "nombre": "nevera.jpg", "tipo": "imagen", "ruta": str(img), "t": __import__("time").time()}])
    monkeypatch.setattr(jv, "_vision_json", lambda p, path: {"tipo": "despensa", "items": ["leche", "huevos"]})
    got = []
    monkeypatch.setattr(vd, "add_items", lambda lst, items: got.append((lst, items)) or items)
    monkeypatch.setattr(vd, "pending_items", lambda lst: ["leche", "huevos", "pan"])
    who, msg = ask("mira esta foto de la nevera y agrega lo que falta a la lista del mercado")
    said = jv._rec.said()
    assert "falta: leche, huevos" in said and "Agregué 2" in said
    assert got and got[0][1] == ["leche", "huevos"]


def test_foto_al_mercado_sin_foto(jv, ask, monkeypatch):
    import adjuntos
    monkeypatch.setattr(adjuntos, "items", [])
    who, msg = ask("pasa los ingredientes de esta receta a la lista del mercado")
    assert "Súbame primero la foto" in msg


def test_fuentes_en_el_chat(jv, monkeypatch):
    jv.src105_reset()
    jv.src105_add("eltiempo.com", "dian.gov.co")
    jv.src105_add("calculado con un programa")
    assert jv.src105_line() == "\n\nFuentes: eltiempo.com · dian.gov.co · calculado con un programa"
    monkeypatch.setitem(jv.settings, "show_sources", False)
    assert jv.src105_line() == ""
    jv.src105_reset()
    monkeypatch.setitem(jv.settings, "show_sources", True)
    assert jv.src105_line() == ""


def test_fuentes_debajo_de_una_respuesta_real(jv, monkeypatch):
    import importlib
    ia = importlib.import_module("nucleo.ia")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "_web_results", lambda q: [{"titulo": "Presidente", "url": "u", "fuente": "eltiempo.com", "resumen": "x"}])
    monkeypatch.setattr(jv, "_stream_chunks", lambda cfg, msgs: iter(["El presidente es Fulano."]))
    pushed = []
    monkeypatch.setattr(jv, "push_chat", lambda role, text, source="": pushed.append((role, text)))
    ia.answer_question_streaming("¿quién es el presidente de Colombia?")
    assert pushed[-1] == ("jarvis", "El presidente es Fulano.\n\nFuentes: eltiempo.com")
    assert jv.chat_history[-1]["content"] == "El presidente es Fulano."         # en la memoria de la charla, sin la línea


HOME = """<html><head><script>var x=1</script></head><body><nav><a href="/cine/bogota-c1">Bogotá</a>
<a href="https://www.colombia.com/cine/cali-c5">Cali</a><a href="/cine/medellin-c3">Medellín</a></nav></body></html>"""
CALI = """<html><body><h2>Películas en Cartelera</h2><ul><li><a href="/cine/dune-parte-3-p1"><h3>Dune: Parte 3</h3></a></li>
<li><h3>El Ángel Guardián</h3></li></ul><h2>Salas en Cali</h2>
<a href="https://www.colombia.com/cine/cine-colombia-chipichape-cali-s18">Chipichape</a>
<a href="/cine/cinepolis-limonar-vip-cali-s172">Limonar VIP</a><a href="/cine/cine-colombia-chipichape-cali-s18">Horarios</a>
<p>Texto de relleno para que la página tenga contenido suficiente y se vea como una página de verdad con muchas cosas.</p>
<p>Más texto de relleno para que la página tenga contenido suficiente y se vea como una página de verdad.</p></body></html>"""


def test_ciudad_corta():
    assert PL.short_city("Santiago de Cali") == "Cali"
    assert PL.short_city("Santiago de Cali, Valle del Cauca") == "Cali"
    assert PL.short_city("Bogotá D.C.") == "Bogotá"
    assert PL.city_in("que hay en cine hoy", "Santiago de Cali") == "Cali"


def test_lector_de_cartelera():
    links = PL.cine_city_links(HOME)
    assert links["cali"] == "https://www.colombia.com/cine/cali-c5" and links["bogota"].endswith("/cine/bogota-c1")
    assert PL.cine_city_url(links, "Santiago de Cali") == "https://www.colombia.com/cine/cali-c5"
    assert PL.cine_city_url({}, "Cali") == PL.CINE_KNOWN["cali"]
    salas = PL.sala_links(CALI, "Cali")
    assert salas == [("Cine Colombia Chipichape", "https://www.colombia.com/cine/cine-colombia-chipichape-cali-s18"),
                     ("Cinépolis Limonar VIP", "https://www.colombia.com/cine/cinepolis-limonar-vip-cali-s172")]
    txt = PL.html_text(CALI)
    assert "Dune: Parte 3" in txt.splitlines() and "El Ángel Guardián" in txt and "var x" not in txt


def test_cartelera_por_voz(jv, ask, monkeypatch):
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setitem(jv.settings, "weather_city", "Santiago de Cali")
    pages = {PL.CINE_HOME: HOME, "https://www.colombia.com/cine/cali-c5": CALI}
    monkeypatch.setattr(jv, "_get_public", lambda url, timeout=12: pages[url])
    monkeypatch.setattr(jv, "_web_results", lambda q: [])
    seen = []
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: seen.append(msgs[-1]["content"]) or json.dumps({"items": [
        {"titulo": "Dune: Parte 3", "tipo": "película"}, {"titulo": "El Ángel Guardián", "tipo": "película"}]}))
    opened, browsed = [], []
    monkeypatch.setattr(jv, "open_window", lambda *a, **k: opened.append(a[0]))
    monkeypatch.setattr(jv.webbrowser, "open", lambda u: browsed.append(u))
    who, msg = ask("¿qué hay en cine hoy?")
    said = jv._rec.said()
    assert "En cartelera en Cali: Dune: Parte 3 y El Ángel Guardián" in said and "2 salas" in said
    assert "Dune: Parte 3" in seen[0] and "de Cali" in seen[0]
    c = jv.app.test_client()
    page = c.get("/planes", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert "Horarios por sala" in page and "Cinépolis Limonar VIP" in page
    url = "https://www.colombia.com/cine/cine-colombia-chipichape-cali-s18"
    assert c.post("/planes/abrir", json={"url": url}, environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_json()["ok"]
    assert not c.post("/planes/abrir", json={"url": "https://malo.com"}, environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_json()["ok"]
    assert browsed == [url]


def test_cartelera_sin_titulos_abre_las_salas(jv, ask, monkeypatch):
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    pages = {PL.CINE_HOME: HOME, "https://www.colombia.com/cine/cali-c5": CALI}
    monkeypatch.setattr(jv, "_get_public", lambda url, timeout=12: pages[url])
    monkeypatch.setattr(jv, "_web_results", lambda q: [])
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps({"items": []}))
    monkeypatch.setattr(jv, "open_window", lambda *a, **k: None)
    ask("¿qué películas hay en cartelera en Cali?")
    assert "le abrí las 2 salas de Cali con sus horarios" in jv._rec.said()
