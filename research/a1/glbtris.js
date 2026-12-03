// Count rendered triangles, mesh nodes and size of each GLB given on the command line (reads JSON chunk only).
const fs = require('fs'), zlib = require('zlib');
for (const f of process.argv.slice(2)) {
  const b = fs.readFileSync(f); const j = JSON.parse(b.slice(20, 20 + b.readUInt32LE(12)).toString());
  const meshTris = (j.meshes || []).map(m => m.primitives.reduce((s, p) =>
    s + (p.indices !== undefined ? j.accessors[p.indices].count : j.accessors[p.attributes.POSITION].count) / 3, 0));
  const nodes = (j.nodes || []).filter(n => n.mesh !== undefined);
  const tris = nodes.reduce((s, n) => s + meshTris[n.mesh], 0);
  const gz = zlib.gzipSync(b, { level: 6 }).length;
  console.log([f.split(/[\\/]/).pop(), 'meshNodes=' + nodes.length, 'tris=' + Math.round(tris),
    'MB=' + (b.length / 1e6).toFixed(2), 'gzMB=' + (gz / 1e6).toFixed(2), 'ext=' + (j.extensionsUsed || []).join('+')].join('\t'));
}
