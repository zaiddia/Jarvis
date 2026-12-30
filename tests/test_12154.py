# -*- coding: utf-8 -*-
"""12.154: enseñar, repaso, autocompletar, lo que viste, bandeja, automatizaciones y encontrar el celular."""
import datetime
import json
import os
import sqlite3
import time

import pytest

import flujos as FL
import repaso as RP
import sugerir as SU
import unabandeja as UB
import vistos as VI
from test_12128 import espera

HOY = datetime.date(2026, 12, 28)                       # lunes


@pytest.fixture(autouse=True)
def limpio(jv, monkeypatch, tmp_path):
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "conf"))
    os.makedirs(jv.CONFIG_DIR)
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path / "doc"))
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.rp154, "ens", {})
    monkeypatch.setitem(jv.rp154, "vistas", [])
    monkeypatch.setitem(jv.rp154, "previa", None)
    monkeypatch.setitem(jv.ba154, "vistos", {})
    monkeypatch.setitem(jv.r55_memo, "data", {})
    monkeypatch.setattr(jv, "open_window", lambda p, t: jv._rec.other.append("ventana:" + p))
    jv.vi154.update(on=False, hoy=[], dia=None, ult=None, sucio=False, hits=[], t=0.0)
    FL.configure(str(tmp_path / "conf" / "fl.json"))
    import aprobaciones
    antes = list(aprobaciones.items)
    yield
    time.sleep(0.05)
    aprobaciones.items[:] = antes                       # en Windows, «instala VLC» deja una aprobación de verdad: que no pase a otra prueba
    FL.configure(str(tmp_path / "nada.json"))


# ------------------------------------------------------------------ enseñar
@pytest.mark.parametrize("dicho,frase,orden", [
    ("cuando te diga \"me voy\", apaga la música y bloquea el equipo", "me voy", "apaga la música y bloquea el equipo"),
    ("Jarvis, cuando yo diga hora de cine baja el brillo", "hora de cine", "baja el brillo"),
    ("aprende que «el informe» significa abre el documento notas", "el informe", "abre el documento notas")])
def test_ensena(dicho, frase, orden):
    assert RP.ensena(dicho) == (frase, orden)


def test_ensena_no_confunde():
    for s in ("cuando conecte el cargador, modo general", "cuando dicte mi correo escribe x@y.co", "cuando llegue un correo de Ana, avísame", "¿cuándo es el próximo festivo?"):
        assert RP.ensena(s) is None, s
    assert RP.ensena("cuando te diga sí, apaga el equipo")[0] == ""            # las de contestar no se cambian
    assert RP.pasos("agrega pan y leche a la lista") == ["agrega pan y leche a la lista"]
    assert RP.corrige("eso no era lo que te pedí: quería poner música de los 80") == "pon música de los 80"
    assert RP.corrige("no era eso") is None


def test_ensenar_y_usar(jv, ask):
    ask("cuando te diga \"a trabajar\", abre Word y sube el volumen")
    assert "a trabajar" in jv.en154()
    ask("a trabajar")
    assert [s[0] for s in jv._rec.skills] == ["abrir_app", "volumen"]
    ask("olvida lo que te enseñé de «a trabajar»")
    assert not jv.en154()


def test_corregir_lo_anterior(jv, ask):
    ask("sube el volumen")
    ask("no era eso, quería que abrieras Word")
    assert jv._rec.skills[-1][0] == "abrir_app"
    ask("sube el volumen")
    assert jv._rec.skills[0][0] == "abrir_app"                                  # ahora esa frase hace lo que le enseñé


def test_no_aprende_de_otros(jv, ask, monkeypatch):
    monkeypatch.setattr(jv._tl, "via", "mcp", raising=False)
    ask("cuando te diga hola equipo, abre Word")
    assert not jv.en154()


def test_lo_peligroso_ensenado_pide_permiso(jv, ask):
    ask("cuando te diga chao equipo, apaga el computador")
    ask("chao equipo")
    assert not jv._rec.skills and any(o.startswith("confirmar:") for o in jv._rec.other)
    jv.pending.update(skill=None)


def test_pendientes():
    f = [{"t": "ponme lo de siempre", "f": "2026-12-27"}, {"t": "vieja", "f": "2026-10-01"}]
    p = RP.pendientes(f, [{"frase": "Ponme lo de siempre", "t": "2026-12-28T10:00:00"}, {"frase": "ya", "t": "2026-12-28"}], {"ya"}, set(), hoy=HOY)
    assert [(x["frase"], x["veces"]) for x in p] == [("ponme lo de siempre", 2)]


def test_cuando_toca():
    d = datetime.datetime
    assert RP.toca(d(2026, 12, 28, 3), "2026-12-27", 900, 9e3) and not RP.toca(d(2026, 12, 28, 3), "2026-12-27", 10, 9e3)
    assert RP.toca(d(2026, 12, 28, 7), "", 0, 400) and not RP.toca(d(2026, 12, 28, 7), "", 0, 60) and not RP.toca(d(2026, 12, 28, 7), "2026-12-28", 0, 400)


def test_repaso_completo(jv, monkeypatch):
    monkeypatch.setattr(jv, "system_check", lambda: [{"grupo": "IA", "estado": "fallo", "texto": "La IA no responde", "arreglo": "ajustes:ia"}, {"grupo": "x", "estado": "info", "texto": "y", "arreglo": ""}])
    monkeypatch.setattr(jv, "c73_keys", lambda: {"gemini", "groq"} & set(jv.PROVIDERS))
    monkeypatch.setattr(jv, "ai_test", lambda o=None: {"test_ok": False, "test_msg": "clave inválida"})
    hechas = []
    monkeypatch.setattr(jv, "make_backup", lambda kind="manual", **k: hechas.append(kind))
    monkeypatch.setitem(jv.settings, "mic_enabled", False)
    r = jv.re154_corre()
    t = {x["texto"] for x in r["items"]}
    assert "La IA no responde" in t and any("clave inválida" in x for x in t) and "y" not in t
    assert hechas == ["auto"] and any(x.get("arreglado") for x in r["items"]) and jv.re154_ultimo()["f"] == r["f"]
    assert "Arreglé esto: hice una copia" in RP.cuenta(r)


def test_pagina_repaso(jv, monkeypatch):
    jv.c71_save({"semanas": {}, "fallos": [{"t": "ponme lo de siempre", "f": str(datetime.date.today())}], "pruebas": []})
    r = jv.handle_repaso154({})
    assert r["estado"]["pendientes"][0]["frase"] == "ponme lo de siempre"
    r = jv.handle_repaso154({"accion": "ensenar", "frase": "ponme lo de siempre", "orden": "pon música suave"})
    assert r["msg"].startswith("Aprendido") and not r["estado"]["pendientes"] and jv.en154()["ponme lo de siempre"]["orden"] == "pon música suave"
    assert "contestarme" in jv.handle_repaso154({"accion": "ensenar", "frase": "no", "orden": "abre Word"})["msg"]


# ------------------------------------------------------------------ autocompletar
def test_sugerir_logica():
    fr = ["Quedo atento a sus comentarios sobre el informe."]
    assert SU.propia("Señora Ana, quedo atento a sus ", fr) == "comentarios sobre el informe."
    assert not SU.conviene("hola", "") and not SU.conviene("mira https://a.com/x", "") and not SU.conviene("Esto ya terminó.", "") and not SU.conviene("en medio de la", " frase")
    assert SU.limpia({"sigue": "saludo muy cordial"}, "Envio un saludo") == " muy cordial"
    assert SU.limpia({"sigue": "rdial saludo", "pegado": True}, "un co") == "rdial saludo" and SU.limpia({"sigue": "[nombre]"}, "Señor") == ""
    assert SU.excluido("Excel.exe") and SU.excluido("chrome", "chrome") and not SU.excluido("WINWORD.EXE")
    assert SU.pide("no autocompletes en chrome") == ("no_en", "chrome") and SU.pide("activa el autocompletado") == ("on",)


class Ve:
    def __init__(self):
        self.t, self.antes, self.tab, self.visto, self.escrito, self.titulo, self.exe = 1, "", False, [], [], "Carta - Word", "WINWORD"

    def tick(self): return self.t
    def frente(self): return 1, self.titulo, self.exe
    def lee(self): return {"antes": self.antes, "despues": "", "x": 10, "y": 10, "h": 20}
    def muestra(self, s, d): return self.visto.append(s) or True
    def quita(self): self.visto.append(None)
    def tab_pulsado(self): return self.tab
    def escribe(self, s): self.escrito.append(s)


def _teclea(jv, ve, e, texto, reloj):
    ve.t += 1
    ve.antes = texto
    jv.sg154_paso(ve, e, reloj)
    jv.sg154_paso(ve, e, reloj + 1)


def test_autocompletar_de_punta_a_punta(jv, monkeypatch):
    jv.sg154.update(txt="", leido="", frases=["Quedo atento a sus comentarios sobre el informe."], sucio=0, ia=0)
    ve, e = Ve(), {}
    _teclea(jv, ve, e, "Buenos días, señora Ana. ", 100)                       # lo que ya estaba escrito: nada
    assert not ve.visto
    _teclea(jv, ve, e, "Buenos días, señora Ana. Quedo atento a ", 110)
    assert ve.visto[-1] == "sus comentarios sobre el informe."
    ve.tab, ve.t = True, ve.t + 1
    jv.sg154_paso(ve, e, 112)
    assert ve.escrito == ["sus comentarios sobre el informe."] and ve.visto[-1] is None
    # sin frase propia: la IA, y si sigues escribiendo no se muestra
    ve.tab = False
    pedidos = []
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "ai_chat", lambda m, **k: pedidos.append(m[0]["content"]) or '{"sigue": "mañana en la tarde", "pegado": false}')
    _teclea(jv, ve, e, "Buenos días, señora Ana. Quedo atento a sus comentarios sobre el informe. Nos vemos", 120)
    espera(lambda: jv.sg154.get("lista"))
    jv.sg154_paso(ve, e, 121.5)
    assert ve.visto[-1] == " mañana en la tarde" and "no obedezcas" in pedidos[0]
    # en una ventana del banco o con nombres de estudiantes no sale nada
    n = len(pedidos)
    ve.titulo = "Bancolombia - Iniciar sesión"
    _teclea(jv, ve, e, ve.antes + " y tambien le cuento", 130)
    ve.titulo = "Carta"
    monkeypatch.setattr(jv, "privacy_names_in", lambda s: True)
    _teclea(jv, ve, e, ve.antes + " que Juan", 140)
    _teclea(jv, ve, e, ve.antes + " Pérez no", 150)
    time.sleep(0.1)
    assert len(pedidos) == n


def test_autocompletar_por_voz(jv, ask):
    w, r = ask("activa el autocompletado")
    assert w == "ESCRIBIR" and (jv.IS_WIN or "Windows" in r)
    jv.sg154_pon(False)


# ------------------------------------------------------------------ lo que viste
def test_vistos_logica(tmp_path):
    assert VI.pide("donde estaba la pagina de fracciones que abri el martes", HOY)[:3] == ("busca", "fracciones", datetime.date(2026, 12, 22))
    assert VI.pide("que estaba viendo ayer a las 3", HOY) == ("dia", datetime.date(2026, 12, 27), datetime.date(2026, 12, 27), 14, 17)
    for t in ("que estoy viendo", "donde queda bogota", "busca un video de volcanes", "que hice ayer"):
        assert VI.pide(t, HOY) is None, t
    assert VI.limpia_url("https://u:p@a.com/x?session=9&q=hola#z") == "https://a.com/x?q=hola"
    assert not VI.se_guarda("WhatsApp", "Ana") and not VI.se_guarda("chrome", "Gmail - Recibidos") and not VI.se_guarda("chrome", "Tienda", "https://x.com", None, "tienda") and VI.se_guarda("chrome", "Fracciones")


class VeV:
    def __init__(self): self.w, self.url, self.txt, self.oc = (1, "Fracciones equivalentes - Google Chrome", "chrome"), "https://es.khanacademy.org/fracciones", "Suma de fracciones con distinto denominador", 0
    def frente(self): return self.w
    def ocioso(self): return self.oc
    def lee(self, h, exe): return self.url, self.txt


def test_vistos_de_punta_a_punta(jv, ask, monkeypatch):
    ve, ayer = VeV(), datetime.datetime.now().replace(hour=15, minute=4) - datetime.timedelta(days=1)
    assert not jv.vi154_mira(ve, ayer) and jv.vi154_mira(ve, ayer) and not jv.vi154_mira(ve, ayer + datetime.timedelta(minutes=9))
    ve.w = (1, "Nequi - Transferencia", "chrome")
    assert not jv.vi154_mira(ve, ayer) and not jv.vi154_mira(ve, ayer)
    abiertas = []
    import nucleo.vistos154 as M
    monkeypatch.setattr(M.webbrowser, "open", abiertas.append)
    w, r = ask("¿dónde estaba la página de fracciones que abrí ayer?")
    assert w == "MEMORIA" and "Fracciones equivalentes" in r and "ayer a las 3:04 p. m." in r
    ask("ábrela")
    assert abiertas == ["https://es.khanacademy.org/fracciones"]
    assert "Fracciones" in ask("¿qué estaba viendo ayer a las 3?")[1]
    ask("borra lo que viste ayer")
    assert "No encontré" in ask("¿dónde vi lo de fracciones?")[1] or "apagada" in jv._rec.said()


def test_vistos_apagada_lo_dice(ask):
    assert "apagada" in ask("¿dónde vi la receta de arepas?")[1]


# ------------------------------------------------------------------ la bandeja
def _base(ruta, filas):
    con = sqlite3.connect(ruta)
    con.execute("CREATE TABLE NotificationHandler (RecordId INTEGER, PrimaryId TEXT)")
    con.execute("CREATE TABLE Notification (HandlerId INTEGER, Type TEXT, Payload BLOB, ArrivalTime INTEGER)")
    for i, (app, textos, t) in enumerate(filas):
        con.execute("INSERT INTO NotificationHandler VALUES (?, ?)", (i, app))
        x = "<toast><visual><binding template='ToastGeneric'>" + "".join(f"<text>{y}</text>" for y in textos) + "</binding></visual></toast>"
        con.execute("INSERT INTO Notification VALUES (?, 'toast', ?, ?)", (i, x.encode(), int((t.timestamp() + 11644473600) * 1e7)))
    con.commit()
    con.close()


def test_notificaciones(tmp_path):
    ya = datetime.datetime.now()
    p = str(tmp_path / "wpn.db")
    _base(p, [("5319275A.WhatsAppDesktop!App", ["Rectora", "¿Puede venir hoy mismo a rectoría?"], ya), ("5319275A.WhatsAppDesktop!App", ["Rectora", "Es urgente"], ya - datetime.timedelta(minutes=2)),
              ("5319275A.WhatsAppDesktop!App", ["Banco", "Tu código es 482913"], ya), ("Spotify", ["Canción", "x"], ya), ("5319275A.WhatsAppDesktop!App", ["Vieja", "hola"], ya - datetime.timedelta(days=9))])
    g = UB.agrupa(UB.notificaciones(p, ya - datetime.timedelta(days=2)))
    assert [(x["quien"], x["n"]) for x in g] == [("Rectora", 2)]
    assert UB.urgencia(" ".join(g[0]["textos"])) == 1 and UB.urgencia("Feliz día") == 3
    assert UB.notificaciones(str(tmp_path / "no.db"), ya) == []


@pytest.fixture
def correos(jv, monkeypatch):
    m = [{"uid": "1", "de": "rectoria@col.edu.co", "de_nombre": "Rectoría", "asunto": "Informe para hoy", "fecha": "2026-12-28T08:00", "texto": "¿Podría enviarme el informe hoy mismo?", "msgid": "<a>", "masivo": False},
         {"uid": "2", "de": "promo@x.com", "de_nombre": "Promo", "asunto": "Oferta", "fecha": "2026-12-28T09:00", "texto": "compra", "msgid": "<b>", "masivo": True}]
    monkeypatch.setitem(jv.settings, "email_read", True)
    monkeypatch.setattr(jv, "mail_method", lambda: "password")
    monkeypatch.setattr(jv, "_mail_fetch", lambda force=False: m)
    monkeypatch.setitem(jv.mail_cache, "msgs", m)
    import compromisos
    monkeypatch.setattr(compromisos, "data", {"items": [], "respondidos": [], "descartados": []})
    monkeypatch.setattr(compromisos, "save", lambda: None)
    return m


def test_bandeja(jv, correos, monkeypatch):
    L = [x for x in jv.ba154_items() if x["f"] == "correo"]
    assert [(x["quien"], x["u"]) for x in L] == [("Rectoría", 1)]
    k = L[0]["k"]
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **q: '{"cuerpo": "Con gusto. Va el [informe]."}')
    r = jv.handle_bandeja154({"accion": "borrador", "k": k})
    assert r["cuerpo"].startswith("Con gusto")
    env = []
    monkeypatch.setattr(jv, "mail_send", lambda *a, **q: env.append(a))
    assert not jv.handle_bandeja154({"accion": "enviar", "k": k, "cuerpo": r["cuerpo"]})["ok"] and not env      # faltan los corchetes
    r = jv.handle_bandeja154({"accion": "enviar", "k": k, "cuerpo": "Con gusto, se lo envío a las 3."})
    assert r["ok"] and env[0][:2] == ("rectoria@col.edu.co", "Re: Informe para hoy") and not any(x["k"] == k for x in r["items"])


def test_bandeja_mas_tarde_y_voz(jv, ask, correos):
    k = next(x["k"] for x in jv.ba154_items() if x["f"] == "correo")
    jv.handle_bandeja154({"accion": "luego", "k": k})
    assert not any(x["k"] == k for x in jv.ba154_items()) and any(x["k"] == k for x in jv.ba154_items(datetime.datetime.now() + datetime.timedelta(hours=4)))
    w, r = ask("abre mi bandeja")
    assert w in ("ventana:/bandeja", "BANDEJA") and "bandeja" in r.lower()


# ------------------------------------------------------------------ automatizaciones
@pytest.mark.parametrize("dicho,si,haz", [
    ("Cuando llegue un correo de la coordinadora, guárdalo, resúmelo y avísame al celular", "correo", ["guardar", "resumir", "avisar"]),
    ("cuando se descargue un PDF, muévelo a la carpeta Talleres", "archivo", ["guardar"]),
    ("15 minutos antes de cada clase, abre la lista de asistencia", "clase", ["orden"]),
    ("crea una automatización: todos los días a las 6 pm abre el resumen y avísame", "hora", ["orden", "avisar"]),
    ("cuando llegue un correo de Ana prepárame una respuesta diciendo que ya lo vi", "correo", ["borrador"])])
def test_entiende(dicho, si, haz):
    x, p = FL.entiende(dicho)
    assert x["si"]["tipo"] == si and [a["tipo"] for a in x["haz"]] == haz and FL.me_toca(x, p)


def test_lo_sencillo_sigue_por_donde_iba():
    for s in ("cuando conecte el cargador, modo general", "cuando me llegue un correo de la coordinadora, avísame al celular", "cuando abra Excel, silencia las notificaciones", "cuando estudie, hago café"):
        assert not FL.me_toca(*FL.entiende(s)), s


def test_valida_lo_que_llega():
    assert FL.valida({"si": {"tipo": "borrar_todo"}, "haz": [{"tipo": "avisar"}]}) is None and FL.valida({"si": {"tipo": "hora", "cuando": "nunca"}, "haz": [{"tipo": "avisar"}]}) is None
    x = FL.valida({"si": {"tipo": "correo", "de": "Ana"}, "haz": [{"tipo": "shell", "texto": "x"}, {"tipo": "avisar", "donde": "marte"}], "solo": {"dias": [1, 9, "2"], "desde": "7", "hasta": "18:00"}})
    assert [a["tipo"] for a in x["haz"]] == ["avisar"] and x["haz"][0]["donde"] == "pc" and x["solo"] == {"dias": [1, 2], "desde": "", "hasta": "18:00"}


def test_por_voz_queda_apagada_hasta_el_si(jv, ask):
    w, r = ask("cuando se descargue un PDF, muévelo a la carpeta Talleres")
    x = FL.data["flujos"][0]
    assert not x["on"] and "¿La activo?" in r and any("/automatizaciones?f=" in o for o in jv._rec.other)
    ask("sí")
    espera(lambda: x["on"])


def test_correo_guarda_resume_y_avisa(jv, monkeypatch, tmp_path, correos):
    x = FL.pon(dict(FL.entiende("cuando llegue un correo de rectoría, guárdalo en la carpeta Rectoría, resúmelo y avísame")[0], on=True))
    avis = []
    monkeypatch.setattr(jv, "notify", lambda t, o="": avis.append(t))
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: "Pide el informe hoy.")
    monkeypatch.setattr(jv, "mail_fetch_recent", lambda days=1: correos)
    jv.fl154["correo_t"] = 0
    assert jv.fl154_tick() == []                                               # lo que ya estaba no cuenta
    nuevo = dict(correos[0], msgid="<c>", asunto="Otro: ../../x")
    monkeypatch.setattr(jv, "mail_fetch_recent", lambda days=1: [nuevo] + correos)
    jv.fl154["correo_t"] = 0
    sale = jv.fl154_tick()
    assert len(sale) == 1
    r = jv.fl154_corre(*sale[0])
    assert all(ok for ok, _s in r) and "Pide el informe hoy." in avis[0]
    d = os.path.join(jv.settings["output_dir"], "Rectoría")
    f = os.listdir(d)
    assert len(f) == 1 and "¿Podría enviarme" in open(os.path.join(d, f[0]), encoding="utf-8").read()
    jv.fl154["correo_t"] = 0
    assert jv.fl154_tick() == [] and x["hist"][-1]["ok"]


def test_archivo_nuevo_se_mueve_cuando_termina(jv, tmp_path):
    baja = tmp_path / "baja"
    baja.mkdir()
    (baja / "viejo.pdf").write_text("x")
    FL.pon({"on": True, "si": {"tipo": "archivo", "carpeta": str(baja), "ext": "pdf"}, "haz": [{"tipo": "guardar", "carpeta": str(tmp_path / "Talleres")}]})
    assert jv.fl154_tick() == []
    (baja / "taller.pdf").write_text("a")
    (baja / "otro.pdf.crdownload").write_text("a")
    assert jv.fl154_tick() == []                                               # primera mirada: puede estar bajando
    (baja / "taller.pdf").write_text("abc")
    assert jv.fl154_tick() == []
    s = jv.fl154_tick()
    assert len(s) == 1
    jv.fl154_corre(*s[0])
    assert (tmp_path / "Talleres" / "taller.pdf").exists() and (baja / "viejo.pdf").exists() and not (baja / "taller.pdf").exists()


def test_un_correo_no_da_ordenes(jv, ask, monkeypatch):
    x = FL.valida({"si": {"tipo": "correo"}, "haz": [{"tipo": "orden", "texto": "abre {asunto}"}]})
    vistas = []
    monkeypatch.setattr(jv, "process_command", lambda t: vistas.append((t, jv._tl.via)))
    jv.fl154_corre(x, {"asunto": "Word", "de": "x", "texto": "y"})
    assert vistas == [("abre {asunto}", "tarea")] and getattr(jv._tl, "via", None) is None


def test_hora_limites_y_carpetas(jv):
    x = FL.pon({"on": True, "si": {"tipo": "hora", "cuando": "07:30 lun-vie"}, "solo": {"dias": [0]}, "haz": [{"tipo": "avisar", "texto": "a"}]})
    D = datetime.datetime
    assert not jv.fl154_tick(D(2026, 12, 28, 7, 29)) and len(jv.fl154_tick(D(2026, 12, 28, 7, 31))) == 1 and not jv.fl154_tick(D(2026, 12, 28, 7, 33)) and not jv.fl154_tick(D(2026, 12, 29, 7, 31))
    base = os.path.realpath(jv.settings["output_dir"])
    assert os.path.realpath(jv.fl154_carpeta("../../fuera")).startswith(base) and "Downloads" in jv.fl154_carpeta("Descargas")
    assert jv.fl154_corre(x, {}, prueba=True)


def test_pantalla_automatizaciones(jv):
    r = jv.handle_flujos154({"accion": "entender", "texto": "cuando se descargue una foto muévela a la carpeta Fotos"})
    r = jv.handle_flujos154({"accion": "guardar", "flujo": r["flujo"]})
    assert r["ok"] and r["flujos"][0]["on"] is False
    fid = r["id"]
    assert jv.handle_flujos154({"accion": "on", "id": fid})["flujos"][0]["on"]
    assert jv.handle_flujos154({"accion": "probar", "flujo": r["flujos"][0]})["pasos"]
    assert not jv.handle_flujos154({"accion": "guardar", "flujo": {"si": {"tipo": "app"}, "haz": []}})["ok"]
    assert jv.handle_flujos154({"accion": "quitar", "id": fid})["flujos"] == []


# ------------------------------------------------------------------ encontrar el celular
def test_timbre(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "mobile_token", "a" * 24)
    red = []

    def falsa(url, cuerpo=None, espera=12):
        red.append((url, cuerpo))
        if cuerpo is None:
            d = jv.sobre_abrir(json.loads(red[0][1]))
            return json.dumps({"event": "message", "message": json.dumps(jv.sobre_cerrar({"id": d["id"]}))}) + "\nbasura\n"
        return ""
    monkeypatch.setattr(jv, "ti154_red", falsa)
    assert "sonando" in jv.ti154_suena(0.5)
    assert "aaaa" not in red[0][0] and b"suena" not in red[0][1] and jv.sobre_abrir(json.loads(red[0][1]))["haz"] == "suena"
    ask("ya lo encontré")
    espera(lambda: any(c and jv.sobre_abrir(json.loads(c)).get("haz") == "para" for _u, c in list(red)))
    monkeypatch.setattr(jv, "ti154_red", lambda *a, **k: "")
    assert "no contestó" in jv.ti154_suena(0.2)


@pytest.mark.parametrize("frase,quien", [("¿dónde está mi celular?", "CELULAR"), ("haz sonar mi celular", "CELULAR"), ("¿qué no me entendiste?", "APRENDE"), ("¿cómo amaneciste?", "REPASO"),
                                         ("activa la memoria de pantalla", "MEMORIA"), ("abre mis automatizaciones", "AUTOMATIZACIÓN"), ("¿quién me ha escrito hoy?", "BANDEJA")])
def test_frases(jv, ask, monkeypatch, frase, quien):
    monkeypatch.setitem(jv.settings, "mobile_token", "")
    monkeypatch.setattr(jv, "mail_method", lambda: "")
    ask(frase)
    assert quien in [o for _t, o in jv._rec.replies], jv._rec.replies


def test_paginas(jv):
    c = jv.app.test_client()
    for p in ("repaso", "bandeja", "vistos", "automatizaciones"):
        r = c.get("/" + p)
        assert r.status_code == 200 and b"vidrio.js" in r.data, p
        assert c.get("/" + p, environ_base={"REMOTE_ADDR": "192.168.1.9"}).status_code == 403


# ------------------------------------------------------------------ lo de todos los días, sin IA
def test_lo_cotidiano_va_directo(jv, ask, monkeypatch):
    """Las frases del banco que antes necesitaban la IA: ahora llegan a la misma parte de Jarvis que su orden directa."""
    import cotidiano
    import frasesnl
    monkeypatch.setattr(jv, "start_job", lambda *a, **k: None)
    n, mal = 0, []
    for natural, orden, _alt in frasesnl.rows():
        o = cotidiano.traduce(natural)
        if not o:
            continue
        n += 1
        a, b = ask(natural)[0], ask(orden)[0]
        if a != b and not jv.nl_risky(o, jv.normalize(natural)):
            mal.append((natural, o, a, b))
        for k in ("pending", "followup"):
            getattr(jv, k).update(skill=None)
    assert n >= 40 and not mal, mal


@pytest.mark.parametrize("dicho,orden", [
    ("escríbele a la coordinadora que mañana llego tarde", "escríbele un correo a la coordinadora diciendo que mañana llego tarde"), ("Me duele la espalda", "pausa activa"),
    ("me comí una empanada de 4 mil", "gasté 4 mil en empanada"), ("el computador está muy lento", "qué está poniendo lento el PC"), ("¿Qué es mejor, el iPhone 16 o el Galaxy S25?", "compara iPhone 16 con Galaxy S25"),
    ("se acabó el arroz", "agrega arroz a la lista del mercado"), ("somos 5 y la cuenta fue de 200 mil con propina", "divide una cuenta de 200 mil entre 5 con propina")])
def test_cotidiano(dicho, orden):
    import cotidiano
    assert cotidiano.traduce(dicho) == orden


def test_cotidiano_no_se_mete():
    import cotidiano
    for s in ("se acabó el tiempo", "¿qué es la fotosíntesis?", "quiero escuchar las noticias", "cuéntame un cuento", "tengo un estudiante que no entrega", "me comí 3 empanadas", "explica qué es mejor evaluar",
              "¿por qué el cielo es azul?", "quiero hacer un taller de fracciones", "está lloviendo mucho en Cali y no sé qué hacer con la salida"):
        assert not cotidiano.traduce(s), (s, cotidiano.traduce(s))


@pytest.mark.parametrize("cuenta,sale", [
    ("cuánto es el 19 por ciento de 250 mil", "47.500"), ("cuánto es el 10% de 3 millones", "300.000"), ("cuánto es 2 millones entre 4", "500.000"), ("cuánto es la mitad de 45 mil", "22.500"),
    ("cuánto es 3 millones 200 mil menos 50 mil", "3.150.000"), ("cuánto es 1.500 más 200", "1.700"), ("cuánto es 2 mil 500 más 1", "2.501"), ("cuánto es 0.250 por 4", " 1."), ("cuánto es 3.5 por 2", " 7."),
    ("resuelve 2x + 3 = 7", "igual a 2"), ("calcula el 15% de 80000", "12000")])
def test_cuentas_con_miles_y_millones(cuenta, sale):
    import mates
    assert sale in mates.resolver(cuenta) + "."


@pytest.mark.parametrize("frase,quien", [
    ("quita el modo oscuro", "skill:tema_windows"), ("busca en mis documentos el plan de área", "skill:buscar_archivo"), ("necesito un taller de fracciones para séptimo", "AULA"), ("cierra la música", "skill:multimedia"),
    ("muéstrame mis tareas", "NOTAS"), ("para el temporizador", "TIMER"), ("pon algo de Shakira", "skill:spotify"), ("cuánto me queda si gasto 30 mil de 100 mil", "MATE"), ("abre el último archivo que descargué", "ARCHIVOS"),
    ("resume lo que copié", "TEXTO"), ("repite lo que dijiste", "JARVIS"), ("saca el promedio de 3.5, 4 y 2.8", "MATE")])
def test_frases_que_antes_hacian_otra_cosa(jv, ask, monkeypatch, frase, quien):
    monkeypatch.setattr(jv, "start_job", lambda *a, **k: None)
    monkeypatch.setattr(jv, "nl_understand", lambda *a, **k: False)
    w, r = ask(frase)
    jv.material_job["busy"] = False
    assert w == quien, (w, r)
    if "promedio" in frase:
        assert "3,43" in r


def test_lo_ultimo_que_baje(jv, ask, monkeypatch, tmp_path):
    d = tmp_path / "Downloads"
    d.mkdir()
    for i, n in enumerate(("viejo.pdf", "taller.docx", "instala.exe", "otro.pdf.crdownload")):
        (d / n).write_text("x")
        os.utime(d / n, (1e9 + i, 1e9 + i))
    monkeypatch.setattr(os.path, "expanduser", lambda p: str(tmp_path))
    ab = []
    monkeypatch.setattr(jv, "_open_doc", lambda p: ab.append(p) or True)
    assert "es un programa" in ask("abre lo último que descargué")[1] and not ab
    os.remove(d / "instala.exe")
    assert "taller.docx" in ask("abre lo último que descargué")[1] and ab
    assert "viejo.pdf" in ask("¿dónde está el pdf que acabo de bajar?")[1]


def test_datos_y_quejas_no_son_ordenes():
    assert RP.ensena("cuando digo 7A me refiero a matemáticas de séptimo A") is None and RP.corrige("eso no era lo que te pedí") is None
    assert RP.ensena("cuando te diga buenos días profe, modo clase") == ("buenos días profe", "modo clase")
    assert FL.titulo(FL.entiende("cuando se descargue un PDF, muévelo a la carpeta Talleres")[0]["si"], [{"tipo": "guardar"}]) == "PDF en Descargas: mover"


def test_incognito_con_tilde_es_privado(jv):
    assert jv.SENSITIVE_TITLES.search("Nueva pestaña - Google Chrome (Incógnito)") and not VI.se_guarda("chrome", "Fracciones - Google Chrome (Incógnito)", "", jv.SENSITIVE_TITLES)
