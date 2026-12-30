"""12.158: botones numerados, «¿dónde está…?», permisos por programa, Gemini Transcribe 1 e internet lento."""
import json
import time

import pytest

import numeros as NU
import permisosapp as PA
import redlenta as RL
import transcribe1 as T1


def _it(n, x, y, w=60, h=24, tipo="botón", **k):
    return {"nombre": n, "tipo": tipo, "x": x, "y": y, "w": w, "h": h, "activo": True, "clave": False, "c": None, **k}


# ---------------------------------------------------------------- permisos
def test_permisos_reglas():
    r = PA.lee("WhatsApp = nunca\nExcel: pregunta\nbasura\nWhatsapp = pregunta")
    assert [(x["n"], x["modo"]) for x in r] == [("WhatsApp", "nunca"), ("Excel", "pregunta")] and PA.lee(PA.escribe(r)) == r
    assert PA.regla(r, "WhatsApp.exe", "") == "nunca" and PA.regla(r, "chrome", "(3) WhatsApp - Google Chrome") == "nunca"
    assert PA.regla(r, "EXCEL.EXE", "notas.xlsx") == "pregunta" and PA.regla(r, "winword", "Carta") == ""
    assert PA.regla(PA.lee("Word = nunca"), "WINWORD.EXE") == "nunca" and PA.regla(PA.lee("Word = nunca"), "chrome", "WordPress") == ""


@pytest.mark.parametrize("d,q", [
    ("Nunca mires mi WhatsApp", ("nunca", "WhatsApp")), ("no veas el Telegram", ("nunca", "Telegram")), ("prohíbe ver Bancolombia", ("nunca", "Bancolombia")),
    ("pídeme permiso en cada clic en Excel", ("pregunta", "Excel")), ("pregúntame antes de tocar Excel", ("pregunta", "Excel")), ("no toques nada en Excel sin permiso", ("pregunta", "Excel")),
    ("ya puedes ver WhatsApp", ("quita", "WhatsApp")), ("deja ver Nequi otra vez", ("quita", "Nequi")), ("¿qué programas no puedes ver?", ("lista", "")),
    ("no mires este programa", ("nunca", "este")), ("no mires la pantalla", None), ("no mires atrás", None), ("abre WhatsApp", None), ("no leas eso", None)])
def test_permisos_frases(d, q):
    assert PA.pide(d) == q


def test_tapa():
    from PIL import Image
    im = Image.new("RGB", (100, 100), (255, 255, 255))
    out, si = PA.tapa(im, [(40, 0, 100, 100, False), (0, 0, 60, 50, True)])
    assert si and out.getpixel((10, 10)) == (0, 0, 0) and out.getpixel((50, 10)) == (255, 255, 255) and out.getpixel((10, 80)) == (255, 255, 255)
    assert PA.tapa(im, [(0, 0, 100, 100, False), (0, 0, 50, 50, True)])[1] is False      # la prohibida está detrás: no se ve


def test_permisos_en_jarvis(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "app_rules", "")
    assert "WhatsApp" in ask("nunca mires mi WhatsApp")[1] and jv.settings["app_rules"] == "WhatsApp = nunca"
    assert jv.SENSITIVE_TITLES.search("WhatsApp") and jv.SENSITIVE_TITLES.search("Mi banco") and not jv.SENSITIVE_TITLES.search("Carta - Word")
    monkeypatch.setattr(jv.skills, "list_windows", lambda: [{"title": "Ana", "proc": "WhatsApp.exe", "hwnd": 1}])
    assert jv.SENSITIVE_TITLES.search("Ana")
    monkeypatch.setattr(jv, "IS_WIN", True)
    monkeypatch.setattr(jv, "pa158_ventanas", lambda: 1 / 0)
    with pytest.raises(PermissionError):
        jv.pa158_tapa(object())
    monkeypatch.setattr(jv, "IS_WIN", False)
    ask("pídeme permiso en cada clic en Excel")
    assert "WhatsApp" in ask("¿qué programas no puedes ver?")[1] and jv.pa158_de("excel") == "pregunta"
    ask("ya puedes ver WhatsApp")
    assert jv.settings["app_rules"] == "Excel = pregunta"


# ---------------------------------------------------------------- números
def test_numeros_orden():
    assert NU.orden("numera los botones", False) == ("on",) and NU.orden("ponle números a la pantalla", False) == ("on",)
    assert NU.orden("clic en el 2", False) is None and NU.orden("dos", False) is None
    for d, n in (("clic en el 2", 2), ("dos", 2), ("el treinta y cuatro", 34), ("pulsa el número 7", 7), ("haz clic en el 12", 12)):
        assert NU.orden(d, True) == ("clic", n), d
    assert NU.orden("doble clic en el 3", True) == ("doble", 3) and NU.orden("clic derecho en el cinco", True) == ("derecho", 5)
    assert NU.orden("escribe Hola, Ana en el 3", True) == ("escribe", "Hola, Ana", 3) and NU.orden("quita los números", True) == ("off",)
    for d in ("abre Word", "qué hora es", "pon música", "clic en Guardar", "abre el archivo"):
        assert NU.orden(d, True) is None, d


def test_numeros_escoge_y_dibuja():
    its = [_it("B", 200, 10), _it("A", 10, 12), _it("A", 10, 12), _it("Fuera", 900, 10), _it("Apagado", 10, 60, activo=False), _it("Fondo", 0, 0, 400, 280)]
    r = NU.escoge(its, (0, 0, 400, 300))
    assert [i["nombre"] for i in r] == ["A", "B"]
    im = NU.dibuja(r, (0, 0, 400, 300))
    assert im.size == (400, 300) and im.getpixel((399, 299))[3] == 0 and im.getpixel((12, 14))[3] > 200
    im, dx, dy = NU.circulo(80, 30, "Imprimir")
    assert im.getpixel((dx + 40, dy + 15))[3] == 0                     # el botón queda a la vista


@pytest.mark.parametrize("d,x", [("¿dónde está el botón de imprimir?", "imprimir"), ("señálame el botón de guardar", "guardar"), ("¿dónde está la opción de márgenes?", "margenes"),
                                 ("dónde está mi archivo de notas", ""), ("dónde está Bogotá", ""), ("pulsa el botón guardar", "")])
def test_donde(d, x):
    assert NU.donde(d) == x


class _Marca:
    def __init__(self):
        self.v = []

    def pon(self, img, x, y):
        self.v.append((img.size, x, y))
        return True

    def quita(self):
        self.v.append("quita")

    def cierra(self):
        pass


class _Back:
    def __init__(self, its):
        self.its, self.hechos, self.n = its, [], 0

    def ventana(self, nombre=""):
        return 7, "Libro1 - Excel"

    def exe(self, h):
        return "EXCEL"

    def protegida(self, h):
        return ""

    def huella(self, h):
        return len(self.hechos)

    def pulsar(self, h, it):
        self.hechos.append(("pulsar", it["nombre"]))

    def escribir(self, h, it, t):
        self.hechos.append(("escribir", it["nombre"], t))
        return t


@pytest.fixture
def numerado(jv, monkeypatch):
    b = _Back([_it("Guardar", 10, 10), _it("Enviar", 100, 10), _it("", 10, 60, 200, 24, "campo"), _it("Pagar ahora", 200, 10)])

    class V:
        def __init__(self):
            self.b, self.area_ = b, (0, 0, 400, 300)
        frente = staticmethod(lambda: b.ventana())
        guarda = staticmethod(lambda h, t: None)
        area = lambda self, h: self.area_                              # noqa: E731
        controles = staticmethod(lambda h: list(b.its))
        adelante = staticmethod(lambda h: True)
        escala = staticmethod(lambda: 1.0)
        pantalla = staticmethod(lambda: (0, 0, 400, 300))
        raton = staticmethod(lambda: (False, (0, 0), False))
    monkeypatch.setitem(jv.mn124, "backend", b)
    jv.nu158.update(vista=V(), marca=_Marca(), on=False, items=[])
    jv.ci158.update(marca=_Marca(), on=False)
    yield b
    jv.nu158_quita()
    jv.ci158_quita()
    time.sleep(0.4)
    jv.nu158.update(vista=None, marca=None)
    jv.ci158.update(marca=None)


def test_numeros_en_jarvis(jv, ask, numerado, monkeypatch):
    monkeypatch.setitem(jv.settings, "app_rules", "")
    pide = []
    monkeypatch.setattr(jv, "request_approval", lambda *a, **k: pide.append((a, k)))
    assert "Numeré 4" in ask("numera los botones")[1] and jv.nu158["on"]
    assert "Guardar" in ask("clic en el 1")[1] and numerado.hechos == [("pulsar", "Guardar")] and jv.nu158["on"]
    ask("escribe Hola en el 4")
    assert numerado.hechos[-1] == ("escribir", "", "Hola")
    ask("clic en el 2")
    assert len(pide) == 1 and len(numerado.hechos) == 2                # Enviar espera el «sí»
    pide[0][1]["on_ok"]()
    assert numerado.hechos[-1] == ("pulsar", "Enviar")
    assert "lo haces tú" in ask("clic en el 3")[1]
    assert "del 1 al 4" in ask("clic en el 9")[1]
    monkeypatch.setitem(jv.settings, "app_rules", "Excel = pregunta")
    ask("clic en el 1")
    assert len(pide) == 2 and numerado.hechos[-1] == ("pulsar", "Enviar")
    jv.nu158["vista"].area_ = (5, 5, 400, 300)                         # moviste la ventana: los números se quitan
    fin = time.time() + 3
    while jv.nu158["on"] and time.time() < fin:
        time.sleep(0.05)
    assert not jv.nu158["on"]


def test_circulo_sin_ia(jv, numerado, monkeypatch):
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: 1 / 0)
    assert "Guardar" in jv.ci158_muestra("guardar") and jv.ci158["on"] and jv.ci158["marca"].v


# ---------------------------------------------------------------- transcribir
def test_transcribe_lee():
    ws = [{"type": "word_info", "text": p, "speaker": s} for p, s in (("hola", "spk:0"), ("buenos", "spk:1"), ("días", "spk:1"), ("bien", "spk:0"))]
    r = {"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "text", "text": "Hola. Buenos días. Bien.", "annotations": ws}]}]}
    assert T1.lee(r) == "Persona 1: Hola.\nPersona 2: Buenos días.\nPersona 1: Bien."
    assert T1.lee({"output_text": "Una sola voz."}) == "Una sola voz."
    with pytest.raises(ValueError):
        T1.lee({"status": "in_progress"})
    assert T1.orden("aprende la palabra Quilichao") == ("pon", ["Quilichao"]) and T1.orden("agrega PIAR y DBA a mis palabras") == ("pon", ["PIAR", "DBA"])
    assert T1.orden("agrega pan a la lista") is None and T1.orden("aprende la palabra del día en inglés y me la explicas con ejemplos de la vida diaria") is None


class _R:
    def __init__(self, h, b):
        self.headers, self.b = h, b

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_transcribe_red(jv, tmp_path, monkeypatch):
    import io
    import urllib.error
    f = tmp_path / "p.mp3"
    f.write_bytes(b"x" * 240000)
    vio = []

    def abre(req, timeout=0):
        vio.append((req.get_method(), req.full_url, req.data))
        u = req.full_url
        if "/upload/" in u and req.data[:1] == b"{":
            return _R({"X-Goog-Upload-URL": "https://generativelanguage.googleapis.com/upload/v1beta/files?upload_id=1"}, b"")
        if "/upload/" in u:
            return _R({}, json.dumps({"file": {"name": "files/abc", "uri": "https://g/files/abc", "state": "ACTIVE"}}).encode())
        if u.endswith("/interactions"):
            b = json.loads(req.data)
            tc = b["generation_config"]["transcription_config"]
            if b["model"] == T1.MODELOS[0]:
                raise urllib.error.HTTPError(u, 404, "x", {}, io.BytesIO(b'{"error":{"message":"model not found"}}'))
            if "custom_vocabulary" in tc:
                raise urllib.error.HTTPError(u, 400, "x", {}, io.BytesIO(b'{"error":{"message":"custom_vocabulary cannot be combined with diarization"}}'))
            return _R({}, json.dumps({"status": "completed", "output_text": "Hola a todos."}).encode())
        return _R({}, b"{}")
    monkeypatch.setitem(jv.t1158, "abre", abre)
    jv.t1158.update(modelo="", sin=0.0, solo_voces=False)
    monkeypatch.setattr(jv, "is_offline", lambda: False)
    monkeypatch.setattr(jv, "_gemini_for_stt", lambda: {"key": "k", "model": "m"})
    monkeypatch.setattr(jv, "media_chunks", lambda src, tmp, secs=300: [str(f)])
    monkeypatch.setitem(jv.settings, "tr_vocab", "Quilichao")
    assert jv.transcribe_media({"ruta": str(f), "nombre": "a"}) == ("Hola a todos.", "Gemini Transcribe", 1)
    assert jv.t1158["modelo"] == T1.MODELOS[1] and jv.t1158["solo_voces"] and vio[-1][0] == "DELETE" and "k" not in vio[-1][1].split("/")
    n = len(vio)
    assert jv.tr158_todo({"ruta": str(f), "local": True}) is None and len(vio) == n      # «solo en mi PC» no sale
    jv.t1158.update(modelo="", sin=0.0, solo_voces=False)


# ---------------------------------------------------------------- internet
WLAN = """    Nombre                 : Wi-Fi
    Estado                 : conectado
    SSID                   : Casa
    AP BSSID               : aa:bb:cc:dd:ee:ff
    Banda                  : 2.4 GHz
    Canal                  : 6
    Velocidad de recepción (Mbps)  : 72.2
    Señal                 : 38%
"""


def test_internet_lee():
    w = RL.lee_wifi(WLAN)
    assert w == {"wifi": True, "red": "Casa", "senal": 38, "canal": 6, "banda": "2.4", "enlace": 72.2}
    assert RL.lee_wifi("Estado : desconectado")["wifi"] is False and RL.lee_wifi("")["senal"] is None
    p = RL.lee_ping("Respuesta desde 1.1.1.1: bytes=32 tiempo=12ms TTL=57\nTiempo de espera agotado\nReply: time<1ms\n    Mínimo = 1ms, Máximo = 12ms, Media = 6ms", 4)
    assert p == {"perdidos": 50, "ms": 12.0, "max": 12.0} and RL.lee_ping("")["ms"] is None


def test_internet_culpa():
    ok = {"wifi": {"wifi": True, "senal": 90, "banda": "5", "enlace": 400}, "router": {"ms": 2, "perdidos": 0, "max": 5}, "internet": {"ms": 20, "perdidos": 0}, "dns": 30, "bajada": 90, "subida": 20, "plan": 100, "usando": 0}

    def c(**k):
        return RL.diagnostica({**ok, **k})["culpa"]
    assert c() == "" and c(wifi={**ok["wifi"], "senal": 38}) == "senal" and c(router={"ms": 80, "perdidos": 20, "max": 400}) == "router"
    assert c(bajada=10) == "proveedor" and c(dns=900) == "dns" and c(usando=60) == "pc" and c(hay=False) == "proveedor"
    assert c(hay=False, router={"ms": None}) == "router" and c(hay=False, router={}, wifi={}) == "senal"
    assert c(router={"ms": None, "perdidos": 100}) == ""                # un router que no contesta el ping no es culpable
    d = {**ok, "bajada": 10}
    assert "10 megas de los 100" in RL.frase(d, RL.diagnostica(d))


@pytest.mark.parametrize("d,q", [
    ("¿por qué está lento el internet?", "diagnostico"), ("el internet está lentísimo", "diagnostico"), ("está muy lento el wifi", "diagnostico"), ("se cae mucho el wifi", "diagnostico"),
    ("por qué va tan lento el internet", "diagnostico"), ("diagnostica el internet", "diagnostico"), ("arregla el internet", "diagnostico"), ("no me cargan las páginas", "diagnostico"),
    ("¿qué tan rápido es mi internet?", "velocidad"), ("mide mi internet", ""), ("busca en internet", ""), ("escribe un ensayo sobre por qué el internet es lento en el campo", ""),
    ("avísame cuando se caiga el internet", "")])
def test_internet_frases(d, q):
    assert RL.pide(d) == q


def test_internet_mide(jv, monkeypatch):
    out = {"netsh": WLAN, "ipconfig": "", "ping": "tiempo=20ms\n" * 10}
    monkeypatch.setattr(jv, "_pu_run", lambda a, timeout=20: out[a[0]])
    monkeypatch.setattr(jv, "_internet_ok", lambda: True)
    monkeypatch.setattr(jv, "speed_test", lambda: {"ok": True, "bajada": 4.0, "subida": 1.0, "ping": 20})
    monkeypatch.setattr(jv, "nm96_note_speed", lambda r: None)
    import nucleo.redlenta158 as R
    monkeypatch.setattr(R, "_rl_usa158", lambda: (0.0, []))
    monkeypatch.setattr(R, "_rl_dns158", lambda: 20.0)
    d = jv.rl158_mide()
    assert d["internet"]["ms"] == 20 and RL.diagnostica(d)["culpa"] == "senal"


def test_no_se_confunde(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "app_rules", "")
    assert RL.pide("¿por qué el celular no abre la página?") == ""
    for d in ("no toques música", "nunca leas mis mensajes en voz alta", "no mires la hora"):
        assert PA.pide(d) is None, d
    assert T1.orden("guarda el nombre de mi mamá es Rosa") is None
    assert "ninguna regla" in ask("ya puedes ver WhatsApp")[1]


def test_automatizacion_con_codigo_de_numeros(jv):
    import flujos as FL
    x = FL.pon({"id": "12345678", "si": {"tipo": "correo"}, "haz": [{"tipo": "avisar", "texto": "a"}]})
    assert FL.busca("12345678") is x or FL.busca("12345678")["id"] == "12345678"
