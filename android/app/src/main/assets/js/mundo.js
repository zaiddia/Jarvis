/* La ciudad en 3D, en números: con las calles y señales de OpenStreetMap calcula por dónde van el asfalto, las rayas, las cebras,
   los puentes, los semáforos y los árboles. Sin pantalla ni internet (se prueba con node). Medidas en metros: x al este, y al norte. */
(function (G) {
  "use strict";
  const Jv = G.Jv, RAD = Math.PI / 180, R = 6371000, CARRO = /^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|road|busway)(_link)?$/;
  const local = (o, p) => [(p[0] - o[0]) * RAD * R * Math.cos(o[1] * RAD), (p[1] - o[1]) * RAD * R], global = (o, q) => [o[0] + q[0] / (RAD * R * Math.cos(o[1] * RAD)), o[1] + q[1] / (RAD * R)];
  const CEL = .012, celda = (p) => [Math.floor(p[0] / CEL), Math.floor(p[1] / CEL)], caja = (c) => [c[1] * CEL, c[0] * CEL, (c[1] + 1) * CEL, (c[0] + 1) * CEL].map((x) => +x.toFixed(4));
  const pide = (c) => { const b = caja(c).join(","); return `[out:json][timeout:25][bbox:${b}];(way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|road|busway)(_link)?$"];node["highway"~"^(traffic_signals|stop|give_way|speed_camera)$"];node["railway"="level_crossing"];node["barrier"="toll_booth"];node["natural"="tree"];);out body geom qt;`; };

  const LADO = { 1: 2.2, 2: 2 }, IMPORTA = { motorway: 6, trunk: 5, primary: 4, secondary: 3, tertiary: 2, busway: 2 };
  function via(id, t, pts, nodos) {
    const c = (t.highway || "").replace(/_link$/, ""), ramal = /_link$/.test(t.highway || ""), ow = t.oneway === "yes" || t.oneway === "1" || t.oneway === "-1" || t.junction === "roundabout" || (c === "motorway" && t.oneway !== "no"), imp = IMPORTA[c] || 1;
    let n = parseInt(t.lanes, 10) || 0; const sabe = n > 0 && n < 9; if (!sabe) n = ow ? (ramal ? 1 : imp >= 4 ? 3 : imp >= 2 ? 2 : 1) : imp >= 5 ? 4 : 2;
    if (t.oneway === "-1") { pts = pts.slice().reverse(); nodos = nodos.slice().reverse(); } const w = Math.max(ow ? 3.4 : 5.4, n * (imp >= 2 ? 3.3 : 2.9) + .5);
    return { id, c, imp, ow, n, sabe, w, pts, nodos, br: t.bridge && t.bridge !== "no" ? Math.max(1, parseInt(t.layer, 10) || 1) : 0, tn: t.tunnel && t.tunnel !== "no" ? 1 : 0, max: parseInt(t.maxspeed, 10) || 0, nom: t.name || t.ref || "", giros: t["turn:lanes"] || "", ro: t.junction === "roundabout", anden: !/motorway|trunk|busway/.test(c) && !ramal ? LADO[imp >= 3 ? 1 : 2] : 0 };
  }
  /** Lo que respondió OpenStreetMap → {vias, puntos}; las coordenadas siguen en grados. */
  function leer(j) {
    const vias = [], puntos = []; (j.elements || []).forEach((e) => { const t = e.tags || {};
      if (e.type === "way" && e.geometry && CARRO.test(t.highway || "") && t.area !== "yes") { const g = e.geometry.filter((p) => p); if (g.length > 1) vias.push(via(e.id, t, g.map((p) => [p.lon, p.lat]), e.nodes || [])); }
      else if (e.type === "node") { const k = { traffic_signals: "sem", stop: "pare", give_way: "ceda", speed_camera: "cam" }[t.highway] || (t.railway ? "tren" : t.barrier ? "peaje" : t.natural ? "arbol" : ""); if (k) puntos.push({ id: e.id, k, p: [e.lon, e.lat], dir: t.direction || t["traffic_signals:direction"] || "", max: parseInt(t.maxspeed, 10) || 0, nom: t.name || "" }); } }); return { vias, puntos };
  }
  /** Las calles que trae el propio mapa, por si OpenStreetMap no contesta: sin carriles ni cruces exactos, pero con cuerpo. */
  function deTeselas(fs) {
    const v = []; fs.forEach((f, k) => { const p = f.properties, c = { minor: "residential", street: "residential" }[p.class] || p.class; if (!CARRO.test(c)) return; (f.geometry.type === "LineString" ? [f.geometry.coordinates] : f.geometry.type === "MultiLineString" ? f.geometry.coordinates : []).forEach((g) => { if (g.length > 1) v.push(via("t" + k, { highway: c + (p.ramp ? "_link" : ""), oneway: p.oneway === 1 || p.oneway === true ? "yes" : p.oneway === -1 ? "-1" : "no", bridge: p.brunnel === "bridge" ? "yes" : "", tunnel: p.brunnel === "tunnel" ? "yes" : "" }, g, g.map((q) => q[0].toFixed(6) + "," + q[1].toFixed(6)))); }); }); return { vias: v, puntos: [] };
  }

  const d2 = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), rum = (a, b) => (Math.atan2(b[0] - a[0], b[1] - a[1]) / RAD + 360) % 360, dif = (a, b) => Math.abs(((b - a + 540) % 360) - 180);
  const largos = (p) => { const s = [0]; for (let i = 1; i < p.length; i++) s.push(s[i - 1] + d2(p[i - 1], p[i])); return s; };
  function punto(p, s, q) { const n = p.length - 1; q = Math.max(0, Math.min(s[n], q)); let i = 1; while (i < n && s[i] < q) i++; const L = s[i] - s[i - 1] || 1, t = (q - s[i - 1]) / L; return { p: [p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t], h: rum(p[i - 1], p[i]) }; }
  const al = (q, h, der, ade) => { const s = Math.sin(h * RAD), c = Math.cos(h * RAD); return [q[0] + der * c + ade * s, q[1] - der * s + ade * c]; };
  const tramo = (p, s, a, b) => { const o = [punto(p, s, a).p]; for (let i = 1; i < p.length - 1; i++) if (s[i] > a + .05 && s[i] < b - .05) o.push(p[i]); o.push(punto(p, s, b).p); return o; };
  /** Una línea corrida hacia la derecha (o la izquierda, si es negativo), con esquinas a inglete. */
  function corre(p, d) { const o = [], n = p.length; for (let i = 0; i < n; i++) { const a = p[Math.max(0, i - 1)], b = p[i], c = p[Math.min(n - 1, i + 1)], u = [b[0] - a[0], b[1] - a[1]], v = [c[0] - b[0], c[1] - b[1]], lu = Math.hypot(...u) || 1, lv = Math.hypot(...v) || 1; let x = i ? u[1] / lu : v[1] / lv, y = i ? -u[0] / lu : -v[0] / lv; if (i && i < n - 1) { const X = x + v[1] / lv, Y = y - v[0] / lv, m = Math.hypot(X, Y); if (m > .3) { const k = Math.min(2, 2 / m); x = X / m * k; y = Y / m * k; } } o.push([b[0] + x * d, b[1] + y * d]); } return o; }

  /** Todo lo que se pinta alrededor de «o» (a menos de «radio» metros).
      → { anden: [[línea, ancho]], asfalto, rayas: [[a, b, ancho, color]], cebras, puentes, postes: [{k, p, h, max}], arboles, faros, vias } */
  function armar(datos, o, radio, x) {
    x = x || {}; const V = [], S = { anden: [], asfalto: [], rayas: [], puentes: [], postes: [], arboles: [], faros: [], vias: V }, cab = new Map(), ya = new Set();
    datos.vias.forEach((v) => { if (v.tn || ya.has(v.id + ":" + v.pts.length + v.pts[0])) return; ya.add(v.id + ":" + v.pts.length + v.pts[0]); const p = [], nd = []; v.pts.forEach((g, i) => { const q = local(o, g); if (!p.length || d2(q, p[p.length - 1]) > .25) { p.push(q); nd.push(v.nodos[i]); } }); if (p.length < 2 || !p.some((q, i) => Math.hypot(...q) < radio || (i && cercaSeg([0, 0], p[i - 1], q).d < radio))) return; V.push(Object.assign({}, v, { p, nd, s: largos(p) })); });
    V.forEach((v) => v.nd.forEach((n, i) => { if (n === undefined) return; const c = cab.get(n) || { g: 0, w: 0, v: [], p: v.p[i] }; c.g += i && i < v.nd.length - 1 ? 2 : 1; c.w = Math.max(c.w, v.w / 2); c.v.push([v, i]); cab.set(n, c); })); const cruce = (n) => { const c = cab.get(n); return c && c.g > 2 && c.v.filter((q) => !q[0].br).length > 1 || (c && c.g > 2) ? c : null; }; S.cab = cab;
    const sem = new Set(), semP = datos.puntos.filter((q) => q.k === "sem").map((q) => { sem.add(q.id); return local(o, q.p); }).filter((q) => Math.hypot(...q) < radio + 60), conSem = (p, r) => semP.some((q) => d2(q, p) < r);
    V.sort((a, b) => a.imp - b.imp).forEach((v) => {
      if (v.br && v.imp > 1 && v.s[v.s.length - 1] > 22) { S.puentes.push(puente(v)); return; } if (v.anden) S.anden.push([v.p, v.w + v.anden * 2]); S.asfalto.push([v.p, v.w]);
      /* las rayas paran antes de cada cruce */ const co = [0]; v.nd.forEach((n, i) => { if (i && i < v.nd.length - 1 && cruce(n)) co.push(i); }); co.push(v.nd.length - 1);
      for (let k = 1; k < co.length; k++) { const i = co[k - 1] || 0, j = co[k], A = cruce(v.nd[i]), B = cruce(v.nd[j]), ra = A ? A.w + 1.2 : 0, rb = B ? B.w + 1.2 : 0, za = A && v.imp > 1 ? ra + 4.6 : ra, zb = B && v.imp > 1 ? rb + 4.6 : rb, a = v.s[i] + za, b = v.s[j] - zb; if (b - a < 4) continue; rayas(S, v, tramo(v.p, v.s, a, b));
        const t = v.s[j] - v.s[i]; if (v.imp > 1 && t > 26) { if (B && (conSem(B.p, 28) || v.imp > 2)) { cebra(S, v, v.s[j] - rb - 1.6); alto(S, v, v.s[j] - rb - 4.1, 1); } if (A && (conSem(A.p, 28) || v.imp > 2)) { cebra(S, v, v.s[i] + ra + 1.6); if (!v.ow) alto(S, v, v.s[i] + ra + 4.1, -1); } }
        if (v.sabe && v.ow && v.n > 1 && v.giros && B) v.giros.split("|").forEach((g, c) => { if (c < v.n) S.rayas.flecha = (S.rayas.flecha || []).concat([[al(punto(v.p, v.s, b - 9).p, punto(v.p, v.s, b - 9).h, (c - (v.n - 1) / 2) * (v.w - .5) / v.n, 0), punto(v.p, v.s, b - 9).h, g]]); });
        /* alumbrado y árboles en los andenes */ if (v.imp > 1 && v.anden) { const q0 = v.s[i] + ra + 9, q1 = v.s[j] - rb - 7, tr = tramo(v.p, v.s, v.s[i], v.s[j]), sl = largos(tr); for (let q = q0, m = 0; q < q1; q += 15, m++) { const e = punto(tr, sl, q - v.s[i]), la = m % 2 ? 1 : -1, z = al(e.p, e.h, la * (v.w / 2 + v.anden * .62), 0); if (Math.hypot(...z) > radio) continue; if (m % 3 === 0) S.faros.push([z, e.h + (la > 0 ? -90 : 90)]); else if (!x.enCasa || !x.enCasa(z)) S.arboles.push([z, .8 + (Math.abs(Math.sin(z[0] * 12.9 + z[1] * 78.2)) % 1) * .7]); } } }
    });
    datos.puntos.forEach((q) => { const p = local(o, q.p); if (Math.hypot(...p) > radio) return; if (q.k === "arbol") { S.arboles.push([p, 1 + (q.id % 7) / 10]); return; } postes(S, q, p, cab, V); }); limpia(S); return S;
  }
  const cercaSeg = (q, a, b) => { const x = b[0] - a[0], y = b[1] - a[1], l = x * x + y * y, t = l ? Math.max(0, Math.min(1, ((q[0] - a[0]) * x + (q[1] - a[1]) * y) / l)) : 0, p = [a[0] + x * t, a[1] + y * t]; return { d: d2(p, q), t, p }; };
  function rayas(S, v, p) {
    const s = largos(p), L = s[s.length - 1], lw = (v.w - .5) / v.n, punt = (d, c, a, l, h, an) => { const o = corre(p, d), so = largos(o), T = so[so.length - 1]; for (let q = a; q + l < T; q += l + h) { const t = tramo(o, so, q, q + l); for (let i = 1; i < t.length; i++) S.rayas.push([t[i - 1], t[i], an, c]); } }, seguida = (d, c, an) => { const o = corre(p, d); for (let i = 1; i < o.length; i++) S.rayas.push([o[i - 1], o[i], an, c]); };
    if (L < 5) return; if (v.ow) { for (let k = 1; k < v.n; k++) punt(-v.w / 2 + .25 + k * lw, "b", 1, 3, 5, .13); } else { const m = v.n / 2; if (v.n >= 4) { seguida(-.14, "a", .12); seguida(.14, "a", .12); } else if (v.imp >= 3) seguida(0, "a", .14); else if (v.imp >= 2 || v.w > 6) punt(0, "a", 1, 2.5, 3.5, .12); for (let k = 1; k < m; k++) { punt(k * lw, "b", 1, 3, 5, .13); punt(-k * lw, "b", 1, 3, 5, .13); } }
    if (v.imp >= 3) { seguida(v.w / 2 - .22, "b", .12); seguida(-v.w / 2 + .22, v.ow ? "a" : "b", .12); }
  }
  function cebra(S, v, q) { const e = punto(v.p, v.s, q); for (let x = -v.w / 2 + .5; x < v.w / 2 - .2; x += 1) S.rayas.push([al(e.p, e.h, x, -1.4), al(e.p, e.h, x, 1.4), .5, "b"]); }
  function alto(S, v, q, sen) { const e = punto(v.p, v.s, q), a = v.ow ? -v.w / 2 + .3 : sen > 0 ? .25 : -v.w / 2 + .3, b = v.ow ? v.w / 2 - .3 : sen > 0 ? v.w / 2 - .3 : -.25; S.rayas.push([al(e.p, e.h, a, 0), al(e.p, e.h, b, 0), .38, "b"]); }

  // ------------------------------------------------------------------ puentes
  function puente(v) { const L = v.s[v.s.length - 1], sub = Math.min(L * .42, 62), H = Math.min(5.6 * v.br, sub * .1); return { v, p: v.p, s: v.s, L, sub, H, w: v.w }; }
  const suave = (t) => t * t * (3 - 2 * t), altoEn = (b, q) => b.H * suave(Math.max(0, Math.min(1, Math.min(q, b.L - q) / b.sub)));
  /** Qué tan alto va el vehículo en ese punto y rumbo; el puente que solo se cruza por debajo no cuenta. */
  function altura(S, p, h) { let m = 0; S.puentes.forEach((b) => { for (let i = 1; i < b.p.length; i++) { const c = cercaSeg(p, b.p[i - 1], b.p[i]); if (c.d < b.w / 2 + 1.5) { const r = rum(b.p[i - 1], b.p[i]), g = Math.min(dif(r, h), dif(r + 180, h)); if (g < 35) m = Math.max(m, altoEn(b, b.s[i - 1] + c.t * d2(b.p[i - 1], b.p[i]))); } } }); return m; }

  // ------------------------------------------------------------------ semáforos y señales: al borde derecho, mirando a quien llega
  function postes(S, q, p, cab, V) {
    let l = []; const c = cab.get(q.id);
    if (c) c.v.forEach(([v, i]) => { if (i > 0) l.push([v, v.s[i], rum(v.p[i - 1], v.p[i])]); if (i < v.p.length - 1 && !v.ow) l.push([v, v.s[i], rum(v.p[i + 1], v.p[i]), 1]); });
    else { let m = { d: 14 }; V.forEach((v) => { for (let i = 1; i < v.p.length; i++) { const k = cercaSeg(p, v.p[i - 1], v.p[i]); if (k.d < m.d) m = { d: k.d, v, s: v.s[i - 1] + k.t * d2(v.p[i - 1], v.p[i]), h: rum(v.p[i - 1], v.p[i]) }; } }); if (!m.v) return; l.push([m.v, m.s, m.h]); if (!m.v.ow) l.push([m.v, m.s, (m.h + 180) % 360, 1]); }
    if ((!c || c.g < 3) && l.length > 1) {                    /* a media cuadra en calle de doble sentido: manda el lado que tiene el cruce más cerca por delante */
      const f = /forward/.test(q.dir) ? 0 : /backward/.test(q.dir) ? 1 : -1, adel = l.map(([v, s0, , rev]) => { let m = 999; v.nd.forEach((n, i) => { const k = cab.get(n), dd = rev ? s0 - v.s[i] : v.s[i] - s0; if (k && k.g > 2 && dd > 0) m = Math.min(m, dd); }); return m; }); const g = f >= 0 && l[f] ? f : adel.indexOf(Math.min(...adel)); if (q.k !== "tren" && q.k !== "cam") l = [l[g]];
    }
    if (q.k === "cam") l = l.slice(0, 1); const r = c && c.g > 2 ? c.w + 1.6 : .5; l.forEach(([v, , h]) => { const z = al(p, h, v.w / 2 + .75, -r); S.postes.push({ k: q.k, p: z, h, max: q.max, w: v.w, id: q.id, en: p }); });
  }
  /** Un cruce trae un nodo por calzada: del mismo lado y mirando igual, basta un poste. Y nada queda plantado en el asfalto. */
  function limpia(S) { const o = []; S.postes.forEach((a) => { if (!o.some((b) => b.k === a.k && d2(a.p, b.p) < 11 && dif(a.h, b.h) < 30)) o.push(a); }); S.postes = o; const pisa = (z, m) => S.vias.some((v) => { if (v.br) return false; for (let i = 1; i < v.p.length; i++) if (cercaSeg(z, v.p[i - 1], v.p[i]).d < v.w / 2 + m) return true; return false; }); S.arboles = S.arboles.filter((a) => !pisa(a[0], .3)); S.faros = S.faros.filter((a) => !pisa(a[0], .15)); S.postes.forEach((a) => { for (let k = 0; k < 6 && pisa(a.p, .1); k++) a.p = al(a.p, a.h, .7, -1.1); }); }

  /** La calle por la que va (para pegarlo a su carril cuando maneja sin ruta). */
  function calle(S, p, h, tol) { let m = null; S.vias.forEach((v) => { for (let i = 1; i < v.p.length; i++) { const c = cercaSeg(p, v.p[i - 1], v.p[i]); if (c.d > (tol || 20)) continue; const r = rum(v.p[i - 1], v.p[i]), g = h === null ? 0 : v.ow ? dif(r, h) : Math.min(dif(r, h), dif(r + 180, h)); if (g > 50) continue; const n = c.d + g * .12 - v.imp * .4; if (!m || n < m.n) m = { n, v, p: c.p, d: c.d, h: h !== null && dif(r, h) > 90 ? (r + 180) % 360 : r, s: v.s[i - 1] + c.t * d2(v.p[i - 1], v.p[i]) }; } }); return m; }
  /** Cuánto correrse del eje de la vía para ir por el carril: quiere −1 izquierda, 0 el normal, 1 derecha. */
  const carril = (v, quiere) => { const lw = (v.w - .5) / v.n; if (v.ow) return v.n < 2 ? 0 : quiere > 0 ? (v.n - 1) / 2 * lw : quiere < 0 ? -(v.n - 1) / 2 * lw : v.n % 2 ? 0 : lw / 2; const m = Math.max(1, v.n / 2); return quiere < 0 ? lw / 2 : (m - .5) * lw; };

  // ------------------------------------------------------------------ carriles para el giro que viene
  const TIPO = { der: /right/, der1: /right/, der2: /right/, izq: /left/, izq1: /left/, izq2: /left/, recto: /through|^$|none/, vuelta: /reverse|left/ };
  /** «left|through|through;right» + el giro → [{dir, sirve}] */
  function carriles(t, flecha) { if (!t) return null; const l = t.split("|").map((x) => x.split(";").map((y) => y.replace(/_/g, " ").trim())); if (l.length < 2) return null; const rx = TIPO[flecha]; if (!rx) return null; const o = l.map((d) => ({ dir: d, sirve: d.some((y) => rx.test(y)) })); return o.some((x) => x.sirve) && o.some((x) => !x.sirve) ? o : null; }
  function dichoCarril(l) { const n = l.length, s = l.map((x, i) => x.sirve ? i : -1).filter((i) => i >= 0), N = ["", "el carril", "los dos carriles", "los tres carriles", "los cuatro carriles"][s.length] || "los carriles"; return s[0] === 0 && s[s.length - 1] < n - 1 ? `Usa ${N} de la izquierda.` : s[s.length - 1] === n - 1 && s[0] > 0 ? `Usa ${N} de la derecha.` : s.length === 1 ? "Usa el carril del centro." : "Usa los carriles del centro."; }

  /** ¿Es de noche ahí? Con la altura del sol (basta para encender las luces). */
  function noche(p, f) { const d = (f - Date.UTC(f.getUTCFullYear(), 0, 0)) / 864e5, de = -23.44 * Math.cos(2 * Math.PI / 365 * (d + 10)) * RAD, h = ((f.getUTCHours() + f.getUTCMinutes() / 60 + p[0] / 15 - 12) * 15) * RAD, al2 = p[1] * RAD; return Math.sin(al2) * Math.sin(de) + Math.cos(al2) * Math.cos(de) * Math.cos(h) < -.02; }

  Jv.mundo = { local, global, celda, caja, pide, leer, deTeselas, armar, altura, altoEn, punto, largos, corre, al, calle, carril, carriles, dichoCarril, noche, dif, rum, cercaSeg, tramo };
})(typeof window !== "undefined" ? window : globalThis);
