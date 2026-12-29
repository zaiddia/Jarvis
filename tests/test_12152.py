# -*- coding: utf-8 -*-
"""12.152: «muéstramelo» enseña lo último que se hizo, y cada orden se entiende dicha de otras maneras."""
import os
import re
import time

import pytest

import antigravity as GR
import maneras as MA
import mostrar as MO

MP4 = b"\x00\x00\x00\x18ftypmp42" + b"0" * 5000


@pytest.fixture
def hecho(jv, tmp_path, monkeypatch):
    """Un video que hizo Antigravity y, antes, un documental de Jarvis. abiertos = lo que se le mandó abrir a Windows."""
    abiertos = []
    monkeypatch.setattr(os, "startfile", abiertos.append, raising=False)
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    jv.generated_files.order.clear()
    jv.ar124.update(hits=[], t=0)
    monkeypatch.setitem(jv.gy133, "on", False)
    ag = tmp_path / "Antigravity" / "2026-12-28 18.00 crea un video del volcan"
    doc = tmp_path / "Documentales" / "Simon Bolivar"
    (doc / "fotos").mkdir(parents=True), ag.mkdir(parents=True)
    ahora = time.time()
    for p, h in ((doc / "Simon Bolivar.mp4", 900), (doc / "fotos" / "toma1.mp4", 5), (ag / "index.html", 100), (ag / "volcan.mp4", 60), (ag / "LEEME.txt", 10)):
        p.write_bytes(MP4)
        os.utime(p, (ahora - h, ahora - h))
    monkeypatch.setattr(jv, "gy133_ultimo", lambda: {"carpeta": str(ag), "conv": "c", "pedido": "crea un video del volcán"})
    return abiertos


@pytest.mark.parametrize("f", ["muéstramelo", "muestra me lo", "muéstra me lo", "Jarvis, muéstramelo por favor", "enséñamelo", "¿me lo puedes mostrar?", "me lo muestras", "quiero verlo", "déjame verlo",
                               "ábrelo", "ábremelo pues", "abre lo", "ponlo", "reprodúcelo", "muéstrame el video", "muestra el video", "quiero ver el video", "a ver el video", "ver video",
                               "abre el video", "pon el video", "reproduce el video", "¿puedes abrir el video?", "necesito ver el video que hiciste", "muéstrame el video que hizo Antigravity",
                               "quiero que me muestres el video que creaste con Antigravity", "abre lo que hizo Antigravity", "muéstreme el video", "mostrame el video", "muéstranos el video que acabas de hacer",
                               "muéstrame el último video", "muéstrame lo que hiciste", "¿y el video?", "muéstrame el video del volcán", "me gustaría que me mostraras el video", "dale play",
                               "hazme el favor de mostrarme el video", "¿será que me puedes mostrar el video ya?"])
def test_muestrame_el_video(ask, hecho, f):
    quien, dijo = ask(f)
    assert quien == "MOSTRAR" and [os.path.basename(p) for p in hecho] == ["volcan.mp4"], (quien, dijo)


def test_por_su_tema_y_donde_quedo(ask, hecho):
    ask("muéstrame el documental de Bolívar")
    assert [os.path.basename(p) for p in hecho] == ["Simon Bolivar.mp4"]
    for f in ("¿dónde quedó el video?", "¿dónde está el video que hizo Antigravity?", "¿dónde lo guardaste?"):
        assert "volcan.mp4" in ask(f)[1] or "Simon" in ask(f)[1], f
    assert len(hecho) == 1                                    # «¿dónde quedó?» lo dice, no lo abre


@pytest.mark.parametrize("f", ["pon el video de los planetas", "muéstrame el video en YouTube", "abre Chrome", "pon música", "muéstrame a Juan de 7A", "muéstrame la guía", "abre el Excel",
                               "muéstrame en el proyector la imagen", "muéstrame mis correos"])
def test_lo_que_no_es_suyo(f):
    q = MO.pide(f)
    assert q is None or q["tema"] and not q["propio"], (f, q)


def test_mientras_trabaja_avisa_y_lo_abre_al_final(ask, jv, hecho, monkeypatch, tmp_path):
    jv.gy133.update(on=True, pedido="crea un video del sol", paso="Creando la imagen", abrir=False)
    assert "todavía" in ask("muéstrame el video")[1] and not hecho and jv.gy133["abrir"] is True
    v = tmp_path / "sol.mp4"
    v.write_bytes(MP4)
    monkeypatch.setattr(jv, "_open_doc", lambda p: hecho.append(p) or True)
    r = jv.gy133_cuenta({"dicho": "Listo.", "archivos": [str(tmp_path / "index.html"), str(v)], "carpeta": str(tmp_path), "negado": [], "imagen": False, "pedido": "crea un video del sol"})
    assert hecho == [str(v)] and "Ya te abrí sol.mp4" in r


def test_nunca_abre_un_programa():
    assert not any(MO.sirve("x" + e, "") for e in (".exe", ".bat", ".cmd", ".ps1", ".js", ".vbs", ".lnk", ".scr", ".msi", ".py"))
    assert not set(GR.SE_ABRE) & {".exe", ".bat", ".js", ".py"}


def test_trae_los_videos_de_antigravity(tmp_path):
    d = tmp_path / ".gemini" / "antigravity-cli" / "brain" / "conv-123456"
    d.mkdir(parents=True)
    (d / "a.mp4").write_bytes(MP4)
    (d / "falso.mp4").write_bytes(b"MZ" + b"0" * 5000)
    assert [e for _, e in GR.imagenes_de(str(tmp_path), "conv-123456", 0, video=True)] == [".mp4"]
    assert GR.imagenes_de(str(tmp_path), "conv-123456", 0) == []
    assert GR.es_video("crea un video de 10 segundos del volcán") and not GR.es_video("crea un juego de fracciones")


@pytest.mark.parametrize("f,o", [("¿me puedes abrir el taller?", "abreme el taller"), ("hágame un quiz de Ángulos", "hazme un quiz de Ángulos"), ("quiero que me lo expliques", "explicamelo"),
                                 ("necesito que por favor subas el volumen", "sube el volumen"), ("haz me un quiz", "hazme un quiz"), ("me gustaría que pusieras música", "pon música")])
def test_maneras(f, o):
    assert MA.principal(f)[0] == o


@pytest.mark.parametrize("f", ["la luz de la sala", "para el quiz", "una foto", "cuenta de ahorros", "necesito que no me llames", "quiero aprender inglés", "¿para qué sirve la derivada?", "marca personal"])
def test_no_inventa_ordenes(f):
    p = MA.principal(f)
    assert p is None or MA.norm(p[0]) == MA.norm(f), p


def test_una_frase_traducida_llega_a_todas_las_ordenes(jv, monkeypatch):
    """Lo que entendía la IA nunca llegaba a las órdenes nuevas: estaban dentro de un «if» que se saltaba."""
    jv._rec.clear()
    assert jv.nl_run("borra el índice") and jv._rec.who() == "ARCHIVOS"


@pytest.mark.parametrize("base", ["lleva la película a Flow", "toma el control", "dobla el video al español", "activa mi PC en el celular", "borra el índice", "ordena mis descargas", "comprime el video",
                                  "cierra la pestaña del explorador", "pon la ventana a la izquierda", "activa los gestos", "compara estos dos documentos", "quita Spotify del inicio"])
def test_las_ordenes_se_entienden_de_varias_maneras(jv, ask, monkeypatch, base):
    monkeypatch.setattr(jv, "start_job", lambda *a, **k: None)
    monkeypatch.setattr(jv, "nl_understand", lambda *a, **k: False)
    import threading
    monkeypatch.setattr(threading.Thread, "start", lambda self: None)
    quien = ask(base)[0]
    assert not quien.startswith("IA")
    v, resto = base.split(" ", 1)
    imp = MA.verbo(MA.norm(v))[0]
    formas = {c: f for f, (i, c) in MA.FORMAS.items() if i == imp and c in ("inf", "usted") and not f.endswith("n")}
    subj = MA._IRREG.get(formas["inf"], ("", formas["usted"]))[1] + "s"
    for f in (f"¿puedes {formas['inf']} {resto}?", f"quiero que me {subj} {resto}", f"Jarvis, necesito que por favor {subj} {resto}", f"hazme el favor de {formas['inf']} {resto}",
              f"{MA._IRREG.get(formas['inf'], ('', formas['usted']))[1]} {resto}", f"{base} pues"):
        for k in (jv.pending, jv.followup):
            k.update(skill=None)
        assert ask(f)[0] == quien, f
