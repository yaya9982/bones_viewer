// Splits a gltfpack'd skeleton GLB into a CC BY 4.0 file and a CC BY-SA 2.1 JP file (hands, feet, CC8_10),
// so the ShareAlike meshes stay separable (research/PLAN.md, licensing). Writes `id` and `licence` extras on every
// bone node and re-encodes with meshopt (EXT_meshopt_compression, same as gltfpack -cc).
// usage: node tools/split_glb.mjs <in.glb> <out_prefix>   e.g. ../research/a3/poc/full.glb public/models/skeleton
import { readFileSync, writeFileSync } from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { cloneDocument, prune } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const [, , input, prefix] = process.argv;
if (!input || !prefix) { console.error('usage: node tools/split_glb.mjs <in.glb> <out_prefix>'); process.exit(2); }
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const { structures } = JSON.parse(readFileSync(new URL('../public/data/structures.json', import.meta.url), 'utf8'));
const src = await io.read(input);
const tops = src.getRoot().listScenes()[0].listChildren();
const missing = tops.map(n => n.getName()).filter(n => !structures[n]);
if (missing.length) throw new Error('GLB nodes without a structure record: ' + missing.join(', '));
const absent = Object.keys(structures).filter(id => !tops.some(n => n.getName() === id));
if (absent.length) throw new Error('Structures missing from GLB: ' + absent.join(', '));

for (const [suffix, licence] of [['', 'CC-BY-4.0'], ['_bysa', 'CC-BY-SA-2.1-JP']]) {
  const doc = cloneDocument(src);
  for (const n of doc.getRoot().listScenes()[0].listChildren()) {
    const s = structures[n.getName()];
    if (s.licence !== licence) { n.listChildren().forEach(c => c.dispose()); n.dispose(); continue; }
    n.setExtras({ id: s.id, region: s.region, licence: s.licence });
  }
  doc.getRoot().getAsset().copyright = licence === 'CC-BY-4.0'
    ? 'BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0; ossicles: OpenEar (Sieber et al. 2019), CC BY 4.0. Modified. See credits.html.'
    : 'BodyParts3D surfaces via Wikimedia Commons, (c) The Database Center for Life Science, CC BY-SA 2.1 JP. Modified. This file is CC BY-SA 2.1 JP. See credits.html.';
  await doc.transform(prune());
  doc.createExtension(EXTMeshoptCompression).setRequired(true)
    .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const out = `${prefix}${suffix}.glb`;
  const bin = await io.writeBinary(doc);
  writeFileSync(out, bin);
  const nodes = doc.getRoot().listScenes()[0].listChildren().length;
  console.log(out, nodes, 'bones', (bin.length / 1e6).toFixed(2), 'MB');
}
