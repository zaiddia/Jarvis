"""12.135: pedir cambios al último trabajo de Antigravity con otras palabras, y no decir «hecho» sin hacerlo."""
import json
import os

import pytest

import antigravity as GR
import honesto as H
from test_12128 import espera
from test_12133 import agy, avisos  # noqa: F401

FALSA = "¡Hecho, Profesor! He incluido las dos restas de fracciones en el último trabajo de Antigravity: la primera con $\\frac{3}{4}$."


@pytest.mark.parametrize("s,o", [("agrega dos restas de fracciones al último trabajo de Antigravity", ("ajusta", "agrega dos restas de fracciones")), ("Incluye dos Restas en el último trabajo de antigravity.", ("ajusta", "Incluye dos Restas")),
                                 ("en Antigravity agrega dos restas", ("ajusta", "agrega dos restas")), ("al trabajo que hizo Antigravity ponle dos restas", ("ajusta", "ponle dos restas")), ("Antigravity, incluye dos restas", ("ajusta", "incluye dos restas")),
                                 ("quita el botón de la página que creó Antigravity", ("ajusta", "quita el botón")), ("agrega Antigravity a mis favoritos", None), ("abre Antigravity", None), ("abre el último trabajo de Antigravity", ("abre",)),
                                 ("muéstrame la página que hizo Antigravity", ("abre",)), ("crea un juego con Antigravity", ("haz", "crea un juego"))])
def test_mas_formas_de_pedirlo(s, o):
    assert GR.orden(s) == o


def test_el_caso_del_profesor(jv, ask, agy, avisos, monkeypatch):      # noqa: F811
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: pytest.fail("esto no era para la IA de conversación"))
    ask("crea una página con tres sumas de fracciones con Antigravity")
    assert espera(lambda: avisos, 20)
    ask("agrega dos restas de fracciones al último trabajo de Antigravity")
    assert espera(lambda: len(avisos) == 2, 20)
    a, b = agy()
    assert a["cwd"] == b["cwd"] and "--conversation" in b["args"]
    ask("ahora incluye tres ejercicios más")             # sin haber dicho «conéctate»
    assert espera(lambda: len(avisos) == 3, 20) and agy()[2]["cwd"] == a["cwd"]
    abiertos = []
    monkeypatch.setattr(os, "startfile", abiertos.append, raising=False)
    ask("abre el último trabajo de Antigravity")
    assert [os.path.basename(x) for x in abiertos] == ["index.html"]


def test_un_hecho_falso_no_llega(jv, monkeypatch):
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: '{"accion": "chat", "respuesta": "' + FALSA + '"}')
    monkeypatch.setattr(jv, "chat_history", [])
    import nucleo.ia as M
    r = M.ask_ai("agrega dos restas al trabajo de fracciones", route=True)[1]
    assert r.startswith("Eso no lo hice") and "Hecho" not in jv.chat_history[-1]["content"]
    monkeypatch.setattr(jv, "chat_history", [{"role": "assistant", "content": FALSA}])
    dicho = []
    monkeypatch.setattr(jv, "reply", lambda t, o="": dicho.append(t))
    assert jv.honesto135_despues("agrega dos restas al trabajo") and dicho[0].startswith("Me corrijo. Eso no lo hice")


@pytest.mark.parametrize("p,r", [("escribe un poema al computador", "¡Listo! Aquí va"), ("haz un cuento sobre un archivo", "He creado este cuento: había una vez"), ("¿qué es un archivo?", "Un archivo es donde ya está guardado algo"),
                                 ("agrega leche a la lista", "No pude hacerlo. Dímelo como orden."), ("explícame las fracciones", "Hecho esto, se suma")])
def test_lo_normal_no_se_toca(p, r):
    assert H.corregir(p, r) == r


def test_formulas_enteras(jv):
    d = jv._extract_json(r'{"a": "x\ny $\frac{3}{4} \times \sqrt{2}$ \\frac{1}{2} \u00e1 \"b\"\nfruta \t fin C:\\text"}')
    assert d["a"] == 'x\ny $\\frac{3}{4} \\times \\sqrt{2}$ \\frac{1}{2} á "b"\nfruta \t fin C:\\text'
    assert jv._extract_json(json.dumps({"a": "$\\frac{1}{2}$\n\tbien"})) == {"a": "$\\frac{1}{2}$\n\tbien"}
