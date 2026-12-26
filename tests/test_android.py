"""La app de Android habla con el panel del celular de este Jarvis (las pantallas corren en Chromium con un Android de mentira)."""
import base64
import io
import os
import sys
import threading

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not os.environ.get("JARVIS_CAPTURAS"), reason="pide JARVIS_CAPTURAS=carpeta (y Chromium de Playwright)")
def test_app_con_el_panel_de_verdad(jv, monkeypatch, tmp_path):
    pytest.importorskip("playwright")
    from werkzeug.serving import make_server
    sys.path.insert(0, os.path.join(HERE, "android", "pruebas"))
    import pantallas
    monkeypatch.setitem(jv.settings, "mobile_token", "0123456789abcdef01234567")
    monkeypatch.setattr(jv, "telegram_run", lambda t: "144" if t == "¿cuánto es 12 por 12" else f"mal: {t}")

    def acta(it, with_minutes=True):
        assert open(it["ruta"], "rb").read() == b"sonido" and with_minutes
        jv.tr_last.update(notes="RESUMEN\nSe acordó la salida pedagógica.\nACUERDOS\n- Pedir los permisos", text="x")
        return "acta.docx"
    monkeypatch.setattr(jv, "media_run", acta)
    monkeypatch.setitem(jv.gc128, "items", None)
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    srv = make_server("127.0.0.1", 0, jv.mobile_app, threaded=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}"
    import copy
    import aula
    import notas
    import seguimiento
    viejo = copy.deepcopy(aula.data), copy.deepcopy(seguimiento.data), copy.deepcopy(notas.notes)
    aula.data.update(cursos={"8B": ["Mara Lía", "Beto Ruiz"]}, activo="8B", asistencia={}, pendientes={})
    seguimiento.data.clear()
    seguimiento.data["8B"] = {"Mara Lía": [{"actividad": "Taller", "nota": 3.8, "fecha": "2026-12-01", "origen": "voz"}]}
    notas.notes[:] = [{"id": "pc1", "texto": "Reunión de área", "creado": "", "fecha": "", "hora": "", "hecho": False, "avisado": []}]
    for m, n in ((aula, "a"), (seguimiento, "s"), (notas, "n")):
        monkeypatch.setattr(m, "_path", str(tmp_path / (n + ".json")))
    monkeypatch.setitem(jv.sc126, "path", str(tmp_path / "sync.json"))

    def revisa(pg):
        d = pg.evaluate("Jv._prueba.d()")
        assert d["cursos"]["8B"]["notas"]["Taller"]["Mara Lía"] == 3.8 and "Reunión de área" in [n["texto"] for n in d["notas"]]
        assert aula.data["cursos"]["7A"] == ["Juan Pérez", "Ana Ruiz", "Luis Gil"] and seguimiento.data["7A"]["Juan Pérez"][0]["nota"] == 4.5
        assert "Ana Ruiz" in next(iter(aula.data["asistencia"]["7A"].values())) and any("Calificar los talleres" in n["texto"] for n in notas.notes)
        seguimiento.data["7A"]["Juan Pérez"][0]["nota"] = 4.9                # cambia en el PC y llega solo al celular
        pg.evaluate("Jv._prueba.sincroniza()")
        pg.wait_for_function("Jv._prueba.d().cursos['7A'].notas.quiz['Juan Pérez'] === 4.9")
        seguimiento.data["7A"]["Juan Pérez"][0]["nota"] = 4.5
        pg.evaluate("Jv._prueba.sincroniza()")
        pg.wait_for_function("Jv._prueba.d().cursos['7A'].notas.quiz['Juan Pérez'] === 4.5")
    try:
        import qrcode
        b = io.BytesIO()
        qrcode.make(url + "/?k=0123456789abcdef01234567").save(b, "PNG")
        pantallas.correr(url, "0123456789abcdef01234567", os.environ["JARVIS_CAPTURAS"], "data:image/png;base64," + base64.b64encode(b.getvalue()).decode(),
                         al_sincronizar=revisa)
    finally:
        srv.shutdown()
        aula.data.update(viejo[0])
        seguimiento.data.clear()
        seguimiento.data.update(viejo[1])
        notas.notes[:] = viejo[2]
