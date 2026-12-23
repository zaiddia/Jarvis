/* Explicar un tema con imágenes: texto de Wikipedia (CC BY-SA) y fotos de licencia libre con su autor. Sin IA. */
(function (G) {
  "use strict";
  const Jv = G.Jv, API = "https://es.wikipedia.org/w/api.php?format=json&formatversion=2&action=query";
  const ABURRE = /^(?:v[eé]ase tambi[eé]n|referencias|notas|enlaces externos|bibliograf[ií]a|fuentes|lecturas? .*|galer[ií]a|filmograf[ií]a|discograf[ií]a|citas|premios.*|en la cultura popular)$/i;
  const LIBRE = /^(?:cc|public domain|dominio p[uú]blico|pd|gfdl|fal|attribution)/i;
  /** Primero el artículo que se llama así; la búsqueda a veces trae otro parecido. */
  const urlTitulo = (q) => API + "&redirects=1&titles=" + encodeURIComponent(q.replace(/^(?:el|la|los|las|un|una)\s+/i, "")) + "&prop=extracts%7Cinfo%7Cpageprops&ppprop=disambiguation&inprop=url&explaintext=1&exsectionformat=wiki&exlimit=1";
  const urlTexto = (q) => API + "&redirects=1&generator=search&gsrlimit=1&gsrsearch=" + encodeURIComponent(q) + "&prop=extracts%7Cinfo&inprop=url&explaintext=1&exsectionformat=wiki&exlimit=1";
  const urlFotos = (q) => API + "&titles=" + encodeURIComponent(q) + "&generator=images&gimlimit=40&prop=imageinfo&iiprop=url%7Cmime%7Csize%7Cextmetadata&iiurlwidth=900&iiextmetadatafilter=LicenseShortName%7CArtist%7CImageDescription";
  function frases(t) {
    let out = "";
    for (const f of (t.replace(/\s+/g, " ").trim().match(/.+?[.!?…](?=\s+[A-ZÁÉÍÓÚÑ¿¡«"0-9]|$)/g) || []).slice(0, 2)) { if (out && out.length + f.length > 330) break; out = (out + " " + f.trim()).trim(); }
    return out.length <= 530 ? out : "";
  }
  const parrafos = (s) => s.split("\n").filter((p) => p.length > 60).map(frases).filter(Boolean);
  function armar(j) {
    const pg = (((j || {}).query || {}).pages || [])[0];
    if (!pg || !pg.extract || (pg.pageprops && pg.pageprops.disambiguation !== undefined)) return null;
    const tr = pg.extract.split(/^(={2,4})\s*(.+?)\s*\1\s*$/m), out = [], secc = []; let cur = null;
    const intro = parrafos(tr[0]).slice(0, 4);
    if (intro.length) out.push({ nombre: "Lo principal", tarjetas: intro.map((x) => ({ titulo: "", texto: x })) });
    for (let i = 1; i + 2 < tr.length; i += 3) {
      const ps = parrafos(tr[i + 2]);
      if (tr[i].length === 2) { cur = null; if (ABURRE.test(tr[i + 1])) continue; cur = { nombre: tr[i + 1].slice(0, 60), tarjetas: ps.slice(0, 4).map((x) => ({ titulo: "", texto: x })), sub: [], peso: tr[i + 2].length, n: secc.length }; secc.push(cur); }
      else if (cur && ps.length) { cur.peso += tr[i + 2].length; cur.sub.push({ titulo: tr[i + 1], texto: ps[0] }); }
    }
    secc.forEach((s) => { if (s.sub.length) s.tarjetas = s.tarjetas.slice(0, 1).concat(s.sub).slice(0, 4); });
    secc.filter((s) => s.tarjetas.length).sort((a, b) => b.peso - a.peso).slice(0, 5).sort((a, b) => a.n - b.n).forEach((s) => out.push({ nombre: s.nombre, tarjetas: s.tarjetas }));
    return out.length ? { titulo: pg.title, url: pg.fullurl || "", partes: out, fotos: [] } : null;
  }
  const llano = (h) => String(h || "").replace(/<[^>]+>/g, " ").replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#0?39;/g, "'").replace(/\s+/g, " ").trim();
  function fotos(j, g) {
    const w6 = (s, n) => Jv.norm(s).split(" ").filter((w) => w.length > n).map((w) => w.slice(0, 6)), tema = w6(g.titulo, 3);
    const voc = g.partes.map((p) => w6(p.nombre + " " + p.tarjetas.map((c) => c.titulo + " " + c.texto).join(" "), 4)), out = [];
    ((((j || {}).query) || {}).pages || []).forEach((p) => {
      const i = (p.imageinfo || [])[0] || {}, md = i.extmetadata || {}, v = (k) => llano((md[k] || {}).value), n = String(p.title || "").replace(/^[^:]+:/, "").replace(/\.\w{3,4}$/, "").replace(/_/g, " ");
      if (!LIBRE.test(v("LicenseShortName")) || !/^image\/(jpeg|png|svg\+xml)$/.test(i.mime) || i.width < 300 || i.height * 5 < i.width || !/^https:\/\/(upload|thumb)\.wikimedia\.org\//.test(i.thumburl || "") ||
        /\blogo\b|icon|\bicono\b|flag of|bandera|disambig|edit|question|commons|wiki|portal|star|nuvola|crystal/i.test(n)) return;
      const pie = v("ImageDescription").slice(0, 160) || n, ws = w6(n + " " + pie, 3), sc = voc.map((o) => new Set(ws.filter((w) => o.includes(w))).size), mejor = sc.indexOf(Math.max(...sc));
      const s = ws.filter((w) => tema.includes(w)).length * 3 + sc[mejor] + (i.mime === "image/jpeg" ? 1 : 0);
      if (s > 0) out.push([s, { url: i.thumburl, pie, autor: v("Artist").slice(0, 80) || "autor en Commons", licencia: v("LicenseShortName"), pagina: i.descriptionurl || "", parte: mejor }]);
    });
    return out.sort((a, b) => b[0] - a[0]).slice(0, 8).map((x) => x[1]);
  }
  Jv.explica = { urlTitulo, urlTexto, urlFotos, armar, fotos };
})(typeof window !== "undefined" ? window : globalThis);
