"""12.93: partes pesadas que se cargan cuando se usan, no al abrir Jarvis.

Al abrir, Jarvis cargaba de una vez el control de ratón y teclado (que trae la visión por computador), los lectores
de PDF y de Word y el cliente de la IA local, aunque no los fuera a usar en ese momento. Eso es casi el 40 % del
tiempo de carga. Ahora queda en su lugar un «representante» que carga la librería la primera vez que algo la usa;
y un poco después de arrancar, en segundo plano, se cargan todas (así la primera vez tampoco espera).

Para el resto de Jarvis nada cambia: `x is None` sigue diciendo si la librería está instalada, y en cuanto se carga,
el representante se reemplaza por la librería real (o por None si no se pudo cargar, como antes).
"""
import importlib
import importlib.util
import threading

_ALL = []
_UNSET = object()


class Lazy:
    """Representa una librería (o un nombre dentro de ella) hasta que se usa."""

    def __init__(self, name, attr=None, setup=None):
        self._lz_name, self._lz_attr, self._lz_setup = name, attr, setup
        self._lz_val, self._lz_owners, self._lz_lock = _UNSET, [], threading.Lock()

    def _lz_get(self):
        if self._lz_val is _UNSET:
            with self._lz_lock:
                if self._lz_val is _UNSET:
                    try:
                        mod = importlib.import_module(self._lz_name)
                        if self._lz_setup:
                            self._lz_setup(mod)
                        val = getattr(mod, self._lz_attr) if self._lz_attr else mod
                    except Exception:                         # noqa: BLE001  (instalada pero rota: como si no estuviera)
                        val = None
                    self._lz_val = val
                    for module, gname in self._lz_owners:     # desde ya, la librería real (o None) en su lugar
                        if getattr(module, gname, None) is self:
                            setattr(module, gname, val)
        return self._lz_val

    def __getattr__(self, a):
        if a.startswith("_lz_"):
            raise AttributeError(a)
        v = self._lz_get()
        if v is None:
            raise ImportError(f"{self._lz_name} no está disponible")
        return getattr(v, a)

    def __call__(self, *a, **k):
        v = self._lz_get()
        if v is None:
            raise ImportError(f"{self._lz_name} no está disponible")
        return v(*a, **k)

    def __bool__(self):
        return self._lz_get() is not None

    def __repr__(self):
        return f"<{self._lz_name}{'.' + self._lz_attr if self._lz_attr else ''} (se carga al usarse)>"


def lazy(name, attr=None, setup=None, owner=None, gname=None):
    """La librería, o su representante si está instalada, o None si no está.
    owner/gname: el módulo y el nombre donde se guarda, para poner ahí la real en cuanto se cargue."""
    try:
        found = importlib.util.find_spec(name) is not None
    except Exception:                                         # noqa: BLE001
        found = False
    if not found:                                             # no se ve (o el ejecutable no lo dice): como antes
        try:
            mod = importlib.import_module(name)
            if setup:
                setup(mod)
            return getattr(mod, attr) if attr else mod
        except Exception:                                     # noqa: BLE001
            return None
    p = Lazy(name, attr, setup)
    if owner is not None and gname:
        p._lz_owners.append((owner, gname))
    _ALL.append(p)
    return p


def resolve_all():
    """Carga ya todas las que faltan (en segundo plano al arrancar; y en las pruebas, para que todo sea como antes)."""
    for p in list(_ALL):
        try:
            p._lz_get()
        except Exception:                                     # noqa: BLE001
            pass


def pending():
    return [p._lz_name for p in _ALL if p._lz_val is _UNSET]


__all__ = ["Lazy", "lazy", "resolve_all", "pending"]
