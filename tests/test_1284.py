"""Pruebas de la 12.84: las listas y diccionarios de Ajustes sobreviven a un reinicio (fotos de referencia, paneles,
listas de música). Antes se leían como texto y crear imágenes fallaba con «string indices must be integers»."""
import json


REFS = [{"nombre": "el logo del colegio", "ruta": "C:/x/logo.png", "fecha": "2026-12-01"}]


def test_se_guardan_y_se_leen_bien(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "image_refs", REFS)
    monkeypatch.setitem(jv.settings, "panels", [{"id": "a1", "nombre": "mañana", "bloques": ["reloj", "clima"]}])
    monkeypatch.setitem(jv.settings, "music_lists", {"concentración": {"nombre": "x", "ids": ["a"], "url": "u", "pedido": "p"}})
    monkeypatch.setitem(jv.settings, "skill_day_seen", ["dictado", "clima"])
    jv.save_settings_file()
    jv.settings.update(image_refs=[], panels=[], music_lists={}, skill_day_seen=[])
    jv.load_settings()
    assert jv.settings["image_refs"] == REFS
    assert jv.settings["panels"][0]["bloques"] == ["reloj", "clima"]
    assert jv.settings["music_lists"]["concentración"]["ids"] == ["a"]
    assert jv.settings["skill_day_seen"] == ["dictado", "clima"]


def test_se_recupera_lo_que_dejo_la_12_79(jv, monkeypatch):
    """La 12.79 guardaba str(lista): «[{'nombre': …}]». Se recupera, y lo que no sirve vuelve vacío."""
    with open(jv.CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump({"image_refs": str(REFS), "panels": "[]", "music_lists": "{}", "skill_day_seen": "basura ["}, f)
    monkeypatch.setitem(jv.settings, "skill_day_seen", [])
    jv.load_settings()
    assert jv.settings["image_refs"] == REFS and jv.settings["panels"] == [] and jv.settings["music_lists"] == {}
    assert jv.settings["skill_day_seen"] == []


def test_crear_imagen_no_falla_con_datos_raros(jv, monkeypatch):
    monkeypatch.setitem(jv.settings, "image_refs", "[]")            # como quedó en el PC del profesor
    assert jv.rf_list() == [] and jv.rf_find("un dibujo de un perro") is None
    monkeypatch.setitem(jv.settings, "panels", "[]")
    monkeypatch.setitem(jv.settings, "music_lists", "{}")
    assert jv.pn_list() == [] and __import__("nucleo.salon79", fromlist=["x"])._mx_lists() == {}
