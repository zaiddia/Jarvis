# -*- coding: utf-8 -*-
"""12.150: si la IA no contesta, responde otra en segundos (antes se esperaban hasta 3 minutos)."""
import http.server
import json
import threading
import time

import pytest

import rapidez


@pytest.fixture
def servidores(jv, monkeypatch):
    """Dos IA de mentira por HTTP de verdad: la primera se queda callada; la segunda contesta."""
    fin, visto, modo = threading.Event(), [], {"abre": False, "todas": False}

    def hace(nombre):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"data": []}')

            def do_POST(self):
                d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                visto.append(nombre)
                if nombre == "mala" or modo["todas"]:
                    if modo["abre"]:
                        self.send_response(200); self.end_headers(); self.wfile.flush()
                    fin.wait(modo.get("tarda", 8))
                    if "tarda" not in modo:
                        return
                self.send_response(200); self.end_headers()
                if d.get("stream") and modo.get("pausa"):
                    for w in ("Hola ", "Hola con pausa."):
                        self.wfile.write(('data: {"choices":[{"delta":{"content":"%s"}}]}\n\n' % w).encode()); self.wfile.flush()
                        time.sleep(modo["pausa"])
                elif d.get("stream"):
                    self.wfile.write(b'data: {"choices":[{"delta":{"content":"Hola desde la otra."}}]}\n\ndata: [DONE]\n\n')
                else:
                    self.wfile.write(b'{"choices":[{"message":{"content":"{}"}}]}')
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        s.daemon_threads = True
        threading.Thread(target=s.serve_forever, daemon=True).start()
        return s
    a, b = hace("mala"), hace("buena")

    def cfg(pid, s):
        return {"ai_provider": pid, "kind": "openai", "base": f"http://127.0.0.1:{s.server_port}/v1", "key": "k", "model": "m",
                "label": pid.title(), "spec": {"group": "cloud"}}
    from nucleo import ia
    monkeypatch.setattr(ia, "WAIT_TALK", 0.6)
    monkeypatch.setattr(ia, "WAIT_ORDER", 0.6)
    monkeypatch.setattr(ia, "WAIT_LAST", 5)
    monkeypatch.setattr(jv, "_ensure_model", lambda c: c)
    monkeypatch.setattr(jv, "c73_backups", lambda c: [cfg("nvidia", b)])
    monkeypatch.setitem(jv.settings, "net_keepalive", True)
    rapidez._stuck.clear()
    from nucleo import cerebro73
    cerebro73.c73["down"].clear()
    yield ia, cfg("groq", a), visto, modo
    fin.set()
    cerebro73.c73["down"].clear()
    rapidez._stuck.clear()
    a.shutdown(); b.shutdown()


@pytest.mark.parametrize("abre", [False, True])          # callada del todo, o abre la conexión y no manda nada
def test_si_no_contesta_responde_otra(servidores, abre):
    ia, cfg, visto, modo = servidores
    modo["abre"] = abre
    t = time.time()
    assert "".join(ia._stream_chunks(cfg, [{"role": "user", "content": "hola"}])) == "Hola desde la otra."
    assert time.time() - t < 3 and visto == ["mala", "buena"]
    visto.clear()                                         # y la siguiente pregunta va directo a la que responde
    t = time.time()
    list(ia._stream_chunks(cfg, [{"role": "user", "content": "hola"}]))
    assert visto == ["buena"] and time.time() - t < 0.5
    assert "Groq se quedó sin contestar 1 vez" in rapidez.stuck_text()


def test_sin_otra_ia_espera_a_la_tuya(servidores, jv, monkeypatch):
    ia, cfg, visto, modo = servidores
    monkeypatch.setattr(jv, "c73_backups", lambda c: [])
    modo["tarda"] = 1.2
    assert "Hola" in "".join(ia._stream_chunks(cfg, [{"role": "user", "content": "hola"}]))
    assert visto == ["mala", "mala"]


def test_una_pausa_a_mitad_no_corta_la_respuesta(servidores):
    ia, cfg, visto, modo = servidores
    modo.update(tarda=0.1, pausa=1.0)
    assert "".join(ia._stream_chunks(cfg, [{"role": "user", "content": "hola"}])) == "Hola Hola con pausa."
    assert visto == ["mala"]


def test_la_que_piensa_a_fondo_no_se_corta(servidores):
    ia, cfg, visto, modo = servidores
    modo["tarda"] = 1.2
    cfg["spec"] = {"group": "cloud", "thinks": True}
    assert "Hola" in "".join(ia._stream_chunks(cfg, [{"role": "user", "content": "hola"}]))
    assert visto == ["mala"]


def test_entender_una_orden_tampoco_se_cuelga(servidores, jv):
    ia, cfg, visto, _ = servidores
    r = ia._sin_colgarse(cfg, lambda c: jv._cloud_chat(c, [{"role": "user", "content": "x"}], True), 0.6)
    assert r == "{}" and visto == ["mala", "buena"]
    assert not getattr(jv._tl, "wait150", 0)


@pytest.mark.parametrize("f", ["¿por qué tardas tanto?", "por qué estás tardando tanto en contestar", "por qué te demoraste", "por qué estás tan lento"])
def test_por_que_tardas(ask, f):
    rapidez._stuck.clear()
    rapidez.stuck("Gemini", 10)
    assert "Gemini se quedó sin contestar 1 vez" in ask(f)[1]
    rapidez._stuck.clear()
