"""12.158: permisos por programa: «nunca mires mi WhatsApp», «pídeme permiso en cada clic en Excel», «¿qué programas no puedes ver?».

Un programa con «nunca» no se mira, no se lee ni se toca, y si se ve en una captura va tapado de negro. Con «pregunta», cada clic y
cada texto esperan tu «sí». La lógica está en permisosapp.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import manos as MN
import permisosapp as PA
import skills
from nucleo import J

_O158 = "PERMISOS"
_pa_cache158 = {"txt": None, "r": []}


def pa158_reglas():
    t = str(J.settings.get("app_rules") or "")
    if t != _pa_cache158["txt"]:
        _pa_cache158.update(txt=t, r=PA.lee(t))
    return _pa_cache158["r"]


class Privadas158:
    """Lo que Jarvis no mira: las ventanas privadas de siempre (claves, bancos, pagos) y los programas que tú digas."""

    def __init__(self, rx):
        self.rx, self.pattern = rx, rx.pattern

    def search(self, titulo):
        titulo = str(titulo or "")
        m = self.rx.search(titulo)
        if m or not titulo:
            return m
        rs = [r for r in pa158_reglas() if r["modo"] == PA.NUNCA]
        if not rs:
            return None
        if PA.regla(rs, "", titulo):
            return True
        try:
            return any(w["title"] == titulo and PA.regla(rs, w.get("proc") or "") for w in skills.list_windows()) or None
        except Exception:                               # noqa: BLE001
            return None


def pa158_de(exe, titulo=""):
    return PA.regla(pa158_reglas(), exe, titulo)


def pa158_pregunta(h, titulo=""):
    """¿Pediste aprobar cada clic en el programa de esa ventana?"""
    if not any(r["modo"] == PA.PREGUNTA for r in pa158_reglas()):
        return False
    from nucleo.manos124 import _back124
    return pa158_de(_back124().exe(h) or "", titulo) == PA.PREGUNTA


def pa158_permiso(h, titulo, it):
    """Como manos.permiso, y además «permiso» en los programas donde pediste aprobar cada clic."""
    p = MN.permiso(it)
    return "permiso" if p == "ok" and pa158_pregunta(h, titulo) else p


def pa158_ventanas():
    """[(x1, y1, x2, y2, ¿prohibida?)] de la de más arriba a la de más abajo."""
    import ctypes
    from ctypes import wintypes
    rs, out = [r for r in pa158_reglas() if r["modo"] == PA.NUNCA], []
    for w in skills.list_windows():
        if skills.user32.IsIconic(w["hwnd"]):
            continue
        r = wintypes.RECT()
        if skills.user32.GetWindowRect(wintypes.HWND(w["hwnd"]), ctypes.byref(r)):
            out.append((r.left, r.top, r.right, r.bottom, bool(PA.regla(rs, w.get("proc") or "", w["title"]))))
    return out


def pa158_tapa(img, x0=0, y0=0, escala=1.0):
    """Toda captura que va para la IA pasa por aquí. Si no se puede saber qué hay, y hay programas prohibidos, no se manda."""
    if not any(r["modo"] == PA.NUNCA for r in pa158_reglas()) or not J.IS_WIN:
        return img
    try:
        return PA.tapa(img, J.pa158_ventanas(), x0, y0, escala)[0]
    except Exception as e:                              # noqa: BLE001
        raise PermissionError("no pude comprobar si en la pantalla había un programa que me prohibiste ver, así que no la miré") from e


def permisos158_voice(text, t):
    p = PA.pide(text)
    if not p:
        return False
    k, n = p
    rs = pa158_reglas()
    if k == "lista":
        no, si = [r["n"] for r in rs if r["modo"] == PA.NUNCA], [r["n"] for r in rs if r["modo"] == PA.PREGUNTA]
        J.reply("Nunca miro ventanas de claves, bancos o pagos. " + (f"Tampoco: {', '.join(no)}. " if no else "") + (f"Te pido permiso en cada clic en: {', '.join(si)}. " if si else "") +
                ("" if rs else "No has puesto reglas para otros programas. Prueba con «nunca mires mi WhatsApp» o «pídeme permiso en cada clic en Excel»."), _O158)
        return True
    if getattr(J._tl, "remote", False):
        J.reply("Los permisos de los programas solo se cambian frente al computador.", _O158)
        return True
    if n == "este":
        try:
            h = skills.target_window()
            n = (skills._proc_name(skills._pid_of(h)) or "").rsplit(".", 1)[0] if h else ""
        except Exception:                               # noqa: BLE001
            n = ""
        if not n:
            J.reply("No sé a cuál programa te refieres. Dímelo por su nombre.", _O158)
            return True
    if k == "quita":
        if not any(PA.norm(r["n"]) == PA.norm(n) for r in rs):
            J.reply(f"No tenía ninguna regla para {n}.", _O158)
            return True
        J.apply_settings({"app_rules": PA.escribe(PA.pon(rs, n, ""))})
        J.reply(f"Listo, quité la regla de {n}.", _O158)
        return True
    J.apply_settings({"app_rules": PA.escribe(PA.pon(rs, n, k))})
    J.reply(f"Entendido: no miro ni toco {n}, y si aparece en una captura va tapado. Para quitarlo di «ya puedes ver {n}»." if k == PA.NUNCA else
            f"Entendido: en {n} te pido permiso antes de cada clic y de escribir. Para quitarlo di «ya puedes tocar {n}».", _O158)
    return True


__all__ = ["Privadas158", "pa158_reglas", "pa158_de", "pa158_pregunta", "pa158_permiso", "pa158_ventanas", "pa158_tapa", "permisos158_voice"]
