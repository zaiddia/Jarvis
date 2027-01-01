/* node --test android/pruebas/   (la lógica de la app, sin teléfono) */
"use strict";
const test = require("node:test"), A = require("node:assert/strict"), path = require("node:path");
const js = path.join(__dirname, "../app/src/main/assets/js/");
["texto", "plan", "aula", "ia", "explica", "ordenes", "gps", "docs", "ordenes2", "sincro", "responder"].forEach((f) => require(js + f + ".js"));
const Jv = globalThis.Jv;
const L = new Date(2026, 10, 9, 8, 0);                  // lunes 9 de noviembre, 8 a. m.
const datos = () => ({ ajustes: { ini: "07:00", fin: "18:00", ciudad: "" }, notas: [], apuntes: [], gastos: [], hist: [], cursos: { "7A": { est: ["Juan Pérez", "Ana Ruiz", "Ana Díaz"], asis: {}, notas: {} } }, cursoActivo: "7A", horario: [{ dia: 1, ini: "09:00", fin: "12:00", curso: "7A", materia: "Matemáticas" }] });
function ctx(resp) {
  const hechos = [];
  return { d: datos(), ahora: L, hechos, guardar: async () => {}, pcListo: false, nat: async (a, x) => { hechos.push([a, x]); const r = (resp || {})[a]; if (typeof r === "function") return r(x); if (r !== undefined) return r;
    return { contactos: [{ nombre: "Rosa Gil", numero: "300 123 4567" }, { nombre: "Mamá", numero: "+57 311 222 3344" }, { nombre: "Pedro López", numero: "3001" }, { nombre: "Pedro Ríos", numero: "3002" }], apps: [{ nombre: "YouTube", paquete: "yt" }, { nombre: "Calculadora", paquete: "cal" }],
      eventos: [], bateria: { nivel: 80, cargando: true }, volumen: { a: 50 } }[a] || {}; } };
}
test("fechas y horas", () => {
  const f = (s) => { const r = Jv.cuando(Jv.plano(s), L); return r.fecha + " " + r.hora; };
  A.equal(f("mañana a las 3 de la tarde"), "2026-11-10 15:00");
  A.equal(f("mañana a las 3"), "2026-11-10 15:00");
  A.equal(f("a las 6 y media"), "2026-11-09 18:30");
  A.equal(f("a las 6:30 a. m."), "2026-11-10 06:30");
  A.equal(f("mañana a las 7 de la mañana"), "2026-11-10 07:00");
  A.equal(f("en 20 minutos"), "2026-11-09 08:20");
  A.equal(f("en media hora"), "2026-11-09 08:30");
  A.equal(f("el viernes"), "2026-11-13 ");
  A.equal(f("para el 15 de enero"), "2027-01-15 ");
  A.equal(f("pasado mañana al mediodía"), "2026-11-11 12:00");
  A.equal(f("el lunes"), "2026-11-16 ");
  A.equal(f("comprar 3 cuadernos"), " ");
});
test("alarmas, recordatorios y texto tal cual", async () => {
  let c = ctx();
  A.match(await Jv.orden("Jarvis, pon una alarma a las 5 y media de la mañana", c), /mañana a las 5:30 a\. m\./);
  A.deepEqual(c.hechos[0], ["alarma", { hora: 5, min: 30, nombre: "Jarvis" }]);
  A.match(await Jv.orden("recuérdame llamar a la mamá de Íñigo mañana a las 4", c), /Llamar a la mamá de Íñigo, mañana a las 4 p\. m\./);
  A.equal(c.d.notas[0].texto, "Llamar a la mamá de Íñigo"); A.equal(c.hechos[1][1].t, new Date(2026, 10, 10, 16).getTime());
  A.match(await Jv.orden("pon un temporizador de 10 minutos para el arroz", c), /10 minutos/); A.equal(c.hechos[2][1].nombre, "el arroz");
  A.match(await Jv.orden("Temporizador de una hora y media", c) || "null", /null|hora/);
  A.match(await Jv.orden("pon una alarma el viernes a las 6 de la mañana", c), /Anotado: Alarma, el viernes a las 6 a\. m\./);
});
test("llamar y escribir nunca envía solo", async () => {
  const c = ctx();
  A.match(await Jv.orden("llama a Rosa", c), /toca el botón verde/); A.equal(c.hechos[1][1].numero, "300 123 4567");
  A.match(await Jv.orden("llama a Pedro", c), /varios: Pedro López, Pedro Ríos/);
  A.match(await Jv.orden("escríbele a mamá por whatsapp que llego a las 6, ¿vale?", c), /toca enviar/);
  A.equal(c.hechos[c.hechos.length - 1][1].url, "https://wa.me/573112223344?text=" + encodeURIComponent("Llego a las 6, ¿vale?"));
  A.match(await Jv.orden("dile a Rosa que ya voy", c), /Rosa Gil/);
  A.match(await Jv.orden("mándale un sms a Rosa que diga hola", c), /Rosa/); A.equal(c.hechos[c.hechos.length - 1][0], "sms");
  A.match(await Jv.orden("llama al 123", c), /marcado el 123/);
});
test("teléfono", async () => {
  const c = ctx();
  for (const [f, a] of [["prende la linterna", "linterna"], ["sube el volumen", "volumen"], ["pon el volumen al 30", "volumen"], ["pausa la música", "musica"], ["siguiente canción", "musica"], ["abre YouTube", "abrirApp"], ["llévame al colegio Republicano en Google Maps", "abrirUrl"], ["busca fracciones en youtube", "abrirUrl"], ["¿cuánta batería tengo?", "bateria"]]) {
    const r = await Jv.orden(f, c); A.ok(r, f); A.equal(c.hechos[c.hechos.length - 1][0], a, f); }
  A.equal(await Jv.orden("¿qué hora es?", c), "Son las 8 a. m.");
  A.match(await Jv.orden("abre el SAP", c), /No tienes/);
});
test("agenda y plan", async () => {
  const c = ctx({ eventos: [{ titulo: "Comité", a: new Date(2026, 10, 9, 13).getTime(), b: new Date(2026, 10, 9, 14).getTime() }] });
  await Jv.orden("recuérdame calificar los talleres para el viernes", c); await Jv.orden("recuérdame enviar el informe", c);
  A.match(await Jv.orden("¿qué tengo hoy?", c), /^Hoy: 9 a\. m\., 7A Matemáticas; 1 p\. m\., Comité\.$/);
  const p = (await Jv.planDe(c)).p;
  A.equal(p.bloques[0].texto, "Calificar los talleres"); A.ok(p.bloques.every((b) => b.b <= new Date(2026, 10, 9, 9) || b.a >= new Date(2026, 10, 9, 12)));
  A.match(await Jv.orden("planea mi día", c), /^Hoy: 8 a\. m\., Calificar/);
  A.match(await Jv.orden("me alcanza el tiempo", c), /Sí te alcanza/);
  A.match(await Jv.orden("calificar los talleres me toma 40 minutos", c), /40 minutos/); A.equal(c.d.notas[0].min, 40);
  A.match(await Jv.orden("ya hice enviar el informe", c), /Hecho/); A.equal(Jv.pend(c).length, 1);
});
test("aula: asistencia y notas", async () => {
  const c = ctx();
  A.match(await Jv.orden("faltaron Juan y Ana Ruiz en 7A", c), /faltaron Juan Pérez, Ana Ruiz/);
  A.match(await Jv.orden("faltó Ana", c), /varios: Ana Ruiz, Ana Díaz.*No anoté/);
  A.match(await Jv.orden("ponle 4,5 a Juan en el quiz de fracciones", c), /Juan Pérez, 4,5 en quiz de fracciones/);
  A.match(await Jv.orden("ponle 2 a Juan en el taller de 7A", c), /2,0 en taller/);
  A.match(await Jv.orden("ponle 7 a Juan", c), /de 1 a 5/);
  A.match(await Jv.orden("¿cómo va Juan?", c), /promedio 3,3.*una falla/);
  A.match(await Jv.orden("¿cómo va 7A?", c), /Nadie va perdiendo/);
  A.match(Jv.aula.csv(c.d, "7A"), /Juan Pérez;4,5;2,0;3,3;1/);
  A.deepEqual(Jv.aula.lista("1. Juan Pérez\n2) Ana  Ruiz\n\n33\tLuis Gil"), ["Juan Pérez", "Ana Ruiz", "Luis Gil"]);
  A.match(await Jv.orden("¿qué clase tengo?", c), /A las 9 a\. m\. tienes 7A/);
});
test("gastos, notas y lo que no es orden", async () => {
  const c = ctx();
  A.match(await Jv.orden("gasté 20 mil en almuerzo", c), /20\.000 pesos en almuerzo/); A.match(await Jv.orden("gasté 15.000 pesos en taxi", c), /15\.000/);
  A.match(await Jv.orden("¿cuánto he gastado este mes?", c), /35\.000/);
  await Jv.orden("anota que el salón 5 está cerrado", c); A.equal(c.d.apuntes[0].texto, "El salón 5 está cerrado");
  for (const f of ["¿por qué el cielo es azul?", "cuéntame un chiste", "escribe un poema sobre el mar", "¿cómo va la economía?", "dame ideas para una clase"]) A.equal(await Jv.orden(f, c), null, f);
  A.deepEqual(await Jv.orden("explícame con imágenes qué es la fotosíntesis", c), { explica: "la fotosíntesis" });
  A.deepEqual(await Jv.orden("califica este taller", c), { foto: "calificar" });
});
test("grabar por voz", async () => {
  const c = ctx();
  A.deepEqual(await Jv.orden("Jarvis, graba la clase", c), { graba: "si" }); A.deepEqual(await Jv.orden("termina la grabación", c), { graba: "no" }); A.deepEqual(await Jv.orden("mis grabaciones", c), { graba: "ver" });
  A.equal(await Jv.orden("graba en tu memoria que me gusta el café", c), null);
});
test("¿cómo le respondo?", () => {
  const R = Jv.responder;
  A.equal(R.pide("¿Cómo le respondo?"), ""); A.equal(R.pide("ayúdame a responder este mensaje: Hola profe"), "Hola profe"); A.equal(R.pide("cómo respondo un examen"), null);
  A.ok(R.alerta("Profe, mi papá me pega")); A.ok(!R.alerta("Buenos días, el niño amaneció enfermo"));
  A.equal(R.leer('```json\n{"quiere":"x","riesgo":"raro","respuestas":[{"estilo":"","texto":"**Hola**"}]}\n```').respuestas[0].texto, "Hola"); A.equal(R.leer("no sé"), null);
});
test("órdenes para el PC", () => {
  A.equal(Jv.paraPc("abre Word en el PC"), "abre Word"); A.equal(Jv.paraPc("en el computador, planea mi semana"), "planea mi semana"); A.equal(Jv.paraPc("sube el volumen del computador"), "sube el volumen"); A.equal(Jv.paraPc("abre Word"), "");
  A.equal(Jv.paraPc("¿cómo está el PC?"), "¿cómo está el PC?");
});
test("IA: la clave nunca pasa por la página", () => {
  for (const p of Object.keys(Jv.ia.P)) {
    const r = Jv.ia.armar(p, "m", "s", [{ rol: "user", texto: "hola", img: "data:image/jpeg;base64,QUJD" }]);
    A.ok(JSON.stringify(r.headers).includes(`{{clave_${p}}}`)); A.ok(r.url.startsWith("https://" + Jv.ia.P[p].host)); A.ok(r.body.includes("QUJD") && !r.url.includes("clave"));
  }
  A.equal(Jv.ia.leer("gemini", { status: 200, text: '{"candidates":[{"content":{"parts":[{"text":"pienso","thought":true},{"text":"Hola"}]}}]}' }), "Hola");
  A.equal(Jv.ia.leer("groq", { status: 200, text: '{"choices":[{"message":{"content":"<think>x</think>Hola"}}]}' }), "Hola");
  A.throws(() => Jv.ia.leer("groq", { status: 429, text: "" }), /cuota/); A.throws(() => Jv.ia.leer("gemini", { status: 400, text: '{"error":{"message":"API key not valid"}}' }), /API key/);
  A.equal(Jv.ia.escoger("chatgpt", { status: 200, text: '{"data":[{"id":"gpt-5-mini"},{"id":"gpt-5.4-mini"},{"id":"whisper-1"}]}' }), "gpt-5.4-mini");
});
test("explicación con imágenes", () => {
  A.ok(Jv.explica.urlTitulo("la Segunda Guerra Mundial").includes("titles=Segunda%20Guerra%20Mundial&"));
  A.equal(Jv.explica.armar({ query: { pages: [{ title: "Mercurio", extract: "x", pageprops: { disambiguation: "" } }] } }), null); A.equal(Jv.explica.armar({ query: { pages: [{ title: "Zzz", missing: true }] } }), null);
  const g = Jv.explica.armar({ query: { pages: [{ title: "Fotosíntesis", fullurl: "https://es.wikipedia.org/wiki/F", extract: "La fotosíntesis es un proceso químico que ocurre en las plantas, las algas y algunas bacterias.\n== Cloroplastos ==\nLos cloroplastos son los orgánulos donde ocurre la fotosíntesis en las plantas verdes.\n== Referencias ==\nNada de esto debe salir en la explicación porque son referencias del artículo.\n" }] } });
  A.deepEqual(g.partes.map((p) => p.nombre), ["Lo principal", "Cloroplastos"]);
  const f = (t, l) => ({ title: "Archivo:" + t, imageinfo: [{ thumburl: "https://thumb.wikimedia.org/x.jpg", mime: "image/jpeg", width: 900, height: 600, extmetadata: { LicenseShortName: { value: l }, Artist: { value: "<a>Ana</a>" } } }] });
  const fs = Jv.explica.fotos({ query: { pages: [f("Cloroplastos.jpg", "CC BY 3.0"), f("Fotosintesis.jpg", "Uso legítimo"), f("Wikidata-logo.svg", "CC0")] } }, g);
  A.equal(fs.length, 1); A.equal(fs[0].parte, 1); A.equal(fs[0].autor, "Ana");
});
test("sincronizar: guarda lo del PC sin perder lo propio y ajusta los recordatorios", () => {
  const d = Object.assign(datos(), { sync: {} });
  d.notas = [{ id: "a", texto: "Uno", fecha: "2026-12-30", hora: "10:00", hecho: false, min: 40 }, { id: "b", texto: "Dos", fecha: "", hora: "", hecho: false }, { id: "c", texto: "Tres", fecha: "2026-12-30", hora: "09:00", hecho: false }];
  const antes = Jv.sincro.huella(d); d.notas[0].min = 50; A.equal(Jv.sincro.huella(d), antes);
  const q = Jv.sincro.poner(d, { ver: "v1", ids: { b: "pc9" }, cuenta: {}, datos: { cursos: { "8B": { est: [], asis: {}, notas: {} } }, horario: [], notas: [{ id: "a", texto: "Uno", fecha: "2026-12-30", hora: "11:00", hecho: false }, { id: "pc9", texto: "Dos", fecha: "", hora: "", hecho: false }, { id: "n", texto: "Nuevo", fecha: "2026-12-31", hora: "08:00", hecho: false }] } });
  A.deepEqual(q.poner.map((n) => n.id), ["a", "n"]); A.deepEqual(q.quitar.sort(), ["b", "c"]);
  A.equal(d.notas[0].min, 50); A.equal(d.cursoActivo, ""); A.equal(d.sync.ver, "v1");
});
test("Helium piensa poco al conversar y más al revisar", () => {
  const n = (p) => JSON.parse(Jv.ia.armar("gemini", "gemini-helium", "s", [{ rol: "user", texto: "x" }], 500, p).body).generationConfig.thinkingConfig.thinkingLevel;
  A.equal(n(false), "minimal"); A.equal(n(true), "medium"); A.ok(!Jv.ia.armar("gemini", "gemini-3.5-flash-lite", "s", [{ rol: "user", texto: "x" }]).body.includes("thinking"));
});
