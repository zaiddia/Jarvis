"""12.110: orbe 3D y orbe que palpita con la voz de Jarvis (lógica pura en orbe110.py; el dibujo en static/js/orbe3d.js).

Cada frase de voz se genera en paralelo (mientras suena la anterior); ahí mismo se calcula su ritmo y, cuando la frase
empieza a sonar, se le manda al HUD y al orbe flotante («tts_env»). Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import orbe110 as OB
from nucleo import J


def ob110_env(path):
    """Ruta del audio de una frase → lista de niveles (o [] si no se pudo leer)."""
    try:
        if str(path).lower().endswith(".wav"):
            with open(path, "rb") as f:
                got = OB.from_wav_bytes(f.read())
            if got:
                return OB.envelope(got[0], got[1])
        if J.pygame is None or not J.pygame.mixer.get_init():
            return []
        import pygame.sndarray
        snd = J.pygame.mixer.Sound(path)
        rate = J.pygame.mixer.get_init()[0]
        return OB.envelope(pygame.sndarray.array(snd), rate)
    except Exception as e:                              # noqa: BLE001
        J.log_terminal(f"Orbe: no pude leer el ritmo de la voz ({str(e)[:80]}).", "AVISO")
        return []


def ob110_synth(item):
    """Genera la frase (como siempre) y, si el orbe late con la voz, calcula su ritmo de una vez (en paralelo)."""
    path, delete = J._synthesize(item)
    if path and J.settings.get("orb_beat") and not item.get("prompt"):
        item["env"] = J.ob110_env(path)
    return path, delete


def ob110_play(item):
    """Justo antes de que suene: el ritmo de la frase, para el HUD y el orbe flotante."""
    env = item.get("env")
    if env and J.settings.get("orb_beat"):
        J.socketio.emit("tts_env", {"fps": OB.FPS, "v": env})
        J.on114_feed(env, OB.FPS)                                              # 12.114: el orbe nativo late igual


def orbe110_voice(text, t):
    k = OB.voice(t)
    if not k:
        return False
    if k == "3d_on":
        J.apply_settings({"orb_3d": True, "orb_beat": True})
        J.reply("Listo, profesor: orbe 3D activado, y late con mi voz cuando hablo.", "ORBE")
    elif k == "3d_off":
        J.apply_settings({"orb_3d": False})
        J.reply("Listo: volví al orbe de siempre.", "ORBE")
    elif k == "beat_on":
        J.apply_settings({"orb_beat": True})
        J.reply("Listo: el orbe palpita al ritmo de lo que digo.", "ORBE")
    else:
        J.apply_settings({"orb_beat": False})
        J.reply("Listo: el orbe ya no se mueve con mi voz.", "ORBE")
    J.socketio.emit("settings_updated", J.public_settings())          # el HUD y el orbe flotante cambian al instante
    return True


__all__ = ["ob110_env", "ob110_synth", "ob110_play", "orbe110_voice"]
