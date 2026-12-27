"""12.124: la parada de emergencia: Ctrl+Alt+Fin o «parada de emergencia». Jarvis suelta todo y no hace nada más hasta «reanuda».

Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import re
import time

import aprobaciones
from nucleo import J

alto124 = {"on": False, "t": 0.0}
_ON124 = re.compile(r"^(?:jarvis\s+)?(?:parada de emergencia|para todo|deten todo|detente todo|congela todo|freno de emergencia|alto total)(?: ya)?$")
_OFF124 = re.compile(r"^(?:jarvis\s+)?(?:reanuda(?: todo)?|quita la parada(?: de emergencia)?|sal de la parada(?: de emergencia)?|puedes seguir)$")


def alto124_go(por="voz"):
    """Cada freno por separado: si uno falla, los demás igual se aplican."""
    if alto124["on"]:
        return
    alto124.update(on=True, t=time.time())
    J.pending.update(skill=None, args=None, expires=0)

    def proyectos():
        for ctl in list(J.project_runs.values()):
            ctl["cancel"] = True

    def permisos():
        for i in list(aprobaciones.pending()):          # lo que esperaba tu «sí» ya no se puede aprobar
            aprobaciones.resolve(i["id"], False, "parada")
        J.socketio.emit("approvals", {"pending": aprobaciones.pending()})
    for fn in (lambda: J.stop_speech(log=False), J.web123_stop, lambda: J.rec123.update(on=False, pasos=[]), lambda: J.live_stop("parada de emergencia"),
               proyectos, permisos, lambda: J.v4_cancel("Parada de emergencia.") if J.cmp4["on"] else None, lambda: J.ex124_stop(), lambda: J.en128_stop(),
               lambda: J.gr128_stop(acta=False), lambda: J.tw128_stop(), lambda: J.sv131_stop(), lambda: J.cp143_off(""), lambda: J.pr143_cierra("parada de emergencia"), lambda: J.tu143_corta(), lambda: J.db143_stop(), lambda: J.am143_stop(), lambda: J.fl144_stop(), lambda: J.cg145_stop(), lambda: J.sa132_stop(), lambda: J.pr132_stop(), lambda: J.gy133_stop(), lambda: J.gy134_cerrar(), lambda: J.gu137_stop(), lambda: J.md137_stop()):
        try:
            fn()
        except Exception as e:                          # noqa: BLE001
            J.log_terminal(f"Parada de emergencia: {e}", "AVISO")
    aprobaciones.log("hecha", texto=f"Parada de emergencia ({por})")
    J.log_terminal("PARADA DE EMERGENCIA: no hago nada hasta que digas «reanuda».", "ALTO")
    J.notice_add("Parada de emergencia activa. Di o escribe «reanuda» para seguir.", "aviso", "ALTO")
    J.reply("Paré todo. No hago nada más hasta que digas «reanuda».", "ALTO")


def alto124_off():
    alto124["on"] = False
    aprobaciones.log("hecha", texto="Fin de la parada de emergencia")
    J.reply("Listo, sigo. Lo que estaba a medias no se retoma solo: pídemelo otra vez.", "ALTO")


def alto124_gate(t):
    """Lo primero de cada orden. → True si ya quedó atendida."""
    if _ON124.match(t):
        alto124_go()
        return True
    if not alto124["on"]:
        return False
    if _OFF124.match(t) and getattr(J._tl, "via", None) not in ("enlace", "mcp", "tarea"):
        alto124_off()
        return True
    J.reply("Estoy en parada de emergencia. Di «reanuda» para seguir.", "ALTO")
    return True


def registro124_voice(text, t):
    """«¿Está intacto el registro?»: comprueba que nadie haya borrado ni cambiado líneas de lo que Jarvis hizo."""
    if not re.match(r"^(?:jarvis\s+)?(?:(?:esta intacto|revisa|verifica|comprueba) (?:el |tu )?registro(?: de (?:acciones|aprobaciones))?|(?:alguien|han) (?:toco|tocado) (?:el|tu) registro)$", t):
        return False
    n, malas = aprobaciones.revisar_registro()
    J.reply(f"El registro está intacto: {n} acciones selladas, ninguna cambiada." if n and not malas else "Todavía no hay acciones selladas en el registro." if not malas else
            f"Ojo: {len(malas)} líneas del registro no cuadran; la primera está en {malas[0][0]}, línea {malas[0][1]}. Alguien o algo las cambió.", "REGISTRO")
    return True


__all__ = ["registro124_voice", "alto124", "alto124_go", "alto124_off", "alto124_gate"]
