// Compare world-space vertex positions per bone between a source GLB and split outputs. Prints max deviation (mm).
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
function worldVerts(doc) {
  const out = {};
  for (const top of doc.getRoot().listScenes()[0].listChildren()) {
    const pts = [];
    top.traverse(n => {
      const m = n.getMesh(); if (!m) return;
      const W = n.getWorldMatrix();
      for (const p of m.listPrimitives()) {
        const a = p.getAttribute('POSITION'); const v = [0, 0, 0];
        for (let i = 0; i < a.getCount(); i++) {
          a.getElement(i, v);
          pts.push(W[0]*v[0]+W[4]*v[1]+W[8]*v[2]+W[12], W[1]*v[0]+W[5]*v[1]+W[9]*v[2]+W[13], W[2]*v[0]+W[6]*v[1]+W[10]*v[2]+W[14]);
        }
      }
    });
    out[top.getName()] = pts;
  }
  return out;
}
const [src, ...outs] = process.argv.slice(2);
const A = worldVerts(await io.read(src)); const B = {};
for (const o of outs) Object.assign(B, worldVerts(await io.read(o)));
let worst = 0, wn = '', nodes = 0;
for (const k in A) {
  const a = A[k], b = B[k]; if (!b) throw new Error('missing ' + k);
  if (a.length !== b.length) throw new Error(`vertex count differs for ${k}: ${a.length} vs ${b.length}`);
  for (let i = 0; i < a.length; i++) { const d = Math.abs(a[i] - b[i]); if (d > worst) { worst = d; wn = k; } }
  nodes++;
}
console.log(`nodes ${nodes}, max vertex deviation ${(worst * 1000).toFixed(4)} mm (${wn})`);
if (worst > 1e-4) process.exit(1);
