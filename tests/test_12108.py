"""Pruebas de la 12.108: estilo Stark para el HUD."""
import os

import pytest


def test_el_hud_carga_la_capa_stark(jv):
    page = jv.app.test_client().get("/?size=expandido", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert "css/hud3.css" in page and "Escribe o pregunta…" in page
    css = open(os.path.join(jv.APP_DIR, "static", "css", "hud3.css"), encoding="utf-8").read()
    rules = [ln for ln in css.splitlines() if "{" in ln and not ln.lstrip().startswith(("@", "/*", "to ", "from ", "0%", "50%", "100%"))]
    assert rules and all('[data-look="stark"]' in ln for ln in rules)        # no cambia los otros estilos


@pytest.fixture(autouse=True)
def _sin_guardar(jv, monkeypatch):
    """Que nada de estas pruebas quede guardado en el archivo de configuración."""
    monkeypatch.setattr(jv, "save_settings_file", lambda *a, **k: None)
    monkeypatch.setitem(jv.settings, "look", jv.settings.get("look", "clasico"))
    monkeypatch.setitem(jv.settings, "look_chosen", jv.settings.get("look_chosen", False))


def test_ajustes_aceptan_stark(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "look", "clasico")
    jv.apply_settings({"look": "stark"})
    assert jv.settings["look"] == "stark"
    jv.apply_settings({"look": "rosado"})
    assert jv.settings["look"] == "stark"                                    # lo que no existe no se guarda
    page = jv.app.test_client().get("/ajustes", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)
    assert 'value="stark"' in page


@pytest.mark.parametrize("frase,look", [("pon el estilo Stark", "stark"), ("Jarvis, cambia el estilo a clásico", "clasico"),
                                        ("usa el estilo Iron Man", "stark"), ("activa el estilo aurora", "aurora")])
def test_por_voz(jv, ask, monkeypatch, frase, look):
    monkeypatch.setitem(jv.settings, "look", "clasico" if look != "clasico" else "stark")
    who, msg = ask(frase)
    assert jv.settings["look"] == look and "estilo" in msg.lower()


def test_que_estilos_hay(jv, ask):
    who, msg = ask("¿qué estilos hay?")
    assert "Cristal" in msg and "Aurora" in msg
