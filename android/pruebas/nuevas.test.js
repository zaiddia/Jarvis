/* node --test android/pruebas/   (lo nuevo de la 2.0, sin teléfono) */
"use strict";
const test = require("node:test"), A = require("node:assert/strict"), path = require("node:path");
const js = path.join(__dirname, "../app/src/main/assets/js/");
["texto", "plan", "aula", "ia", "explica", "ordenes", "gps", "docs", "ordenes2", "sincro", "responder"].forEach((f) => require(js + f + ".js"));
const Jv = globalThis.Jv, g = Jv.gps, L = new Date(2026, 10, 9, 8, 0);       // lunes 9 de noviembre, 8 a. m.
const NOTIS = [{ id: "1", app: "WhatsApp", de: "Rosa Gil", texto: "¿A qué hora es la reunión?", t: 3, chat: true, resp: true }, { id: "2", app: "WhatsApp", de: "Rosa Gil", texto: "Hola profe", t: 2, chat: true, resp: true }, { id: "3", app: "Banco", de: "Tu banco", texto: "Compra por 20.000", t: 1, chat: false, resp: false }];
function ctx(x) {
  const hechos = [], d = { ajustes: { ini: "07:00", fin: "18:00", ciudad: "", correo: "profe@gmail.com" }, notas: [], apuntes: [], gastos: [], hist: [], cursos: {}, cursoActivo: "", horario: [], casa: [{ nombre: "Luz de la sala", ip: "192.168.1.5", bocas: 1, luz: true }, { nombre: "Ventilador", ip: "192.168.1.6", bocas: 2 }], rutinas: [{ id: "r", nombre: "Buenos días", ordenes: ["clima"] }] };
  const R = Object.assign({ notis: NOTIS, apps: [{ nombre: "Spotify", paquete: "com.spotify.music" }, { nombre: "WhatsApp", paquete: "w" }], sonando: { hay: true, sonando: true, titulo: "La gota fría", artista: "Carlos Vives" }, brillo: (q) => q.auto ? { auto: true } : { a: q.a || 70 }, alarmaPropia: { aviso: "" }, http: { status: 200, text: '{"videoRenderer":{"videoId":"abcdefghijk"' },
    eventos: [{ id: 7, titulo: "Reunión de área", a: new Date(2026, 10, 12, 15).getTime(), b: new Date(2026, 10, 12, 16).getTime(), todo: false }], correo: [{ id: "12", de: "Rectoría <r@x.co>", asunto: "Acta" }, { id: "9", de: "b@c.co", asunto: "Hola" }], contactos: [{ nombre: "Rosa Gil", numero: "3001234567" }], volumen: { a: 50 }, bateria: { nivel: 80 } }, x);
  return { d, ahora: L, hechos, guardar: async () => {}, pcListo: false, nat: async (a, q) => { hechos.push([a, q]); return typeof R[a] === "function" ? R[a](q) : R[a] === undefined ? {} : R[a]; } };
}
const todas = async (fs, ve) => { for (const f of fs) { const c = ctx(), r = await Jv.orden(f, c); try { ve(r, c, f); } catch (e) { e.message = `«${f}» → ${JSON.stringify(r)} ${JSON.stringify(c.hechos.slice(-2))}: ${e.message}`; throw e; } } };

test("leer mensajes, dicho de muchas formas", async () => {
  await todas(["¿qué mensajes tengo?", "léeme los mensajes", "Jarvis, lee los whatsapp", "¿tengo mensajes nuevos?", "¿quién me escribió?", "lee mis mensajes de Rosa", "¿qué me escribió Rosa?", "muéstrame los mensajes sin leer"], (r) => { A.match(r.texto, /Rosa Gil, por WhatsApp: Hola profe\. ¿A qué hora/); A.doesNotMatch(r.texto, /banco/i); A.ok(r.ajeno); });
  await todas(["lee las notificaciones", "¿qué notificaciones tengo?", "¿qué me llegó?"], (r) => A.match(r.texto, /Tu banco/));
  await todas(["mensajes de Pedro"], (r) => A.equal(r, null)); await todas(["lee los mensajes de Pedro"], (r) => A.match(r, /No tengo mensajes recientes de Pedro/));
});
test("responder siempre se confirma", async () => {
  await todas(["respóndele a Rosa que la reunión es a las 3", "contéstale a Rosa que la reunión es a las 3", "responde que la reunión es a las 3", "respóndele que la reunión es a las 3"], (r, c) => { A.match(r.confirma, /Rosa Gil por WhatsApp: «La reunión es a las 3»/); A.ok(!c.hechos.some((h) => h[0] === "responderNoti")); });
  const c = ctx(), r = await Jv.orden("respóndele a Rosa que ya voy", c); await r.si(); A.deepEqual(c.hechos.pop(), ["responderNoti", { id: "1", texto: "Ya voy" }]);
  await todas(["¿qué le respondo a Rosa?", "proponme una respuesta para Rosa", "¿cómo le contesto a Rosa?"], (r) => { A.equal(r.hacer, "proponer"); A.equal(r.n.id, "1"); });
});
test("pantalla y conversación en vivo", async () => {
  await todas(["¿qué hay en mi pantalla?", "mira la pantalla", "lee la pantalla", "explícame lo que estoy viendo", "resume la pantalla", "traduce la pantalla", "¿qué dice la pantalla?"], (r) => A.equal(r.hacer, "mirar"));
  await todas(["toma una captura de pantalla", "hazme un pantallazo"], (r) => A.equal(r.hacer, "captura"));
  await todas(["hablemos", "hablemos en vivo", "conversemos", "modo en vivo", "activa la conversación en vivo", "modo conversación"], (r) => A.equal(r.hacer, "vivo"));
  await todas(["termina la conversación", "sal del modo en vivo"].slice(0, 1), (r) => A.equal(r.hacer, "finVivo"));
  await todas(["descansa", "deja de escucharme", "duérmete"], (r, c) => A.deepEqual(c.hechos[0], ["reposo", { on: true }]));
  await todas(["activa la burbuja", "quita la burbuja"], (r, c, f) => A.deepEqual(c.hechos[0], ["despierto", { burbuja: f[0] === "a" }]));
});
test("música", async () => {
  await todas(["¿qué canción es esta?", "¿qué está sonando?", "¿quién canta esto?"], (r) => A.match(r, /La gota fría», de Carlos Vives/));
  await todas(["pon música de Carlos Vives", "ponme canciones de Carlos Vives", "reproduce Carlos Vives", "quiero escuchar música de Carlos Vives", "pon Carlos Vives en Spotify"], (r, c) => { A.equal(r, "Pongo Carlos Vives en Spotify."); A.deepEqual(c.hechos.pop(), ["ponerMusica", { q: "Carlos Vives", paquete: "com.spotify.music" }]); });
  await todas(["pon La gota fría en YouTube"], (r, c) => A.equal(c.hechos.pop()[1].url, "https://www.youtube.com/watch?v=abcdefghijk"));
  await todas(["pon música"], (r, c) => A.deepEqual(c.hechos.pop(), ["musica", { tecla: "sigue" }]));
  await todas(["pausa la música", "siguiente canción"], (r, c) => A.equal(c.hechos.pop()[0], "musica"));
});
test("brillo, bloqueo y sonido", async () => {
  await todas(["sube el brillo", "baja el brillo de la pantalla", "pon el brillo al 40", "brillo al máximo", "brillo al 30 por ciento", "pon el brillo en automático"], (r, c, f) => A.deepEqual(c.hechos[0][1], { s: { mas: 20 }, b: { mas: -20 }, p: f.includes("auto") ? { auto: true } : { a: 40 } }[f[0]] && !f.startsWith("brillo") ? { s: { mas: 20 }, b: { mas: -20 }, p: f.includes("auto") ? { auto: true } : { a: 40 } }[f[0]] : { a: f.includes("30") ? 30 : 100 }));
  await todas(["bloquea el celular", "apaga la pantalla", "bloquea la pantalla"], (r, c) => A.equal(c.hechos[0][0], "bloquear")); await todas(["apaga el celular"], (r, c) => { A.match(r, /No puedo apagar/); A.equal(c.hechos.length, 0); });
  await todas(["pon el celular en silencio", "pon el celular en vibración", "activa no molestar", "quita el modo no molestar"], (r, c) => A.equal(c.hechos[0][0], "sonido"));
  await todas(["prende el bluetooth", "apaga el wifi", "activa los datos móviles", "prende el wi-fi"], (r, c) => A.equal(c.hechos[0][0], "panelAjuste"));
});
test("alarmas que se repiten", async () => {
  const q = async (f) => { const c = ctx(), r = await Jv.orden(f, c); A.ok(c.d.alarmas, f + " → " + r); const a = c.d.alarmas[0]; return `${a.dias} ${a.h} ${a.texto}`; };
  A.equal(await q("pon una alarma de lunes a viernes a las 5 de la mañana"), "0111110 05:00 Alarma"); A.equal(await q("pon una alarma todos los días a las 6 y media de la mañana"), "1111111 06:30 Alarma");
  A.equal(await q("despiértame de lunes a viernes a las 5:15 a. m."), "0111110 05:15 Alarma"); A.equal(await q("pon una alarma los martes y jueves a las 2 de la tarde para recoger a la niña"), "0010100 14:00 Recoger a la niña");
  let c = ctx(); A.match(await Jv.orden("despiértame a las 5 de la mañana", c), /Alarma puesta/); A.equal(c.hechos[0][0], "alarma"); A.equal(Jv.diasTxt("0010100"), "los martes y jueves");
  c = ctx(); await Jv.orden("pon una alarma todos los días a las 6 de la mañana", c); await Jv.orden("pon una alarma los sábados a las 8 de la mañana", c); A.match(await Jv.orden("mis alarmas", c), /6 a\. m\. todos los días; 8 a\. m\. los sábados/);
  A.match(await Jv.orden("quita la alarma de las 6", c), /Quité la alarma de las 6/); A.equal(c.d.alarmas.length, 1);
});
test("calendario y correo", async () => {
  let c = ctx(); A.match(await Jv.orden("agéndame reunión de padres el jueves a las 3", c), /Agendado: Reunión de padres, el jueves a las 3 p\. m\./); A.equal(c.hechos[0][1].a, new Date(2026, 10, 12, 15).getTime());
  await todas(["programa una cita con el odontólogo mañana a las 10 de la mañana", "agenda cita con el odontólogo mañana a las 10 de la mañana", "pon en mi calendario cita con el odontólogo mañana a las 10 de la mañana"], (r, k) => { A.equal(k.hechos[0][1].titulo, "Cita con el odontólogo"); });
  await todas(["cancela la reunión de área", "borra la reunión de área"], (r, k) => { A.match(r.confirma, /¿Borro «Reunión de área», el jueves a las 3/); A.ok(!k.hechos.some((h) => h[0] === "evento")); });
  c = ctx(); let r = await Jv.orden("mueve la reunión de área para el viernes a las 4", c); await r.si(); A.equal(c.hechos.pop()[1].a, new Date(2026, 10, 13, 16).getTime());
  await todas(["¿qué tengo hoy?", "¿qué tengo mañana?"], (x) => A.match(x, /hoy|mañana/i));
  await todas(["revisa mi correo", "¿tengo correos nuevos?", "léeme los correos sin leer", "abre mi correo"], (x, k) => { A.equal(x.hacer, "correos"); A.match(x.texto, /1\. Rectoría: Acta/); });
  await todas(["lee el correo 1", "abre el segundo correo", "lee el primero"], (x) => A.equal(x.hacer, "correo")); await todas(["busca el correo de rectoría"], (x, k) => A.equal(k.hechos[0][1].busca, "rectoría"));
  await todas(["envíale un correo a Rosa que diga que mañana no hay clase", "manda un correo a rosa@x.co diciendo que mañana no hay clase"], (x) => { A.equal(x.hacer, "redactar"); A.match(x.idea, /^(?:que )?mañana no hay clase/); });
});
test("noticias, clima, documentos, mapa, casa y rutinas", async () => {
  await todas(["noticias", "dame las noticias de hoy", "¿qué noticias hay?", "titulares"], (r) => { A.equal(r.hacer, "noticias"); A.equal(r.tema, ""); }); await todas(["noticias de educación", "dame noticias sobre educación"], (r) => A.equal(r.tema, "educación"));
  await todas(["pronóstico", "¿cómo va a estar la semana?", "clima", "¿cómo está el clima?"], (r) => A.equal(r.hacer, "clima")); await todas(["pronóstico en Cali"], (r) => A.equal(r.lugar, "Cali"));
  await todas(["hazme un PDF sobre el ciclo del agua", "créame una presentación sobre el ciclo del agua", "hazme unas diapositivas de el ciclo del agua", "genera un documento de Word sobre el ciclo del agua"], (r, c, f) => { A.equal(r.hacer, "documento"); A.equal(r.tema, "el ciclo del agua"); A.equal(r.tipo, /PDF/.test(f) ? "pdf" : /Word/.test(f) ? "word" : "presentacion"); });
  await todas(["llévame a Chipichape", "¿cómo llego a Chipichape?", "navega a Chipichape", "quiero ir a Chipichape"], (r) => { A.equal(r.hacer, "mapa"); A.equal(r.a, "Chipichape"); }); await todas(["llévame al parque en bici"], (r) => A.equal(r.modo, "bici")); await todas(["llévame a Chipichape por Waze"], (r, c) => A.match(c.hechos[0][1].url, /waze/));
  await todas(["abre el mapa", "modo GPS", "¿dónde estoy?"], (r) => A.deepEqual(r, { hacer: "mapa" }));
  await todas(["gasolineras cerca", "¿dónde hay una farmacia cerca?", "busca restaurantes cercanos", "la droguería más cercana", "busca una bomba por aquí"], (r, c, f) => A.ok(r.cerca === { g: "gasolinera", "¿": "farmacia", l: "farmacia" }[f[0]] || (f[0] === "b" && /restaurante|gasolinera/.test(r.cerca))));
  await todas(["prende la luz de la sala", "enciende la luz de la sala"], (r, c) => { A.match(r, /Luz de la sala: encendido/); A.deepEqual(c.hechos[0][1].msg, { attr: [1], data: { 1: 1 } }); }); await todas(["apaga el ventilador"], (r, c) => A.deepEqual(c.hechos[0][1].msg.data, { 1: 0 }));
  await todas(["pon la luz de la sala al 30 por ciento"], (r, c) => A.equal(c.hechos[0][1].msg.data[4], 300)); await todas(["prende la linterna"], (r, c) => A.equal(c.hechos[0][0], "linterna"));
  await todas(["buenos días", "haz la rutina buenos días"], (r) => A.equal(r.hacer, "rutina")); await todas(["sube el volumen", "pon el volumen al 30"], (r, c) => A.equal(c.hechos[0][0], "volumen"));
});

// ------------------------------------------------------------------ el viaje
const cod = (pts) => { let s = "", a = 0, b = 0; const e = (v) => { v = v < 0 ? ~(v << 1) : v << 1; while (v >= 32) { s += String.fromCharCode((32 | (v & 31)) + 63); v >>= 5; } s += String.fromCharCode(v + 63); }; pts.forEach(([x, y]) => { const u = Math.round(y * 1e6), w = Math.round(x * 1e6); e(u - a); e(w - b); a = u; b = w; }); return s; };
const C = [-76.53, 3.45], P1 = g.mueve(C, 0, 2000, 0), P2 = g.mueve(P1, 1000, 0, 0), PTS = [C, g.mueve(C, 0, 1000, 0), P1, g.mueve(P1, 500, 0, 0), P2];
const RESP = { trip: { summary: { time: 300 }, legs: [{ shape: cod(PTS), maneuvers: [{ type: 1, instruction: "Conduce hacia el norte por la Calle 5.", begin_shape_index: 0, length: 2, street_names: ["Calle 5"] }, { type: 10, instruction: "Gira a la derecha hacia la Carrera 100.", verbal_transition_alert_instruction: "Gira a la derecha hacia la Carrera 100.", verbal_pre_transition_instruction: "Gira a la derecha hacia la Carrera 100.", begin_shape_index: 2, length: 1, street_names: ["Carrera 100"] }, { type: 4, instruction: "Has llegado.", begin_shape_index: 4, length: 0 }] }] } };
test("la ruta y la guía por voz", () => {
  const r = g.leerRuta(RESP)[0]; A.ok(Math.abs(r.m - 3000) < 15, String(r.m)); A.equal(r.por, "Calle 5"); A.equal(r.man[1].flecha, "der"); A.ok(Math.abs(r.man[1].s - 2000) < 10);
  const v = g.viaje(r, "carro"), dicho = []; let f;
  for (let s = 0; s <= 3000; s += 13) { const q = g.en(r, s), p = g.mueve(q.p, 6, 0, q.h); f = v.paso({ lon: p[0], lat: p[1], vel: 13, rumbo: q.h, prec: 8 }); f.di.forEach((t) => dicho.push([s, t])); A.ok(!f.fuera); A.ok(Math.abs(f.s - s) < 12, `${f.s} ${s}`); }
  A.ok(f.llego); A.match(dicho[0][1], /^Conduce hacia el norte.* En 2 kilómetros, gira a la derecha/); A.equal(dicho.filter((x) => /gira a la derecha/i.test(x[1])).length, 4); A.match(dicho[dicho.length - 1][1], /Llegaste/);
  const ya = dicho.find((x) => /^Gira a la derecha/.test(x[1])); A.ok(ya && 2000 - ya[0] > 25 && 2000 - ya[0] < 80, JSON.stringify(dicho));
  const w = g.viaje(r, "carro"); w.paso({ lon: C[0], lat: C[1], vel: 10, prec: 8 }); const lejos = g.mueve(C, 300, 300, 0); let z; for (let i = 0; i < 3; i++) z = w.paso({ lon: lejos[0], lat: lejos[1], vel: 10, prec: 8, rumbo: 90 }); A.ok(z.fuera);
});
test("ruta de respaldo, búsqueda, cámaras y lugares", () => {
  const o = g.leerRuta2({ code: "Ok", routes: [{ geometry: cod(PTS), duration: 300, distance: 3000, legs: [{ steps: [{ distance: 2000, duration: 200, name: "Calle 5", maneuver: { type: "depart" } }, { distance: 1000, duration: 100, name: "Carrera 100", maneuver: { type: "turn", modifier: "right" } }, { distance: 0, duration: 0, name: "", maneuver: { type: "arrive" } }] }] }] })[0];
  A.equal(o.man[1].texto, "Gira a la derecha por Carrera 100."); A.ok(Math.abs(o.man[1].s - 2000) < 10, String(o.man[1].s));
  const c1 = g.en(o, 1500).p, k = g.camaras(o, { elements: [{ lon: c1[0], lat: c1[1], tags: { maxspeed: "60" } }, { lon: -76, lat: 3, tags: {} }] }); A.equal(k.length, 1); A.equal(k[0].max, 60); A.equal(k[0].k, "cam"); const mb = g.leerRuta2({ code: "Ok", routes: [{ geometry: cod(PTS), duration: 300, distance: 3000, legs: [{ annotation: { maxspeed: [{ speed: 50, unit: "km/h" }, { speed: 50, unit: "km/h" }, { unknown: true }, { speed: 80, unit: "km/h" }], congestion: ["low", "heavy", "heavy", "severe"] }, steps: [{ distance: 2000, duration: 200, name: "Calle 5", maneuver: { type: "depart", instruction: "Conduce hacia el norte en Calle 5." } }, { distance: 1000, duration: 100, name: "", intersections: [{ lanes: [{ valid: false, indications: ["straight"] }, { valid: true, indications: ["right"] }] }], maneuver: { type: "turn", modifier: "right", instruction: "Gira a la derecha." } }, { distance: 0, duration: 0, name: "", maneuver: { type: "arrive" } }] }] }] })[0]; A.deepEqual(mb.lims.map((x) => x.max), [50, 0, 80]); A.deepEqual(mb.traf.map((x) => x.k), [0, 2, 3]); A.equal(mb.man[0].texto, "Conduce hacia el norte en Calle 5."); A.deepEqual(mb.man[1].carr.map((x) => x.sirve), [false, true]);
  A.equal(g.limite(g.limites({ edges: [{ length: 1, speed_limit: 50 }, { length: 2, speed_limit: 80 }] }), 1500), 80);
  const b = g.leerBusca({ features: [{ properties: { name: "Chipichape", city: "Cali", countrycode: "CO" }, geometry: { coordinates: C } }] }, C)[0]; A.deepEqual([b.n, b.dir, b.d], ["Chipichape", "Cali", 0]);
  const l = g.leerLugares({ elements: [{ lon: C[0], lat: C[1] + .01, tags: { name: "Terpel" } }, { center: { lon: C[0], lat: C[1] + .001 }, tags: { brand: "Mobil" } }] }, C, "gasolinera"); A.deepEqual(l.map((x) => x.n), ["Mobil", "Terpel"]);
  A.equal(g.metros(132), "150 metros"); A.equal(g.metros(1240), "1,2 kilómetros"); A.equal(g.minutos(3900), "1 h 5 min"); A.equal(g.avisoVia({ k: "peaje", nom: "Peaje Cencar" }, 1020), "Peaje Cencar en 1 kilómetro.");
});
test("documentos", () => {
  const d = Jv.docs.leer('claro: {"titulo":"**Agua**","secciones":[{"titulo":"Uno","puntos":["a & b","c"]},{"titulo":"vacía"}]}'); A.equal(d.titulo, "Agua"); A.equal(d.secciones.length, 1); A.equal(Jv.docs.leer("nada"), null);
  for (const k of ["pdf", "word", "presentacion"]) { const b = Jv.docs.hacer(k, d); A.equal(String.fromCharCode(b[0], b[1]), k === "pdf" ? "%P" : "PK"); A.equal(Buffer.from(Jv.docs.b64(b), "base64").length, b.length); }
});

// ------------------------------------------------------------------ 2.1: el cerebro
require(js + "cerebro.js"); const K = Jv.cerebro;
const sse = (prov, ls) => { const t = [], r = K.lector(prov, (x) => t.push(x)); ls.forEach((l) => r.linea("data: " + (typeof l === "string" ? l : JSON.stringify(l)))); return [r.fin(), t]; };
test("cada herramienta hace lo suyo", async () => {
  const u = async (n, a, x) => { const c = Object.assign(ctx(), x); return [await K.usar(n, a, c), c]; }; let r, c;
  [r, c] = await u("alarma", { accion: "poner", hora: "05:30", dias: "0111110" }); A.match(r, /de lunes a viernes a las 5:30 a\. m\./); A.equal(c.d.alarmas[0].h, "05:30");
  [r, c] = await u("alarma", { accion: "poner", hora: "6:00", texto: "Viaje", fecha: "2026-11-12" }); A.equal(c.hechos[0][1].t, new Date(2026, 10, 12, 6).getTime()); [r, c] = await u("alarma", { accion: "poner", hora: "6:00", fecha: "2026-11-10" }); A.deepEqual(c.hechos[0], ["alarma", { hora: 6, min: 0, nombre: "Jarvis" }]);
  [r, c] = await u("recordatorio", { texto: "llamar a la mamá de Íñigo", fecha: "2026-11-10", hora: "16:00" }); A.match(r, /Llamar a la mamá de Íñigo, mañana a las 4 p\. m\./); [r, c] = await u("temporizador", { segundos: 600 }); A.equal(c.hechos[0][1].segundos, 600);
  [r, c] = await u("responder_mensaje", { a: "Rosa", texto: "ya voy" }); A.match(r.confirma, /Rosa Gil por WhatsApp: «Ya voy»/); [r] = await u("leer_mensajes", {}); A.ok(r.ajeno); [r] = await u("escribir_mensaje", { a: "Rosa", texto: "buenas tardes" }); A.match(r, /Listo el mensaje para Rosa Gil/);
  [r, c] = await u("agenda", { accion: "crear", titulo: "Comité", fecha: "2026-11-12", hora: "15:00", minutos: 90 }); A.equal(c.hechos[0][1].b - c.hechos[0][1].a, 54e5); [r] = await u("agenda", { accion: "borrar", titulo: "reunión de área" }); A.match(r.confirma, /¿Borro «Reunión de área»/); [r] = await u("agenda", { accion: "ver", fecha: "2026-11-12" }); A.match(r, /3 p\. m\., Reunión de área/);
  for (const a of ["nuevos", "ver"]) { [r] = await u("correo", { accion: a }); A.equal(r.hacer, "correos", a); } [r] = await u("correo", { accion: "redactar", para: "Rosa", idea: "mañana no hay clase" }); A.equal(r.hacer, "redactar");
  for (const a of ["linterna_prender", "volumen", "brillo", "bajar_brillo", "bloquear", "vibrar", "no_molestar_si", "no_molestar_no", "bateria", "wifi", "inicio", "captura"]) { [r, c] = await u("telefono", { accion: a, valor: 40 }); A.ok(r !== "No pude hacer eso con esos datos.", a); }
  for (const a of ["pausar", "seguir", "siguiente", "anterior", "que_suena"]) { [r] = await u("musica", { accion: a }); A.equal(typeof r, "string", a); A.doesNotMatch(r, /No pude/, a); } [r, c] = await u("reproducir", { que: "Carlos Vives" }); A.match(r, /Pongo Carlos Vives/);
  [r, c] = await u("casa", { aparato: "ventilador", accion: "apagar" }); A.match(r, /apagado/); [r] = await u("casa", { aparato: "nevera", accion: "apagar" }); A.match(r, /No conozco/); [r] = await u("mapa", { accion: "cerca", lugar: "farmacia" }); A.equal(r.cerca, "farmacia"); [r] = await u("rutina", { nombre: "buenos dias" }); A.equal(r.hacer, "rutina");
  [r] = await u("recordatorio", {}); A.match(r, /Falta «texto»/); [r] = await u("volar", {}); A.match(r, /No existe/); [r] = await u("aula", { orden: "¿cómo va 7A?" }); A.ok(r.priv);
});
test("memoria: aprende, corrige, olvida y no guarda lo delicado", async () => {
  const c = ctx(); A.match(await Jv.orden("recuerda que mi esposa se llama Marta", c), /Lo recordaré: Mi esposa se llama Marta/); A.match(K.aprende(c, "Su esposa se llama Marta"), /Lo record/); A.equal(c.d.memoria.length, 1);
  A.match(await Jv.orden("¿qué sabes de mí?", c), /esposa se llama Marta/); for (const t of ["Su clave es 1234", "Su cédula es 16123456", "Tiene diagnóstico de diabetes"]) A.match(K.aprende(c, t), /no lo guardo/);
  c.d.cursos = { "7A": { est: ["Juan Camilo Pérez", "Ana Ruiz"], asis: {}, notas: {} } }; A.match(K.aprende(c, "Ana Ruiz es su mejor estudiante"), /no lo guardo/); A.equal(K.tapar(c.d, "Le puse 4 a Juan Pérez y a Ana Ruiz, no a Ana Ruizz"), "Le puse 4 a [estudiante] y a [estudiante], no a Ana Ruizz");
  A.equal(K.aplicaMemoria(c, '{"nuevos":["Le gusta el vallenato","Ana Ruiz perdió"],"corrige":[{"n":1,"dato":"Su esposa se llama Martha"}],"resumen":"Habló de música y de su familia."}'), 2); A.deepEqual(c.d.memoria.map((x) => x.t).sort(), ["Le gusta el vallenato", "Su esposa se llama Martha"]); A.equal(c.d.resumenes.length, 1); A.equal(K.aplicaMemoria(c, "nada"), 0);
  A.match(await Jv.orden("olvida que me gusta el vallenato", c), /Olvidado/); A.match(await Jv.orden("recuerda que mañana a las 4 hay reunión", c) || "nula", /nula|Anotado/); A.match(await Jv.orden("recuérdame comprar pan", c), /Anotado/);
  c.d.memoria = [...Array(90).keys()].map((i) => ({ id: i, t: "dato número " + i + " cualquiera" })).concat([{ id: "x", t: "Su perro se llama Rocky" }]); A.ok(K.relevante(c.d, "¿cómo se llama mi perro?").some((m) => m.id === "x")); A.equal(K.relevante(c.d, "x").length, 45);
});
test("lee las respuestas a pedazos, con herramientas, de cada proveedor", () => {
  let [r, t] = sse("groq", [{ choices: [{ delta: { content: "<think>mm" } }] }, { choices: [{ delta: { content: "m</think>\nHola, " } }] }, { choices: [{ delta: { content: "profe. 3 <" } }] }, { choices: [{ delta: { content: " 4" } }] }, "[DONE]"]); A.equal(r.texto, "Hola, profe. 3 < 4"); A.equal(t.join(""), r.texto);
  [r] = sse("openrouter", [{ choices: [{ delta: { tool_calls: [{ index: 0, id: "c1", function: { name: "clima", arguments: '{"ciu' } }] } }] }, { choices: [{ delta: { tool_calls: [{ index: 0, function: { arguments: 'dad":"Cali"}' } }, { index: 1, id: "c2", function: { name: "noticias", arguments: "" } }] } }] }]); A.deepEqual(r.usos, [{ id: "c1", nombre: "clima", args: { ciudad: "Cali" } }, { id: "c2", nombre: "noticias", args: {} }]);
  [r] = sse("gemini", [{ candidates: [{ content: { parts: [{ text: "pienso", thought: true }, { text: "Ya" }] } }] }, { candidates: [{ content: { parts: [{ functionCall: { name: "nota", args: { texto: "x" } }, thoughtSignature: "fir" }] } }] }]); A.equal(r.texto, "Ya"); A.equal(r.usos[0].nombre, "nota"); A.equal(r.crudo.length, 3);
  const b = JSON.parse(K.armar("gemini", "g", "s", [{ rol: "user", texto: "a" }, { rol: "assistant", texto: "", usos: r.usos, crudo: r.crudo }, { rol: "tool", res: [{ id: "", nombre: "nota", texto: "ok" }] }], { herramientas: {} }).body); A.equal(b.contents[1].parts[2].thoughtSignature, "fir"); A.equal(b.contents[2].parts[0].functionResponse.response.result, "ok"); A.ok(b.tools[0].functionDeclarations.every((f) => !f.parameters || f.parameters.type === "OBJECT")); A.ok(!b.tools[0].functionDeclarations.some((f) => f.name === "computador"));
  [r] = sse("anthropic", [{ type: "content_block_start", index: 1, content_block: { type: "tool_use", id: "t1", name: "clima" } }, { type: "content_block_delta", index: 1, delta: { type: "input_json_delta", partial_json: '{"ciudad":"Cali"}' } }, { type: "content_block_delta", index: 0, delta: { type: "text_delta", text: "Miro." } }]); A.deepEqual(r.usos[0].args, { ciudad: "Cali" });
  const o = JSON.parse(K.armar("openrouter", "openrouter/free", "s", [{ rol: "user", texto: "a" }, { rol: "assistant", texto: "", usos: [{ id: "c1", nombre: "clima", args: {} }] }, { rol: "tool", res: [{ id: "c1", nombre: "clima", texto: "ok" }] }], { herramientas: { pc: true } }).body); A.deepEqual(o.messages.map((m) => m.role), ["system", "user", "assistant", "tool"]); A.ok(o.stream && o.tools.some((x) => x.function.name === "computador"));
});
test("lo que sabe, quién responde y cómo habla", () => {
  const c = ctx(); c.d.ajustes.nombre = "Zaid"; c.d.ajustes.modelo = {}; c.d.ajustes.ia = "gemini"; c.d.memoria = [{ id: 1, t: "Le gusta el café" }]; c.d.chat = [{ t: "Hola" }, { yo: 1, t: "¿qué tengo hoy?" }, { t: "Reunión a las 3." }, { yo: 1, t: "¿cómo va 7A?" }, { t: "Ana Ruiz pierde", priv: 1 }, { t: "falla", mal: 1 }, { yo: 1, t: "¿y mañana?" }];
  const s = K.sistema(c.d, { ahora: L, persona: { estilo: "Sereno." }, q: "" }); A.match(s, /2026-11-09/); A.match(s, /Le gusta el café/); A.match(s, /Zaid/); const h = K.historia(c.d); A.equal(h[0].texto, "¿qué tengo hoy?"); A.ok(!JSON.stringify(h).includes("Ana Ruiz") && !JSON.stringify(h).includes("falla")); A.equal(h[h.length - 1].rol, "user");
  const k = { clave_gemini: 1, clave_openrouter: 1, clave_inferway: 1 }; A.deepEqual(K.fila(c.d, k, {}, 0), ["gemini", "openrouter"]); A.deepEqual(K.fila(c.d, k, { gemini: 9 }, 5), ["openrouter"]); A.equal(K.modeloDe(c.d, "openrouter"), "openrouter/free"); c.d.ajustes.respaldo = false; A.deepEqual(K.fila(c.d, k, {}, 0), ["gemini"]);
  A.deepEqual(K.frases("Son las 5 a. m. en Cali. El Dr. Gil viene hoy. Lue", false), [["Son las 5 a. m. en Cali.", "El Dr. Gil viene hoy."], " Lue"]); A.equal(K.frases("Mira, lo que pasa es que la reunión de mañana cambió, y toca avisar", true)[0][0], "Mira, lo que pasa es que la reunión de mañana cambió,");
  A.ok(K.compuesta("pon una alarma a las 5 y recuérdame llevar los libros")); A.ok(!K.compuesta("recuérdame comprar pan y leche")); A.ok(!K.compuesta("pon una alarma a las 5 y media"));
});

// ------------------------------------------------------------------ 2.2: la ciudad en 3D
require(js + "mundo.js"); const U = Jv.mundo;
const CIU = (() => { const O = C, g = (x, y) => { const q = U.global(O, [x, y]); return { lon: q[0], lat: q[1] }; }, e = []; const w = (id, pts, tags) => e.push({ type: "way", id, nodes: pts.map((p) => p[2]), geometry: pts.map((p) => g(p[0], p[1])), tags });
  w(1, [[0, -200, 11], [0, 0, 1], [0, 200, 12]], { highway: "primary", lanes: "4" }); w(2, [[-200, 0, 21], [0, 0, 1], [200, 0, 22]], { highway: "secondary", oneway: "yes", lanes: "3", "turn:lanes": "left|through|through;right" }); w(3, [[0, 100, 31], [90, 100, 32]], { highway: "residential" }); w(4, [[200, -150, 41], [200, 150, 42]], { highway: "trunk", oneway: "yes", bridge: "yes", lanes: "2" });
  e.push({ type: "node", id: 1, lon: O[0], lat: O[1], tags: { highway: "traffic_signals" } }, { type: "node", id: 99, lon: g(3, 60).lon, lat: g(3, 60).lat, tags: { highway: "speed_camera", maxspeed: "50" } }, { type: "node", id: 98, lon: g(40, 40).lon, lat: g(40, 40).lat, tags: { natural: "tree" } }); return { elements: e }; })();
test("la ciudad: calles, rayas, semáforos y puentes", () => {
  const S = U.armar(U.leer(CIU), C, 400); A.equal(S.vias.length, 4); A.equal(S.puentes.length, 1); A.equal(S.asfalto.length, 3); A.ok(S.rayas.length > 100);
  const sem = S.postes.filter((p) => p.k === "sem"); A.equal(sem.length, 3, JSON.stringify(sem.map((p) => p.h)));       // norte, sur y el sentido único hacia el oriente
  sem.forEach((p) => { const v = Math.abs(p.h % 180) < 1 ? S.vias.find((q) => q.id === 1) : S.vias.find((q) => q.id === 2); A.ok(Math.abs(Math.abs(p.h % 180) < 1 ? p.p[0] : p.p[1]) > v.w / 2, "fuera del asfalto"); }); const sur = sem.find((p) => p.h < 1); A.ok(sur.p[0] > 0 && sur.p[1] < 0, "a la derecha y antes del cruce");
  S.rayas.forEach((r) => { if (r[2] < .2) { A.ok(Math.hypot(...r[0]) > 5 && Math.hypot(...r[1]) > 5, "sin rayas dentro del cruce"); } }); A.ok(S.arboles.length > 5 && S.faros.length > 3);
  A.ok(U.altura(S, [200, 0], 0) > 3); A.equal(U.altura(S, [200, 0], 90), 0); A.ok(U.altura(S, [200, -149], 0) < .2); const k = U.calle(S, [5, -80], 2); A.equal(k.v.id, 1); A.ok(Math.abs(k.p[0]) < .01); A.ok(U.carril(k.v, 1) > U.carril(k.v, -1) && U.carril(k.v, -1) > 0); A.equal(U.calle(S, [60, 60], 0), null);
  const c = U.carriles("left|through|through;right", "der"); A.deepEqual(c.map((x) => x.sirve), [false, false, true]); A.equal(U.dichoCarril(c), "Usa el carril de la derecha."); A.equal(U.dichoCarril(U.carriles("left|through|through;right", "izq")), "Usa el carril de la izquierda."); A.equal(U.carriles("through|through", "recto"), null);
  A.ok(!U.noche(C, new Date("2027-01-01T17:00:00Z"))); A.ok(U.noche(C, new Date("2027-01-01T04:00:00Z"))); const t = U.deTeselas([{ properties: { class: "primary", oneway: 1 }, geometry: { type: "LineString", coordinates: PTS } }, { properties: { class: "path" }, geometry: { type: "LineString", coordinates: PTS } }]); A.equal(t.vias.length, 1); A.ok(U.armar(t, C, 3000).asfalto.length);
});
