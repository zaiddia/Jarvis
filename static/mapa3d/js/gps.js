/* El viaje, sin mapa ni teléfono: leer la ruta, saber en qué punto va y qué hay que decir y cuándo. */
(function (G) {
  "use strict";
  const Jv = G.Jv, RAD = Math.PI / 180, R = 6371000;
  const MODOS = { carro: ["auto", "car"], moto: ["motorcycle", "car"], bici: ["bicycle", "bike"], pie: ["pedestrian", "foot"] };
  const dist = (a, b) => { const y = (b[1] - a[1]) * RAD, x = (b[0] - a[0]) * RAD * Math.cos((a[1] + b[1]) / 2 * RAD); return Math.hypot(x, y) * R; };      // [lon, lat]
  const rumbo = (a, b) => { const x = (b[0] - a[0]) * Math.cos((a[1] + b[1]) / 2 * RAD), y = b[1] - a[1]; return (Math.atan2(x, y) / RAD + 360) % 360; };
  const giro = (a, b) => ((b - a + 540) % 360) - 180;
  /** Un punto a tantos metros (derecha, adelante) de otro, mirando hacia «h». */
  const mueve = (p, der, ade, h) => { const s = Math.sin(h * RAD), c = Math.cos(h * RAD), x = der * c + ade * s, y = ade * c - der * s; return [p[0] + x / (R * RAD * Math.cos(p[1] * RAD)), p[1] + y / (R * RAD)]; };

  function poli(t, prec) {
    const k = Math.pow(10, prec || 6), o = []; let i = 0, a = 0, b = 0;
    const n = () => { let s = 0, r = 0, c; do { c = t.charCodeAt(i++) - 63; r |= (c & 31) << s; s += 5; } while (c >= 32 && i < t.length + 1); return r & 1 ? ~(r >> 1) : r >> 1; };
    while (i < t.length) { a += n(); b += n(); o.push([b / k, a / k]); }
    return o;
  }
  /** Distancia acumulada en cada punto: con eso todo lo demás es una resta. */
  function medir(geo) { const s = [0]; for (let i = 1; i < geo.length; i++) s.push(s[i - 1] + dist(geo[i - 1], geo[i])); return s; }

  const metros = (m) => m < 950 ? `${m < 100 ? Math.max(10, Math.round(m / 10) * 10) : Math.round(m / 50) * 50} metros` : `${(Math.round(m / 100) / 10).toLocaleString("es-CO")} ${m < 1050 ? "kilómetro" : "kilómetros"}`;
  const minutos = (s) => { const m = Math.max(1, Math.round(s / 60)); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? " " + m % 60 + " min" : ""}`; };

  // ------------------------------------------------------------------ pedir y leer la ruta
  function urlRuta(de, a, modo, sin) {
    const q = { locations: [de, a].map((p) => ({ lon: +p[0].toFixed(6), lat: +p[1].toFixed(6) })), costing: MODOS[modo][0], alternates: modo === "pie" ? 0 : 2, units: "kilometers", language: "es-ES", directions_type: "instructions" };
    if (sin && sin.peajes) q.costing_options = { [MODOS[modo][0]]: { use_tolls: 0 } };
    return "https://valhalla1.openstreetmap.de/route?json=" + encodeURIComponent(JSON.stringify(q));
  }
  const urlRuta2 = (de, a, modo) => `https://routing.openstreetmap.de/routed-${MODOS[modo][1]}/route/v1/driving/${de[0].toFixed(6)},${de[1].toFixed(6)};${a[0].toFixed(6)},${a[1].toFixed(6)}?overview=full&geometries=polyline6&steps=true&alternatives=2`;
  /* tipo de maniobra → la flecha que se dibuja */
  const FLECHA = { 1: "recto", 4: "fin", 5: "fin", 6: "fin", 8: "recto", 9: "der1", 10: "der", 11: "der2", 12: "vuelta", 13: "vuelta", 14: "izq2", 15: "izq", 16: "izq1", 17: "recto", 18: "der1", 19: "izq1", 20: "der1", 21: "izq1", 22: "recto", 23: "der1", 24: "izq1", 25: "recto", 26: "glorieta", 27: "glorieta", 37: "der1", 38: "izq1" };
  function termina(r) { r.s = medir(r.geo); r.m = r.s[r.s.length - 1]; r.man.forEach((m) => { m.s = r.s[Math.min(m.i, r.s.length - 1)]; }); r.man.sort((a, b) => a.s - b.s); return r; }
  function leerRuta(j) {
    return [j.trip].concat((j.alternates || []).map((x) => x.trip)).filter((t) => t && t.legs && t.legs[0]).map((t) => {
      const l = t.legs[0], r = { geo: poli(l.shape), seg: t.summary.time, peaje: !!t.summary.has_toll, nota: "", man: [] };
      (l.maneuvers || []).forEach((m) => r.man.push({ i: m.begin_shape_index, flecha: FLECHA[m.type] || "recto", texto: m.instruction || "", antes: m.verbal_transition_alert_instruction || m.instruction || "", ya: m.verbal_pre_transition_instruction || m.instruction || "", luego: m.verbal_post_transition_instruction || "", calle: (m.street_names || [])[0] || "", salida: m.roundabout_exit_count || 0, seg: m.time || 0 }));
      const c = {}; (l.maneuvers || []).forEach((m) => { const n = (m.street_names || [])[0]; if (n) c[n] = (c[n] || 0) + m.length; }); r.por = Object.keys(c).sort((a, b) => c[b] - c[a])[0] || "";
      return termina(r);
    });
  }
  const LADO = { "sharp right": ["cierra a la derecha", "der2"], right: ["gira a la derecha", "der"], "slight right": ["sigue por la derecha", "der1"], straight: ["sigue derecho", "recto"], "slight left": ["sigue por la izquierda", "izq1"], left: ["gira a la izquierda", "izq"], "sharp left": ["cierra a la izquierda", "izq2"], uturn: ["da la vuelta", "vuelta"] };
  const ORD = ["", "primera", "segunda", "tercera", "cuarta", "quinta", "sexta"];
  function leerRuta2(j) {
    if (!j || j.code !== "Ok") return [];
    return j.routes.map((t) => {
      const r = { geo: poli(t.geometry), seg: t.duration, peaje: false, man: [], por: "" }, sm = [0]; let ac = 0, k = 0;
      const s = medir(r.geo), c = {};
      t.legs[0].steps.forEach((p) => {
        const m = p.maneuver, l = LADO[m.modifier] || LADO.straight, n = p.name || p.ref || "", en = n ? " por " + n : ""; if (n) c[n] = (c[n] || 0) + p.distance;
        while (k < s.length - 1 && s[k] < ac * (s[s.length - 1] / (t.distance || 1)) - 1) k++;
        if (m.instruction && m.type !== "arrive") m.dicho = m.instruction.replace(/\.$/, ""); const x = m.dicho && m.type === "depart" ? [m.dicho, "recto"] : m.dicho && !/new name/.test(m.type) ? [m.dicho, /roundabout|rotary/.test(m.type) ? "glorieta" : l[1]] : m.type === "depart" ? ["Arranca" + en, "recto"] : m.type === "arrive" ? ["Llegaste a tu destino", "fin"] : /roundabout|rotary/.test(m.type) ? [`En la glorieta toma la ${ORD[m.exit] || m.exit + "ª"} salida${en}`, "glorieta"] : m.type === "new name" && m.modifier === "straight" ? null : [l[0][0].toUpperCase() + l[0].slice(1) + en, l[1]];
        if (x) r.man.push({ i: m.type === "arrive" ? r.geo.length - 1 : k, flecha: x[1], texto: x[0] + ".", antes: x[0] + ".", ya: x[0] + ".", luego: "", calle: n, salida: m.exit || 0, seg: p.duration, carr: (((p.intersections || [])[0] || {}).lanes || []).length > 1 ? p.intersections[0].lanes.map((q) => ({ dir: q.indications || [], sirve: !!q.valid })) : null });
        ac += p.distance; sm.push(ac);
      });
      r.por = Object.keys(c).sort((a, b) => c[b] - c[a])[0] || "";
      termina(r); const an = t.legs[0].annotation || {}; if (an.maxspeed) { r.lims = []; an.maxspeed.forEach((q, i) => { const max = q.speed && q.unit !== "mph" ? q.speed : 0, u = r.lims[r.lims.length - 1]; if (u && u.max === max) u.b = r.s[i + 1]; else r.lims.push({ a: r.s[i], b: r.s[i + 1], max }); }); }
      if (an.congestion) { r.traf = []; an.congestion.forEach((q, i) => { const k = { moderate: 1, heavy: 2, severe: 3 }[q] || 0, u = r.traf[r.traf.length - 1]; if (u && u.k === k) u.b = r.s[i + 1]; else r.traf.push({ a: r.s[i], b: r.s[i + 1], k }); }); } return r;
    });
  }
  /** Con una clave propia de Mapbox: rutas con el tráfico de este momento. */
  const urlMapbox = (de, a, modo, tk, sin) => `https://api.mapbox.com/directions/v5/mapbox/${modo === "pie" ? "walking" : modo === "bici" ? "cycling" : "driving-traffic"}/${de.map((x) => x.toFixed(6))};${a.map((x) => x.toFixed(6))}?alternatives=true&geometries=polyline6&overview=full&steps=true&language=es${modo === "pie" || modo === "bici" ? "" : "&annotations=maxspeed,congestion" + (sin ? "&exclude=toll" : "")}&access_token=${encodeURIComponent(tk)}`;

  // ------------------------------------------------------------------ dónde va
  /** El punto de la ruta más cercano, buscando cerca del último conocido (así no salta a una calle paralela ni a la vuelta). */
  function cerca(r, p, desde) {
    const ini = desde === undefined ? 0 : desde; let m = { d: 1e9, i: 0, s: 0, p: r.geo[0] };
    const mira = (a, b) => { for (let i = a; i < b; i++) { const u = r.geo[i], v = r.geo[i + 1], k = Math.cos(p[1] * RAD), x = (v[0] - u[0]) * k, y = v[1] - u[1], q = x * x + y * y, t = q ? Math.max(0, Math.min(1, ((p[0] - u[0]) * k * x + (p[1] - u[1]) * y) / q)) : 0, z = [u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t], d = dist(p, z); if (d < m.d - .5) m = { d, i, s: r.s[i] + (r.s[i + 1] - r.s[i]) * t, p: z, h: rumbo(u, v) }; } };
    const n = r.geo.length - 1, s0 = r.s[Math.min(ini, n)];
    let a = ini, b = ini; while (a > 0 && s0 - r.s[a] < 120) a--; while (b < n && r.s[b] - s0 < 1500) b++;
    mira(desde === undefined ? 0 : a, desde === undefined ? n : b);
    if (desde !== undefined && m.d > 60) { const w = m; mira(0, n); if (m.d > w.d - 25) m = w; }
    return m;
  }
  /** El punto a «s» metros del comienzo. */
  function en(r, s) { const n = r.geo.length - 1; s = Math.max(0, Math.min(r.m, s)); let a = 0, b = n; while (b - a > 1) { const c = (a + b) >> 1; if (r.s[c] <= s) a = c; else b = c; } const L = r.s[b] - r.s[a] || 1, t = (s - r.s[a]) / L; return { p: [r.geo[a][0] + (r.geo[b][0] - r.geo[a][0]) * t, r.geo[a][1] + (r.geo[b][1] - r.geo[a][1]) * t], h: rumbo(r.geo[a], r.geo[b]), i: a }; }

  /** Un viaje en marcha. paso({lon, lat, vel, rumbo, prec}) → {di: [frases], sig, falta, seg, fuera, llego, ...} */
  function viaje(r, modo) {
    const v = { r, modo, i: 0, s: 0, hechos: {}, malas: 0, lejos: 0, llego: false };
    v.paso = function (q) {
      const p = [q.lon, q.lat], c = cerca(r, p, v.listo ? v.i : undefined), vel = q.vel > 0 ? q.vel : 0, di = [];
      const tope = Math.max(modo === "pie" ? 30 : 40, Math.min(90, (q.prec || 10) * 1.6));
      if (c.d > tope) { v.malas++; v.lejos = c.d; } else { v.malas = 0; v.listo = true; v.i = c.i; v.s = Math.max(c.s, v.s - 60); }
      const k = r.man.findIndex((m) => m.s > v.s + 8), sig = k < 0 ? null : r.man[k], falta = r.m - v.s, a = sig ? sig.s - v.s : 0;
      const H = (n, t) => { if (!v.hechos[n]) { v.hechos[n] = 1; if (t) di.push(t); } };
      if (v.listo && !v.hechos.ini) { v.hechos.ini = 1; const m0 = r.man[0]; di.push((m0 && m0.s < 30 ? m0.texto : "Empieza la ruta.") + (sig && a > 60 ? ` En ${metros(a)}, ${baja(sig.antes)}` : "")); if (sig) { v.hechos["l" + k] = a < 1500; v.hechos["m" + k] = a < 320; } }
      else if (sig && c.d <= tope) {
        const rap = modo === "pie" ? 0 : Math.max(vel, modo === "bici" ? 4 : 8), ya = modo === "pie" ? 15 : Math.max(28, rap * 4.5), med = modo === "pie" ? 60 : Math.max(130, rap * 14), lej = modo === "pie" ? 0 : Math.max(600, rap * 45);
        const fin = sig.flecha === "fin";
        if (a <= ya) { if (!fin) H("y" + k, sig.ya); v.hechos["m" + k] = v.hechos["l" + k] = 1; }
        else if (a <= med) { H("m" + k, fin ? `Tu destino está a ${metros(a)}.` : `En ${metros(a)}, ${baja(sig.antes)}`); v.hechos["l" + k] = 1; }
        else if (lej && a <= lej && a > med * 1.6) H("l" + k, fin ? "" : `En ${metros(a)}, ${baja(sig.antes)}`);
      }
      if (v.listo && !v.llego && falta < (modo === "pie" ? 18 : 35)) { v.llego = true; di.push("Llegaste a tu destino."); }
      const rit = r.seg / (r.m || 1);
      return { di, sig, a, falta, seg: falta * rit, fuera: v.malas >= 3, llego: v.llego, p: c.d > tope ? p : c.p, h: c.d > tope ? (q.rumbo >= 0 ? q.rumbo : c.h) : c.h, s: v.s, vel };
    };
    return v;
  }
  const baja = (t) => t ? t[0].toLowerCase() + t.slice(1) : t;

  // ------------------------------------------------------------------ lo que hay en la vía
  /** Cámaras de velocidad y semáforos sobre la ruta (datos libres de OpenStreetMap). */
  function pideVia(r) { const g = []; for (let s = 0; s <= Math.min(r.m, 60000); s += Math.max(300, r.m / 120)) g.push(en(r, s).p); const l = g.map((p) => `${p[1].toFixed(5)},${p[0].toFixed(5)}`).join(","); return `[out:json][timeout:20];(node(around:35,${l})["highway"="speed_camera"];node(around:30,${l})["barrier"="toll_booth"];node(around:20,${l})["railway"="level_crossing"];);out 120;`; }
  function camaras(r, j) { const o = []; (j.elements || []).forEach((e) => { const c = cerca(r, [e.lon, e.lat]); const t = e.tags || {}, k = t.barrier ? "peaje" : t.railway ? "tren" : "cam"; if (c.d < (k === "tren" ? 12 : 35) && !o.some((x) => x.k === k && Math.abs(x.s - c.s) < (k === "cam" ? 60 : 250))) o.push({ k, s: c.s, p: [e.lon, e.lat], nom: t.name || "", max: parseInt(t.maxspeed, 10) || 0 }); }); return o.sort((a, b) => a.s - b.s); }
  /** Qué decir de lo que viene en la vía y con cuánta anticipación. */
  const avisoVia = (x, a) => x.k === "peaje" ? `Peaje${x.nom ? " " + x.nom.replace(/^peaje\s+/i, "") : ""} en ${metros(a)}.` : x.k === "tren" ? `Cruce de tren en ${metros(a)}. Mira a los dos lados.` : `Cámara de velocidad en ${metros(a)}${x.max ? `, máximo ${x.max}` : ""}.`;
  /** Las vías con carriles pintados antes de cada giro. */
  function pideCarriles(r) { const l = r.man.filter((m) => m.s > 40 && m.flecha !== "fin").slice(0, 30).map((m) => en(r, m.s - 25).p); return l.length ? `[out:json][timeout:15];(${l.map((p) => `way(around:14,${p[1].toFixed(5)},${p[0].toFixed(5)})["turn:lanes"];`).join("")});out tags geom;` : ""; }
  /** Los límites de velocidad por tramo, de Valhalla (solo donde el mapa los conoce). */
  function pideLimites(r) { const pts = []; for (let s = 0; s < Math.min(r.m, 150000); s += Math.max(80, r.m / 900)) { const p = en(r, s).p; pts.push({ lon: +p[0].toFixed(6), lat: +p[1].toFixed(6) }); } return { shape: pts, costing: "auto", shape_match: "map_snap", filters: { attributes: ["edge.speed_limit", "edge.length", "edge.lane_count"], action: "include" } }; }
  function limites(j) { const o = []; let s = 0; (j.edges || []).forEach((e) => { const k = e.speed_limit > 0 && e.speed_limit < 200 ? e.speed_limit : 0; o.push({ a: s, b: s += (e.length || 0) * 1000, max: k }); }); return o; }
  const limite = (l, s) => { const x = l.find((q) => s >= q.a && s < q.b); return x ? x.max : 0; };

  const LUGARES = { gasolinera: ['"amenity"="fuel"', "gasolineras"], farmacia: ['"amenity"="pharmacy"', "farmacias"], restaurante: ['"amenity"~"restaurant|fast_food"', "restaurantes"], cafe: ['"amenity"="cafe"', "cafés"], banco: ['"amenity"~"bank|atm"', "bancos y cajeros"], hospital: ['"amenity"~"hospital|clinic"', "hospitales y clínicas"], supermercado: ['"shop"~"supermarket|convenience"', "supermercados"], parqueadero: ['"amenity"="parking"', "parqueaderos"], taller: ['"shop"~"car_repair|motorcycle_repair|tyres"', "talleres"], hotel: ['"tourism"~"hotel|hostel"', "hoteles"], papeleria: ['"shop"~"stationery|copyshop"', "papelerías"], policia: ['"amenity"="police"', "policía"] };
  const SIN = { bomba: "gasolinera", "estacion de servicio": "gasolinera", gasolina: "gasolinera", drogueria: "farmacia", cajero: "banco", clinica: "hospital", tienda: "supermercado", parqueo: "parqueadero", estacionamiento: "parqueadero", montallantas: "taller", mecanico: "taller", comida: "restaurante", "donde comer": "restaurante", cafeteria: "cafe", urgencias: "hospital" };
  const lugar = (t) => { t = Jv.norm(t).replace(/^(?:una?|el|la|los|las)\s+/, "").replace(/\bcafes?\b/, "cafe"); for (const k of Object.keys(LUGARES).concat(Object.keys(SIN))) if (new RegExp("^" + k + "(?:s|es)?$").test(t)) return SIN[k] || k; return ""; };
  const pideLugares = (k, p, m) => `[out:json][timeout:20];nwr(around:${m},${p[1].toFixed(5)},${p[0].toFixed(5)})[${LUGARES[k][0]}];out center 60;`;
  function leerLugares(j, p, k) { const o = []; (j.elements || []).forEach((e) => { const q = e.center || e, t = e.tags || {}; if (q.lon === undefined) return; const n = t.name || t.brand || t.operator || LUGARES[k][1].replace(/s$/, ""); o.push({ n: n[0].toUpperCase() + n.slice(1), d: dist(p, [q.lon, q.lat]), p: [q.lon, q.lat], dir: [t["addr:street"], t["addr:housenumber"]].filter(Boolean).join(" ") }); }); const v = {}; return o.sort((a, b) => a.d - b.d).filter((x) => { const c = x.n + Math.round(x.d / 60); return v[c] ? false : (v[c] = 1); }).slice(0, 15); }
  const urlBusca = (q, p) => `https://photon.komoot.io/api/?limit=8&q=${encodeURIComponent(q)}` + (p ? `&lon=${p[0].toFixed(3)}&lat=${p[1].toFixed(3)}&zoom=12&location_bias_scale=0.3` : "");
  const urlBusca2 = (q, p) => `https://nominatim.openstreetmap.org/search?format=jsonv2&limit=8&accept-language=es&q=${encodeURIComponent(q)}` + (p ? `&viewbox=${(p[0] - .4).toFixed(2)},${(p[1] + .4).toFixed(2)},${(p[0] + .4).toFixed(2)},${(p[1] - .4).toFixed(2)}` : "&countrycodes=co");
  function leerBusca(j, p) {
    const o = Array.isArray(j) ? j.map((x) => { const a = x.display_name.split(", "); return { n: x.name || a[0], dir: a.slice(x.name ? 1 : 1, 4).join(", "), p: [+x.lon, +x.lat] }; })
      : (j.features || []).map((f) => { const q = f.properties, calle = [q.street, q.housenumber].filter(Boolean).join(" "); return { n: q.name || calle || q.city || "", dir: [q.name ? calle : "", q.district, q.city, q.state, q.countrycode === "CO" ? "" : q.country].filter(Boolean).slice(0, 3).join(", "), p: f.geometry.coordinates }; });
    return o.filter((x) => x.n).map((x) => Object.assign(x, { d: p ? dist(p, x.p) : 0 }));
  }

  Jv.gps = { MODOS, dist, rumbo, giro, mueve, poli, medir, metros, minutos, urlRuta, urlRuta2, leerRuta, leerRuta2, cerca, en, viaje, pideVia, camaras, pideLimites, limites, limite, LUGARES, lugar, pideLugares, leerLugares, urlBusca, urlBusca2, leerBusca, avisoVia, pideCarriles, urlMapbox };
})(typeof window !== "undefined" ? window : globalThis);
