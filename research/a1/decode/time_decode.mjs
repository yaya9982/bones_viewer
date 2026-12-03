// Time full read+decode of GLBs in Node (desktop CPU, single thread, WASM decoders). Median of 3 runs.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import draco3d from 'draco3dgltf';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.decoder': await draco3d.createDecoderModule(), 'meshopt.decoder': MeshoptDecoder });
for (const f of process.argv.slice(2)) {
  const t = [];
  for (let i = 0; i < 3; i++) { const s = performance.now(); await io.read(f); t.push(performance.now() - s); }
  t.sort((a, b) => a - b); console.log(f.split(/[\\/]/).pop(), Math.round(t[1]) + ' ms');
}
