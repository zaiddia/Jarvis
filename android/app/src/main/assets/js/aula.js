/* El aula en el celular: cursos, asistencia y notas. Todo queda cifrado en el teléfono; los nombres no van a la IA. */
(function (G) {
  "use strict";
  const Jv = G.Jv;
  const curso = (s) => (String(s || "").match(/\b(\d{1,2})\s*[-°]?\s*([a-hA-H]|\d)?\b/) || []).slice(1).filter(Boolean).join("").toUpperCase();
  const vacio = () => ({ est: [], asis: {}, notas: {} });
  function de(d, dicho) {                              // el curso nombrado, o el que está abierto
    const c = curso(dicho), hay = Object.keys(d.cursos);
    return c && hay.find((x) => curso(x) === c) || (c ? "" : d.cursoActivo && d.cursos[d.cursoActivo] ? d.cursoActivo : hay.length === 1 ? hay[0] : "");
  }
  function alumno(d, c, dicho) {
    const x = Jv.mejores(dicho, d.cursos[c].est);
    return x.length === 1 ? { ok: x[0] } : { err: x.length ? `En ${c} hay varios: ${x.slice(0, 4).join(", ")}. ¿Cuál?` : `No encuentro a «${dicho.trim()}» en ${c}.` };
  }
  function lista(txt) {                                // una lista pegada: un nombre por línea, con o sin número
    return [...new Set(String(txt).split(/\r?\n|;/).map((l) => l.replace(/^\s*\d+\s*[.)\-\t ]*/, "").replace(/[\t,]+/g, " ").replace(/\s+/g, " ").trim()).filter((l) => /[a-záéíóúñ]{2}/i.test(l)))].slice(0, 80);
  }
  const prom = (d, c, n) => { const v = Object.values(d.cursos[c].notas).map((a) => a[n]).filter((x) => typeof x === "number"); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
  const f1 = (x) => x.toFixed(1).replace(".", ",");
  const partir = (s) => s.split(/\s*,\s*|\s+y\s+/).map((x) => x.trim()).filter(Boolean);
  function faltaron(d, c, dicho, hoy) {
    const ok = [], mal = [];
    partir(dicho).forEach((x) => { const a = alumno(d, c, x); a.ok ? ok.push(a.ok) : mal.push(a.err); });
    if (mal.length) return mal.join(" ") + " No anoté nada.";
    const s = new Set((d.cursos[c].asis[hoy] || []).concat(ok));
    d.cursos[c].asis[hoy] = [...s];
    return `Anotado en ${c}: ${ok.length === 1 ? "faltó" : "faltaron"} ${ok.join(", ")}.`;
  }
  function nota(d, c, dicho, valor, act) {
    const v = parseFloat(String(valor).replace(",", "."));
    if (!(v >= 1 && v <= 5)) return "La nota debe ir de 1 a 5.";
    const a = alumno(d, c, dicho);
    if (a.err) return a.err;
    act = act.trim() || "general";
    const k = Object.keys(d.cursos[c].notas).find((x) => Jv.norm(x) === Jv.norm(act)) || act;
    const n = d.cursos[c].notas[k] = d.cursos[c].notas[k] || {}, antes = n[a.ok];
    n[a.ok] = v;
    return `${a.ok}, ${f1(v)} en ${k}` + (antes !== undefined ? ` (antes tenía ${f1(antes)}).` : ".");
  }
  function resumen(d, c, n) {
    const p = prom(d, c, n), fal = Object.values(d.cursos[c].asis).filter((a) => a.includes(n)).length;
    const det = Object.entries(d.cursos[c].notas).filter(([, v]) => v[n] !== undefined).map(([k, v]) => `${k} ${f1(v[n])}`);
    return `${n}, de ${c}: ${p === null ? "sin notas aún" : `promedio ${f1(p)} (${det.join(", ")})`}; ${fal === 0 ? "ninguna falla" : fal === 1 ? "una falla" : fal + " fallas"}.`;
  }
  function general(d, c) {
    const v = d.cursos[c].est.map((n) => [n, prom(d, c, n)]).filter((x) => x[1] !== null);
    if (!v.length) return `Aún no hay notas de ${c}.`;
    const mal = v.filter((x) => x[1] < 3);
    return `${c}: promedio ${f1(v.reduce((a, x) => a + x[1], 0) / v.length)}. ` + (mal.length ? `Van perdiendo ${mal.length}: ${mal.slice(0, 8).map((x) => `${x[0]} (${f1(x[1])})`).join(", ")}.` : "Nadie va perdiendo.");
  }
  function csv(d, c) {
    const acts = Object.keys(d.cursos[c].notas), q = (s) => { s = String(s); if (/^[=+\-@]/.test(s)) s = "'" + s; return /[;"\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    return "\uFEFF" + [["Estudiante", ...acts, "Promedio", "Fallas"]].concat(d.cursos[c].est.map((n) => { const p = prom(d, c, n);
      return [n, ...acts.map((a) => { const x = d.cursos[c].notas[a][n]; return x === undefined ? "" : f1(x); }), p === null ? "" : f1(p), Object.values(d.cursos[c].asis).filter((a) => a.includes(n)).length]; })).map((r) => r.map(q).join(";")).join("\r\n");
  }
  function clases(d, dia) { return d.horario.filter((h) => h.dia === dia).sort((a, b) => a.ini < b.ini ? -1 : 1); }
  Jv.aula = { curso, vacio, de, alumno, lista, prom, faltaron, nota, resumen, general, csv, clases, f1 };
})(typeof window !== "undefined" ? window : globalThis);
