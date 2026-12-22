"""12.119: «¿qué motores de IA tengo?» y «usa LM Studio»: Jarvis encuentra los motores de IA local ya abiertos en el
equipo (Ollama, LM Studio, Jan, KoboldCpp, llama.cpp, LocalAI, vLLM, GPT4All o la Local API de Locally Uncensored) y
se conecta al que usted escoja. Solo mira este mismo equipo (127.0.0.1); no instala nada. También en Ajustes.
"""
import concurrent.futures
import urllib.error
import urllib.request

import motores as MO
from nucleo import J

__all__ = ["mo119_scan", "mo119_use", "mo119_voice", "handle_motores"]
mo119 = {"last": []}


def _probe(spec):
    eid, _name, port, path, _kind = spec
    if port in MO.SKIP_PORTS:
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(MO.url(port, path), headers={"Accept": "application/json"}),
                                    timeout=.8) as r:
            return MO.found(eid, r.status, r.read(400000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return MO.found(eid, e.code, "")
    except Exception:                                                           # noqa: BLE001 (no hay nada en ese puerto)
        return None


def mo119_scan():
    """→ los motores que respondieron, en el orden de la lista."""
    with concurrent.futures.ThreadPoolExecutor(len(MO.ENGINES)) as ex:
        out = [x for x in ex.map(_probe, MO.ENGINES) if x]
    mo119["last"] = out
    return out


def mo119_use(eid):
    """Pone ese motor como la IA de Jarvis. → (ok, mensaje)."""
    items = [x for x in mo119_scan() if x["id"] == eid]
    name = next((e[1] for e in MO.ENGINES if e[0] == eid), eid)
    if not items:
        return False, f"No veo {name} abierto en este equipo. Ábralo (y cargue un modelo) y vuelva a pedírmelo."
    it = items[0]
    if it["clave"]:
        return False, (f"{it['nombre']} está abierto pero pide una clave. Póngala en Ajustes, en la IA «Personalizado», con la "
                       f"dirección {MO.base_url(it['puerto'])}. Por seguridad, las claves no se dicen ni se escriben en el chat.")
    if not it["modelos"]:
        return False, f"{it['nombre']} está abierto, pero no tiene ningún modelo cargado. Cargue uno y vuelva a pedírmelo."
    errors = J.apply_settings(MO.settings_for(it)) or []
    J.socketio.emit("settings_updated", J.public_settings())
    if errors:
        return False, "No pude cambiar la IA: " + "; ".join(errors)
    J.log_terminal(f"IA: ahora {it['nombre']} ({it['modelos'][0]}) en el puerto {it['puerto']}.", "IA")
    return True, f"Listo, ahora pienso con {it['nombre']} usando {it['modelos'][0]}. Para volver, elija otra IA en Ajustes."


def mo119_voice(text, t):
    cmd = MO.parse(t)
    if not cmd:
        return False
    if cmd[0] == "buscar":
        J.reply(MO.spoken(mo119_scan()), "IA")
        return True
    J.reply(mo119_use(cmd[1])[1], "IA")
    return True


@J.socketio.on("motores")
def handle_motores(data=None):
    """Ajustes: {"action": "buscar"} o {"action": "usar", "id": …}."""
    data = data or {}
    if data.get("action") == "usar":
        ok, msg = mo119_use(str(data.get("id") or ""))
        return {"ok": ok, "msg": msg, "motores": mo119["last"]}
    items = mo119_scan()
    return {"ok": True, "msg": MO.spoken(items), "motores": items}
