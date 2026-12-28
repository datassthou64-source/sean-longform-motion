/* 3D pen scene: the sheet, the square, the sphere and the cube are real geometry, projected each time a value changes. */
const LN = "#E7E5DD", GD = "#C8A050", BG = "#434037";
const GEO = {};
function geo(sel) {
  if (GEO[sel]) return GEO[sel];
  const svg = document.querySelector(sel), v = JSON.parse(svg.dataset.s), S = {}; GEO[sel] = S;
  const D = 26, rad = Math.PI / 180, nz = (i, a) => (Math.sin(i * 12.9898 + a * 78.233) * 43758.5453 % 1) * .5;
  function draw() {
    const ce = Math.cos(v.el * rad), se = Math.sin(v.el * rad), ca = Math.cos(v.az * rad), sa = Math.sin(v.az * rad);
    const rot = ([x, y, z]) => { x -= v.tx; y -= v.ty; z -= v.tz; return [x * ca - y * sa, x * sa + y * ca, z]; };
    const pr = ([x, y, z]) => { const p = D / (D + y * ce - z * se); return [v.cx + x * v.k * p, v.cy - (z * ce + y * se) * v.k * p]; };
    const P = q => pr(rot(q)), f = q => q[0].toFixed(1) + " " + q[1].toFixed(1), path = (a, c) => "M" + a.map(f).join("L") + (c ? "Z" : "");
    let o = "";
    const st = (d, w, p = 1, c = LN, op = 1, ex = "") => { if (p > 0.001 && op > 0.001) o += `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" opacity="${op}" ${p < 1 ? `pathLength="1" stroke-dasharray="${p.toFixed(4)} 2"` : ex}/>`; };
    const fl = (d, c, op) => { if (op > 0.001) o += `<path d="${d}" fill="${c}" opacity="${op}"/>`; };
    const seg = (a, b, n = 14, w = .012, s = 1) => Array.from({ length: n + 1 }, (_, i) => a.map((q, j) => q + (b[j] - q) * i / n + (i && i < n ? nz(i + s, j + 1) * w * 2 : 0)));
    const poly = (c, s = 1) => c.flatMap((q, i) => seg(q, c[(i + 1) % c.length], 12, .012, s + i * 20).slice(0, -1));
    const dots = (a, b, p, c = LN, op = .8, w = 3) => { if (p > .01) { const A = P(a), B = P(b), e = [A[0] + (B[0] - A[0]) * p, A[1] + (B[1] - A[1]) * p]; st(path([A, e]), w, 1, c, op, 'stroke-dasharray="2 11"'); } };
    /* ---- sphere, split at the sheet ---- */
    const sph = part => {
      if (v.sph < .01 || v.sphO < .01) return; const c = rot([v.sx, v.sy, v.sz]), r = v.sr, zc = v.sz;
      const at = (u, w) => { const t = Math.sqrt(Math.max(0, r * r - u * u - w * w)); return [c[0] + u, c[1] + w * se - t * ce, c[2] + w * ce + t * se]; };
      const wz = q => q[2] + v.tz, up = part === "up", keep = q => up ? wz(q) >= 0 : wz(q) < 0;
      const run = (a, w, op) => { let cur = []; const out = () => { if (cur.length > 1) st(path(cur.map(pr)), w, v.sph, LN, op * v.sphO); cur = []; }; a.forEach(q => keep(q) ? cur.push(q) : out()); out(); };
      const ring = Array.from({ length: 145 }, (_, i) => { const a = i / 144 * 2 * Math.PI; return at(r * Math.cos(a) * .9999, r * Math.sin(a) * .9999); });
      const R2 = r * r - zc * zc, sec = R2 > 0 ? Array.from({ length: 97 }, (_, i) => { const a = i / 96 * 2 * Math.PI, R = Math.sqrt(R2); return [c[0] + R * Math.cos(a), c[1] + R * Math.sin(a), -v.tz]; }) : [];
      if (up) {
        const pts = ring.filter(keep).concat(sec).map(pr); if (pts.length > 2) {      // solid body above the sheet = convex hull
          const s = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (a, b, q) => (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]);
          const half = l => l.reduce((h, q) => { while (h.length > 1 && cr(h[h.length - 2], h[h.length - 1], q) <= 0) h.pop(); h.push(q); return h; }, []).slice(0, -1);
          fl(path(half(s).concat(half(s.slice().reverse())), 1), BG, v.sph * v.sphO); }
      }
      run(ring, 3.6, up ? 1 : .5);
      for (let j = 1; j < 9; j++) { const q = r * (.985 - .075 * j), h = 78 - 7 * j, m = -42; run(Array.from({ length: 30 }, (_, i) => { const a = (m - h + 2 * h * i / 29) * rad; return at(q * Math.cos(a), q * Math.sin(a)); }), 1.8, up ? .75 : .32); }
      if (up && sec.length) { fl(path(sec.map(pr), 1), GD, 0); let cur = []; const out = () => { if (cur.length > 1) st(path(cur.map(pr)), 6, 1, GD); cur = []; };      // where the sphere cuts the sheet
        sec.forEach(q => { const n = [q[0] - c[0], q[1] - c[1], q[2] - c[2]]; -n[1] * ce + n[2] * se > -.02 ? cur.push(q) : out(); }); out(); }
    };
    sph("down");
    /* ---- sheets ---- */
    const X = v.hx, Y = v.hy, sheet = (z, p, gr, s) => { if (p < .01) return; const c = [[-X, -Y, z], [X, -Y, z], [X, Y, z], [-X, Y, z]];
      fl(path(c.map(P), 1), LN, .055 * p); fl(path(c.map(P), 1), GD, .1 * v.lit * p);
      if (gr) for (let i = 1; i < 2 * X; i++) st(path(seg([-X + i, -Y, z], [-X + i, Y, z], 10, .01, i).map(P)), 1.4, p, LN, .2);
      if (gr) for (let i = 1; i < 2 * Y; i++) st(path(seg([-X, -Y + i, z], [X, -Y + i, z], 10, .01, i + 40).map(P)), 1.4, p, LN, .2);
      st(path(poly(c, s).map(P), 1), 3.6, p); };
    sheet(0, v.sheet, v.grid, 3); sheet(v.h2, v.sheet2, 0, 9);
    /* ---- the other people of Flatland ---- */
    const ng = (x, y, r, n, a) => Array.from({ length: n }, (_, i) => [x + r * Math.cos(a + i * 2 * Math.PI / n), y + r * Math.sin(a + i * 2 * Math.PI / n), 0]);
    if (v.world > .01) [[ng(1.5, .9, 1.35, 5, .3)], [ng(-.35, -1.75, .5, 3, .5)], [ng(2.9, -1.55, .55, 6, .2)], [ng(-2.7, 1.9, .5, 3, 2)], [ng(1, -2.1, .42, 5, 1)], [ng(1.25, 1.2, .34, 3, .1)], [ng(1.85, .55, .32, 6, .4)]].forEach(([c], i) => {
      const d = path(poly(c, i * 7).map(P), 1); st(d, 3, v.world, LN, .55 * (1 - v.lit)); if (v.lit > .01) { fl(d, GD, .16 * v.lit); st(d, 3.6, 1, GD, v.lit); } });
    /* ---- light that projects downwards: cube -> square -> line -> point ---- */
    const a = v.cs / 2, zb = v.cz, LY = -(Y - .55), PX = -(X - .75);
    if (v.psq > .01) { const c = [[-a, -a, 0], [a, -a, 0], [a, a, 0], [-a, a, 0]], d = path(poly(c, 5).map(P), 1); fl(d, GD, .32 * v.psq); st(d, 5, v.psq, GD); }
    dots([-a, -a, 0], [-a, LY, 0], v.pray, GD, .9); dots([a, -a, 0], [a, LY, 0], v.pray, GD, .9);
    if (v.pline > .01) st(path([[-a, LY, 0], [a, LY, 0]].map(P)), 10, v.pline, GD);
    dots([-a, LY, 0], [PX, LY, 0], v.pray2, GD, .9);
    if (v.ppt > .01) { const q = P([PX, LY, 0]); o += `<circle cx="${q[0]}" cy="${q[1]}" r="${13 * v.ppt}" fill="${GD}"/>`; }
    [[-a, -a], [a, -a], [a, a], [-a, a]].forEach(([x, y]) => dots([x, y, zb], [x, y, 0], v.rays, GD, .9));
    /* ---- cube ---- */
    if (v.cube > .01) { const q = (i, z) => [[-a, -a], [a, -a], [a, a], [-a, a]][i % 4].concat(z), zt = zb + v.cs, vw = rot([v.tx, v.ty, v.tz]);
      for (let i = 0; i < 4; i++) { const m = [[0, -1], [1, 0], [0, 1], [-1, 0]][i], n = m[0] * sa + m[1] * ca; if (-n * ce < .02) continue; const c = [q(i, zb), q(i + 1, zb), q(i + 1, zt), q(i, zt)], d = path(poly(c, i * 9).map(P), 1);
        fl(d, BG, v.cube); if (i === 1 || m[0]) for (let j = 1; j < 14; j++) { const t = j / 14, A = q(i, zb), B = q(i + 1, zb), xy = [A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t]; st(path(seg([...xy, zb + .04], [...xy, zt - .04], 8, .012, j).map(P)), 1.7, v.cube, LN, .6); } st(d, 3.6, v.cube); }
      const d = path(poly([q(0, zt), q(1, zt), q(2, zt), q(3, zt)], 60).map(P), 1); fl(d, BG, v.cube); fl(d, LN, .05 * v.cube);
      for (let i = 1; i < 16; i++) { const t = i / 8, A = t <= 1 ? [-a, -a + t * 2 * a] : [-a + (t - 1) * 2 * a, a], B = t <= 1 ? [-a + t * 2 * a, -a] : [a, -a + (t - 1) * 2 * a]; st(path(seg([...A, zt], [...B, zt], 8, .01, i).map(P)), 1.7, v.cube, LN, .42); }
      st(d, 4.2, v.cube); }
    /* ---- sight lines ---- */
    const h = v.qs / 2, ez = v.qz, eye = [v.qx + h * .62, v.qy + h * .1, ez];
    if (v.sight > .01) { const e = [v.qx + h, v.qy + h * .1, 0], R = Math.sqrt(Math.max(0, v.sr * v.sr - v.sz * v.sz)), dx = v.sx - e[0], dy = v.sy - e[1], L = Math.hypot(dx, dy), t = (L - R) / L; dots(e, [e[0] + dx * t, e[1] + dy * t, 0], v.sight, GD, 1, 4.5); }
    if (v.lift > .01) [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([x, y]) => dots([v.qx + x * h, v.qy + y * h, 0], [v.qx + x * h, v.qy + y * h, ez], 1, LN, .6 * v.lift));
    if (v.cone > .01) [[-X, -Y], [X, -Y], [X, Y], [-X, Y]].forEach(([x, y]) => { const A = P(eye), B = P([x, y, 0]); st(path([A, [A[0] + (B[0] - A[0]) * v.cone, A[1] + (B[1] - A[1]) * v.cone]]), 2.6, 1, GD, .85); });
    /* ---- the square ---- */
    if (v.sq > .01) { const c = [[-h, -h], [h, -h], [h, h], [-h, h]].map(([x, y]) => [v.qx + x, v.qy + y, ez]), d = path(poly(c, 30).map(P), 1); fl(d, BG, v.sq);
      for (let i = 1; i < 16; i++) { const t = i / 16 * 2, A = t <= 1 ? [-h, -h + t * 2 * h] : [-h + (t - 1) * 2 * h, h], B = t <= 1 ? [-h + t * 2 * h, -h] : [h, -h + (t - 1) * 2 * h]; st(path(seg([v.qx + A[0], v.qy + A[1], ez], [v.qx + B[0], v.qy + B[1], ez], 8, .01, i).map(P)), 1.7, v.sq, LN, .42); }
      st(d, 4.4, v.sq);
      if (v.eye > .01) { const e = (r, n = 28) => path(Array.from({ length: n }, (_, i) => P([eye[0] + r * Math.cos(i / n * 6.2832), eye[1] + r * Math.sin(i / n * 6.2832), ez])), 1); fl(e(.17 * v.eye), LN, 1); fl(e(.08 * v.eye), "#2c2b22", 1); } }
    sph("up");
    dots([v.qx, v.qy, 0], [v.qx, v.qy, 2.6], v.look, GD, 1, 4.5);
    if (v.look > .97) { const q = P([v.qx, v.qy, 2.6]), r = 17; st(`M${q[0] - r} ${q[1] - r}l${2 * r} ${2 * r}M${q[0] + r} ${q[1] - r}l${-2 * r} ${2 * r}`, 6, 1, GD); }
    /* ---- what the square sees ---- */
    if (v.panel > .01) { const x = v.px, y = v.py, w = 520, g = 200; fl(`M${x} ${y}h${w}v${g}h${-w}z`, "#2c2b22", .55 * v.panel); st(`M${x} ${y}h${w}v${g}h${-w}z`, 3, 1, LN, v.panel);
      const R = Math.sqrt(Math.max(0, v.sr * v.sr - v.sz * v.sz)) * 165; if (R > .5 && v.line > .01) st(`M${x + w / 2 - R} ${y + g / 2}h${2 * R}`, 9, 1, GD, v.panel * v.line); }
    /* ---- light through him ---- */
    if (v.beam > .01) [-34, -17, 0, 17, 34].forEach((d, i) => { const t = v.b0 + Math.abs(d) * .5, w = i === 2 ? 4 : 2.8, A = Math.min(1, v.beam / .4), B = Math.max(0, (v.beam - .6) / .4);
      st(`M${v.bx + d} ${t}V${t + (Math.abs(d) > 20 ? v.bh + 38 - t : v.bh - t) * A}`, w, 1, GD); if (B > 0) st(`M${v.bx + d} ${v.bf}V${v.bf + (v.b1 - v.bf) * B}`, w, 1, GD); });
    svg.innerHTML = o;
  }
  for (const k in v) Object.defineProperty(S, k, { get: () => v[k], set: x => { if (x !== v[k]) { v[k] = x; draw(); } } });
  draw(); return S;
}
