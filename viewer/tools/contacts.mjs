// Per-object "articulates with" lists from the geometry: two objects are listed if their concepts may articulate
// (data/concepts.json "art", made symmetric) AND their surfaces come within a threshold (exact point-to-triangle
// distance on the desktop GLBs). Writes `art` into public/data/structures.json. Run after tools/build_data.mjs.
// usage: node tools/contacts.mjs [--report]
import { readFileSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

// Bone surfaces come from MRI, so real joint spaces (cartilage) remain as gaps of a few mm; split joints are 0.2-1.5 mm.
export const CONTACT_MM = 6;

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const url = p => new URL('../' + p, import.meta.url);
const SJ = JSON.parse(readFileSync(url('public/data/structures.json')));
const C = JSON.parse(readFileSync(url('data/concepts.json'))); delete C._meta;
const S = SJ.structures;

// allowed concept pairs, symmetric
const allowed = new Set();
for (const [a, c] of Object.entries(C)) for (const b of c.art) { allowed.add(a + '|' + b); allowed.add(b + '|' + a); }

// world-space triangles per object (mm)
const geo = {};
for (const f of ['skeleton.glb', 'skeleton_bysa.glb']) {
  const doc = await io.read(url('public/models/' + f).pathname);
  for (const top of doc.getRoot().listScenes()[0].listChildren()) {
    const P = [], T = [];
    top.traverse(n => {
      const m = n.getMesh(); if (!m) return;
      const W = n.getWorldMatrix();
      for (const prim of m.listPrimitives()) {
        const a = prim.getAttribute('POSITION'), base = P.length / 3, v = [0, 0, 0];
        for (let i = 0; i < a.getCount(); i++) {
          a.getElement(i, v);
          P.push((W[0] * v[0] + W[4] * v[1] + W[8] * v[2] + W[12]) * 1000, (W[1] * v[0] + W[5] * v[1] + W[9] * v[2] + W[13]) * 1000, (W[2] * v[0] + W[6] * v[1] + W[10] * v[2] + W[14]) * 1000);
        }
        const idx = prim.getIndices();
        for (let i = 0; i < idx.getCount(); i++) T.push(base + idx.getScalar(i));
      }
    });
    const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < P.length; i++) { min[i % 3] = Math.min(min[i % 3], P[i]); max[i % 3] = Math.max(max[i % 3], P[i]); }
    geo[top.getName()] = { P: new Float64Array(P), T: new Uint32Array(T), min, max };
  }
}

// uniform grid of triangles for fast nearest-triangle queries
const CELL = CONTACT_MM;
function grid(g) {
  if (g.grid) return g.grid;
  const map = new Map();
  for (let t = 0; t < g.T.length; t += 3) {
    const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    for (let k = 0; k < 3; k++) for (let d = 0; d < 3; d++) { const x = g.P[3 * g.T[t + k] + d]; lo[d] = Math.min(lo[d], x); hi[d] = Math.max(hi[d], x); }
    for (let i = Math.floor(lo[0] / CELL); i <= Math.floor(hi[0] / CELL); i++)
      for (let j = Math.floor(lo[1] / CELL); j <= Math.floor(hi[1] / CELL); j++)
        for (let k = Math.floor(lo[2] / CELL); k <= Math.floor(hi[2] / CELL); k++) {
          const key = i + ',' + j + ',' + k; let l = map.get(key); if (!l) map.set(key, (l = [])); l.push(t);
        }
  }
  return (g.grid = map);
}
function ptTri(p, a, b, c) {   // squared distance point-triangle (Ericson, Real-Time Collision Detection 5.1.5)
  const sub = (u, v) => [u[0] - v[0], u[1] - v[1], u[2] - v[2]], dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a);
  const d1 = dot(ab, ap), d2 = dot(ac, ap); let q;
  if (d1 <= 0 && d2 <= 0) q = a;
  else {
    const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp);
    if (d3 >= 0 && d4 <= d3) q = b;
    else {
      const vc = d1 * d4 - d3 * d2;
      if (vc <= 0 && d1 >= 0 && d3 <= 0) { const v = d1 / (d1 - d3); q = [a[0] + v * ab[0], a[1] + v * ab[1], a[2] + v * ab[2]]; }
      else {
        const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp);
        if (d6 >= 0 && d5 <= d6) q = c;
        else {
          const vb = d5 * d2 - d1 * d6;
          if (vb <= 0 && d2 >= 0 && d6 <= 0) { const w = d2 / (d2 - d6); q = [a[0] + w * ac[0], a[1] + w * ac[1], a[2] + w * ac[2]]; }
          else {
            const va = d3 * d6 - d5 * d4;
            if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); q = [b[0] + w * (c[0] - b[0]), b[1] + w * (c[1] - b[1]), b[2] + w * (c[2] - b[2])]; }
            else { const den = 1 / (va + vb + vc), v = vb * den, w = vc * den; q = [a[0] + ab[0] * v + ac[0] * w, a[1] + ab[1] * v + ac[1] * w, a[2] + ab[2] * v + ac[2] * w]; }
          }
        }
      }
    }
  }
  const d = sub(p, q); return dot(d, d);
}
// minimum surface distance from A's vertices to B's triangles (capped at CONTACT_MM)
function dist(A, B) {
  const G = grid(B); let best = CONTACT_MM * CONTACT_MM;
  const v = i => [B.P[3 * i], B.P[3 * i + 1], B.P[3 * i + 2]];
  for (let i = 0; i < A.P.length; i += 3) {
    const p = [A.P[i], A.P[i + 1], A.P[i + 2]];
    if (p[0] < B.min[0] - CELL || p[0] > B.max[0] + CELL || p[1] < B.min[1] - CELL || p[1] > B.max[1] + CELL || p[2] < B.min[2] - CELL || p[2] > B.max[2] + CELL) continue;
    const ci = Math.floor(p[0] / CELL), cj = Math.floor(p[1] / CELL), ck = Math.floor(p[2] / CELL);
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) for (let dk = -1; dk <= 1; dk++) {
      const l = G.get((ci + di) + ',' + (cj + dj) + ',' + (ck + dk)); if (!l) continue;
      for (const t of l) { const d = ptTri(p, v(B.T[t]), v(B.T[t + 1]), v(B.T[t + 2])); if (d < best) best = d; }
    }
  }
  return Math.sqrt(best);
}
const boxGap = (a, b) => Math.sqrt([0, 1, 2].reduce((s, d) => s + Math.max(0, a.min[d] - b.max[d], b.min[d] - a.max[d]) ** 2, 0));

const ids = Object.keys(S), art = Object.fromEntries(ids.map(id => [id, []])), report = [];
for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) {
  const a = S[ids[i]], b = S[ids[j]];
  if (!allowed.has(a.concept + '|' + b.concept)) continue;
  if (a.side && b.side && a.side !== b.side && a.concept !== b.concept) continue;   // left bones meet left bones
  // a phalanx meets only its own ray: MC/MT k and the phalanges of digit k (fingers lie a few mm apart)
  const ray = s => (/(?:MC|MT|PP|MP|DP)(\d)/.exec(s.id) || [])[1];
  const isPh = s => /phalanx/.test(s.concept);
  if ((isPh(a) || isPh(b)) && ray(a) && ray(b) && ray(a) !== ray(b)) continue;
  const ga = geo[a.id], gb = geo[b.id];
  if (boxGap(ga, gb) >= CONTACT_MM) continue;
  const d = Math.min(dist(ga, gb), dist(gb, ga));
  if (d < CONTACT_MM) { art[a.id].push([b.id, d]); art[b.id].push([a.id, d]); report.push(`${a.id} - ${b.id}: ${d.toFixed(2)} mm`); }
}
for (const id of ids) S[id].art = art[id].sort((x, y) => x[1] - y[1]).map(x => x[0]);
writeFileSync(url('public/data/structures.json'), JSON.stringify(SJ));
const none = ids.filter(id => !S[id].art.length && C[S[id].concept].art.length);
console.log(`contacts: ${report.length} pairs under ${CONTACT_MM} mm; objects with allowed partners but none found: ${none.join(', ') || 'none'}`);
if (process.argv.includes('--report')) console.log(report.join('\n'));
