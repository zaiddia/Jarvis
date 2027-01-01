/* El mapa 3D: buscar, escoger la ruta, guiar por voz y mover el vehículo por la ciudad.
   Gratis y sin clave: OpenFreeMap, OpenStreetMap, Valhalla u OSRM. Con una clave propia de Mapbox: tráfico en vivo, satélite y su ciudad detallada. */
(function () {
  "use strict";
  /* la geometría se hace en esta página: el mapa no acepta objetos creados en otra */
  const Jv = window.parent.Jv, A = Jv.app, G = window.Jv.gps, U = window.Jv.mundo, BA = window.Jv.base, RE = window.Jv.red, nat = (a, x) => Jv.nat(a, x), $ = (s) => document.querySelector(s);
  const el = (t, c, ...h) => { const n = document.createElement(t); if (c) n.className = c; if (t === "button") n.type = "button"; h.forEach((x) => { if (x !== null && x !== undefined) n.append(x); }); return n; };
  const btn = (t, f, c) => { const b = el("button", "b " + (c || ""), t); b.addEventListener("click", f); return b; };
  const svg = (d, caja) => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", caja || "0 0 24 24"); s.setAttribute("aria-hidden", "true"); const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", d); s.append(p); return s; };
  const pref = A.d().ajustes.mapa = A.d().ajustes.mapa || {}, guarda = () => A.guardar(), espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const E = { yo: null, rutas: [], n: 0, modo: pref.modo || "carro", v: null, sig: null, mudo: false, sigue: true, tres: pref.tres !== false, cosas: [], lims: [], marcas: [], burb: [], dz: 0, gesto: 0, mb: false, sat: false, noche: false };
  let ml = window.maplibregl, mapa = null, esc = null, pintado = false, sinMapa = false; const ultimo = {}, vacio = { type: "FeatureCollection", features: [] };
  const COLOR = ["#2b6fe0", "#f0a020", "#e5482f", "#9c1f2e"], PINTURAS = [["#1e88ff", "Azul"], ["#e53935", "Rojo"], ["#f4f6f8", "Blanco"], ["#23272e", "Negro"], ["#f2b705", "Amarillo"], ["#1faa59", "Verde"], ["#8e5cf0", "Morado"], ["#9aa4ae", "Gris"]];

  // ---------------------------------------------------------------- abrir el mapa
  const nocheYa = () => pref.luz === "dia" ? false : pref.luz === "noche" ? true : U.noche(cam.p || (E.yo && E.yo.p) || [-76.53, 3.45], new Date());
  const ALTO = () => window.innerHeight, estilo = () => E.mb ? (E.sat ? "mapbox://styles/mapbox/standard-satellite" : "mapbox://styles/mapbox/standard") : `https://tiles.openfreemap.org/styles/${E.noche ? "dark" : "liberty"}`;
  const cam = { p: null, h: 0, lat: 0, alt: 0, s: 0, b: null, z: null, t: 0 };
  function cargaMapbox(tk) { return new Promise((ok, no) => { const b = "https://api.mapbox.com/mapbox-gl-js/v3.37.1/mapbox-gl", l = el("link"), s = el("script"); l.rel = "stylesheet"; l.href = b + ".css"; s.src = b + ".js"; const r = setTimeout(() => no(new Error("lento")), 15000); s.onload = () => { clearTimeout(r); window.mapboxgl.accessToken = tk; ok(window.mapboxgl); }; s.onerror = () => no(new Error("no cargó")); document.head.append(l, s); }); }
  async function abre() {
    E.noche = nocheYa(); if (pref.token) try { ml = await cargaMapbox(pref.token); E.mb = true; } catch (e) { ml = window.maplibregl; E.mb = false; } if (!E.mb) ml.setWorkerUrl("js/mapa/maplibre-gl-csp-worker.js"); monta();
  }
  function monta() {
    const c = cam.p || (E.yo && E.yo.p) || [-76.53, 3.45]; if (mapa) { mapa.remove(); mapa = null; esc = null; pintado = false; } $("#m").replaceChildren();
    mapa = new ml.Map(Object.assign({ container: "m", style: estilo(), center: c, zoom: cam.p ? 18 : 13, pitch: cam.p && E.tres ? 60 : 0, maxPitch: 75, fadeDuration: 120, antialias: true, canvasContextAttributes: { antialias: true }, pixelRatio: Math.min(window.devicePixelRatio || 1, E.ahorro ? 1.3 : 2.2) }, E.mb ? { projection: "mercator", config: { basemap: { lightPreset: E.noche ? "night" : "day", showPointOfInterestLabels: false } } } : { attributionControl: { compact: true } }));
    mapa.on("style.load", viste); mapa.on("error", (e) => {
      const m = String((e.error && (e.error.message || e.error.status)) || ""); if (E.mb && !pintado && /40[13]|token|unauthorized|forbidden/i.test(m)) { E.mb = false; ml = window.maplibregl; ml.setWorkerUrl("js/mapa/maplibre-gl-csp-worker.js"); hoja([el("p", "mal", "Mapbox no aceptó esa clave. Sigo con el mapa gratis.")]); setTimeout(monta, 50); return; }
      if (!pintado && !sinMapa) { sinMapa = true; hoja([el("p", "mal", "No pude traer el mapa. Revisa el internet; la guía por voz sigue funcionando."), el("p", "sua", m.slice(0, 90))]); } });
    const suelta = () => { if (E.sigue) { E.sigue = false; boton(); } }; mapa.on("dragstart", suelta); mapa.on("rotatestart", (e) => { if (e.originalEvent) suelta(); });
    mapa.on("zoomstart", (e) => { if (e.originalEvent) E.gesto = 1; }); mapa.on("zoomend", () => { if (E.gesto) { E.gesto = 0; if (E.sigue) E.dz = Math.max(-4, Math.min(2, mapa.getZoom() - meta())); anda3(); } });
    let pres; const ini = (e) => { clearTimeout(pres); if (e.originalEvent.touches && e.originalEvent.touches.length > 1) return; pres = setTimeout(() => { if (!E.v) destino({ n: "Punto en el mapa", dir: "", p: [e.lngLat.lng, e.lngLat.lat] }); }, 650); }; mapa.on("touchstart", ini); ["touchend", "touchmove", "dragstart", "zoomstart"].forEach((n) => mapa.on(n, () => clearTimeout(pres))); mapa.on("contextmenu", (e) => { if (!E.v) destino({ n: "Punto en el mapa", dir: "", p: [e.lngLat.lng, e.lngLat.lat] }); });
    mapa.on("idle", () => { if (!E.v) escenario(); }); mapa.on("moveend", () => anda3());
    mapa.getCanvas().addEventListener("webglcontextlost", () => setTimeout(monta, 400));
  }
  function viste() {
    const L = mapa.getStyle().layers || [], letras = E.mb ? undefined : (L.find((l) => l.type === "symbol") || {}).id, sl = (o, s) => E.mb ? Object.assign(o, { slot: s || "middle" }) : o;
    if (E.mb) { try { mapa.setTerrain(null); } catch (e) { /* sin relieve */ } } else {
      L.forEach((l) => { if (l.type === "symbol" && l.layout && l.layout["text-field"] && /place|road|highway|name/.test(l.id + (l["source-layer"] || "")) && !/ref|shield/.test(l.id)) try { mapa.setLayoutProperty(l.id, "text-field", ["coalesce", ["get", "name:es"], ["get", "name"]]); } catch (e) { /* esa capa no */ } });
      try { mapa.setSky(E.noche ? { "sky-color": "#070b14", "horizon-color": "#16202f", "fog-color": "#0d1117", "sky-horizon-blend": .7, "horizon-fog-blend": .6, "fog-ground-blend": .75 } : { "sky-color": "#7cc0ec", "horizon-color": "#dcecf5", "fog-color": "#e4edf2", "sky-horizon-blend": .7, "horizon-fog-blend": .6, "fog-ground-blend": .8 }); } catch (e) { /* mapa sin cielo */ }
    }
    E.fu = Object.keys(mapa.getStyle().sources || {}).find((s) => mapa.getStyle().sources[s].type === "vector") || "openmaptiles";
    E.ext = L.filter((l) => l.type === "fill-extrusion").map((l) => l.id); if (!E.mb && !E.ext.length && mapa.getSource(E.fu) && mapa.getStyle().sources[E.fu].type === "vector") try { mapa.addLayer({ id: "edificios", type: "fill-extrusion", source: E.fu, "source-layer": "building", minzoom: 14, paint: { "fill-extrusion-color": E.noche ? "#1c2736" : "#d8d5cd", "fill-extrusion-height": ["coalesce", ["get", "render_height"], 6], "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0], "fill-extrusion-opacity": .9 } }, letras); E.ext = ["edificios"]; } catch (e) { /* sin edificios */ }
    ["otras", "ruta"].forEach((s) => { if (!mapa.getSource(s)) mapa.addSource(s, { type: "geojson", data: ultimo[s] || vacio, tolerance: .1 }); }); const pri = esc; esc = window.Jv.escena.crear(mapa, ml); esc.E.color = pref.color || "#1e88ff"; if (E.ahorro) { esc.E.detalle = 0; esc.E.radio = 260; } esc.noche(E.noche); if (pri) pri.E.activo = false; esc.vehiculo({ modo: E.modo, p: cam.p, h: cam.h, alto: cam.alt });
    const an = ["interpolate", ["exponential", 2], ["zoom"], 9, 4, 14, 7, 16.5, 10.2, 18.4, 10.2, 21.4, 82], an2 = ["interpolate", ["exponential", 2], ["zoom"], 9, 6.5, 14, 10.5, 16.5, 12.8, 18.4, 12.8, 21.4, 102], ca = (id, src, col, w, o) => mapa.addLayer(sl({ id, type: "line", source: src, layout: { "line-cap": "round", "line-join": "round" }, paint: Object.assign({ "line-color": col, "line-width": w, "line-opacity": o || 1 }, E.mb ? { "line-emissive-strength": 1 } : {}) }), letras);
    mapa.addLayer(sl(esc.capaSuelo), letras); ca("otras", "otras", E.noche ? "#66758c" : "#8d9bb0", an, .85); ca("ruta-b", "ruta", "#123a86", an2); ca("ruta", "ruta", ["coalesce", ["get", "c"], COLOR[0]], an); mapa.addLayer(sl(esc.capaObjs, "top")); pintado = true; E.centro = null; mapa.on("click", "otras", (e) => { const i = e.features && e.features[0] && e.features[0].properties.i; if (i !== undefined && !E.v) { E.n = i; escoge(); } });
    fuentes(); if (E.dest && E.rutas.length && !E.v) encuadra(E.rutas[E.n].geo.filter((_, i) => i % 9 === 0).concat([E.dest.p]), 470); E.b0 = 1; anda3(); setTimeout(escenario, 300);
  }
  const linea = (c, p) => ({ type: "Feature", properties: p || {}, geometry: { type: "LineString", coordinates: c } }), col = (l) => ({ type: "FeatureCollection", features: l });
  const fuente = (s, d) => { ultimo[s] = d; if (pintado && mapa.getSource(s)) mapa.getSource(s).setData(d); };
  const pedazo = (r, a, b) => { const x = G.en(r, a), y = G.en(r, b); return [x.p].concat(r.geo.slice(x.i + 1, y.i + 1), [y.p]); };
  /** De cerca la ruta la dibuja la ciudad 3D; el mapa solo pone lo que queda más allá. */
  function cintaYa() { const r = E.v && E.v.r; E.cinta = 0; if (!esc) return; if (!r || !E.centro) { esc.ponRuta(null); return; } const a = Math.max(0, cam.s - 60), b = Math.min(r.m, cam.s + 700); const co = (s) => COLOR[((r.traf || []).find((t) => t.b > s) || { k: 0 }).k]; esc.ponRuta(pedazo(r, a, b), a, co); esc.avanza(cam.s, cam.lat); E.cinta = b; }
  const desde = () => E.cinta && mapa.getZoom() > 15.5 ? E.cinta : cam.s;
  /** La ruta que falta, con el color del tráfico si se conoce. */
  function pintaRuta(r, s) { s = s || 0; if (s > r.m - 1) { fuente("ruta", vacio); return; } fuente("ruta", col(r.traf ? r.traf.filter((t) => t.b > s + 1).map((t) => linea(pedazo(r, Math.max(s, t.a), t.b), { c: COLOR[t.k] })) : [linea(pedazo(r, s, r.m))])); }
  function fuentes() { Object.keys(ultimo).forEach((s) => fuente(s, ultimo[s])); }

  // ---------------------------------------------------------------- la ciudad alrededor: se arma por pedazos y se guarda en el celular
  const celdas = {}; let armando = false, pendiente = false;
  async function trae(url, x) { const r = await nat("http", Object.assign({ url, espera: 20 }, x)); if (r.status !== 200) throw new Error("El servicio de mapas no responde."); return JSON.parse(r.text); }
  const post = (b) => ({ method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: "data=" + encodeURIComponent(b) });
  async function overpass(q, t) { let e; for (const h of ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]) try { return await trae(h, Object.assign({ espera: t || 25 }, post(q))); } catch (x) { e = x; } throw e; }
  let fila = Promise.resolve();
  function celda(c) {
    const k = "c" + c.join("_"), v = celdas[k]; if (v && (v.d || Date.now() < v.otra)) return v.p; const q = celdas[k] = { otra: Date.now() + 6e4 };
    return q.p = (async () => { try { const g = await nat("leeMapa", { k }); if (g && g.txt && (g.fijo || navigator.onLine === false || Date.now() - g.t < 45 * 864e5)) return q.d = U.leer(JSON.parse(g.txt)); } catch (e) { /* se vuelve a pedir */ }
      const r = fila.then(async () => { const j = await overpass(U.pide(c)); nat("guardaMapa", { k, txt: JSON.stringify(j) }).catch(() => {}); return q.d = U.leer(j); }); fila = r.catch(() => {}); try { return await r; } catch (e) { return null; } })();
  }
  const cerca4 = (p, m) => { const o = {}; [[0, 0], [m, m], [m, -m], [-m, m], [-m, -m]].forEach((q) => { const c = U.celda(U.global(p, q)); o[c] = c; }); return Object.values(o); };
  const saca = (capa) => { const s = mapa.getSource(E.fu); if (!s) return []; try { return s.type === "vector" ? mapa.querySourceFeatures(E.fu, { sourceLayer: capa }) : mapa.querySourceFeatures(E.fu).filter((f) => f.properties._l === capa); } catch (e) { return []; } };
  function casas(o, R) {
    const l = [], ya = new Set(); saca("building").forEach((f) => { const p = f.properties; if (p.hide_3d) return; (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.type === "MultiPolygon" ? f.geometry.coordinates : []).forEach((g) => { const q = U.local(o, g[0][0]); if (Math.hypot(...q) > R) return; const k = q.map((n) => Math.round(n * 2)).join() + g[0].length; if (ya.has(k)) return; ya.add(k); l.push({ r: g[0].map((z) => U.local(o, z)), h: Math.max(3, +p.render_height || 6), b: +p.render_min_height || 0, d: Math.hypot(...q) }); }); }); return l.sort((a, b) => a.d - b.d).slice(0, E.ahorro ? 500 : 1500);
  }
  const dentro = (z, r) => { let d = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > z[1]) !== (r[j][1] > z[1]) && z[0] < (r[j][0] - r[i][0]) * (z[1] - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) d = !d; return d; };
  async function escenario(forza) {
    if (!pintado || !esc || !E.tres && !E.v && mapa.getZoom() < 15.5 || !cam.p && !E.yo) return; const o = (cam.p || E.yo.p).slice(), R = esc.E.radio, ade = E.v && E.yo ? Math.min(150, E.yo.vel * 7) : 0, c = ade ? G.mueve(o, 0, ade, cam.h) : o; if (!forza && E.centro && G.dist(E.centro, c) < R * .32 && E.completa) return; if (armando) { pendiente = true; return; }
    armando = true; try {
      const cs = cerca4(c, R), ya = cs.map((k) => celdas["c" + k.join("_")]).filter((x) => x && x.d); let ds; const todas = Promise.all(cs.map(celda));
      if (ya.length === cs.length) ds = ya.map((x) => x.d); else { ds = await Promise.race([todas, espera(E.centro ? 1500 : 700).then(() => null)]); if (ds && ds.some((x) => !x)) ds = null; }
      const dat = ds ? { vias: [].concat(...ds.map((d) => d.vias)), puntos: [].concat(...ds.map((d) => d.puntos)) } : BA.completa(U.deTeselas(saca("transportation")), c, R + 60); if (!ds) todas.then((l) => { if (l.every((x) => x)) { E.completa = false; escenario(true); } });
      const cc = E.mb ? [] : casas(c, R), S = U.armar(dat, c, R, { enCasa: (z) => cc.some((b) => Math.hypot(b.r[0][0] - z[0], b.r[0][1] - z[1]) < 45 && dentro(z, b.r)) }); if (E.mb) { S.arboles = []; S.faros = []; } const ru = E.v ? pedazo(E.v.r, Math.max(0, cam.s - 200), Math.min(E.v.r.m, cam.s + R + 200)).map((q) => U.local(c, q)) : null;
      if (await esc.construye(c, S, cc, ru)) { E.centro = c; E.completa = !!ds && (E.mb || cc.length > 0 || Date.now() - (E.t0 || 0) > 12000); E.t0 = E.t0 || Date.now(); E.ext.forEach((id) => { try { mapa.setLayerZoomRange(id, 0, cc.length ? 15.3 : 24); } catch (e) { /* esa capa no */ } }); E.pin = undefined; cintaYa(); flechaGiro(true); anda3(); }
      if (E.v && ds) { const d = G.mueve(o, 0, 900, cam.h); cerca4(d, 50).forEach(celda); }
    } catch (e) { console.warn("ciudad 3D: " + e.message); } finally { armando = false; if (pendiente) { pendiente = false; setTimeout(escenario, 60); } }
  }

  // ---------------------------------------------------------------- dónde voy
  function gps(q) {
    if (q.edad > 30000 && E.yo) return; if (E.sim && !q.sim) return; const p = [q.lon, q.lat], antes = E.yo; if (!E.v && q.prec > 200 && antes && antes.prec < 100) return; const vel = Math.max(0, q.vel); let h = antes ? antes.h : 0; if (q.rumbo >= 0 && vel > .8) h = q.rumbo; else if (antes && antes.a && G.dist(antes.a, p) > 25) h = G.rumbo(antes.a, p);
    E.yo = { p, h, vel, prec: q.prec, t: performance.now(), a: antes && antes.a && G.dist(antes.a, p) < 25 ? antes.a : p };
    if (E.v) anda(q); else {
      let z = p, hh = h; if (esc && esc.E.S && esc.E.o && E.modo !== "pie") { const c = U.calle(esc.E.S, U.local(esc.E.o, p), vel > 1.2 ? h : null, 28); if (c) { hh = vel > 1.2 || (antes && antes.h) ? c.h : c.h; const la = vel > 1.2 ? U.carril(c.v, 0) : c.v.w / 2 - 1.2; z = U.global(esc.E.o, U.al(c.p, c.h, la, 0)); } } E.libre = { p: z, h: hh }; if (!cam.p) { cam.p = z; cam.h = hh; if (E.sigue && !E.rutas.length && mapa) mapa.jumpTo({ center: z, zoom: meta(), pitch: E.tres ? 60 : 0, bearing: E.tres ? hh : 0 }); }
      frente();
    } velocidad(); anda3(); escenario();
  }
  /** Sin ruta también avisa cámaras, peajes y trenes que vienen de frente. */
  function frente() { const y = E.yo; if (!y || y.vel < 6 || E.modo === "pie" || !BA.hay) return; const x = BA.deFrente(y.p, y.h, Math.max(260, y.vel * 20)); if (!x || (E.avisos = E.avisos || {})[x.id] > Date.now() - 3e5) return; E.avisos[x.id] = Date.now(); di(G.avisoVia(x, x.d)); }
  const meta = () => { const v = E.yo ? E.yo.vel : 0; return (E.modo === "pie" ? 19.4 : E.v || v > 1.5 ? (v > 24 ? 17.5 : v > 16 ? 18.4 : v > 9 ? 19.1 : 19.5) : 18.6) - (E.tres ? 0 : 1.6); };
  const margen = () => { const H = ALTO(); return E.v ? { top: Math.round(H * .4) + 40, bottom: 110, left: 0, right: 0 } : { top: Math.round(H * .18), bottom: 60, left: 0, right: 0 }; };
  let anim = 0, tAnt = 0, lentos = 0, cuadros = 0;
  function anda3() { if (!anim && !document.hidden && mapa) { tAnt = performance.now(); anim = requestAnimationFrame(paso); } }
  /** Un solo cuadro a la vez: mover la cámara avisa «moveend», que no debe pedir otro cuadro por su cuenta. */
  function paso(t) { anim = -1; let sigue = false; try { sigue = cuadro(t); } finally { anim = sigue ? requestAnimationFrame(paso) : 0; } }
  function cuadro(t) {
    if (!mapa || document.hidden) return false; const dt = Math.min(.25, Math.max(.001, (t - tAnt) / 1000)); tAnt = t; let quieto = true; const k = (r) => 1 - Math.exp(-dt * r), yo = E.yo;
    if (E.v && E.sig && yo) {                              // por la ruta: entre una lectura y otra sigue avanzando a tu velocidad
      const r = E.v.r; if (E.sig.fuera || E.sig.lejos) { const d = { p: yo.p, h: yo.h }; cam.p = cam.p ? [cam.p[0] + (d.p[0] - cam.p[0]) * k(3), cam.p[1] + (d.p[1] - cam.p[1]) * k(3)] : d.p; cam.h = (cam.h + G.giro(cam.h, d.h) * k(4) + 360) % 360; } else {
        const ob = Math.min(r.m, E.sig.s + yo.vel * Math.min(1.8, (t - yo.t) / 1000)); if (Math.abs(ob - cam.s) > 90) cam.s = ob; cam.s = Math.max(0, cam.s + yo.vel * dt * .9 + (ob - cam.s - yo.vel * dt * .9) * k(2.2)); const e = G.en(r, cam.s), ad = G.en(r, cam.s + 3 + yo.vel * .25), h = (e.h + G.giro(e.h, ad.h) * .5 + 360) % 360; cam.h = (cam.h + G.giro(cam.h, h) * k(7) + 360) % 360; let la = 0;
        if (esc.E.S && esc.E.o) { const c = U.calle(esc.E.S, U.local(esc.E.o, e.p), e.h, 12), g = E.sig.sig, f = g && g.s - cam.s < 260 ? g.flecha : ""; if (c) la = E.modo === "pie" ? (c.v.w > 5 ? c.v.w / 2 + 1.1 : 0) : U.carril(c.v, /^der/.test(f) ? 1 : /^(izq|vuelta)/.test(f) ? -1 : 0); } cam.lat += (la - cam.lat) * k(.9); cam.p = G.mueve(e.p, cam.lat, 0, e.h); quieto = yo.vel < .3 && Math.abs(ob - cam.s) < .4; E.avance = e; }
    } else if (E.libre) { const d = E.libre, v = yo ? yo.vel : 0, q = v > 1 ? G.mueve(d.p, 0, v * Math.min(1.8, (t - yo.t) / 1000), d.h) : d.p, D = cam.p ? G.dist(cam.p, q) : 999; if (D > 300) cam.p = q; cam.p = [cam.p[0] + (q[0] - cam.p[0]) * k(2.6), cam.p[1] + (q[1] - cam.p[1]) * k(2.6)]; cam.h = (cam.h + G.giro(cam.h, d.h) * k(3.5) + 360) % 360; quieto = D < .25 && Math.abs(G.giro(cam.h, d.h)) < .6 && v < .5; }
    if (!cam.p || !esc) return false; const al = esc.altura(cam.p, cam.h); cam.alt += (al - cam.alt) * k(5); if (Math.abs(al - cam.alt) > .03) quieto = false; esc.vehiculo({ p: cam.p, h: cam.h, alto: cam.alt, vel: yo ? yo.vel : 0, modo: E.modo });
    if (E.v && E.avance) { esc.avanza(cam.s + (E.modo === "carro" ? 2.4 : .8), cam.lat); const d = desde(); if (E.cinta && E.cinta < E.v.r.m && E.cinta - cam.s < 350) cintaYa(); if (Math.abs(d - (E.pin === undefined ? -99 : E.pin)) > 2.5) { E.pin = d; pintaRuta(E.v.r, d); } flechaGiro(); }
    if (E.sigue && !E.gesto && !E.vuelo && (E.v || !E.rutas.length)) { const z = meta() + E.dz, b = E.tres ? cam.h : 0, pi = E.tres ? (E.v ? 66 : 62) : 0; if (cam.z === null || E.b0) { cam.z = mapa.getZoom(); cam.b = mapa.getBearing(); cam.pi = mapa.getPitch(); E.b0 = 0; } cam.z += (z - cam.z) * k(1.5); cam.b = cam.b + G.giro(cam.b, b) * k(E.v ? 3.2 : 2); cam.pi += (pi - cam.pi) * k(2.2); if (Math.abs(z - cam.z) > .01 || Math.abs(G.giro(cam.b, b)) > .3 || Math.abs(pi - cam.pi) > .2) quieto = false; mapa.jumpTo({ center: cam.p, zoom: cam.z, bearing: cam.b, pitch: cam.pi, padding: margen() }); } else { cam.z = null; mapa.triggerRepaint(); }
    if (E.modo === "pie") quieto = quieto && !(yo && yo.vel > .3);
    if (!quieto) { cuadros++; if (dt > .06) lentos++; if (cuadros > 240) { if (lentos > 130 && !E.ahorro && pref.calidad !== "alta") { E.ahorro = true; esc.E.detalle = 0; esc.E.radio = 260; try { mapa.setPixelRatio(1.3); } catch (e) { /* mapa sin esa opción */ } escenario(true); } cuadros = lentos = 0; } } return !quieto;
  }
  /** La flecha blanca del próximo giro, pintada sobre la vía. */
  function flechaGiro(forza) { const g = E.v && E.sig && E.sig.sig, r = E.v && E.v.r, si = g && g.flecha !== "fin" && g.s - cam.s < 170; const k = si ? g.s : -1; if (!esc || (k === E.fl && !forza && (!si || Math.abs(cam.lat - E.flat) < .5))) return; E.fl = k; E.flat = cam.lat; esc.flecha(si ? pedazo(r, Math.max(0, g.s - 20), Math.min(r.m, g.s + 20)) : null, 0, cam.lat); }
  const boton = () => $("#aqui").setAttribute("aria-pressed", E.sigue);
  function velocidad() { const k = Math.round((E.yo ? E.yo.vel : 0) * 3.6), s = E.sig ? E.sig.s : 0; let m = E.v ? G.limite(E.lims, s) : 0; if (!m && esc && esc.E.S && esc.E.o && cam.p) { const c = U.calle(esc.E.S, U.local(esc.E.o, cam.p), cam.h, 14); m = c ? c.v.max : 0; } const v = $("#vel"); v.hidden = E.modo === "pie" || !(E.v || k > 4); $("#kmh").textContent = k; $("#lim").hidden = !m; $("#lim").textContent = m; $("#arco").style.strokeDashoffset = String(Math.round(207 * (1 - Math.min(1, k / 120)))); const pasa = m && k > m + 5; v.classList.toggle("pasa", !!pasa); if (pasa && !E.pasa && Date.now() - (E.tpasa || 0) > 60000) { E.tpasa = Date.now(); di(`Vas a ${k}. Aquí el límite es ${m}.`); } E.pasa = pasa; }

  // ---------------------------------------------------------------- buscar
  async function ubica() { if (E.yo) return E.yo.p; const u = await nat("ubicacion"); gps(u); return [u.lon, u.lat]; }
  const sinRed = () => navigator.onLine === false;
  /** Sin internet solo se sabe de los sitios ya visitados o guardados. */
  const recientes = (q) => (pref.recientes || []).filter((x) => Jv.parecido(q, x.n + " " + x.dir) >= .6).map((x) => Object.assign({}, x, { d: E.yo ? G.dist(E.yo.p, x.p) : 0 }));
  async function busca(q) { if (sinRed()) { const l = recientes(q); if (l.length) return l; throw new Error("Sin internet solo puedo llevarte a lugares guardados, a los últimos que visitaste o a un punto que mantengas tocado en el mapa."); } const p = E.yo ? E.yo.p : await ubica().catch(() => null); let l = []; try { l = G.leerBusca(await trae(G.urlBusca(q, p)), p); } catch (e) { /* el otro buscador */ } if (!l.length || !l.some((x) => Jv.parecido(q.split(",")[0], x.n + " " + x.dir) >= .7)) { const m = G.leerBusca(await trae(G.urlBusca2(q, p)), p); l = m.concat(l); } if (p && l.some((x) => x.d < 80000)) l = l.filter((x) => x.d < 400000);      /* hay uno cerca: sobran los de otro país */
    const v = {}; return l.filter((x) => { const c = x.n + x.p.map((n) => n.toFixed(3)); return v[c] ? false : (v[c] = 1); }).slice(0, 10); }
  /** Con la ciudad descargada, la ruta se calcula aquí mismo. */
  async function trazaAqui(de, a) {
    const b = [Math.min(de[0], a[0]) - .018, Math.min(de[1], a[1]) - .018, Math.max(de[0], a[0]) + .018, Math.max(de[1], a[1]) + .018], x = U.celda([b[0], b[1]]), y = U.celda([b[2], b[3]]); if ((y[0] - x[0] + 1) * (y[1] - x[1] + 1) > 500) return []; const v = []; let hay = 0;
    for (let i = x[0]; i <= y[0]; i++) { const f = []; for (let j = x[1]; j <= y[1]; j++) { const k = "c" + i + "_" + j; f.push(celdas[k] && celdas[k].d ? celdas[k].d : nat("leeMapa", { k }).then((g) => g && g.txt ? U.leer(JSON.parse(g.txt)) : null, () => null)); } (await Promise.all(f)).forEach((d) => { if (d) { hay++; d.vias.forEach((q) => v.push(q)); } }); } if (!hay) return []; const r = RE.ruta(v, de, a, E.modo); return r ? [r] : [];
  }
  async function traza(a) { const de = await ubica(); let r = []; if (sinRed()) { r = await trazaAqui(de, a); if (!r.length) throw new Error("Sin internet no tengo las calles de ese trayecto. Con internet di «descarga el mapa de mi ciudad»."); return r; } try { return await trazaRed(de, a); } catch (e) { r = await trazaAqui(de, a).catch(() => []); if (r.length) return r; throw e; } }
  async function trazaRed(de, a) { let r = []; if (pref.token) try { r = G.leerRuta2(await trae(G.urlMapbox(de, a, E.modo, pref.token, pref.peajes))); } catch (e) { /* las gratuitas */ } if (!r.length) try { r = G.leerRuta(await trae(G.urlRuta(de, a, E.modo, { peajes: pref.peajes }))); } catch (e) { /* la de respaldo */ } if (!r.length) r = G.leerRuta2(await trae(G.urlRuta2(de, a, E.modo))); if (!r.length) throw new Error("No encontré un camino hasta allá."); return r.sort((x, y) => x.seg - y.seg).slice(0, 3); }

  // ---------------------------------------------------------------- hoja de abajo
  let cerrarHoja = null; function hoja(h) { if (cerrarHoja) { cerrarHoja(); cerrarHoja = null; } const x = $("#hoja"); x.hidden = !h; if (h) x.replaceChildren(...h.filter((n) => n !== null && n !== undefined)); x.scrollTop = 0; }
  const quitaMarcas = () => { E.marcas.concat(E.burb).forEach((m) => m.remove()); E.marcas = []; E.burb = []; }, marca = (p, c, t, f, l) => { if (!mapa) return; const n = el("div", c, t); if (f) n.addEventListener("click", (e) => { e.stopPropagation(); f(); }); (l || E.marcas).push(new ml.Marker({ element: c === "punto" ? el("div", "", n) : n, anchor: c === "punto" || /burb/.test(c) ? "bottom" : "center" }).setLngLat(p).addTo(mapa)); };
  function encuadra(ps, abajo) { if (!mapa) return; const b = new ml.LngLatBounds(ps[0], ps[0]); ps.forEach((p) => b.extend(p)); E.vuelo = 1; cam.z = null; mapa.setPadding({ top: 0, bottom: 0, left: 0, right: 0 }); mapa.fitBounds(b, { padding: { top: 150, left: 50, right: 70, bottom: Math.min(ALTO() * .56, abajo || 330) }, pitch: 0, bearing: 0, maxZoom: 16, duration: 900 }); setTimeout(() => { E.vuelo = 0; }, 950); }
  const dis = (m) => m < 950 ? `${Math.max(10, Math.round(m / 10) * 10)} m` : `${(m / 1000).toFixed(m < 10000 ? 1 : 0).replace(".", ",")} km`;
  function lista(tit, l) { E.sigue = false; boton(); quitaMarcas(); l.forEach((x, i) => marca(x.p, "lug", String(i + 1), () => destino(x))); hoja([el("h2", "", tit), ...l.map((x, i) => { const b = el("button", "it", el("span", "", `${i + 1}. ${x.n}`, x.dir ? el("small", "", x.dir) : null), el("span", "sua", x.d ? dis(x.d) : "")); b.addEventListener("click", () => destino(x)); return b; })]); encuadra(l.map((x) => x.p).concat(E.yo ? [E.yo.p] : [])); }
  let turno = 0;
  async function destino(x) {
    const mio = ++turno; E.dest = x; quitaMarcas(); marca(x.p, "punto"); hoja([el("h2", "", x.n), el("p", "sua", "Buscando el mejor camino…")]); E.sigue = false; boton(); let l; try { l = await traza(x.p); } catch (e) { if (mio !== turno) return ""; E.rutas = []; hoja([el("h2", "", x.n), el("p", "mal", e.message), btn("Reintentar", () => destino(x), "p")]); return e.message; } if (mio !== turno) return ""; E.rutas = l; E.n = 0; escoge(); return `${x.n} está a ${dis(l[0].m)}: ${G.minutos(l[0].seg)}${l[0].por ? " por " + l[0].por : ""}.`;
  }
  const trafico = (r) => { if (!r.traf) return ""; let m = 0; r.traf.forEach((t) => { if (t.k > 1) m += t.b - t.a; }); return m > r.m * .25 ? "tráfico pesado" : m > 300 ? "algo de tráfico" : "sin trancones"; };
  function escoge() {
    const x = E.dest, MO = [["carro", "Carro"], ["moto", "Moto"], ["bici", "Bici"], ["pie", "A pie"]], r = E.rutas[E.n]; pintaRuta(r, 0); fuente("otras", col(E.rutas.map((q, i) => linea(q.geo, { i })).filter((_, i) => i !== E.n))); encuadra(r.geo.filter((_, i) => i % 9 === 0).concat([x.p]), 470);
    E.burb.forEach((m) => m.remove()); E.burb = []; E.rutas.forEach((q, i) => { let m = { d: -1, p: null }; for (let f = .25; f <= .75; f += .05) { const p = G.en(q, q.m * f).p, d = Math.min(...E.rutas.filter((_, j) => j !== i).map((o) => G.cerca(o, p).d).concat(E.rutas.length > 1 ? [] : [1])); if (d > m.d) m = { d, p }; } marca(m.p, "burb" + (i === E.n ? " on" : ""), G.minutos(q.seg), () => { E.n = i; escoge(); }, E.burb); });
    const pe = el("button", "b" + (pref.peajes ? " on" : ""), "Sin peajes"); pe.setAttribute("aria-pressed", !!pref.peajes); pe.addEventListener("click", () => { pref.peajes = !pref.peajes; guarda(); destino(x); });
    hoja([el("h2", "", x.n), x.dir ? el("p", "sua", x.dir) : null, el("div", "fila", ...MO.map(([k, n]) => btn(n, () => { ponModo(k); destino(x); }, k === E.modo ? "on" : "")), E.modo === "carro" || E.modo === "moto" ? pe : null),
      ...E.rutas.map((q, i) => { const b = el("button", "it" + (i === E.n ? " on" : ""), el("span", "", G.minutos(q.seg) + (q.por ? " por " + q.por : ""), el("small", "", [dis(q.m), q.peaje ? "con peaje" : "", trafico(q)].filter(Boolean).join(", "))), el("span", "", i === E.n ? "Elegida" : "")); b.addEventListener("click", () => { E.n = i; escoge(); }); return b; }),
      el("div", "fila", btn("Empezar", () => empieza(), "p"), btn("Simular", () => empieza(true)), btn("Google Maps", () => nat("abrirUrl", { url: `https://www.google.com/maps/dir/?api=1&destination=${x.p[1]},${x.p[0]}` }))), el("p", "sua", (r.local ? "Ruta calculada en el celular, sin internet: no sabe de cierres ni de giros prohibidos. " : r.traf ? "Tiempo con el tráfico de ahora. " : "Tiempo sin contar el tráfico. ") + "Datos de OpenStreetMap: obedece siempre las señales de la vía.")]);
  }
  function ponModo(k) { E.modo = pref.modo = k; guarda(); if (esc) esc.vehiculo({ modo: k }); anda3(); }

  // ---------------------------------------------------------------- el viaje
  const di = (t) => { if (!E.mudo && t) A.habla(t); };
  async function empieza(sim) {
    const r = E.rutas[E.n]; if (!sim && E.dest.n !== "Punto en el mapa") { pref.recientes = [{ n: E.dest.n, dir: E.dest.dir || "", p: E.dest.p }].concat((pref.recientes || []).filter((x) => G.dist(x.p, E.dest.p) > 60)).slice(0, 15); guarda(); } quitaMarcas(); marca(E.dest.p, "punto"); fuente("otras", vacio); E.v = G.viaje(r, E.modo); E.sig = null; E.sigue = true; E.dz = 0; E.cosas = []; E.lims = r.lims || []; E.pin = undefined; E.fl = null; cam.s = 0; cam.lat = 0; E.b0 = 1; document.body.classList.add("yendo"); boton(); hoja([el("p", "sua", "Ubicándote…")]); escenario(true); extras(r);
    if (sim) { simula(r); return; } try { await nat("seguir", { on: true, viaje: true }); } catch (e) { termina(); hoja([el("p", "mal", e.message)]); return; } if (E.yo) anda({ lon: E.yo.p[0], lat: E.yo.p[1], vel: E.yo.vel, rumbo: E.yo.h, prec: E.yo.prec });
  }
  /** Recorre la ruta sin moverte, a buen ritmo y frenando en los giros. */
  function simula(r) {
    const TOPE = { carro: 15, moto: 15, bici: 7, pie: 2.4 }[E.modo]; let v = 0, t = performance.now(); const yo = E.yo, S = E.sim = { s: 0, para: () => { clearInterval(E.sim.r); E.sim = null; E.yo = yo; } };
    const q = () => { let s = S.s; const n = performance.now(), dt = (n - t) / 1000; t = n; const g = r.man.find((m) => m.s > s + 4), a = g ? g.s - s : 99, ob = g && g.flecha !== "recto" && a < 60 ? Math.max(E.modo === "pie" ? 1.4 : 4.5, TOPE * a / 70) : TOPE * (r.m > 20000 ? 1.5 : 1); v += (ob - v) * Math.min(1, dt * .9); s = S.s = Math.min(r.m, s + v * dt); const e = G.en(r, s); gps({ lon: e.p[0], lat: e.p[1], vel: v, rumbo: e.h, prec: 4, edad: 0, sim: 1 }); }; E.sim.r = setInterval(q, 500); q();
  }
  async function extras(r) {                             // límites, cámaras, peajes y carriles: si no llegan, el viaje sigue igual
    const vale = () => E.v && E.v.r === r; if (E.modo !== "carro" && E.modo !== "moto") return;
    /* primero lo que ya trae la app; internet lo completa */ if (BA.hay) { E.cosas = BA.enRuta(r) || []; BA.carriles(r); if (!r.lims) E.lims = BA.limites(r); } if (sinRed()) return;
    if (!r.lims) trae("https://valhalla1.openstreetmap.de/trace_attributes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(G.pideLimites(r)) }).then((j) => { if (vale() && G.limites(j).some((x) => x.max)) E.lims = G.limites(j); }, () => {});
    overpass(G.pideVia(r), 20).then((j) => { if (!vale()) return; const antes = E.cosas; E.cosas = G.camaras(r, j); antes.forEach((x) => { const y = E.cosas.find((q) => q.k === x.k && Math.abs(q.s - x.s) < 80); if (y) y.ya = x.ya; else E.cosas.push(x); }); E.cosas.sort((x, y) => x.s - y.s); const p = E.cosas.filter((x) => x.k === "peaje").length; if (p) { const n = el("p", "sua", p === 1 ? "Hay un peaje en el camino." : `Hay ${p} peajes en el camino.`); E.nota = n; setTimeout(() => { E.nota = null; }, 15000); } }, () => {});
    if (!r.man.some((m) => m.carr)) { const q = G.pideCarriles(r); if (q) overpass(q, 20).then((j) => { if (!vale()) return; const v = U.leer({ elements: (j.elements || []).map((e) => Object.assign(e, { tags: Object.assign({ highway: "primary" }, e.tags) })) }).vias; r.man.forEach((m) => { if (m.s < 40 || m.flecha === "fin") return; const e = G.en(r, m.s - 25); let k = null; v.forEach((x) => { for (let i = 1; i < x.pts.length; i++) { const c = U.cercaSeg([0, 0], U.local(e.p, x.pts[i - 1]), U.local(e.p, x.pts[i])); if (c.d < 9 && U.dif(G.rumbo(x.pts[i - 1], x.pts[i]), e.h) < 35 && (!k || c.d < k.d)) k = { d: c.d, x }; } }); if (k) m.carr = U.carriles(k.x.giros, m.flecha); }); }, () => {}); }
  }
  const FL = { recto: "M24 42V8M12 20L24 8l12 12", der: "M14 42V24a6 6 0 0 1 6-6h18M28 8l10 10-10 10", izq: "M34 42V24a6 6 0 0 0-6-6H10M20 8L10 18l10 10", der1: "M16 42V28L34 12M20 11h15v15", izq1: "M32 42V28L14 12M28 11H13v15", der2: "M14 42V12l18 18M34 16v16H18", izq2: "M34 42V12L16 30M14 16v16h16", vuelta: "M34 42V20a10 10 0 0 0-20 0v14M6 26l8 9 8-9", glorieta: "M24 44V34M24 34a9 9 0 1 1 9-9M33 25l8-8M31 15h11v11", fin: "M14 44V6h22l-6 9 6 9H14" };
  const dirFl = (d) => d.some((x) => /sharp right/.test(x)) ? "der2" : d.some((x) => /slight right|merge to right/.test(x)) ? "der1" : d.some((x) => /right/.test(x)) ? "der" : d.some((x) => /slight left|merge to left/.test(x)) ? "izq1" : d.some((x) => /left/.test(x)) ? "izq" : d.some((x) => /reverse|uturn/.test(x)) ? "vuelta" : "recto";
  function anda(q) {
    const f = E.v.paso(q); f.lejos = f.p[0] === q.lon && f.p[1] === q.lat && !E.v.listo; E.sig = f; const r = E.v.r; if (E.b0 && !cam.s) cam.s = f.s; f.di.forEach((t, i) => i ? setTimeout(() => di(t), 3500) : di(t));
    const g = f.sig; if (g && g.carr && !g.dijoCarr && f.a < Math.max(260, q.vel * 20) && f.a > 60) { g.dijoCarr = 1; const t = U.dichoCarril(g.carr); setTimeout(() => di(t), f.di.length ? 3200 : 0); }
    const c = E.cosas.find((x) => !x.ya && x.s > f.s && x.s - f.s < Math.max(x.k === "peaje" ? 900 : 300, q.vel * (x.k === "peaje" ? 50 : 22))); if (c && !f.di.length) { c.ya = 1; di(G.avisoVia(c, c.s - f.s)); } const prox = E.cosas.find((x) => x.s > f.s + 5 && x.s - f.s < 1200);
    $("#sigue").hidden = !g; if (g) { $("#a").textContent = g.flecha === "fin" && f.a < 40 ? "Llegaste" : dis(f.a); $("#calle").textContent = g.flecha === "fin" ? E.dest.n : g.texto; const s = $("#flecha"); if (s.dataset.f !== g.flecha) { s.dataset.f = g.flecha; const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", FL[g.flecha] || FL.recto); s.replaceChildren(p); }
      const k = g.carr && f.a < 600 ? g.s : -1, x = $("#carr"); if (x.dataset.k !== String(k)) { x.dataset.k = k; x.hidden = k < 0; x.replaceChildren(...(k < 0 ? [] : g.carr.map((l) => { const n = svg(FL[dirFl(l.dir)], "0 0 48 48"); if (l.sirve) n.classList.add("si"); return n; }))); } }
    const av = $("#via"); av.hidden = !prox; if (prox) av.textContent = `${{ cam: "Cámara", peaje: "Peaje", tren: "Cruce de tren" }[prox.k]} a ${dis(prox.s - f.s)}${prox.max ? `, máx. ${prox.max}` : ""}`;
    const h = new Date(Date.now() + f.seg * 1000), lleg = Jv.hora12(Jv.dos(h.getHours()) + ":" + Jv.dos(h.getMinutes())); hoja([el("div", "viaje", el("div", "", el("strong", "", G.minutos(f.seg)), el("p", "sua", `${dis(f.falta)}, llegas a las ${lleg}${E.sim ? " (simulación)" : ""}`)), btn("Terminar", () => termina(true))), E.nota]);
    if (f.llego && !E.fin) { E.fin = 1; if (!E.sim && (E.modo === "carro" || E.modo === "moto")) { pref.carro = { p: E.yo.p, t: Date.now(), nota: "", que: E.modo }; guarda(); } vuelta(); setTimeout(() => { E.fin = 0; termina(); }, 7500); } else if (f.fuera && !E.sim && Date.now() - (E.re || 0) > 9000) { E.re = Date.now(); di("Busco otro camino."); const v = E.v; traza(E.dest.p).then((l) => { if (E.v === v) cambia(l); }, () => {}); }
    else if (r.traf && !E.sim && Date.now() - (E.tr || (E.tr = Date.now())) > 18e4) { E.tr = Date.now(); const v = E.v; traza(E.dest.p).then((l) => { if (E.v !== v || !l[0].traf) return; const gana = f.seg - l[0].seg; if (gana > 180) di(`Hay una ruta que ahorra ${G.minutos(gana)}. La tomo.`); cambia(l); }, () => {}); }
  }
  function cambia(l) { E.rutas = l; E.n = 0; E.v = G.viaje(l[0], E.modo); E.v.hechos.ini = 1; E.pin = undefined; cam.s = 0; pintaRuta(l[0], 0); cintaYa(); E.cosas = []; E.lims = l[0].lims || []; extras(l[0]); }
  /** Al llegar, la cámara da una vuelta alrededor del destino. */
  function vuelta() { if (!E.tres || !mapa) return; E.vuelo = 1; const b = mapa.getBearing(); cam.z = null; mapa.easeTo({ center: E.dest.p, zoom: 18.3, pitch: 62, bearing: b + 120, duration: 6500, padding: { top: 0, bottom: 0, left: 0, right: 0 } }); setTimeout(() => { E.vuelo = 0; }, 6600); }
  function termina(quiso) { if (!E.v) return; if (E.sim) E.sim.para(); E.v = null; E.sig = null; E.rutas = []; E.fl = null; E.fin = 0; E.cinta = 0; if (esc) { esc.flecha(null); esc.ponRuta(null); } document.body.classList.remove("yendo"); ["#sigue", "#via", "#carr"].forEach((s) => { $(s).hidden = true; }); $("#carr").dataset.k = ""; hoja(null); quitaMarcas(); ["ruta", "otras"].forEach((s) => fuente(s, vacio)); E.sigue = true; E.dz = 0; E.vuelo = 0; E.b0 = 1; boton(); nat("seguir", { on: true }).catch(() => {}); if (E.yo) { E.libre = { p: E.yo.p, h: cam.h }; } velocidad(); anda3(); if (quiso) A.callar(); }

  // ---------------------------------------------------------------- «Tu vehículo» y el mapa
  function garaje() {
    const cv = el("canvas", "pre"), cu = (t, l, v, f) => el("div", "", el("p", "sua", t), el("div", "fila", ...l.map(([k, n]) => btn(n, () => { f(k); garaje(); }, k === v ? "on" : "")))); const c = pref.color || "#1e88ff";
    const pi = el("div", "fila", ...PINTURAS.map(([k, n]) => { const b = el("button", "pint" + (k === c ? " on" : "")); b.style.background = k; b.setAttribute("aria-label", n); b.addEventListener("click", () => { pref.color = k; guarda(); if (esc) esc.color(k); garaje(); }); return b; }));
    const tk = el("input"); tk.type = "text"; tk.placeholder = pref.token ? "Guardada: pega otra para cambiarla" : "pk.…"; tk.autocapitalize = "off"; tk.setAttribute("aria-label", "Clave pública de Mapbox"); const ms = el("p", "sua", pref.token ? (E.mb ? "Con Mapbox: tráfico en vivo y ciudad detallada." : "Mapbox no abrió; sigo con el mapa gratis.") : "Opcional. Con una clave pública de Mapbox (empieza por pk.) tienes tráfico en vivo y satélite. Tiene un cupo gratis al mes; mira sus precios antes."); ms.id = "mb-msg";
    hoja([el("h2", "", "Tu vehículo"), cv, cu("Voy en", [["carro", "Carro"], ["moto", "Moto"], ["bici", "Bici"], ["pie", "A pie"]], E.modo, ponModo), el("p", "sua", "Color"), pi, cu("Luz del mapa", [["auto", "Según la hora"], ["dia", "Día"], ["noche", "Noche"]], pref.luz || "auto", (k) => { pref.luz = k; guarda(); luz(true); }), E.mb ? cu("Mapa", [["no", "Calles"], ["si", "Satélite"]], E.sat ? "si" : "no", (k) => { E.sat = k === "si"; pintado = false; mapa.setStyle(estilo()); }) : null,
      el("h2", "", "Tráfico en vivo"), ms, tk, el("div", "fila", btn("Guardar", () => { const t = tk.value.trim(); if (!/^pk\.[\w.-]{40,}$/.test(t)) { ms.className = "mal"; ms.textContent = "Esa no parece una clave pública de Mapbox: empieza por «pk.»."; return; } pref.token = t; guarda(); location.reload(); }, "p"), btn("Conseguir clave", () => nat("abrirUrl", { url: "https://console.mapbox.com/account/access-tokens/" })), pref.token ? btn("Quitar", () => { delete pref.token; guarda(); location.reload(); }) : null), btn("Cerrar", () => hoja(null))]);
    let fin = null, ya = false; cerrarHoja = () => { ya = true; if (fin) fin(); }; if (esc) esc.muestra(cv, E.modo).then((f) => { if (ya) f(); else fin = f; });
  }
  function luz(forza) { const n = nocheYa(); if (n === E.noche && !forza) return; E.noche = n; if (!mapa) return; if (E.mb) { try { mapa.setConfigProperty("basemap", "lightPreset", n ? "night" : "day"); } catch (e) { /* ese estilo no */ } if (esc) esc.noche(n); } else { pintado = false; mapa.setStyle(estilo(), { diff: false }); } }
  setInterval(() => luz(false), 120000);

  // ---------------------------------------------------------------- lo que pide Jarvis
  async function cerca(k, ya) { hoja([el("p", "sua", `Buscando ${G.LUGARES[k][1]}…`)]); const p = await ubica(); let l = []; for (const m of [2000, 8000, 25000]) { l = G.leerLugares(await overpass(G.pideLugares(k, p, m)), p, k); if (l.length > 2) break; } if (!l.length) { hoja(null); return `No encontré ${G.LUGARES[k][1]} cerca en el mapa.`; } if (ya) return destino(l[0]); lista(may(G.LUGARES[k][1]) + " cerca", l); return `Encontré ${l.length}. Más cerca: ${l[0].n}, a ${dis(l[0].d)}.`; }
  const may = (s) => s[0].toUpperCase() + s.slice(1);
  async function pide(r) {
    if (r.modo) ponModo(r.modo); nat("seguir", { on: true }).catch((e) => { if (!E.yo) hoja([el("p", "mal", e.message)]); });
    if (r.simula) { if (!E.rutas.length || E.v) return "Primero dime a dónde vamos y después te simulo el viaje."; empieza(true); return ""; }
    if (r.empieza) { if (!E.rutas.length || E.v) return "Primero dime a dónde vamos."; empieza(); return ""; }
    if (r.cerca) return cerca(r.cerca, r.ya);
    if (r.punto) { if (E.v) termina(); return destino(r.punto); }
    if (r.a) { if (E.v) termina(); $("#q").value = r.a; hoja([el("p", "sua", `Buscando ${r.a}…`)]); const fav = Jv.favorito(pref, r.a); if (fav) return destino({ n: may(Jv.sitio(r.a)), dir: "", p: fav }); const l = await busca(r.a); if (!l.length) { hoja(null); return `No encuentro «${r.a}» en el mapa. Prueba con la dirección o el barrio.`; } const q = Jv.norm(r.a), ig = l.filter((x) => Jv.norm(x.n) === q), ba = ig.length ? ig : l.filter((x) => Jv.norm(x.n).includes(q)); if (r.primero || l.length === 1 || (ba.length && ba.every((x) => G.dist(x.p, ba[0].p) < 700))) return destino(ba[0] || l[0]);      /* uno solo, o varios puntos del mismo sitio */ lista("¿Cuál de estos?", l); return `Encontré ${l.length} lugares. Toca el que buscas.`; }
    return "";
  }
  const dime = (p) => p.then((t) => { if (/^No /.test(t)) hoja([el("p", "", t)]); }, (x) => hoja([el("p", "mal", x.message)]));
  $("#busca").addEventListener("submit", (e) => { e.preventDefault(); const q = $("#q").value.trim(); $("#q").blur(); if (q) { const k = G.lugar(q); dime(k ? cerca(k) : pide({ a: q })); } });
  Object.keys(G.LUGARES).slice(0, 9).forEach((k) => { const b = el("button", "", may(G.LUGARES[k][1])); b.addEventListener("click", () => dime(cerca(k))); $("#cats").append(b); });
  $("#volver").addEventListener("click", () => { if (!atras()) Jv.mapaCierra(); }); $("#aqui").addEventListener("click", () => { E.sigue = true; E.dz = 0; E.b0 = 1; if (!E.v && E.rutas.length) { hoja(null); E.rutas = []; quitaMarcas(); ["ruta", "otras"].forEach((s) => fuente(s, vacio)); } boton(); anda3(); });
  $("#tres").addEventListener("click", () => { E.tres = pref.tres = !E.tres; guarda(); $("#tres").textContent = E.tres ? "2D" : "3D"; E.sigue = true; boton(); anda3(); escenario(); }); $("#tres").textContent = E.tres ? "2D" : "3D"; $("#auto").addEventListener("click", garaje);
  $("#voz").addEventListener("click", () => { E.mudo = !E.mudo; $("#voz").classList.toggle("mudo", E.mudo); $("#voz").setAttribute("aria-label", E.mudo ? "Activar la voz" : "Silenciar la voz"); if (E.mudo) A.callar(); });
  function atras() { if (E.v) { A.pregunta("¿Terminar el viaje?", "Terminar", () => termina(true)); return true; } if (!$("#hoja").hidden) { hoja(null); quitaMarcas(); E.rutas = []; ["ruta", "otras"].forEach((s) => fuente(s, vacio)); E.sigue = true; E.b0 = 1; boton(); anda3(); return true; } return false; }
  document.addEventListener("visibilitychange", () => anda3()); boton(); abre(); Promise.all(["co_senales", "co_carriles"].map((f) => fetch("js/mapa/" + f + ".json").then((r) => r.ok ? r.json() : null).catch(() => null))).then(([a, b]) => { if (BA.pon(a, b)) { E.completa = false; escenario(true); } }); window.Jv.escena && setTimeout(() => esc && esc.carga(E.modo), 200);
  Jv.mapaListo({ pide, gps, atras, termina, falta: () => E.sig ? `Faltan ${G.metros(E.sig.falta)}, unos ${G.minutos(E.sig.seg)}.` : "No hay un viaje en marcha.", _E: E, get _mapa() { return mapa; }, get _esc() { return esc; }, _cam: cam });
})();
