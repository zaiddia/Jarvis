"""Arma la base de carriles y señales de Colombia con los datos libres de OpenStreetMap (ODbL, © colaboradores de OpenStreetMap).

    pip install osmium
    python android/herramientas/colombia.py colombia-latest.osm.pbf app/src/main/assets/js/mapa

El archivo .osm.pbf sale de https://download.geofabrik.de/south-america/colombia.html
Escribe co_senales.json y co_carriles.json, por casillas de 0,05 grados. Cada punto va en cienmilésimas de grado desde la esquina de su casilla."""
import json
import math
import os
import re
import sys
import time

import osmium

CEL = 0.05
CLASES = ["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street"]
TIPOS = {"traffic_signals": 0, "stop": 1, "give_way": 2, "speed_camera": 3}


def casilla(x, y):
    return math.floor(x / CEL + 1e-9), math.floor(y / CEL + 1e-9)


def num(t):
    m = re.match(r"\s*(\d+)", t or "")
    return int(m.group(1)) if m else 0


def aligera(p, tol=0.00003):
    """Quita los puntos que casi no cambian la línea (unos 3 metros)."""
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    el = math.hypot(dx, dy)
    peor, k = 0, 0
    for i in range(1, len(p) - 1):
        q = p[i]
        d = abs(dx * (a[1] - q[1]) - dy * (a[0] - q[0])) / el if el else math.hypot(q[0] - a[0], q[1] - a[1])
        if d > peor:
            peor, k = d, i
    return aligera(p[:k + 1], tol)[:-1] + aligera(p[k:], tol) if peor > tol else [a, b]


class Lee(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.sen, self.car, self.giros, self.nom = {}, {}, [""], [""]
        self.ng, self.nn = {"": 0}, {"": 0}
        self.cuenta = {"señales": 0, "tramos": 0, "con giros": 0}

    def node(self, n):
        t = n.tags
        if not t:
            return
        k = TIPOS.get(t.get("highway", ""))
        if k is None:
            k = 4 if t.get("railway") == "level_crossing" else 5 if t.get("barrier") == "toll_booth" else None
        if k is None:
            return
        x, y = n.location.lon, n.location.lat
        c = casilla(x, y)
        v = num(t.get("maxspeed"))
        if k == 5:
            v = self.indice(self.nom, self.nn, t.get("name", "")[:60])
        d = t.get("direction", "") or t.get("traffic_signals:direction", "")
        s = 1 if d == "forward" else 2 if d == "backward" else 0
        self.sen.setdefault("%d_%d" % c, []).extend([k, round((x - c[0] * CEL) * 1e5), round((y - c[1] * CEL) * 1e5), v, s])
        self.cuenta["señales"] += 1

    @staticmethod
    def indice(lista, donde, t):
        if t not in donde:
            donde[t] = len(lista)
            lista.append(t)
        return donde[t]

    def way(self, w):
        t = w.tags
        h = t.get("highway", "")
        base = h.replace("_link", "")
        if base not in CLASES or t.get("area") == "yes":
            return
        giros, n, vel = t.get("turn:lanes", ""), num(t.get("lanes")), num(t.get("maxspeed"))
        giros = giros[:120] if "|" in giros else ""
        if not (giros or ((n or vel) and CLASES.index(base) < 5)):
            return
        ow = t.get("oneway") in ("yes", "1", "-1") or t.get("junction") == "roundabout" or base == "motorway"
        try:
            p = [(q.lon, q.lat) for q in w.nodes if q.location.valid()]
        except osmium.InvalidLocationError:
            return
        if t.get("oneway") == "-1":
            p.reverse()
        if len(p) < 2:
            return
        p = aligera(p)
        g = self.indice(self.giros, self.ng, giros)
        cab = CLASES.index(base) + (8 if ow else 0) + (16 if h != base else 0)
        trozo = [p[0]]
        for a, b in zip(p, p[1:]):
            trozo.append(b)
            if casilla(*b) != casilla(*trozo[0]) or len(trozo) > 60:
                self.echa(trozo, cab, n, vel, g)
                trozo = [b]
        if len(trozo) > 1:
            self.echa(trozo, cab, n, vel, g)
        self.cuenta["con giros"] += bool(giros)

    def echa(self, p, cab, n, vel, g):
        c = casilla(*p[0])
        r, x, y = [cab, min(n, 9), min(vel, 130), g, len(p)], c[0] * CEL, c[1] * CEL
        ax, ay = 0, 0
        for q in p:
            X, Y = round((q[0] - x) * 1e5), round((q[1] - y) * 1e5)
            r += [X - ax, Y - ay]
            ax, ay = X, Y
        self.car.setdefault("%d_%d" % c, []).extend(r)
        self.cuenta["tramos"] += 1


def main(entra, sale):
    lee = Lee()
    lee.apply_file(entra, locations=True)
    hoy = time.strftime("%Y-%m-%d")
    for nombre, d in (("co_senales", {"f": hoy, "n": lee.nom, "c": lee.sen}), ("co_carriles", {"f": hoy, "g": lee.giros, "c": lee.car})):
        r = os.path.join(sale, nombre + ".json")
        with open(r, "w", encoding="utf-8") as f:
            json.dump(d, f, separators=(",", ":"), ensure_ascii=False)
        print(nombre, os.path.getsize(r) // 1024, "KB")
    print(json.dumps(lee.cuenta, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
