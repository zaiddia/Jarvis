/* Celular y PC iguales. El PC junta los datos (sincel.py); aquí solo se arma lo que se manda y se guarda lo que vuelve. */
(function (G) {
  "use strict";
  const Jv = G.Jv;
  const tomar = (d) => ({ cursos: Object.fromEntries(Object.entries(d.cursos).map(([k, c]) => [k, { est: c.est, asis: c.asis, notas: c.notas }])),
    notas: d.notas.map((n) => ({ id: n.id, texto: n.texto, fecha: n.fecha || "", hora: n.hora || "", hecho: !!n.hecho })), horario: d.horario });
  const huella = (d) => JSON.stringify(tomar(d));
  /** Guarda lo que mandó el PC. → {poner: [pendientes a los que hay que ponerles recordatorio], quitar: [ids]} */
  function poner(d, r) {
    const antes = {}, sale = { poner: [], quitar: [] };
    d.notas.forEach((n) => { antes[(r.ids || {})[n.id] || n.id] = n; if ((r.ids || {})[n.id]) sale.quitar.push(n.id); });
    d.notas = r.datos.notas.map((n) => {
      const v = antes[n.id]; delete antes[n.id];
      if (n.hecho) { if (v && !v.hecho) sale.quitar.push(n.id); } else if (n.fecha && n.hora && (!v || v.id !== n.id || v.hecho || v.fecha !== n.fecha || v.hora !== n.hora || v.texto !== n.texto)) sale.poner.push(n);
      else if (!(n.fecha && n.hora) && v && v.fecha && v.hora) sale.quitar.push(n.id);
      return Object.assign({ creado: Date.now() }, v || {}, n);
    });
    Object.keys(antes).forEach((id) => sale.quitar.push(id));
    d.cursos = r.datos.cursos; d.horario = r.datos.horario;
    if (!d.cursos[d.cursoActivo]) d.cursoActivo = "";
    Object.assign(d.sync, { ver: r.ver, t: Date.now(), cuenta: r.cuenta, choques: r.choques || [] });
    return sale;
  }
  Jv.sincro = { tomar, huella, poner };
})(typeof window !== "undefined" ? window : globalThis);
