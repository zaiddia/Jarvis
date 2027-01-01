/* Andar sin internet: la base de carriles y señales de Colombia (© OpenStreetMap, ODbL) y las rutas que se calculan en el propio celular.
   Es solo lógica: no toca la pantalla ni el teléfono (se prueba con node). */
(function (G) {
  "use strict";
  const Jv = G.Jv, U = Jv.mundo, GP = Jv.gps, CEL = .05, K = ["sem", "pare", "ceda", "cam", "tren", "peaje"], CL = ["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street"];
  let SE = null, CA = null; const memo = {};
  function pon(sen, car) { SE = sen && sen.c ? sen : SE; CA = car && car.c ? car : CA; Object.keys(memo).forEach((k) => delete memo[k]); return !!SE; }
  const casilla = (p) => [Math.floor(p[0] / CEL + 1e-9), Math.floor(p[1] / CEL + 1e-9)];
  function abre(x, y) {
    const k = x + "_" + y; if (memo[k]) return memo[k]; const o = { puntos: [], vias: [] }, X = x * CEL, Y = y * CEL, s = SE && SE.c[k], c = CA && CA.c[k];
    if (s) for (let i = 0; i < s.length; i += 5) o.puntos.push({ id: k + ":" + i, k: K[s[i]], p: [X + s[i + 1] / 1e5, Y + s[i + 2] / 1e5], max: s[i] === 3 ? s[i + 3] : 0, nom: s[i] === 5 ? SE.n[s[i + 3]] || "" : "", dir: ["", "forward", "backward"][s[i + 4]] || "" });
    if (c) for (let i = 0; i < c.length;) { const [h, n, max, g, m] = c.slice(i, i + 5), pts = []; i += 5; let a = 0, b = 0; for (let j = 0; j < m; j++, i += 2) { a += c[i]; b += c[i + 1]; pts.push([X + a / 1e5, Y + b / 1e5]); } o.vias.push({ c: CL[h & 7], ow: !!(h & 8), ramal: !!(h & 16), n, max, giros: CA.g[g] || "", pts }); }
    return memo[k] = o;
  }
  /** Lo que hay a menos de «m» metros de un punto. */
  function cerca(p, m) { const o = { puntos: [], vias: [] }, d = m / 1e5 * 1.02, a = casilla([p[0] - d, p[1] - d]), b = casilla([p[0] + d, p[1] + d]); for (let x = a[0]; x <= b[0]; x++) for (let y = a[1]; y <= b[1]; y++) { const c = abre(x, y); c.puntos.forEach((q) => { if (GP.dist(p, q.p) < m) o.puntos.push(q); }); c.vias.forEach((v) => { for (let i = 1; i < v.pts.length; i++) if (U.cercaSeg([0, 0], U.local(p, v.pts[i - 1]), U.local(p, v.pts[i])).d < m) { o.vias.push(v); break; } }); } return o; }
  /** La vía con carriles conocidos que pasa por ahí, yendo hacia «h». */
  function via(p, h, tol, giros) { let m = null; cerca(p, tol).vias.forEach((v) => { if (giros && !v.giros) return; for (let i = 1; i < v.pts.length; i++) { const c = U.cercaSeg([0, 0], U.local(p, v.pts[i - 1]), U.local(p, v.pts[i])), r = GP.rumbo(v.pts[i - 1], v.pts[i]), g = v.ow || giros ? U.dif(r, h) : Math.min(U.dif(r, h), U.dif(r + 180, h)); if (c.d < tol && g < 35 && (!m || c.d + g * .1 < m.n)) m = { n: c.d + g * .1, v }; } }); return m && m.v; }
  /** A las calles sueltas del mapa les pone sus carriles, límites y señales. */
  function completa(dat, o, radio) {
    if (!SE) return dat; const B = cerca(o, radio); dat.vias.forEach((v) => { if (v.sabe) return; const i = v.pts.length >> 1, a = v.pts[Math.max(0, i - 1)], b = v.pts[i], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], q = via(m, GP.rumbo(a, b), 9); if (!q) return; v.max = v.max || q.max; if (q.n) { v.n = q.n; v.sabe = true; v.w = Math.max(v.ow ? 3.4 : 5.4, v.n * (v.imp >= 2 ? 3.3 : 2.9) + .5); } v.giros = v.giros || q.giros; });
    const ya = new Set(dat.puntos.map((q) => q.k + q.p.map((n) => n.toFixed(4)))); B.puntos.forEach((q) => { const c = q.k + q.p.map((n) => n.toFixed(4)); if (!ya.has(c)) dat.puntos.push(q); }); return dat;
  }
  /** Cámaras, peajes y trenes de una ruta, como los daría internet. */
  function enRuta(r) {
    if (!SE) return null; const c = new Set(); for (let s = 0; s <= r.m; s += 1500) { const [x, y] = casilla(GP.en(r, s).p); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) c.add((x + i) + "_" + (y + j)); }
    /* solo los que quedan dentro de la caja de algún tramo: mirar toda la ruta por cada punto sería lento */
    const caj = []; for (let i = 0; i < r.geo.length - 1; i += 40) { const t = r.geo.slice(i, i + 41), xs = t.map((p) => p[0]), ys = t.map((p) => p[1]); caj.push([Math.min(...xs) - 4e-4, Math.min(...ys) - 4e-4, Math.max(...xs) + 4e-4, Math.max(...ys) + 4e-4]); }
    const el = []; c.forEach((k) => { const [x, y] = k.split("_").map(Number); abre(x, y).puntos.forEach((q) => { if ((q.k === "cam" || q.k === "peaje" || q.k === "tren") && caj.some((b) => q.p[0] > b[0] && q.p[1] > b[1] && q.p[0] < b[2] && q.p[1] < b[3])) el.push({ lon: q.p[0], lat: q.p[1], tags: { [{ cam: "highway", peaje: "barrier", tren: "railway" }[q.k]]: "1", maxspeed: q.max || "", name: q.nom } }); }); }); return GP.camaras(r, { elements: el });
  }
  /** Los carriles de cada giro. Devuelve cuántos encontró. */
  function carriles(r) { let n = 0; if (!CA) return 0; r.man.forEach((m) => { if (m.carr || m.s < 40 || m.flecha === "fin") return; const e = GP.en(r, m.s - 25), v = via(e.p, e.h, 12, true); if (v) { m.carr = U.carriles(v.giros, m.flecha); if (m.carr) n++; } }); return n; }
  function limites(r) { if (!CA) return []; const o = []; for (let s = 0; s < r.m; s += 80) { const e = GP.en(r, s + 40), v = via(e.p, e.h, 10), k = v ? v.max : 0, u = o[o.length - 1]; if (u && u.max === k) u.b = s + 80; else o.push({ a: s, b: s + 80, max: k }); } return o; }
  /** La próxima cámara o peaje de frente cuando se maneja sin ruta. */
  function deFrente(p, h, m) { let q = null; cerca(p, m).puntos.forEach((x) => { if (x.k !== "cam" && x.k !== "peaje" && x.k !== "tren") return; const d = GP.dist(p, x.p), g = U.dif(GP.rumbo(p, x.p), h), lado = d * Math.sin(Math.min(90, g) * Math.PI / 180); if (g < 60 && lado < 30 && (!q || d < q.d)) q = Object.assign({ d }, x); }); return q; }

  // ------------------------------------------------------------------ rutas en el celular, con las calles descargadas
  const VEL = { motorway: 80, trunk: 60, primary: 42, secondary: 36, tertiary: 30, busway: 1, unclassified: 24, residential: 20, living_street: 10, service: 10, road: 20 }, MV = { carro: 1, moto: 1.1 };
  /** Las calles como red: cada nodo de OpenStreetMap con los que le siguen. */
  function red(vias) { const N = new Map(), ya = new Set(); const nodo = (id, p) => { let n = N.get(id); if (!n) N.set(id, n = { id, p, a: [] }); return n; }; vias.forEach((v) => { if (ya.has(v.id) || v.c === "busway") return; ya.add(v.id); for (let i = 1; i < v.pts.length; i++) { const a = nodo(v.nodos[i - 1], v.pts[i - 1]), b = nodo(v.nodos[i], v.pts[i]), d = GP.dist(a.p, b.p); a.a.push([b, d, v, 1]); b.a.push([a, d, v, v.ow ? 0 : 1]); } }); return N; }
  function pega(N, p, sale, libre) { let m = null; N.forEach((n) => { if (Math.abs(n.p[0] - p[0]) > .004 || Math.abs(n.p[1] - p[1]) > .004) return; n.a.forEach(([b, d, v, va]) => { if (!va && !libre) return; const c = U.cercaSeg([0, 0], U.local(p, n.p), U.local(p, b.p)); if (!m || c.d < m.d - .01) m = { d: c.d, a: n, b, v, L: d, t: c.t, p: U.global(p, c.p), dos: !v.ow || libre }; }); }); return m; }
  /** de, a: [lon, lat] → una ruta con la misma forma que las de internet, o null. */
  function ruta(vias, de, a, modo) {
    const pie = modo === "pie", bici = modo === "bici", N = red(vias), A = pega(N, de, true, pie), B = pega(N, a, false, pie); if (!A || !B || A.d > 400 || B.d > 400) return null;
    const ms = (v) => pie ? 1.35 : bici ? (v.imp >= 5 ? 2 : 4.2) : Math.max(8, v.max ? Math.min(v.max * .75, VEL[v.c] || 20) : VEL[v.c] || 20) * (MV[modo] || 1) / 3.6, tope = pie ? 1.35 : bici ? 4.2 : 25;
    const cost = new Map(), de0 = new Map(), hecho = new Set(), h = []; const mete = (f, n) => { let i = h.push([f, n]) - 1; while (i) { const j = (i - 1) >> 1; if (h[j][0] <= h[i][0]) break; [h[i], h[j]] = [h[j], h[i]]; i = j; } }, saca = () => { const r = h[0], u = h.pop(); if (h.length) { h[0] = u; let i = 0; for (;;) { let j = 2 * i + 1; if (j >= h.length) break; if (j + 1 < h.length && h[j + 1][0] < h[j][0]) j++; if (h[i][0] <= h[j][0]) break; [h[i], h[j]] = [h[j], h[i]]; i = j; } } return r; };
    const est = (n) => GP.dist(n.p, B.p) / tope, prueba = (n, c, ant, v) => { if (c < (cost.has(n) ? cost.get(n) : Infinity)) { cost.set(n, c); de0.set(n, [ant, v]); mete(c + est(n), n); } };
    prueba(A.b, A.L * (1 - A.t) / ms(A.v), null, A.v); if (A.dos) prueba(A.a, A.L * A.t / ms(A.v), null, A.v);
    const FIN = { p: B.p }; cost.set(FIN, Infinity); const remata = (n, x) => { const c = cost.get(n) + x; if (c < cost.get(FIN)) { cost.set(FIN, c); de0.set(FIN, [n, B.v]); } };
    if (A.v === B.v && A.a === B.a && A.b === B.b && (B.t >= A.t || A.dos)) { cost.set(FIN, Math.abs(B.t - A.t) * A.L / ms(A.v)); de0.set(FIN, [null, A.v]); }
    while (h.length) { const [f, n] = saca(); if (f >= cost.get(FIN)) break; if (hecho.has(n)) continue; hecho.add(n); if (n === B.a) remata(n, B.L * B.t / ms(B.v)); if (n === B.b && B.dos) remata(n, B.L * (1 - B.t) / ms(B.v)); const [, va] = de0.get(n), c = cost.get(n); n.a.forEach(([b, d, v, pasa]) => { if ((!pasa && !pie) || hecho.has(b) || (pie && v.c === "motorway")) return; prueba(b, c + d / ms(v) + (!pie && v !== va && v.nom !== va.nom ? 5 : 0), n, v); }); }
    if (cost.get(FIN) === Infinity) return null; const ca = []; let q = FIN; while (q) { const [ant, v] = de0.get(q); ca.unshift([q, v]); q = ant; }
    const geo = [A.p], por = []; ca.forEach(([n, v]) => { if (GP.dist(geo[geo.length - 1], n.p) > .5) { geo.push(n.p); por.push([v, n]); } }); if (geo.length < 2) return null; return termina(geo, por, cost.get(FIN), GP.dist(de, A.p));
  }
  const ORD = ["", "primera", "segunda", "tercera", "cuarta", "quinta", "sexta"];
  function termina(geo, por, seg) {
    const s = GP.medir(geo), r = { geo, s, m: s[s.length - 1], seg, peaje: false, nota: "Calculada en el celular, sin internet.", man: [], por: "", local: true }, lg = {}; por.forEach(([v], i) => { if (v.nom) lg[v.nom] = (lg[v.nom] || 0) + s[i + 1] - s[i]; }); r.por = Object.keys(lg).sort((a, b) => lg[b] - lg[a])[0] || "";
    const pon1 = (i, flecha, t, v, x) => r.man.push(Object.assign({ i, flecha, texto: t, antes: t, ya: t, luego: "", calle: v.nom, salida: 0, seg: 0 }, x)), en = (v) => v.nom ? " por " + v.nom : ""; pon1(0, "recto", "Arranca" + en(por[0][0]) + ".", por[0][0]);
    /* el rumbo se mide unos metros antes y después: en la esquina misma engaña */ const R = { geo, s, m: r.m };
    for (let i = 1; i < por.length; i++) {
      const [a, n] = por[i - 1], [b] = por[i]; if (b.ro) { if (!a.ro) { let k = i, sal = 0; while (k < por.length && por[k][0].ro) { const z = por[k][1]; if (z.a && z.a.some(([, , v, va]) => !v.ro && va)) sal++; k++; } const f = por[Math.min(k, por.length - 1)][0], t = `En la glorieta toma la ${ORD[sal] || sal + "ª"} salida${en(f)}.`; pon1(i, "glorieta", t, f, { salida: sal }); i = k; } continue; }
      if (!n.a || new Set(n.a.map((e) => e[0])).size < 3) continue; const g = GP.giro(GP.en(R, Math.max(0, s[i] - 12)).h, GP.en(R, Math.min(r.m, s[i] + 12)).h), x = Math.abs(g), la = g > 0 ? "derecha" : "izquierda", l = g > 0 ? "der" : "izq"; if (x < 28) { if (a.nom && b.nom && a.nom !== b.nom && a.c !== b.c) pon1(i, "recto", `Sigue derecho${en(b)}.`, b); continue; }
      if (x > 155) pon1(i, "vuelta", "Da la vuelta.", b); else pon1(i, x < 50 ? l + "1" : x > 125 ? l + "2" : l, (x < 50 ? "Sigue por la " : x > 125 ? "Cierra a la " : "Gira a la ") + la + en(b) + ".", b);
    }
    pon1(geo.length - 1, "fin", "Llegaste a tu destino.", { nom: "" }); r.man.forEach((m) => { m.s = s[m.i]; }); return r;
  }

  // ------------------------------------------------------------------ descargar una ciudad
  const teja = (p, z) => { const n = Math.pow(2, z), la = Math.max(-85, Math.min(85, p[1])) * Math.PI / 180; return [Math.floor((p[0] + 180) / 360 * n), Math.floor((1 - Math.log(Math.tan(la) + 1 / Math.cos(la)) / Math.PI) / 2 * n)]; };
  /** La caja que se baja: la de la ciudad, sin pasar de unos 24 km de lado. [oeste, sur, este, norte] */
  function zona(p, caja, medio) { const m = medio || .11, b = [p[0] - m, p[1] - m, p[0] + m, p[1] + m]; return caja ? [Math.max(b[0], caja[0]), Math.max(b[1], caja[1]), Math.min(b[2], caja[2]), Math.min(b[3], caja[3])] : b; }
  function tejas(b) { const o = []; for (let z = 0; z <= 14; z++) { const a = teja([b[0], b[3]], z), c = teja([b[2], b[1]], z); for (let x = a[0]; x <= c[0]; x++) for (let y = a[1]; y <= c[1]; y++) o.push([z, x, y]); } return o; }
  /** Las casillas de calles, en grupos de 3 × 3 para no pedir de a una. */
  function grupos(b) { const a = U.celda([b[0], b[1]]), c = U.celda([b[2], b[3]]), o = []; for (let x = a[0]; x <= c[0]; x += 3) for (let y = a[1]; y <= c[1]; y += 3) { const g = []; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) if (x + i <= c[0] && y + j <= c[1]) g.push([x + i, y + j]); o.push(g); } return o; }
  const pideGrupo = (g) => { const a = U.caja(g[0]), z = U.caja(g[g.length - 1]); return U.pide(g[0]).replace(/\[timeout:\d+\]\[bbox:[^\]]+\]/, `[timeout:90][bbox:${a[0]},${a[1]},${z[2]},${z[3]}]`); };
  /** Una respuesta grande, partida en casillas. Una calle queda en todas las que toca. */
  function parte(j, g) {
    const o = {}; g.forEach((c) => { o["c" + c.join("_")] = { elements: [] }; }); (j.elements || []).forEach((e) => { const ks = new Set(), mira = (p) => ks.add("c" + U.celda(p).join("_")); if (e.type === "node") mira([e.lon, e.lat]); else { const q = (e.geometry || []).filter((p) => p); q.forEach((p, i) => { mira([p.lon, p.lat]); if (i) { const a = q[i - 1], n = Math.ceil(Math.max(Math.abs(a.lon - p.lon), Math.abs(a.lat - p.lat)) / .004); for (let k = 1; k < n; k++) mira([a.lon + (p.lon - a.lon) * k / n, a.lat + (p.lat - a.lat) * k / n]); } }); } ks.forEach((k) => { if (o[k]) o[k].elements.push(e); }); }); return o;
  }

  Jv.base = { pon, cerca, via, completa, enRuta, carriles, limites, deFrente, get hay() { return !!SE; }, get fecha() { return SE ? SE.f : ""; } };
  Jv.red = { ruta, zona, tejas, grupos, pideGrupo, parte, teja };
})(typeof window !== "undefined" ? window : globalThis);
