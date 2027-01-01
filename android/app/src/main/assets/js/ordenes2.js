/* Las órdenes de la 2.0. Van antes que las de siempre; si una no es suya devuelve null y sigue la búsqueda.
   Lo que necesita la pantalla se devuelve como {hacer, …}; lo que no tiene vuelta atrás, como {confirma, si}. */
(function (G) {
  "use strict";
  const Jv = G.Jv, di = (rx, fn) => Jv.antes(Jv.R(rx), fn), may = (s) => s ? s[0].toUpperCase() + s.slice(1) : s;
  const hora = (t) => { const d = new Date(t); return Jv.hora12(Jv.dos(d.getHours()) + ":" + Jv.dos(d.getMinutes())); };
  const CEL = "(?: (?:del|de mi|el|en el|a mi|al) (?:celular|telefono))?";

  // ------------------------------------------------------------------ mensajes y notificaciones
  const notis = async (c, quien, chat) => { let l = await c.nat("notis"); if (chat) l = l.filter((n) => n.chat); if (!quien) return l; const r = Jv.mejores(quien, l, (n) => n.de); if (r.length) return r; const q = Jv.norm(quien); return l.filter((n) => Jv.norm(n.app).includes(q)); };
  const lee = (l, max) => { const g = []; l.forEach((n) => { const x = g.find((y) => y.de === n.de && y.app === n.app); if (x) x.t.unshift(n.texto); else g.push({ de: n.de, app: n.app, t: [n.texto] }); }); return g.slice(0, max || 6).map((x) => `${x.de}, por ${x.app}: ${x.t.join(". ").slice(0, 300)}`).join("\n") + (g.length > (max || 6) ? `\nY ${g.length - (max || 6)} más.` : ""); };
  const leer = async (c, m, g) => { const q = g(1), chat = /mensajes?|whatsapps?|chats?|escribi|dijo|dice/.test(m[0]), l = await notis(c, q, chat); return l.length ? { texto: lee(l), ajeno: 1 } : q ? `No tengo mensajes recientes de ${q}.` : chat ? "No tienes mensajes nuevos." : "No tienes notificaciones."; };
  di("(?:lee(?:me|r)?|dime|muestra(?:me)?|revisa|que|cuales|tengo|hay)(?: (?:los|las|mis|son|tengo|hay))* (?:mensajes?|whatsapps?|notificaciones|chats?)(?: (?:nuevos?|nuevas?|tengo|hay|sin leer|pendientes|recientes))*(?: (?:de|del) (.+?))?" + CEL, leer);
  di("(?:que|quien|quienes) (?:me |te )?(?:escribio|escribieron|ha escrito|han escrito|mando|dijo|dice)(?: (?:al? )?(.+?))?", async (c, m, g) => /\b(?:pantalla|correo|aqui|esto|foto|hoja|tablero|pc|computador)\b/.test(m[1] || "") ? null : /\bhoy\b/.test(m[1] || "") ? leer(c, m, () => "") : leer(c, m, g));
  di("(?:que me llego|que llego|novedades)(?: al (?:celular|telefono))?", leer);
  di("(?:responde(?:le|les)?|contesta(?:le|les)?) (?:al? (?:la |el )?(.+?) )?(?:que (?:diga )?|diciendo(?:le)?(?: que)? )(.+)", async (c, m, g) => {
    if (/\bcorreo\b/.test(m[0])) return null;
    const q = g(1), l = (await notis(c, q, true)).filter((n) => n.resp);
    if (!l.length) return q ? `No tengo un mensaje reciente de ${q} que pueda responder.` : "No hay un mensaje reciente que pueda responder.";
    const n = l[0], varios = [...new Set(l.map((x) => x.de))];
    if (q && varios.length > 1 && Jv.norm(varios[0]) !== Jv.norm(q)) return `Tengo mensajes de ${varios.slice(0, 4).join(", ")}. ¿A cuál? Dilo con el nombre completo.`;
    const t = may(g(2, true));
    return { confirma: `Le respondo a ${n.de} por ${n.app}: «${t}». ¿Lo envío?`, si: async () => { await c.nat("responderNoti", { id: n.id, texto: t }); return `Enviado a ${n.de}.`; } };
  });
  di("(?:(?:que|como) le (?:respondo|contesto) a (.+)|(?:propon(?:me)?|sugiere(?:me)?|dame|redacta(?:me)?) (?:una |unas )?respuestas? (?:para|a) (.+))", async (c, m, g) => {
    const q = g(1) || g(2); if (/^(?:esto|eso|este|ese)\b/.test(Jv.norm(q))) return null;
    const l = (await notis(c, q, true)).filter((n) => n.resp); return l.length ? { hacer: "proponer", n: l[0] } : `No tengo un mensaje reciente de ${q}.`;
  });

  // ------------------------------------------------------------------ pantalla y fotos
  di("(?:toma(?:me)?|haz(?:me)?|saca(?:me)?|guarda) (?:una? )?(?:captura|pantallazo)(?: de (?:la )?pantalla)?", async () => ({ hacer: "captura" }));
  di("(?:que (?:hay|ves|dice|sale|aparece) (?:en )?(?:mi |la )?pantalla|(?:mira|lee|revisa|resume|traduce|explica(?:me)?|analiza) (?:lo que (?:hay en|dice) )?(?:mi |la |esta )?pantalla(?: (?:y|para) (.+))?|(?:explica(?:me)?|ayudame con|que es) (?:lo que|esto que) estoy viendo)", async (c, m, g) => ({ hacer: "mirar", pregunta: /^lee/.test(m[0].trim()) ? "Lee el texto principal que hay en la pantalla." : /resume/.test(m[0]) ? "Resume lo que hay en la pantalla." : /traduce/.test(m[0]) ? "Traduce al español lo que hay en la pantalla." : g(1) ? may(g(1)) : "" }));

  // ------------------------------------------------------------------ conversación en vivo y siempre despierto
  di("(?:hablemos|conversemos|charlemos|platiquemos|(?:activa|abre|inicia|empieza|entra en|modo)(?: (?:el|la|modo))* (?:conversacion )?(?:en vivo|conversacion))(?: (?:en vivo|un rato))?", async () => ({ hacer: "vivo" }));
  di("(?:termina|cierra|sal de|para|apaga) (?:la |el )?(?:conversacion|modo)(?: en vivo)?", async () => ({ hacer: "finVivo" }));
  di("(?:descansa|duermete|reposa|modo reposo|deja de (?:oir|escuchar|oirme|escucharme)|no me escuches)", async (c) => { await c.nat("reposo", { on: true }); return "Descanso. Toca la burbuja o el aviso cuando me necesites."; });
  di("(?:despierta|despiertate|vuelve a (?:oir|escuchar|oirme|escucharme)|sal del reposo)", async (c) => { await c.nat("reposo", { on: false }); return "Aquí estoy."; });
  di("(activa|enciende|pon|muestra|prende|quita|apaga|oculta|desactiva|esconde) (?:la )?burbuja", async (c, m) => { const on = !/^(?:quita|apaga|oculta|des|esc)/.test(m[1]); await c.nat("despierto", { burbuja: on }); return on ? "Burbuja lista: sal de Jarvis y la verás encima de tus aplicaciones." : "Burbuja apagada."; });
  di("(?:busca|hay|revisa(?: si hay)?) (?:una |alguna )?(?:actualizacion(?:es)?|version nueva|nueva version)(?: de jarvis)?", async () => ({ hacer: "actualiza", dime: 1 }));

  // ------------------------------------------------------------------ música
  di("(?:que (?:cancion|tema|musica) (?:es (?:esta|esa)|esta sonando|suena|es)|que (?:esta sonando|suena)|como se llama (?:esta|esa) cancion|quien canta(?: (?:esto|esta|esta cancion))?)", async (c) => { const s = await c.nat("sonando"); return s.hay ? `${s.sonando ? "Suena" : "Está en pausa"} «${s.titulo}»${s.artista ? ", de " + s.artista : ""}.` : "No hay nada sonando."; });
  const APPS = { spotify: "com.spotify.music", "youtube music": "com.google.android.apps.youtube.music" };
  const pon = async (c, q, donde) => {
    if (donde === "youtube") {
      let id = ""; try { const r = await c.nat("http", { url: "https://www.youtube.com/results?hl=es&search_query=" + encodeURIComponent(q), headers: { "Accept-Language": "es", Cookie: "CONSENT=YES+1" } }); id = (/"videoRenderer":\{"videoId":"([\w-]{11})"/.exec(r.text) || [])[1] || ""; } catch (e) { /* se abre la búsqueda */ }
      await c.nat("abrirUrl", { url: id ? "https://www.youtube.com/watch?v=" + id : "https://www.youtube.com/results?search_query=" + encodeURIComponent(q) }); return id ? `Pongo ${q} en YouTube.` : `Busco ${q} en YouTube.`;
    }
    const ap = await c.nat("apps"), hay = (k) => ap.some((a) => a.paquete === APPS[k]), k = donde && hay(donde) ? donde : donde ? "" : c.d.ajustes.musica && hay(c.d.ajustes.musica) ? c.d.ajustes.musica : Object.keys(APPS).find(hay) || "";
    if (!k) return donde ? `No tienes ${donde === "spotify" ? "Spotify" : "YouTube Music"} en este celular.` : pon(c, q, "youtube");
    try { await c.nat("ponerMusica", { q, paquete: APPS[k] }); } catch (e) { await c.nat("abrirUrl", { url: k === "spotify" ? "https://open.spotify.com/search/" + encodeURIComponent(q) : "https://music.youtube.com/search?q=" + encodeURIComponent(q) }); }
    return `Pongo ${q} en ${k === "spotify" ? "Spotify" : "YouTube Music"}.`;
  };
  di("(?:pon(?:me)?|reproduce|coloca|quiero (?:oir|escuchar|ver)) (.+?) en (spotify|youtube music|youtube)", (c, m, g) => pon(c, g(1).replace(/^(?:la |una )?(?:m[uú]sica|canci[oó]n|canciones)(?: de)? /i, ""), m[2]));
  di("(?:pon(?:me)?|reproduce|coloca|quiero (?:oir|escuchar)) (?:(?:la |una |un |algo de |unas )?(?:musica|cancion(?:es)?|album|playlist|lista|vallenatos?)(?: de| del| para)?) ?(.+)", (c, m, g) => pon(c, /vallenato/.test(m[0]) && !/vallenato/.test(m[1]) ? "vallenato " + g(1) : g(1)));
  di("(?:pon(?:me)?|coloca) (?:algo de )?musica", async (c) => { await c.nat("musica", { tecla: "sigue" }); return "Sigue la música."; });
  di("reproduce (.+)", (c, m, g) => /^(?:la )?(?:musica|cancion)$/.test(m[1]) ? null : pon(c, g(1)));

  // ------------------------------------------------------------------ el teléfono
  di("(?:(sube|baja|aumenta|reduce|disminuye|pon|ajusta|cambia) (?:el |al maximo el |un poco el )?brillo(?: de la pantalla)?(?: (?:al?|en) (\\d{1,3})(?: por ciento)?| al (maximo|minimo)| en (automatico))?" + CEL + "|brillo (?:al? )?(?:(\\d{1,3})(?: por ciento)?|(maximo|minimo|automatico)))", async (c, m) => {
    const pal = m[3] || m[6] || (/al maximo/.test(m[0]) ? "maximo" : ""), n = m[2] || m[5];
    const r = await c.nat("brillo", m[4] || pal === "automatico" ? { auto: true } : pal ? { a: pal === "maximo" ? 100 : 2 } : n ? { a: Math.min(100, +n) } : { mas: /^(?:baja|reduce|dis)/.test(m[1] || "") ? -20 : 20 });
    return r.auto ? "Brillo automático." : `Brillo al ${r.a} %.`;
  });
  di("(?:bloquea|apaga) (?:la pantalla|el celular|el telefono|mi celular|mi telefono)(?: del celular)?", async (c, m) => { if (/^\s*(?:jarvis )?apaga el|apaga mi/.test(m[0])) return "No puedo apagar el celular del todo, pero sí bloquearlo: di «bloquea el celular»."; await c.nat("bloquear"); return ""; });
  di("(activa|pon|enciende|prende|desactiva|quita|apaga) (?:el )?(?:modo )?no molestar", async (c, m) => { const on = !/^(?:des|quita|apaga)/.test(m[1]); await c.nat("sonido", { modo: on ? "nomolestar" : "molestar" }); return on ? "No molestar encendido." : "No molestar apagado."; });
  di("(?:pon(?:me)?|deja|activa) (?:el (?:celular|telefono|modo) )?(?:en |modo )?(silencio|vibracion|vibrador|vibrar|sonido|timbre)(?: (?:el|al) (?:celular|telefono))?", async (c, m) => { const k = /silencio/.test(m[1]) ? "silencio" : /vibra/.test(m[1]) ? "vibrar" : "sonido"; await c.nat("sonido", { modo: k }); return { silencio: "Celular en silencio. Las alarmas siguen sonando.", vibrar: "Celular en vibración.", sonido: "Celular con sonido." }[k]; });
  di("(?:prende|enciende|activa|apaga|desactiva|abre|conecta|quita|cambia)(?:me)? (?:el |los |la |al |las )?(wi ?fi|bluetooth|datos(?: moviles)?|ubicacion|gps|modo avion)" + CEL, async (c, m) => { const k = /wi/.test(m[1]) ? "wifi" : /blue/.test(m[1]) ? "bluetooth" : /datos/.test(m[1]) ? "datos" : /avion/.test(m[1]) ? "avion" : "ubicacion"; await c.nat("panelAjuste", { cual: k }); return "Android no deja que una aplicación lo cambie sola. Te abrí el interruptor: tócalo."; });
  di("(?:cierra|sal de|quita) (?:la app |la aplicacion |el |la )?(?:de )?(.+)", async (c, m, g) => { if (/\b(?:pc|computador|equipo|sesion|ventana|pestana|burbuja|panel)\b/.test(m[1]) || c.pcListo) return null; const r = Jv.mejores(g(1), await c.nat("apps"), (x) => x.nombre); if (!r.length) return null; await c.nat("inicio"); return `Salí de ${r[0].nombre}. Android no deja cerrarla del todo desde otra aplicación.`; });
  di("(?:ve|vamos|llevame|ir) (?:al? )?(?:la )?(?:inicio|pantalla (?:de inicio|principal))", async (c) => { await c.nat("inicio"); return ""; });

  // ------------------------------------------------------------------ alarmas que se repiten
  const DIA = { domingo: 0, lunes: 1, martes: 2, miercoles: 3, jueves: 4, viernes: 5, sabado: 6 };
  function dias(t) {
    t = Jv.norm(t); const o = Array(7).fill("0"), r = /(?:de )?(lunes|martes|miercoles|jueves|viernes|sabado|domingo)s? a (lunes|martes|miercoles|jueves|viernes|sabado|domingo)s?/.exec(t);
    if (/todos los dias|cada dia|diario|diaria/.test(t)) return "1111111";
    if (/entre semana|dias de semana|dias habiles/.test(t)) return "0111110"; if (/fines? de semana/.test(t)) return "1000001";
    if (r) { for (let i = DIA[r[1]], k = 0; k < 7; k++, i = (i + 1) % 7) { o[i] = "1"; if (i === DIA[r[2]]) break; } return o.join(""); }
    if (/\b(?:todos los|cada|los) (?:lunes|martes|miercoles|jueves|viernes|sabados?|domingos?)/.test(t)) Object.keys(DIA).forEach((d) => { if (new RegExp("\\b" + d + "s?\\b").test(t)) o[DIA[d]] = "1"; });
    return o.includes("1") ? o.join("") : "";
  }
  const CORTO = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
  const diasTxt = (x) => ({ 1111111: "todos los días", "0111110": "de lunes a viernes", 1000001: "sábados y domingos" })[x] || "los " + CORTO.filter((_, i) => x[i] === "1").map((d) => /s$/.test(d) ? d : d + "s").join(", ").replace(/, ([^,]*)$/, " y $1");
  const LIMPIA = /\b(?:todos los dias|cada dia|entre semana|dias de semana|los fines? de semana|(?:de )?(?:lunes|martes|miercoles|jueves|viernes|sabados?|domingos?) a (?:lunes|martes|miercoles|jueves|viernes|sabados?|domingos?)|(?:todos los|cada|los)(?: (?:y|lunes|martes|miercoles|jueves|viernes|sabados?|domingos?))+)\b/g;
  const corta = (orig, t) => { let o = orig; const q = []; let m; LIMPIA.lastIndex = 0; while ((m = LIMPIA.exec(t))) q.push([m.index, m.index + m[0].length]); q.reverse().forEach(([a, b]) => { o = o.slice(0, a) + " " + o.slice(b); }); return o.replace(/\s+/g, " ").trim(); };
  di("(?:pon(?:me)?|programa|activa|crea|despiertame)?(?: una| la)? ?(?:alarma)? ?(.+)", async (c, m, g) => {
    if (!/\balarma\b|despiertame/.test(m[0])) return null; const ds = dias(m[1]); if (!ds) { if (!/despiertame/.test(m[0])) return null; return Jv.orden("pon una alarma " + g(1), c); }
    const sin = corta(g(1), Jv.plano(g(1))), q = Jv.cuando(Jv.plano(sin), c.ahora); if (!q.hora) return "¿Para qué hora? Por ejemplo: «pon una alarma de lunes a viernes a las 5 de la mañana».";
    const a = { id: "a" + Jv.nuevoId(), h: q.hora, dias: ds, texto: may(Jv.sin(sin, q.cortes).replace(/^(?:para|de)\s+/i, "").trim()) || "Alarma" };
    const r = await c.nat("alarmaPropia", a); (c.d.alarmas = c.d.alarmas || []).push(a); await c.guardar(); return `Alarma ${diasTxt(ds)} a las ${Jv.hora12(q.hora)}.${r.aviso ? " " + r.aviso : ""}`;
  });
  di("(?:(?:que|cuales|mis|ver|muestra(?:me)?) (?:son )?(?:mis |las )?alarmas(?: tengo)?)", async (c) => { const l = c.d.alarmas || []; return l.length ? "Alarmas de Jarvis: " + l.map((a) => `${Jv.hora12(a.h)} ${diasTxt(a.dias)}${a.texto === "Alarma" ? "" : ", " + a.texto}`).join("; ") + ". Las de un solo día están en el reloj del celular." : "No tienes alarmas repetidas en Jarvis. Las de un solo día están en el reloj del celular."; });
  di("(?:quita|cancela|borra|elimina|apaga) (?:la |las |mi |mis |todas las )?alarmas?(?: (?:de|del|de las|que se repite[n]?) ?(.+))?", async (c, m, g) => {
    const l = c.d.alarmas || []; if (!l.length) return "No tienes alarmas repetidas en Jarvis. Las de un solo día se quitan en el reloj del celular.";
    const q = g(1) ? Jv.cuando("a las " + Jv.plano(g(1)).replace(/^a? ?las? /, ""), c.ahora).hora : "", x = l.length === 1 || /todas/.test(m[0]) ? l.slice() : l.filter((a) => q && (a.h === q || +a.h.slice(0, 2) % 12 === +q.slice(0, 2) % 12 && a.h.slice(3) === q.slice(3)));
    if (!x.length) return "¿Cuál? Tienes " + l.map((a) => `la de las ${Jv.hora12(a.h)} ${diasTxt(a.dias)}`).join(", ") + ".";
    for (const a of x) await c.nat("olvidar", { id: a.id }); c.d.alarmas = l.filter((a) => !x.includes(a)); await c.guardar(); return x.length > 1 ? "Alarmas quitadas." : `Quité la alarma de las ${Jv.hora12(x[0].h)}.`;
  });

  // ------------------------------------------------------------------ calendario
  di("(?:agenda(?:me)?|agendar|programa(?:me)?|crea(?:me)?|pon(?:me)?|anota(?:me)?) (?:en (?:el|mi) calendario )?(?:(?:una|un|la|el) )?((?:cita|reunion|evento|clase|entrega|examen|consulta|almuerzo|llamada|visita|izada|comite|consejo)\\b.+|.+ en (?:el|mi) calendario(?: .+)?)", (c, m, g) => agendar(c, g(1)));
  di("agenda(?:me)? (.+)", (c, m, g) => /^(?:de |para )?(?:hoy|manana)$/.test(m[1]) ? null : agendar(c, g(1)));
  async function agendar(c, orig) {
    orig = orig.replace(/\s+en (?:el|mi) calendario\b/i, ""); const q = Jv.cuando(Jv.plano(orig), c.ahora); if (!q.fecha && !q.hora) return "¿Para qué día y hora? Por ejemplo: «agéndame reunión de área el jueves a las 3».";
    let h = q.hora; if (q.ambigua && h && +h.slice(0, 2) >= 1 && +h.slice(0, 2) <= 5) h = Jv.dos(+h.slice(0, 2) + 12) + h.slice(2);
    const t = may(Jv.sin(orig, q.cortes).replace(/\s+(?:para|el|a)$/i, "").trim()) || "Cita", f = q.fecha || Jv.iso(c.ahora), a = h ? Jv.deIso(f, h).getTime() : Date.UTC(+f.slice(0, 4), +f.slice(5, 7) - 1, +f.slice(8)), dur = /reuni|consejo|comite/.test(Jv.norm(t)) ? 3600e3 : 3600e3;
    await c.nat("evento", { haz: "crear", titulo: t, a, b: a + (h ? dur : 864e5), todo: !h }); return `Agendado: ${t}, ${Jv.diaTxt(f, c.ahora)}${h ? " a las " + Jv.hora12(h) : ", todo el día"}. Te aviso 15 minutos antes.`.replace(h ? "" : / Te aviso.*/, "");
  }
  const citas = async (c, q) => { const l = (await c.nat("eventos", { desde: c.ahora.getTime() - 36e5, hasta: c.ahora.getTime() + 45 * 864e5 })).filter((e) => e.id); return Jv.mejores(q, l, (e) => e.titulo); };
  const cual = (c, e) => `«${e.titulo}», ${Jv.diaTxt(Jv.iso(new Date(e.a)), c.ahora)}${e.todo ? "" : " a las " + hora(e.a)}`;
  di("(?:borra|cancela|quita|elimina) (?:la |el |mi )?((?:cita|reunion|evento|clase|consulta|almuerzo|llamada|visita|entrega|examen)\\b.*)", async (c, m, g) => { const r = await citas(c, g(1).replace(/^(?:cita|evento) (?:de |del |con )?/i, "")); if (!r.length) return "No encuentro esa cita en los próximos 45 días."; const e = r[0]; return { confirma: `¿Borro ${cual(c, e)}?`, si: async () => { await c.nat("evento", { haz: "borrar", id: e.id }); return "Cita borrada."; } }; });
  di("(?:mueve|cambia|pasa|aplaza|corre|reprograma) (?:la |el |mi )?((?:cita|reunion|evento|clase|consulta|almuerzo|llamada|visita|entrega|examen)\\b.*?) (?:para|a|al) (.+)", async (c, m, g) => {
    const r = await citas(c, g(1).replace(/^(?:cita|evento) (?:de |del |con )?/i, "")); if (!r.length) return "No encuentro esa cita en los próximos 45 días."; const e = r[0], q = Jv.cuando("para " + Jv.plano(g(2)).replace(/^las? /, "las "), c.ahora); if (!q.fecha && !q.hora) return "¿Para cuándo la paso?";
    const v = new Date(e.a), h = q.hora || Jv.dos(v.getHours()) + ":" + Jv.dos(v.getMinutes()); let hh = h; if (q.ambigua && +h.slice(0, 2) <= 5) hh = Jv.dos(+h.slice(0, 2) + 12) + h.slice(2); const a = Jv.deIso(q.fecha || Jv.iso(v), hh).getTime();
    return { confirma: `Paso ${cual(c, e)} para ${Jv.diaTxt(Jv.iso(new Date(a)), c.ahora)} a las ${hora(a)}. ¿Sí?`, si: async () => { await c.nat("evento", { haz: "mover", id: e.id, a, b: a + (e.b - e.a) }); return "Cita cambiada."; } };
  });

  // ------------------------------------------------------------------ correo
  const cta = (c) => { if (!c.d.ajustes.correo) throw new Error("Primero conecta tu Gmail en Ajustes › Correo."); return c.d.ajustes.correo; };
  const nombre = (x) => x.replace(/<[^>]*>/, "").replace(/"/g, "").trim() || x.replace(/[<>]/g, "");
  Jv.mem = {};
  Jv.correo = { nombre, dir: (x) => (/<([^>]+)>/.exec(x) || [0, x])[1].trim() };
  di("(?:(?:revisa|mira|lee(?:me)?|abre|muestra(?:me)?) (?:mi |mis |el |los )?(?:correos?|gmail|bandeja)(?: (nuevos?|sin leer|no leidos))?|(?:tengo|hay|que) (?:correos?)(?: (nuevos?|sin leer|no leidos))?(?: tengo)?)", async (c, m) => { const nuevos = m[1] || m[2], l = await c.nat("correo", { haz: "ver", cuenta: cta(c), busca: nuevos ? "in:inbox is:unread" : "", n: 8 }); Jv.mem.correos = l; return l.length ? { hacer: "correos", l, texto: `${nuevos ? "Sin leer" : "Lo último"}:\n` + l.slice(0, 5).map((x, i) => `${i + 1}. ${nombre(x.de)}: ${x.asunto}`).join("\n"), ajeno: 1 } : nuevos ? "No tienes correos sin leer." : "Tu bandeja está vacía."; });
  di("(?:lee(?:me)?|abre|que dice) (?:el )?(?:correo )?(?:numero )?(\\d|primero|segundo|tercero|cuarto|quinto|ultimo)(?: correo)?", async (c, m) => { const l = Jv.mem.correos; if (!l || !l.length) return null; const i = { primero: 1, segundo: 2, tercero: 3, cuarto: 4, quinto: 5, ultimo: 1 }[m[1]] || +m[1]; return l[i - 1] ? { hacer: "correo", id: l[i - 1].id } : "Ese número no está en la lista."; });
  di("(?:busca(?:me)?|lee(?:me)?|abre|que dice) (?:el |los |un )?(?:ultimo )?correos? (?:de|del|sobre|que diga[n]?) (.+)", async (c, m, g) => { const l = await c.nat("correo", { haz: "ver", cuenta: cta(c), busca: g(1).replace(/["{}()]/g, " "), n: 6 }); Jv.mem.correos = l; return !l.length ? `No encuentro correos de ${g(1)}.` : l.length === 1 || /^\s*(?:jarvis )?(?:lee|abre|que)/.test(m[0]) ? { hacer: "correo", id: l[0].id } : { hacer: "correos", l, texto: l.slice(0, 5).map((x, i) => `${i + 1}. ${nombre(x.de)}: ${x.asunto}`).join("\n"), ajeno: 1 }; });
  di("(?:envia(?:le)?|manda(?:le)?|escribe(?:le)?|redacta(?:le)?) un correo (?:al? |para )(.+?) (?:que (?:diga )?|diciendo(?:le)?(?: que)? |sobre |para )(.+)", async (c, m, g) => { cta(c); return { hacer: "redactar", para: g(1), idea: g(2, true) }; });
  di("(?:responde(?:le)?|contesta(?:le)?) (?:el |ese |este )?correo(?: (?:que (?:diga )?|diciendo(?:le)?(?: que)? )?(.+))?", async (c, m, g) => Jv.mem.correo ? { hacer: "redactar", resp: Jv.mem.correo, idea: g(1) } : "Primero abre el correo: di «lee el correo 1».");

  // ------------------------------------------------------------------ noticias y clima
  di("(?:(?:dame|lee(?:me)?|muestra(?:me)?|ponme|cuales son|que) )?(?:las |los )?(?:(?:ultimas |principales )?noticias|titulares)(?: (?:hay|de hoy|hoy|del dia))*(?: (?:de|del|sobre|en) (.+?))?(?: (?:de )?hoy)?", async (c, m, g) => ({ hacer: "noticias", tema: g(1) }));
  di("(?:(?:dame |muestrame )?(?:el )?pronostico(?: del (?:tiempo|clima))?|clima (?:de|para) la semana|como va a estar la semana|(?:como (?:esta|estara|va a estar) el (?:clima|tiempo)|que (?:clima|tiempo) (?:hace|va a hacer)|va a llover|clima)(?: (?:hoy|aqui))?)(?: (?:en|de|para) (.+))?", async (c, m, g) => { const t = m[0], l = g(1); if (!/pronostico|semana/.test(t) && (l || c.d.ajustes.ciudad)) return null; return { hacer: "clima", lugar: /^(?:la semana|hoy|manana|aqui)$/.test(Jv.norm(l)) ? "" : l }; });

  // ------------------------------------------------------------------ hacer documentos
  di("(?:haz(?:me)?|crea(?:me)?|genera(?:me)?|prepara(?:me)?|arma(?:me)?|escribe(?:me)?|redacta(?:me)?) (?:(?:un|una|unas|el|la) )?(?:archivo |documento )?(?:de |en )?(pdf|word|documento|presentacion|diapositivas|power ?point)(?: (?:de|en) (?:word|power ?point|pdf))? (?:sobre|de|del|con|para|acerca de|que (?:hable|trate) (?:de|sobre)) (.+?)", async (c, m, g) => /\b(?:pc|computador)\b/.test(m[0]) ? null : { hacer: "documento", tipo: Jv.docs.tipo(/presentacion|diapositiva|power/.test(m[0]) ? "presentacion" : /pdf/.test(m[0]) ? "pdf" : "word"), tema: g(2, true) });

  // ------------------------------------------------------------------ mapa
  di("(?:llevame|como llego|navega|ruta|indicaciones|quiero ir|vamos|guiame)(?: (?:a|al|hasta|para|hacia))+ (.+?)(?: (?:en|por) (google maps|waze))?(?: en (carro|moto|bici|bicicleta)| (?:a pie|caminando))?", async (c, m, g) => {
    if (/^(?:el |la |mi )?(?:carro|moto|bici|bicicleta|coche|camioneta)$/.test(m[1])) return null; const d0 = encodeURIComponent(g(1)); if (m[2]) { await c.nat("abrirUrl", { url: m[2] === "waze" ? "https://waze.com/ul?navigate=yes&q=" + d0 : "https://www.google.com/maps/dir/?api=1&destination=" + d0 }); return `Abro la ruta a ${g(1)} en ${m[2] === "waze" ? "Waze" : "Google Maps"}.`; }
    return { hacer: "mapa", a: g(1), modo: m[3] ? (/bici/.test(m[3]) ? "bici" : m[3]) : /(?:a pie|caminando)$/.test(m[0].trim()) ? "pie" : "" };
  });
  di("(?:abre|muestra(?:me)?|pon|activa)? ?(?:el |mi )?(?:mapa|modo gps|gps|donde estoy)", async (c, m) => /\bgps\b/.test(m[0]) && /activa$/.test(m[0]) ? null : ({ hacer: "mapa" }));
  di("(?:(?:busca(?:me)?|muestra(?:me)?|donde hay|encuentra|hay|cual es|donde (?:esta|queda)|llevame a|dime) )?(?:(?:una?|el|la|los|las|alguna?) )?(.+?) (?:cerca(?:na|no|nas|nos)?(?: (?:de )?(?:aqui|mi|a mi|por aqui))?|mas cercan[oa]s?|por aqui)", async (c, m, g) => { const k = Jv.gps.lugar(g(1)); return k ? { hacer: "mapa", cerca: k, ya: /llevame/.test(m[0]) } : null; });
  di("(?:termina|cancela|para|deten|quita|cierra) (?:el viaje|la ruta|la navegacion|el gps|el mapa|de guiarme)", async () => ({ hacer: "finMapa" }));
  di("(?:simula|simulame|haz una simulacion de[l]?) (?:el |la |este )?(?:viaje|ruta|recorrido)", async () => ({ hacer: "mapa", simula: 1 }));
  di("(?:empieza|inicia|arranca|comienza|empecemos) (?:el |la )?(?:viaje|ruta|navegacion|recorrido)", async () => ({ hacer: "mapa", empieza: 1 }));
  di("(?:cuanto (?:falta|me falta|me demoro|nos falta)(?: para llegar)?|a que hora (?:llego|llegamos))", async () => ({ hacer: "falta" }));

  // ------------------------------------------------------------------ luces y enchufes
  di("(?:busca|encuentra|agrega|conecta) (?:mis |las |los )?(?:luces|enchufes|bombillos|aparatos|dispositivos)(?: (?:de la casa|inteligentes))?", async () => ({ hacer: "casa" }));
  di("(prende|enciende|activa|apaga|desactiva) (?:el |la |los |las )?(.+)", async (c, m, g) => {
    const l = c.d.casa || []; if (!l.length) return null; const on = !/^(?:apaga|des)/.test(m[1]), todas = /^(?:todo|todos|todas|luces|todas las luces)$/.test(m[2].trim()), r = todas ? l : Jv.mejores(g(2), l, (x) => x.nombre).slice(0, 1); if (!r.length) return null;
    const mal = []; for (const x of r) try { await c.nat("casaPide", { ip: x.ip, cmd: 3, msg: { attr: [1], data: { 1: on ? (x.bocas > 1 ? (1 << x.bocas) - 1 : 1) : 0 } } }); } catch (e) { mal.push(x.nombre); }
    return mal.length ? `No contesta: ${mal.join(", ")}. Revisa que esté en la misma wifi.` : `${r.map((x) => x.nombre).join(", ")}: ${on ? "encendido" : "apagado"}.`;
  });
  di("(?:pon|sube|baja) (?:el |la |los |las )?(.+?) al (\\d{1,3})(?: por ciento)?", async (c, m, g) => { const r = Jv.mejores(g(1), c.d.casa || [], (x) => x.nombre)[0]; if (!r || !r.luz) return null; await c.nat("casaPide", { ip: r.ip, cmd: 3, msg: { attr: [1, 4], data: { 1: 1, 4: Math.max(1, Math.min(100, +m[2])) * 10 } } }); return `${r.nombre} al ${m[2]} %.`; });

  // ------------------------------------------------------------------ rutinas
  Jv.antes(/^\s*(?:jarvis\s+)?(?:(?:haz|ejecuta|inicia|activa)\s+(?:la\s+)?rutina\s+(?:de\s+)?)?(.+?)\s*$/, async (c, m) => { const t = Jv.norm(m[1]), r = (c.d.rutinas || []).find((x) => x.on !== false && Jv.norm(x.nombre) === t); return r ? { hacer: "rutina", r } : null; });

  Jv.MENU.push("¿qué mensajes tengo?", "respóndele a <persona> que <mensaje>", "¿qué hay en mi pantalla?", "hablemos en vivo", "pon <canción o artista> en <spotify|youtube>", "¿qué canción es esta?", "sube el brillo", "bloquea el celular", "pon el celular en vibración", "activa no molestar",
    "pon una alarma <de lunes a viernes> a las <hora>", "agéndame <qué> <fecha y hora>", "¿correos nuevos?", "envíale un correo a <persona> que diga <idea>", "noticias de <tema>", "pronóstico en <ciudad>", "hazme un <PDF|Word|presentación> sobre <tema>", "<gasolinera|farmacia|restaurante> cerca", "prende <aparato>");
  Object.assign(Jv, { dias, diasTxt });
})(typeof window !== "undefined" ? window : globalThis);
