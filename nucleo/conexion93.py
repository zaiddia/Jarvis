"""12.93: la conexión con la IA de internet, lista antes de preguntar.

Antes, cada pregunta a la IA de internet abría una conexión nueva y segura (TCP + TLS): unas décimas de segundo
antes de poder siquiera enviar la pregunta. Ahora:
  · la conexión se guarda y se vuelve a usar en la pregunta siguiente (si la IA la cerró, se abre otra sin que se note);
  · apenas usted dice «Jarvis», mientras todavía habla, se abre la conexión con la IA que esté usando.
Si en la red hay un proxy (p. ej. en el colegio), se sigue usando el camino de siempre (urllib), que sabe usarlo.
Ajustes: «net_keepalive» (encendido de fábrica).
"""
import http.client
import io
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from nucleo import J

CX_IDLE_MAX = 45            # segundos: una conexión guardada más vieja que esto no se usa (los servidores las cierran)
CX_PER_HOST = 3
cx93 = {"idle": {}, "lock": threading.Lock(), "ctx": None, "stats": {"nuevas": 0, "reusadas": 0, "precalentadas": 0},
        "warming": set()}


def _cx_ctx():
    if cx93["ctx"] is None:
        cx93["ctx"] = ssl.create_default_context()           # los mismos certificados que usa urllib
    return cx93["ctx"]


def cx_key(url):
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        return None
    return p.scheme, p.hostname, p.port or (443 if p.scheme == "https" else 80)


def cx_direct(key):
    """¿Va directo (sin proxy)? Con proxy se usa urllib, que lo sabe atravesar."""
    try:
        prox = urllib.request.getproxies()
        if prox.get(key[0]) and not urllib.request.proxy_bypass(key[1]):
            return False
    except Exception:                                        # noqa: BLE001
        return False
    return True


def _cx_new(key, timeout):
    scheme, host, port = key
    if scheme == "https":
        return http.client.HTTPSConnection(host, port, timeout=timeout, context=_cx_ctx())
    return http.client.HTTPConnection(host, port, timeout=timeout)


def _cx_take(key):
    now = time.time()
    with cx93["lock"]:
        lst = cx93["idle"].get(key) or []
        while lst:
            t, conn = lst.pop()
            if now - t <= CX_IDLE_MAX and conn.sock is not None:
                return conn
            conn.close()
    return None


def _cx_put(key, conn):
    with cx93["lock"]:
        lst = cx93["idle"].setdefault(key, [])
        lst.append((time.time(), conn))
        while len(lst) > CX_PER_HOST:
            lst.pop(0)[1].close()


class CxResponse:
    """La respuesta, igual que la de urllib (leer, recorrer por líneas, «with»). Al cerrarla, si se leyó completa,
    la conexión vuelve a la reserva para la próxima pregunta."""

    def __init__(self, resp, conn, key):
        self._r, self._conn, self._key, self._done = resp, conn, key, False

    def __getattr__(self, a):
        return getattr(self._r, a)

    def __iter__(self):
        return iter(self._r)

    def read(self, *a):
        return self._r.read(*a)

    def readline(self, *a):
        return self._r.readline(*a)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    def close(self):
        if self._done:
            return
        self._done = True
        reusable = self._r.isclosed() and not self._r.will_close
        if reusable:
            _cx_put(self._key, self._conn)
        else:
            try:
                self._r.close()
            finally:
                self._conn.close()


def cx_open(method, url, headers, data, timeout):
    """Hace la petición por una conexión guardada (o nueva). → CxResponse; None = que la haga urllib (proxy,
    redirección…). Los errores salen como los de urllib (HTTPError, URLError, TimeoutError)."""
    if not J.settings.get("net_keepalive", True):
        return None
    key = cx_key(url)
    if key is None or not cx_direct(key):
        return None
    p = urllib.parse.urlsplit(url)
    path = (p.path or "/") + (f"?{p.query}" if p.query else "")
    for attempt in (0, 1):
        conn = _cx_take(key) if attempt == 0 else None
        reused = conn is not None
        if conn is None:
            conn = _cx_new(key, timeout)
        else:
            conn.timeout = timeout
            try:
                conn.sock.settimeout(timeout)
            except Exception:                                # noqa: BLE001
                pass
        try:
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
        except (http.client.RemoteDisconnected, http.client.BadStatusLine, BrokenPipeError,
                ConnectionResetError, ConnectionAbortedError) as e:
            conn.close()
            if reused:
                continue                                     # la guardada ya estaba cerrada: una nueva, sin que se note
            raise urllib.error.URLError(e)
        except (socket.timeout, TimeoutError):
            conn.close()
            raise
        except OSError as e:                                 # sin red, nombre que no existe, certificado…
            conn.close()
            if reused and not isinstance(e, ssl.SSLCertVerificationError):
                continue                                     # la guardada se dañó: una nueva
            raise urllib.error.URLError(e)
        cx93["stats"]["reusadas" if reused else "nuevas"] += 1
        if 300 <= resp.status < 400:                         # redirección: que la siga urllib
            resp.read()
            conn.close()
            return None
        if resp.status >= 400:
            body = resp.read()
            (_cx_put(key, conn) if not resp.will_close else conn.close())
            raise urllib.error.HTTPError(url, resp.status, resp.reason, resp.headers, io.BytesIO(body))
        return CxResponse(resp, conn, key)
    return None


def cx_warm(url):
    """Abre ya (en segundo plano) la conexión con ese servidor, para que la pregunta no tenga que esperarla."""
    key = cx_key(url or "")
    if key is None or not J.settings.get("net_keepalive", True) or not cx_direct(key):
        return False
    with cx93["lock"]:
        fresh = any(time.time() - t < CX_IDLE_MAX - 5 for t, _ in cx93["idle"].get(key) or [])
        if fresh or key in cx93["warming"]:
            return False
        cx93["warming"].add(key)

    def go():
        try:
            conn = _cx_new(key, 10)
            conn.connect()
            _cx_put(key, conn)
            cx93["stats"]["precalentadas"] += 1
        except Exception:                                    # noqa: BLE001  (si no hay red, la pregunta lo dirá)
            pass
        finally:
            with cx93["lock"]:
                cx93["warming"].discard(key)
    threading.Thread(target=go, daemon=True, name="conexion-ia").start()
    return True


def cx_ai_url(cfg=None):
    """La dirección de la IA de internet que está en uso (None si es la del equipo)."""
    try:
        cfg = cfg or J._ai_cfg()
    except Exception:                                        # noqa: BLE001
        return None
    kind = cfg.get("kind")
    if kind == "gemini":
        return J.GEMINI_BASE
    if kind in ("openai", "anthropic") and str(cfg.get("base", "")).startswith("https://"):
        return cfg["base"]
    return None


def cx_on_mode(mode):
    """Lo llama set_state: al oír «Jarvis» (o al empezar a escucharle), la conexión con la IA se va abriendo."""
    if mode in ("awaiting", "listening"):
        url = cx_ai_url()
        if url:
            cx_warm(url)
        if url != J.GEMINI_BASE and J.stt_refine_mode() == "gemini":     # 12.127: también la que transcribe, si es otra
            cx_warm(J.GEMINI_BASE)


__all__ = ["CX_IDLE_MAX", "cx93", "cx_key", "cx_direct", "CxResponse", "cx_open", "cx_warm", "cx_ai_url", "cx_on_mode"]
