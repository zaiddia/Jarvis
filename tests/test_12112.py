"""Pruebas de la 12.112: «muéstrame el orbe» lo abre siempre (y no se va a buscar una ventana llamada «me el orbe»)."""
import importlib


def _M():
    return importlib.import_module("nucleo.orbe89")


def test_frases_del_orbe():
    import orbeflot as OF
    for f in ("muestra me el orbe", "muestrame el orbe", "muestra el orbe", "ensename el orbe", "mostrar el orbe",
              "quiero ver el orbe", "aparece el orbe", "que aparezca el orbe", "traeme el orbe",
              "pon me el orbe", "abre el orbe flotante", "muestrame tu orbe"):
        assert OF.parse(f) == ("on",), f
    for f in ("muestrame el orbe 3d", "muestra me el orbe en 3 d", "abre el orbe tridimensional"):
        assert OF.parse(f) == ("on3d",), f
    assert OF.parse("quita me el orbe") == ("off",)
    assert OF.parse("muestrame el reloj") is None and OF.parse("pon el orbe 3d") is None   # «pon el orbe 3D» sigue siendo de la 12.110


def test_muestra_me_el_orbe_no_va_a_enfocar(jv, ask, monkeypatch):
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setattr(jv, "webview", None)
    for f in ("Muestra me el orbe", "Jarvis, muéstrame el orbe", "muéstrame el orbe, por favor"):
        monkeypatch.setitem(jv.settings, "orb_float", False)
        who, msg = ask(f)
        assert "enfocar" not in who and jv.settings["orb_float"] is True and "orbe" in msg, f


def test_en_3d(jv, ask, monkeypatch):
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setattr(jv, "webview", None)
    monkeypatch.setitem(jv.settings, "orb_float", False)
    monkeypatch.setitem(jv.settings, "orb_3d", False)
    monkeypatch.setitem(jv.settings, "orb_beat", False)
    ask("muéstrame el orbe 3D")
    assert jv.settings["orb_float"] and jv.settings["orb_3d"] and jv.settings["orb_beat"]


def test_si_la_ventana_no_abre_el_hud_se_queda(jv, ask, monkeypatch):
    M = _M()

    class WV:
        @staticmethod
        def create_window(*a, **k):
            raise RuntimeError("sin ventana")
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_float", False)
    monkeypatch.setattr(jv, "webview", WV)
    monkeypatch.setitem(jv.hud, "window", object())
    monkeypatch.setattr(jv, "note_error", lambda *a, **k: None)
    seen = []
    monkeypatch.setattr(jv, "hud_hide", lambda: seen.append("hide"))
    monkeypatch.setattr(jv, "hud_show", lambda *a, **k: seen.append("show"))
    who, msg = ask("muéstrame el orbe")
    assert "No pude abrir" in msg and "hide" not in seen and "show" in seen and M.of89["win"] is None


def test_si_ya_estaba_abierto_lo_trae_al_frente(jv, ask, monkeypatch):
    M = _M()
    calls = []

    class Win:
        def restore(self): calls.append("restore")
        def show(self): calls.append("show")
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setitem(jv.settings, "orb_float", True)
    monkeypatch.setattr(jv, "webview", object())
    monkeypatch.setitem(jv.hud, "window", object())
    monkeypatch.setattr(jv, "hud_hide", lambda: None)
    monkeypatch.setitem(M.of89, "win", Win())
    monkeypatch.setitem(M.of89, "hwnd", 77)
    who, msg = ask("muéstrame el orbe")
    assert calls == ["restore", "show"] and "Ahí está el orbe" in msg
