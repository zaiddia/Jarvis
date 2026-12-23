"""12.79: el candado de Jarvis (modo salón). Lógica pura.

Con Jarvis bloqueado (por voz, o solo al abrir el proyector), lo privado pide el PIN: notas, observador, asistencia,
datos de estudiantes, correo, mensajes, dinero, salud, diario y Ajustes. Lo de la clase sigue igual (música, temporizador,
pizarra, quiz…). El PIN se escribe en una ventana, nunca se dice en voz alta; se guarda como huella (PBKDF2), no el PIN.
"""
import hashlib
import hmac
import os
import re

ITER = 120_000
MAX_TRIES = 5
WAIT_SECS = 300

PROTECTED = re.compile(
    r"\b(?:notas?|calificaci\w*|califica\w*|promedios?|boletin\w*|planilla|observador|seguimiento|anotaci\w*|disciplin\w*|"
    r"comportamiento|asistencia|faltas?|inasistencia\w*|ausencias?|acudientes?|padres de familia|telefonos?|celulares?|"
    r"direccion(?:es)?|piar|diagnostico|correos?|email|bandeja|mensajes?|whatsapps?|telegram|chats?|contrasenas?|claves?|"
    r"finanzas|gastos?|gaste|presupuesto|saldo|banco|deudas?|pagos?|salud|medicamentos?|citas? medicas?|diario|historial|"
    r"ajustes|configuracion|respaldo|copia de seguridad|biblioteca|envios|registro de envios|mis documentos|documentos)\b")
SAFE = re.compile(r"\b(?:nota musical|notas musicales|toma nota|tomar nota|nota de voz|bloquea|desbloquea|candado|pin)\b")
PATHS = ("/ajustes", "/aula", "/docente", "/documentos", "/envios", "/salud", "/mi-dia", "/archivo/", "/centro")


def make_hash(pin, salt=None):
    salt = salt or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", str(pin).encode("utf-8"), salt, ITER)
    return salt.hex() + "$" + h.hex()


def check(pin, stored):
    try:
        salt_hex, h_hex = str(stored).split("$", 1)
        h = hashlib.pbkdf2_hmac("sha256", str(pin).encode("utf-8"), bytes.fromhex(salt_hex), ITER)
        return hmac.compare_digest(h.hex(), h_hex)
    except (ValueError, TypeError):
        return False


def valid_pin(pin):
    return bool(re.fullmatch(r"\d{4,8}", str(pin or "")))


def is_protected(t, has_student_name=False):
    """¿La orden (normalizada) toca algo privado?"""
    if SAFE.search(t) and not PROTECTED.search(SAFE.sub(" ", t)):
        return False
    return bool(PROTECTED.search(t)) or bool(has_student_name)


def path_protected(path):
    return any(str(path or "").startswith(p) for p in PATHS)


__all__ = ["ITER", "MAX_TRIES", "WAIT_SECS", "PROTECTED", "PATHS", "make_hash", "check", "valid_pin", "is_protected", "path_protected"]
