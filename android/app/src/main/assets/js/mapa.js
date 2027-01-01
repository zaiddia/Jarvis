/* El mapa: buscar, escoger la ruta y guiar por voz. Mapa de OpenFreeMap (OpenStreetMap), rutas de Valhalla u OSRM, lugares de Overpass. Nada pide clave. */
(function () {
  "use strict";
  /* la geometría se hace en esta página: el mapa no acepta objetos creados en otra */
  const Jv = window.parent.Jv, A = Jv.app, G = window.Jv.gps, nat = (a, x) => Jv.nat(a, x), $ = (s) => document.querySelector(s), ml = window.maplibregl;
  const el = (t, c, ...h) => { const n = document.createElement(t); if (c) n.className = c; if (t === "button") n.type = "button"; h.forEach((x) => { if (x !== null && x !== undefined) n.append(x); }); return n; };
  const btn = (t, f, c) => { const b = el("button", "b " + (c || ""), t); b.addEventListener("click", f); return b; };
  const pref = A.d().ajustes.mapa = A.d().ajustes.mapa || {}, E = { yo: null, rutas: [], n: 0, modo: pref.modo || "carro", v: null, sig: null, mudo: false, sigue: true, tres: pref.tres !== false, cams: [], lims: [], marcas: [] };
  const noche = () => { const h = new Date().getHours(); return h < 6 || h >= 18; };
  ml.setWorkerUrl("js/mapa/maplibre-gl-csp-worker.js");
  const mapa = new ml.Map({ container: "m", style: `https://tiles.openfreemap.org/styles/${noche() ? "dark" : "liberty"}`, center: [-76.53, 3.45], zoom: 12, pitch: 0, attributionControl: { compact: true }, maxPitch: 70, fadeDuration: 150 });
  const vacio = { type: "FeatureCollection", features: [] }, linea = (c) => ({ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: c } });
  let pintado = false; const listo = new Promise((ok) => mapa.on("load", ok)); let sinMapa = false; mapa.on("error", (e) => { if (!pintado && !sinMapa) { sinMapa = true; hoja([el("p", "mal", "No pude traer el mapa. Revisa el internet; la guía por voz sigue funcionando."), el("p", "sua", String(e.error && e.error.message || "").slice(0, 90))]); } });
  listo.then(() => {
    pintado = true; const L = mapa.getStyle().layers, letras = (L.find((l) => l.type === "symbol") || {}).id, fu = Object.keys(mapa.getStyle().sources).find((s) => mapa.getStyle().sources[s].type === "vector");
    L.forEach((l) => { if (l.type === "symbol" && l.layout && l.layout["text-field"] && /place|road|highway|name/.test(l.id + (l["source-layer"] || ""))) try { if (!/ref|shield/.test(l.id)) mapa.setLayoutProperty(l.id, "text-field", ["coalesce", ["get", "name:es"], ["get", "name"]]); } catch (e) { /* esa capa no */ } });
    ["otras", "ruta", "hecho", "yo"].forEach((s) => mapa.addSource(s, { type: "geojson", data: vacio }));
    const ca = (id, src, col, w, o) => mapa.addLayer({ id, type: "line", source: src, layout: { "line-cap": "round", "line-join": "round" }, paint: { "line-color": col, "line-width": ["interpolate", ["linear"], ["zoom"], 9, w * .5, 14, w, 18, w * 2.4], "line-opacity": o || 1 } }, letras);
    ca("otras", "otras", "#7c8ba1", 6, .8); ca("ruta-b", "ruta", "#0b3b70", 10); ca("ruta", "ruta", "#2f9bff", 7); ca("hecho", "hecho", "#6b7787", 7);
    if (fu && !L.some((l) => l.type === "fill-extrusion")) try { mapa.addLayer({ id: "edificios", type: "fill-extrusion", source: fu, "source-layer": "building", minzoom: 14.5, paint: { "fill-extrusion-color": noche() ? "#1c2736" : "#d8d5cd", "fill-extrusion-height": ["coalesce", ["get", "render_height"], 6], "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0], "fill-extrusion-opacity": .85 } }, letras); } catch (e) { /* mapa sin edificios */ }
    mapa.addLayer({ id: "yo", type: "fill-extrusion", source: "yo", paint: { "fill-extrusion-color": ["get", "c"], "fill-extrusion-base": ["get", "z1"], "fill-extrusion-height": ["get", "z2"], "fill-extrusion-vertical-gradient": false } });
    mapa.on("click", "otras", () => {}); mapa.on("dragstart", () => { E.sigue = false; boton(); }); mapa.on("rotatestart", (e) => { if (e.originalEvent) { E.sigue = false; boton(); } });
    let pres; const ini = (e) => { clearTimeout(pres); if (e.originalEvent.touches && e.originalEvent.touches.length > 1) return; pres = setTimeout(() => { if (!E.v) destino({ n: "Punto en el mapa", dir: "", p: [e.lngLat.lng, e.lngLat.lat] }); }, 650); }; mapa.on("touchstart", ini); ["touchend", "touchmove", "dragstart", "zoomstart"].forEach((n) => mapa.on(n, () => clearTimeout(pres))); mapa.on("contextmenu", (e) => { if (!E.v) destino({ n: "Punto en el mapa", dir: "", p: [e.lngLat.lng, e.lngLat.lat] }); });
    Object.keys(ultimo).forEach((s) => mapa.getSource(s).setData(ultimo[s])); dibuja(); if (E.dest && E.rutas.length && !E.v) encuadra(E.rutas[E.n].geo.filter((_, i) => i % 9 === 0).concat([E.dest.p]), 360);
  });
  const ultimo = {}, fuente = (s, d) => { ultimo[s] = d; if (pintado) mapa.getSource(s).setData(d); };

  // ---------------------------------------------------------------- yo
  const cam = { p: null, h: 0 };                        // lo que se ve: camina suave hacia la última lectura
  function gps(q) {
    if (q.edad > 30000 && E.yo) return; const p = [q.lon, q.lat], antes = E.yo; if (!E.v && q.prec > 200 && antes && antes.prec < 100) return;
    E.yo = { p, h: q.rumbo >= 0 && q.vel > .8 ? q.rumbo : antes ? antes.h : 0, vel: Math.max(0, q.vel), prec: q.prec }; if (E.v) anda(q); else { cam.a = { p, h: E.yo.h }; if (!antes && E.sigue) { cam.p = p; cam.h = E.yo.h; if (!E.rutas.length) mapa.jumpTo({ center: p, zoom: 15.5 }); } }
    velocidad(); mueve();
  }
  let anim = 0; function mueve() { if (anim) return; let t0 = performance.now(); const paso = (t) => { anim = 0; if (!cam.a) return; if (!cam.p) { cam.p = cam.a.p; cam.h = cam.a.h; } const dt = Math.min(.25, (t - t0) / 1000); t0 = t; const k = 1 - Math.exp(-dt * 2.6), g = G.giro(cam.h, cam.a.h), D = G.dist(cam.p, cam.a.p); if (D > 400) cam.p = cam.a.p; cam.p = [cam.p[0] + (cam.a.p[0] - cam.p[0]) * k, cam.p[1] + (cam.a.p[1] - cam.p[1]) * k]; cam.h = (cam.h + g * k + 360) % 360; dibuja(); if (!document.hidden && (D > .3 || Math.abs(g) > .5)) anim = requestAnimationFrame(paso); }; anim = requestAnimationFrame(paso); }
  function dibuja() {
    if (!pintado || !cam.p) return; const z = mapa.getZoom(), mpp = 156543 * Math.cos(cam.p[1] * Math.PI / 180) / Math.pow(2, z + 1); fuente("yo", G.vehiculo(E.modo, cam.p, cam.h, Math.max(1, mpp * (E.modo === "carro" ? 11 : 15)), pref.color));
    if (E.sigue && E.v) { const v = E.yo ? E.yo.vel : 0; mapa.jumpTo({ center: G.mueve(cam.p, 0, E.tres ? 45 : 0, cam.h), bearing: E.tres ? cam.h : 0, pitch: E.tres ? 58 : 0, zoom: E.modo === "pie" ? 17.8 : v > 22 ? 15.6 : v > 12 ? 16.4 : 17.2 }); } else if (E.sigue && !E.rutas.length) mapa.setCenter(cam.p);
  }
  mapa.on("zoom", () => { if (!E.v || !E.sigue) dibuja(); });
  const boton = () => $("#aqui").setAttribute("aria-pressed", E.sigue);
  function velocidad() { const k = Math.round((E.yo ? E.yo.vel : 0) * 3.6), s = E.sig ? E.sig.s : 0, m = E.v ? G.limite(E.lims, s) : 0, v = $("#vel"); v.hidden = E.modo === "pie" || !(E.v || k > 4); $("#kmh").textContent = k; $("#lim").hidden = !m; $("#lim").textContent = m; const pasa = m && k > m + 5; v.classList.toggle("pasa", !!pasa); if (pasa && !E.pasa && Date.now() - (E.tpasa || 0) > 60000) { E.tpasa = Date.now(); di(`Vas a ${k}. Aquí el límite es ${m}.`); } E.pasa = pasa; }

  // ---------------------------------------------------------------- pedir datos
  async function trae(url, x) { const r = await nat("http", Object.assign({ url, espera: 20 }, x)); if (r.status !== 200) throw new Error("El servicio de mapas no responde."); return JSON.parse(r.text); }
  const post = (b) => ({ method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: "data=" + encodeURIComponent(b) });
  async function ubica() { if (E.yo) return E.yo.p; const u = await nat("ubicacion"); gps(u); return [u.lon, u.lat]; }
  async function busca(q) { const p = E.yo ? E.yo.p : await ubica().catch(() => null); let l = []; try { l = G.leerBusca(await trae(G.urlBusca(q, p)), p); } catch (e) { /* el otro buscador */ } if (!l.length || !l.some((x) => Jv.parecido(q.split(",")[0], x.n + " " + x.dir) >= .7)) { const m = G.leerBusca(await trae(G.urlBusca2(q, p)), p); l = m.concat(l); } if (p && l.some((x) => x.d < 80000)) l = l.filter((x) => x.d < 400000);      /* hay uno cerca: sobran los de otro país */
    const v = {}; return l.filter((x) => { const c = x.n + x.p.map((n) => n.toFixed(3)); return v[c] ? false : (v[c] = 1); }).slice(0, 10); }
  async function traza(a) { const de = await ubica(); let r = []; try { r = G.leerRuta(await trae(G.urlRuta(de, a, E.modo, { peajes: pref.peajes }))); } catch (e) { /* la de respaldo */ } if (!r.length) r = G.leerRuta2(await trae(G.urlRuta2(de, a, E.modo))); if (!r.length) throw new Error("No encontré un camino hasta allá."); return r; }

  // ---------------------------------------------------------------- hoja de abajo
  function hoja(h) { const x = $("#hoja"); x.hidden = !h; if (h) x.replaceChildren(...h.filter((n) => n !== null && n !== undefined)); x.scrollTop = 0; }
  const quitaMarcas = () => { E.marcas.forEach((m) => m.remove()); E.marcas = []; }, marca = (p, c, t, f) => { const n = el("div", c, t); if (f) n.addEventListener("click", f); E.marcas.push(new ml.Marker({ element: c === "punto" ? el("div", "", n) : n, anchor: c === "punto" ? "bottom" : "center" }).setLngLat(p).addTo(mapa)); };
  function encuadra(ps, abajo) { const b = new ml.LngLatBounds(ps[0], ps[0]); ps.forEach((p) => b.extend(p)); mapa.fitBounds(b, { padding: { top: 130, left: 50, right: 70, bottom: abajo || 320 }, pitch: 0, bearing: 0, maxZoom: 16, duration: 700 }); }
  const dis = (m) => m < 950 ? `${Math.max(10, Math.round(m / 10) * 10)} m` : `${(m / 1000).toFixed(m < 10000 ? 1 : 0).replace(".", ",")} km`;
  function lista(tit, l) { E.sigue = false; boton(); quitaMarcas(); l.forEach((x, i) => marca(x.p, "lug", String(i + 1), () => destino(x))); hoja([el("h2", "", tit), ...l.map((x, i) => { const b = el("button", "it", el("span", "", `${i + 1}. ${x.n}`, x.dir ? el("small", "", x.dir) : null), el("span", "sua", x.d ? dis(x.d) : "")); b.addEventListener("click", () => destino(x)); return b; })]); if (pintado) encuadra(l.map((x) => x.p).concat(E.yo ? [E.yo.p] : [])); }
  async function destino(x) {
    E.dest = x; quitaMarcas(); marca(x.p, "punto"); hoja([el("h2", "", x.n), el("p", "sua", "Buscando el mejor camino…")]); E.sigue = false; boton(); try { E.rutas = await traza(x.p); } catch (e) { E.rutas = []; hoja([el("h2", "", x.n), el("p", "mal", e.message), btn("Reintentar", () => destino(x), "p")]); return e.message; } E.n = 0; escoge(); return `${x.n} está a ${dis(E.rutas[0].m)}: ${G.minutos(E.rutas[0].seg)}${E.rutas[0].por ? " por " + E.rutas[0].por : ""}.`;
  }
  function escoge() {
    const x = E.dest, MO = [["carro", "Carro"], ["moto", "Moto"], ["bici", "Bici"], ["pie", "A pie"]], r = E.rutas[E.n]; fuente("ruta", linea(r.geo)); fuente("hecho", vacio); fuente("otras", { type: "FeatureCollection", features: E.rutas.filter((_, i) => i !== E.n).map((q) => linea(q.geo)) }); if (pintado) encuadra(r.geo.filter((_, i) => i % 9 === 0).concat([x.p]), 360);
    const pe = el("button", "b" + (pref.peajes ? " on" : ""), "Sin peajes"); pe.setAttribute("aria-pressed", !!pref.peajes); pe.addEventListener("click", () => { pref.peajes = !pref.peajes; A.guardar(); destino(x); });
    hoja([el("h2", "", x.n), x.dir ? el("p", "sua", x.dir) : null, el("div", "fila", ...MO.map(([k, n]) => btn(n, () => { E.modo = pref.modo = k; A.guardar(); dibuja(); destino(x); }, k === E.modo ? "on" : "")), E.modo === "carro" || E.modo === "moto" ? pe : null),
      ...E.rutas.map((q, i) => { const b = el("button", "it" + (i === E.n ? " on" : ""), el("span", "", G.minutos(q.seg) + (q.por ? " por " + q.por : ""), el("small", "", dis(q.m) + (q.peaje ? ", con peaje" : ""))), el("span", "", i === E.n ? "Elegida" : "")); b.addEventListener("click", () => { E.n = i; escoge(); }); return b; }),
      el("div", "fila", btn("Empezar", empieza, "p"), btn("En Google Maps", () => nat("abrirUrl", { url: `https://www.google.com/maps/dir/?api=1&destination=${x.p[1]},${x.p[0]}` }))), el("p", "sua", "Tiempo sin contar el tráfico. Datos de OpenStreetMap: obedece siempre las señales de la vía.")]);
  }

  // ---------------------------------------------------------------- el viaje
  const di = (t) => { if (!E.mudo && t) A.habla(t); };
  async function empieza() {
    const r = E.rutas[E.n]; quitaMarcas(); marca(E.dest.p, "punto"); fuente("otras", vacio); E.v = G.viaje(r, E.modo); E.sig = null; E.sigue = true; E.cams = []; E.lims = []; document.body.classList.add("yendo"); boton(); hoja([el("p", "sua", "Ubicándote…")]);
    try { await nat("seguir", { on: true, viaje: true }); } catch (e) { termina(); hoja([el("p", "mal", e.message)]); return; } extras(r); if (E.yo) anda({ lon: E.yo.p[0], lat: E.yo.p[1], vel: E.yo.vel, rumbo: E.yo.h, prec: E.yo.prec });
  }
  async function extras(r) {                             // límites y cámaras: si no llegan, el viaje sigue igual
    if (E.modo === "carro" || E.modo === "moto") { trae("https://valhalla1.openstreetmap.de/trace_attributes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(G.pideLimites(r)) }).then((j) => { if (E.v && E.v.r === r) E.lims = G.limites(j); }, () => {}); trae("https://overpass-api.de/api/interpreter", post(G.pideVia(r))).then((j) => { if (E.v && E.v.r === r) E.cams = G.camaras(r, j); }, () => {}); }
  }
  const FL = { recto: "M24 42V8M12 20L24 8l12 12", der: "M14 42V24a6 6 0 0 1 6-6h18M28 8l10 10-10 10", izq: "M34 42V24a6 6 0 0 0-6-6H10M20 8L10 18l10 10", der1: "M16 42V28L34 12M20 11h15v15", izq1: "M32 42V28L14 12M28 11H13v15", der2: "M14 42V12l18 18M34 16v16H18", izq2: "M34 42V12L16 30M14 16v16h16", vuelta: "M34 42V20a10 10 0 0 0-20 0v14M6 26l8 9 8-9", glorieta: "M24 44V34M24 34a9 9 0 1 1 9-9M33 25l8-8M31 15h11v11", fin: "M14 44V6h22l-6 9 6 9H14" };
  function anda(q) {
    const f = E.v.paso(q); E.sig = f; cam.a = { p: f.p, h: f.h }; if (!cam.p) { cam.p = f.p; cam.h = f.h; } const r = E.v.r; f.di.forEach((t, i) => i ? setTimeout(() => di(t), 3500) : di(t));
    const c = E.cams.find((x) => !x.ya && x.s > f.s && x.s - f.s < Math.max(250, q.vel * 18)); if (c) { c.ya = 1; if (!f.di.length) di(`Cámara de velocidad en ${G.metros(c.s - f.s)}${c.max ? `, máximo ${c.max}` : ""}.`); }
    if (pintado && Math.abs(f.s - (E.pin || -99)) > 8) { E.pin = f.s; const k = G.en(r, f.s); fuente("hecho", linea(r.geo.slice(0, k.i + 1).concat([k.p]))); fuente("ruta", linea([k.p].concat(r.geo.slice(k.i + 1)))); }
    $("#sigue").hidden = !f.sig; if (f.sig) { $("#a").textContent = f.sig.flecha === "fin" && f.a < 40 ? "Llegaste" : dis(f.a); $("#calle").textContent = f.sig.flecha === "fin" ? E.dest.n : f.sig.texto; const s = $("#flecha"); if (s.dataset.f !== f.sig.flecha) { s.dataset.f = f.sig.flecha; const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", FL[f.sig.flecha] || FL.recto); s.replaceChildren(p); } }
    const h = new Date(Date.now() + f.seg * 1000), lleg = Jv.hora12(Jv.dos(h.getHours()) + ":" + Jv.dos(h.getMinutes())); hoja([el("div", "viaje", el("div", "", el("strong", "", G.minutos(f.seg)), el("p", "sua", `${dis(f.falta)}, llegas a las ${lleg}`)), btn("Terminar", () => termina(true)))]);
    if (f.llego) { setTimeout(() => termina(), 6000); E.v.llego = true; } else if (f.fuera && Date.now() - (E.re || 0) > 9000) { E.re = Date.now(); di("Busco otro camino."); const v = E.v; traza(E.dest.p).then((l) => { if (E.v !== v) return; E.rutas = l; E.n = 0; E.v = G.viaje(l[0], E.modo); E.v.hechos.ini = 1; E.pin = -99; fuente("ruta", linea(l[0].geo)); fuente("hecho", vacio); E.cams = []; E.lims = []; extras(l[0]); }, () => {}); }
  }
  function termina(quiso) { if (!E.v) return; E.v = null; E.sig = null; E.rutas = []; document.body.classList.remove("yendo"); $("#sigue").hidden = true; hoja(null); quitaMarcas(); ["ruta", "hecho", "otras"].forEach((s) => fuente(s, vacio)); E.sigue = true; boton(); nat("seguir", { on: true }).catch(() => {}); if (pintado && E.yo) mapa.easeTo({ center: E.yo.p, pitch: 0, bearing: 0, zoom: 15.5 }); velocidad(); if (quiso) A.callar(); }

  // ---------------------------------------------------------------- lo que pide Jarvis
  async function cerca(k, ya) { hoja([el("p", "sua", `Buscando ${G.LUGARES[k][1]}…`)]); const p = await ubica(); let l = []; for (const m of [2000, 8000, 25000]) { l = G.leerLugares(await trae("https://overpass-api.de/api/interpreter", post(G.pideLugares(k, p, m))), p, k); if (l.length > 2) break; } if (!l.length) { hoja(null); return `No encontré ${G.LUGARES[k][1]} cerca en el mapa.`; } if (ya) { const t = await destino(l[0]); return t; } lista(may(G.LUGARES[k][1]) + " cerca", l); return `Encontré ${l.length}. La más cercana: ${l[0].n}, a ${dis(l[0].d)}.`.replace("La más cercana", "Más cerca"); }
  const may = (s) => s[0].toUpperCase() + s.slice(1);
  async function pide(r) {
    if (r.modo) { E.modo = r.modo; dibuja(); } nat("seguir", { on: true }).catch((e) => { if (!E.yo) hoja([el("p", "mal", e.message)]); });
    if (r.cerca) return cerca(r.cerca, r.ya);
    if (r.a) { if (E.v) termina(); $("#q").value = r.a; hoja([el("p", "sua", `Buscando ${r.a}…`)]); const fav = (pref.fav || {})[Jv.norm(r.a)]; if (fav) return destino({ n: may(r.a), dir: "", p: fav }); const l = await busca(r.a); if (!l.length) { hoja(null); return `No encuentro «${r.a}» en el mapa. Prueba con la dirección o el barrio.`; } const q = Jv.norm(r.a), ig = l.filter((x) => Jv.norm(x.n) === q), ba = ig.length ? ig : l.filter((x) => Jv.norm(x.n).includes(q)); if (l.length === 1 || (ba.length && ba.every((x) => G.dist(x.p, ba[0].p) < 700))) return destino(ba[0] || l[0]);      /* uno solo, o varios puntos del mismo sitio */ lista("¿Cuál de estos?", l); return `Encontré ${l.length} lugares. Toca el que buscas.`; }
    return "";
  }
  $("#busca").addEventListener("submit", (e) => { e.preventDefault(); const q = $("#q").value.trim(); $("#q").blur(); if (q) { const k = G.lugar(q); (k ? cerca(k) : pide({ a: q })).then((t) => { if (/^No /.test(t)) hoja([el("p", "", t)]); }, (x) => hoja([el("p", "mal", x.message)])); } });
  Object.keys(G.LUGARES).slice(0, 9).forEach((k) => { const b = el("button", "", may(G.LUGARES[k][1])); b.addEventListener("click", () => cerca(k).then((t) => { if (/^No /.test(t)) hoja([el("p", "", t)]); }, (x) => hoja([el("p", "mal", x.message)]))); $("#cats").append(b); });
  $("#volver").addEventListener("click", () => { if (!atras()) Jv.mapaCierra(); }); $("#aqui").addEventListener("click", () => { E.sigue = true; boton(); if (E.yo) { if (E.v) dibuja(); else mapa.easeTo({ center: E.yo.p, zoom: 16 }); } });
  $("#tres").addEventListener("click", () => { E.tres = pref.tres = !E.tres; A.guardar(); $("#tres").textContent = E.tres ? "2D" : "3D"; if (E.v) dibuja(); else mapa.easeTo({ pitch: E.tres ? 58 : 0, bearing: 0 }); }); $("#tres").textContent = E.tres ? "2D" : "3D";
  $("#voz").addEventListener("click", () => { E.mudo = !E.mudo; $("#voz").classList.toggle("mudo", E.mudo); $("#voz").setAttribute("aria-label", E.mudo ? "Activar la voz" : "Silenciar la voz"); if (E.mudo) A.callar(); });
  function atras() { if (E.v) { Jv.app.pregunta("¿Terminar el viaje?", "Terminar", () => termina(true)); return true; } if (!$("#hoja").hidden) { hoja(null); quitaMarcas(); E.rutas = []; ["ruta", "otras"].forEach((s) => fuente(s, vacio)); return true; } return false; }
  boton();
  Jv.mapaListo({ pide, gps, atras, termina, falta: () => E.sig ? `Faltan ${G.metros(E.sig.falta)}, unos ${G.minutos(E.sig.seg)}.` : "No hay un viaje en marcha.", _E: E, _mapa: mapa });
})();
