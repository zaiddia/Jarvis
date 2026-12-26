"""12.128: «haz una historieta de 6 viñetas sobre fracciones para 7A».

La IA escribe el guion, el generador de imágenes que tengas dibuja cada viñeta y Jarvis pone los textos encima. Se corrige hablando:
«cambia el texto de la viñeta 3: …», «cambia el dibujo de la viñeta 5». Sin generador, sale para que la dibujen los estudiantes.
La lógica está en historieta.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import os
import re
import threading
import time

import historieta as HI
from nucleo import J

hi128 = {"h": None, "t": 0.0, "pdf": ""}
_hi_lock128 = threading.Lock()


def _hi_dir128():
    return os.path.join(J.settings["output_dir"], "Historietas")


def hi128_guion(tema, n, curso=""):
    for vez in range(2):
        raw = J.ai_chat([{"role": "user", "content": HI.guion_prompt(tema, n, curso)}], json_mode=True, max_tokens=3000)
        try:
            h = HI.limpiar(J._extract_json(raw), n, tema)
        except Exception:                               # noqa: BLE001  (no era JSON)
            h = None
        if h:
            return h
    raise RuntimeError("la IA no escribió un guion que sirviera; inténtalo otra vez")


def hi128_draw(h, i, extra="", antes=None):
    """Dibuja la viñeta i. → "" o por qué no se pudo."""
    backends, msg = antes if antes is not None else J.image_backends(tema="")
    fails = []
    while backends:
        prov, cfg = backends[0]
        J.en128_check()
        try:
            raw, ext = J._one_image(prov, cfg, HI.dibujo_prompt(h, i) + (f" Cambio pedido: {extra}." if extra else ""), "1:1")
            d = os.path.join(_hi_dir128(), "Dibujos")
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, f"{time.strftime('%Y%m%d-%H%M%S')}-{i + 1}{ext}")
            with open(p, "wb") as f:
                f.write(raw)
            h["vinetas"][i]["img"] = p
            return ""
        except (J.AIError, ValueError) as e:
            fails.append((prov, getattr(e, "kind", "bad"), getattr(e, "why", "") or str(e)))
            J.im73_failed(prov, getattr(e, "kind", "bad"))
            backends.pop(0)
    return J.image_fail_text(fails) if fails else msg


def _hi_out128(h, frase):
    pdf, pngs = HI.guardar(h, _hi_dir128())
    for p in pngs + [pdf]:
        J.generated_files.add(p)
    hi128.update(h=h, t=time.time(), pdf=pdf)
    J.notify(f"{frase} Quedó en Historietas: {os.path.basename(pdf)}.", "HISTORIETA")
    return pdf


def hi128_make(tema, n=6, curso="", blanco=False):
    try:
        h = hi128_guion(tema, n, curso)
    except (J.AIError, RuntimeError) as e:
        J.notify(f"No pude escribir la historieta: {getattr(e, 'why', '') or e}.", "HISTORIETA")
        return ""
    why, hechas = "", 0
    if not blanco:
        backends = J.image_backends(tema="")
        backends = (list(backends[0]), backends[1])
        for i in range(len(h["vinetas"])):
            J.log_terminal(f"Historieta «{h['titulo']}»: dibujo la viñeta {i + 1} de {len(h['vinetas'])}", "HISTORIETA")
            why = hi128_draw(h, i, antes=backends)
            if why:
                break
            hechas += 1
    with _hi_lock128:
        n = len(h["vinetas"])
        msg = f"Lista la historieta «{h['titulo']}», de {n} viñetas."
        if why:
            msg += (f" Alcancé a dibujar {hechas}; las demás quedaron para dibujar a mano" if hechas else " Quedó con las viñetas en blanco, para que la dibujen tus estudiantes") + f", porque {why}."
        elif blanco:
            msg += " Las viñetas van en blanco para que la dibujen tus estudiantes."
        if h["respuesta"]:
            msg += f" La pregunta del final se responde así: {h['respuesta'].rstrip('.')}."
        return _hi_out128(h, msg + " Léela antes de usarla; para corregir di, por ejemplo, «cambia el texto de la viñeta 3: …» o «cambia el dibujo de la viñeta 3».")


def hi128_fix(c):
    h = hi128["h"]
    i = c[1] - 1
    if not 0 <= i < len(h["vinetas"]):
        return f"Esa historieta tiene {len(h['vinetas'])} viñetas."
    v = h["vinetas"][i]
    if c[0] == "texto":
        k = c[2] - 1
        if k > len(v["globos"]) or k > 1:
            return f"La viñeta {c[1]} tiene {len(v['globos'])} globos."
        with _hi_lock128:
            if k == len(v["globos"]):
                v["globos"].append({"quien": h["personajes"][0]["nombre"] if h["personajes"] and not k else "", "texto": "", "piensa": False})
            v["globos"][k]["texto"] = HI._t(c[3], 130)
            _hi_out128(h, f"Cambié el texto de la viñeta {c[1]}.")
        return ""

    def work():
        why = hi128_draw(h, i, c[2])
        if why:
            J.notify(f"No pude volver a dibujar la viñeta {c[1]}: {why}.", "HISTORIETA")
            return
        with _hi_lock128:
            _hi_out128(h, f"Cambié el dibujo de la viñeta {c[1]}.")
    J.start_job(f"Dibujando la viñeta {c[1]}", work, "historieta")
    return f"Vuelvo a dibujar la viñeta {c[1]}…"


def historieta128_voice(text, t):
    p = HI.pedido(text)
    if p:
        if not p["tema"]:
            J.reply("¿Sobre qué tema? Di, por ejemplo, «haz una historieta de 6 viñetas sobre fracciones para 7A».", "HISTORIETA")
            return True
        J.reply(f"Escribo {'y dejo para dibujar' if p['blanco'] else 'y dibujo'} una historieta de {p['n']} viñetas sobre {p['tema']}…", "HISTORIETA")
        J.start_job(f"Historieta: {p['tema'][:40]}", lambda: hi128_make(**p), "historieta")
        return True
    if hi128["h"] and time.time() - hi128["t"] < 7200 and re.search(r"\b(?:vineta|cuadro|escena)\b", t):
        c = HI.correccion(text)
        if c:
            msg = hi128_fix(c)
            if msg:
                J.reply(msg, "HISTORIETA")
            return True
    return False


__all__ = ["hi128", "hi128_guion", "hi128_draw", "hi128_make", "hi128_fix", "historieta128_voice"]
