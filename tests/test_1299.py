"""Pruebas de la 12.99: el televisor Samsung (Tizen) con un televisor simulado que habla el mismo protocolo."""
import base64
import importlib
import io
import json
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import telesam as TS


def _M():
    return importlib.import_module("nucleo.tele99")


def _wait(cond, secs=6):
    end = time.time() + secs
    while time.time() < end and not cond():
        time.sleep(.03)
    return cond()


class FakeTV:
    """Televisor de mentiras: canal del control remoto (WebSocket) y receptor de fotos (DLNA)."""

    def __init__(self, allow=True):
        from websockets.sync.server import serve
        self.allow, self.got, self.paths, self.soap = allow, [], [], []
        self.apps = [{"appId": "3201907018807", "name": "Netflix"}, {"appId": "111299001912", "name": "YouTube"},
                     {"appId": "3201901017640", "name": "Disney+"}]

        def handler(ws):
            self.paths.append(ws.request.path)
            if not self.allow:
                ws.send(json.dumps({"event": "ms.channel.unauthorized"}))
                return
            ws.send(json.dumps({"event": "ms.channel.connect", "data": {"token": "tok-123", "clients": []}}))
            for raw in ws:
                m = json.loads(raw)
                self.got.append(m)
                if m.get("params", {}).get("event") == "ed.installedApp.get":
                    ws.send(json.dumps({"event": "ed.installedApp.get", "data": {"data": self.apps}}))
        self.srv = serve(handler, "127.0.0.1", 0)
        self.port = self.srv.socket.getsockname()[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        tv = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                tv.soap.append((self.headers.get("SOAPACTION"), self.rfile.read(n).decode()))
                self.send_response(200)
                self.end_headers()

            def log_message(self, *a):
                pass
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.avt = f"http://127.0.0.1:{self.http.server_address[1]}/upnp/control/AVTransport1"

    def keys(self):
        return [m["params"]["DataOfCmd"] for m in self.got if m.get("method") == "ms.remote.control"]

    def launches(self):
        return [m["params"]["data"] for m in self.got if m.get("params", {}).get("event") == "ed.apps.launch"]

    def close(self):
        self.srv.shutdown()
        self.http.shutdown()


@pytest.fixture()
def tv(jv, monkeypatch, tmp_path):
    M = _M()
    fake = FakeTV()
    info = {"nombre": "[TV] Samsung Sala", "modelo": "UN55AU7000", "mac": "AA:BB:CC:00:11:22", "encendida": True, "token": False,
            "red": "wireless", "ip": "127.0.0.1"}
    state = {"info": dict(info)}
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "cfg"))
    monkeypatch.setattr(jv, "tv99_info", lambda ip, timeout=2.0: dict(state["info"]) if state["info"] else None)
    monkeypatch.setattr(jv, "tv99_discover", lambda: [("127.0.0.1", dict(info))])
    monkeypatch.setattr(jv, "_tv99_arp_mac", lambda ip: "")
    monkeypatch.setattr(jv, "tv99_avt", lambda: fake.avt)
    monkeypatch.setattr(jv, "mobile_on", lambda: True)
    monkeypatch.setattr(jv, "lan_ip", lambda: "192.168.1.10")
    M.tv99.update(cfg=None, apps=[], apps_t=0.0, busy=False, media=[], tok="", avt="", avt_ip="", pair_wait=3.0)
    monkeypatch.setattr(M.TS, "ws_url", lambda host, port=8002, token="", name="Jarvis":
                        f"ws://127.0.0.1:{fake.port}/api/v2/channels/samsung.remote.control?name="
                        f"{urllib.parse.quote(base64.b64encode(name.encode()).decode())}" + (f"&token={token}" if token else ""))
    yield {"M": M, "fake": fake, "state": state}
    fake.close()
    M.tv99.update(cfg=None, media=[], busy=False)


# ─────────────────────────────────────────────── lógica pura
@pytest.mark.parametrize("frase,esperado", [
    ("conecta el televisor", ("buscar", None)), ("prende la tele", ("prender", None)), ("apaga el televisor", ("apagar", None)),
    ("sube el volumen de la tele", ("volumen", ("KEY_VOLUP", 3))), ("baja el volumen de la tele 5", ("volumen", ("KEY_VOLDOWN", 5))),
    ("súbele a la tele un poco", ("volumen", ("KEY_VOLUP", 2))), ("silencia la tele", ("tecla", ["KEY_MUTE"])),
    ("pon el canal 7 en la tele", ("tecla", ["KEY_7", "KEY_ENTER"])), ("canal siguiente", ("tecla", ["KEY_CHUP"])),
    ("pausa la tele", ("tecla", ["KEY_PAUSE"])), ("abre Netflix en la tele", ("app", "netflix")),
    ("pon el video de gatos graciosos en la tele", ("youtube", "gatos graciosos")), ("pasa las fotos a la tele", ("fotos", None)),
    ("abre el control remoto de la tele", ("control", None)), ("olvida la tele", ("olvidar", None)),
    ("sube el volumen", None), ("proyecta mi pantalla en la tele", None), ("apaga el computador", None), ("pon el video de gatos", None), ("pon la emisora canal 5", None),
])
def test_frases(jv, frase, esperado):
    assert TS.tv_parse(jv.normalize(frase)) == esperado


def test_protocolo_puro():
    u = TS.ws_url("192.168.1.40", 8002, "abc")
    assert u.startswith("wss://192.168.1.40:8002/api/v2/channels/samsung.remote.control?name=") and u.endswith("&token=abc")
    assert base64.b64decode(urllib.parse.unquote(u.split("name=")[1].split("&")[0])) == b"Jarvis"
    assert TS.ws_url("x", 8001).startswith("ws://x:8001/")
    k = json.loads(TS.key_msg("KEY_VOLUP"))
    assert k["method"] == "ms.remote.control" and k["params"]["DataOfCmd"] == "KEY_VOLUP" and k["params"]["Cmd"] == "Click"
    a = json.loads(TS.app_msg("111299001912", "v=dQw4w9WgXcQ"))["params"]
    assert a["event"] == "ed.apps.launch" and a["data"] == {"appId": "111299001912", "action_type": "DEEP_LINK", "metaTag": "v=dQw4w9WgXcQ"}
    assert TS.parse_event('{"event":"ms.channel.connect","data":{"token":"9"}}') == ("ms.channel.connect", {"token": "9"})
    assert TS.parse_event("basura") == ("", {})
    apps = TS.parse_apps({"data": [{"appId": "11101200001", "name": "Netflix"}, {"appId": "x"}]})
    assert apps == [{"id": "11101200001", "nombre": "Netflix"}]
    assert TS.match_app("netflix", apps) == ("11101200001", "Netflix") and TS.match_app("disney plus", [])[0] == "3201901017640"
    assert TS.match_app("prime", [{"id": "p1", "nombre": "Prime Video"}]) == ("p1", "Prime Video") and TS.match_app("zzz", apps) == ("", "")
    info = TS.parse_info({"device": {"type": "Samsung SmartTV", "name": "[TV] Samsung", "modelName": "UN55", "wifiMac": "aa:bb:cc:dd:ee:ff",
                                     "PowerState": "standby", "TokenAuthSupport": "true"}})
    assert info["mac"] == "AA:BB:CC:DD:EE:FF" and not info["encendida"] and info["token"] and info["nombre"] == "[TV] Samsung"
    assert TS.parse_info({}) is None
    pkt = TS.magic_packet("aa-bb-cc-dd-ee-ff")
    assert len(pkt) == 102 and pkt[:6] == b"\xff" * 6 and pkt[6:12] == bytes.fromhex("aabbccddeeff")
    with pytest.raises(ValueError):
        TS.magic_packet("")
    assert TS.youtube_id("mira https://youtu.be/dQw4w9WgXcQ?t=3") == "dQw4w9WgXcQ"
    assert TS.youtube_id("https://www.youtube.com/watch?list=x&v=dQw4w9WgXcQ") == "dQw4w9WgXcQ" and TS.youtube_id("hola") == ""
    r = TS.parse_ssdp(b"HTTP/1.1 200 OK\r\nST: urn:x\r\nLOCATION: http://192.168.1.40:9197/dmr\r\n\r\n")
    assert r == {"location": "http://192.168.1.40:9197/dmr", "st": "urn:x", "ip": "192.168.1.40"}
    xml = ('<root xmlns="urn:schemas-upnp-org:device-1-0"><device><serviceList><service><serviceType>urn:schemas-upnp-org:service:'
           'RenderingControl:1</serviceType><controlURL>/rc</controlURL></service><service><serviceType>urn:schemas-upnp-org:service:'
           'AVTransport:1</serviceType><controlURL>/upnp/control/AVTransport1</controlURL></service></serviceList></device></root>')
    assert TS.avt_control_url(xml, "http://192.168.1.40:9197/dmr") == "http://192.168.1.40:9197/upnp/control/AVTransport1"
    assert TS.avt_control_url("<<roto", "http://x/") == ""
    body, head = TS.soap_set_uri("http://pc/a.jpg", "Playa & sol", "image/jpeg")
    assert b"SetAVTransportURI" in body and b"object.item.imageItem.photo" in body and b"Playa &amp;amp; sol" in body
    assert head["SOAPACTION"].endswith('#SetAVTransportURI"') and TS.mime_of("V.MP4") == "video/mp4" and TS.mime_of("x.exe") == ""


# ─────────────────────────────────────────────── con el televisor simulado
def test_emparejar_y_volumen(jv, ask, tv):
    M, fake = tv["M"], tv["fake"]
    rec = jv._rec
    ask("Jarvis, conecta la tele")
    assert _wait(lambda: any("quedé conectado" in r for r, _ in rec.replies))
    assert any("Permitir" in r for r, _ in rec.replies)
    cfg = jv.tv99_cfg()
    assert cfg["token"] == "tok-123" and cfg["nombre"] == "[TV] Samsung Sala" and cfg["mac"] == "AA:BB:CC:00:11:22"
    assert (tv["M"].os.path.exists(tv["M"].os.path.join(jv.CONFIG_DIR, "puente96", "tele99.json")))
    rec.clear()
    ask("bájale a la tele 4")
    assert _wait(lambda: any("bajé el volumen" in r for r, _ in rec.replies))
    assert fake.keys() == ["KEY_VOLDOWN"] * 4
    assert "token=tok-123" in fake.paths[-1]                               # ya no vuelve a pedir permiso
    ask("pon el canal 13 en la tele")
    assert _wait(lambda: fake.keys()[-3:] == ["KEY_1", "KEY_3", "KEY_ENTER"])


def test_apps_y_youtube(jv, ask, tv, monkeypatch):
    fake = tv["fake"]
    jv._tv99_save({"ip": "127.0.0.1", "nombre": "Sala", "puerto": 8001, "token": "tok-123", "mac": ""})
    rec = jv._rec
    ask("abre Netflix en la tele")
    assert _wait(lambda: any("Abrí Netflix" in r for r, _ in rec.replies))
    assert fake.launches()[-1]["appId"] == "3201907018807"
    monkeypatch.setattr(jv, "video_find", lambda q: ("dQw4w9WgXcQ", "Grupo Niche - Cali Pachanguero"))
    ask("pon música de Grupo Niche en la tele")
    assert _wait(lambda: any("Cali Pachanguero" in r for r, _ in rec.replies))
    assert fake.launches()[-1] == {"appId": "111299001912", "action_type": "DEEP_LINK", "metaTag": "v=dQw4w9WgXcQ"}
    ask("pon https://youtu.be/abcdefghijk en la tele")
    assert _wait(lambda: fake.launches()[-1]["metaTag"] == "v=abcdefghijk")
    r = jv.app.test_client().post("/tele/orden", json={"op": "youtube", "q": "https://www.youtube.com/watch?v=ZZZZZZZZZZZ"}).get_json()
    assert r["ok"] and fake.launches()[-1]["metaTag"] == "v=ZZZZZZZZZZZ"


def test_sin_conectar_la_busca_primero(jv, ask, tv):
    fake = tv["fake"]
    rec = jv._rec
    who, msg = ask("sube el volumen de la tele")
    assert "la busco primero" in msg
    assert _wait(lambda: any("subí el volumen" in r for r, _ in rec.replies))
    assert fake.keys() == ["KEY_VOLUP"] * 3


def test_la_tele_no_da_permiso(jv, ask, tv):
    tv["fake"].allow = False
    rec = jv._rec
    ask("conecta la tele")
    assert _wait(lambda: any("no le dio permiso" in r for r, _ in rec.replies))
    assert not jv.tv99_cfg().get("token")


def test_prender_y_apagar(jv, tv, monkeypatch):
    fake, state = tv["fake"], tv["state"]
    jv._tv99_save({"ip": "127.0.0.1", "nombre": "Sala", "puerto": 8001, "token": "tok-123", "mac": "AA:BB:CC:00:11:22"})
    assert jv.tv99_power_on() == "La tele ya está prendida."
    assert jv.tv99_power_off() == "Listo, apagué la tele." and fake.keys() == ["KEY_POWER"]
    state["info"]["encendida"] = False                                     # en reposo: con la tecla basta
    assert jv.tv99_power_on() == "Listo, prendí la tele."
    state["info"] = None                                                    # apagada del todo: Wake-on-LAN
    sent = []

    def wol(mac):
        sent.append(mac)
        state["info"] = {"nombre": "Sala", "modelo": "", "mac": mac, "encendida": True, "token": False, "red": "", "ip": ""}
    monkeypatch.setattr(jv, "_tv99_wol", wol)
    assert jv.tv99_power_on(wait=5) == "Listo, prendí la tele." and sent == ["AA:BB:CC:00:11:22"]
    state["info"] = None
    monkeypatch.setattr(jv, "_tv99_wol", lambda mac: None)
    assert "Encender con dispositivo móvil" in jv.tv99_power_on(wait=0.1)
    assert jv.tv99_power_off() == "La tele ya está apagada."


def test_magic_packet_real():
    import socket
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.bind(("127.0.0.1", 0))
    rx.settimeout(2)
    tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    tx.sendto(TS.magic_packet("AA:BB:CC:00:11:22"), rx.getsockname())
    assert rx.recv(200)[6:12] == bytes.fromhex("AABBCC001122")
    rx.close()
    tx.close()


def test_fotos_a_la_tele(jv, tv):
    fake = tv["fake"]
    jv._tv99_save({"ip": "127.0.0.1", "nombre": "Sala", "puerto": 8001, "token": "tok-123", "mac": ""})
    c = jv.app.test_client()
    r = c.post("/tele/subir", data={"f": [(io.BytesIO(b"JPEGDATA"), "Playa Juanchaco.jpg"), (io.BytesIO(b"x"), "virus.exe")]},
               content_type="multipart/form-data").get_json()
    assert r["n"] == 1
    st = c.get("/tele/estado").get_json()
    assert st["conectada"] and st["media"][0]["nombre"] == "Playa Juanchaco.jpg" and st["media"][0]["tipo"] == "image"
    fid = st["media"][0]["id"]
    r = c.post("/tele/mostrar", json={"id": fid}).get_json()
    assert r["ok"] and "Playa Juanchaco" in r["msg"]
    actions = [a for a, _ in fake.soap]
    assert actions[0].endswith('#SetAVTransportURI"') and actions[1].endswith('#Play"')
    tok = tv["M"].tv99["tok"]
    assert f"http://192.168.1.10:{jv.settings['mobile_port']}/tv99/{tok}/{fid}.jpg" in fake.soap[0][1]
    mc = jv.mobile_app.test_client()
    got = mc.get(f"/tv99/{tok}/{fid}.jpg")
    assert got.data == b"JPEGDATA" and got.mimetype == "image/jpeg" and "contentFeatures.dlna.org" in got.headers
    got.close()
    assert mc.get(f"/tv99/otro/{fid}.jpg").status_code == 403
    assert c.post("/tele/parar").get_json()["ok"] and fake.soap[-1][0].endswith('#Stop"')
    c.post("/tele/quitar", json={"id": fid})
    assert c.get("/tele/estado").get_json()["media"] == []
    assert c.get("/tele/estado", environ_base={"REMOTE_ADDR": "192.168.1.30"}).status_code == 403
    assert c.post("/tele/tecla", json={"keys": ["rm -rf"]}).get_json()["ok"] is False
    assert c.post("/tele/tecla", json={"keys": ["KEY_HOME"]}).get_json()["ok"] and fake.keys()[-1] == "KEY_HOME"


def test_ventana_y_olvidar(jv, ask, tv, monkeypatch):
    opened = []
    monkeypatch.setattr(jv, "open_window", lambda path, title: opened.append(path))
    ask("abre el control remoto de la tele")
    assert opened == ["/tele"]
    html = jv.app.test_client().get("/tele").get_data(as_text=True)
    assert "Aplicaciones" in html and 'data-k="KEY_VOLUP"' in html
    jv._tv99_save({"ip": "127.0.0.1", "token": "x"})
    who, msg = ask("olvida la tele")
    assert "olvidé la tele" in msg and jv.tv99_cfg() == {}


def test_tele_apagada_del_todo(jv, ask, tv):
    jv._tv99_save({"ip": "127.0.0.1", "nombre": "Sala", "puerto": 8001, "token": "tok-123", "mac": ""})
    tv["fake"].close()
    rec = jv._rec
    ask("silencia la tele")
    assert _wait(lambda: any("no contesta" in r for r, _ in rec.replies), 15)
