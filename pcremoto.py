"""12.143 (lógica pura): «Mi PC» en el celular: ver la pantalla del computador y tocarla. Las reglas de la sesión.

Solo por el canal cifrado de la app, en la misma wifi, con el ajuste encendido en el PC y tu PIN. Una sesión a la vez, que se cierra sola.
"""
import re
import secrets
import time

import agenteweb as AW

norm = AW.norm
SESION, TOQUES = 20 * 60, {"clic", "doble", "derecho", "mover", "arrastre", "rueda"}
TECLAS = {"enter": ["enter"], "borrar": ["backspace"], "suprimir": ["delete"], "tab": ["tab"], "esc": ["esc"], "arriba": ["up"], "abajo": ["down"], "izquierda": ["left"], "derecha": ["right"], "inicio": ["home"], "fin": ["end"],
          "avpag": ["pagedown"], "repag": ["pageup"], "ctrl+c": ["ctrl", "c"], "ctrl+v": ["ctrl", "v"], "ctrl+x": ["ctrl", "x"], "ctrl+z": ["ctrl", "z"], "ctrl+a": ["ctrl", "a"], "ctrl+g": ["ctrl", "g"], "ctrl+s": ["ctrl", "s"], "f5": ["f5"],
          "alt+tab": ["alt", "tab"], "win": ["win"], "win+d": ["win", "d"]}

_ON = re.compile(r"^(?:jarvis )?(?:activa|enciende|permite|dejame|deja|habilita|quiero) (?:ver |usar |manejar |controlar )?(?:mi |el )?(?:pc|computador|equipo|pantalla)(?: del (?:pc|computador))? (?:en|desde) (?:el|mi) celular$")
_OFF = re.compile(r"^(?:jarvis )?(?:desactiva|apaga|quita|no permitas|deshabilita|cierra|corta) (?:ver |usar |manejar |controlar )?(?:mi |el |la )?(?:pc|computador|equipo|pantalla)(?: del (?:pc|computador))? (?:en|desde|del) (?:el |mi )?celular$")


def orden(t):
    t = norm(t)
    return "on" if _ON.match(t) else "off" if _OFF.match(t) else None


class Puerta:
    """El PIN y la sesión: cinco intentos y espera; la sesión nueva saca a la anterior."""

    def __init__(self, reloj=time.time):
        self.t, self.s, self.vence, self.malos, self.espera = reloj, "", 0.0, 0, 0.0

    def entra(self, bien):
        """bien(): ¿el PIN es correcto? → (sesión, motivo)."""
        now = self.t()
        if now < self.espera:
            return "", f"Demasiados intentos. Espera {int((self.espera - now) // 60) + 1} minutos."
        if not bien():
            self.malos += 1
            if self.malos >= 5:
                self.malos, self.espera = 0, now + 300
                return "", "Demasiados intentos. Espera 5 minutos."
            return "", f"PIN equivocado. Quedan {5 - self.malos} intentos."
        self.malos, self.s, self.vence = 0, secrets.token_urlsafe(24), now + SESION
        return self.s, ""

    def vale(self, s):
        if not self.s or not isinstance(s, str) or not secrets.compare_digest(s.encode(), self.s.encode()) or self.t() > self.vence:
            return False
        self.vence = self.t() + SESION
        return True

    def cierra(self):
        abierta, self.s = bool(self.s) and self.t() <= self.vence, ""
        return abierta


def frac(v):
    """Una posición de 0 a 1. ValueError si no lo es."""
    x = float(v)
    if not 0 <= x <= 1:
        raise ValueError("fuera de la pantalla")
    return x


__all__ = ["orden", "Puerta", "frac", "TECLAS", "TOQUES", "SESION"]
