/* Las órdenes que el celular atiende solo (sin internet ni IA). Jv.orden(texto, c) → frase, {decir, …} o null si no es suya.
   c = { d: datos, nat(acción, datos) → Promise, guardar(), ahora: Date, pcListo } */
(function (G) {
  "use strict";
  const Jv = G.Jv, A = () => Jv.aula, id = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  const L = [];                                        // [expresión sobre plano(texto), función(c, m, g)]
  const di = (rx, fn) => L.push([rx, fn]), L2 = [];
  const I = "^\\s*(?:(?:oye|hey|ok)\\s+)?(?:jarvis\\s+)?(?:por\\s+favor\\s+)?";
  const F = "(?:\\s+por\\s+favor)?\\s*$";
  const R = (s) => new RegExp((I + s + F).replace(/ \?/g, "\\s*").replace(/ /g, "\\s+"));
  const mm = (n) => n < 60 ? `${n} minutos` : n % 60 ? `${Math.floor(n / 60)} h ${n % 60} min` : n === 60 ? "1 hora" : `${n / 60} horas`;

  // ------------------------------------------------------------------ teléfono
  di(R("(?:pon(?:me)?|programa|activa|crea)?\\s*(?:una |la )?alarma (.+)"), async (c, m, g) => {
    const q = Jv.cuando(Jv.plano(g(1)), c.ahora);
    if (!q.hora) return "¿Para qué hora? Por ejemplo: «pon una alarma a las 5 y media de la mañana».";
    const dif = Math.round((Jv.deIso(q.fecha) - Jv.deIso(Jv.iso(c.ahora))) / 864e5);
    const nom = Jv.sin(g(1), q.cortes).replace(/^para\s+/i, "");
    if (dif > 1 || (dif === 1 && q.hora > Jv.dos(c.ahora.getHours()) + ":" + Jv.dos(c.ahora.getMinutes()))) return recordar(c, nom || "Alarma", q);   // el reloj solo pone la próxima vez que den esa hora
    await c.nat("alarma", { hora: +q.hora.slice(0, 2), min: +q.hora.slice(3), nombre: nom || "Jarvis" });
    return `Alarma puesta para ${Jv.diaTxt(q.fecha, c.ahora)} a las ${Jv.hora12(q.hora)}.`;
  });
  di(R(`(?:pon(?:me)?|programa|inicia|activa)?\\s*(?:un |el )?(?:temporizador|cronometro) (?:de |por |para |en )?(${Jv.N}) (minutos?|segundos?|horas?)(?: (?:y |con )?(${Jv.N}) (minutos?|segundos?))?(?: (?:para|de) (.+))?`), async (c, m, g) => {
    const s = (n, u) => n ? Jv.num(n) * (u[0] === "h" ? 3600 : u[0] === "m" ? 60 : 1) : 0, t = s(m[1], m[2]) + s(m[3], m[4]);
    await c.nat("temporizador", { segundos: t, nombre: g(5) || "Jarvis" });
    return `Temporizador de ${t < 60 ? t + " segundos" : t % 60 ? `${Math.floor(t / 60)} minutos y ${t % 60} segundos` : mm(t / 60)}.`;
  });
  di(R("(prende|enciende|activa|apaga|desactiva) (?:la )?linterna"), async (c, m) => { const on = !/^(apaga|des)/.test(m[1]); await c.nat("linterna", { on }); return on ? "Linterna encendida." : "Linterna apagada."; });
  di(R("(sube|baja|quita|silencia|pon) (?:el |todo el |al maximo el )?(?:volumen|sonido)(?: al? (\\d{1,3})(?: por ciento)?| al maximo)?(?: del (?:celular|telefono))?"), async (c, m) => {
    const x = /maximo/.test(m[0]) ? 100 : m[2] ? Math.min(100, +m[2]) : /quita|silencia/.test(m[1]) ? 0 : null;
    const v = await c.nat("volumen", x === null ? { mas: m[1] === "baja" ? -2 : 2 } : { a: x });
    return `Volumen al ${v.a} %.`;
  });
  di(R("(pausa|para|detiene|reproduce|continua|siguiente|proxima|anterior|quita|cambia)(?: (?:de |a la )?(?:la )?(?:musica|cancion|siguiente cancion))"), async (c, m) => {
    const k = /siguiente|proxima|cambia/.test(m[0]) ? "siguiente" : /anterior/.test(m[0]) ? "anterior" : /reproduce|continua/.test(m[1]) ? "sigue" : "pausa";
    await c.nat("musica", { tecla: k }); return { siguiente: "Siguiente canción.", anterior: "Canción anterior.", sigue: "Sigue la música.", pausa: "Música en pausa." }[k];
  });
  di(R("(?:cuanta (?:bateria|carga) (?:tengo|queda|me queda|tiene el (?:celular|telefono))|como (?:esta|va) la bateria|bateria|nivel de bateria)"), async (c) => { const b = await c.nat("bateria", {}); return `Tienes ${b.nivel} % de batería${b.cargando ? ", y está cargando" : ""}.`; });
  di(R("(?:que hora es|dime la hora|la hora)"), async (c) => `Son las ${Jv.hora12(Jv.dos(c.ahora.getHours()) + ":" + Jv.dos(c.ahora.getMinutes()))}.`);
  di(R("(?:que (?:dia|fecha) es hoy|que dia es|a (?:como|cuanto) estamos)"), async (c) => `Hoy es ${Jv.DIAS_T[c.ahora.getDay()]} ${c.ahora.getDate()} de ${Jv.MESES[c.ahora.getMonth()]} de ${c.ahora.getFullYear()}.`);

  async function contacto(c, dicho) {
    const todos = await c.nat("contactos", {}), r = Jv.mejores(dicho, todos, (x) => x.nombre), nombres = [...new Set(r.map((x) => x.nombre))];
    if (!r.length) return { err: `No encuentro a «${dicho}» en tus contactos.` };
    if (nombres.length > 1) return { err: `Tengo varios: ${nombres.slice(0, 4).join(", ")}. Repítelo con el nombre completo.` };
    return { ok: r[0] };
  }
  const intl = (n) => { n = n.replace(/[^\d+]/g, ""); return n[0] === "+" ? n.slice(1) : n.length === 10 && n[0] === "3" ? "57" + n : n.replace(/^00/, ""); };
  di(R("(?:llama(?:r)?|marca(?:le)?|telefonea) (?:al? |a la )?(.+)"), async (c, m, g) => {
    const q = g(1), num = q.replace(/[\s.\-()]/g, "");
    if (/^\+?\d{3,15}$/.test(num)) { await c.nat("marcar", { numero: num }); return `Te dejo marcado el ${num}: toca el botón verde.`; }
    const x = await contacto(c, q);
    if (x.err) return x.err;
    await c.nat("marcar", { numero: x.ok.numero }); return `Te dejo marcado a ${x.ok.nombre}: toca el botón verde.`;
  });
  const manda = async (c, quien, txt, sms) => {
    const x = await contacto(c, quien);
    if (x.err) return x.err;
    if (sms) await c.nat("sms", { numero: x.ok.numero, texto: txt }); else await c.nat("abrirUrl", { url: `https://wa.me/${intl(x.ok.numero)}?text=${encodeURIComponent(txt)}` });
    return `Listo el mensaje para ${x.ok.nombre}. Léelo y toca enviar.`;
  };
  const may = (s) => s ? s[0].toUpperCase() + s.slice(1) : s;
  di(R("(?:escribe(?:le)?|manda(?:le)?|envia(?:le)?|dile) (?:un )?(?:(whatsapp|mensaje(?: de whatsapp| de texto)?|sms) )?(?:por whatsapp )?a (.+?) (?:por (whatsapp|sms|mensaje de texto) )?(?:que (?:diga )?|diciendo(?:le)?(?: que)? )(.+)"), (c, m, g) => manda(c, g(2), may(g(4, true)), /sms|texto/.test((m[1] || "") + (m[3] || ""))));
  di(R("(?:llevame|como llego|navega|ruta|indicaciones|abre el mapa)(?: (?:a|al|hasta|para|hacia))+ (.+)"), async (c, m, g) => { await c.nat("abrirUrl", { url: "https://www.google.com/maps/dir/?api=1&destination=" + encodeURIComponent(g(1)) }); return `Abro la ruta a ${g(1)}.`; });
  di(R("(?:busca|pon|reproduce) (.+) en (youtube|google|spotify|maps|internet|wikipedia)"), async (c, m, g) => {
    const q = encodeURIComponent(g(1)), u = { youtube: "https://www.youtube.com/results?search_query=", google: "https://www.google.com/search?q=", internet: "https://www.google.com/search?q=", spotify: "https://open.spotify.com/search/", maps: "https://www.google.com/maps/search/?api=1&query=", wikipedia: "https://es.wikipedia.org/w/index.php?search=" };
    await c.nat("abrirUrl", { url: u[m[2]] + q }); return `Busco ${g(1)} en ${g(2)}.`;
  });
  di(R("abre (?:la app |la aplicacion |el |la )?(?:de )?(.+)"), async (c, m, g) => {
    if (/\b(?:pc|computador|computadora|equipo)$/.test(m[1])) return null;
    const apps = await c.nat("apps", {}), r = Jv.mejores(g(1), apps, (x) => x.nombre);
    if (!r.length) return c.pcListo ? null : `No tienes una aplicación que se llame «${g(1)}».`;
    await c.nat("abrirApp", { paquete: r[0].paquete }); return `Abro ${r[0].nombre}.`;
  });
  di(R("(?:como (?:esta|va a estar|estara) el (?:clima|tiempo)|que (?:clima|tiempo) (?:hace|va a hacer)|va a llover|clima)(?: (?:hoy|manana))?(?: en (.+?))?(?: (?:hoy|manana))?"), async (c, m, g) => {
    const lugar = g(1) || c.d.ajustes.ciudad;
    if (!lugar) return "Dime de qué ciudad: «clima en Cali». En Ajustes puedes dejar la tuya.";
    const pide = async (u) => { const r = await c.nat("http", { url: u }); if (r.status !== 200) throw new Error("El servicio del clima no responde."); return JSON.parse(r.text); };
    const ge = ((await pide("https://geocoding-api.open-meteo.com/v1/search?count=1&language=es&name=" + encodeURIComponent(lugar))).results || [])[0];
    if (!ge) return `No encuentro la ciudad «${lugar}».`;
    const w = await pide(`https://api.open-meteo.com/v1/forecast?latitude=${ge.latitude}&longitude=${ge.longitude}&current=temperature_2m&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&forecast_days=2&timezone=auto`);
    const i = /\bmanana\b/.test(m[0]) ? 1 : 0, x = w.daily, ll = x.precipitation_probability_max[i];
    return `En ${ge.name}, ${i ? "mañana" : `ahora ${Math.round(w.current.temperature_2m)} grados; hoy`} entre ${Math.round(x.temperature_2m_min[i])} y ${Math.round(x.temperature_2m_max[i])}, con ${ll} % de probabilidad de lluvia.` + (ll >= 60 ? " Lleva sombrilla." : "");
  });

  // ------------------------------------------------------------------ pendientes, notas y plan
  async function recordar(c, texto, q) {
    const n = { id: id(), texto: may(texto), fecha: q.fecha, hora: q.hora, hecho: false, creado: Date.now() };
    c.d.notas.push(n); await c.guardar();
    let av = "";
    if (q.hora) { const r = await c.nat("recordar", { id: n.id, texto: n.texto, t: Jv.deIso(q.fecha, q.hora).getTime() }); if (r && r.aviso) av = " " + r.aviso; }
    return `Anotado: ${n.texto}${q.fecha ? `, ${Jv.diaTxt(q.fecha, c.ahora)}${q.hora ? " a las " + Jv.hora12(q.hora) : ""}` : ""}.${av}`;
  }
  di(R("(?:recuerdame|recordarme|acuerdame|hazme acordar(?: de)?|pon(?:me)? un recordatorio(?: (?:de|para))?|anota (?:el pendiente|la tarea)(?: de)?|agrega (?:el pendiente|la tarea)(?: de)?) (?:que )?(.+)"), async (c, m, g) => {
    const q = Jv.cuando(Jv.plano(g(1)), c.ahora), tx = Jv.sin(g(1), q.cortes);
    return tx ? recordar(c, tx, q) : "¿Qué te recuerdo?";
  });
  di(R("(?:anota|apunta|toma nota|guarda (?:una |esta )?nota|nota)(?: de)?(?: que)? (.+)"), async (c, m, g) => { c.d.apuntes.unshift({ id: id(), texto: may(g(1)), t: Date.now() }); await c.guardar(); return "Anotado en tus notas."; });
  const pend = (c) => c.d.notas.filter((n) => !n.hecho).sort((a, b) => (a.fecha || "9") + a.hora < (b.fecha || "9") + b.hora ? -1 : 1);
  async function eventos(c, f, dias) { try { return await c.nat("eventos", { desde: Jv.deIso(f).getTime(), hasta: Jv.mas(Jv.deIso(f), dias || 1).getTime() }); } catch (e) { return []; } }
  di(R("(?:que (?:tengo|hay|clases tengo)(?: (?:para|en la agenda))?|mi agenda(?: de| para)?|agenda(?: de)?) (hoy|manana)"), async (c, m) => {
    const f = Jv.iso(Jv.mas(c.ahora, m[1] === "hoy" ? 0 : 1)), p = [];
    A().clases(c.d, Jv.deIso(f).getDay()).forEach((h) => p.push([h.ini, `${h.curso}${h.materia ? " " + h.materia : ""}`]));
    (await eventos(c, f)).forEach((e) => { const d = new Date(e.a); p.push([e.todo ? "" : Jv.dos(d.getHours()) + ":" + Jv.dos(d.getMinutes()), e.titulo]); });
    pend(c).filter((n) => n.fecha && (n.fecha === f || (n.fecha < f && m[1] === "hoy"))).forEach((n) => p.push([n.fecha === f ? n.hora : "", n.texto + (n.fecha < f ? " (atrasado)" : "")]));
    p.sort((a, b) => a[0] < b[0] ? -1 : 1);
    return p.length ? `${may(m[1] === "hoy" ? "hoy" : "mañana")}: ` + p.map((x) => (x[0] ? Jv.hora12(x[0]) + ", " : "") + x[1]).join("; ") + "." : `No tienes nada ${m[1] === "hoy" ? "hoy" : "mañana"}.`;
  });
  di(R("(?:(?:que|cuales) (?:son )?(?:mis )?(?:pendientes|tareas|recordatorios)(?: tengo)?|mis (?:pendientes|tareas|recordatorios))"), async (c) => {
    const p = pend(c); return p.length ? `Tienes ${p.length}: ` + p.slice(0, 6).map((n) => n.texto + (n.fecha ? ` (${Jv.diaTxt(n.fecha, c.ahora)})` : "")).join("; ") + "." : "No tienes pendientes.";
  });
  async function hecho(c, n) { n.hecho = true; await c.guardar(); await c.nat("olvidar", { id: n.id }); }
  di(R("(?:ya (?:hice|termine|acabe)(?: (?:de|con|lo de))?|tacha|marca (?:como )?(?:hecho|lista|listo)|termine (?:de |con )) ?(.+)"), async (c, m, g) => {
    const r = Jv.mejores(g(1), pend(c), (n) => n.texto);
    if (r.length !== 1) return r.length ? `Hay varios parecidos: ${r.slice(0, 3).map((n) => n.texto).join("; ")}.` : null;
    await hecho(c, r[0]); return `Hecho: ${r[0].texto}.`;
  });
  async function plan(c, noAntes) {
    const p = pend(c), fijas = p.filter((n) => n.fecha && n.hora), ts = p.filter((n) => !(n.fecha && n.hora)).map((n) => ({ id: n.id, texto: n.texto, vence: n.fecha, min: Jv.plan.estimar(c.d, n) }));
    const ev = (await eventos(c, Jv.iso(c.ahora), 21)).filter((e) => !e.todo).map((e) => [new Date(e.a), new Date(e.b)]).concat(fijas.map((n) => { const a = Jv.deIso(n.fecha, n.hora); return [a, new Date(a.getTime() + Jv.plan.estimar(c.d, n) * 6e4)]; }));
    const oc = (f) => A().clases(c.d, Jv.deIso(f).getDay()).map((h) => [Jv.deIso(f, h.ini), Jv.deIso(f, h.fin)]).concat(ev);
    return { ts, p: Jv.plan.planear(c.ahora, ts, oc, c.d.ajustes.ini, c.d.ajustes.fin, noAntes) };
  }
  di(R("(?:planea(?:me)?|organiza(?:me)?|arma(?:me)?|programa) (?:mi|el) dia(?: de hoy)?"), async (c) => { const x = await plan(c); return x.ts.length ? Jv.plan.hablar(x.p, c.ahora) : "No tienes pendientes para acomodar. Dime: «recuérdame calificar 7A para el viernes»."; });
  di(R("(?:me (?:va a )?alcanzar? el tiempo|me alcanza el tiempo|alcanzo a (?:hacer|terminar) todo)(?: (?:hoy|esta semana))?"), async (c) => Jv.plan.riesgos((await plan(c)).p, c.ahora));
  di(R("que pasa si (?:aplazo|dejo|pospongo) (.+?)(?: para (?:manana|despues))?"), async (c, m, g) => {
    const a = await plan(c), x = Jv.mejores(g(1), a.ts, (n) => n.texto)[0];
    if (!x) return null;
    const antes = a.p.tarde.map((y) => y.id), malo = (await plan(c, { [x.id]: Jv.iso(Jv.mas(c.ahora, 1)) })).p.tarde.filter((y) => !antes.includes(y.id));
    return `Si dejas «${x.texto}» para mañana, ` + (malo.length ? "queda tarde: " + malo.map((y) => y.texto).join("; ") + "." : "todo lo demás sigue a tiempo.");
  });
  di(R(`(.+?) me (?:toma|lleva|demora)(?: como| unos| unas)? (${Jv.N}) (minutos?|horas?)`), async (c, m, g) => {
    const x = Jv.mejores(g(1), pend(c), (n) => n.texto)[0];
    if (!x) return null;
    x.min = Math.max(1, Jv.num(m[2]) * (m[3][0] === "h" ? 60 : 1)); c.d.hist.push({ w: Jv.plan.ws(x.texto), min: x.min }); await c.guardar();
    return `Anotado: «${x.texto}» te toma ${mm(x.min)}.`;
  });
  di(R("gaste (?:\\$ ?)?([\\d.,]+)( mil)?(?: pesos)? en (.+)"), async (c, m, g) => {
    const v = Math.round((m[2] ? parseFloat(m[1].replace(",", ".")) * 1000 : parseInt(m[1].replace(/[.,]/g, ""), 10)));
    if (!(v > 0)) return null;
    c.d.gastos.push({ v, en: g(3), f: Jv.iso(c.ahora) }); await c.guardar(); return `Anotado: ${v.toLocaleString("es-CO")} pesos en ${g(3)}.`;
  });
  di(R("cuanto (?:he gastado|llevo gastado|gaste)(?: (?:este|en el) mes)?"), async (c) => {
    const x = c.d.gastos.filter((q) => q.f.slice(0, 7) === Jv.iso(c.ahora).slice(0, 7)), por = {};
    if (!x.length) return "Este mes no has anotado gastos."; x.forEach((q) => { por[q.en] = (por[q.en] || 0) + q.v; });
    return `Este mes llevas ${x.reduce((a, q) => a + q.v, 0).toLocaleString("es-CO")} pesos. Lo mayor: ` + Object.entries(por).sort((a, b) => b[1] - a[1]).slice(0, 3).map((e) => `${e[0]}, ${e[1].toLocaleString("es-CO")}`).join("; ") + ".";
  });

  // ------------------------------------------------------------------ aula
  const falta = (c) => Object.keys(c.d.cursos).length ? "¿De qué curso? Dilo, por ejemplo, «en 7A»." : "Aún no tienes cursos en el celular. Créalos en la pestaña Aula.";
  const CU = "(?: (?:en|de|del) (?:curso |grado )?(\\d{1,2} ?[a-h]?|\\d{1,2} \\d))?";
  di(R("(?:hoy )?(?:falto|faltaron|no (?:vino|vinieron)) (.+?)" + CU), async (c, m, g) => { const k = A().de(c.d, g(2)); if (!k) return falta(c); const r = A().faltaron(c.d, k, g(1), Jv.iso(c.ahora)); await c.guardar(); return r; });
  di(R("(?:pon(?:le)?|ponerle|anotale|califica(?:le)? con|registra(?:le)?)(?: un| una)? (\\d(?:[.,]\\d{1,2})?) a (.+?)(?: (?:en|por) (?:el |la )?(.+?))?" + CU), async (c, m, g) => {
    let act = g(3), k = A().de(c.d, g(4));
    if (!g(4) && act && /^\d{1,2}\s*[a-h]$/i.test(act)) { k = A().de(c.d, act); act = ""; }
    if (!k) return falta(c);
    const r = A().nota(c.d, k, g(2), m[1], act); await c.guardar(); return r;
  });
  di(R("(?:como va|notas de|que notas tiene) (.+?)" + CU), async (c, m, g) => {
    if (/^\s*(?:el )?(?:curso )?\d{1,2}\s*[a-h]?\s*$/.test(m[1])) { const k0 = A().de(c.d, g(1)); return k0 ? A().general(c.d, k0) : falta(c); }
    const k = A().de(c.d, g(2)); if (!k) return null;
    const a = A().alumno(c.d, k, g(1)); return a.err ? (/varios/.test(a.err) ? a.err : null) : A().resumen(c.d, k, a.ok);
  });
  di(R("(?:promedio|quienes van perdiendo|quien va perdiendo)(?: (?:de|del|en) (?:curso )?(.+))?"), async (c, m, g) => { const k = A().de(c.d, g(1)); return k ? A().general(c.d, k) : falta(c); });
  di(R("(?:que clase (?:tengo|sigue)(?: ahora)?|que curso (?:tengo|sigue)(?: ahora)?|proxima clase)"), async (c) => {
    const h = Jv.dos(c.ahora.getHours()) + ":" + Jv.dos(c.ahora.getMinutes()), x = A().clases(c.d, c.ahora.getDay()).find((q) => q.fin > h);
    return x ? `${x.ini <= h ? "Ahora tienes" : `A las ${Jv.hora12(x.ini)} tienes`} ${x.curso}${x.materia ? ", " + x.materia : ""}, hasta las ${Jv.hora12(x.fin)}.` : "Hoy no te quedan clases.";
  });

  // ------------------------------------------------------------------ explicar con imágenes, fotos y parar
  di(R("(?:explica(?:me|les)?|muestra(?:me|les)?|ensena(?:me|les)?) (?:visualmente|con imagenes|con fotos) (.+)"), async (c, m, g) => ({ explica: g(1).replace(/^(?:qu[eé]\s+(?:es|son)\s+)/i, "") }));
  di(R("(?:explica(?:me|les)?|muestra(?:me|les)?) (.+) (?:visualmente|con imagenes|con fotos)"), async (c, m, g) => ({ explica: g(1).replace(/^(?:qu[eé]\s+(?:es|son)\s+)/i, "") }));
  di(R("(?:toma(?:r)? (?:una )?foto|lee (?:esta hoja|el tablero|esta foto|este texto)|que (?:es|dice) (?:esto|aqui)|califica (?:esta hoja|este taller|este examen))"), async (c, m, g) => ({ foto: /califica/.test(m[0]) ? "calificar" : /lee|dice/.test(m[0]) ? "leer" : "que" }));
  di(R("(?:callate|silencio|para|detente|basta|ya)"), async () => ({ calla: true }));
  di(R("(?:que (?:sabes|puedes) hacer|ayuda|que te puedo pedir)"), async () => ({ ayuda: true }));

  /** «abre word en el pc», «en el computador: planea mi semana» → la orden para el PC. */
  function paraPc(texto) {
    const t = Jv.plano(texto), a = /^\s*(?:jarvis\s+)?(?:en|desde)\s+(?:el|mi)\s+(?:pc|computador|computadora|equipo)\s+(.+)$/.exec(t);
    if (a) return Jv.grupo(texto, t, a, 1);
    const b = /^(.+?)\s+(?:en|del|de|desde)\s+(?:el\s+|mi\s+)?(?:pc|computador|computadora)\s*$/.exec(t);
    return b ? texto.slice(0, b[1].length).trim() : /\b(?:pc|computador|computadora)\b/.test(t) ? texto.trim() : "";
  }
  di(R("(?:graba|empieza a grabar|comienza a grabar)(?: (?:la|esta|mi|una) (?:clase|reunion|charla|capacitacion|conferencia|nota de voz))?"), async () => ({ graba: "si" }));
  di(R("(?:(?:termina|para|deten|finaliza) (?:de grabar|la grabacion)|deja de grabar)"), async () => ({ graba: "no" }));
  di(R("(?:mis|que) grabaciones(?: (?:tengo|hay))?"), async () => ({ graba: "ver" }));
  Jv.orden = async function (texto, c) {
    texto = String(texto).trim();
    const t = Jv.plano(texto).replace(/\s+$/, "");
    for (const [rx, fn] of L2.concat(L)) { const m = rx.exec(t); if (!m) continue; const r = await fn(c, m, (k, fin) => { const x = Jv.grupo(texto, t, m, k); return fin && x && texto.indexOf(x) >= 0 ? texto.slice(texto.lastIndexOf(x)).trim() : x; }); if (r !== null) return typeof r === "string" ? r.replace(/m\.\./g, "m.") : r; }
    return null;
  };
  /** Lo que la IA puede pedirle al celular (una sola línea «ORDEN: …»). */
  const MENU = ["graba la clase", "termina la grabación", "pon una alarma a las <hora>", "temporizador de <n> minutos", "recuérdame <qué> <fecha y hora>", "anota <texto>", "¿qué tengo hoy?", "mis pendientes", "planea mi día", "llama a <contacto>",
    "escríbele a <contacto> por whatsapp que <mensaje>", "abre <aplicación>", "busca <algo> en <youtube|google|spotify|maps>", "llévame a <lugar>", "clima en <ciudad>", "enciende la linterna", "apaga la linterna",
    "sube el volumen", "baja el volumen", "pausa la música", "siguiente canción", "gasté <monto> en <qué>", "explícame con imágenes <tema>"];
  Object.assign(Jv, { R, antes: (rx, fn) => L2.push([rx, fn]), paraPc, recordar, hecho, pend, planDe: plan, eventos, MENU, nuevoId: id });
})(typeof window !== "undefined" ? window : globalThis);
