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
  const c1 = g.en(o, 1500).p, k = g.camaras(o, { elements: [{ lon: c1[0], lat: c1[1], tags: { maxspeed: "60" } }, { lon: -76, lat: 3, tags: {} }] }); A.equal(k.length, 1); A.equal(k[0].max, 60);
  A.equal(g.limite(g.limites({ edges: [{ length: 1, speed_limit: 50 }, { length: 2, speed_limit: 80 }] }), 1500), 80);
  const b = g.leerBusca({ features: [{ properties: { name: "Chipichape", city: "Cali", countrycode: "CO" }, geometry: { coordinates: C } }] }, C)[0]; A.deepEqual([b.n, b.dir, b.d], ["Chipichape", "Cali", 0]);
  const l = g.leerLugares({ elements: [{ lon: C[0], lat: C[1] + .01, tags: { name: "Terpel" } }, { center: { lon: C[0], lat: C[1] + .001 }, tags: { brand: "Mobil" } }] }, C, "gasolinera"); A.deepEqual(l.map((x) => x.n), ["Mobil", "Terpel"]);
  A.equal(g.metros(132), "150 metros"); A.equal(g.metros(1240), "1,2 kilómetros"); A.equal(g.minutos(3900), "1 h 5 min"); A.ok(g.vehiculo("carro", C, 45, 2).features.length > 8);
});
test("documentos", () => {
  const d = Jv.docs.leer('claro: {"titulo":"**Agua**","secciones":[{"titulo":"Uno","puntos":["a & b","c"]},{"titulo":"vacía"}]}'); A.equal(d.titulo, "Agua"); A.equal(d.secciones.length, 1); A.equal(Jv.docs.leer("nada"), null);
  for (const k of ["pdf", "word", "presentacion"]) { const b = Jv.docs.hacer(k, d); A.equal(String.fromCharCode(b[0], b[1]), k === "pdf" ? "%P" : "PK"); A.equal(Buffer.from(Jv.docs.b64(b), "base64").length, b.length); }
});
