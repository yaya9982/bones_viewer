// The split GLBs: right bones per licence file, extras, lossless split, and anatomical left on +X.
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const S = JSON.parse(readFileSync(new URL('../../public/data/structures.json', import.meta.url))).structures;
const M = f => fileURLToPath(new URL('../../public/models/' + f, import.meta.url));

async function bones(file) {
  const doc = await io.read(M(file));
  const out = {};
  for (const top of doc.getRoot().listScenes()[0].listChildren()) {
    let sum = [0, 0, 0], n = 0, tris = 0, sz = 0;
    top.traverse(node => {
      const mesh = node.getMesh(); if (!mesh) return;
      const W = node.getWorldMatrix();
      for (const p of mesh.listPrimitives()) {
        const a = p.getAttribute('POSITION'), v = [0, 0, 0];
        tris += (p.getIndices()?.getCount() ?? a.getCount()) / 3;
        for (let i = 0; i < a.getCount(); i++) {
          a.getElement(i, v);
          sum[0] += W[0] * v[0] + W[4] * v[1] + W[8] * v[2] + W[12]; sz += W[2] * v[0] + W[6] * v[1] + W[10] * v[2] + W[14]; n++;
        }
      }
    });
    out[top.getName()] = { extras: top.getExtras(), cx: sum[0] / n, cz: sz / n, tris, ext: doc.getRoot().listExtensionsUsed().map(e => e.extensionName) };
  }
  return out;
}

for (const q of ['', '_lite']) {
  test(`skeleton${q}: licence split, extras, compression`, async () => {
    const by = await bones(`skeleton${q}.glb`), sa = await bones(`skeleton${q}_bysa.glb`);
    assert.equal(Object.keys(by).length + Object.keys(sa).length, 287);
    for (const [id, b] of Object.entries(by)) { assert.equal(S[id].licence, 'CC-BY-4.0', id); assert.equal(b.extras.id, id); assert.equal(b.extras.licence, 'CC-BY-4.0'); }
    for (const [id, b] of Object.entries(sa)) { assert.equal(S[id].licence, 'CC-BY-SA-2.1-JP', id); assert.equal(b.extras.licence, 'CC-BY-SA-2.1-JP'); }
    assert.ok(Object.values(by)[0].ext.includes('EXT_meshopt_compression'));
    const tris = [...Object.values(by), ...Object.values(sa)].reduce((s, b) => s + b.tris, 0);
    if (!q) assert.ok(tris > 800e3 && tris < 900e3, `desktop tris ${tris}`);
    else assert.ok(tris > 380e3 && tris < 480e3, `lite tris ${tris}`);
  });
}

test('anatomical left is on +X for every left/right pair (front view shows it on the viewer\'s right)', async () => {
  const all = { ...(await bones('skeleton.glb')), ...(await bones('skeleton_bysa.glb')) };
  let pairs = 0;
  for (const id of Object.keys(all)) {
    if (!id.endsWith('_L')) continue;
    const r = id.slice(0, -2) + '_R';
    assert.ok(all[r], r);
    assert.ok(all[id].cx > all[r].cx, `${id} x=${all[id].cx} should exceed ${r} x=${all[r].cx}`);
    pairs++;
  }
  assert.equal(pairs, 99);   // 287 objects - 89 midline objects = 198 = 99 pairs
  for (const t of ['21', '22', '23', '24', '25', '26', '27', '31', '32', '33', '34', '35', '36', '37'])  // FDI 2x/3x = patient's left
    assert.ok(all['Tooth_' + t].cx > 0, 'Tooth_' + t);
});

test('+Z is anterior: sternum, patellae, incisors and toes lie in front of the spine, femora and heels', async () => {
  const all = { ...(await bones('skeleton.glb')), ...(await bones('skeleton_bysa.glb')) };
  const front = (a, b) => assert.ok(all[a].cz > all[b].cz + 0.01, `${a} (z=${all[a].cz.toFixed(3)}) should be in front of ${b} (z=${all[b].cz.toFixed(3)})`);
  front('SternumBody', 'T6'); front('Patella_L', 'Femur_L'); front('Patella_R', 'Femur_R');
  front('Tooth_11', 'C2'); front('Frontal', 'Occipital'); front('MT1_L', 'Calcaneus_L'); front('Hyoid', 'C3');
});
