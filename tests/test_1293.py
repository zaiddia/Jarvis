"""Pruebas de la 12.93: conexión lista con la IA, hablar desde la primera coma y arranque más liviano."""
import importlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


class _H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    conns = []

    def setup(self):
        super().setup()
        _H.conns.append(self.client_address)

    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n)
        if self.path.startswith("/err"):
            out = b'{"error":{"message":"bad key"}}'
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
            return
        if self.path.startswith("/sse"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for part in (b'data: {"t":"Hola"}\n\n', b'data: {"t":" profe"}\n\n', b"data: [DONE]\n\n"):
                self.wfile.write(b"%x\r\n%s\r\n" % (len(part), part))
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
            return
        out = json.dumps({"eco": json.loads(body or b"{}"), "path": self.path}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


@pytest.fixture()
def srv(monkeypatch):
    for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(k, raising=False)
    _H.conns = []
    s = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()
    s.server_close()


def _cx():
    M = importlib.import_module("nucleo.conexion93")
    with M.cx93["lock"]:
        for lst in M.cx93["idle"].values():
            for _, c in lst:
                c.close()
        M.cx93["idle"].clear()
    return M


def test_reutiliza_la_conexion(jv, srv):
    M = _cx()
    a = jv._http("POST", srv + "/v1/chat", {"Authorization": "Bearer x"}, {"q": 1})
    b = jv._http("POST", srv + "/v1/chat?x=2", None, {"q": 2})
    assert a["eco"] == {"q": 1} and b["eco"] == {"q": 2} and b["path"] == "/v1/chat?x=2"
    assert len(_H.conns) == 1                                   # una sola conexión para las dos preguntas
    assert M.cx93["stats"]["reusadas"] >= 1


def test_si_el_servidor_la_cerro_abre_otra(jv, srv):
    M = _cx()
    jv._http("POST", srv + "/a", None, {})
    with M.cx93["lock"]:                                        # el servidor cerró la conexión guardada
        for lst in M.cx93["idle"].values():
            for _, c in lst:
                c.sock.close()
    assert jv._http("POST", srv + "/b", None, {"ok": 1})["eco"] == {"ok": 1}


def test_respuesta_por_partes_y_errores(jv, srv):
    _cx()
    resp = jv._http("POST", srv + "/sse", None, {}, stream=True)
    got = [json.loads(c)["t"] for c in jv._sse_lines(resp)]
    assert got == ["Hola", " profe"]
    assert jv._http("POST", srv + "/x", None, {"y": 1})["eco"] == {"y": 1}
    assert len(_H.conns) == 1                                   # también se reutiliza después de leer por partes
    with pytest.raises(jv.AIError) as e:
        jv._http("POST", srv + "/err", None, {})
    assert e.value.code == 401


def test_con_proxy_o_apagado_usa_el_camino_de_siempre(jv, srv, monkeypatch):
    M = _cx()
    monkeypatch.setenv("http_proxy", "http://10.0.0.1:3128")
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.delenv("NO_PROXY", raising=False)
    assert M.cx_open("POST", "http://api.ejemplo.invalid/a", {}, b"{}", 5) is None   # con proxy: urllib
    monkeypatch.delenv("http_proxy")
    monkeypatch.setitem(jv.settings, "net_keepalive", False)
    assert M.cx_open("POST", srv + "/a", {}, b"{}", 5) is None


def test_al_oir_jarvis_se_abre_la_conexion(jv, srv, monkeypatch):
    M = _cx()
    real_url = M.cx_ai_url
    monkeypatch.setattr(M, "cx_ai_url", lambda cfg=None: srv + "/v1")
    M.cx_on_mode("awaiting")
    for _ in range(50):
        if M.cx93["idle"] and _H.conns:
            break
        time.sleep(.02)
    assert len(_H.conns) == 1 and not M.cx_warm(srv)          # ya está abierta: no abre otra
    jv._http("POST", srv + "/v1/chat", None, {})
    assert len(_H.conns) == 1                                   # la pregunta usó la que se abrió al oír «Jarvis»
    M.cx_on_mode("speaking")                                    # en otros estados no hace nada
    assert real_url({"kind": "ollama"}) is None
    assert real_url({"kind": "openai", "base": "https://api.x.com/v1"}) == "https://api.x.com/v1"
    assert real_url({"kind": "gemini"}) == jv.GEMINI_BASE


def test_habla_desde_la_primera_coma_con_la_ia_de_internet(jv, monkeypatch):
    import nucleo.ia as IA
    said = []
    long_first = ("Las fracciones equivalentes representan la misma cantidad aunque se escriban distinto, "
                  "como un medio y dos cuartos. Listo.")
    monkeypatch.setattr(jv, "_stream_chunks", lambda cfg, msgs: iter([long_first[i:i + 12] for i in range(0, len(long_first), 12)]))
    monkeypatch.setattr(jv, "speak", lambda t, *a, **k: said.append(t))
    monkeypatch.setattr(jv, "_is_local_ai", lambda cfg=None: False)
    monkeypatch.setattr(jv, "save_memory", lambda: None)
    monkeypatch.setattr(jv, "rc_put", lambda *a: None)
    IA.answer_question_streaming("qué son fracciones equivalentes")
    assert said and said[0].endswith("distinto,")              # no esperó al punto: arrancó en la primera coma
    assert "".join(said).replace(" ", "") .startswith("Lasfracciones")


def test_lo_pesado_se_carga_al_usarse():
    import perezoso
    p = perezoso.lazy("json", "dumps")
    assert isinstance(p, perezoso.Lazy) and "json" in perezoso.pending()
    assert p({"a": 1}) == '{"a": 1}' and "json" not in perezoso.pending()
    assert perezoso.lazy("no_existe_esta_libreria_xyz") is None   # no instalada: None, como antes

    class Owner:
        pass
    o = Owner()
    o.m = perezoso.lazy("textwrap", owner=o, gname="m")
    assert o.m.dedent("  a") == "a"
    import textwrap
    assert o.m is textwrap                                      # al cargarse, queda la real en su lugar


def test_jarvis_abre_sin_lo_pesado():
    """Abrir Jarvis no carga la visión por computador, PDF, Word ni el cliente de la IA local."""
    import subprocess
    import sys
    code = ("import sys, jarvis; bad=[m for m in ('cv2','pyscreeze','pypdf','docx','ollama') if m in sys.modules]; "
            "open(sys.argv[1],'w').write(','.join(bad))")
    import os
    import tempfile
    out = os.path.join(tempfile.mkdtemp(), "mods.txt")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    subprocess.run([sys.executable, "-c", code, out], cwd=root, timeout=240, capture_output=True)
    with open(out) as fh:
        assert fh.read() == ""
