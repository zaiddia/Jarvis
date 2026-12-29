"""12.133: encargarle trabajos a Google Antigravity (aquí, uno de mentira que habla igual que el de verdad)."""
import json
import os
import sys
import textwrap
import time

import pytest

import adjuntos
import antigravity as GR
import aprobaciones
from test_12128 import espera, si
from test_12132 import PLAN, corre, ia, paso  # noqa: F401

FALSO = r'''
import json, os, sys, time
a = sys.argv[1:]
if a[0] == "--version": print("agy version 1.5.20"); sys.exit()
if a[0] == "login": sys.exit(0)
if a[0] == "usage": print(json.dumps({"groups": [{"display_name": "Gemini", "buckets": [{"window": "weekly", "remaining_fraction": 0.42}]}]})); sys.exit()
if "--input-format" in a:
    modo, n = os.environ.get("MODO", ""), 0
    def di(ev, **k): print(json.dumps({"event": ev, "conversation_id": "conv-123456", ev: k}), flush=True)
    di("init", cwd=os.getcwd(), permission_mode="always-proceed" if modo == "abierto" else "request-review")
    for l in sys.stdin:
        x = json.loads(l)["message"]["content"]; n += 1
        open(os.environ["VISTO"], "a", encoding="utf-8").write(json.dumps({"args": a, "cwd": os.getcwd(), "pid": os.getpid(), "txt": x}) + "\n")
        marca = os.environ["VISTO"] + ".cayo"
        if modo == "nunca" or modo == "cae" and n == 2 and not os.path.exists(marca): open(marca, "w").close(); sys.exit(1)
        if modo == "cupo": di("result", status="ERROR", error="Individual quota reached."); continue
        if modo == "lento": time.sleep(30)
        open("index.html", "a", encoding="utf-8").write("<p>más</p>")
        di("result", status="SUCCESS", response=f"Listo {n} ñ.")
    sys.exit()
open(os.environ["VISTO"], "a", encoding="utf-8").write(json.dumps({"args": a, "cwd": os.getcwd(), "env": sorted(os.environ)}) + "\n")
modo = os.environ.get("MODO", "")
def di(ev, **k): print(json.dumps({"event": ev, "conversation_id": "conv-123456", ev: k}), flush=True)
if modo == "nunca": modo = ""
if modo == "auth": di("result", status="ERROR", conversation_id="", error="authentication failed or timed out"); sys.exit(1)
if modo == "cupo": di("result", status="ERROR", error="Individual quota reached. Resets in 3h."); sys.exit(3)
di("init", cwd=os.getcwd(), permission_mode="always-proceed" if modo == "abierto" else "request-review")
if modo == "abierto": time.sleep(30)
di("step_update", step_type="agent_response", state="ACTIVE", text_delta="…")
di("step_update", step_type="tool", state="ACTIVE", tool_name="write_to_file", tool_info={"name": "write_to_file", "parameters": {"TargetFile": "C:\\x\\index.html"}})
if modo == "lento": time.sleep(30)
if modo == "video":
    open("index.html", "w", encoding="utf-8").write(os.environ["PAGINA"]); open("guion.json", "w", encoding="utf-8").write(os.environ["GUION"])
    di("result", status="SUCCESS", response="El video muestra cómo nace un volcán. Como no cuento con una herramienta para generar archivos de video (.mp4), abre index.html."); sys.exit()
open("index.html", "a", encoding="utf-8").write("<h1>Fracciones ½</h1>"); open("juego.bat", "w").write("x")
di("result", status="SUCCESS", response="Hice un juego de fracciones con ñ.", denied_actions=[{"action": "command", "display_name": "RunCommand"}])
'''


@pytest.fixture
def agy(jv, monkeypatch, tmp_path):
    f, v = tmp_path / "agy.py", tmp_path / "visto.txt"
    f.write_text(textwrap.dedent(FALSO), encoding="utf-8")
    monkeypatch.setenv("VISTO", str(v))
    monkeypatch.setenv("PYTHONIOENCODING", "utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "secreta")
    monkeypatch.setitem(jv.gy133, "exe", "agy-de-mentira")
    import nucleo.antigravity133 as M
    pop, run = M.subprocess.Popen, M.subprocess.run

    class SP:
        def __getattr__(self, k):
            return getattr(__import__("subprocess"), k)

        def Popen(self, c, **k):
            return pop([sys.executable, str(f), *c[1:]], **k)

        def run(self, c, **k):
            return run([sys.executable, str(f), *c[1:]], **k)
    monkeypatch.setattr(M, "subprocess", SP())
    antes, d, its = list(aprobaciones.items), aprobaciones._dir, list(adjuntos.items)
    aprobaciones.items[:], adjuntos.items[:] = [], []
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path / "docs"))
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path / "conf"))
    yield lambda: [json.loads(x) for x in v.read_text(encoding="utf-8").splitlines()] if v.exists() else []
    jv.gy133_stop()
    assert espera(lambda: not jv.gy133["on"])
    aprobaciones.items[:], aprobaciones._dir, adjuntos.items[:] = antes, d, its


@pytest.fixture
def avisos(jv, monkeypatch):
    out = []
    monkeypatch.setattr(jv, "notify", lambda t, o="JARVIS": out.append(t))
    return out


@pytest.mark.parametrize("s,o", [("Crea un juego de Fracciones con Antigravity", ("haz", "Crea un juego de Fracciones")), ("Antigravity: haz una página del sistema solar", ("haz", "haz una página del sistema solar")),
                                 ("usa Antigravity para crear una calculadora de notas", ("haz", "crear una calculadora de notas")), ("Antigravity, ponle más colores", ("ajusta", "ponle más colores")),
                                 ("¿Está listo Antigravity?", ("estado",)), ("¿cuánto me queda de Antigravity?", ("cupo",)), ("para Antigravity", ("para",)), ("¿qué es Antigravity?", None), ("instala Antigravity", None),
                                 ("superagente: haz un juego con Antigravity", None), ("haz un quiz de fracciones", None), ("abre Antigravity", None), ("busca noticias de Antigravity", None)])
def test_frases(s, o):
    assert GR.orden(s) == o


def test_un_trabajo_completo_y_un_ajuste(jv, ask, agy, avisos):
    assert "Se lo paso a Antigravity" in ask("crea un juego de fracciones con Antigravity")[1]
    assert espera(lambda: avisos, 20)
    assert "Hice un juego de fracciones con ñ." in avisos[0] and "muéstramelo" in avisos[0] and "se lo negué" in avisos[0]
    v = agy()[0]
    a = v["args"]
    assert a[a.index("--mode") + 1] == "accept-edits" and "--sandbox" in a and not any("skip-permissions" in x for x in a) and "--no-server" not in a
    assert os.path.dirname(v["cwd"]) == os.path.join(os.path.realpath(jv.settings["output_dir"]), "Antigravity") or "Antigravity" in v["cwd"]
    assert "GEMINI_API_KEY" not in v["env"] and "VISTO" in v["env"]
    assert [os.path.basename(x) for x in jv.ar124["hits"]] == ["index.html"]      # el .bat nunca es lo que se abre
    ask("Antigravity, ponle más colores")
    assert espera(lambda: len(avisos) == 2, 20)
    v2 = agy()[1]
    assert v2["cwd"] == v["cwd"] and v2["args"][v2["args"].index("--conversation") + 1] == "conv-123456"


@pytest.mark.parametrize("modo,dice", [("auth", "no has entrado con tu cuenta"), ("cupo", "se acabó tu cupo de Antigravity (Resets in 3h)"), ("abierto", "hacer todo sin preguntar")])
def test_lo_que_puede_salir_mal(jv, agy, monkeypatch, modo, dice):
    monkeypatch.setenv("MODO", modo)
    t = time.time()
    with pytest.raises(ValueError) as e:
        jv.gy133_run("crea una página")
    assert dice.lower() in str(e.value).lower() and time.time() - t < 15 and not jv.gy133["on"]


def test_parar(jv, ask, agy, avisos, monkeypatch):
    monkeypatch.setenv("MODO", "lento")
    ask("crea un juego de fracciones con Antigravity")
    assert espera(lambda: "index.html" in jv.gy133["paso"], 15) and jv.gy133_jobs()[0]["ev"] == "antigravity_parar"
    assert "ya está con un trabajo" in ask("crea otra página con Antigravity")[1]
    ask("para Antigravity")
    assert espera(lambda: avisos, 10) and "Paré Antigravity" in avisos[0]


def test_lo_tuyo_no_va_a_google_sin_permiso(jv, ask, agy, avisos, monkeypatch, tmp_path):
    p = tmp_path / "pagina.html"
    p.write_text("<p>hola</p>")
    adjuntos.items.append({"id": "x", "nombre": "pagina.html", "tipo": "texto", "ruta": str(p), "ext": ".html", "t": time.time(), "bytes": 1, "paginas": 1})
    ask("mejora esta página que subí con Antigravity")
    assert "«pagina.html»" in aprobaciones.pending()[0]["titulo"] and not agy()
    si(jv)
    assert espera(lambda: avisos, 20) and os.path.exists(os.path.join(agy()[0]["cwd"], "pagina.html"))
    monkeypatch.setattr(jv, "privacy_names_in", lambda s: "Zutano" in s)
    ask("crea una página con las notas de Zutano con Antigravity")
    assert "nombres de tus estudiantes" in aprobaciones.pending()[-1]["titulo"] and len(agy()) == 1


def test_estado_cupo_y_sin_instalar(jv, ask, agy, avisos, monkeypatch):
    ask("¿está listo Antigravity?")
    assert espera(lambda: avisos) and avisos[0] == "Antigravity está listo (versión 1.5.20). Te queda: Gemini: 42 % esta semana."
    monkeypatch.setitem(jv.gy133, "exe", None)
    import nucleo.antigravity133 as M
    monkeypatch.setattr(M.GR, "buscar_exe", lambda w: "")
    assert "winget install Google.AntigravityCLI" in ask("crea un juego de sumas con Antigravity")[1]


def test_donde_se_busca_el_programa():
    env = {"LOCALAPPDATA": "/L"}
    b = os.path.join("/L", "agy", "bin", "agy.exe")
    assert GR.buscar_exe(lambda n: None, lambda p: p == b, env, True) == b
    assert GR.buscar_exe(lambda n: os.path.abspath("/x/agy.cmd"), lambda p: False, env, True) == ""      # un .cmd interpretaría lo que se le escribe
    assert GR.buscar_exe(lambda n: os.path.abspath("agy.exe"), lambda p: False, env, True) == ""         # ni uno que esté en la carpeta de Jarvis
    assert "--no-server" in GR.comando("agy", "x", (1, 6, 0)) and "--conversation" not in GR.comando("agy", "x", conversacion="a b; c")


def test_el_superagente_lo_usa_solo_si_lo_pides(jv, ia, agy):      # noqa: F811
    r = corre(jv, ia, "haz una página de fracciones con Antigravity", paso("antigravity", "página de fracciones"), paso("final", "Hice la página."), {"ok": True})
    assert "Hice la página." in r and len(agy()) == 1 and "- antigravity:" in ia.vistos[1] and "Fracciones ½" in ia.vistos[3]      # la revisión leyó el archivo
    corre(jv, ia, "haz una página de fracciones", paso("antigravity", "x"), paso("final", "Nada."))
    assert len(agy()) == 1 and "no pidió usar Antigravity" in ia.vistos[-1] and "- antigravity:" not in ia.vistos[-1]
