"""Pruebas de la 12.104: cuentas exactas con código, agente de pasos y consejo de IA."""
import json

import pytest

import agentico as AG
import calcexacto as CX


# ─────────────────────────────────────────────── cuentas exactas: lógica pura
@pytest.mark.parametrize("q,si", [
    ("¿cuántos números primos hay menores que 10000?", True),
    ("¿cuál es la desviación estándar de 3, 7, 8, 12 y 15?", True),
    ("si invierto 5 millones al 1% mensual cuánto tengo en 3 años", True),
    ("resuelve x^2-5x+6=0", True),
    ("¿qué es un número primo?", False),
    ("¿quién ganó el partido de anoche?", False),
    ("pon una alarma a las 5", False),
])
def test_cuando_calcular(q, si):
    assert CX.calc_needed(q) == si


@pytest.mark.parametrize("code", [
    "print(().__class__)", "import os\nprint(1)", "import sympy as sp\nprint(sp.sympify('1'))", "print(open('x').read())",
    "print(eval('1'))", "from sympy import lambdify\nprint(1)", "class A: pass\nprint(1)", "print(2**10000000)",
    "def f():\n    global x\nprint(1)", "x = 1", "with x: pass\nprint(1)", "print(getattr(1, 'real'))", "from math import *\nprint(1)",
])
def test_revisor_bloquea(code):
    with pytest.raises(ValueError):
        CX.check(code)


def test_revisor_deja_cuentas():
    for code in ("from sympy import primepi\nprint(primepi(9999))", "import statistics as st\nprint(st.stdev([3, 7, 8]))",
                 "import sympy as sp\nx = sp.symbols('x')\nprint(sp.solve(x**2 - 5*x + 6, x))",
                 "t = sum(1 for n in range(2, 100) if all(n % d for d in range(2, n)))\nprint('Primos:', t)"):
        assert CX.check(code)
    assert CX.parse_code({"codigo": "```python\nprint(1)\n```", "que_calcula": "uno"}) == ("print(1)", "uno")
    assert CX.parse_code("x") == ("", "")


def test_corre_aparte_y_exacto(jv):
    out, err = jv.cx104_run("from sympy import primepi\nprint('Primos menores que 10000:', primepi(9999))")
    assert err == "" and "1229" in out
    out, err = jv.cx104_run("import statistics as st\nprint(round(st.stdev([3, 7, 8, 12, 15]), 4))")
    assert out.strip() == "4.6368"
    out, err = jv.cx104_run("import sympy as sp\nprint(sp.solve('x**2-1'))")   # el lector de texto de SymPy está apagado
    assert "no lee texto" in err


def test_se_detiene_si_tarda(jv, monkeypatch):
    monkeypatch.setattr(CX, "TIMEOUT", 2)
    out, err = jv.cx104_run("while True:\n    pass\nprint(1)")
    assert "tardó demasiado" in err


def test_calcula_y_corrige(jv, monkeypatch):
    progs = iter([json.dumps({"codigo": "print(1/0)", "que_calcula": "x"}),
                  json.dumps({"codigo": "print('Resultado:', 7*6)", "que_calcula": "producto"})])
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: next(progs))
    out, code, what = jv.cx104_compute("cuánto es 7 por 6 calcula")
    assert out == "Resultado: 42" and what == "producto"
    assert jv.cx104["last"]["codigo"] == "print('Resultado:', 7*6)"


def test_datos_exactos_en_la_respuesta(jv, monkeypatch):
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps({"codigo": "from sympy import primepi\nprint('Primos:', primepi(9999))",
                                                                   "que_calcula": "primos"}))
    block = jv.c71_facts("¿cuántos números primos hay menores que 10000?")
    assert "DATOS EXACTOS" in block and "1229" in block
    assert jv.c71_facts("¿qué es un número primo?") == ""


def test_muestra_el_codigo(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.cx104, "last", {"pregunta": "x", "codigo": "print(42)", "salida": "42", "t": __import__("time").time()})
    who, msg = ask("¿cómo lo calculaste?")
    assert "print(42)" in msg


# ─────────────────────────────────────────────── agente de pasos
@pytest.mark.parametrize("frase,si", [
    ("busca a cuánto está el dólar, calcula cuánto son 300 dólares y anótalo en mis gastos", True),
    ("averigua el precio de la gasolina en Cali y con eso calcula cuánto me cuestan 12 galones", True),
    ("por pasos: busca la población de Cali y la de Medellín y compara", True),
    ("pon un temporizador de 10 minutos, abre la pizarra y muéstrales el QR", False),
    ("busca recetas de arroz con coco", False),
    ("anótalo", False),
    ("escríbeme un cuento de piratas y guárdalo en word", False),
    ("recuerdas lo que te dije, búscalo y anótalo", False),
])
def test_cuando_es_por_pasos(frase, si):
    assert AG.agent_wanted(frase) == si


def test_pasos_validos():
    assert AG.parse_step({"paso": "busco", "herramienta": "Buscar", "entrada": "dólar hoy"})["herramienta"] == "buscar"
    assert AG.parse_step({"herramienta": "borrar", "entrada": "x"}) is None
    assert AG.parse_step({"herramienta": "final", "entrada": ""}) is None
    m = AG.agent_messages("meta", [({"paso": "p", "herramienta": "buscar", "entrada": "q"}, "res")])
    assert m[-1]["content"].startswith("Resultado: res")


@pytest.fixture()
def sync(jv, monkeypatch):
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())
    monkeypatch.setitem(jv.state, "ai", "ok")


def test_agente_completo(jv, ask, sync, monkeypatch):
    steps = iter([{"paso": "busco el dólar", "herramienta": "buscar", "entrada": "precio del dólar hoy Colombia"},
                  {"paso": "calculo", "herramienta": "calcular", "entrada": "cuánto son 300 dólares a 4150 pesos"},
                  {"paso": "anoto", "herramienta": "orden", "entrada": "gasté 1245000 en dólares"},
                  {"paso": "listo", "herramienta": "final", "entrada": "Listo: 300 dólares son 1.245.000 pesos y lo anoté."}])
    seen = []
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: seen.append(msgs) or json.dumps(next(steps)))
    monkeypatch.setattr(jv, "_web_results", lambda q: [{"titulo": "Dólar hoy", "resumen": "El dólar cerró en 4.150 pesos", "fuente": "x"}])
    monkeypatch.setattr(jv, "cx104_compute", lambda q: ("1245000", "", ""))
    ran = []
    real = jv.process_command

    def pc(text):
        if text.startswith("gasté"):
            ran.append(text)
            jv._tl.capture.append("Anotado el gasto.")
            return
        return real(text)
    monkeypatch.setattr(jv, "process_command", pc)
    who, msg = ask("busca a cuánto está el dólar, calcula cuánto son 300 dólares y anótalo en mis gastos")
    assert "por pasos" in msg
    assert ran == ["gasté 1245000 en dólares"]
    assert "1.245.000 pesos y lo anoté" in jv._rec.said()
    assert "4.150" in seen[1][-1]["content"] and "1245000" in seen[2][-1]["content"]    # cada paso ve el anterior


def test_agente_no_hace_lo_delicado(jv, ask, sync, monkeypatch):
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: json.dumps({"paso": "borro", "herramienta": "orden", "entrada": "borra todos mis gastos"}))
    ran = []
    monkeypatch.setattr(jv, "_ag104_order", lambda o: ran.append(o), raising=False)
    who, msg = ask("busca el total de mis gastos y con eso calcula el promedio")
    assert "necesito su permiso" in jv._rec.said() and not ran


# ─────────────────────────────────────────────── consejo de IA
@pytest.mark.parametrize("frase,esperado", [
    ("consulta con todas las IA: ¿conviene pagar primero la tarjeta o el crédito?", ("pregunta", "¿conviene pagar primero la tarjeta o el crédito?")),
    ("pregúntale a varias IA sobre cuál es la mejor forma de enseñar fracciones", ("pregunta", "cual es la mejor forma de ensenar fracciones")),
    ("consúltalo con todas", ("vacio", "")),
    ("que el consejo use la misma IA", ("misma", "")),
    ("activa el consejo para lo difícil", ("auto_on", "")),
    ("desactiva el consejo", ("auto_off", "")),
    ("¿qué opinas de las IA?", None),
])
def test_frases_del_consejo(frase, esperado):
    assert AG.council_request(frase) == esperado


def test_quien_entra_al_consejo():
    assert AG.pick_council("gemini", {"gemini", "nvidia", "zai", "openrouter"}) == (["gemini", "nvidia", "openrouter"], "varias")
    assert AG.pick_council("gemini", {"gemini", "zai"}, has_names=True) == (["gemini"] * 3, "misma")
    assert AG.pick_council("gemini", {"gemini", "nvidia"}, mode="misma") == (["gemini"] * 3, "misma")
    assert AG.pick_council("gemini", {"gemini"}) == (["gemini"] * 3, "misma")


def test_consejo_completo(jv, ask, sync, monkeypatch):
    monkeypatch.setitem(jv.settings, "ai_provider", "gemini")
    monkeypatch.setitem(jv.settings, "consejo_modo", "varias")
    monkeypatch.setattr(jv, "c73_keys", lambda: {"gemini", "nvidia", "openrouter"})
    monkeypatch.setattr(jv, "_ai_cfg", lambda o=None: {"ai_provider": (o or {}).get("ai_provider", "gemini"), "key": "k",
                                                       "label": {"gemini": "Gemini", "nvidia": "NVIDIA", "openrouter": "OpenRouter"}[(o or {}).get("ai_provider", "gemini")]})
    monkeypatch.setattr(jv, "facts_ctx", lambda q: "")
    monkeypatch.setattr(jv, "c71_facts", lambda q: "")
    monkeypatch.setattr(jv, "_cloud_chat", lambda cfg, msgs, *a: f"respuesta de {cfg['label']}")
    agg = []
    monkeypatch.setattr(jv, "ai_chat", lambda msgs, **k: agg.append(msgs[-1]["content"]) or "La tarjeta primero. Coincidieron en lo esencial.")
    who, msg = ask("consulta con todas las IA: ¿conviene pagar primero la tarjeta o el crédito?")
    said = jv._rec.said()
    assert "Consulté con Gemini, NVIDIA y OpenRouter" in said and "La tarjeta primero" in said
    assert "respuesta de NVIDIA" in agg[0] and "respuesta de OpenRouter" in agg[0]


def test_consejo_sin_nombres_de_estudiantes(jv, sync, monkeypatch):
    monkeypatch.setattr(jv, "privacy_names_in", lambda q: ["Ana"])
    jv.cj104_answer("¿qué nota debería sacar Ana?")
    assert "nombres de estudiantes" in jv._rec.said()


def test_ordenes_encadenadas_siguen_igual(jv, monkeypatch):
    called = []
    monkeypatch.setattr(jv, "ag104_run", lambda *a: called.append(a))
    assert not jv.cerebro104_voice("pon un temporizador de 10 minutos, abre la pizarra y muéstrales el QR",
                                   jv.normalize("pon un temporizador de 10 minutos, abre la pizarra y muéstrales el QR"))
    assert not called
