/* Entender lo que se dice: texto sin tildes del mismo largo que el original (así se recupera lo dicho tal cual), fechas y horas. */
(function (G) {
  "use strict";
  const Jv = G.Jv = G.Jv || {};
  const DIAS = ["domingo", "lunes", "martes", "miercoles", "jueves", "viernes", "sabado"];
  const DIAS_T = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
  const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
  const NUM = { un: 1, una: 1, uno: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9, diez: 10, once: 11, doce: 12, quince: 15, veinte: 20,
    veinticinco: 25, treinta: 30, cuarenta: 40, cincuenta: 50, media: 30, cuarto: 15 };
  const N = "(?:\\d{1,3}|" + Object.keys(NUM).join("|") + ")";
  const num = (s) => /^\d/.test(s) ? parseInt(s, 10) : NUM[s];

  /** Mismo largo que el original: minúsculas, sin tildes, y los signos como espacios (salvo 4,5 · 6:30 · 15/01). */
  function plano(s) {
    let out = "";
    for (let i = 0; i < s.length; i++) {
      let c = s[i].normalize("NFD")[0].toLowerCase();
      if (c.length !== 1) c = " ";
      if (/[.,:/]/.test(c)) c = /\d/.test(s[i - 1] || "") && /\d/.test(s[i + 1] || "") ? c : " ";
      else if (!/[a-z0-9]/.test(c)) c = " ";
      out += c;
    }
    return out;
  }
  const norm = (s) => plano(String(s || "")).replace(/\s+/g, " ").trim();
  const dos = (n) => String(n).padStart(2, "0");
  const iso = (d) => `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`;
  const deIso = (f, h) => { const p = f.split("-").map(Number), t = (h || "00:00").split(":").map(Number); return new Date(p[0], p[1] - 1, p[2], t[0], t[1]); };
  const mas = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
  const hora12 = (h) => { const p = h.split(":").map(Number); return `${p[0] % 12 || 12}${p[1] ? ":" + dos(p[1]) : ""} ${p[0] < 12 ? "a. m." : "p. m."}`; };
  function diaTxt(f, hoy) {
    const n = Math.round((deIso(f) - deIso(iso(hoy))) / 864e5);
    return n === 0 ? "hoy" : n === 1 ? "mañana" : n === -1 ? "ayer" : n > 1 && n < 7 ? "el " + DIAS_T[deIso(f).getDay()] : `el ${deIso(f).getDate()} de ${MESES[deIso(f).getMonth()]}`;
  }

  const MER = "(?:\\s*(a\\s*m\\b|p\\s*m\\b|de\\s+la\\s+manana|de\\s+la\\s+tarde|de\\s+la\\s+noche|del\\s+medio\\s*dia))?";
  const R_HORA = new RegExp(`\\b(?:a\\s+las?|para\\s+las?|desde\\s+las?)\\s+(\\d{1,2}|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)\\b(?::(\\d{2})|\\s+y\\s+(${N}))?${MER}`);
  const R_HORA2 = new RegExp(`\\b(\\d{1,2})(?::(\\d{2}))\\b()${MER}`);
  const R_HORA3 = /\b(\d{1,2})()()\s*(a\s*m|p\s*m)\b/;
  const R_EN = new RegExp(`\\b(?:en|dentro\\s+de)\\s+(${N})\\s+(minutos?|horas?|dias?|semanas?)(\\s+y\\s+media)?\\b`);

  /** Busca fecha y hora. → {fecha, hora, ambigua, cortes} (cortes: los pedazos que hay que quitar del texto). */
  function cuando(t, ahora) {
    const r = { fecha: "", hora: "", ambigua: false, cortes: [] };
    const corta = (m) => { r.cortes.push([m.index, m.index + m[0].length]); };
    let m = /\ben\s+media\s+hora\b/.exec(t);
    if (m) { const d = new Date(ahora.getTime() + 18e5); r.fecha = iso(d); r.hora = dos(d.getHours()) + ":" + dos(d.getMinutes()); corta(m); return r; }
    m = R_EN.exec(t);
    if (m) {
      const n = num(m[1]), u = m[2];
      if (/^(min|hor)/.test(u)) {
        const d = new Date(ahora.getTime() + (u[0] === "m" ? n : n * 60 + (m[3] ? 30 : 0)) * 6e4);
        r.fecha = iso(d); r.hora = dos(d.getHours()) + ":" + dos(d.getMinutes()); corta(m); return r;
      }
      r.fecha = iso(mas(ahora, n * (u[0] === "s" ? 7 : 1))); corta(m);
    }
    m = /\b(?:al?|a\s+el)\s+medio\s*dia\b/.exec(t);
    if (m) { r.hora = "12:00"; corta(m); }
    m = !r.hora && (R_HORA.exec(t) || R_HORA2.exec(t) || R_HORA3.exec(t));
    if (m) {
      let h = num(m[1]); const min = m[2] ? +m[2] : m[3] ? num(m[3]) : 0, mer = (m[4] || "").replace(/\s+/g, "");
      if (h <= 23 && min < 60) {
        if (/^pm|tarde|noche|mediodia/.test(mer)) { if (h < 12) h += 12; } else if (/^am|manana/.test(mer)) { if (h === 12) h = 0; } else r.ambigua = h >= 1 && h <= 12;
        r.hora = dos(h) + ":" + dos(min); corta(m);
      }
    }
    const libre = (() => { let s = t; r.cortes.forEach(([a, b]) => { s = s.slice(0, a) + " ".repeat(b - a) + s.slice(b); }); return s; })();
    if (!r.fecha) {
      const p = (rx, f) => { if (r.fecha) return; const x = rx.exec(libre); if (x) { const d = f(x); if (d) { r.fecha = d; corta(x); } } };
      p(/\b(?:para\s+)?pasado\s+manana\b/, () => iso(mas(ahora, 2)));
      p(/\b(?:para\s+)?(?:el\s+dia\s+de\s+)?manana(?:\s+en\s+la\s+(?:manana|tarde|noche))?\b/, () => iso(mas(ahora, 1)));
      p(/\b(?:para\s+)?hoy\b/, () => iso(ahora));
      p(/\b(?:(?:para|desde)\s+)?(?:el\s+)?(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|sep?tiembre|octubre|noviembre|diciembre)(?:\s+del?\s+(\d{4}))?\b/, (x) => {
        const mes = MESES.findIndex((n) => n.slice(0, 3) === x[2].slice(0, 3)), d = new Date(x[3] ? +x[3] : ahora.getFullYear(), mes, +x[1]);
        if (d.getDate() !== +x[1]) return "";
        if (!x[3] && iso(d) < iso(ahora)) d.setFullYear(d.getFullYear() + 1);
        return iso(d); });
      p(/\b(?:para\s+)?(?:el\s+|este\s+|la\s+)?(?:proximo\s+)?(lunes|martes|miercoles|jueves|viernes|sabado|domingo)(?:\s+que\s+viene)?\b/, (x) => iso(mas(ahora, (DIAS.indexOf(x[1]) - ahora.getDay() + 7) % 7 || 7)));
      p(/\b(?:para\s+)?el\s+(\d{1,2})\b(?!\s*(?::|de\s+la|a\s*m|p\s*m))/, (x) => { const n = +x[1]; if (n < 1 || n > 31) return ""; let d = new Date(ahora.getFullYear(), ahora.getMonth(), n);
        if (iso(d) < iso(ahora)) d = new Date(ahora.getFullYear(), ahora.getMonth() + 1, n); return d.getDate() === n ? iso(d) : ""; });
    }
    if (r.hora && r.ambigua) {                          // «a las 3»: la que tenga sentido
      const h = +r.hora.slice(0, 2), resto = r.hora.slice(2);
      const hoy = !r.fecha || r.fecha === iso(ahora);
      if (/\ben\s+la\s+(?:tarde|noche)\b/.test(t)) { if (h < 12) r.hora = dos(h + 12) + resto; }
      else if (hoy) { const a = dos(h % 12) + resto, b = dos(h % 12 + 12) + resto, ya = dos(ahora.getHours()) + ":" + dos(ahora.getMinutes());
        if (a > ya) r.hora = h < 6 && b > ya ? b : a; else if (b > ya) r.hora = b; else { r.fecha = iso(mas(ahora, 1)); r.hora = h < 6 ? b : a; } }
      else if (h === 12) r.hora = "12" + resto; else if (h < 6) r.hora = dos(h + 12) + resto;
    }
    if (r.hora && !r.fecha) r.fecha = r.hora > dos(ahora.getHours()) + ":" + dos(ahora.getMinutes()) ? iso(ahora) : iso(mas(ahora, 1));
    return r;
  }
  /** El texto original sin los pedazos de fecha y hora. */
  function sin(orig, cortes) {
    let s = orig;
    cortes.slice().sort((a, b) => b[0] - a[0]).forEach(([a, b]) => { s = s.slice(0, a) + " " + s.slice(b); });
    return s.replace(/\s+/g, " ").replace(/\s+([,.])/g, "$1").replace(/^[\s,.:;¿¡]+|[\s,.:;?!]+$/g, "").replace(/\s+(?:para|a|el|en|de)$/i, "").trim();
  }
  /** Lo que dijo de verdad en el grupo k de una expresión hecha sobre plano(orig). */
  function grupo(orig, t, m, k) {
    if (m[k] === undefined || m[k] === "") return "";
    const i = m[0].endsWith(m[k]) ? m.index + m[0].length - m[k].length : t.indexOf(m[k], m.index);
    return orig.slice(i, i + m[k].length).trim();
  }
  /** Parecido entre lo dicho y un nombre (0 a 1), por palabras y comienzos. */
  function parecido(dicho, nombre) {
    const a = norm(dicho).split(" ").filter(Boolean), b = norm(nombre).split(" ").filter(Boolean);
    if (!a.length || !b.length) return 0;
    if (a.join("") === b.join("")) return 1;
    let g = 0;
    a.forEach((w) => { g += Math.max(...b.map((h) => w === h ? 1 : w.length > 2 && h.startsWith(w) ? 0.9 : w.length > 4 && h.slice(0, 4) === w.slice(0, 4) && Math.abs(h.length - w.length) < 3 ? 0.7 : 0)); });
    return 0.85 * g / a.length + 0.13 * Math.min(1, a.length / b.length);
  }
  /** → [los que empatan de primeros] (uno solo: ese es). */
  function mejores(dicho, lista, nombre) {
    const s = lista.map((x) => [parecido(dicho, nombre ? nombre(x) : x), x]).filter((p) => p[0] >= 0.7).sort((p, q) => q[0] - p[0]);
    return s.filter((p) => s[0][0] - p[0] < 0.05).map((p) => p[1]);
  }
  Object.assign(Jv, { plano, norm, cuando, sin, grupo, parecido, mejores, iso, deIso, mas, dos, hora12, diaTxt, num, N, DIAS, DIAS_T, MESES });
  if (typeof module !== "undefined") module.exports = Jv;
})(typeof window !== "undefined" ? window : globalThis);
