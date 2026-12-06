"""Pruebas de la 12.82: arreglos de comprensión."""


def test_muestra_el_panel_vuelve_a_ser_el_de_jarvis(jv, ask):
    assert ask("muestra el panel")[0] == "hud_show"          # como antes de la 12.79
    assert ask("mostrar panel")[0] == "hud_show"
    assert ask("abre mi panel")[0] == "PANEL"                 # los paneles fijos siguen con «mi»
    assert ask("qué paneles tengo")[0] == "PANEL"
