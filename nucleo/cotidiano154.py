"""12.154: lo de todos los días, al instante y sin gastar IA: «se me fueron 12 mil en el bus», «está muy duro, bájale», «lee lo que copié», «abre lo último
que descargué», «repite lo que dijiste». Las formas de decirlo están en cotidiano.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import time

import cotidiano as CO
import responder
import skills
from nucleo import J

_COPIADO154 = re.compile(r"^(?:jarvis )?(lee(?:me)?|resume(?:me)?|corrige(?:me)?(?: la ortografia de)?|traduce(?:me)?|explica(?:me)?|mejora|que dice) (?:lo que (?:tengo )?(?:copie|copiado|acabo de copiar)|el texto (?:que copie|copiado)|el portapapeles)(?: al? (ingles|frances|portugues|italiano|aleman|espanol))?$")
_BAJADO154 = re.compile(r"^(?:jarvis )?(?:(abre|abreme|muestra|muestrame|ver)|(donde (?:esta|quedo)|cual es|que fue)) (?:el (?:ultimo )?archivo|lo ultimo|el (?:ultimo )?(?:pdf|documento)|la ultima (?:descarga|foto)|lo) ?(?:que )?(?:acabo de (?:bajar|descargar)|(?:me )?(?:descargue|baje)|descargado|bajado)?$")
_REPITE154 = re.compile(r"^(?:jarvis )?(?:(?:me )?repite(?:me|lo)?(?: (?:eso|lo ultimo|lo que (?:me )?dijiste|por favor|otra vez))?|que (?:me )?dijiste|que fue lo que dijiste|como dijiste|no (?:te )?(?:oi|entendi|escuche)(?: bien)?,? repite(?:lo)?|dilo (?:otra vez|de nuevo))$")
_PROGRAMA154 = (".exe", ".msi", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".scr", ".com", ".lnk", ".reg", ".jar", ".hta", ".msix", ".appx")


def _co_descargas154():
    d = os.path.join(os.path.expanduser("~"), "Downloads")
    try:
        L = [os.path.join(d, f) for f in os.listdir(d) if not f.startswith((".", "~$")) and not f.lower().endswith((".crdownload", ".part", ".tmp", ".ini"))]
        return sorted((p for p in L if os.path.isfile(p)), key=os.path.getmtime, reverse=True)
    except OSError:
        return []


_DIRECTAS154 = {"tema_windows", "volumen", "brillo", "multimedia", "buscar_archivo", "spotify", "captura"}
_PROM154 = re.compile(r"^(?:jarvis )?(?:saca|sacame|calcula|calculame|dame|cual es|cuanto es)(?:me)? (?:el )?promedio (?:de|entre)\b")
_MIC154 = re.compile(r"^(?:jarvis )?(?:(apaga|desactiva|pausa|silencia|cierra|mutea)|(enciende|prende|activa|abre|reanuda)) (?:el |tu |mi )?(?:microfono|mic)$")
_CEL154 = re.compile(r"^(?:jarvis )?(?:conecta|vincula|empareja|enlaza|como conecto) (?:el|mi|con el|con mi) (?:celular|telefono|movil)$")


def cotidiano154_directo(text, t):
    if _PROM154.match(t):
        n = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", text)]
        if len(n) > 1 and not re.search(r"\b\d{1,2}\s?[a-dA-D]\b", text):          # «el promedio de 7A» es otra cosa
            J.reply(f"El promedio de esos {len(n)} números es {sum(n) / len(n):.2f}.".replace(".", ",", 1).replace(",00", ""), "MATE")
            return True
    m = _MIC154.match(t)
    if m and not getattr(J._tl, "remote", False):
        on = bool(m.group(2))
        if bool(J.settings["mic_enabled"]) != on:
            J.toggle_mic("me lo pediste")
        J.reply("Micrófono encendido: te escucho." if on else "Micrófono apagado. Para encenderlo, pulsa su botón en el HUD o escríbeme «enciende el micrófono».", "MICRÓFONO")
        return True
    if _CEL154.match(t) and not getattr(J._tl, "remote", False):
        J.open_settings_window()
        J.reply("Te abrí Ajustes. En la sección Windows y celular enciende el panel del celular y sale un código QR; en la app de Jarvis, pestaña PC, toca «Escanear el QR». Los dos en la misma wifi.", "CELULAR")
        return True
    m = _COPIADO154.match(t)
    if m and not getattr(J._tl, "remote", False):
        try:
            c = str(skills.pyperclip.paste() or "").strip()
        except Exception:                               # noqa: BLE001
            c = ""
        if len(c) < 2:
            J.reply("No tienes nada copiado. Selecciona el texto, pulsa Ctrl+C y vuelve a pedírmelo.", "TEXTO")
        elif responder.secreto(c):
            J.reply("Lo que copiaste parece una clave o una tarjeta, así que no lo leo.", "TEXTO")
        elif m.group(1).startswith(("lee", "que dice")):
            J.reply(c[:3000], "TEXTO")
        else:
            v = m.group(1).split()[0]
            v = {"corrige": "corrige la ortografía de", "corrigeme": "corrige la ortografía de", "resumeme": "resume", "traduceme": "traduce", "explicame": "explica"}.get(v, v)
            antes, J._tl.nl_tried = getattr(J._tl, "nl_tried", ""), J.normalize(f"{v} este texto: {c[:6000]}")      # ya se sabe qué pide: que no lo «traduzca» a otra orden
            try:
                J.answer_question_streaming(f"{v} este texto{' al ' + m.group(2) if m.group(2) else ''}: {c[:6000]}")
            finally:
                J._tl.nl_tried = antes
        return True
    m = _BAJADO154.match(t)
    if m and re.search(r"\b(?:bajar|descargar|descargue|baje|descarga|descargado|bajado)\b", t) and not getattr(J._tl, "remote", False):
        L = _co_descargas154()
        if "pdf" in t:
            L = [p for p in L if p.lower().endswith(".pdf")]
        elif "foto" in t:
            L = [p for p in L if p.lower().endswith((".jpg", ".jpeg", ".png", ".heic", ".webp"))]
        if not L:
            J.reply("No encuentro nada en tus Descargas.", "ARCHIVOS")
            return True
        n = os.path.basename(L[0])
        J.ar124.update(hits=L[:5], t=time.time())       # «abre el segundo», «ábrelo»
        if m.group(2):
            J.reply(f"Lo último que bajaste es «{n}», en Descargas. Di «ábrelo» si lo quieres ver.", "ARCHIVOS")
        elif n.lower().endswith(_PROGRAMA154):
            J.reply(f"Lo último que bajaste es «{n}», que es un programa: ese ábrelo tú si confías en él. Está en Descargas.", "ARCHIVOS")
        else:
            J.reply(f"Te abro «{n}»." if J._open_doc(L[0]) else f"Lo último que bajaste es «{n}». Está en Descargas.", "ARCHIVOS")
        return True
    if _REPITE154.match(t):
        x = next((y for y in reversed(J.chat_buffer) if y.get("role") == "jarvis" and str(y.get("text") or "").strip()), None)
        J.reply(x["text"] if x else "Todavía no te he dicho nada.", "JARVIS")
        return True
    return False


def cotidiano154(text, t, tarde=False):
    """Se llama dos veces: al principio (lo que otra regla entendería mal) y, con tarde=True, cuando ninguna regla reconoció la frase. → True si quedó atendida."""
    if getattr(J._tl, "nl_pass", False) or J._st.get("session") or J._st.get("convo"):
        return False
    if not tarde and (CO.CONTEXTO.match(CO.limpia(t)) or any(x["skill"] and time.time() < x["expires"] for x in (J.followup, J.pending))):
        return False
    if cotidiano154_directo(text, t):
        return True
    o = CO.traduce(text)
    if not o or J.normalize(o) == t or o != "cancela el temporizador" and J.nl_risky(o, t):      # borrar, enviar, pagar…: que lo confirme la comprensión de siempre
        return False
    for i, p in enumerate(x.strip() for x in o.split("⏵")):
        d = skills.parse(p)                             # una acción del PC va derecho: con una imagen reciente, «pon el modo claro» no es para la imagen
        if not (J.run_skill(*d) or True if d and d[0] in _DIRECTAS154 else J.nl_run(p)) and not i:
            return False
    J.log_terminal(f"«{text.strip()}» → «{o}»", "COMPRENSIÓN")
    return True


__all__ = ["cotidiano154", "cotidiano154_directo"]
