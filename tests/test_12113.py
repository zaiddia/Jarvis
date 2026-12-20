"""Pruebas de la 12.113: el orbe flotante solo, sin recuadro gris."""
import importlib
import os


def _M():
    return importlib.import_module("nucleo.orbe89")


def _page(jv):
    return jv.app.test_client().get("/orbe?solid=1", environ_base={"REMOTE_ADDR": "127.0.0.1"}).get_data(as_text=True)


def test_sin_disco_de_fondo_y_panel_solo_al_tocar(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "orb_3d", True)
    page = _page(jv)
    assert "backdrop: true" not in page and "let AUTO = false" in page
    assert 'if (!AUTO && !panel.classList.contains("on")) return;' in page
    monkeypatch.setitem(jv.settings, "orb_panel_auto", True)
    assert "let AUTO = true" in _page(jv)
    assert jv.DEFAULT_SETTINGS["orb_panel_auto"] is False
    html = open(os.path.join(jv.APP_DIR, "templates", "settings.html"), encoding="utf-8").read()
    assert 'data-key="orb_panel_auto"' in html


def test_por_voz_solo_el_orbe(jv, ask, monkeypatch):
    import orbeflot as OF
    assert OF.parse("solo el orbe") == ("panel", False) and OF.parse("quita el recuadro gris") == ("panel", False)
    assert OF.parse("que el orbe muestre las respuestas") == ("panel", True)
    assert OF.parse("quita el texto") is None
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_panel_auto", True)
    who, msg = ask("Jarvis, solo el orbe")
    assert jv.settings["orb_panel_auto"] is False and "sin el recuadro" in msg
    ask("que el orbe muestre las respuestas")
    assert jv.settings["orb_panel_auto"] is True


def test_la_forma_se_pone_aunque_no_llegue_el_aviso(jv, monkeypatch):
    M = _M()
    win = object()
    done = []
    monkeypatch.setattr(M.time, "sleep", lambda s: None)
    monkeypatch.setitem(M.of89, "win", win)
    monkeypatch.setitem(M.of89, "thread", None)
    monkeypatch.setitem(M.of89, "hwnd", 0)
    monkeypatch.setattr(M, "_of_hwnd", lambda: 55)
    monkeypatch.setattr(M, "_of_shown", lambda: done.append(1))
    M._of_watch(win)
    assert done == [1]
    done.clear()
    M._of_watch(object())                                   # otra ventana (ya cerrada): no hace nada
    assert done == []


def test_el_bucle_repone_la_forma(jv):
    src = open(os.path.join(jv.APP_DIR, "nucleo", "orbe89.py"), encoding="utf-8").read()
    assert "GetWindowRgn" in src and "_of_has_shape(hwnd)" in src and "native.Handle" in src
