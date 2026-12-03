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
  // Full credit inside the file, since a downloaded GLB travels without the website (CC BY 4.0 s3(a)(1); BY-SA 2.1 JP s4).
  doc.getRoot().getAsset().copyright = licence === 'CC-BY-4.0'
    ? 'BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution 4.0 International ' +
      '(https://creativecommons.org/licenses/by/4.0/; source https://dbarchive.biosciencedbc.jp/en/bodyparts3d/). ' +
      'Ear ossicles: OpenEar dataset, Sieber D, Erfurt P, John S, Ribeiro dos Santos G, Schurzig D, Sorensen MS, Lenarz T, ' +
      'doi:10.5281/zenodo.1473724, CC BY 4.0. Modified: rebuilt as separate closed bones, rescaled, simplified; see credits.html of Bones Viewer.'
    : 'Hands, feet and costal cartilages 8-10: BodyParts3D surfaces from Wikimedia Commons, (c) The Database Center for Life Science, ' +
      'licensed under CC BY-SA 2.1 JP (https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en). Modified: rebuilt as separate ' +
      'closed bones, rescaled to published bone lengths, simplified; sesamoids are original shapes. This file is licensed CC BY-SA 2.1 JP.';
  await doc.transform(prune());
  doc.createExtension(EXTMeshoptCompression).setRequired(true)
    .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  const out = `${prefix}${suffix}.glb`;
  const bin = await io.writeBinary(doc);
  writeFileSync(out, bin);
  const nodes = doc.getRoot().listScenes()[0].listChildren().length;
  console.log(out, nodes, 'bones', (bin.length / 1e6).toFixed(2), 'MB');
}
