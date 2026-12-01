"""12.79: paneles fijos hechos con palabras. Lógica pura.

«Hazme un panel con mi horario de hoy, el clima y los pendientes» → una ventanita fija en el escritorio que se actualiza
sola. Los bloques que se pueden pedir están en BLOCKS; el pedido se entiende por palabras (sin IA).
"""
import re
import unicodedata

BLOCKS = {
    "reloj": ("🕒", "Hora y fecha", r"\b(?:reloj|hora|fecha|dia de hoy)\b"),
    "clase": ("🔔", "Clase de ahora y la siguiente", r"\b(?:siguiente clase|proxima clase|clase de ahora|que clase|clase actual)\b"),
    "horario": ("📚", "Horario de hoy", r"\b(?:horario|clases de hoy|mis clases)\b"),
    "agenda": ("📅", "Eventos de hoy y mañana", r"\b(?:agenda|eventos?|calendario|reuniones?|citas?)\b"),
    "pendientes": ("✅", "Tareas programadas", r"\b(?:pendientes?|tareas?|recordatorios?|por hacer)\b"),
    "clima": ("⛅", "El clima", r"\b(?:clima|tiempo|temperatura|lluvia|llueve)\b"),
    "festivo": ("🎉", "El próximo festivo", r"\b(?:festivos?|puente)\b"),
    "cuenta": ("⏳", "Cuenta regresiva", r"\b(?:cuenta regresiva|cuantos dias faltan|dias para|faltan para|vacaciones)\b"),
}
ORDER = ["reloj", "clase", "horario", "agenda", "pendientes", "clima", "festivo", "cuenta"]
MAX_PANELS = 6


def norm(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s:]", " ", t)).strip()


def parse_blocks(text):
    """Los bloques que pide, en el orden de ORDER. «horario» ya trae la clase de ahora."""
    t = norm(text)
    out = [k for k in ORDER if re.search(BLOCKS[k][2], t)]
    if "horario" in out and "clase" in out:
        out.remove("clase")
    return out


def name_from(text, blocks):
    m = re.search(r"\b(?:llamado|que se llame|con el nombre)\s+(.{2,30})$", norm(text))
    if m:
        return m.group(1).strip().capitalize()
    if blocks == ["horario"] or blocks[:1] == ["clase"]:
        return "Mi día de clases"
    return "Mi panel"


def countdown_target(text, default_label="las vacaciones"):
    """(etiqueta) de la cuenta regresiva pedida: «para las vacaciones», «para el 15 de diciembre»…"""
    m = re.search(r"\b(?:para|hasta)\s+(?:el|la|las|los)?\s*(.{3,40}?)(?:\s+y\s+|$)", norm(text))
    return m.group(1).strip() if m else default_label


__all__ = ["BLOCKS", "ORDER", "MAX_PANELS", "norm", "parse_blocks", "name_from", "countdown_target"]
