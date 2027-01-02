"""12.162: el celular se conecta aunque cambie la dirección, el PC tarde o no estén en la misma wifi."""
import base64
import hashlib
import json
import os
import time

import pytest


@pytest.fixture
def tel(jv, monkeypatch):
    for k, v in (("mobile_token", "codigo123456abcdef"), ("mobile_enabled", True), ("mobile_net", False), ("mobile_port", 5055)):
        monkeypatch.setitem(jv.settings, k, v)
    jv.mobile["fails"].clear()
    jv.mobile["last"] = 0.0
    jv.re162.update(visto=None, agenda=[], agenda_t=0.0, agenda_hilo=None)
    yield jv
    jv.mobile["fails"].clear()


def _sobre(ruta, cuerpo=None, codigo="codigo123456abcdef", uno=None, t=None):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12)
    d = {"ruta": ruta, "cuerpo": cuerpo or {}, "id": uno or os.urandom(6).hex(), "t": t or time.time()}
    return {"iv": base64.b64encode(iv).decode(), "ct": base64.b64encode(AESGCM(hashlib.sha256(b"jarvis-sobre-v1:" + codigo.encode()).digest()).encrypt(iv, json.dumps(d).encode(), b"jarvis")).decode()}


def test_el_qr_lleva_todas_las_direcciones(tel, monkeypatch):
    monkeypatch.setattr(tel, "lan_ips", lambda: ["192.168.1.7", "10.0.0.3", "172.20.0.1"])
    u = tel.mobile_url()
    assert u == "http://192.168.1.7:5055/?k=codigo123456abcdef&ips=10.0.0.3,172.20.0.1"
    monkeypatch.setitem(tel.settings, "mobile_net", True)
    assert tel.mobile_url().endswith("&net=1")
    monkeypatch.setattr(tel, "lan_ips", lambda: [])
    assert tel.mobile_url().startswith("http://127.0.0.1:5055/?k=")


def test_un_codigo_viejo_no_deja_por_fuera_al_nuevo(tel):
    """Antes: la app con el código anterior insistía 20 veces y luego el QR nuevo tampoco entraba en 10 minutos."""
    w = tel.mobile_app.test_client()
    for _ in range(25):
        r = w.post("/api/sobre", json=_sobre("/api/estado", codigo="otro-codigo-viejo"))
    assert r.status_code == 429
    r = w.post("/api/sobre", json=_sobre("/api/estado"))
    assert r.status_code == 200 and tel.sobre_abrir(r.get_json())["status"] == 200 and tel.re162_visto()["via"] == "wifi"


def test_una_agenda_lenta_no_lo_frena(tel, monkeypatch):
    monkeypatch.setattr(tel, "agenda", lambda *a, **k: time.sleep(4) or [{"t": "x"}])
    t = time.time()
    r = tel.mobile_app.test_client().post("/api/sobre", json=_sobre("/api/estado"))
    assert r.status_code == 200 and time.time() - t < 2.5
    c = tel.sobre_abrir(r.get_json())["cuerpo"]
    assert c["net"] is False and isinstance(c["ips"], list)


def _junta(jv, ps):
    ps = [json.loads(p) for p in ps]
    assert all(len(json.dumps(p).encode()) < 4096 for p in ps) and [p["k"] for p in ps] == list(range(ps[0]["n"]))
    return ps[0]["i"], jv.sobre_abrir(json.loads("".join(p["p"] for p in ps)))


def test_por_internet(tel, monkeypatch):
    for i in range(30):
        tel.chat_buffer.append({"role": "jarvis", "text": f"{i} " + "ñandú " * 400, "time": "", "source": "", "date": ""})
    i, r = _junta(tel, tel.re162_atiende(json.dumps(_sobre("/api/estado", uno="pedido1"))))
    assert i == r["para"] == "pedido1" and r["status"] == 200 and len(r["cuerpo"]["chat"]) == 4 and "cards" not in r["cuerpo"] and tel.re162_visto()["via"] == "internet"
    monkeypatch.setattr(tel, "telegram_run", lambda t: f"Hice: {t} " + "ñ" * 9000)
    s = json.dumps(_sobre("/api/orden", {"texto": "abre Word"}))
    i, r = _junta(tel, tel.re162_atiende(s))
    assert r["cuerpo"]["text"].startswith("Hice: abre Word") and len(r["cuerpo"]["text"]) == 6000
    assert tel.re162_atiende(s) == []                         # repetido


def test_por_internet_no_pasa_lo_demas(tel, monkeypatch):
    for ruta in ("/api/pc", "/api/sync", "/api/grabacion", "/", "/h/x"):
        assert tel.re162_atiende(json.dumps(_sobre(ruta))) == []
    assert tel.re162_atiende(json.dumps(_sobre("/api/orden", {"texto": "x"}, codigo="de-otra-persona"))) == []
    assert tel.re162_atiende(json.dumps(_sobre("/api/orden", {"texto": "x"}, t=time.time() - 4000))) == []
    _, r = _junta(tel, tel.re162_atiende(json.dumps(_sobre("/api/estado"))))
    assert tel.re162_atiende(json.dumps(tel.sobre_cerrar(r))) == []          # una respuesta mía no sirve como orden
    assert len(tel.re162_canal()) == 46 and tel.settings["mobile_token"] not in tel.re162_canal()


def test_el_firewall_solo_abre_lo_justo(tel, monkeypatch):
    s = tel.re162_script(r"C:\Casa de O'Neil\Jarvis.exe", 5055)
    assert "O''Neil" in s and "-LocalPort 5055" in s and "-RemoteAddress LocalSubnet" in s and "-Protocol TCP" in s and "Disable-NetFirewallRule" in s
    import types

    import nucleo.relevo162 as R
    monkeypatch.setattr(tel, "IS_WIN", False)
    assert not tel.re162_permite()[0]                         # fuera de Windows no hace nada
    pide, dice = [], [5]                                      # en Windows pide permiso; 5: la persona dijo que no
    monkeypatch.setattr(tel, "IS_WIN", True)
    monkeypatch.setattr(R, "ctypes", types.SimpleNamespace(windll=types.SimpleNamespace(shell32=types.SimpleNamespace(ShellExecuteW=lambda *a: pide.append(a[1]) or dice[0]))))
    monkeypatch.setattr(R.time, "sleep", lambda s: None)
    monkeypatch.setattr(R, "_regla162", lambda: True)
    assert not tel.re162_permite()[0] and pide == ["runas"]
    dice[0] = 42
    assert tel.re162_permite()[0]


def test_revisa_en_palabras(tel, monkeypatch):
    monkeypatch.setattr(tel, "IS_WIN", True)
    monkeypatch.setattr(tel, "_pc_ps", lambda *a: (0, ""))

    def diag(force=False):
        tel.xf96["diag"] = {"perfil": "Private", "firewall": "bloqueado", "otros_fw": [], "vecinos": 0, "servidor": True, "ips": ["192.168.1.7"], "t": 0, "revisando": False}
    monkeypatch.setattr(tel, "xf96_diagnose", diag)
    t = " ".join(x["txt"] for x in tel.re162_revisa() if x["e"] == "mal")
    assert "Permitir en el firewall" in t and "También por internet" in t
    monkeypatch.setattr(tel, "_pc_ps", lambda *a: (0, "5055"))
    assert "Permitir en el firewall" not in " ".join(x["txt"] for x in tel.re162_revisa())
    tel.xf96["diag"] = None


def test_orden_hablada(tel, ask, monkeypatch):
    hecho = []
    monkeypatch.setattr(tel, "start_job", lambda a, f, i="": hecho.append(i))
    ask("no puedo conectar el celular")
    assert hecho == ["relevo162"]
