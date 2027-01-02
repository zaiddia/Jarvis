/* 2.4: conversaciones separadas y cuánto duran. Es solo lógica: no toca la pantalla ni el teléfono (se prueba con node). */
(function (G) {
  "use strict";
  const Jv = G.Jv, DIA = 864e5, TOPE = 200, PRIV = 30, DESCANSO = 12 * 36e5;
  const nuevo = (priv) => ({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 7), titulo: "", puesto: false, fijado: false, t: Date.now(), priv: !!priv });
  function titulo(t) {
    let s = String(t || "").replace(/\s+/g, " ").trim().replace(/^(?:(?:hola|oye|hey|buen[oa]s (?:d[ií]as|tardes|noches)|jarvis|por favor)[\s,.:!]+)+/i, "").replace(/https?:\/\/\S+/g, "enlace").replace(/^[¿?¡!.,:;\s]+|[¿?¡!.,:;\s]+$/g, "");
    if (s.length > 44) s = s.slice(0, 44).replace(/\s\S*$/, "") + "…"; return s ? s[0].toUpperCase() + s.slice(1) : "Conversación";
  }
  /** Lo que se guarda de una conversación al salir de ella; null si no hay nada que guardar. */
  function archiva(inf, chat) {
    if (inf.priv || !chat.some((m) => m.yo)) return null; const y = chat.find((m) => m.yo && !m.priv);
    return Object.assign({}, inf, { titulo: inf.titulo || titulo(y ? y.t : "Datos de mis cursos"), t: chat.reduce((a, m) => Math.max(a, m.ts || 0), 0) || inf.t, msgs: chat.slice(-80).map((m) => { const g = Object.assign({}, m); delete g.img; return g; }) });
  }
  const mete = (l, c) => c ? [c].concat(l.filter((x) => x.id !== c.id)) : l;
  /** Quita lo vencido. «dias» 0: nunca. Las fijadas no se van; lo que trae datos de estudiantes se borra al mes, aunque estén fijadas. → {l, quitó} */
  function limpia(l, dias, ahora) {
    let n = 0; const r = l.filter((c) => { const va = c.fijado || !dias || ahora - c.t < dias * DIA; if (!va) n++; return va; }).map((c) => c.msgs.some((m) => m.priv && m.t && ahora - (m.ts || c.t) > PRIV * DIA) ? Object.assign({}, c, { msgs: c.msgs.map((m) => m.priv && ahora - (m.ts || c.t) > PRIV * DIA ? { t: "(Tenía datos de estudiantes: se borró al mes)", yo: m.yo, ts: m.ts, oculto: 0 } : m) }) : c);
    const s = orden(r), q = s.filter((c, i) => c.fijado || i < TOPE); return { l: q, quito: n + s.length - q.length };
  }
  const orden = (l) => l.slice().sort((a, b) => (b.fijado ? 1 : 0) - (a.fijado ? 1 : 0) || b.t - a.t);
  function busca(l, q) {
    const p = Jv.norm(q).split(/\s+/).filter(Boolean); if (!p.length) return orden(l); const t = (s) => { const n = Jv.norm(s); return p.every((w) => n.includes(w)); }, a = [], b = [];
    orden(l).forEach((c) => { if (t(c.titulo)) a.push(c); else { const m = c.msgs.find((x) => !x.oculto && t(x.t)); if (m) b.push(Object.assign({}, c, { pista: m.t.replace(/\s+/g, " ").slice(0, 90) })); } }); return a.concat(b);
  }
  /** El que mejor calza con «el chat de los trámites». */
  function halla(l, dicho) { const p = Jv.norm(dicho).split(/\s+/).filter((w) => w && !/^(?:el|la|los|las|de|del|sobre|un|una|mi|que|y|en|con)$/.test(w)); if (!p.length) return null; let m = null; l.forEach((c) => { const n = Jv.norm(c.titulo).split(/\s+/), k = p.filter((w) => n.some((x) => x === w || (w.length > 4 && x.slice(0, 5) === w.slice(0, 5)))).length / p.length; if (k >= .6 && (!m || k > m.k || (k === m.k && c.t > m.c.t))) m = { k, c }; }); return m && m.c; }
  const J = "^(?:jarvis )?(?:por favor )?", CH = "(?:chat|conversacion|charla)", ORD = [
    ["privado", new RegExp(J + `(?:abre |abreme |inicia |empieza )?(?:un |una )?(?:nuev[oa] )?${CH} (?:privad[oa]|secret[oa])$`)],
    ["nuevo", new RegExp(J + `(?:abre|abreme|crea|inicia|empieza|empecemos|comienza|quiero)? ?(?:un |una |otro |otra )?(?:nuev[oa] ${CH}|${CH} nuev[oa]|otr[oa] ${CH})$`)],
    ["lista", new RegExp(J + `(?:(?:muestra|muestrame|abre|ver|cuales son) )?(?:mis|los|las) (?:chats|conversaciones|charlas)(?: guardad[oa]s| anteriores)?$`)],
    ["borra", new RegExp(J + `(?:borra|elimina|olvida) (?:este|esta|el|la) ${CH}$`)], ["todo", new RegExp(J + `(?:borra|elimina) (?:todos (?:los|mis) chats|todas (?:las|mis) conversaciones)$`)],
    ["abre", new RegExp(J + `(?:abre|abreme|ve|vuelve|volvamos|regresa|retoma|busca) ?(?:al?)? ?(?:el |la )?${CH} (?:de |del |sobre |donde hablamos de )(.+)$`)]];
  function dice(texto) { const t = Jv.norm(texto); for (const [k, r] of ORD) { const m = r.exec(t); if (m) return k === "abre" && /\b(?:whatsapp|telegram|messenger|teams|grok|chatgpt|gemini)\b/.test(m[1]) ? null : [k, m[1] || ""]; } return null; }
  /** ¿Toca empezar una nueva? Si lo último es de hace medio día, lo de antes se guarda solo. */
  const toca = (chat, ahora) => { const u = chat.reduce((a, m) => Math.max(a, m.ts || 0), 0); return u > 0 && ahora - u > DESCANSO && chat.some((m) => m.yo); };
  Jv.chats = { nuevo, titulo, archiva, mete, limpia, busca, halla, dice, toca, orden };
})(typeof window !== "undefined" ? window : globalThis);
