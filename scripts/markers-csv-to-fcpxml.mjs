#!/usr/bin/env node
/**
 * markers-csv-to-fcpxml.mjs
 *
 * Turns a HyperFrames `premiere-markers.csv` into a Final Cut Pro 7 XML that
 * Premiere Pro imports natively (File > Import). Premiere can only EXPORT
 * markers to CSV — there is no CSV import — so XML is the no-plugin route.
 *
 * Usage:
 *   node scripts/markers-csv-to-fcpxml.mjs "<title-cards project dir>" [--mode=cuts|markers] [--offset=auto|0|1]
 *
 * MODES
 *   cuts    (default) The pre-cut timeline. Emits ONE clipitem per card, each a
 *           subclip of the full-length render spanning exactly that card's
 *           in/out, parked at its own timecode. The black between cards is
 *           simply never included — no razoring, no ripple-deleting. Drop the
 *           clips on a track above the edit and every card is already in sync.
 *
 *   markers The older reference build: the whole render as one clip on V1 with
 *           one duration marker per card. Use when you want to eyeball timings
 *           rather than cut.
 *
 * BUFFER
 *   This script does not compute the hold buffer — it copies whatever In/Out the
 *   CSV carries. emit-markers-csv.mjs writes Out = spokenEnd + HOLD by default,
 *   so the +2s pad ships INSIDE each cut and is trimmable on the timeline. If a
 *   clip looks short, re-check that the CSV was emitted without --spoken-out.
 *
 * OFFSET
 *   Defaults to `auto`: the renderer's leading-frame behaviour is VERSION-DEPENDENT
 *   (hyperframes 0.7.28 emits none; older pipelines emitted one), so the offset is
 *   MEASURED from the render — blackdetect finds the first picture frame and the
 *   offset falls out of where the first card starts. Force it with --offset=0 / 1 / -1.
 *   Always confirm with: node scripts/verify-cuts.mjs "<project dir>"
 *
 * Auto-detects fps / dimensions / frame count from the render via ffprobe.
 * Writes `premiere-cuts.xml` (cuts mode) or `premiere-markers.xml` (markers mode).
 * The chosen offset is recorded in the XML as an <!-- offset=N --> comment so
 * verify-cuts.mjs can report the correction relative to it.
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync, spawnSync } from 'node:child_process';

const args = process.argv.slice(2);
const DIR = args.find(a => !a.startsWith('--'));
const flag = (name, def) => {
  const hit = args.find(a => a.startsWith(`--${name}=`));
  return hit === undefined ? def : hit.split('=').slice(1).join('=');
};
const MODE = flag('mode', 'cuts');
const OFFSET_ARG = flag('offset', 'auto');

if (!DIR || !fs.existsSync(DIR)) {
  console.error('Usage: node markers-csv-to-fcpxml.mjs "<title-cards project dir>" [--mode=cuts|markers] [--offset=auto|0|1]');
  process.exit(1);
}
if (!['cuts', 'markers'].includes(MODE)) { console.error(`Unknown --mode=${MODE} (use cuts or markers)`); process.exit(1); }

const CSV = path.join(DIR, 'premiere-markers.csv');
if (!fs.existsSync(CSV)) { console.error(`No premiere-markers.csv in ${DIR}`); process.exit(1); }
const OUT = path.join(DIR, MODE === 'cuts' ? 'premiere-cuts.xml' : 'premiere-markers.xml');

// --- locate the rendered mp4 -------------------------------------------------
const rendersDir = path.join(DIR, 'renders');
const mp4s = fs.existsSync(rendersDir)
  ? fs.readdirSync(rendersDir).filter(f => f.endsWith('.mp4')).map(f => path.join(rendersDir, f))
  : [];
if (!mp4s.length) { console.error(`No .mp4 found in ${rendersDir}`); process.exit(1); }
const MP4 = mp4s.sort((a, b) => fs.statSync(b).size - fs.statSync(a).size)[0]; // biggest = full-length render

// --- probe it ----------------------------------------------------------------
const probe = execFileSync('ffprobe', [
  '-v', 'error', '-select_streams', 'v:0',
  '-show_entries', 'stream=r_frame_rate,width,height,nb_frames',
  '-of', 'default=noprint_wrappers=1', MP4,
]).toString();
const get = k => (probe.match(new RegExp(`^${k}=(.*)$`, 'm')) || [])[1];
const [num, den] = get('r_frame_rate').split('/').map(Number);
const FPS = Math.round(num / den);
const W = Number(get('width')), H = Number(get('height')), TOTAL = Number(get('nb_frames'));

// --- minimal RFC4180 CSV parser ---------------------------------------------
function parseCSV(text) {
  const rows = []; let row = [], field = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"') { if (text[i + 1] === '"') { field += '"'; i++; } else q = false; }
      else field += c;
    } else if (c === '"') q = true;
    else if (c === ',') { row.push(field); field = ''; }
    else if (c === '\n') { row.push(field); rows.push(row); row = []; field = ''; }
    else if (c !== '\r') field += c;
  }
  if (field.length || row.length) { row.push(field); rows.push(row); }
  return rows.filter(r => r.some(f => f.trim() !== ''));
}

const tc2f = tc => { const [h, m, s, f] = tc.trim().split(':').map(Number); return ((h * 60 + m) * 60 + s) * FPS + f; };
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

const rows = parseCSV(fs.readFileSync(CSV, 'utf8'));
const header = rows.shift();
const iName = header.indexOf('Marker Name'), iDesc = header.indexOf('Description');
const iIn = header.indexOf('In'), iOut = header.indexOf('Out');

// --- resolve the frame offset -------------------------------------------------
// The renderer's leading-frame behaviour is VERSION-DEPENDENT: hyperframes 0.7.28
// emits no leading frame (offset 0); older pipelines emitted one (offset +1), which
// is why +1 used to be hardcoded. Measuring beats assuming, so `auto` (the default)
// finds the render's first picture frame with blackdetect and derives the offset
// from where the first card actually starts. Pass a number to force it.
function blackdetectStderr(mp4) {
  // execFileSync returns STDOUT only, and blackdetect writes its findings to
  // STDERR while exiting 0 — so capture stderr explicitly with spawnSync.
  const r = spawnSync('ffmpeg', [
    '-v', 'info', '-i', mp4,
    '-vf', 'blackdetect=d=0.03:pic_th=0.98:pix_th=0.05',
    '-an', '-f', 'null', '-',
  ], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return String(r.stderr || '');
}

function blackRuns(mp4) {
  return [...blackdetectStderr(mp4).matchAll(/black_start:([\d.]+)\s+black_end:([\d.]+)/g)]
    .map(m => [Number(m[1]), Number(m[2])])
    .sort((a, b) => a[0] - b[0]);
}

function detectOffset(firstCardInFrame) {
  const blacks = blackRuns(MP4);
  // First picture frame = end of a black run starting at 0, else frame 0.
  const leadingBlack = blacks.find(b => b[0] <= 0.001);
  const firstPictureFrame = leadingBlack ? Math.round(leadingBlack[1] * FPS) : 0;
  if (!Number.isFinite(firstPictureFrame)) return null;

  const delta = firstPictureFrame - firstCardInFrame;
  // Sanity: a real offset is 0 or +/-1. Anything larger means blackdetect latched
  // onto something else (a dark opening card, a fade) - don't trust it.
  if (Math.abs(delta) > 1) return null;
  return delta;
}

const rawFirstIn = rows.length ? tc2f(rows[0][iIn]) : 0;
let OFFSET;
let offsetSource;
if (OFFSET_ARG === 'auto') {
  const detected = detectOffset(rawFirstIn);
  if (detected === null) {
    OFFSET = 1;
    offsetSource = 'auto-detect inconclusive, fell back to +1 — RUN verify-cuts.mjs';
  } else {
    OFFSET = detected;
    offsetSource = 'measured from the render';
  }
} else {
  OFFSET = Number(OFFSET_ARG);
  if (!Number.isFinite(OFFSET)) { console.error(`Bad --offset=${OFFSET_ARG} (use a number or "auto")`); process.exit(1); }
  offsetSource = 'forced by --offset';
}

const cards = rows
  .map(r => ({
    name: r[iName], comment: r[iDesc],
    in: Math.max(0, tc2f(r[iIn]) + OFFSET),
    out: Math.min(TOTAL, tc2f(r[iOut]) + OFFSET),
  }))
  .filter(c => c.out > c.in)
  .sort((a, b) => a.in - b.in);

// overlaps would be invalid on a single track — clamp defensively
let clamped = 0;
for (let i = 1; i < cards.length; i++) {
  if (cards[i - 1].out > cards[i].in) { cards[i - 1].out = cards[i].in; clamped++; }
}

// --- emit --------------------------------------------------------------------
// MUST be absolute — a relative pathurl imports as OFFLINE MEDIA in Premiere.
const fileURL = 'file://localhost' + encodeURI(path.resolve(MP4)).replace(/#/g, '%23');
const rate = `<rate><timebase>${FPS}</timebase><ntsc>FALSE</ntsc></rate>`;
const base = path.basename(MP4);
// Name the sequence after the video. Always resolve first — a bare "." would
// otherwise yield a sequence literally named ". - Title Cards (cut)".
// If the project dir has a generic name, fall back to its parent (the layout
// used by `<video>/title-cards/`); otherwise the project dir IS the video name.
const absDir = path.resolve(DIR);
const dirName = path.basename(absDir);
const GENERIC = new Set(['title-cards', 'titlecards', 'cards', 'project', 'build', '.']);
const videoName = GENERIC.has(dirName.toLowerCase())
  ? path.basename(path.dirname(absDir))
  : dirName;
const seqName = `${videoName} - Title Cards${MODE === 'cuts' ? ' (cut)' : ' Markers'}`;

// The <file> element is declared in full on first use, then referenced by id.
const fileFull = `<file id="file-titlecards">
              <name>${esc(base)}</name>
              <pathurl>${fileURL}</pathurl>
              ${rate}
              <duration>${TOTAL}</duration>
              <media><video><samplecharacteristics>${rate}<width>${W}</width><height>${H}</height></samplecharacteristics></video></media>
            </file>`;

let trackBody, markerBody = '';

if (MODE === 'cuts') {
  trackBody = cards.map((c, i) => `          <clipitem id="card-${i + 1}">
            <name>${esc(String(i + 1).padStart(3, '0'))} ${esc(c.name)}</name>
            <duration>${TOTAL}</duration>
            ${rate}
            <start>${c.in}</start><end>${c.out}</end>
            <in>${c.in}</in><out>${c.out}</out>
            ${i === 0 ? fileFull : '<file id="file-titlecards"/>'}
          </clipitem>`).join('\n');
} else {
  trackBody = `          <clipitem id="clip-titlecards">
            <name>${esc(base)}</name>
            <duration>${TOTAL}</duration>
            ${rate}
            <start>0</start><end>${TOTAL}</end><in>0</in><out>${TOTAL}</out>
            ${fileFull}
          </clipitem>`;
  markerBody = '\n' + cards.map(c => `    <marker>
      <name>${esc(c.name)}</name>
      <comment>${esc(c.comment)}</comment>
      <in>${c.in}</in>
      <out>${c.out}</out>
    </marker>`).join('\n');
}

const xml = `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<!-- offset=${OFFSET} -->
<xmeml version="4">
  <sequence id="seq-title-cards">
    <name>${esc(seqName)}</name>
    <duration>${TOTAL}</duration>
    ${rate}
    <timecode>${rate}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>
    <media>
      <video>
        <format><samplecharacteristics>${rate}<width>${W}</width><height>${H}</height><pixelaspectratio>square</pixelaspectratio></samplecharacteristics></format>
        <track>
${trackBody}
        </track>
      </video>
    </media>${markerBody}
  </sequence>
</xmeml>
`;

fs.writeFileSync(OUT, xml);

const contentFrames = cards.reduce((n, c) => n + (c.out - c.in), 0);
console.log(`mode=${MODE}  ${cards.length} cards -> ${OUT}`);
console.log(`  source: ${base}  ${W}x${H} @ ${FPS}fps, ${TOTAL} frames`);
console.log(`  offset: ${OFFSET >= 0 ? '+' : ''}${OFFSET} frame(s) (${offsetSource})${clamped ? `   clamped overlaps: ${clamped}` : ''}`);
if (MODE === 'cuts') {
  console.log(`  card frames: ${contentFrames} of ${TOTAL} (${(contentFrames / TOTAL * 100).toFixed(1)}% content) — ${(100 - contentFrames / TOTAL * 100).toFixed(1)}% black excluded`);
}
console.log(`  first in: ${cards[0].in}f   last out: ${cards[cards.length - 1].out}f`);
