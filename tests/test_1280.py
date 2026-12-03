"""Pruebas de la 12.80: las herramientas a tu medida se pueden cambiar con palabras, listar y borrar."""
import os

import misherramientas as MH


def _page(title, body="<p>hola</p>"):
    return (f"<!DOCTYPE html><html><head><title>{title}</title></head><body>{body}"
            "<script>localStorage.setItem('prestamos','[]')</script></body></html>")


def test_puro():
    p = MH.edit_prompt(_page("Préstamo de calculadoras"), "agrégale una columna de curso")
    assert "MISMA clave de localStorage" in p and "columna de curso" in p and "Préstamo de calculadoras" in p
    names = ["Préstamo de calculadoras", "Marcador de equipos", "Kit de robótica"]
    assert MH.best_match(names, "calculadoras una columna de curso") == 0
    assert MH.best_match(names, "robotica") == 2
    assert MH.best_match(names, "equipos") == 1
    assert MH.best_match(names, "cocina") == -1


def test_cambiar_listar_borrar(jv, monkeypatch, tmp_path):
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setitem(jv.state, "ai", "ok")
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())
    opened, said, seen = [], [], {}
    monkeypatch.setattr(jv, "_open_doc", lambda p: opened.append(p))
    monkeypatch.setattr(jv, "notify", lambda m, o="": said.append(m))
    d = jv.tools_dir()
    jv._rec.clear()
    jv.process_command("¿qué herramientas tengo?")
    assert "Aún no tienes herramientas" in jv._rec.said()
    os.makedirs(d)
    for n in ("Préstamo de calculadoras", "Marcador de equipos"):
        with open(os.path.join(d, n + ".html"), "w", encoding="utf-8") as f:
            f.write(_page(n))
    jv._rec.clear()
    jv.process_command("¿qué herramientas tengo?")
    assert "«Préstamo de calculadoras»" in jv._rec.said() and "«Marcador de equipos»" in jv._rec.said()

    def ai(msgs, **k):
        seen["p"] = msgs[-1]["content"]
        return "```html\n" + _page("Préstamo de calculadoras", "<p>curso</p><script src='https://x.com/a.js'></script>") + "\n```"
    monkeypatch.setattr(jv, "ai_chat", ai)
    jv._rec.clear()
    jv.process_command("agrégale a la herramienta de calculadoras una columna de curso")
    assert "Le hago el cambio a «Préstamo de calculadoras»" in jv._rec.said()
    path = os.path.join(d, "Préstamo de calculadoras.html")
    page = open(path, encoding="utf-8").read()
    assert "<p>curso</p>" in page and "x.com" not in page and "connect-src 'none'" in page   # sigue sin red
    assert "columna de curso" in seen["p"] and "<p>hola</p>" in seen["p"]                     # la IA vio la versión anterior
    assert opened[-1] == path and "Listo el cambio" in said[-1]
    olds = os.listdir(os.path.join(d, "anteriores"))
    assert len(olds) == 1 and "<p>hola</p>" in open(os.path.join(d, "anteriores", olds[0]), encoding="utf-8").read()

    jv._rec.clear()
    jv.process_command("cambia la herramienta de cocina para que tenga colores")
    assert "No encuentro esa herramienta" in jv._rec.said()
    jv._rec.clear()
    jv.process_command("borra la herramienta de equipos")
    assert "Quité «Marcador de equipos»" in jv._rec.said()
    assert not os.path.exists(os.path.join(d, "Marcador de equipos.html")) and len(os.listdir(os.path.join(d, "anteriores"))) == 2
    jv._rec.clear()
    jv.process_command("créame una herramienta para llevar el marcador de equipos")   # crear sigue siendo crear
    assert "La construyo" in jv._rec.said()


def test_sin_herramientas_no_se_roba_otras_ordenes(jv, monkeypatch, tmp_path):
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    assert jv.tools_more_voice("borra la herramienta de recortes", "borra la herramienta de recortes") is False
