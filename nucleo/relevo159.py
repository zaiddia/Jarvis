"""12.159: relevo entre las IA. Si la tuya no ha dicho la primera palabra en unos segundos, se le pregunta también a otra que tengas lista y
contesta la que llegue primero. Antes había que esperar a que la primera se rindiera (hasta 10 segundos).

No se usa con la IA de tu equipo, con las que piensan a fondo, ni si apagaste el respaldo. Los nombres globales se usan como J.<nombre>."""
import queue
import threading
import time

from nucleo import J
from nucleo import auto155 as A155

re159 = {"veces": 0, "gano": 0}


def _espera159(cfg, trab):
    """Cuánto se le da a la tuya: el doble de lo que suele tardar, entre 2,5 y 6 segundos."""
    s = J.au155["seg"].get((cfg.get("ai_provider"), trab))
    return max(2.5, min(6.0, s[0] * 2)) if s and s[1] >= 2 else (3.5 if trab == "charla" else 5.0)


def _otra159(cfg, trab):
    if not J.settings.get("ai_relay", True) or not J.au155_on() or J._is_local_ai(cfg) or J.is_offline() or getattr(J._tl, "ia159", "") or \
            any(cfg.get(k) for k in ("heavy", "code", "backup")) or cfg["spec"].get("thinks") or cfg["spec"].get("custom") or getattr(J._tl, "think", "") == "high" or \
            str(J.settings.get("ai_backup_provider", "auto") or "off") == "off":
        return None
    for p in A155._nube155(trab, bool(getattr(J._tl, "nombres155", False) or getattr(J._tl, "c73_names", False))):
        if p != cfg.get("ai_provider") and not J.PROVIDERS[p].get("thinks") and p in J.c73_keys():
            c = J._ai_cfg({"ai_provider": p})
            return c if c.get("key") and c.get("model") else None
    return None


def carrera159(cfg, trab, primero, otro):
    """primero(): lo de siempre con la tuya. otro(cfg2): la misma pregunta a la segunda. → el resultado de la que conteste antes."""
    c2 = _otra159(cfg, trab)
    if c2 is None:
        return primero()
    q, tl = queue.Queue(), dict(J._tl.__dict__)

    def corre(n, fn):
        J._tl.__dict__.update(tl)
        cap = J._tl.ia159_cap = []                           # quién respondió se anota al final: solo la que ganó
        if n == 2:
            J._tl.wait150 = 20
        try:
            v = fn()
            q.put((n, (v, cap), None))
        except BaseException as e:                           # noqa: BLE001  (se vuelve a lanzar en el hilo que pregunta)
            q.put((n, None, e))
    t0 = time.time()
    threading.Thread(target=corre, args=(1, primero), daemon=True, name="ia-1").start()
    faltan, errores = {1}, {}
    try:
        r = q.get(timeout=_espera159(cfg, trab))
    except queue.Empty:
        re159["veces"] += 1
        J.log_terminal(f"{cfg['label']} se demora; le pregunto también a {c2['label']} y contesta la primera que llegue.", "IA")
        threading.Thread(target=corre, args=(2, lambda: otro(c2)), daemon=True, name="ia-2").start()
        faltan.add(2)
        r = None
    while True:
        if r is None:
            J.en128_check()                                  # la cancelaste mientras esperaba
            try:
                r = q.get(timeout=1.0)
            except queue.Empty:
                continue
        n, val, e = r
        r = None
        faltan.discard(n)
        if e is None:
            if n == 2:
                re159["gano"] += 1
                J.au155_mide(cfg, trab, time.time() - t0)      # a la tuya se le anota lo que ya llevaba: si sigue lenta, deja de ir primera
            val, cap = val
            if cap:
                J.ia125_note(cap[-1])
            return val
        errores[n] = e
        if not faltan:
            raise errores.get(1, e)


__all__ = ["re159", "carrera159"]
