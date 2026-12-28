#!/usr/bin/env node
/**
 * verify-cuts.mjs
 *
 * Proves premiere-cuts.xml against the actual pixels of the render.
 *
 *   node scripts/verify-cuts.mjs "<title-cards project dir>"
 *
 * It does NOT trust the composition, the CSV, or the frame-offset assumption.
 * It runs ffmpeg's blackdetect once over the finished MP4 to find where the
 * render genuinely has picture, then checks every cut in the XML against those
 * intervals:
 *
 *   • does the cut start on the card's FIRST picture frame (not one late)?
 *   • does the cut end on its LAST picture frame (no black tail, no truncated buffer)?
 *   • is any cut sitting partly or wholly on black?
 *
 * On a mismatch it reports the exact frame offset that would fix every cut, so
 * you can re-run markers-csv-to-fcpxml.mjs with the right --offset instead of
 * guessing. Exits nonzero if anything is wrong.
 *
 * Why this exists: the leading-frame behaviour of the HyperFrames renderer is
 * version-dependent. On 0.7.28 there is no leading frame (offset 0); older
 * pipelines emitted one (offset +1). Measure, never assume.
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync, spawnSync } from 'node:child_process';

const args = process.argv.slice(2);
const DIR = args.find(a => !a.startsWith('--'));
const flag = (n, d) => {
  const hit = args.find(a => a.startsWith(`--${n}=`));
  return hit === undefined ? d : hit.split('=').slice(1).join('=');
};
const XML_NAME = flag('xml', 'premiere-cuts.xml');
const TOL = Number(flag('tol', 1)); // frames of slack before a boundary is called wrong

if (!DIR || !fs.existsSync(DIR)) {
  console.error('Usage: node verify-cuts.mjs "<title-cards project dir>" [--xml=premiere-cuts.xml] [--tol=1]');
  process.exit(1);
}

const XML = path.join(DIR, XML_NAME);
if (!fs.existsSync(XML)) { console.error(`No ${XML_NAME} in ${DIR} — generate it first.`); process.exit(1); }
const xml = fs.readFileSync(XML, 'utf8');

// --- locate the render (same rule as the generator: biggest mp4 in renders/) --
const rendersDir = path.join(DIR, 'renders');
const mp4s = fs.existsSync(rendersDir)
  ? fs.readdirSync(rendersDir).filter(f => f.endsWith('.mp4')).map(f => path.join(rendersDir, f))
  : [];
if (!mp4s.length) { console.error(`No .mp4 in ${rendersDir}`); process.exit(1); }
const MP4 = mp4s.sort((a, b) => fs.statSync(b).size - fs.statSync(a).size)[0];

// --- the XML's own media reference must point at that file --------------------
const pathurl = (xml.match(/<pathurl>([^<]*)<\/pathurl>/) || [])[1] || '';
const problems = [];
if (!pathurl.startsWith('file://localhost/')) {
  problems.push(`<pathurl> is not absolute (${pathurl.slice(0, 60)}…) — clips will import OFFLINE.`);
}
const referenced = decodeURI(pathurl.replace(/^file:\/\/localhost/, ''));
if (referenced && fs.existsSync(referenced)) {
  if (path.resolve(referenced) !== path.resolve(MP4)) {
    problems.push(`<pathurl> points at ${path.basename(referenced)} but the render here is ${path.basename(MP4)}.`);
  }
} else if (referenced) {
  problems.push(`<pathurl> target does not exist on disk: ${referenced}`);
}

// --- probe ---------------------------------------------------------------------
const probe = execFileSync('ffprobe', [
  '-v', 'error', '-select_streams', 'v:0',
  '-show_entries', 'stream=r_frame_rate,nb_frames', '-of', 'default=noprint_wrappers=1', MP4,
]).toString();
const [num, den] = (probe.match(/^r_frame_rate=(.*)$/m) || [, '30/1'])[1].split('/').map(Number);
const FPS = Math.round(num / den);
const TOTAL = Number((probe.match(/^nb_frames=(.*)$/m) || [, '0'])[1]);

// --- the cuts in the XML -------------------------------------------------------
const cuts = [...xml.matchAll(/<start>(\d+)<\/start><end>(\d+)<\/end>/g)]
  .map((m, i) => ({ i: i + 1, in: Number(m[1]), out: Number(m[2]) }));
if (!cuts.length) { console.error('No <start>/<end> clip pairs found in the XML.'); process.exit(1); }

// --- where the render ACTUALLY has picture ------------------------------------
// One blackdetect pass. pic_th 0.98 so a near-black frame still counts as black;
// pix_th 0.05 keeps the soil ground (#413E35, luma ~62) firmly on the picture side.
// blackdetect reports on STDERR and exits 0, so spawnSync (not execFileSync).
const detRun = spawnSync('ffmpeg', [
  '-v', 'info', '-i', MP4,
  '-vf', 'blackdetect=d=0.03:pic_th=0.98:pix_th=0.05',
  '-an', '-f', 'null', '-',
], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });

const blacks = [...String(detRun.stderr || '').matchAll(/black_start:([\d.]+)\s+black_end:([\d.]+)/g)]
  .map(m => [Number(m[1]), Number(m[2])])
  .sort((a, b) => a[0] - b[0]);

// Complement the black runs to get picture intervals, in frames.
const durSec = TOTAL / FPS;
const picture = [];
let cursor = 0;
for (const [bs, be] of blacks.sort((a, b) => a[0] - b[0])) {
  if (bs > cursor + 1e-6) picture.push([Math.round(cursor * FPS), Math.round(bs * FPS)]);
  cursor = Math.max(cursor, be);
}
if (cursor < durSec - 1e-6) picture.push([Math.round(cursor * FPS), TOTAL]);

if (!picture.length) {
  console.error('blackdetect found NO picture at all — the render is entirely black. Check the composition.');
  process.exit(1);
}

// --- compare -------------------------------------------------------------------
// A picture interval does NOT map 1:1 to a cut. Back-to-back cards hard-swap with
// no black between them, so blackdetect sees ONE continuous picture region that
// several consecutive cuts share. So: group the cuts by the region they sit in,
// then require that the GROUP tiles its region exactly —
//   • the group's first cut starts at the region start,
//   • its last cut ends at the region end,
//   • consecutive cuts inside it are contiguous (no black gap, no overlap).
// Any constant difference at the region boundaries IS the frame offset.
const rows = [];
const deltas = [];
const groups = new Map(); // region index -> cuts in it

for (const c of cuts) {
  let bestIdx = -1, bestOv = 0;
  picture.forEach(([ps, pe], idx) => {
    const ov = Math.min(c.out, pe) - Math.max(c.in, ps);
    if (ov > bestOv) { bestOv = ov; bestIdx = idx; }
  });
  if (bestIdx < 0) { rows.push({ ...c, verdict: 'ON BLACK', dIn: null, dOut: null }); continue; }
  if (!groups.has(bestIdx)) groups.set(bestIdx, []);
  groups.get(bestIdx).push(c);
}

for (const [idx, group] of groups) {
  const [ps, pe] = picture[idx];
  group.sort((a, b) => a.in - b.in);
  group.forEach((c, k) => {
    const first = k === 0, last = k === group.length - 1;
    // Boundary deltas only where the cut genuinely touches the region edge; an
    // interior seam is checked against its neighbour instead.
    const dIn = first ? c.in - ps : c.in - group[k - 1].out;
    const dOut = last ? c.out - pe : 0;
    if (first) deltas.push(c.in - ps);
    if (last) deltas.push(c.out - pe);
    const ok = Math.abs(dIn) <= Math.max(0, TOL - 1) && Math.abs(dOut) <= Math.max(0, TOL - 1);
    rows.push({
      ...c, dIn, dOut, p: [ps, pe],
      verdict: ok ? 'ok' : (first || last ? 'shifted' : 'gap/overlap vs previous cut'),
    });
  });
}
rows.sort((a, b) => a.i - b.i);

// The single offset that would zero out the boundaries.
const mode = (arr) => {
  const tally = new Map();
  for (const v of arr) tally.set(v, (tally.get(v) || 0) + 1);
  return [...tally.entries()].sort((a, b) => b[1] - a[1])[0];
};
const [commonDelta, commonCount] = deltas.length ? mode(deltas) : [0, 0];

// --- structural checks ---------------------------------------------------------
for (let i = 1; i < cuts.length; i++) {
  if (cuts[i - 1].out > cuts[i].in) problems.push(`cuts ${i} and ${i + 1} overlap (${cuts[i - 1].out} > ${cuts[i].in}).`);
}
if (cuts[cuts.length - 1].out > TOTAL) problems.push(`last cut ends at ${cuts[cuts.length - 1].out}f, past the render's ${TOTAL} frames.`);

// --- report --------------------------------------------------------------------
console.log(`\n[verify-cuts] ${path.basename(MP4)}  ${TOTAL} frames @ ${FPS}fps`);
console.log(`[verify-cuts] ${cuts.length} cuts in ${XML_NAME}  |  ${picture.length} picture interval(s) detected in the render\n`);

const bad = rows.filter(r => r.verdict !== 'ok');
const show = bad.length ? bad.slice(0, 12) : rows.slice(0, 5);
console.log('   #    cut in/out      picture in/out    Δin   Δout   verdict');
for (const r of show) {
  const p = r.p ? `${String(r.p[0]).padStart(6)}/${String(r.p[1]).padStart(6)}` : '     —/—    ';
  console.log(
    `  ${String(r.i).padStart(3)}  ${String(r.in).padStart(6)}/${String(r.out).padStart(6)}    ${p}   ` +
    `${String(r.dIn ?? '—').padStart(4)}  ${String(r.dOut ?? '—').padStart(5)}   ${r.verdict}`
  );
}
if (bad.length > 12) console.log(`  … and ${bad.length - 12} more shifted cut(s)`);

console.log('');
if (bad.length === 0 && problems.length === 0) {
  console.log(`✓ every cut lands exactly on picture — no black frames included, no card frames dropped.`);
  console.log(`✓ buffer preserved: each cut runs to the end of its card's hold.\n`);
  process.exit(0);
}

for (const p of problems) console.log(`  ✗ ${p}`);
if (bad.length) {
  console.log(`  ✗ ${bad.length}/${cuts.length} cut(s) do not line up with the render's picture.`);
  if (commonCount >= deltas.length / 2 && commonDelta !== 0) {
    const cur = Number((xml.match(/<!--\s*offset=(-?\d+)\s*-->/) || [, 'unknown'])[1]);
    console.log(
      `\n  → Every boundary is off by ${commonDelta > 0 ? '+' : ''}${commonDelta} frame(s).\n` +
      `    Regenerate with an offset ${commonDelta > 0 ? 'reduced' : 'increased'} by ${Math.abs(commonDelta)}:\n` +
      `      node scripts/markers-csv-to-fcpxml.mjs "${DIR}" --offset=${(Number.isFinite(cur) ? cur : 1) - commonDelta}\n` +
      `    (or --offset=auto to measure it from the render automatically)`
    );
  }
}
console.log('');
process.exit(1);
