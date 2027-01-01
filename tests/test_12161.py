"""12.161: chats separados, mapa 3D en el PC, presentación animada, personalidades, errores de Windows y varias cuentas de Google."""
import datetime
import json
import os
import re
import time

import pytest

import animadeck as D
import caracteres as K
import chats as C
import cuentasgoogle as G
import visorwin as V


@pytest.fixture
def chats(jv, tmp_path, monkeypatch):
    antes = list(jv.chat_history), list(jv.chat_buffer)
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(jv, "MEMORY_PATH", str(tmp_path / "memoria.json"))
    monkeypatch.setitem(jv.settings, "history_enabled", True)
    jv.chat_history.clear()
    jv.ch161_inicio()
    yield jv
    if jv.ch161["timer"]:
        jv.ch161["timer"].cancel()
    jv.ch161.update(cur=C.nuevo(), timer=None, listo=False)
    jv.recuerdos.paused = False
    C.idx.clear()
    jv.chat_history[:] = antes[0]
    jv.chat_buffer.clear()
    jv.chat_buffer.extend(antes[1])


def _dice(jv, user, resp):
    jv.ch161_oye({"role": "user", "text": user, "source": "", "time": "10:00", "date": "2027-01-01"})
    jv.ch161_oye({"role": "jarvis", "text": resp, "source": "", "time": "10:00", "date": "2027-01-01"})
    jv.chat_history.extend([{"role": "user", "content": user}, {"role": "assistant", "content": resp}])


# ---------------------------------------------------------------- chats
def test_titulo():
    assert C.titulo_de("Hola Jarvis, ¿cómo hago el informe de la feria?") == "Cómo hago el informe de la feria"
    assert C.titulo_de("x" * 20 + " " + "palabra " * 20).endswith("…") and C.titulo_de("¿?") == "Conversación"


@pytest.mark.parametrize("frase,que", [
    ("nueva conversación", ("nuevo", "")), ("otro chat", ("nuevo", "")), ("abre un chat nuevo sobre el paseo", ("nuevo", "el paseo")), ("mis chats", ("lista", "")), ("ponle nombre a este chat Paseo", ("nombra", "paseo")),
    ("fija este chat", ("fija", "")), ("borra el chat de trámites", ("borra", "tramites")), ("no uses mi memoria en este chat", ("sin", "")), ("vuelve al chat del paseo", ("abre", "paseo")), ("llama a Pedro", None), ("ponle volumen", None),
    ("chatea con mi mamá", None), ("¿de qué se trata la charla de mañana?", None)])
def test_ordenes_de_chats(frase, que):
    assert C.orden_de(frase) == que


def test_cada_chat_con_lo_suyo(chats, ask):
    jv = chats
    _dice(jv, "¿Cómo organizo el paseo a Buga?", "Primero el permiso de los padres.")
    uno = jv.ch161["cur"]["id"]
    assert jv.ch161["cur"]["titulo"] == "Cómo organizo el paseo a Buga"
    assert "quedó guardado" in ask("nueva conversación")[1]
    assert jv.chat_history == [] and not jv.chat_buffer and jv.ch161["cur"]["id"] != uno
    _dice(jv, "Háblame de las fracciones", "Una fracción es una parte.")
    dos = jv.ch161["cur"]["id"]
    ask("abre el chat del paseo")
    assert jv.ch161["cur"]["id"] == uno and "permiso" in jv.chat_history[-1]["content"] and len(jv.chat_buffer) == 2
    assert [x["id"] for x in C.lista("fracción parte")] == [dos] and "fracción" in C.lista("fracción parte")[0]["pista"]
    ask("fija este chat")
    assert C.lista()[0]["id"] == uno and C.lista()[0]["fijado"]
    ask("ponle nombre a este chat Salida Pedagógica")
    assert C.idx[uno]["titulo"] == "Salida Pedagógica"
    C.configure(jv.CONFIG_DIR)                               # al volver a abrir, sigue ahí
    assert set(C.idx) == {uno, dos}


def test_no_cambia_mientras_responde(chats, monkeypatch):
    jv = chats
    _dice(jv, "Hola, ¿qué hay?", "Todo bien.")
    monkeypatch.setattr(jv, "thinking", 1)
    i = jv.ch161["cur"]["id"]
    assert "termine" in jv.ch161_nuevo() and jv.ch161["cur"]["id"] == i


def test_borrar_y_claves_tapadas(chats, ask):
    jv = chats
    _dice(jv, "mi contraseña es Gato12345", "Listo.")
    jv.ch161_guarda()
    i = jv.ch161["cur"]["id"]
    with open(os.path.join(jv.CONFIG_DIR, "chats", i + ".json"), encoding="utf-8") as f:
        assert "Gato12345" not in f.read()
    ask("olvida esta conversación")
    assert i not in C.idx and not os.path.exists(os.path.join(jv.CONFIG_DIR, "chats", i + ".json")) and not jv.chat_history
    assert C.lee("../../config") is None and not C.borra("../x")


def test_privado_no_guarda(chats):
    jv = chats
    _dice(jv, "Esto sí se guarda", "Bueno.")
    jv.handle_private = None
    jv.private_set(True)
    jv.ch161_oye({"role": "user", "text": "secreto total"})
    jv.ch161_guarda()
    assert "secreto" not in json.dumps(C.lee(jv.ch161["cur"]["id"]))
    jv.ch161_nuevo()
    assert not jv.private_on() and not jv.recuerdos.paused


def test_sin_memoria(chats, ask, monkeypatch):
    jv = chats
    monkeypatch.setitem(jv.settings, "address_name", "Profe Zaid")
    assert "Profe Zaid" in jv._user_ctx("hola")
    ask("no uses mi memoria en este chat")
    assert jv._user_ctx("hola") == "" and jv.recuerdos.paused and not jv.profile_voice("mi color favorito es el azul", "mi color favorito es el azul")
    ask("usa mi memoria en este chat")
    assert "Profe Zaid" in jv._user_ctx("hola") and not jv.recuerdos.paused


def test_la_memoria_vieja_pasa_al_primer_chat(chats, tmp_path):
    jv = chats
    import shutil
    shutil.rmtree(tmp_path / "chats", ignore_errors=True)
    jv.chat_history[:] = [{"role": "user", "content": "Planea la semana de ciencias"}, {"role": "assistant", "content": "Claro."}]
    jv.ch161_inicio()
    assert jv.ch161["cur"]["titulo"] == "Planea la semana de ciencias" and len(jv.chat_buffer) == 2 and len(jv.chat_history) == 2
    c = jv.ch161["cur"]
    jv.ch161_guarda()
    c["t"] -= 3 * 86400                                      # de hace tres días: se guarda, pero se empieza uno nuevo
    C._escribe(C._ruta(c["id"]), c)
    jv.ch161_inicio()
    assert jv.ch161["cur"]["id"] != c["id"] and not jv.chat_history and c["id"] in C.idx


def test_caducan_menos_los_fijados(chats):
    for n, fijo in (("uno", False), ("dos", True)):
        c = C.nuevo(n)
        C.anota(c, {"role": "user", "text": n})
        c["fijado"], c["t"] = fijo, time.time() - 400 * 86400
        C.guarda(c)
    assert C.caduca(180) == 1 and [x["titulo"] for x in C.lista()] == ["dos"]


def test_whatsapp_no_es_un_chat(chats, ask):
    r = ask("abre el chat de WhatsApp")
    assert "No encuentro un chat" not in r[1]


# ---------------------------------------------------------------- personalidades
def test_personalidad_va_y_vuelve(jv, ask, monkeypatch):
    for k in K.CAMPOS + ("persona_who", "persona_before"):
        monkeypatch.setitem(jv.settings, k, jv.settings[k])
    monkeypatch.setitem(jv.settings, "theme", "verde")
    monkeypatch.setitem(jv.settings, "wake_words", "jarvis, compadre")
    assert "Atenea" in ask("quiero hablar con Atenea")[1]
    assert jv.settings["theme"] == "violeta" and "atenea" in jv.settings["wake_words"] and "jarvis" in jv.settings["wake_words"] and "Atenea" in jv.cr161_ctx()
    ask("cámbiate a Fermín")
    assert jv.settings["theme"] == "rojo" and "atenea" not in jv.settings["wake_words"] and "insultas" in jv.cr161_ctx()
    ask("vuelve a ser Jarvis")
    assert jv.settings["theme"] == "verde" and jv.settings["wake_words"] == "jarvis, compadre" and jv.cr161_ctx() == "" and not jv.settings["persona_before"]


def test_personalidades_validas(jv):
    for k, q in K.QUIEN.items():
        if k != "jarvis":
            assert q["tema"] in jv.THEMES and q["edge"].endswith("Neural") and K.regla(k) and K.regla(k, True) != K.regla(k) and K.regla(k, True, True) == ""
    assert K.orden("llama a Orión") is None and K.orden("¿quién eres?") == ("quien", "")


# ---------------------------------------------------------------- errores de Windows
def _ev(p, i, t="2027-01-01T08:00:00", n=2, d=(), m=""):
    return {"p": p, "i": i, "n": n, "t": t, "d": list(d), "m": m}


EVS = [_ev("Microsoft-Windows-DistributedCOM", 10016)] * 30 + [_ev("disk", 7), _ev("Microsoft-Windows-Kernel-Power", 41, "2026-12-30T21:00:00", 1)] + \
    [_ev("Application Error", 1000, f"2027-01-01T0{k}:00:00", d=["WINWORD.EXE", "16.0"]) for k in range(1, 5)] + [_ev("Service Control Manager", 7034, d=["Spooler X", "1"]), _ev("Raro", 99, m=r"Fallo en C:\Users\Zaid\algo.txt S-1-5-21-1234567-999")]


def test_junta_y_cuenta():
    g = V.junta(EVS)
    assert [y["k"] for y in g[:2]] == ["disk:7", "app:winword.exe"] and g[1]["veces"] == 4 and g[1]["peso"] == 2
    assert not any("10016" in y["k"] for y in g) and not any("Zaid" in json.dumps(y) for y in g) and "Zaid" not in V.prompt(g[-1])
    t = V.cuenta(g, 168, datetime.datetime(2027, 1, 1, 12))
    assert t.startswith("Hay 3 cosas") and "hoy a las 8:00 a. m." in t and "Spooler X" in t
    assert "no anotó errores" in V.cuenta(V.junta(EVS[:30]))
    assert V.junta({"p": "disk", "i": 7, "t": "x"})[0]["veces"] == 1 and V.junta([None, 3]) == []


def test_solo_avisa_lo_nuevo(jv, tmp_path, monkeypatch):
    dicho, campana = [], []
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(jv, "notify", lambda t, o="": dicho.append(t))
    monkeypatch.setattr(jv, "notice_add", lambda *a: campana.append(a[0]))
    hoy = datetime.datetime.now().replace(microsecond=0)
    evs = [_ev("disk", 7, (hoy - datetime.timedelta(hours=5)).isoformat())]
    monkeypatch.setattr(jv, "_pc_ps", lambda s, t: (0, json.dumps(evs)))
    assert jv.vi161_tick() == [] and not dicho                # la primera vez solo toma nota
    assert jv.vi161_tick() == []
    evs += [_ev("disk", 7, hoy.isoformat()), _ev("Display", 4101, hoy.isoformat())]
    assert len(jv.vi161_tick()) == 2 and "sectores" in dicho[0] and "video" in campana[0]
    assert jv.vi161_tick() == [] and len(dicho) == 1
    monkeypatch.setitem(jv.settings, "win_errors", False)
    assert jv.vi161_tick() == []
    monkeypatch.setattr(jv, "_pc_ps", lambda s, t: (1, "acceso denegado"))
    with pytest.raises(RuntimeError):
        jv.vi161_lee(24, True)


def test_los_botones_del_medico_existen(jv):
    propias = {"copia", "chkdsk", "memoria"}
    for v in V.CONOCIDOS.values():
        for a, _ in v[4]:
            assert a in propias | {"temporales", "cerrar_top"} or re.fullmatch(r"ms-settings:[a-z\-]+", a), a
    r = jv.handle_visor161({"a": "chkdsk"})
    assert r["copia"] == "chkdsk C: /scan" and not jv.handle_visor161({"a": "format c:"})["ok"]


def test_el_medico_los_cuenta():
    import pcsalud
    assert pcsalud.eval_events(V.junta(EVS))["estado"] == "fallo" and pcsalud.eval_events([])["estado"] == "ok" and "sectores" in pcsalud.spoken([pcsalud.eval_events(V.junta(EVS))])


@pytest.mark.parametrize("frase,que", [("¿qué errores tiene mi PC?", "revisa"), ("revisa los errores de Windows", "revisa"), ("¿por qué se reinició el computador?", "revisa"), ("explícame el error 2", "explica"), ("no me avises de errores de Windows", "vigila"),
                                       ("explica el error", None), ("¿qué error cometió Napoleón?", None), ("corrige los errores de este texto", None)])
def test_ordenes_de_errores(frase, que):
    assert (V.orden(frase) or [None])[0] == que


# ---------------------------------------------------------------- presentación animada
FU = "El agua cubre el 71 % de la Tierra. El Amazonas lleva 209 000 m³ por segundo y el Congo 41 000. En 1580 Palissy explicó el ciclo."
LAM = [{"tipo": "portada", "titulo": "El agua", "bajada": "¿De dónde viene?"}, {"tipo": "idea", "texto": "Es siempre la misma <script>alert(1)</script>"},
       {"tipo": "cifras", "titulo": "x", "cifras": [{"valor": "71 %", "que": "del planeta"}, {"valor": "88 %", "que": "inventada"}]},
       {"tipo": "barras", "titulo": "Ríos", "unidad": "m³/s", "datos": [{"nombre": "Amazonas", "valor": 209000}, {"nombre": "Congo", "valor": 41000}, {"nombre": "Falso", "valor": 5555}]},
       {"tipo": "cita", "texto": "El agua es vida y nada más", "autor": "Alguien"}, {"tipo": "virus"}, {"tipo": "pregunta", "pregunta": "¿?", "opciones": ["a", "a"], "correcta": 0}, {"tipo": "cierre", "titulo": "Fin", "puntos": ["uno"]}]


def test_presentacion_valida_contra_la_fuente():
    d, av = D.limpia({"titulo": "El agua", "ambiente": "mar", "laminas": LAM}, FU)
    assert [s["tipo"] for s in d["laminas"]] == ["portada", "idea", "cifras", "barras", "cierre"]
    assert len(d["laminas"][2]["cifras"]) == 1 and len(d["laminas"][3]["datos"]) == 2 and len(av) == 3
    with pytest.raises(ValueError):
        D.limpia({"laminas": LAM[:1]}, FU)
    sin, _ = D.limpia({"laminas": LAM[1:2] * 4}, "")
    assert sin["laminas"][0]["tipo"] == "portada" and sin["ambiente"] == "noche"


def test_presentacion_no_ejecuta_nada(jv):
    with open(os.path.join(jv.APP_DIR, "static", "clase", "presenta.html"), encoding="utf-8") as f:
        t = f.read()
    d, _ = D.limpia({"titulo": "A </title><script>", "laminas": LAM}, FU)
    h = D.html(t, d, ["x"], "Profe")
    assert "__" not in re.sub(r"data:[^\"]+", "", h).replace("__proto__", "") and "alert(1)</script>" not in h and "</title><script>" not in h
    assert "http://" not in h and "https://" not in h and "default-src 'none'" in h


def test_presentacion_de_punta_a_punta(jv, ask, monkeypatch, tmp_path):
    from nucleo import collage140 as C140
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setattr(C140, "cg140_fuente", lambda t: {"titulo": "Agua", "url": "", "texto": FU, "fotos": []})
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps({"titulo": "El agua", "ambiente": "mar", "laminas": LAM}))
    abierto, dicho = [], []
    monkeypatch.setattr(jv, "_open_doc", lambda p: abierto.append(p))
    monkeypatch.setattr(jv, "notify", lambda t, o="": dicho.append(t))
    monkeypatch.setattr(jv, "start_job", lambda a, f, i="": f())
    ask("hazme una presentación animada sobre el ciclo del agua para 7A")
    assert abierto[0].endswith(".html") and os.path.exists(abierto[0]) and "5 láminas" in dicho[0] and "no aparecía en la fuente" in dicho[0]
    assert D.orden("hazme una presentación sobre el agua") is None


# ---------------------------------------------------------------- cuentas de Google
@pytest.fixture
def cuentas(jv, monkeypatch):
    for k in G.CAMPOS + ("google_others", "google_name", "classroom_client_id", "classroom_client_secret", "email_sender_name"):
        monkeypatch.setitem(jv.settings, k, "")
    sc = "https://www.googleapis.com/auth/gmail.send https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/calendar.events"
    jv.settings.update(classroom_client_id="id", classroom_client_secret="se", classroom_refresh="R-colegio", google_scopes=sc, email_address="profe@colegio.edu.co", google_name="Colegio")
    cs, err = G.agrega([], {"classroom_refresh": "R-personal", "google_scopes": sc, "email_address": "zaid@gmail.com", "nombre": "Personal"}, G.principal(jv.settings))
    assert not err
    jv.settings["google_others"] = G.texto(cs)
    jv.cg161.update(clientes={}, de={}, fallas={})
    return jv


def _crudo(de, asunto, mid):
    return f"From: {de}\nSubject: {asunto}\nMessage-ID: <{mid}>\nDate: Fri, 01 Jan 2027 08:00:00 -0500\n\nHola".encode()


def test_correo_de_todas_y_responde_desde_la_que_recibio(cuentas, monkeypatch):
    jv = cuentas
    import gmail
    enviados = []
    monkeypatch.setattr(gmail, "fetch_recent", lambda c, d=3, limit=25: [("1", _crudo("ana@x.co", "Reunión", "a1"))] if c.refresh == "R-colegio" else [("2", _crudo("luis@x.co", "Asado", "b2"))])
    monkeypatch.setattr(gmail, "send", lambda c, de, a, asunto, cuerpo, nombre="", irt="": enviados.append((c.refresh, de, a)))
    ms = jv.mail_fetch_recent(3)
    assert [(m["asunto"], m.get("cuenta")) for m in ms] == [("Reunión", None), ("Asado", "Personal")]
    jv.mail_send("luis@x.co", "Re: Asado", "Voy", in_reply_to="<b2>")
    jv.mail_send("ana@x.co", "Re: Reunión", "Asisto", in_reply_to="<a1>")
    assert enviados == [("R-personal", "zaid@gmail.com", "luis@x.co"), ("R-colegio", "profe@colegio.edu.co", "ana@x.co")]


def test_si_una_cuenta_falla_sigue_la_otra(cuentas, monkeypatch):
    jv = cuentas
    import classroom
    import gmail

    def trae(c, d=3, limit=25):
        if c.refresh == "R-personal":
            raise classroom.ClassroomError("sin permiso")
        return [("1", _crudo("ana@x.co", "Reunión", "a1"))]
    monkeypatch.setattr(gmail, "fetch_recent", trae)
    assert len(jv.mail_fetch_recent(3)) == 1 and jv.handle_cuentas161({})["cuentas"][1]["falla"]


def test_cambiar_de_cuenta_no_mezcla_claves(cuentas, ask):
    jv = cuentas
    jv.settings["email_app_password"] = "abcdabcdabcdabcd"   # la principal (colegio) tiene además contraseña de aplicación
    assert "Personal" in ask("usa la cuenta personal")[1]
    assert jv.settings["classroom_refresh"] == "R-personal" and jv.settings["email_address"] == "zaid@gmail.com" and jv.settings["email_app_password"] == "" and jv.settings["google_name"] == "Personal"
    o = jv.cg161_otras()
    assert len(o) == 1 and o[0]["nombre"] == "Colegio" and o[0]["email_app_password"] == "abcdabcdabcdabcd"
    ask("usa la cuenta del colegio")
    assert jv.settings["email_app_password"] == "abcdabcdabcdabcd" and len(jv.cg161_otras()) == 1
    assert "R-personal" not in json.dumps(jv.handle_cuentas161({})) and "google_others" in jv.SECRET_FIELDS and "R-personal" not in json.dumps(jv.public_settings())


def test_cuentas_repetidas_y_tope():
    cs = []
    for n in range(7):
        cs, err = G.agrega(cs, {"email_address": f"c{n}@x.co", "google_scopes": "s" * 900, "classroom_refresh": "r" * 120})
    assert len(cs) == G.MAX - 1 and "Quita una" in err and len(G.texto(cs)) < 20000
    cs2, err = G.agrega(cs[:2], {"email_address": "C1@x.co", "nombre": "nueva"})
    assert not err and len(cs2) == 2 and G.agrega([], {"email_address": "a@x.co"}, {"email_address": "A@x.co"})[1]
    assert G.lee("basura") == [] and G.lee('{"a":1}') == []


def test_cuentas_no_se_mete_donde_no_es(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "google_others", "")
    monkeypatch.setitem(jv.settings, "classroom_refresh", "")
    monkeypatch.setitem(jv.settings, "email_address", "")
    assert "No sé cuál" not in ask("usa la cuenta de Netflix")[1]


# ---------------------------------------------------------------- mapa 3D
def test_mapa_solo_habla_con_los_servidores_de_mapas(jv, tmp_path, monkeypatch):
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    for u in ("http://photon.komoot.io/api", "https://evil.com/", "https://photon.komoot.io.evil.com/", "https://x@photon.komoot.io/", "https://photon.komoot.io:8443/", "file:///etc/passwd", ""):
        assert not jv.handle_mapa161({"a": "http", "url": u})["ok"], u
    assert not jv.handle_mapa161({"a": "abrirUrl", "url": "https://evil.com"})["ok"]
    assert not jv.handle_mapa161({"a": "guardaMapa", "k": "../config", "txt": "{}"})["ok"]
    assert jv.handle_mapa161({"a": "guardaMapa", "k": "c12_-34", "txt": "{}"})["ok"] and jv.handle_mapa161({"a": "leeMapa", "k": "c12_-34"})["g"]["txt"] == "{}"
    assert jv.handle_mapa161({"a": "leeMapa", "k": "../../config"})["g"] is None


def test_mapa_salida(jv, monkeypatch, tmp_path):
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setitem(jv.settings, "map3d_start", "")
    assert jv.handle_mapa161({"a": "inicio"})["salida"] is None
    assert not jv.handle_mapa161({"a": "salida", "n": "x", "p": [999, 3]})["ok"]
    assert jv.handle_mapa161({"a": "salida", "n": "Casa", "p": [-76.5, 3.4]})["ok"] and jv.handle_mapa161({"a": "inicio"})["salida"] == {"n": "Casa", "p": [-76.5, 3.4]}


@pytest.mark.parametrize("frase,pide", [
    ("abre el mapa 3D", {}), ("simula el viaje a Buga", {"a": "Buga", "desde": "", "simula": True}), ("muéstrame la ruta a Palmira en 3D", {"a": "Palmira", "desde": "", "simula": False}),
    ("simula la ruta desde Cali a Popayán", {"a": "Popayán", "desde": "Cali", "simula": True}), ("¿cómo llego a Buga?", None)])
def test_mapa_ordenes(jv, ask, monkeypatch, frase, pide):
    vio = []
    import nucleo.mapa161 as M
    monkeypatch.setattr(M, "ma161_pide", vio.append)
    ask(frase)
    assert vio == ([] if pide is None else [pide])


def test_paginas_nuevas_abren(jv):
    c = jv.app.test_client()
    assert c.get("/mapa3d").status_code == 200 and c.get("/static/mapa3d/mapa.html").status_code == 200
    h = c.get("/").get_data(as_text=True)
    assert "chats161.js" in h and 'id="chats161"' in h
