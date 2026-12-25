"""Pruebas de la 12.122: Gemini 4 Live de prueba, con la estable de respaldo, y la comparación con el mismo audio.
Se usa un servidor WebSocket de mentira que habla el protocolo de Gemini Live."""
import array
import base64
import json
import threading
import time

import pytest

import envivo

VOZ = array.array("h", [9000, -9000] * 4000).tobytes()          # 0,5 s «hablando»
SIL = b"\x00" * 32000                                             # 1 s de silencio
AUDIO = {"serverContent": {"modelTurn": {"parts": [{"inlineData": {"data": base64.b64encode(b"\1\0" * 100).decode()}}]}}}


class Servidor:
    """guion(modelo, enviar, recibir, cerrar) atiende cada conexión después de la configuración."""

    def __init__(self, guion):
        from websockets.sync.server import serve
        self.setups = []

        def atender(ws):
            setup = json.loads(ws.recv())["setup"]
            self.setups.append(setup)
            try:
                guion(setup["model"].split("/")[-1], lambda m: ws.send(json.dumps(m)), lambda: json.loads(ws.recv()), ws.close)
            except Exception:
                pass
        self.srv = serve(atender, "127.0.0.1", 0)
        self.url = f"ws://127.0.0.1:{self.srv.socket.getsockname()[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


@pytest.fixture
def servidor():
    abiertos = []

    def crear(guion):
        s = Servidor(guion)
        abiertos.append(s)
        return s
    yield crear
    for s in abiertos:
        s.srv.shutdown()


@pytest.fixture(autouse=True)
def limpio(jv, monkeypatch):
    guardado = {}
    monkeypatch.setitem(jv.settings, "live_version", "estable")
    monkeypatch.setitem(jv.v4, "pause", 0.0)
    monkeypatch.setattr(jv, "_live_load", lambda: dict(guardado))
    monkeypatch.setattr(jv, "_live_save", lambda **k: guardado.update(k))
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    return guardado


def _modelos(jv):
    return [a[0] for a in jv._live_attempts()]


def test_la_estable_sigue_igual_y_la_nueva_gana_a_la_recordada(jv, monkeypatch, limpio):
    limpio["combo"] = ["gemini-3.8-live", "flat", 0]
    assert "gemini-4-live" not in _modelos(jv) and jv._live_attempts()[0][1] == "flat|0"
    assert all("thinkingConfig" not in json.dumps(a[2]) for a in jv._live_attempts())
    monkeypatch.setitem(jv.settings, "live_version", "nueva")
    at = jv._live_attempts()
    assert at[0][0] == "gemini-live-1" and "gemini-3.8-live" in _modelos(jv)     # 12.126: antes de la 4
    at = [a for a in at if a[0] != "gemini-live-1"]
    assert at[0][0] == "gemini-4-live"
    assert at[0][2]["setup"]["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "HIGH"}
    assert [a[1] for a in at if a[0] == "gemini-3.8-live"][0] == "flat|0"      # el respaldo recuerda lo que le funcionó
    assert "NON_BLOCKING" not in json.dumps(at[0][2])


def test_sin_cuota_en_la_nueva_va_la_estable(jv, monkeypatch, servidor):
    def guion(modelo, enviar, recibir, cerrar):
        if modelo in ("gemini-live-1", "gemini-4-live"):
            return cerrar(1011, "You exceeded your current quota")
        enviar({"setupComplete": {}})
        recibir()
    s = servidor(guion)
    monkeypatch.setattr(jv, "LIVE_URL", s.url)
    monkeypatch.setattr(jv, "_live_key", lambda p: "k")
    monkeypatch.setitem(jv.settings, "live_version", "nueva")
    sess, model = jv._live_open("gemini")
    sess.close()
    assert model == "gemini-3.8-live" and len(s.setups) == 3       # sin insistir con la que no tiene cuota
    assert not jv.v4_on() and _modelos(jv)[0] == "gemini-3.8-live"  # 15 minutos sin reintentarla
    jv.v4.update(pausas={}, cuotas={})
    assert jv.v4_on()
    for m in ("gemini-live-1", "gemini-4-live"):
        jv.v4_after_close(m, "Resource exhausted: quota")
    assert not jv.v4_on()


def test_si_ninguna_tiene_cuota_lo_dice(servidor):
    s = servidor(lambda m, e, r, cerrar: cerrar(1011, "quota exceeded"))
    with pytest.raises(envivo.LiveError) as e:
        envivo.LiveSession("k", url=s.url).start([(m, "nested", envivo.build_setup(m, "Charon", "x", [])) for m in ("a", "b")])
    assert e.value.kind == "quota"


def test_no_cuelga_mientras_sigue_trabajando(jv, monkeypatch):
    orden = []
    ses = envivo.LiveSession("k", on_status=lambda s: orden.append(s), on_turn_complete=lambda: orden.append("fin"))
    ses._dispatch({"serverContent": {"turnComplete": True, "interactionStatus": "IN_PROGRESS"}})
    assert orden == ["IN_PROGRESS", "fin"]
    cerrada = threading.Event()

    class S:
        closed = cerrada
    paro = []
    monkeypatch.setattr(jv, "live_stop", lambda r: (paro.append(r), cerrada.set()))
    monkeypatch.setitem(jv.settings, "live_idle", 5)
    for k, v in {"player": None, "ending": False, "last": time.time() - 60, "started": time.time(), "busy_until": 0.0}.items():
        monkeypatch.setitem(jv.live, k, v)
    jv._live_on_status("IN_PROGRESS")
    th = threading.Thread(target=jv._live_watchdog, args=(S,), daemon=True)
    th.start()
    time.sleep(1.0)
    assert not paro                                                  # 60 s callado, pero trabajando
    jv._live_on_status("IDLE")
    th.join(3)
    assert paro and "sin hablar" in paro[0]


def _atiende(jv, habla_la_orden=False):
    """Oye hasta que terminas de hablar; pide la orden, espera la respuesta y la cuenta con voz."""
    def guion(modelo, enviar, recibir, cerrar):
        enviar({"setupComplete": {}})
        oido = False
        while True:
            pcm = base64.b64decode(recibir()["realtimeInput"]["audio"]["data"])
            if any(pcm):
                oido = True
            elif oido:
                break
        if modelo == "gemini-4-live":
            enviar(AUDIO)
            enviar({"serverContent": {"turnComplete": True, "interactionStatus": "IN_PROGRESS",
                                      "outputTranscription": {"text": "Ya lo reviso. "}}})
            if habla_la_orden:
                enviar({"serverContent": {"outputTranscription": {"text": "ejecutar_orden sube el volumen"}}})
                enviar({"serverContent": {"turnComplete": True, "interactionStatus": "IDLE"}})
                time.sleep(1)
                return
        enviar({"toolCall": {"functionCalls": [{"id": "1", "name": "ejecutar_orden", "args": {"orden": "sube el volumen"}}]}})
        while "toolResponse" not in recibir():
            pass
        enviar(AUDIO)
        enviar({"serverContent": {"turnComplete": True, "interactionStatus": "IDLE", "outputTranscription": {"text": "Listo."}}})
        time.sleep(1)
    return guion


@pytest.mark.parametrize("modelo", ["gemini-3.8-live", "gemini-4-live"])
def test_mide_una_orden_sin_ejecutarla(jv, monkeypatch, servidor, modelo):
    monkeypatch.setattr(jv, "live_run_order", lambda o: pytest.fail("la comparación no ejecuta nada"))
    s = servidor(_atiende(jv))
    r = jv.v4_ask(modelo, jv.V4_PHRASES[5], VOZ, "k", url=s.url, limit=6, pace=0.01)
    assert r["ok"], r
    assert r["ordenes"] == ["sube el volumen"] and r["s"] is not None and "Listo" in r["texto"]


def test_detecta_la_orden_dicha_en_voz_alta(jv, servidor):
    s = servidor(_atiende(jv, habla_la_orden=True))
    r = jv.v4_ask("gemini-4-live", jv.V4_PHRASES[5], VOZ, "k", url=s.url, limit=6, pace=0.01)
    assert not r["ok"] and "voz alta" in r["motivo"]


def test_grabar_comparar_y_recomendar(jv, monkeypatch):
    monkeypatch.setattr(jv, "_live_key", lambda p: "k")
    monkeypatch.setattr(jv, "_ws_installed", lambda: True)
    monkeypatch.setitem(jv.state, "mic", "on")
    monkeypatch.setitem(jv.settings, "mic_enabled", True)
    trabajos = []
    monkeypatch.setattr(jv, "start_job", lambda n, fn, k=None: trabajos.append(fn))
    r = jv.handle_live4({"action": "empezar"})
    assert r["ok"] and r["fase"] == "grabando" and jv.v4_recording()
    for i in range(10):
        assert jv.cmp4["i"] == i
        jv.v4_rec_feed(b"\x00" * 8000, 0.0)
        for _ in range(3):
            jv.v4_rec_feed(VOZ[:8000], 0.3)
        for _ in range(4):
            jv.v4_rec_feed(b"\x00" * 8000, 0.0)
    assert not jv.v4_recording() and len(trabajos) == 1
    import nucleo.vivo4 as V
    vistos = []

    def ask(model, ph, pcm, key, **k):
        vistos.append((model, pcm))
        return {"ordenes": [], "texto": "", "audio": True, "s": 0.4 if "4-live" in model else 1.2, "silencio": 1.0, "error": "", "ok": True, "motivo": ""}
    monkeypatch.setattr(V, "v4_ask", ask)
    trabajos[0]()
    res = jv.cmp4["resultados"]
    assert res["recomienda"] and "10 de 10" in res["texto"] and len(vistos) == 20
    assert all(vistos[i][1] == vistos[i + 1][1] for i in range(0, 20, 2))        # el mismo audio a las dos
    assert not V._clips and not jv.cmp4["on"]                                    # la grabación se borra
    assert jv.settings["live_version"] == "estable"                              # nunca cambia sin tu clic
    jv.handle_live4({"action": "usar", "version": "nueva"})
    assert jv.settings["live_version"] == "nueva"


def test_veredicto_y_recorte(jv):
    b = {"aciertos": 9, "total": 10, "s": 1.2, "silencio": 2.0}
    assert jv.v4_verdict(b, dict(b, s=0.4))[0]
    assert not jv.v4_verdict(b, dict(b, aciertos=8))[0] and not jv.v4_verdict(b, dict(b, silencio=9.0))[0]
    assert not jv.v4_verdict(dict(b, aciertos=0), dict(b, aciertos=0))[0]
    assert len(jv.v4_trim(VOZ + SIL)) <= len(VOZ) + 32000 * 0.3


def test_por_voz(jv):
    for frase, v in (("usa la voz en vivo nueva", "nueva"), ("vuelve a la voz en vivo estable", "estable")):
        assert jv.vivo4_voice(frase, frase) and jv.settings["live_version"] == v
    assert not jv.vivo4_voice("pon la radio en vivo", "pon la radio en vivo")
