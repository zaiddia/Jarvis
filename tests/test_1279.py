"""Pruebas de la 12.79: candado con PIN (modo salón), paneles fijos, fotos de referencia y listas de música descritas."""
import datetime
import json
import os

import candado as LK
import mezclas as MX
import paneles as PN


# ============================================================================ CANDADO
def test_candado_puro():
    h = LK.make_hash("4821")
    assert LK.check("4821", h) and not LK.check("4822", h) and not all("4821" in LK.make_hash("4821") for _ in range(4))      # por azar, uno puede traer esas cifras
    assert LK.valid_pin("1234") and not LK.valid_pin("12a4") and not LK.valid_pin("123")
    for t in ("que nota saco juan", "abre el observador", "lee mis correos", "cuanto gaste este mes", "abre los ajustes"):
        assert LK.is_protected(t), t
    for t in ("pon musica relajante", "pon un temporizador de 5 minutos", "abre la pizarra", "toma nota de comprar tiza"):
        assert not LK.is_protected(t), t
    assert LK.is_protected("como va pedro", has_student_name=True)
    assert LK.path_protected("/ajustes") and LK.path_protected("/aula") and not LK.path_protected("/pizarra")


def test_candado_completo(jv, ask, monkeypatch):
    opened = []
    monkeypatch.setattr(jv, "open_window", lambda p, t: opened.append(p))
    monkeypatch.setitem(jv.settings, "lock_pin_hash", "")
    monkeypatch.setitem(jv.settings, "lock_active", False)
    who, said = ask("bloquea Jarvis")
    assert "crea tu PIN" in said and opened[-1] == "/candado?nuevo=1"
    c = jv.app.test_client()
    assert not c.post("/candado/pin", json={"pin": "12", "pin2": "12"}).get_json()["ok"]
    assert not c.post("/candado/pin", json={"pin": "4821", "pin2": "4822"}).get_json()["ok"]
    assert c.post("/candado/pin", json={"pin": "4821", "pin2": "4821"}).get_json()["ok"]
    assert jv.settings["lock_pin_hash"] and "4821" not in json.dumps(jv.public_settings())
    who, said = ask("bloquea Jarvis")
    assert jv.lk_locked() and "bloqueado" in said
    who, said = ask("¿qué notas tiene el grado séptimo?")
    assert "PIN" in said and opened[-1] == "/candado"
    who, said = ask("pon un temporizador de 5 minutos")
    assert "PIN" not in said                                       # lo de la clase sigue igual
    assert c.get("/ajustes").status_code == 423                    # la página de Ajustes pide el PIN
    assert c.get("/pizarra").status_code != 423
    r = jv.handle_save_settings({"lock_active": False, "gemini_api_key": "x"})
    assert not r["ok"] and jv.lk_locked()                          # ni el HUD lo quita sin PIN
    assert not c.post("/candado/abrir", json={"pin": "0000"}).get_json()["ok"]
    assert c.post("/candado/abrir", json={"pin": "4821"}).get_json()["ok"] and not jv.lk_locked()


def test_candado_intentos_y_proyector(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "lock_pin_hash", LK.make_hash("4821"))
    monkeypatch.setitem(jv.settings, "lock_active", True)
    monkeypatch.setitem(jv.lk79, "tries", 0)
    monkeypatch.setitem(jv.lk79, "wait_until", 0.0)
    for _ in range(5):
        jv.lk_try("0000")
    ok, msg = jv.lk_try("4821")
    assert not ok and "espera" in msg.lower()                      # 5 intentos: hay que esperar, aunque ahora sea el bueno
    monkeypatch.setitem(jv.lk79, "wait_until", 0.0)
    assert jv.lk_try("4821")[0]
    monkeypatch.setattr(jv, "notify", lambda *a, **k: None)
    jv.lk_auto("proyector")
    assert jv.lk_locked()
    jv.lk_set(False)


# ============================================================================ PANELES
def test_paneles_puros():
    assert PN.parse_blocks("mi horario de hoy, el clima y los pendientes") == ["horario", "pendientes", "clima"]
    assert PN.parse_blocks("la siguiente clase y cuántos días faltan para vacaciones") == ["clase", "cuenta"]
    assert PN.parse_blocks("algo bonito") == []
    assert PN.countdown_target("cuenta regresiva para el 15 de diciembre") == "15 de diciembre"


def test_panel_por_voz(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "panels", [])
    opened = []
    monkeypatch.setattr(jv, "pn_open", lambda p: opened.append(p["id"]))
    monkeypatch.setattr(jv, "weather_text", lambda *a, **k: "Cali: 27 grados, soleado.")
    monkeypatch.setattr(jv.horario, "items", [{"dia": datetime.date.today().weekday(), "inicio": "07:00", "fin": "07:55", "curso": "9A", "materia": "Matemáticas"}])
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    who, said = ask("hazme un panel con mi horario de hoy, el clima y los pendientes")
    assert opened and "Listo tu panel" in said and len(jv.settings["panels"]) == 1
    p = jv.settings["panels"][0]
    c = jv.app.test_client()
    assert "Mi panel" in c.get(f"/panel/{p['id']}").get_data(as_text=True)
    data = c.get(f"/panel/{p['id']}/datos").get_json()["bloques"]
    assert [b["titulo"] for b in data][0].endswith("Horario de hoy") and any("9A" in ln for ln in data[0]["lineas"])
    assert "27 grados" in data[2]["lineas"][0]
    ask("abre mi panel")
    assert len(opened) == 2
    ask("abre el panel de salud")                                  # eso es otra página, no un panel tuyo
    assert len(opened) == 2
    ask("borra el panel")
    assert jv.settings["panels"] == []


# ============================================================================ FOTOS DE REFERENCIA
def test_fotos_de_referencia(jv, ask, monkeypatch, tmp_path):
    from PIL import Image
    monkeypatch.setattr(jv, "CONFIG_DIR", str(tmp_path))
    monkeypatch.setitem(jv.settings, "image_refs", [])
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    foto = tmp_path / "logo.png"
    Image.new("RGB", (32, 32), "red").save(foto)
    monkeypatch.setattr(jv.adjuntos, "recent", lambda secs=0: [{"nombre": "logo.png", "ruta": str(foto), "tipo": "imagen", "t": 0}])
    import nucleo.salon79 as S
    monkeypatch.setattr(S.adjuntos, "recent", lambda secs=0: [{"nombre": "logo.png", "ruta": str(foto), "tipo": "imagen", "t": 0}])
    who, said = ask("guarda esta foto como el logo del colegio")
    assert "Guardé la foto como «el logo del colegio»" in said and "estudiantes" in said
    assert jv.rf_find("haz un afiche del día del idioma con el logo del colegio")["nombre"] == "el logo del colegio"
    assert jv.rf_find("un afiche con @logo del colegio")
    assert jv.rf_find("un gato con sombrero") is None
    seen = []
    monkeypatch.setitem(jv.studio, "items", [])
    monkeypatch.setitem(jv.settings, "output_dir", str(tmp_path))
    monkeypatch.setattr(jv, "image_backends", lambda allow_cn=True, tema="": ([("gemini", {})], ""))
    monkeypatch.setattr(jv, "_one_image", lambda prov, cfg, prompt, aspect="", src=None: (seen.append((src, prompt)), (foto.read_bytes(), ".png"))[1])
    jv.studio_generate("un afiche del día del idioma con el logo del colegio")
    assert seen[0][0] and seen[0][0].startswith(os.path.join(str(tmp_path), "referencias")) and "logo del colegio" in seen[0][1]
    ask("borra la foto de referencia del logo del colegio")
    assert jv.settings["image_refs"] == []


# ============================================================================ MÚSICA
def test_mezclas_puras():
    d = MX.validate({"nombre": "Concentración", "canciones": [{"titulo": "Clair de Lune", "artista": "Debussy"},
                                                              {"titulo": "Clair de Lune", "artista": "Debussy"}, {"titulo": ""}]})
    assert len(d["canciones"]) == 1 and MX.query(d["canciones"][0]) == "Clair de Lune Debussy audio"
    assert MX.watch_url(["abcdefghijk", "mal", "ABCDEFGHIJK"]) == "https://www.youtube.com/watch_videos?video_ids=abcdefghijk,ABCDEFGHIJK"
    assert "salón de clase" in MX.prompt("concentrarse", school=True)


def test_musica_por_voz(jv, ask, monkeypatch):
    monkeypatch.setitem(jv.settings, "music_lists", {})
    monkeypatch.setattr(jv, "save_settings_file", lambda: None)
    monkeypatch.setattr(jv, "start_job", lambda label, fn, name="": fn())
    monkeypatch.setattr(jv, "ai_chat", lambda *a, **k: json.dumps({"nombre": "Concentración", "canciones": [
        {"titulo": "Clair de Lune", "artista": "Debussy"}, {"titulo": "Gymnopédie No. 1", "artista": "Satie"}]}))
    monkeypatch.setattr(jv, "video_find", lambda q: ("abcdefghijk" if "Clair" in q else "ABCDEFGHIJK", ""))
    played, notes = [], []
    import webbrowser
    monkeypatch.setattr(webbrowser, "open", lambda u: played.append(u))
    monkeypatch.setattr(jv, "notify", lambda m, o="": notes.append(m))
    ask("ponme música para que los niños trabajen concentrados")
    assert played[-1].endswith("video_ids=abcdefghijk,ABCDEFGHIJK") and "2 canciones" in notes[-1]
    ask("guarda esta lista como concentración")
    assert "concentración" in jv.settings["music_lists"]
    ask("pon la lista concentración")
    assert len(played) == 2
    n = len(played)
    ask("pon música de Shakira")                                   # eso sigue siendo poner a Shakira
    assert len(played) == n or "watch_videos" not in played[-1]
