"""Pruebas de la 12.117: tarjetas visuales, «… y me avisas», actuar sobre la pantalla y la casa con frases naturales."""
import datetime
import json

import casa
import infodia
import tarjetas as T
import visual
import estilojarvis as EJ


def _wx():
    hours = [f"2026-12-20T{h:02d}:00" for h in range(24)] + [f"2026-12-21T{h:02d}:00" for h in range(24)]
    return {"current": {"temperature_2m": 27.4, "apparent_temperature": 29, "relative_humidity_2m": 66, "wind_speed_10m": 8,
                        "weather_code": 2},
            "daily": {"weather_code": [2, 61, 3], "temperature_2m_max": [30, 28, 29], "temperature_2m_min": [19, 19, 18],
                      "precipitation_probability_max": [40, 80, 20], "uv_index_max": [9, 8, 7]},
            "hourly": {"time": hours, "temperature_2m": [20 + i % 10 for i in range(48)],
                       "precipitation_probability": [i * 2 % 90 for i in range(48)], "weather_code": [2 if i % 5 else 61 for i in range(48)]}}


def _espn(state="post", gl="2", gv="1", date="2026-12-19T23:00Z"):
    return {"leagues": [{"name": "Liga BetPlay"}], "events": [{"date": date, "competitions": [{"competitors": [
        {"homeAway": "home", "score": gl, "team": {"displayName": "América de Cali", "shortDisplayName": "América",
                                                   "logo": "https://a.espncdn.com/i/teamlogos/soccer/500/3780.png"}},
        {"homeAway": "away", "score": gv, "team": {"displayName": "Deportivo Cali", "shortDisplayName": "Cali"}}],
        "status": {"type": {"state": state, "shortDetail": "FT" if state == "post" else "67'"}}}]}]}


# ─────────────── tarjetas (lógica pura)
def test_tarjeta_del_clima():
    c = T.weather_card(_wx(), "Cali", infodia.WMO, 0, datetime.datetime(2026, 12, 20, 15, 20))
    assert c["temp"] == 27.4 and c["icono"] == "parcial" and c["max"] == 30 and len(c["horas"]) == 6
    assert c["horas"][0]["h"] == "4 pm" and c["horas"][-1]["h"] == "9 pm"
    m = T.weather_card(_wx(), "Cali", infodia.WMO, 1, datetime.datetime(2026, 12, 20, 15, 20))
    assert "mañana" in m["titulo"] and m["icono"] == "lluvia" and m["horas"][0]["h"] == "7 am" and m["horas"][1]["h"] == "10 am"
    v = visual.validate(c)
    assert v and v["tipo"] == "clima" and "27.4 °C" in visual.as_text(v)


def test_tarjeta_del_dolar():
    c = T.money_card(3912.45, [("2026-12-1%d" % i, 3900 + i) for i in range(8)], 4510.2)
    assert c["valor"] == 3912.45 and c["cambio"] == round(3912.45 - 3906, 2) and len(c["serie"]) == 8 and c["euro"] == 4510.2
    assert visual.validate(c)["tipo"] == "divisas"
    assert T.parse_trm_hist([{"valor": "3900", "vigenciadesde": "2026-12-02T00:00"}, {"valor": "3890", "vigenciadesde": "2026-12-01T00:00"}]) \
        == [("2026-12-01", 3890.0), ("2026-12-02", 3900.0)]


def test_futbol():
    assert T.sport_query("como quedo el america") == "america de cali"
    assert T.sport_query("cuando juega millonarios") == "millonarios"
    assert T.sport_query("resultado del partido de colombia") == "colombia"
    assert T.sport_query("como va el proyecto") is None and T.sport_query("como quedo la tarea") is None
    now = datetime.datetime(2026, 12, 20, 15, tzinfo=datetime.timezone.utc)
    e = T.find_match(T.parse_events(_espn()), "america de cali", now)
    assert T.match_spoken(e, datetime.date(2026, 12, 20)) == "Ganó América 2 a 1 contra Cali (ayer)."
    live = T.find_match(T.parse_events(_espn("in", "1", "1")), "deportivo cali", now)
    assert T.match_spoken(live).startswith("Van América 1, Cali 1")
    pre = T.find_match(T.parse_events(_espn("pre", "", "", "2026-12-22T01:00Z")), "america de cali", now)
    assert "contra Cali" in T.match_spoken(pre, datetime.date(2026, 12, 20)) and "8 pm" in T.match_spoken(pre, datetime.date(2026, 12, 20))
    card = visual.validate(T.match_card(e))
    assert card["gl"] == "2" and card["logo_l"].startswith("https://a.espncdn.com/") and card["logo_v"] == ""
    assert visual.validate({**T.match_card(e), "logo_l": "https://malo.com/x.png"})["logo_l"] == ""
    assert "dates=20261213-20261227" in T.scoreboard_url("col.1", datetime.date(2026, 12, 20))


def test_rutas():
    assert T.route_query("como llego a buga") == "buga" and T.route_query("a cuanto queda popayan") == "popayan"
    assert T.route_query("ruta al aeropuerto") == "aeropuerto" and T.route_query("como llego a la meta") == "meta"
    assert T.route_query("que hora es") is None
    assert T.parse_osrm({"routes": [{"distance": 72300, "duration": 3900}]}) == (72.3, 65)
    assert T.duration_text(65) == "1 hora y 5 minutos" and T.duration_text(40) == "40 minutos"
    assert 50 < T.haversine_km((3.45, -76.53), (3.9, -76.3)) < 65
    c = visual.validate(T.route_card("Buga", "Cali", 72.3, 65))
    assert c["enlace"].startswith("https://www.google.com/maps/dir/?") and "Buga" in c["enlace"]
    assert visual.validate({**c, "enlace": "https://evil.com"}) is None


def test_estilos_y_razonamiento_al_final():
    assert EJ.deep_question("conviene mas arrendar o comprar piensalo bien") == "conviene mas arrendar o comprar"
    assert EJ.fast_question("que es la fotosintesis en una frase") == "que es la fotosintesis"
    assert EJ.deep_question("piensalo bien: que hago") == "que hago" and EJ.fast_question("abre chrome rapido") == ""


# ─────────────── en Jarvis
def test_clima_con_tarjeta(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "weather_city", "Cali")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "_geo", lambda c: {"lat": 3.45, "lon": -76.53, "name": "Cali", "place": "Cali"})
    monkeypatch.setattr(jv, "_get_text", lambda url, timeout=12: json.dumps(_wx()))
    who, msg = ask("¿cómo está el clima?")
    assert "```visual" in msg and '"tipo": "clima"' in msg and "Cali" in msg
    assert visual.specs(msg)[0]["tipo"] == "clima" and "```" not in visual.strip(msg)


def test_futbol_en_jarvis(jv, ask, monkeypatch):
    import nucleo.asistente117 as A
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setitem(A._tj, "events", None)
    monkeypatch.setattr(jv, "_get_text", lambda url, timeout=12: json.dumps(_espn() if "col.1/" in url else {"events": []}))
    who, msg = ask("¿cómo quedó el América?")
    assert "América 2 a 1" in msg and '"tipo": "partido"' in msg
    who, msg = ask("¿cómo quedó Millonarios?")
    assert "No encontré partidos" in msg


def test_ruta_en_jarvis(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "weather_city", "Cali")
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    geo = {"cali": {"lat": 3.45, "lon": -76.53, "name": "Cali"}, "buga": {"lat": 3.9, "lon": -76.3, "name": "Buga"}}
    monkeypatch.setattr(jv, "_geo", lambda c: geo.get(T.norm(c)))
    monkeypatch.setattr(jv, "_get_text", lambda url, timeout=12: json.dumps({"routes": [{"distance": 72300, "duration": 3900}]}))
    who, msg = ask("¿Cómo llego a Buga?")
    assert "72.3 kilómetros" in msg and "1 hora y 5 minutos" in msg and '"tipo": "ruta"' in msg
    who, msg = ask("ruta al Éxito de Chipichape")
    assert "tóquela" in msg and "Chipichape" in msg and '"tipo": "ruta"' in msg


def test_y_me_avisas(jv, ask, monkeypatch):
    import nucleo.asistente117 as A
    assert A.bg117_split("Investiga la historia del Pacífico y me avisas") == "Investiga la historia del Pacífico"
    assert A.bg117_split("en segundo plano, resume las noticias de hoy") == "resume las noticias de hoy"
    assert A.bg117_split("me avisas") == "" and A.bg117_split("qué hora es") == ""
    ran = []
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": (ran.append(label), fn()))
    seq = jv.orb_feed["alert_seq"]
    who, msg = ask("dime cuánto es 2 más 2 y me avisas")
    assert ran and ran[0].startswith("Aparte:") and "lo hago aparte" in msg and "Ya está lo que me pidió" in msg
    assert jv.orb_feed["alert_seq"] == seq + 1 and jv.notices and jv.notices[-1]["text"].startswith("Listo:")


def test_pantalla_agenda_y_notas(jv, ask, monkeypatch):
    import nucleo.asistente117 as A
    assert A.sc117_kind("agenda la fecha que esta en mi pantalla") == "agenda"
    assert A.sc117_kind("recuerdame lo que esta en la pantalla") == "agenda"
    assert A.sc117_kind("guarda en notas lo que tengo en pantalla") == "nota"
    assert A.sc117_kind("anota lo que hay en mi pantalla") == "nota"
    assert A.sc117_kind("agenda una cita el viernes") is None
    ev = A.sc117_event('{"titulo": "Reunión de padres", "fecha": "2026-12-23", "hora": "7:30", "lugar": "Colegio"}')
    assert ev == {"titulo": "Reunión de padres", "fecha": "2026-12-23", "hora": "07:30", "lugar": "Colegio"}
    assert A.sc117_event('{"titulo": "x", "fecha": "mañana"}')["fecha"] == ""
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())
    monkeypatch.setattr(jv, "_vision_cfg", lambda: ({"kind": "x"}, ""))
    monkeypatch.setattr(jv, "_foreground_title", lambda: "Correo - Outlook")
    monkeypatch.setattr(jv, "_capture_screen", lambda hide_hud=True: ("/nonexistent.png", None))
    added = []
    monkeypatch.setattr(A.notas, "add", lambda txt: added.append(txt) or {"texto": txt})
    monkeypatch.setattr(A.notas, "when_spoken", lambda n: "el miércoles a las 7:30")
    monkeypatch.setattr(jv, "_notes_changed", lambda: None)
    monkeypatch.setattr(jv, "_vision_chunks", lambda cfg, prompt, path: iter(['{"titulo": "Reunión de padres", "fecha": "2026-12-23", "hora": "19:30", "lugar": ""}']))
    who, msg = ask("Jarvis, agenda la fecha que está en mi pantalla")
    assert "Agendado: Reunión de padres" in msg and "23 de diciembre" in added[0] and "19:30" in added[0]
    monkeypatch.setattr(jv, "_vision_chunks", lambda cfg, prompt, path: iter(["Pagar la factura del agua antes del 28."]))
    who, msg = ask("guarda en notas lo que tengo en pantalla")
    assert "Anotado en sus pendientes" in msg and added[-1] == "Pagar la factura del agua antes del 28."
    monkeypatch.setattr(jv, "_foreground_title", lambda: "Bancolombia - Sucursal Virtual")
    who, msg = ask("guarda en notas lo que tengo en pantalla")
    assert "privada" in msg


def _ents():
    return [{"id": "light.sala", "nombre": "Luz de la sala", "dominio": "light", "estado": "off"},
            {"id": "light.cuarto", "nombre": "Luz del cuarto", "dominio": "light", "estado": "on"},
            {"id": "fan.ventilador", "nombre": "Ventilador", "dominio": "fan", "estado": "off"},
            {"id": "media_player.tv", "nombre": "Televisor", "dominio": "media_player", "estado": "on"},
            {"id": "lock.puerta", "nombre": "Puerta", "dominio": "lock", "estado": "unlocked"}]


def test_casa_frases_naturales():
    assert casa.intent("hace mucho calor") == "calor" and casa.intent("ya me voy a dormir") == "dormir"
    assert casa.intent("esta muy oscuro aqui") == "oscuro" and casa.intent("enciende la luz") is None
    p = casa.plan("calor", _ents())
    assert [(e["id"], a) for e, a, _ in p] == [("fan.ventilador", "on")]
    d = casa.plan("dormir", _ents())
    assert {e["id"] for e, a, _ in d} == {"light.cuarto", "media_player.tv", "lock.puerta"}
    assert casa.service(d[-1][0], "off")[1] == "lock"
    txt = casa.plan_spoken("dormir", d)
    assert "Apagué Luz del cuarto y Televisor" in txt and "seguro a Puerta" in txt and "descanse" in txt
    scene = _ents() + [{"id": "scene.buenas_noches", "nombre": "Buenas noches", "dominio": "scene", "estado": "x"}]
    assert casa.plan("dormir", scene)[0][0]["id"] == "scene.buenas_noches"
    assert casa.plan("frio", _ents()) == []                                     # nada encendido que apagar


def test_casa_en_jarvis(jv, ask, monkeypatch):
    monkeypatch.setattr(jv, "_ha_ready", lambda: True)
    monkeypatch.setattr(jv, "ha_entities", lambda max_age=60: _ents())
    calls = []
    monkeypatch.setattr(jv, "_ha_call", lambda m, path, body=None, timeout=6: calls.append((path, body)))
    who, msg = ask("uf, hace mucho calor")
    assert calls == [("/api/services/fan/turn_on", {"entity_id": "fan.ventilador"})] and "Encendí Ventilador" in msg
    monkeypatch.setattr(jv, "ha_entities", lambda max_age=60: [])
    monkeypatch.setattr(jv, "weather_text", lambda *a, **k: "En Cali hay 31 grados.")
    who, msg = ask("hace calor")
    assert "31 grados" in msg                                                   # sin aparatos: sigue al clima


def test_trabajo_largo_destella(jv, monkeypatch):
    import nucleo.tablero as TB
    clock = iter([1000.0, 1000.0, 1030.0, 1030.0, 1030.0, 1030.0])
    monkeypatch.setattr(TB.time, "time", lambda: next(clock, 1030.0))
    monkeypatch.setattr(jv, "job_still", lambda *a: None)
    seq = jv.orb_feed["alert_seq"]
    th = jv.start_job("Prueba larga", lambda: None, "prueba")
    th.join(2)
    assert jv.orb_feed["alert_seq"] == seq + 1
