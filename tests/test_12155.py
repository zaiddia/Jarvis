"""12.155: la IA se escoge sola, por trabajo, y si una no puede sigue otra. Ollama se simula con un servidor de verdad."""
import http.server
import json
import threading
import time

import pytest

import autoia as AU

GB = 1e9
HTML = "<!DOCTYPE html>\n<html lang=\"es\"><head><title>Pan</title></head><body><h1>Panadería</h1></body></html>"


def _it(n, gb=0.0, tipo="ollama"):
    return {"id": f"{tipo}:{n}", "tipo": tipo, "nombre": n, "gb": gb}


# ---------------------------------------------------------------- lógica
def test_la_local_segun_el_trabajo():
    items = [_it("llama3.2:latest", 2.0), _it("qwen3.5:9b", 5.6), _it("qwen2.5-coder:7b", 4.7), _it("moondream:latest", 1.7),
             _it("llama3.3:70b", 42.0), _it("dolphin-uncensored:8b", 4.7)]
    def uno(t, **k):
        return AU.locales(items, t, 16, **k)[0]["nombre"]
    assert uno("charla") == "llama3.2:latest" and uno("orden") == "llama3.2:latest"
    assert uno("codigo") == "qwen2.5-coder:7b" and uno("largo") == "qwen3.5:9b"
    nombres = [i["nombre"] for i in AU.locales(items, "codigo", 16)]
    assert "moondream:latest" not in nombres and "llama3.3:70b" not in nombres and "dolphin-uncensored:8b" not in nombres
    assert uno("charla", pref="ollama:qwen3.5:9b") == "qwen3.5:9b"                 # la que escogiste manda para conversar
    assert uno("codigo", pref="ollama:qwen3.5:9b") == "qwen2.5-coder:7b"           # pero no para programar
    assert uno("codigo", malas={"ollama:qwen2.5-coder:7b"}) == "qwen3.5:9b"
    assert uno("charla", medidas={"ollama:llama3.2:latest": 3.0, "ollama:qwen3.5:9b": 60.0}) == "qwen3.5:9b"      # con tarjeta gráfica
    assert AU.locales([_it("llama3.3:70b", 42.0)], "charla", 8)                    # si solo hay una, esa


def test_la_de_internet():
    con = {"gemini", "groq", "nvidia", "zai", "deepseek"}
    assert AU.nube("gemini", con)[0] == "gemini"
    assert AU.nube("gemini", con - {"gemini"})[0] == "groq"
    assert "zai" in AU.nube("ollama", con) and "zai" not in AU.nube("ollama", con, con_nombres=True)
    assert AU.nube("nvidia", con, {"nvidia": (12.0, 4)})[0] == "groq"              # la tuya va lentísima
    assert AU.nube("nvidia", con, {"nvidia": (12.0, 1)})[0] == "nvidia"            # una sola vez no cuenta
    assert AU.nube("gemini", {"nvidia", "groq"}, primera="nvidia")[0] == "nvidia"


def test_direccion_memoria_y_causas():
    assert AU.host_ollama("0.0.0.0") == "http://127.0.0.1:11434"
    assert AU.host_ollama("localhost:11500/") == "http://localhost:11500"
    assert AU.host_ollama("http://192.168.1.9:11434") == "http://192.168.1.9:11434"
    assert AU.host_ollama("") == "http://127.0.0.1:11434"
    assert AU.contexto(2000, 220) == (0, 220)
    ctx, pred = AU.contexto(4000, 6000, 16)
    assert ctx >= 7000 and pred == 6000
    ctx, pred = AU.contexto(9000, 9000, 8)
    assert ctx == 8192 and 512 <= pred < 6000
    assert AU.causa_ollama('model "x" not found, try pulling it first', "x")[0] == "model"
    assert AU.causa_ollama("model requires more system memory (9 GiB)", "x")[0] == "mem"
    assert "no está instalado" in AU.causa_ollama("Connection refused", "x", False)[1]
    assert "no arrancó" in AU.causa_ollama("Failed to connect to Ollama", "x", True)[1]


def test_rescata_el_codigo():
    assert AU.rescata_codigo("Claro:\n```html\n" + HTML + "\n```\nListo") == HTML
    assert AU.rescata_codigo("```python\nprint(1)\n```") == "print(1)"
    assert AU.rescata_codigo("no sé") == ""


# ---------------------------------------------------------------- Jarvis entero
class _Oll(http.server.BaseHTTPRequestHandler):
    modelos, pedidos, falla, texto = [], [], {}, "hola"

    def log_message(self, *a):
        pass

    def _j(self, d, code=200):
        b = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._j({"version": "0.14"} if "version" in self.path else {"models": [{"model": m, "name": m} for m in self.modelos]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.pedidos.append(d)
        d["model"] += "" if ":" in d["model"] else ":latest"
        if d["model"] in self.falla:
            return self._j({"error": self.falla[d["model"]]}, 500)
        if d["model"] not in self.modelos:
            return self._j({"error": f'model "{d["model"]}" not found, try pulling it first'}, 404)
        if not d.get("stream"):
            return self._j({"model": d["model"], "message": {"role": "assistant", "content": self.texto}, "done": True, "eval_count": 40, "eval_duration": int(4e9)})
        self.send_response(200)
        self.end_headers()
        for i in range(0, len(self.texto), 40):
            self.wfile.write((json.dumps({"message": {"role": "assistant", "content": self.texto[i:i + 40]}, "done": False}) + "\n").encode())
        self.wfile.write((json.dumps({"message": {"role": "assistant", "content": ""}, "done": True, "eval_count": 200, "eval_duration": int(10e9)}) + "\n").encode())


@pytest.fixture
def ia(jv, monkeypatch):
    """El camino de verdad hasta la IA: la nube se simula en _cloud_chat_go y Ollama con un servidor."""
    import nucleo
    import nucleo.ia
    monkeypatch.setattr(jv, "ai_chat", nucleo.ia.ai_chat)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Oll)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    _Oll.modelos, _Oll.pedidos, _Oll.falla, _Oll.texto = ["llama3.2:latest", "qwen2.5-coder:7b", "qwen3.5:9b"], [], {}, "hola"
    for p in jv.PROVIDERS:
        if f"{p}_api_key" in jv.settings:
            monkeypatch.setitem(jv.settings, f"{p}_api_key", "")
    for k, v in {"ai_auto": True, "ai_provider": "ollama", "ollama_model": "llama3.2", "offline_model": "", "offline_auto": True, "ai_backup_provider": "auto",
                 "ollama_host": f"127.0.0.1:{srv.server_port}", "ai_heavy_provider": "off", "openai_base_url": "", "privacy_local_first": False}.items():
        monkeypatch.setitem(jv.settings, k, v)
    st = {"nube": {}, "log": []}

    def go(cfg, messages, json_mode=False, image_path=None, max_tokens=None):
        r = st["nube"].get(cfg["ai_provider"], "bien")
        st["log"].append(cfg["ai_provider"])
        if r != "bien":
            raise jv.AIError("x", kind=r, why="motivo " + r, raw="")
        return f"soy {cfg['ai_provider']}"
    monkeypatch.setattr(jv, "_cloud_chat_go", go)
    monkeypatch.setattr(jv, "ollama_on_disk", lambda root=None: [(m, s * GB) for m, s in (("llama3.2:latest", 2.0), ("qwen2.5-coder:7b", 4.7), ("qwen3.5:9b", 5.6))
                                                                  if m in _Oll.modelos])
    monkeypatch.setattr(jv, "motor_ready", lambda: False)
    monkeypatch.setattr(jv, "_mt_alive", lambda: False)
    monkeypatch.setattr(jv, "net_recheck", lambda: False)
    monkeypatch.setattr(jv, "net_preflight", lambda: False)
    monkeypatch.setattr(jv, "bat_on_battery", lambda: False)
    monkeypatch.setattr(jv, "fast_model", lambda: "")
    monkeypatch.setattr(jv, "_try_other_models", lambda cfg, fn, err, tries=2: (_ for _ in ()).throw(err))
    monkeypatch.setattr(nucleo.auto155, "_ram155", lambda: 16.0)
    monkeypatch.setitem(jv._il, "alive_at", 0.0)
    antes = dict(jv.net), dict(jv.ia125)
    jv.net.update(offline=False, local_model="", local_at=time.time())

    def limpia():
        for k in ("down", "why", "n"):
            jv.c73[k].clear()
        jv.au155.update(mal={}, seg={}, tps={}, items=[], items_t=0.0, dicho="", uso=0, nombres=[])
    limpia()

    def llave(*ps):
        for p in ps:
            monkeypatch.setitem(jv.settings, f"{p}_api_key", "k")
            monkeypatch.setitem(jv.settings, f"{p}_model", f"{p}-m")
    st["llave"] = llave
    yield st
    limpia()
    jv.net.update(antes[0])
    jv.ia125.update(antes[1])
    srv.shutdown()
    srv.server_close()


M = [{"role": "user", "content": "hola"}]


def test_con_internet_la_que_tenga_cupo(jv, ia, monkeypatch):
    ia["llave"]("gemini", "groq", "mistral")
    assert jv.ai_chat(M) == "soy gemini"                             # tenías Ollama elegido, pero hay internet y clave
    ia["nube"].update(gemini="quota", groq="key")                   # una sin cupo y otra con la clave mala
    assert jv.ai_chat(M) == "soy mistral"
    jv.ai_chat(M)
    ia["log"].clear()
    assert jv.ai_chat(M) == "soy mistral" and ia["log"] == ["mistral"]             # directo, sin volver a probar las que fallaron
    ia["nube"]["mistral"] = "server"
    assert jv.ai_chat(M) == "hola" and _Oll.pedidos[-1]["model"] == "llama3.2:latest"      # ninguna de internet: la del equipo
    ia["nube"].clear()
    monkeypatch.setattr(jv, "check_ai", lambda *a, **k: True)
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    jv.apply_settings({"gemini_api_key": "otra"})                   # pones una clave nueva: se prueba ya
    assert jv.ai_chat(M) == "soy gemini"


def test_la_elegida_primero_y_sin_cupo_descansa_mas(jv, ia):
    ia["llave"]("gemini", "groq")
    jv.settings["ai_provider"] = "groq"
    assert jv.ai_chat(M) == "soy groq"
    c = {"ai_provider": "groq", "kind": "openai", "spec": {}}
    t = []
    for _ in range(3):
        jv.c73_mark(c, "quota")
        t.append(jv.c73["down"]["groq"] - time.time())
    assert t[0] < 130 < t[1] < 1000 < t[2]
    jv.c73_ok(c)
    assert not jv.c73_is_down("groq")


def test_sin_internet_por_trabajo_y_sin_quedarse_parado(jv, ia, monkeypatch):
    ia["llave"]("gemini")
    jv.net["offline"] = True
    assert jv.ai_chat(M) == "hola" and _Oll.pedidos[-1]["model"] == "llama3.2:latest" and not ia["log"]
    monkeypatch.setattr(jv._tl, "task", "code", raising=False)
    jv.ai_chat(M, max_tokens=6000)
    p = _Oll.pedidos[-1]
    assert p["model"] == "qwen2.5-coder:7b" and p["stream"] and p["options"]["num_ctx"] >= 6064 and p["options"]["num_predict"] == 6000
    _Oll.falla["qwen2.5-coder:7b"] = "model requires more system memory (9.0 GiB) than is available"
    assert jv.ai_chat(M, max_tokens=6000) == "hola" and _Oll.pedidos[-1]["model"] == "qwen3.5:9b"
    assert jv.settings["ollama_model"] == "llama3.2" and jv.settings["ai_provider"] == "ollama"       # tus ajustes no cambian


def test_modelo_elegido_que_no_esta(jv, ia):
    _Oll.modelos = ["qwen3.5:9b"]                                    # el de fábrica (llama3.2) nunca se descargó
    assert jv.ai_chat(M) == "hola" and _Oll.pedidos[-1]["model"] == "qwen3.5:9b"
    assert jv.check_ai() and jv.state["ai"] == "ok"
    jv.state["ai"] = "unknown"


def test_ninguna_puede_dice_por_que(jv, ia, monkeypatch):
    ia["llave"]("gemini")
    ia["nube"]["gemini"] = "quota"
    monkeypatch.setitem(jv.settings, "ollama_host", "http://127.0.0.1:9")
    monkeypatch.setattr(jv, "_ollama_exe", lambda: "")
    with pytest.raises(jv.AIError) as e:
        jv.ai_chat(M)
    r = jv.ai_error_reply(e.value)
    assert "Gemini" in r and "sin cuota" in r and "Ollama no está instalado" in r


def test_apagado_respeta_la_tuya(jv, ia):
    ia["llave"]("gemini")
    jv.settings["ai_auto"] = False
    assert jv.ai_chat(M) == "hola" and not ia["log"]
    jv.settings["ai_auto"] = True
    assert jv.ai_chat(M) == "soy gemini"


def test_pagina_web_con_la_ia_del_equipo(jv, ia, tmp_path, monkeypatch):
    """Lo que fallaba: sin internet, «crea una página web»."""
    jv.net["offline"] = True
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    _Oll.texto = "```html\n" + HTML + "\n```"                         # una IA pequeña no respeta el formato pedido
    g = jv.code_generate("crea una página web de una panadería", "HTML")
    assert g["codigo"] == HTML and open(g["ruta"], encoding="utf-8").read() == HTML and not g["errores"]
    assert _Oll.pedidos[-1]["model"] == "qwen2.5-coder:7b" and "Sé compacto" in _Oll.pedidos[-1]["messages"][-1]["content"]


def test_en_voz_sigue_otra(jv, ia, monkeypatch):
    ia["llave"]("gemini", "groq")
    import nucleo.ia
    dicho = []
    monkeypatch.setattr(jv, "answer_question_streaming", nucleo.ia.answer_question_streaming)
    monkeypatch.setattr(jv, "ask_ai", nucleo.ia.ask_ai)

    def stream(cfg, msgs, image_path=None):
        if cfg["ai_provider"] == "gemini":
            raise jv.AIError("x", kind="key", why="clave mala")
        return iter(["Soy ", cfg["ai_provider"], "."])
    monkeypatch.setattr(jv, "_cloud_stream_go", stream)
    monkeypatch.setattr(jv, "speak", lambda t, *a, **k: dicho.append(t))
    monkeypatch.setattr(jv, "rc_get", lambda q: "")
    monkeypatch.setattr(jv, "rc_put", lambda *a: None)
    assert jv.answer_question_streaming("¿qué es un volcán marciano?") is True
    assert "groq" in " ".join(dicho)
    ia["nube"].update(gemini="key", groq="quota")
    jv.net["offline"] = True
    dicho.clear()
    jv.answer_question_streaming("¿qué es un volcán marciano?")
    assert "hola" in " ".join(dicho)


def test_ordenes_de_pagina_web(jv, ask, monkeypatch):
    hechas = []
    monkeypatch.setattr(jv, "_cd_gen_job", lambda d, l: hechas.append((d, l)))
    for f in ("crea una página web de una panadería", "hazme una página web para mi colegio", "diséñame un sitio web de turismo en Cali",
              "haz un juego en html de memoria", "quiero una página web moderna para vender arepas", "¿puedes crear una página web de mi emprendimiento?"):
        hechas.clear()
        ask(f)
        assert hechas and hechas[0][1] == "HTML", f
    hechas.clear()
    assert "¿De qué" in ask("crea una página web")[1] and not hechas
    ask("de una veterinaria")
    assert hechas and "veterinaria" in hechas[0][0]
    hechas.clear()
    ask("abre la página web del colegio")
    assert not hechas


def test_por_voz_y_en_el_hud(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "ai_auto", True)
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setattr(jv, "check_ai", lambda *a, **k: None)
    ask("no cambies más de IA")
    assert jv.settings["ai_auto"] is False
    for f in ("elige tú la IA", "escoge tú la inteligencia artificial", "activa la IA automática"):
        jv.settings["ai_auto"] = False
        ask(f)
        assert jv.settings["ai_auto"] is True, f
    assert "para programar" in ask("¿qué IA usas para cada cosa?")[1]
    assert jv.ai_choices()["auto"] is True


def test_ollama_en_otra_carpeta(jv, tmp_path, monkeypatch):
    import nucleo.auto155 as A
    exe = tmp_path / ("ollama.exe" if jv.IS_WIN else "ollama")
    exe.write_text("x")
    monkeypatch.setattr(A, "_registro155", lambda: [str(tmp_path)])
    monkeypatch.setattr(A.J, "IS_WIN", True, raising=False)
    (tmp_path / "ollama.exe").write_text("x")
    monkeypatch.setitem(jv.au155, "exe", "")
    monkeypatch.setitem(jv.au155, "exe_t", 0.0)
    assert jv.ollama_busca155() == str(tmp_path / "ollama.exe")


def test_motor_largo_y_espacio(jv, ia, monkeypatch):
    """La IA integrada: más contexto si el trabajo lo pide, y la respuesta por partes."""
    parado = []
    monkeypatch.setattr(jv, "motor_stop", lambda: parado.append(1))
    monkeypatch.setitem(jv.engine, "ctx", 4096)
    monkeypatch.setitem(jv.engine, "ctx_min", 0)
    cfg = dict(jv._ai_cfg({"ai_provider": "motor"}))
    jv.au155["uso"] = 1
    assert jv.motor155_prepara(cfg, M, 6000) == 6000 and jv.engine["ctx_min"] >= 6064 and parado
    jv.au155["uso"] = 2                                               # otra tarea la está usando: no se apaga
    parado.clear()
    monkeypatch.setitem(jv.engine, "ctx", 4096)
    assert jv.motor155_prepara(cfg, M, 6000) < 4096 and not parado
    monkeypatch.setattr(jv, "_post", lambda *a, **k: "r")
    monkeypatch.setattr(jv, "_sse_lines", lambda r: iter(json.dumps({"choices": [{"delta": {"content": x}}]}) for x in ("uno ", "dos")))
    assert jv.motor155_largo(cfg, M, False, 6000) == "uno dos"
