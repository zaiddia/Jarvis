"""Pruebas de la 12.96: pasar archivos celular ↔ computador, quién está en mi wifi, vigilante de internet y fondo del día."""
import datetime
import importlib
import io
import os
import time

import pytest

import puente as PU

ARP = """
Interfaz: 192.168.1.10 --- 0x7
  Dirección de Internet          Dirección física      Tipo
  192.168.1.1           a4-2b-b0-11-22-33     dinámico
  192.168.1.23          3a-1f-22-aa-bb-cc     dinámico
  192.168.1.40          f4-f5-d8-01-02-03     dinámico
  192.168.1.255         ff-ff-ff-ff-ff-ff     estático
  224.0.0.22            01-00-5e-00-00-16     estático
  10.0.0.5              00-11-22-33-44-55     dinámico
"""
IPCONFIG = """
Configuración IP de Windows


Adaptador de Ethernet Ethernet:

   Estado de los medios. . . . . . . . . . . : medios desconectados
   Puerta de enlace predeterminada . . . . . : 10.0.0.1

Adaptador de LAN inalámbrica Wi-Fi:

   Sufijo DNS específico para la conexión. . : home
   Dirección IPv4. . . . . . . . . . . . . . : 192.168.1.10
   Máscara de subred . . . . . . . . . . . . : 255.255.255.0
   Puerta de enlace predeterminada . . . . . : fe80::1%7
                                               192.168.1.1
"""
OUI = {"A42BB0": "TP-LINK TECHNOLOGIES CO.,LTD.", "F4F5D8": "Google, Inc.", "001A11": "Samsung Electronics Co.,Ltd"}


def _M():
    return importlib.import_module("nucleo.puente96")


def _wait(cond, secs=4):
    end = time.time() + secs
    while time.time() < end and not cond():
        time.sleep(.03)
    return cond()


@pytest.fixture()
def env(jv, monkeypatch, tmp_path):
    M = _M()
    opened, notes, browser = [], [], []
    monkeypatch.setattr(jv, "open_window", lambda path, title: opened.append(path))
    monkeypatch.setattr(jv, "open_browser_page", lambda path: browser.append(path))
    monkeypatch.setattr(jv, "notify", lambda text, origin="JARVIS": notes.append(text))
    monkeypatch.setattr(jv, "mobile_on", lambda: True)
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "xfer_folder", str(tmp_path / "llegadas"))
    monkeypatch.setitem(jv.mobile, "server", object())
    monkeypatch.setattr(jv, "lan_ips", lambda: ["192.168.1.10", "172.20.0.1"])
    monkeypatch.setattr(jv, "_xf96_check_job", lambda: None)           # en las pruebas no se llama a PowerShell
    M.xf96.update(token="", t=0.0, rx=[], tx=[], pend=[], timer=None, fails={})
    M.lan96.update(busy=False, last=None, t=0.0, oui=None, next=0.0, wait=0.0)
    M.nm96.update(st=None, saved=0.0, busy=False)
    M.wall96.update(busy=False, next=0.0)
    yield {"M": M, "opened": opened, "notes": notes, "browser": browser, "tmp": tmp_path}
    M.xf96.update(token="", tx=[], rx=[])
    M.lan96.update(last=None, oui=None)
    M.nm96.update(st=None)


# ─────────────────────────────────────────────── lógica pura
def test_archivos_puro(tmp_path):
    assert PU.safe_name("../../Windows/x.JPG") == "x.jpg"
    assert PU.safe_name('a<b>:"c".png') == "a_b___c_.png"
    assert PU.safe_name("con.txt") == "_con.txt" and PU.safe_name("..") == "archivo" and PU.safe_name("foto día ñ.jpg") == "foto día ñ.jpg"
    assert PU.safe_name("sin extensión. ") == "sin extensión" and PU.safe_name("x.exe:zone") == "x.exe_zone"
    (tmp_path / "a.jpg").write_text("1")
    (tmp_path / "a (2).jpg").write_text("2")
    assert PU.unique_path(str(tmp_path), "a.jpg").endswith("a (3).jpg")
    assert PU.count_text(["a.jpg", "b.HEIC", "c.mp4"]) == "2 fotos y un video"
    assert PU.count_text(["x.pdf", "y.zip", "z.docx"]) == "un PDF, un documento y un archivo"
    assert PU.human_size(512) == "512 bytes" and PU.human_size(3_400_000) == "3,2 MB" and PU.human_size(5 * 1024 ** 3) == "5,0 GB"


def test_red_puro():
    seen = PU.parse_arp(ARP, "192.168.1.10")
    assert [d["ip"] for d in seen] == ["192.168.1.1", "192.168.1.23", "192.168.1.40"]
    assert seen[0]["mac"] == "A4:2B:B0:11:22:33"
    assert PU.parse_gateway(IPCONFIG, "192.168.1.10") == "192.168.1.1"
    assert PU.parse_gateway(IPCONFIG.replace("Puerta de enlace predeterminada", "Default Gateway"), "192.168.1.10") == "192.168.1.1"
    assert PU.is_random_mac("3a:1f:22:aa:bb:cc") and not PU.is_random_mac("A4-2B-B0-11-22-33") and PU.is_multicast_mac("01-00-5e-00-00-16")
    assert len(PU.lan_hosts("192.168.1.10")) == 253 and PU.lan_hosts("8.8.8.8") == [] and PU.lan_hosts("127.0.0.1") == []
    table = PU.parse_oui_csv('Registry,Assignment,Organization Name,Organization Address\nMA-L,A42BB0,"TP-LINK TECHNOLOGIES CO.,LTD.",x\n')
    assert table == {"A42BB0": "TP-LINK TECHNOLOGIES CO.,LTD."} and PU.vendor_of("a4:2b:b0:00:00:01", table) == "TP-Link"
    assert PU.short_vendor("Shenzhen Example Technology Co., Ltd") == "Shenzhen Example"
    assert PU.guess_kind("TP-Link", gateway=True) == "el router (módem)"
    assert PU.guess_kind("Samsung", "Samsung-TV-Sala") == "televisor" and PU.guess_kind("", "Galaxy-S23") == "celular o tablet"
    assert PU.guess_kind("Intel", "DESKTOP-ABC12") == "computador" and PU.guess_kind("", "", random=True).startswith("celular")
    assert PU.guess_kind("Epson") == "impresora" and PU.guess_kind("") == "aparato desconocido"
    devs = [{"yo": True}, {"tipo": "televisor", "ip": "1"}, {"tipo": "celular o tablet", "ip": "2"}, {"tipo": "celular o tablet", "ip": "3"},
            {"nombre": "TV de la sala", "tipo": "televisor", "ip": "4"}]
    txt = PU.describe_devices(devs, [devs[1]])
    assert txt.startswith("Hay 4 aparatos en su red") and "TV de la sala" in txt and "2 de tipo celular o tablet" in txt and "Uno nunca lo había visto" in txt
    assert "No encontré" in PU.describe_devices([{"yo": True}])


def test_internet_puro():
    st = PU.nm_new()
    t0 = datetime.datetime(2026, 12, 7, 10, 0).timestamp()
    assert PU.nm_probe(st, t0, True) == []
    assert PU.nm_probe(st, t0 + 30, False) == []                          # un fallo solo: todavía no es caída
    ev = PU.nm_probe(st, t0 + 60, False)
    assert ev == [("caida", t0 + 30)]
    for k in range(3, 12):
        PU.nm_probe(st, t0 + 30 * k, False)
    ev = PU.nm_probe(st, t0 + 30 * 12, True)                              # volvió: 5,5 minutos caído
    assert ev[0][0] == "volvio" and st["outages"][0]["hasta"] - st["outages"][0]["desde"] == 330
    PU.nm_probe(st, t0 + 400, False)                                      # un fallo y luego el equipo se durmió una hora
    PU.nm_probe(st, t0 + 4000, True)
    assert len(st["outages"]) == 1 and st["seen"]["2026-12-07"] == 400   # el rato dormido no cuenta como vigilado
    PU.nm_add_speed(st, t0 + 100, 80, 20, 12)
    PU.nm_add_speed(st, t0 + 200, 30, 10, 15)
    a, b, label = PU.period_bounds("como estuvo el internet este mes", t0 + 5000)
    assert label == "este mes" and datetime.datetime.fromtimestamp(a).day == 1
    rep = PU.nm_report(st, a, b, plan=100)
    assert rep["n"] == 1 and rep["minutos"] == 6 and rep["bajada_prom"] == 55 and rep["pct_plan"] == 55 and rep["bajo_mitad"] == 1
    txt = PU.nm_text(rep, label)
    assert "se cayó 1 vez" in txt and "lunes 7 a las 10:00" in txt and "el 55 % de las 100 que paga" in txt and "1 de 2 mediciones" in txt
    assert "Si me dice de cuántas megas" in PU.nm_text(PU.nm_report(st, a, b, 0), label)
    assert "Todavía no tengo datos" in PU.nm_text(PU.nm_report(PU.nm_new(), a, b), label)
    assert PU.period_bounds("el mes pasado", t0)[2] == "el mes pasado" and PU.period_bounds("hoy", t0)[2] == "hoy"
    assert PU.minutes_text(1) == "1 minuto" and PU.minutes_text(125) == "2 horas y 5 minutos" and PU.minutes_text(60) == "1 hora"
    st2 = PU.nm_new()                                                      # velocidad: a las 9, 15 y 21
    morning = datetime.datetime(2026, 12, 7, 8, 30).timestamp()
    assert not PU.nm_speed_due(st2, morning, 3)
    nine = datetime.datetime(2026, 12, 7, 9, 5).timestamp()
    assert PU.nm_speed_due(st2, nine, 3) and not PU.nm_speed_due(st2, nine, 0)
    PU.nm_add_speed(st2, nine, 50, 10, 10, auto=True)
    assert not PU.nm_speed_due(st2, nine + 3600, 3) and PU.nm_speed_due(st2, datetime.datetime(2026, 12, 7, 15, 1).timestamp(), 3)


def test_fondo_puro():
    b = PU.parse_bing({"images": [{"startdate": "20261212", "urlbase": "/th?id=OHR.Faro_ES-ES123", "url": "/th?id=OHR.Faro_ES-ES123_1920x1080.jpg",
                                   "copyright": "Faro de Cabo de Palos, Murcia (© Juan Pérez/Getty Images)", "title": "Luz en la costa"}]})
    assert b["url"] == "https://www.bing.com/th?id=OHR.Faro_ES-ES123_1920x1080.jpg" and b["lugar"] == "Faro de Cabo de Palos, Murcia"
    assert b["credito"] == "Juan Pérez/Getty Images" and b["titulo"] == "Luz en la costa"
    assert PU.parse_bing({"images": []}) is None and PU.parse_bing({"images": [{"url": "https://malo.example/x.jpg"}]}) is None
    assert PU.parse_apod({"media_type": "video", "url": "https://youtube.com/x"}) is None
    a = PU.parse_apod({"media_type": "image", "hdurl": "https://apod.nasa.gov/a.jpg", "title": "M31", "explanation": "A galaxy.", "copyright": "\nAna\n"})
    assert a["credito"] == "Ana" and a["texto"] == "A galaxy." and PU.parse_apod({"media_type": "image", "url": "http://x/a.jpg"}) is None
    assert PU.pick_source("alternar", 10) == "nasa" and PU.pick_source("alternar", 11) == "bing" and PU.pick_source("nasa", 1) == "nasa"
    assert "Bing" in PU.explain_fallback(b) and "Juan Pérez" in PU.explain_fallback(b) and "NASA" in PU.explain_fallback(a)
    assert PU.cover_box(1000, 2000, 2560, 1440)[0] == 2560 and PU.fit_box(1000, 2000, 2560, 1440)[1] == 1440


@pytest.mark.parametrize("frase,esperado", [
    ("recibe fotos del celular", ("xf", "abrir")), ("pasa los videos del celular al computador", ("xf", "abrir")),
    ("manda archivos al celular", ("xf", "abrir")), ("deja de recibir archivos", ("xf", "cerrar")),
    ("abre las fotos del celular", ("xf", "carpeta")), ("envíame el resumen al celular", ("xf", None)),
    ("quién está conectado a mi wifi", ("lan", "ver")), ("me están robando el internet", ("lan", "ver")),
    ("qué aparatos hay en mi red", ("lan", "ver")), ("vigila mi wifi", ("lan", "vigilar")), ("deja de vigilar mi wifi", ("lan", "no_vigilar")),
    ("cómo estuvo el internet este mes", ("nm", "informe")), ("cuántas veces se cayó el internet", ("nm", "informe")),
    ("mi plan es de 300 megas", ("nm", "plan")), ("deja de vigilar el internet", ("nm", "no_vigilar")),
    ("mide la velocidad de internet", ("nm", None)), ("cómo está el internet", ("nm", None)),
    ("cámbiame el fondo de pantalla", ("wall", "ahora")), ("pon un fondo de la nasa", ("wall", "ahora")),
    ("pon un fondo de pantalla nuevo cada día", ("wall", "diario")), ("qué es este fondo", ("wall", "que_es")),
    ("vuelve al fondo anterior", ("wall", "anterior")), ("deja de cambiar el fondo", ("wall", "no_diario")),
    ("guarda este fondo", ("wall", "guardar")), ("cambia el fondo de esta foto", ("wall", None)),
    ("cambia el fondo de pantalla de la imagen por azul", ("wall", None)), ("genera una imagen para fondo de pantalla", ("wall", None)),
    ("abre la configuración del fondo de pantalla", ("wall", None)),
])
def test_frases(jv, frase, esperado):
    t = jv.normalize(frase)
    kind, want = esperado
    got = {"xf": PU.xf_parse, "lan": PU.lan_parse, "nm": lambda x: (PU.nm_parse(x) or (None,))[0], "wall": PU.wall_parse}[kind](t)
    assert got == want


# ─────────────────────────────────────────────── 1. pasar archivos
def test_pasar_archivos(jv, ask, env):
    M = env["M"]
    who, msg = ask("Jarvis, recibe las fotos del celular")
    assert "/pasar" in env["opened"] and "Escanee el código" in msg and M.xf96["token"]
    tok = M.xf96["token"]
    assert jv.xf96_url().endswith(f"/pasa/{tok}")
    c, mc = jv.app.test_client(), jv.mobile_app.test_client()
    assert "data:image/png;base64," in c.get("/pasar").get_data(as_text=True)
    assert c.get("/pasar/estado", environ_base={"REMOTE_ADDR": "192.168.1.50"}).status_code == 403
    assert "Escoger fotos" in mc.get(f"/pasa/{tok}").get_data(as_text=True)
    assert "ya no sirve" in mc.get("/pasa/otro-codigo").get_data(as_text=True)
    assert mc.post("/pasa/otro-codigo/subir", data={"f": (io.BytesIO(b"x"), "a.jpg")}).status_code == 403
    r = mc.post(f"/pasa/{tok}/subir", data={"f": [(io.BytesIO(b"FOTO1"), "../../IMG_1.jpg"), (io.BytesIO(b"VID"), "clip.mp4")]},
                content_type="multipart/form-data").get_json()
    assert r["ok"] and r["nombres"] == ["IMG_1.jpg", "clip.mp4"]
    r = mc.post(f"/pasa/{tok}/subir", data={"f": (io.BytesIO(b"FOTO2"), "IMG_1.jpg")}, content_type="multipart/form-data").get_json()
    assert r["nombres"] == ["IMG_1 (2).jpg"]
    folder = env["tmp"] / "llegadas"
    assert (folder / "IMG_1.jpg").read_bytes() == b"FOTO1" and (folder / "IMG_1 (2).jpg").read_bytes() == b"FOTO2"
    assert not list(folder.glob("*.parte"))
    M.xf96["timer"].cancel()
    M._xf96_flush()
    assert env["notes"][-1].startswith("Llegó del celular: 2 fotos y un video")
    assert [x["nombre"] for x in c.get("/pasar/estado").get_json()["rx"]] == ["IMG_1.jpg", "clip.mp4", "IMG_1 (2).jpg"]
    # del computador al celular
    r = c.post("/pasar/compartir", data={"f": (io.BytesIO(b"PDFDATA"), "Taller final.pdf")}, content_type="multipart/form-data").get_json()
    assert r["ok"] and r["n"] == 1
    lst = mc.get(f"/pasa/{tok}/lista").get_json()["tx"]
    assert lst[0]["nombre"] == "Taller final.pdf"
    d = mc.get(f"/pasa/{tok}/bajar/{lst[0]['id']}")
    assert d.data == b"PDFDATA" and "attachment" in d.headers["Content-Disposition"]
    d.close()                                                             # en Windows, un archivo abierto no se puede borrar
    assert mc.get(f"/pasa/{tok}/bajar/nada").status_code == 404
    saved = M.xf96["tx"][0]["ruta"]
    who, msg = ask("ya no recibir más archivos")
    assert "cerré" in msg and M.xf96["token"] == "" and not os.path.exists(saved)
    assert mc.get(f"/pasa/{tok}/lista").status_code == 403


def test_pasar_vence(jv, env):
    M = env["M"]
    jv.xf96_open()
    tok = M.xf96["token"]
    M.xf96["t"] = time.time() - M.XF96_IDLE - 5
    assert "ya no sirve" in jv.mobile_app.test_client().get(f"/pasa/{tok}").get_data(as_text=True)
    jv.xf96_open()
    assert M.xf96["token"] != tok                                         # al volver a pedirlo, un código nuevo


# ─────────────────────────────────────────────── 2. mi wifi
def _fake_net(jv, monkeypatch, M, arp):
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(jv, "lan_ip", lambda: "192.168.1.10")
    monkeypatch.setattr(jv, "_lan96_wake", lambda hosts: None)
    monkeypatch.setattr(jv, "_lan96_oui", lambda: OUI)
    monkeypatch.setattr(jv, "_lan96_names", lambda ips, wait=3.0: {"192.168.1.40": "Chromecast-Sala"})
    monkeypatch.setattr(jv, "_pu_run", lambda args, timeout=20: arp[0] if args[0] == "arp" else IPCONFIG)


def test_mi_wifi(jv, ask, env, monkeypatch):
    M = env["M"]
    arp = [ARP]
    _fake_net(jv, monkeypatch, M, arp)
    rec = jv._rec
    who, msg = ask("¿quién está conectado a mi wifi?")
    assert "/mi-red" in env["opened"]
    assert _wait(lambda: any("aparatos en su red" in r for r, _ in rec.replies))
    said = next(r for r, _ in rec.replies if "aparatos en su red" in r)
    assert said.startswith("Hay 3 aparatos") and "el router (módem)" in said and "televisor" in said and "vigila mi wifi" in said
    assert "nunca" not in said                                            # la primera vez no hay «nuevos»: todos son conocidos
    d = jv.app.test_client().get("/mi-red/datos").get_json()
    phone = next(x for x in d["aparatos"] if x["ip"] == "192.168.1.23")
    assert phone["aleatoria"] and phone["tipo"].startswith("celular") and d["aparatos"][0]["yo"]
    assert jv.app.test_client().post("/mi-red/nombre", json={"mac": phone["mac"], "nombre": "Celular de Ana"}).get_json()["ok"]
    rec.clear()
    ask("vigila mi wifi")
    assert _wait(lambda: any("Desde ahora vigilo" in r for r, _ in rec.replies)) and jv.settings["lan_watch"] is True
    assert _wait(lambda: not M.lan96["busy"])
    arp[0] = ARP + "  192.168.1.77          00-1a-11-de-ad-01     dinámico\n"
    M.lan96["next"] = 0
    jv.lan96_watch_tick()
    assert env["notes"] and "nunca había visto" in env["notes"][-1] and "192.168.1.77" in env["notes"][-1] and "Samsung" in env["notes"][-1]
    d = jv.app.test_client().get("/mi-red/datos").get_json()
    assert any(x.get("nombre") == "Celular de Ana" for x in d["aparatos"]) and d["vigilar"]
    n = len(env["notes"])
    M.lan96["next"] = 0
    jv.lan96_watch_tick()                                                 # ya lo conoce: no repite el aviso
    assert len(env["notes"]) == n
    ask("deja de vigilar mi wifi")
    assert jv.settings["lan_watch"] is False


def test_mi_wifi_fuera_de_casa(jv, ask, env, monkeypatch):
    M = env["M"]
    _fake_net(jv, monkeypatch, M, [ARP])
    monkeypatch.setattr(jv, "lan_ip", lambda: "8.8.4.4")                 # no es una red privada: no barre nada
    with pytest.raises(RuntimeError):
        jv.lan96_scan()


# ─────────────────────────────────────────────── 3. vigilante de internet
def test_vigilante_internet(jv, ask, env, monkeypatch):
    M = env["M"]
    monkeypatch.setitem(jv.settings, "netmon_on", True)
    monkeypatch.setitem(jv.settings, "netmon_plan", 0)
    monkeypatch.setitem(jv.settings, "netmon_speeds", 3)
    ok = [True]
    monkeypatch.setattr(jv, "_internet_ok", lambda: ok[0])
    monkeypatch.setattr(jv, "dnd_reason", lambda: "")
    tests = []
    monkeypatch.setattr(jv, "speed_test", lambda: tests.append(1) or {"ok": True, "bajada": 40.0, "subida": 9.0, "ping": 20, "msg": ""})
    base = time.time() - 600
    due = PU.nm_speed_due(PU.nm_new(), base, 3)
    now = [base]
    monkeypatch.setattr(M.time, "time", lambda: now[0])
    for k in range(10):                                                    # 2 minutos con internet, luego 2,5 caído
        ok[0] = k < 4 or k >= 9
        jv.nm96_tick()
        now[0] += 30
    st = M.nm96["st"]
    assert len(st["outages"]) == 1 and len(tests) == (1 if due else 0)    # a la hora de medir, mide
    jv.nm96_tick()
    assert len(tests) == (1 if due else 0)                                 # una sola por franja
    monkeypatch.setattr(M.time, "time", time.time)
    jv.nm96_note_speed({"ok": True, "bajada": 40.0, "subida": 9.0, "ping": 20})
    assert (env["tmp"] / "cfg" / "puente96" / "internet96.json").exists()
    who, msg = ask("mi plan es de 80 megas")
    assert jv.settings["netmon_plan"] == 80 and "80 megas" in msg
    who, msg = ask("¿cómo estuvo el internet este mes?")
    assert "se cayó 1 vez" in msg and "el 50 % de las 80 que paga" in msg and "listo para imprimir" in msg
    assert env["browser"] and env["browser"][-1].startswith("/internet-informe")
    html = jv.app.test_client().get("/internet-informe?periodo=este_mes").get_data(as_text=True)
    assert "Caídas del servicio" in html and "40,0" in html and "Plan contratado: 80 megas" in html
    assert jv.app.test_client().get("/internet-informe", environ_base={"REMOTE_ADDR": "10.0.0.9"}).status_code == 403
    ask("deja de vigilar el internet")
    assert jv.settings["netmon_on"] is False


def test_velocidad_a_mano_entra_al_registro(jv, env, monkeypatch):
    M = env["M"]
    monkeypatch.setattr(jv, "speed_test", lambda: {"ok": True, "bajada": 12.5, "subida": 3.0, "ping": 30, "msg": "Tu internet…"})
    jv._speed_job()
    sp = M.nm96["st"]["speeds"]
    assert sp[-1]["bajada"] == 12.5 and sp[-1]["auto"] is False


def test_no_mide_en_clase(jv, env, monkeypatch):
    M = env["M"]
    monkeypatch.setitem(jv.settings, "netmon_on", True)
    monkeypatch.setattr(jv, "_internet_ok", lambda: True)
    monkeypatch.setattr(jv, "dnd_reason", lambda: "clase")
    monkeypatch.setattr(jv, "speed_test", lambda: pytest.fail("no debe medir en clase"))
    monkeypatch.setattr(M.time, "time", lambda: datetime.datetime.now().replace(hour=22, minute=0).timestamp())
    jv.nm96_tick()


# ─────────────────────────────────────────────── 4. fondo de pantalla
def _jpeg(w, h, color=(30, 60, 120)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, "JPEG")
    return buf.getvalue()


def test_fondo_del_dia(jv, ask, env, monkeypatch):
    from PIL import Image
    M = env["M"]
    tmp = env["tmp"]
    old = tmp / "mi_fondo.png"
    Image.new("RGB", (40, 30), (200, 0, 0)).save(old)
    cur = [str(old)]
    applied, styles = [], []
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(jv, "_wall96_get_current", lambda: cur[0])
    monkeypatch.setattr(jv, "_wall96_apply", lambda p: (applied.append(p), cur.__setitem__(0, p)))
    monkeypatch.setattr(jv, "_wall96_style", lambda style=None, tile=None: styles.append((style, tile)) or ["2", "0"])
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    info = {"fuente": "nasa", "fecha": "2026-12-12", "titulo": "La galaxia del Remolino", "lugar": "", "credito": "Ana Ruiz",
            "url": "https://apod.nasa.gov/x.jpg", "texto": "The Whirlpool Galaxy is 31 million light-years away.", "nota": ""}
    monkeypatch.setattr(jv, "wall96_fetch", lambda source: (dict(info), _jpeg(900, 1200)))     # vertical: se centra
    monkeypatch.setitem(jv.settings, "wall_daily", False)
    rec = jv._rec
    ask("cámbiame el fondo de pantalla")
    assert _wait(lambda: any("Listo, le puse" in r for r, _ in rec.replies))
    path = applied[-1]
    with Image.open(path) as im:
        assert os.path.exists(path) and im.size == (2560, 1440)
    assert styles[-1] == (10, 0)
    backup = tmp / "cfg" / "puente96" / "fondo_anterior.png"
    assert backup.exists()
    ask("pon un fondo de pantalla nuevo cada día")                       # el fondo nuevo NO pisa la copia del suyo
    assert _wait(lambda: jv.settings["wall_daily"] is True and not M.wall96["busy"])
    with Image.open(backup) as im:
        assert im.getpixel((1, 1)) == (200, 0, 0)
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: "Es una galaxia espiral a 31 millones de años luz.")
    rec.clear()
    ask("¿qué es este fondo?")
    assert _wait(lambda: any("Remolino" in r for r, _ in rec.replies))
    said = next(r for r, _ in rec.replies if "Remolino" in r)
    assert "NASA" in said and "31 millones" in said
    ask("guarda este fondo")
    rec.clear()
    ask("vuelve al fondo anterior")
    assert _wait(lambda: any("volví a poner su fondo" in r for r, _ in rec.replies))
    assert applied[-1] == str(backup) and styles[-1] == ("2", "0") and jv.settings["wall_daily"] is False


def test_fondo_cada_manana(jv, env, monkeypatch):
    M = env["M"]
    calls = []
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setitem(jv.settings, "wall_daily", True)
    monkeypatch.setitem(jv.net, "offline", False)
    monkeypatch.setattr(jv, "wall96_change", lambda source="", quiet=False: calls.append(quiet) or "ok")
    jv.wall96_tick()
    if datetime.datetime.now().hour >= 6:
        assert calls == [True]
    M.wall96["next"] = 0
    jv._pu_save("fondo96.json", {"fecha": datetime.date.today().isoformat()})
    jv.wall96_tick()
    assert len(calls) <= 1                                                # ya se cambió hoy


def test_foto_apaisada_no_se_toca(env, tmp_path):
    from PIL import Image
    out = tmp_path / "f.jpg"
    env["M"]._wall96_compose(_jpeg(1920, 1080), str(out))
    with Image.open(out) as im:
        assert im.size == (1920, 1080)


# ─────────────────────────────────────────────── 12.96.1: cuando el celular no abre la página
def test_direcciones_y_firewall_puro():
    assert PU.rank_ips(["172.28.16.1", "192.168.1.10", "127.0.0.1", "169.254.3.4", "8.8.8.8"], "172.28.16.1") == ["192.168.1.10", "172.28.16.1"]
    assert PU.rank_ips(["192.168.56.1", "10.0.0.7"], "10.0.0.7") == ["10.0.0.7", "192.168.56.1"]        # VirtualBox al final
    assert PU.rank_ips(["192.168.137.1"], "192.168.0.5") == ["192.168.0.5", "192.168.137.1"]            # zona Wi-Fi del PC
    assert PU.rank_ips([], "") == []
    assert PU.fw_verdict(["Allow|Private", "Block|Public"], "Public") == "bloqueado"
    assert PU.fw_verdict(["Allow|Private", "Block|Public"], "Private") == "permitido"
    assert PU.fw_verdict(["Allow|Domain, Private"], "Private") == "permitido" and PU.fw_verdict(["Allow|Any"], "Public") == "permitido"
    assert PU.fw_verdict([], "Private") == "sin_regla" and PU.fw_verdict(["Allow|Any"], "") == ""
    tips = PU.xf_diagnosis("Public", "bloqueado", ["a", "b"], 0)
    assert [k for k, _ in tips] == ["red_publica", "firewall", "otra_ip", "aislamiento"] and "Privada" in tips[0][1]
    assert PU.xf_diagnosis("Public", "bloqueado", ["a"], 123.0) == []          # el celular ya entró: nada que aconsejar
    assert [k for k, _ in PU.xf_diagnosis("Private", "permitido", ["a"], 0)] == ["aislamiento"]


def _fake_ps(jv, monkeypatch, perfil="Public", activo="True", otros=(), reglas=("Allow|Private", "Block|Public"), arp=ARP, calls=None):
    import json as _json
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(jv, "lan_ip", lambda: "192.168.1.10")
    monkeypatch.setattr(jv, "_xf96_server_ok", lambda ip: True)
    monkeypatch.setattr(jv, "_lan96_wake", lambda hosts: None)

    def run(args, timeout=20):
        if calls is not None:
            calls.append(args)
        if args[0] == "arp":
            return arp
        if args[0] == "ipconfig":
            return IPCONFIG
        script = args[-1]
        if "SecurityCenter2" in script:
            return "\r\n" + _json.dumps({"perfil": perfil, "activo": activo, "otros": list(otros)})
        return _json.dumps({"reglas": list(reglas)})
    monkeypatch.setattr(jv, "_pu_run", run)


def test_pasar_diagnostico(jv, ask, env, monkeypatch):
    M = env["M"]
    calls = []
    _fake_ps(jv, monkeypatch, calls=calls)
    monkeypatch.setattr(jv, "_xf96_check_job", M._xf96_check_job)
    rec = jv._rec
    ask("pasar archivos")
    assert _wait(lambda: any("red pública" in r for r, _ in rec.replies))
    ps = [c for c in calls if c[0] == "powershell"]
    assert len(ps) == 2 and "192.168.1.10" in ps[0][-1] and "Get-NetFirewallApplicationFilter" in ps[1][-1]
    assert _wait(lambda: not (M.xf96["diag"] or {}).get("revisando"))
    st = jv.app.test_client().get("/pasar/estado").get_json()
    assert st["perfil"] == "Public" and st["firewall"] == "bloqueado" and not st["celular"]
    assert [c["id"] for c in st["consejos"]][:2] == ["red_publica", "firewall"] and st["consejos"][0]["urgente"]
    assert {"e": "mal", "txt": "La wifi está como red pública"} in st["chequeo"]
    assert {"e": "ok", "txt": "Veo 2 aparatos más en la wifi (no hay aislamiento)"} in st["chequeo"]
    assert st["otras"] == [f"http://172.20.0.1:{jv.settings['mobile_port']}/pasa/{M.xf96['token']}"]
    html = jv.app.test_client().get("/pasar").get_data(as_text=True)
    assert html.count("data:image/png;base64,") == 2 and "Otras direcciones" in html
    assert jv.app.test_client().post("/pasar/ajustes", json={"que": "firewall"}, environ_base={"REMOTE_ADDR": "192.168.1.9"}).status_code == 403
    jv.mobile_app.test_client().get(f"/pasa/{M.xf96['token']}")           # el celular entra
    st = jv.app.test_client().get("/pasar/estado").get_json()
    assert st["celular"] and st["consejos"] == []
    n = len([r for r, _ in rec.replies if "red pública" in r])
    jv.xf96_open()                                                          # misma sesión: no repite el aviso
    assert len([r for r, _ in rec.replies if "red pública" in r]) == n


def test_diagnostico_otro_firewall_y_aislamiento(jv, ask, env, monkeypatch):
    M = env["M"]
    only_router = "\n  192.168.1.1           a4-2b-b0-11-22-33     dinámico\n"
    _fake_ps(jv, monkeypatch, perfil="Private", otros=["McAfee Firewall"], reglas=["Allow|Private"], arp=only_router)
    monkeypatch.setattr(jv, "_xf96_check_job", M._xf96_check_job)
    rec = jv._rec
    who, msg = ask("¿por qué el celular no abre la página?")
    assert "Reviso por qué" in msg
    assert _wait(lambda: any(r.startswith("Encontré esto") for r, _ in rec.replies))
    said = next(r for r, _ in rec.replies if r.startswith("Encontré esto"))
    assert "McAfee Firewall" in said
    st = jv.app.test_client().get("/pasar/estado").get_json()
    ids = [c["id"] for c in st["consejos"]]
    assert ids[:2] == ["otro_firewall", "aislamiento"] and st["consejos"][1]["urgente"]
    assert {"e": "ok", "txt": "El firewall de Windows deja entrar a Jarvis"} in st["chequeo"]
    assert {"e": "mal", "txt": "No veo ningún otro aparato en la wifi: el módem parece aislarlos"} in st["chequeo"]


def test_diagnostico_sin_nada_raro(jv, ask, env, monkeypatch):
    M = env["M"]
    _fake_ps(jv, monkeypatch, perfil="Private", reglas=["Allow|Private"])
    monkeypatch.setattr(jv, "_xf96_check_job", M._xf96_check_job)
    rec = jv._rec
    ask("revisa la conexión con el celular")
    assert _wait(lambda: any("no encontré nada bloqueando" in r for r, _ in rec.replies))


def test_diagnostico_firewall_apagado(jv, env, monkeypatch):
    _fake_ps(jv, monkeypatch, perfil="Private", activo="False", reglas=[])
    d = jv.xf96_diagnose(force=True)
    assert d["perfil"] == "Private" and d["firewall"] == "apagado" and not d["revisando"]
    monkeypatch.setattr(jv, "_pu_run", lambda args, timeout=20: "basura")
    d = jv.xf96_diagnose(force=True)
    assert d["perfil"] == "" and d["firewall"] == ""                        # si PowerShell falla, no inventa nada
    assert ("?", "No pude saber si la red es pública o privada") in PU.xf_checklist(d)
