/* Las órdenes de la 2.3: lugares guardados, recordatorios por lugar, el carro, «voy en camino», el resumen para salir, ojos, intérprete y mapas sin internet. */
(function (G) {
  "use strict";
  const Jv = G.Jv, di = (rx, fn) => Jv.antes(Jv.R(rx), fn), may = (s) => s ? s[0].toUpperCase() + s.slice(1) : s;
  const mapa = (d) => d.ajustes.mapa = d.ajustes.mapa || {}, favs = (d) => mapa(d).fav = mapa(d).fav || {};
  /** «a la casa», «mi casa» y «casa» son el mismo lugar. */
  const sitio = (t) => Jv.norm(t).replace(/^(?:(?:a|al|de|del|en|la|el|mi|mis|nuestra|nuestro)\s+)+/, "").replace(/^(?:hogar|apartamento|apto)$/, "casa").trim();
  const con = (k) => ({ casa: "tu casa", trabajo: "el trabajo", colegio: "el colegio", oficina: "la oficina", escuela: "la escuela", universidad: "la universidad", finca: "la finca", iglesia: "la iglesia" })[k] || k;
  const favorito = (m, t) => ((m || {}).fav || {})[sitio(t)] || null;
  const PROPIOS = "casa|apartamento|apto|hogar|trabajo|oficina|colegio|escuela|institucion|universidad|finca|gimnasio|iglesia|taller|negocio|consultorio|parqueadero";
  const aqui = async (c) => { const u = await c.nat("ubicacion"); return [u.lon, u.lat]; };
  const trae = async (c, url, x) => { const r = await c.nat("http", Object.assign({ url, espera: 20 }, x)); if (r.status !== 200) throw new Error("El servicio de mapas no responde ahora."); return JSON.parse(r.text); };
  /** Busca un lugar por su nombre o dirección, cerca de la persona. */
  async function geo(c, q) { const p = await aqui(c).catch(() => null), g = Jv.gps; let l = []; for (const u of [g.urlBusca(q, p), g.urlBusca2(q, p)]) { try { l = g.leerBusca(await trae(c, u), p); } catch (e) { continue; } if (p) { const a = l.filter((x) => x.d < 120000); if (a.length) l = a.sort((x, y) => (Jv.parecido(q, y.n) >= .8) - (Jv.parecido(q, x.n) >= .8)); } if (l.length) return l[0]; } return null; }

  // ------------------------------------------------------------------ mis lugares
  const guarda = async (c, nombre, p, dir) => { const k = sitio(nombre); if (!k || k.length > 40) return "¿Con qué nombre lo guardo?"; favs(c.d)[k] = p; await c.guardar(); return `Guardé ${con(k)}${dir ? ": " + dir : " aquí, donde estás"}. Ya puedes decir «llévame ${k === "casa" ? "a casa" : "a " + con(k)}».`.replace(" a el ", " al "); };
  di(`(?:esta|este|aqui)(?: lugar| sitio)? (?:es|queda|esta) (?:mi |la |el |nuestra )?(${PROPIOS})`, async (c, m, g) => guarda(c, g(1), await aqui(c)));
  di("(?:guarda|marca|recuerda|anota) (?:este (?:lugar|sitio|punto)|esta (?:ubicacion|direccion)|donde estoy|aqui) (?:como|con el nombre(?: de)?) (.+)", async (c, m, g) => guarda(c, g(1), await aqui(c)));
  const conDir = async (c, n, q) => { const x = await geo(c, q); return x ? guarda(c, n, x.p, `${x.n}${x.dir ? ", " + x.dir : ""}`) : `No encuentro «${q}» en el mapa. Cuando estés allá di «guarda este lugar como ${sitio(n)}».`; };
  di(`(?:mi |la |el )?(${PROPIOS}) (?:queda|esta|es) en (.+)`, (c, m, g) => conDir(c, g(1), g(2)));
  di(`(?:guarda|anota) (?:la direccion (?:de )?)?(?:mi |la |el |del? )?(${PROPIOS})(?: en|:)? (.+)`, (c, m, g) => /^como\b/.test(m[2]) ? null : conDir(c, g(1), g(2)));
  di("(?:cuales son |muestra(?:me)? |ver |dime )?(?:mis|los) lugares(?: guardados)?", async (c) => { const l = Object.keys(favs(c.d)); return l.length ? "Lugares guardados: " + l.join(", ") + "." : "No tienes lugares guardados. Cuando estés en uno, di «esta es mi casa» o «guarda este lugar como el colegio»."; });
  di("(?:olvida|borra|quita|elimina) (?:el |mi )?lugar (?:de )?(.+)", async (c, m, g) => { const k = sitio(g(1)); if (!favs(c.d)[k]) return `No tengo guardado «${k}».`; delete favs(c.d)[k]; await c.guardar(); return `Olvidé ${con(k)}.`; });

  // ------------------------------------------------------------------ recordar al llegar o al salir
  const INF = /^(.+?)[,:]? (?:(?:que|para|de) )?((?:no |me )?[a-zñáéíóú]{2,}(?:ar|er|ir)(?:me|te|le|les|se)?(?:lo|la|los|las)?\b.*)$/i;
  /** «el colegio entregar las notas» → [lugar, tarea]. Si el lugar está guardado, no hay que adivinar. */
  function corta(d, t) { const n = Jv.norm(t); const k = Object.keys(((d.ajustes || {}).mapa || {}).fav || {}).sort((a, b) => b.length - a.length).find((x) => new RegExp("^(?:(?:la|el|mi|a|al|de|del) )*" + x.replace(/[^a-z0-9 ]/g, ".") + "\\b").test(n)); if (k) { const i = Jv.plano(t).indexOf(k) + k.length, q = t.slice(i).replace(/^[\s,:]+(?:(?:que|para|de)\s+)?/i, "").trim(); if (q) return [k, q]; } const c = /^(.+?)[,:] *(?:(?:que|para|de) )?(.+)$/.exec(t); if (c) return [c[1], c[2]]; const m = INF.exec(t); return m ? [m[1], m[2]] : null; }
  async function enLugar(c, lugar, tarea, sale) {
    lugar = lugar.trim(); let p = favorito(mapa(c.d), lugar), n = con(sitio(lugar)); if (!p) { if (new RegExp(`^(?:${PROPIOS})$`).test(sitio(lugar))) return `Todavía no sé dónde queda ${con(sitio(lugar))}. Cuando estés allá di «guarda este lugar como ${sitio(lugar)}».`; const x = await geo(c, lugar.replace(/^(?:al?|del?) /i, "")); if (!x) return `No encuentro «${lugar}» en el mapa.`; p = x.p; n = x.n + (x.dir ? ` (${x.dir})` : ""); }
    const u = await aqui(c).catch(() => null), dentro = !!u && Jv.gps.dist(u, p) < 150; tarea = may(tarea.trim()); await c.nat("lugar", { haz: "poner", id: "g" + Jv.nuevoId(), texto: tarea, lugar: n, lat: p[1], lon: p[0], radio: 150, sale: !!sale, dentro });
    return `Cuando ${sale ? "salgas de" : "llegues a"} ${n} te recuerdo: ${tarea}.${dentro !== !!sale ? (sale ? "" : " Como ya estás ahí, será la próxima vez que llegues.") : ""} Puede tardar unos minutos en notarlo.`.replace(" a el ", " al ").replace(" de el ", " del ");
  }
  di("(?:recuerdame|avisame|acuerdame|dime) (?:cuando|al|apenas|en cuanto) (llegue|llegar|este|salga|salir)(?: yo)?(?: (?:al|a|del|de|en))? (.+)", (c, m, g) => { const q = corta(c.d, g(2)); return q ? enLugar(c, q[0], q[1], /^sal/.test(m[1])) : "¿Qué te recuerdo? Por ejemplo: «cuando llegue al colegio, recuérdame entregar las notas»."; });
  di("(?:cuando|al|apenas|en cuanto) (llegue|llegar|este|salga|salir)(?: yo)?(?: (?:al|a|del|de|en))? (.+?),? (?:recuerdame|avisame|acuerdame|dime)(?: (?:que|de))? (.+)", (c, m, g) => enLugar(c, g(2).replace(/,$/, ""), g(3), /^sal/.test(m[1])));
  di("(?:recuerdame|avisame|acuerdame)(?: (?:que|de))? (.+?) (?:cuando|al|apenas|en cuanto) (llegue|llegar|salga|salir) (?:a|al|de|del) (.+)", (c, m, g) => enLugar(c, g(3), g(1), /^sal/.test(m[2])));
  const lista = async (c) => (await c.nat("lugar", { haz: "ver" })).filter((x) => x.id !== "salida");
  di("(?:(?:cuales son |ver |muestra(?:me)? )?(?:mis |los )?recordatorios (?:por|de|en) (?:lugar|lugares|sitio|ubicacion))", async (c) => { const l = await lista(c); return l.length ? l.map((x) => `${x.sale ? "Al salir de" : "Al llegar a"} ${x.lugar}: ${x.texto}`).join("\n") : "No tienes recordatorios por lugar."; });
  di("(?:quita|borra|cancela|olvida) (?:el |los |todos los )?recordatorios? (?:por lugar|de lugar|del lugar|al llegar|al salir|cuando llegue|cuando salga)(?: (?:a|al|de|del) (.+))?", async (c, m, g) => { const l = await lista(c); if (!l.length) return "No tienes recordatorios por lugar."; const q = g(1), r = q ? l.filter((x) => Jv.norm(x.lugar + " " + x.texto).includes(sitio(q))) : l; if (!r.length) return `No hay uno de ${q}.`; for (const x of r) await c.nat("lugar", { haz: "quitar", id: x.id }); return r.length > 1 ? `Quité ${r.length} recordatorios por lugar.` : `Quité «${r[0].texto}».`; });

  // ------------------------------------------------------------------ el carro
  const VE = "(carro|moto|bici|bicicleta|coche|camioneta)";
  di(`(?:aqui (?:deje|dejo|parquee|parqueo|quedo|queda|estacione)|(?:deje|parquee|estacione)|recuerda (?:donde|que aqui) (?:deje|dejo|parquee|parqueo|estacione)|guarda donde (?:deje|parquee|quedo|dejo))(?: (?:el|la|mi) ${VE})(?: (?:aqui|aca))?(?: (?:en|por) (.+))?`, async (c, m, g) => { const p = await aqui(c); mapa(c.d).carro = { p, t: c.ahora.getTime(), nota: g(2), que: m[1] || "carro" }; await c.guardar(); return `Listo, recuerdo dónde quedó ${/^(?:moto|bici|camio)/.test(m[1]) ? "la" : "el"} ${m[1]}${g(2) ? ": " + g(2) : ""}.`; });
  di(`(?:donde (?:deje|esta|quedo|parquee|estacione)|(?:encuentra|busca)(?:me)?|llevame (?:a|al|hasta)|como llego (?:a|al|hasta)) (?:a )?(?:el |la |mi )?${VE}`, async (c, m) => { const k = mapa(c.d).carro; if (!k) return `No sé dónde quedó. Al parquear di «aquí dejé ${/^(?:moto|bici|camio)/.test(m[1]) ? "la" : "el"} ${m[1]}», o enciende el modo conductor y lo guardo solo.`; const u = await aqui(c).catch(() => null), h = Math.round((c.ahora - k.t) / 6e4), cu = h < 2 ? "hace un momento" : h < 60 ? `hace ${h} minutos` : h < 1440 ? `hace ${Math.round(h / 60)} h` : `hace ${Math.round(h / 1440)} días`; return { hacer: "alCarro", p: k.p, texto: `Lo dejaste ${cu}${u ? `, a ${Jv.gps.metros(Jv.gps.dist(u, k.p))}` : ""}${k.nota ? `. Anotaste: ${k.nota}` : ""}.` }; });
  di("(activa|enciende|pon|entra en|inicia|quita|apaga|desactiva|sal del?|termina) (?:el )?modo (?:conductor|carro|manejo|conduccion|viaje)", async (c, m) => ({ hacer: "conductor", on: !/^(?:quita|apaga|des|sal|term)/.test(m[1]) }));
  di("(?:voy (?:a manejar|manejando|conduciendo)|estoy (?:manejando|conduciendo))", async () => ({ hacer: "conductor", on: true }));

  // ------------------------------------------------------------------ llamadas
  di("(contesta|contestale|responde la llamada|acepta la llamada|rechaza|rechazala|no contestes|cuelga|cuelgale|termina la llamada)(?: la llamada)?", async (c, m) => { const k = /^(?:cuelga|termina)/.test(m[1]) ? "cuelga" : /^(?:rech|no)/.test(m[1]) ? "rechaza" : "contesta"; await c.nat("llamada", { haz: k }); return { cuelga: "Colgué.", rechaza: "Rechacé la llamada.", contesta: "" }[k]; });

  // ------------------------------------------------------------------ «voy en camino»
  const PAR = /^(?:mi )?(espos[oa]|novi[oa]|pareja|mama|papa|herman[oa]|hij[oa]|jef[ea]|suegr[oa]|ti[oa]|abuel[oa]|prim[oa]|marido|mujer|rector[a]?)$/;
  /** «mi esposa» → el nombre que Jarvis sabe por la memoria, si no está así en los contactos. */
  async function quienEs(c, q) { const t = Jv.norm(q), m = PAR.exec(t); if (!m) return q; const l = await c.nat("contactos", {}); if (Jv.mejores(m[1], l, (x) => x.nombre).length) return m[1]; for (const x of c.d.memoria || []) { const r = new RegExp("\\b" + m[1] + "\\b[^.]*?(?:se llama|es|,)\\s+([A-ZÁÉÍÓÚÑ][\\wáéíóúñ]+(?: [A-ZÁÉÍÓÚÑ][\\wáéíóúñ]+)?)").exec(x.t.replace(/Mamá|mamá/g, "mama").replace(/Papá|papá/g, "papa")); if (r) return r[1]; } return m[1]; }
  function llegada(c) { const v = (Jv.nuevo || {}).mapa, s = v && v._E && v._E.v && v._E.sig && !v._E.sim ? v._E.sig.seg : 0; if (!s) return ""; const h = new Date(c.ahora.getTime() + s * 1000); return Jv.hora12(Jv.dos(h.getHours()) + ":" + Jv.dos(h.getMinutes())); }
  di("(?:avisa(?:le)?|dile|escribe(?:le)?|manda(?:le)?(?: un mensaje)?|cuentale|comparte(?:le)?) (?:a )?(.+?) (?:que )?(?:ya )?(?:voy (?:en camino|para alla|llegando|saliendo)|(?:a que hora|cuando) llego|(?:mi|la) hora de llegada|voy)", async (c, m, g) => {
    if (c.directo) return null; const q = await quienEs(c, g(1)), h = llegada(c), t = (/saliendo/.test(m[0]) ? "Ya voy saliendo." : /llegando/.test(m[0]) ? "Ya voy llegando." : "Voy en camino.") + (h ? ` Llego más o menos a las ${h}` : ""); let l = []; try { l = Jv.mejores(q, (await c.nat("notis")).filter((n) => n.chat && n.resp), (n) => n.de); } catch (e) { /* sin permiso: por WhatsApp */ }
    if (l.length) return { confirma: `Le escribo a ${l[0].de} por ${l[0].app}: «${t}» ¿Lo envío?`, si: async () => { await c.nat("responderNoti", { id: l[0].id, texto: t }); return `Enviado a ${l[0].de}.`; } }; const r = await Jv.orden(`escríbele a ${q} por whatsapp que ${t}`, Object.assign({}, c, { directo: 1 })); return r + (h || !/^Listo/.test(r) ? "" : " Con una ruta en marcha le agrego la hora de llegada.");
  });

  // ------------------------------------------------------------------ el resumen para salir
  async function resumen(c) {
    const d = c.d, f = favs(d), hoy = Jv.iso(c.ahora), ya = Jv.dos(c.ahora.getHours()) + ":" + Jv.dos(c.ahora.getMinutes()), o = [], p = await aqui(c).catch(() => f.casa || null); let va = 0;
    const cl = p ? trae(c, `https://api.open-meteo.com/v1/forecast?latitude=${p[1].toFixed(2)}&longitude=${p[0].toFixed(2)}&current=temperature_2m&daily=temperature_2m_max,precipitation_probability_max&forecast_days=1&timezone=auto`).then((w) => { const ll = w.daily.precipitation_probability_max[0]; return `Hay ${Math.round(w.current.temperature_2m)} grados y llegará a ${Math.round(w.daily.temperature_2m_max[0])}${ll >= 50 ? `; ${ll} % de probabilidad de lluvia: lleva sombrilla` : ", sin mucha lluvia"}.`; }, () => "") : "";
    const k = ["colegio", "trabajo", "oficina", "escuela", "institucion", "universidad"].find((x) => f[x]), rt = p && k && Jv.gps.dist(p, f[k]) > 400 ? trae(c, Jv.gps.urlRuta(p, f[k], (d.ajustes.mapa || {}).modo || "carro")).then((j) => Jv.gps.leerRuta(j)[0], () => null) : null;
    const cs = Jv.aula.clases(d, c.ahora.getDay()).filter((x) => x.fin > ya), ev = await Jv.eventos(c, hoy, true).catch(() => []), t = await cl, r = await rt; if (t) o.push(t); if (r) { va = r.seg; o.push(`Hasta ${con(k)} son ${Jv.gps.minutos(r.seg)}${r.por ? " por " + r.por : ""}, sin contar el tráfico.`); }
    if (cs.length) { const x = cs[0], m = (Jv.deIso(hoy, x.ini) - c.ahora) / 1000; o.push(`${x.ini > ya ? `Tu ${cs.length === Jv.aula.clases(d, c.ahora.getDay()).length ? "primera" : "próxima"} clase es a las ${Jv.hora12(x.ini)}` : `Ya empezó la clase de las ${Jv.hora12(x.ini)}`}, con ${x.curso}${x.materia ? " de " + x.materia : ""}.${va && m > 0 && m < va * 1.25 ? " Vas justo de tiempo." : ""}`); }
    const e = ev.filter((x) => !x.todo && x.a > c.ahora.getTime()).slice(0, 2); if (e.length) o.push("En el calendario: " + e.map((x) => { const q = new Date(x.a); return `${x.titulo} a las ${Jv.hora12(Jv.dos(q.getHours()) + ":" + Jv.dos(q.getMinutes()))}`; }).join("; ") + "."); const n = (d.notas || []).filter((x) => !x.hecho && x.fecha && x.fecha <= hoy); if (n.length) o.push(`${n.length === 1 ? "Un pendiente" : n.length + " pendientes"} para hoy: ${n.slice(0, 3).map((x) => x.texto).join("; ")}.`);
    return (c.ahora.getHours() < 12 ? "Buenos días" : c.ahora.getHours() < 19 ? "Buenas tardes" : "Buenas noches") + (d.ajustes.nombre ? ", " + d.ajustes.nombre : "") + ". " + (o.join(" ") || "Hoy no tienes nada anotado.");
  }
  di("(?:(?:dame |dime )?(?:el |mi )?resumen (?:del dia|de hoy|para salir|de la manana)|(?:ya )?(?:voy saliendo|voy de salida|me voy|ya salgo|salgo)(?: (?:de la casa|para el (?:colegio|trabajo)|al (?:colegio|trabajo)))?|que necesito saber (?:hoy|antes de salir))", (c) => resumen(c));

  // ------------------------------------------------------------------ ojos, intérprete y mapas
  di("(?:(?:abre|activa|enciende|prende|usa) (?:los |tus )?ojos(?: en vivo)?|(?:mira|ve) (?:esto )?(?:conmigo|por la camara|con la camara|en vivo)|(?:abre|activa|enciende|prende) (?:la )?camara (?:en vivo|y (?:mira|conversemos|hablemos).*)|te (?:muestro|voy a mostrar) (?:algo|esto)|que (?:ves|estas viendo)(?: (?:por|con|en) la camara)?)", async () => ({ hacer: "ojos" }));
  di("(?:cierra|apaga|quita) (?:los ojos|la camara)", async () => ({ hacer: "ojosNo" }));
  const LEN = { ingles: "inglés", frances: "francés", portugues: "portugués", italiano: "italiano", aleman: "alemán", chino: "chino mandarín", mandarin: "chino mandarín", japones: "japonés", coreano: "coreano", ruso: "ruso", arabe: "árabe", hindi: "hindi", turco: "turco", holandes: "neerlandés", catalan: "catalán", espanol: "español" }, LS = Object.keys(LEN).join("|");
  di(`(?:(?:se |haz de |activa (?:el )?|abre (?:el )?|modo |pon (?:el )?(?:modo )?|quiero un )*interprete|traduce(?:nos|me)? (?:la conversacion|en vivo|entre|una conversacion)|ayudame a hablar)(?: (?:de|en|con|entre|a|y|al|la|conversacion|alguien que habla|el))* ?(${LS})?(?: (?:y|a|al|con|e) (?:el )?(${LS}))?`, async (c, m) => { const a = LEN[m[1]], b = LEN[m[2]]; const o = [a, b].filter((x) => x && x !== "español"); return o.length ? { hacer: "interprete", a: o.length > 1 ? o[1] : "español", b: o[0] } : "¿Con qué idioma? Por ejemplo: «intérprete de inglés»."; });
  di("(?:descarga|baja|guarda)(?:me)? (?:el |los )?(?:(?:mapa|mapas) (?:de |del )?)(.+?)(?: (?:sin internet|en el celular|para usarlo? sin internet))?", async (c, m, g) => ({ hacer: "ciudad", q: /^(?:esta zona|aqui|donde estoy|esta ciudad|mi zona)$/.test(m[1]) ? "" : g(1) }));
  di("(?:descarga|baja) (?:a )?(.+?) (?:para usarl[ao] )?sin internet", async (c, m, g) => ({ hacer: "ciudad", q: /^(?:esta zona|aqui|esta ciudad)$/.test(m[1]) ? "" : g(1) }));
  di("descarga (cali|bogota|medellin|barranquilla|cartagena|bucaramanga|cucuta|pereira|manizales|armenia|ibague|pasto|popayan|neiva|villavicencio|santa marta|monteria|sincelejo|valledupar|tunja|palmira|buenaventura|tulua|buga|jamundi|yumbo|cartago|riohacha|quibdo|florencia|yopal|arauca|leticia|san andres)", async (c, m, g) => ({ hacer: "ciudad", q: g(1) }));

  Jv.MENU.push("guarda este lugar como <nombre>", "cuando llegue a <lugar> recuérdame <qué>", "mis recordatorios por lugar", "aquí dejé el carro", "¿dónde dejé el carro?", "activa el modo conductor", "avísale a <persona> que voy en camino", "resumen para salir", "abre los ojos", "intérprete de <idioma>", "descarga el mapa de <ciudad>");
  Object.assign(Jv, { sitio, favorito, resumen, quienEs, lugarTxt: con });
})(typeof window !== "undefined" ? window : globalThis);
/* 2.5: calificar con la cámara y manejar otras aplicaciones. */
(function (G) {
  "use strict";
  const Jv = G.Jv, di = (rx, fn) => Jv.antes(Jv.R(rx), fn);
  di("(?:califica(?:r)?|revisa(?:r)?|lee(?:r)?|escanea(?:r)?)(?: con la camara)? (?:las |los |unas |unos )?(?:hojas(?: de (?:respuestas?|burbujas))?|examenes|evaluaciones|quices|quizzes|pruebas)(?: (?:con la camara|de .+))?", async () => ({ hacer: "calificar" }));
  di("(?:quiero |vamos a |ayudame a )?(?:calificar con la camara|calificar(?: (?:las hojas|los examenes))?)", async () => ({ hacer: "calificar" }));
  di("(?:crea|haz|hazme|prepara|nueva)(?:me)? (?:una |la |unas |las )?(?:evaluacion|hojas? de respuestas?|evaluacion con hojas?)(?: (?:con|de) (?:hojas?|respuestas?|burbujas).*)?", async () => ({ hacer: "evaluacion" }));
  di("(?:maneja|usa|entra (?:a|en)|metete (?:a|en)) (?:la app (?:de )?|la aplicacion (?:de )?)?(.+?) (?:y|para|:) (.+)", async (c, m, g) => /^(?:mi|el|la|los|tu) (?:pc|computador|voz|camara|celular)\b/.test(m[1]) ? null : Jv.encargo ? Jv.encargo(g(1), g(2)) : null);
  Jv.MENU.push("califica los exámenes con la cámara", "nueva evaluación", "usa <aplicación> para <tarea>");
})(typeof window !== "undefined" ? window : globalThis);
