"""12.135: si la IA de conversación dijo «¡hecho!» hablando de corrido y nadie hizo nada, Jarvis lo corrige enseguida.

La lógica está en honesto.py; las respuestas que no van de corrido se corrigen antes de decirlas, en nucleo/ia.py.
"""
import honesto
from nucleo import J


def honesto135_despues(text):
    """→ True si tuvo que corregir."""
    last = J.chat_history[-1] if J.chat_history else {}
    if last.get("role") != "assistant" or not honesto.promesa(text, last.get("content", "")):
        return False
    verdad = honesto.corregir(text, last["content"])
    last["content"] = verdad                            # que la IA no lo recuerde como hecho
    J.save_memory()
    J.reply("Me corrijo. " + verdad, "JARVIS")
    return True


__all__ = ["honesto135_despues"]
