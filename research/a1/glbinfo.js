// Print glTF JSON summary of a GLB: node count, extensions, hierarchy sample, extras of a bone node.
const fs = require('fs');
const b = fs.readFileSync(process.argv[2]);
const len = b.readUInt32LE(12); const j = JSON.parse(b.slice(20, 20 + len).toString());
const nodes = j.nodes || [];
const parent = {}; nodes.forEach((n, i) => (n.children || []).forEach(c => (parent[c] = i)));
const path = i => (parent[i] !== undefined ? path(parent[i]) + ' > ' : '') + nodes[i].name;
const meshNodes = nodes.map((n, i) => i).filter(i => nodes[i].mesh !== undefined);
console.log(JSON.stringify({
  nodes: nodes.length, meshNodes: meshNodes.length, meshes: (j.meshes || []).length, materials: (j.materials || []).length,
  extensionsUsed: j.extensionsUsed, skins: (j.skins || []).length,
  samplePaths: meshNodes.slice(0, 3).map(path), sampleExtras: nodes[meshNodes[0]].extras,
}, null, 1));
