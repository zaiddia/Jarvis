"""12.132: Jarvis aprende cómo te gusta cada trabajo: «así no, mis talleres llevan primero el objetivo».

Guarda una receta por clase de trabajo y la usa siempre que hace uno. Lo que deduce de una corrección te lo muestra antes de guardarlo;
«vuelve a la forma anterior de los talleres» deshace. La lógica está en formas.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import bitacora
import formas as FM
from nucleo import J


def fm132_ctx(texto, tipo=""):
    return FM.contexto(texto, tipo)


def _fm_guardar132(tipo, reglas):
    if not FM.poner(tipo, reglas):
        J.reply("Eso ya lo tenía así.", "FORMAS")
        return
    bitacora.add(f"Aprendí cómo haces {FM.TIPOS[tipo][0]}", "memoria", undo=lambda: FM.volver(tipo) is not None)
    J.reply(f"Aprendido. De ahora en adelante hago así {FM.TIPOS[tipo][0]}: {'; '.join(FM.reglas(tipo))}.", "FORMAS")


def fm132_proponer(tipo, reglas):
    """Muestra qué cambiaría y espera tu «sí». → False si no hay nada nuevo."""
    nuevas, fuera = FM.cambios(tipo, reglas)
    if not nuevas and not fuera:
        return False
    que = FM.TIPOS[tipo][0]
    txt = "; ".join([f"«{x}»" for x in nuevas] + [f"ya no «{x}»" for x in fuera])
    det = "\n".join([f"+ {x}" for x in nuevas] + [f"− {x}" for x in fuera])
    J.request_approval("forma", f"Aprender cómo haces {que}: {txt}"[:200], det, on_ok=lambda: _fm_guardar132(tipo, reglas), on_no=lambda: J.reply("Vale, no lo guardo.", "FORMAS"), ttl=3600,
                       say=f"¿Quieres que siempre haga así {que}: {txt}? Di «sí» o «no».")
    return True


def fm132_corregir(user, jarvis, correction, d):
    """La respuesta de la IA a tu corrección. → True si propuso una forma de trabajo."""
    tipo = FM.tipo_de(user) or FM.tipo_de(correction)
    rs = d.get("reglas") if isinstance(d, dict) else None
    rs = [str(x) for x in rs if str(x).strip()][:FM.MAX_REGLAS] if isinstance(rs, list) else []
    return bool(tipo and rs and fm132_proponer(tipo, rs))


def formas132_voice(text, t):
    o = FM.orden(text)
    if not o or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    if o[0] == "ensena":                                # lo ordenaste tú, con esas palabras
        _fm_guardar132(o[1], FM.reglas(o[1]) + [o[2]])
    elif o[0] == "corrige":
        if not fm132_proponer(o[1], FM.reglas(o[1]) + [o[2]]):
            J.reply("Eso ya lo tenía así.", "FORMAS")
    elif o[0] == "lista":
        J.reply("Todavía no me has enseñado ninguna. Dime, por ejemplo: «mis talleres llevan primero el objetivo»." if not FM.data else
                "Me enseñaste cómo haces " + ", ".join(f"{FM.TIPOS[k][0]} ({len(v['reglas'])} regla{'s' if len(v['reglas']) != 1 else ''})" for k, v in FM.data.items()) + ".", "FORMAS")
    elif o[0] == "como":
        rs = FM.reglas(o[1])
        J.reply(f"Así hago {FM.TIPOS[o[1]][0]}: {'; '.join(rs)}." if rs else f"Todavía no me has enseñado cómo te gustan {FM.TIPOS[o[1]][0]}.", "FORMAS")
    elif o[0] == "olvida":
        J.reply(f"Listo, olvidé cómo haces {FM.TIPOS[o[1]][0]}." if FM.olvidar(o[1]) else f"No tenía nada aprendido de {FM.TIPOS[o[1]][0]}.", "FORMAS")
    else:
        rs = FM.volver(o[1])
        J.reply("No tengo una versión anterior de eso." if rs is None else f"Volví a como estaba: {'; '.join(rs)}." if rs else f"Volví a como estaba: sin reglas para {FM.TIPOS[o[1]][0]}.", "FORMAS")
    return True


__all__ = ["fm132_ctx", "fm132_proponer", "fm132_corregir", "formas132_voice"]
