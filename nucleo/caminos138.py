"""12.138: el superagente aprende de cada encargo que sale bien: el siguiente parecido empieza con el camino que ya funcionó.

«¿Qué caminos aprendiste?», «muéstrame el camino 2», «cambia el camino 2: primero busca en mis archivos», «repite el camino 2 para 8B», «deshaz el
camino 2», «olvida el camino 2», «no aprendas de los encargos». La lógica está en caminos.py. Los nombres globales de Jarvis se usan como J.<nombre>.
"""
import caminos as CM
import aula
import seguimiento
from nucleo import J

_CO = "SUPERAGENTE"


def _cm_nombres138():
    """Los nombres de los estudiantes, para que no queden en lo que se guarda."""
    out = set()
    for c in set(aula.data.get("cursos", {})) | set(seguimiento.data):
        out |= set(aula.students(c)) | set(seguimiento.data.get(c, {}))
    return out


def cm138_antes(meta):
    """El camino para este encargo, o None."""
    if not J.settings.get("learn_paths", True) or J.priv["on"]:
        return None
    c = CM.busca(meta)
    if c:
        J.log_terminal(f"Superagente: ya hice algo parecido (camino {c['n']}, «{c['nombre']}»).", _CO)
    return c


def cm138_despues(meta, hist, bien, num=None):
    """Al terminar un encargo: guarda o mejora el camino. → lo que se agrega al aviso final."""
    if not J.settings.get("learn_paths", True) or J.priv["on"]:
        return ""
    tr, pedidos, nombres = CM.traza(hist), CM.cambios(hist), _cm_nombres138()
    viejo = CM.por_numero(num) if num else None
    if not bien:
        if viejo and CM.uso(num, False):
            return f" El camino {num} falló dos veces seguidas, así que dejo de usarlo."
        return ""
    if viejo:
        antes = viejo["turnos"][0] if viejo["turnos"] else 0
        mejora = CM.conviene_mejorar(tr, pedidos, viejo)
        CM.uso(num, True, len(tr))
        ahorro = f" Como ya había hecho uno parecido, fueron {len(tr)} pasos en vez de {antes}." if antes >= len(tr) + 2 else ""
        if not mejora:
            return ahorro
    elif len([x for x in tr if not x["mal"]]) < CM.MIN_PASOS:
        return ""                                          # muy corto: no hay nada que aprender
    else:
        ahorro = ""
    nuevo = None
    try:
        nuevo = CM.lee(J._extract_json(J.ai_chat([{"role": "user", "content": CM.prompt(CM.limpio(meta, nombres, 600), tr, pedidos, viejo)}], json_mode=True, max_tokens=700)), nombres)
    except Exception as e:                                 # noqa: BLE001  (sin IA queda lo básico)
        J.log_terminal(f"Superagente: aprendo el camino sin la IA ({str(getattr(e, 'why', '') or e)[:80]})", "AVISO")
    if not nuevo:
        nuevo = None if viejo else CM.basico(meta, tr, [CM.limpio(x, nombres) for x in pedidos], nombres)
    if not nuevo:
        return ahorro
    c, que = CM.guarda(CM.limpio(meta, nombres, 600), nuevo, tr, viejo, nombres)
    if que == "mejor":
        return ahorro + f" Mejoré el camino {c['n']} con lo de hoy."
    return f" Aprendí este camino (el {c['n']}) para la próxima."


def _uno138(num):
    c = CM.por_numero(num) if num else (CM.data["caminos"][-1] if CM.data["caminos"] else None)
    if not c:
        J.reply(f"No tengo un camino {num}. Di «¿qué caminos aprendiste?» para ver la lista." if num else "Todavía no he aprendido ningún camino.", _CO)
    return c


def _ver138(c):
    J.show(f"Camino {c['n']}: {c['nombre']}" + (" (en pausa)" if c["estado"] != "activo" else "") + "\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(c["pasos"], 1)) +
           ("\nPrefieres: " + "; ".join(c["prefiere"]) if c["prefiere"] else "") + ("\nEvita: " + "; ".join(c["evita"]) if c["evita"] else "") +
           f"\nSirvió {c['exitos']} {'vez' if c['exitos'] == 1 else 'veces'}; falló {c['fallas']}. Lo aprendí de: «{c['ejemplo'][:200]}»", _CO)


def caminos138_voice(text, t):
    o = CM.orden(text)
    if not o:
        return False
    if getattr(J._tl, "sa132", False) or getattr(J._tl, "via", None) in ("enlace", "mcp", "tarea"):
        return False
    k, num, tx = o
    if k in ("no", "si"):
        J.apply_settings({"learn_paths": k == "si"})
        J.reply("Listo, vuelvo a aprender de cada encargo que salga bien." if k == "si" else "Listo, no guardo ni uso caminos. Los que hay siguen ahí: di «olvida el camino…» para borrarlos.", _CO)
        return True
    if k == "lista":
        xs = CM.data["caminos"]
        if not xs:
            J.reply("Todavía ninguno. Cuando el superagente termine bien un encargo de varios pasos, guardo cómo lo hizo.", _CO)
            return True
        J.show("Caminos aprendidos:\n" + "\n".join(f"{c['n']}. {c['nombre']} — sirvió {c['exitos']} {'vez' if c['exitos'] == 1 else 'veces'}{' (en pausa)' if c['estado'] != 'activo' else ''}" for c in xs), _CO)
        J.reply(f"He aprendido {len(xs)}: " + "; ".join(f"{c['n']}, {c['nombre']}" for c in sorted(xs, key=lambda c: -c["exitos"])[:5]) + (". Los demás están en el chat." if len(xs) > 5 else "."), _CO)
        return True
    c = _uno138(num)
    if not c:
        return True
    if k == "ver":
        _ver138(c)
        J.reply(f"El camino {c['n']}, {c['nombre']}, tiene {len(c['pasos'])} pasos. Te lo dejé en el chat.", _CO)
    elif k == "olvida":
        CM.olvida(c)
        J.reply(f"Listo, olvidé el camino {c['n']}: {c['nombre']}.", _CO)
    elif k == "deshace":
        J.reply(f"Listo, el camino {c['n']} volvió a como estaba antes." if CM.deshace(c) else f"El camino {c['n']} no tiene cambios que deshacer.", _CO)
    elif k == "cambia":
        x = CM.limpio(tx, _cm_nombres138())
        n = CM.lee({"nombre": c["nombre"], "pasos": c["pasos"], "evita": c["evita"], "prefiere": [x] + c["prefiere"]})
        if not n or x not in n["prefiere"]:
            J.reply("Eso no lo puedo dejar fijo en un camino: enviar, borrar, pagar o saltarme un permiso te lo pregunto cada vez.", _CO)
            return True
        CM.guarda("", n, [], c)
        c["estado"], c["seguidas"] = "activo", 0
        CM.save()
        J.reply(f"Listo, en el camino {c['n']} desde ahora: {x}. Si no te gusta, di «deshaz el camino {c['n']}».", _CO)
    elif k == "repite":
        if J.state.get("ai") != "ok":
            J.reply("Para eso necesito la IA conectada.", _CO)
        else:
            c["estado"] = "activo"
            J.sa138_lanza(f"{c['ejemplo']}" + (f" (Esta vez cambia esto: {tx}. Vale más que lo anterior.)" if tx else ""), t, c["n"], f"Voy por el camino {c['n']}, {c['nombre']}. Te aviso al terminar.")
    return True


def caminos138_start():
    CM.configure(J.CONFIG_DIR)


__all__ = ["cm138_antes", "cm138_despues", "caminos138_voice", "caminos138_start"]
