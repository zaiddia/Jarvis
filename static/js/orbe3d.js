/* J.A.R.V.I.S. 12.110 — el orbe 3D.
   Una esfera de partículas (repartidas como una espiral de Fibonacci) que gira en 3D, con perspectiva y profundidad;
   un núcleo de plasma; tres anillos inclinados que giran alrededor con una chispa cada uno, y un halo. Late con la voz de
   Jarvis (el ritmo real de cada frase, que llega del servidor como «tts_env»), se agita con el micrófono cuando escucha y
   acelera cuando piensa. Canvas 2D puro: no necesita WebGL ni librerías.

   Uso:  const o = Orbe3D.create(canvas, { colors: ["#00e5ff", "#8b5cff", "#ff3dcb"], points: 520 });
         o.mode("speaking"); o.level(0.4); o.env({ fps: 30, v: [...] }); o.colors([...]); o.destroy();          */
(function () {
  "use strict";
  const TAU = Math.PI * 2;
  const hex = (h) => { const n = parseInt(String(h).replace("#", "").slice(0, 6), 16) || 0; return [n >> 16, (n >> 8) & 255, n & 255]; };
  const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${Math.max(0, Math.min(1, a)).toFixed(3)})`;
  const reduced = () => window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;

  function fibSphere(n) {
    const pts = [], g = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < n; i++) {
      const y = 1 - (i / (n - 1)) * 2, r = Math.sqrt(1 - y * y), th = g * i;
      pts.push({ x: Math.cos(th) * r, y, z: Math.sin(th) * r, lat: Math.asin(y), lon: th % TAU, s: Math.random() });
    }
    return pts;
  }

  function create(canvas, opts) {
    opts = opts || {};
    const ctx = canvas.getContext("2d");
    let pal = (opts.colors || ["#00e5ff", "#8b5cff", "#ff3dcb"]).map(hex);
    let pts = fibSphere(opts.points || 520);
    const rings = [
      { tx: 1.15, tz: .25, r: 1.24, sp: .55, w: 1.3, c: 0, ph: 0 },
      { tx: -.75, tz: -.6, r: 1.38, sp: -.38, w: 1.0, c: 1, ph: 2.1 },
      { tx: .2, tz: 1.25, r: 1.52, sp: .27, w: .85, c: 2, ph: 4.0 },
    ];
    let md = "idle", mic = 0, energy = .3, rotY = 0, rotX = .38, last = 0, raf = 0, alive = true, envD = null, envT0 = 0, beat = 0, flash = 0;
    let W = 0, DPR = 1, skip = false;
    const D = 5;                                       // distancia de la cámara (perspectiva suave)
    const maxPts = opts.points || 520;
    const ptsFor = (w) => Math.min(maxPts, w < 90 ? 150 : w < 150 ? 230 : w < 230 ? 360 : 520);

    function fit() {
      const w = Math.max(16, Math.round(canvas.clientWidth || canvas.width || 60));
      DPR = Math.min(window.devicePixelRatio || 1, 2.5);
      if (w !== W || canvas.width !== Math.round(w * DPR)) {
        if (ptsFor(w) !== pts.length) pts = fibSphere(ptsFor(w));      // en tamaño pequeño, menos partículas (no se ve como ruido)
        W = w; canvas.width = Math.round(w * DPR); canvas.height = Math.round(w * DPR);
      }
    }
    function envNow(now) {
      if (!envD) return 0;
      const t = (now - envT0) * envD.fps, i = Math.floor(t);
      if (i >= envD.v.length) { envD = null; return 0; }
      if (i < 0) return 0;
      const a = envD.v[i] || 0, b = envD.v[i + 1] || 0;
      return a + (b - a) * (t - i);
    }

    // proyecta un punto de la esfera (radio unitario) ya rotado
    function rot(x, y, z, ry, rx) {
      const cy = Math.cos(ry), sy = Math.sin(ry), cx = Math.cos(rx), sx = Math.sin(rx);
      const x1 = x * cy + z * sy, z1 = -x * sy + z * cy;
      const y2 = y * cx - z1 * sx, z2 = y * sx + z1 * cx;
      return [x1, y2, z2];
    }

    function frame(tms) {
      if (!alive) return;
      raf = requestAnimationFrame(frame);
      if (document.hidden || document.body.classList.contains("pill-mode")) return;   // 12.115: escondido no se dibuja
      const now = tms / 1000, dt = Math.min(.05, last ? now - last : .016);
      // en reposo basta con ~30 cuadros por segundo
      if (md === "idle" && !envD) { skip = !skip; if (skip) return; }
      last = now;
      fit();
      const small = W < 130, c = W / 2, R = W * (small ? .27 : .25), px = Math.max(small ? 1.25 : 1, W / 110), boost = small ? 1.4 : 1;
      const voice = envNow(now);
      beat += ((md === "speaking" ? voice : 0) - beat) * (voice > beat ? .55 : .22);
      const target = { idle: .32, awaiting: .62, listening: .55 + mic * .6, thinking: .7, speaking: .5 + beat * .6 }[md] ?? .35;
      energy += (target - energy) * .1; flash *= .92;
      const e = Math.min(1.35, energy + flash);
      const spd = reduced() ? 0 : ({ thinking: 1.9, speaking: .9 + beat * 1.4, awaiting: .8, listening: .8 }[md] || .35);
      rotY += dt * spd; rotX = .38 + Math.sin(now * .37) * .12;
      const pulse = 1 + beat * .12 + (md === "listening" ? mic * .1 : 0) + (md === "idle" ? Math.sin(now * 1.4) * .012 : 0);

      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
      ctx.clearRect(0, 0, W, W);
      ctx.globalCompositeOperation = "source-over";

      // 12.111: con «backdrop», un disco de cristal oscuro teñido (el orbe flotante: su ventana es ese círculo; antes
      // se veía el fondo negro de la página alrededor de la esfera)
      let g;
      if (opts.backdrop) {
        g = ctx.createRadialGradient(c - W * .12, c - W * .16, W * .04, c, c, W * .5);
        g.addColorStop(0, rgba(mix(pal[1], [255, 255, 255], .15), .55)); g.addColorStop(.45, rgba(mix(pal[1], [6, 9, 24], .55), .92));
        g.addColorStop(1, rgba(mix(pal[0], [3, 5, 14], .82), 1));
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c, c, W * .5, 0, TAU); ctx.fill();
        ctx.strokeStyle = rgba(pal[0], .35); ctx.lineWidth = Math.max(1, W / 120);
        ctx.beginPath(); ctx.arc(c, c, W * .5 - ctx.lineWidth, 0, TAU); ctx.stroke();
      }
      // halo
      g = ctx.createRadialGradient(c, c, R * .55, c, c, W * .5);
      g.addColorStop(0, rgba(pal[1], .30 * e)); g.addColorStop(.5, rgba(pal[0], .12 * e)); g.addColorStop(1, rgba(pal[0], 0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c, c, W * .5, 0, TAU); ctx.fill();

      // anillos (mitad de atrás primero)
      const ringPts = rings.map((r) => {
        const a0 = now * r.sp * (md === "thinking" ? 2.2 : 1) + r.ph, out = [];
        for (let k = 0; k <= 72; k++) {
          const a = (k / 72) * TAU;
          let x = Math.cos(a) * r.r, y = 0, z = Math.sin(a) * r.r;
          let p = rot(x, y, z, a0, 0); p = rot(p[0], p[1], p[2], 0, r.tx);           // inclinación propia
          const cz = Math.cos(r.tz), sz = Math.sin(r.tz); p = [p[0] * cz - p[1] * sz, p[0] * sz + p[1] * cz, p[2]];
          p = rot(p[0], p[1], p[2], 0, rotX * .5);
          out.push(p);
        }
        return { r, out, spark: (now * (1.2 + Math.abs(r.sp)) + r.ph) % 1 };
      });
      const persp = (p) => { const f = D / (D - p[2]); return [c + p[0] * R * pulse * f, c + p[1] * R * pulse * f, f]; };
      function drawRings(front) {
        ctx.globalCompositeOperation = "lighter"; ctx.lineCap = "round";
        for (const { r, out, spark } of ringPts) {
          for (let k = 0; k < out.length - 1; k++) {
            const zA = (out[k][2] + out[k + 1][2]) / 2;
            if ((zA > 0) !== front) continue;
            const a = persp(out[k]), b = persp(out[k + 1]);
            ctx.strokeStyle = rgba(pal[r.c], (front ? .55 : .18) * (.5 + e * .6) * (.6 + .4 * (zA / r.r + 1) / 2) * boost);
            ctx.lineWidth = r.w * (front ? 1.2 : .8) * Math.max(.8, W / 100) * (1 + beat * .6);
            ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
          }
          const sp = out[Math.floor(spark * (out.length - 1))];
          if ((sp[2] > 0) === front) {
            const q = persp(sp), rad = (front ? 1.5 : 1) * px * (1 + beat * .6);
            const sg = ctx.createRadialGradient(q[0], q[1], 0, q[0], q[1], rad * 2.4);
            sg.addColorStop(0, rgba([255, 255, 255], front ? .95 : .4)); sg.addColorStop(.35, rgba(pal[r.c], front ? .8 : .3)); sg.addColorStop(1, rgba(pal[r.c], 0));
            ctx.fillStyle = sg; ctx.beginPath(); ctx.arc(q[0], q[1], rad * 2.4, 0, TAU); ctx.fill();
          }
        }
      }
      drawRings(false);

      // partículas: se calculan y se dibujan de atrás hacia adelante
      const proj = [];
      const wave = md === "speaking" ? beat : md === "listening" ? mic * .7 : md === "thinking" ? .25 : 0;
      for (const p of pts) {
        const ripple = 1 + wave * .12 * Math.sin(p.lat * 5 + now * 9 + p.lon * 2) + (md === "thinking" ? .06 * Math.sin(p.lon * 3 - now * 6) : 0);
        const q = rot(p.x * ripple, p.y * ripple, p.z * ripple, rotY, rotX);
        proj.push([q[0], q[1], q[2], p]);
      }
      proj.sort((a, b) => a[2] - b[2]);
      ctx.globalCompositeOperation = "lighter";
      const back = (z) => z < 0;
      for (const [x, y, z, p] of proj) {
        if (!back(z)) continue;
        const f = D / (D - z), X = c + x * R * pulse * f, Y = c + y * R * pulse * f, d = (z + 1) / 2;
        const col = mix(pal[0], pal[1], (p.y + 1) / 2);
        ctx.fillStyle = rgba(col, (.10 + .25 * d) * (.6 + e * .5));
        const s = (.5 + d * .8) * px;
        ctx.fillRect(X - s / 2, Y - s / 2, s, s);
      }

      // núcleo de plasma
      const cr = R * (.62 + beat * .22 + (md === "thinking" ? .05 * Math.sin(now * 8) : 0));
      g = ctx.createRadialGradient(c - cr * .2, c - cr * .25, 0, c, c, cr * 1.4);
      g.addColorStop(0, rgba([255, 255, 255], (.55 + e * .35) * boost)); g.addColorStop(.25, rgba(pal[0], (.55 * e + .2) * boost));
      g.addColorStop(.6, rgba(pal[1], .28 * e)); g.addColorStop(1, rgba(pal[1], 0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c, c, cr * 1.4, 0, TAU); ctx.fill();
      if (beat > .05 || flash > .05) {                                                     // destello magenta en los golpes de voz
        g = ctx.createRadialGradient(c, c, 0, c, c, cr * 1.1);
        g.addColorStop(0, rgba(pal[2], .45 * Math.max(beat, flash))); g.addColorStop(1, rgba(pal[2], 0));
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c, c, cr * 1.1, 0, TAU); ctx.fill();
      }

      for (const [x, y, z, p] of proj) {
        if (back(z)) continue;
        const f = D / (D - z), X = c + x * R * pulse * f, Y = c + y * R * pulse * f, d = (z + 1) / 2;
        const col = mix(mix(pal[0], pal[1], (p.y + 1) / 2), [255, 255, 255], d * d * .45);
        const s = (.7 + d * 1.2) * px * (1 + beat * .3 * p.s);
        ctx.fillStyle = rgba(col, (.35 + .6 * d) * (.55 + e * .5) * boost);
        ctx.beginPath(); ctx.arc(X, Y, s * .62, 0, TAU); ctx.fill();
      }

      // reflejo de cristal arriba a la izquierda (le da volumen)
      ctx.globalCompositeOperation = "source-over";
      g = ctx.createRadialGradient(c - R * .38, c - R * .48, 0, c - R * .38, c - R * .48, R * .7);
      g.addColorStop(0, "rgba(255,255,255,.22)"); g.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c - R * .38, c - R * .48, R * .7, 0, TAU); ctx.fill();

      drawRings(true);
      ctx.globalCompositeOperation = "source-over";
    }
    raf = requestAnimationFrame(frame);

    return {
      mode(m) { const was = md; md = m || "idle"; if (md !== was && (md === "awaiting" || md === "speaking")) flash = .5; },
      level(v) { mic = Math.max(0, Math.min(1, +v || 0)); },
      env(d) { if (d && Array.isArray(d.v) && d.v.length) { envD = { fps: +d.fps || 30, v: d.v }; envT0 = performance.now() / 1000; } },
      stopEnv() { envD = null; },
      colors(cs) { if (cs && cs.length >= 3) pal = cs.map(hex); },
      points(n) { pts = fibSphere(n); },
      voiceLevel() { return beat; },
      destroy() { alive = false; cancelAnimationFrame(raf); ctx.clearRect(0, 0, canvas.width, canvas.height); },
    };
  }

  window.Orbe3D = { create };
})();
