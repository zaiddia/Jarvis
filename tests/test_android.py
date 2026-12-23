"""La app de Android habla con el panel del celular de este Jarvis (las pantallas corren en Chromium con un Android de mentira)."""
import base64
import io
import os
import sys
import threading

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not os.environ.get("JARVIS_CAPTURAS"), reason="pide JARVIS_CAPTURAS=carpeta (y Chromium de Playwright)")
def test_app_con_el_panel_de_verdad(jv, monkeypatch):
    pytest.importorskip("playwright")
    from werkzeug.serving import make_server
    sys.path.insert(0, os.path.join(HERE, "android", "pruebas"))
    import pantallas
    monkeypatch.setitem(jv.settings, "mobile_token", "0123456789abcdef01234567")
    monkeypatch.setattr(jv, "telegram_run", lambda t: "144" if t == "¿cuánto es 12 por 12" else f"mal: {t}")
    srv = make_server("127.0.0.1", 0, jv.mobile_app, threaded=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    try:
        import qrcode
        b = io.BytesIO()
        qrcode.make(url + "/?k=0123456789abcdef01234567").save(b, "PNG")
        pantallas.correr(url, "0123456789abcdef01234567", os.environ["JARVIS_CAPTURAS"], "data:image/png;base64," + base64.b64encode(b.getvalue()).decode())
    finally:
        srv.shutdown()
