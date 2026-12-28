/* The climb from 0D to 5D (card type climb): one shot on one canvas. draw(t) depends only on t; the keyframes come from climb_keys() in build.py. */
const climb = (CL => {
if (!CL) return { ready: [] };
const EZ = { io: p => p < .5 ? 4*p*p*p : 1 - Math.pow(-2*p+2, 3)/2, out: p => 1-(1-p)*(1-p), sine: p => (1-Math.cos(Math.PI*p))/2, lin: p => p };
const val = (n, t) => { const a = CL.K[n]; let v = a[0]; for (let i = 1; i < a.length; i++) { const [s, d, to, e] = a[i]; if (t < s) break; v += (to - v) * EZ[e](Math.min(1, (t - s) / d)); } return v; };
const BONE = "#E7E5DD", GOLD = "#C8A050", SOFT = "#DDD9CD", CX = 1120, IM = {};
const load = u => new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = u; });
const cv = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; };
async function prep(n, src, ord) {
  const i = await load(src), W = i.naturalWidth, H = i.naturalHeight, c = cv(W, H), g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(i, 0, 0);
  const d = g.getImageData(0, 0, W, H), L = g.createImageData(W, H); let x0 = W, x1 = 0, y0 = H, y1 = 0;
  for (let p = 0; p < d.data.length; p += 4) { const a = d.data[p+3]; if (a > 40) { const x = p/4%W, y = p/4/W|0; if (x<x0) x0=x; if (x>x1) x1=x; if (y<y0) y0=y; if (y>y1) y1=y; }
    L.data[p]=231; L.data[p+1]=229; L.data[p+2]=221; L.data[p+3] = Math.max(0, Math.min(1, (d.data[p]-67)/164)) * a; }
  const lc = cv(W, H); lc.getContext("2d").putImageData(L, 0, 0); const o = { full: c, line: lc, W, H, x0, x1: x1+1, y0, y1: y1+1, fd: d };
  if (ord) { const oi = await load(ord), q = cv(W, H), qg = q.getContext("2d", { willReadFrequently: true }); qg.drawImage(oi, 0, 0, W, H); o.ord = qg.getImageData(0, 0, W, H).data; o.ld = L; o.pc = cv(W, H); o.out = qg.createImageData(W, H); }
  IM[n] = o;
}
const pen_ = (o, p, src) => { if (p >= 1) return src === "line" ? o.line : o.full; const s = (src === "line" ? o.ld : o.fd).data, d = o.out.data; d.set(s); for (let i = 3; i < s.length; i += 4) { const k = (p*1.06 - o.ord[i-3]/255)/.05; d[i] = k <= 0 ? 0 : k >= 1 ? s[i] : s[i]*k; } o.pc.getContext("2d").putImageData(o.out, 0, 0); return o.pc; };
/* a figure on any plane: F = feet on screen, r and u = screen vectors for one unit to the right and one up, h = height in units */
function fig(g, n, F, r, u, h, { src = "full", ink = 1, a = 1, cx } = {}) {
  const o = IM[n], s = h / (o.y1 - o.y0), mid = cx ?? (o.x0 + o.x1) / 2; if (a <= 0 || ink <= 0) return;
  g.save(); g.globalAlpha *= a; g.transform(r[0]*s, r[1]*s, -u[0]*s, -u[1]*s, F[0] + u[0]*h - r[0]*mid*s + u[0]*o.y0*s, F[1] + u[1]*h - r[1]*mid*s + u[1]*o.y0*s);
  g.drawImage(ink < 1 ? pen_(o, ink, src) : o[src], 0, 0); g.restore();
}
/* tree, fixed shape */
const TREE = (() => { let sd = 145; const R = () => (sd = sd*16807 % 2147483647) / 2147483647, S = [], X = 1230, B = 835, L0 = 225, len = [0, 160, 128, 104, 84, 66], sp = [0, 30, 21, 15, 11, 9];
  const grow = (x, y, an, n, id) => { if (n > 5) return; for (const d of [-1, 1]) { const a = an + d*(sp[n] + R()*4), l = len[n]*(.88 + R()*.24), r = a*Math.PI/180, X2 = x + l*Math.sin(r), Y2 = y - l*Math.cos(r); const me = id + (d < 0 ? "0" : "1"); S.push({ n, x, y, X: X2, Y: Y2, id: me }); grow(X2, Y2, a, n+1, me); } };
  grow(X, B - L0, 0, 1, ""); return { X, B, L0, S }; })();
const PICK = "10110";
function draw(g, t) {
  const v = n => val(n, t); g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, 1920, 1080); g.lineCap = g.lineJoin = "round";
  const st = (c, w, a, f) => { if (a <= 0) return; g.save(); g.globalAlpha *= a; g.strokeStyle = c; g.lineWidth = w; g.beginPath(); f(); g.stroke(); g.restore(); };
  const disc = (x, y, r, c, a = 1) => { if (r <= 0 || a <= 0) return; g.save(); g.globalAlpha *= a; g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); g.restore(); };
  const word = (s, x, y, p, font, c, al = "left", a = 1) => { if (p <= 0 || a <= 0) return; g.save(); g.globalAlpha = p*a; g.font = font; g.fillStyle = c; g.textAlign = al; g.textBaseline = "alphabetic"; g.fillText(s, x, y + 24*(1-p)); g.restore(); };
  const HL = z => `800 ${z}px "Headline"`, DM = z => `500 ${z}px "DM Sans"`;
  // ---- the scale on the left, 0D at the bottom
  const rail = v("rail"), ry = n => 790 - 124*n, cur = [0,1,2,3,4,5].filter(n => v("r"+n) > 0).pop();
  if (v("r0") > 0) st(BONE, 3, .55*v("r0"), () => { g.moveTo(150, ry(0)); g.lineTo(150, ry(rail)); });
  for (let n = 0; n < 6; n++) { const p = v("r"+n), q = v("w"+n), next = n < 5 ? v("r"+(n+1)) : 0; disc(150, ry(n), 10*p, BONE); disc(150, ry(n), 10*p, GOLD, 1-next);
    word(n+"D", 184, ry(n)+16, p, HL(46), "#fff", "left", 1 - .3*next); word(CL.WORDS[n], 268, ry(n)+15, q, DM(38), SOFT, "left", 1 - .3*next); }
  // ---- camera
  const el = v("el")*Math.PI/180, az = v("az")*Math.PI/180, k = v("k"), cy = v("cy"), ca = Math.cos(az), sa = Math.sin(az), ce = Math.cos(el), se = Math.sin(el);
  const P = (x, y, z) => { const X = x*ca - y*sa, Y = x*sa + y*ca; return [CX + k*X, cy - k*(z*ce + Y*se)]; };
  const leave = v("leave"), stay = 1 - leave;
  // ---- 0D
  const m0 = v("man0"); if (m0 > 0) { const h = 480*m0; fig(g, "man", [CX, 620 + 235*m0], [1,0], [0,-1], h, { ink: v("manink"), a: Math.min(1, m0*8) }); }
  // ---- 1D: line and walker
  const L = v("line"), hx = v("hx"), hy = v("wide"), dep = v("depth");
  if (L > 0 && hy <= 0) st(BONE, 9, 1, () => { g.moveTo(CX - 4*150*L, cy); g.lineTo(CX + 4*150*L, cy); });
  disc(CX + 4*150*L, cy, 14*v("dot"), GOLD);
  const wi = v("walkink");
  if (wi > 0) { const x = v("walkx"), pose = "walk" + (Math.floor(x/33 + .001) % 8 + 1);
    fig(g, pose, [CX - 140 + x, cy - 4], [1,0], [0,-1], 430, { ink: wi, cx: CL.walkhead[pose] * IM[pose].W }); }
  // ---- 2D and 3D: sheet, box, man
  const box = (dx, h, col, w, a, front) => { const q = (x, y, z) => { const p = P(x, y, z); return [p[0] + dx, p[1]]; }, e = (A, B) => { g.moveTo(...A); g.lineTo(...B); }, c = [[-1,-1],[1,-1],[1,1],[-1,1]].map(([a, b]) => [a*hx, b*hy]);
    const back = 3; /* az < 0: corner (-1,1) is the far one */
    if (h <= 0) return; if (!front) st(col, w*.7, a*.4, () => { e(q(...c[back], 0), q(...c[back], h)); });
    else { st(col, w, a, () => { for (const i of [0,1,2]) e(q(...c[i], 0), q(...c[i], h)); }); st(col, w, a, () => { c.forEach((p, i) => { const n = c[(i+1)%4]; e(q(...p, h), q(...n, h)); }); }); } };
  const sheet = (dx, col, w, a, fill, grid) => { const q = (x, y) => { const p = P(x, y, 0); return [p[0] + dx, p[1]]; };
    g.save(); g.globalAlpha *= a; g.beginPath(); for (const [a, b] of [[-1,-1],[1,-1],[1,1],[-1,1]]) g.lineTo(...q(a*hx, b*hy)); g.closePath(); g.globalAlpha *= fill; g.fillStyle = col; g.fill(); g.restore();
    if (grid > 0) st(col, 1.5, a*grid, () => { for (let i = 1; i < 8; i++) { const s = -1 + i/4; g.moveTo(...q(s*hx, -hy)); g.lineTo(...q(s*hx, hy)); g.moveTo(...q(-hx, s*hy)); g.lineTo(...q(hx, s*hy)); } });
    st(col, w, a, () => { [[-1,-1],[1,-1],[1,1],[-1,1],[-1,-1]].forEach(([a, b]) => g.lineTo(...q(a*hx, b*hy))); }); };
  const D = 236, ST = [["baby",1.35,"past2",-2],["boy",2.55,"past1",-1],["man",3.6,"now",0],["mid",3.6,"fut1",1],["old",3.35,"fut2",2]];
  const now = v("now"), bx = v("boxes")*stay, str = v("string"), small = Math.min(1, Math.max(0, (104-k)/20));
  const barY = 748, half = 2*D + 90, turn = v("turn");
  if (hy > 0 && bx > 0) {
    for (const [, , p, i] of ST) if (i && v(p) > 0) { const e = v(p), dx = i*D*e, a = .6*bx*Math.min(1, e*3); sheet(dx, BONE, 3, a, .06, 0); box(dx, dep, BONE, 3, a, false); }
    sheet(0, BONE, 9 - 4*Math.min(1, small + Math.min(1, dep)*.4), bx, .1, .3*(1-small)); box(0, dep, BONE, 5 - small, bx, false);
  }
  // the whole life as one body: copies between the five ages
  if (str > 0 && stay > 0) { const N = 6; for (let j = 0; j <= 4*N; j++) { if (j % N === 0) continue; const s = j/N, i = Math.floor(s), f = s - i, a = Math.max(0, Math.min(1, (str*1.15 - s/4)/.12)); if (!a) continue;
    const near = ST[f < .5 ? i : i+1], h = ST[i][1]*(1-f) + ST[i+1][1]*f; fig(g, near[0], [CX + (s-2)*D, cy], [1,0], [0,-1], h*k*ce, { src: "line", a: .17*a*stay }); } }
  for (const [n, h, p, i] of ST) if (i && v(p) > 0) { const e = v(p); fig(g, n, [CX + i*D*e, cy], [1,0], [0,-1], h*k*ce, { a: Math.min(1, e*3)*stay }); }
  // the man: lying on the sheet, then upright, then now, then at the foot of the tree
  const fi = v("flatink");
  if (fi > 0) { const s = v("stand"), th = s*Math.PI/2, face = s, yf = -1.8*(1-s), o = P(0,0,0), u3 = P(0, Math.cos(th), Math.sin(th)), u = [(u3[0]-o[0]), (u3[1]-o[1])], ang = -az*face, r3 = P(Math.cos(ang), Math.sin(ang), 0), r = [r3[0]-o[0], r3[1]-o[1]], F = P(0, yf, 0); F[1] += (830 - cy)*turn;
    fig(g, "man", F, r, u, 3.6, { src: "line", ink: fi }); if (s > 0) fig(g, "man", F, r, u, 3.6, { a: s }); }
  if (hy > 0 && bx > 0) { for (const [, , p, i] of ST) if (i && v(p) > 0) { const e = v(p); box(i*D*e, dep, BONE, 3, .6*bx*Math.min(1, e*3), true); } box(0, dep, BONE, 5 - small, bx, true); box(0, dep, GOLD, 5, now*bx, true); }
  // ---- 4D: the line of time, a progress bar
  const tr = v("tree");
  const gx = (TREE.X - CX)*turn, gy = (TREE.B - barY)*turn;
  if (str > 0) { const x0 = CX - half, hl = half - 90*turn, mx = CX + gx, my = barY + gy;
    st(BONE, 10 - 4*turn, 1, () => { g.moveTo(mx - hl, my); g.lineTo(mx - hl + 2*hl*str, my); });
    const pl = v("play"); if (pl > 0) { st(GOLD, 10, stay, () => { g.moveTo(x0, barY); g.lineTo(x0 + half*pl, barY); }); disc(x0 + half*pl + gx, barY + gy, 17*Math.min(1, pl*8), GOLD); } }
  const ly = 828; word("Past", CX - 1.5*D, ly, v("lp"), HL(46), "#fff", "center", stay); word("Present", CX, ly, v("ln"), HL(46), GOLD, "center", stay); word("Future", CX + 1.5*D, ly, v("lf"), HL(46), "#fff", "center", stay);
  // ---- 5D: every branch a choice
  const tk = v("trunk"); if (tk > 0) { st(BONE, 15, 1, () => { g.moveTo(TREE.X, TREE.B); g.lineTo(TREE.X, TREE.B - TREE.L0*tk); }); disc(TREE.X, TREE.B, 17, GOLD); }
  if (tr > 0) { const G = 5*tr; for (const s of TREE.S) { const p = Math.max(0, Math.min(1, G - (s.n - 1))); if (!p) continue; st(BONE, [0,11,8,6,4.6,3.8][s.n], 1, () => { g.moveTo(s.x, s.y); g.lineTo(s.x + (s.X-s.x)*p, s.y + (s.Y-s.y)*p); }); if (s.n === 5) disc(s.X, s.Y, 7*Math.max(0, p*2-1), BONE); }
    const pa = v("path")*6; if (pa > 0) { const q = [{ x: TREE.X, y: TREE.B, X: TREE.X, Y: TREE.B - TREE.L0 }]; for (let n = 1; n <= 5; n++) q.push(TREE.S.find(s => s.id === PICK.slice(0, n)));
      q.forEach((s, i) => { const p = Math.max(0, Math.min(1, pa - i)); if (p) st(GOLD, [15,12,10,8,7,6][i], 1, () => { g.moveTo(s.x, s.y); g.lineTo(s.x + (s.X-s.x)*p, s.y + (s.Y-s.y)*p); }); }); disc(q[5].X, q[5].Y, 15*Math.max(0, pa-5), GOLD); } }
}
const clock = { v: -1, get t() { return this.v; }, set t(t) { this.v = t; for (const c of document.querySelectorAll("canvas.climb")) if (t > +c.dataset.a - .1 && t < +c.dataset.b + .1) draw(c.getContext("2d"), t); } };
const f = n => `assets/img/${n}.png`;
return { clock, ready: [prep("man", f("man-1"), f("man-1.t")), prep("walk1", f("walk-1"), f("walk-1.t")), ...[2,3,4,5,6,7,8].map(i => prep("walk" + i, f("walk-" + i))), ...["baby","boy","mid","old"].map((n, i) => prep(n, f("ages-" + (i + 1))))] };
})(__CLIMB__);
