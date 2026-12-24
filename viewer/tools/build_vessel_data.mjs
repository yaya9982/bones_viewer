// Builds public/data/vessels/structures.json + concepts.json for the vessel viewer (?view=vessels), same shape as the bone data.
// Input: build/vessels_raw.glb.meta.json ([fj, BodyParts3D name, artery|vein, nearest bone, tris] per node, from
// tools/blender/export_vessels.py). Regions come from the name (heart, lungs, liver, brain) or else the nearest bone.
// Run: node tools/build_vessel_data.mjs
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = p => JSON.parse(readFileSync(join(ROOT, p), 'utf8'));
const meta = read('build/vessels_raw.glb.meta.json');
const bones = read('public/data/structures.json').structures;

const REGIONS = { head_neck: 'Head and brain', heart: 'Heart', lungs: 'Lungs', thorax: 'Chest', abdomen: 'Abdomen and liver',
  pelvis: 'Pelvis', upper_limb: 'Shoulder and arm', hand: 'Hand', lower_limb: 'Leg', foot: 'Foot' };
const LIMB = { upper_limb: 'upper_limb', hand: 'hand', lower_limb: 'lower_limb', foot: 'foot' };
function region(name, bone) {
  const b = bones[bone]?.region;
  if (b === 'head') return 'head_neck';
  if (/coronary|cardiac|interventricular|conus|ventricul|atrial/.test(name)) return 'heart';
  if (/hepatic|portal|caudate lobe/.test(name)) return 'abdomen';
  if (/pulmonary|bronch|lingul|segmental|basal|apical/.test(name) && !/renal/.test(name)) return 'lungs';
  if (LIMB[b] && !(b === 'upper_limb' && /^(Scapula|Clavicle)/.test(bone) && !/scapular|humeral|axillary|acromial|deltoid/.test(name))) return LIMB[b];
  if (b === 'pelvis' || /^(Sacrum|Coccyx|L5)/.test(bone)) return 'pelvis';
  if (/^(L\d|Disc_L|T1[12]|Rib1[012])/.test(bone) || /renal|lumbar|mesenteric|colic|gastr|pancrea|splen|celiac|ileal|jejunal|cecal|suprarenal|abdominal|epigastric|iliac/.test(name)) return 'abdomen';
  if (b === 'spine' && /^C\d/.test(bone)) return 'head_neck';
  return 'thorax';
}
const side = n => /\bright\b/.test(n) ? 'right' : /\bleft\b/.test(n) ? 'left' : null;
const base = n => n.replace(/\b(right|left) /g, '').replace(/\s+/g, ' ').trim();
const cap = s => s[0].toUpperCase() + s.slice(1);

const structures = {}, concepts = {}, count = {};
for (const [fj, name, kind, bone] of meta) { const k = name; count[k] = (count[k] ?? 0) + 1; }
const seen = {};
for (const [fj, name, kind, bone] of [...meta].sort((a, b) => a[1].localeCompare(b[1]) || a[0].localeCompare(b[0]))) {
  const r = region(name, bone), en = cap(base(name)), concept = base(name).replace(/[^a-z0-9]+/gi, '_').toLowerCase();
  seen[name] = (seen[name] ?? 0) + 1;
  const part = count[name] > 1 ? ` (part ${seen[name]})` : '';
  concepts[concept] ??= { en, la: '', kind, syn: [], desc: '' };
  structures[fj] = { id: fj, side: side(name) ?? (/_R$/.test(bone) ? 'right' : /_L$/.test(bone) ? 'left' : null), note: null, order: 0, concept, region: r, group: kind === 'artery' ? 'arteries' : 'veins',
    short: en + part, source: 'bp3d4_isa', licence: 'CC-BY-4.0', label: cap(name) + part, kind, ids: { bp3d: fj } };
}
const ids = Object.keys(structures).sort((a, b) => structures[a].label.localeCompare(structures[b].label));
ids.forEach((id, i) => { structures[id].order = i; });
const used = new Set(ids.map(i => structures[i].region));
const regions = Object.fromEntries(Object.entries(REGIONS).filter(([r]) => used.has(r)).map(([r, en]) => [r, { en, groups: { arteries: 'Arteries', veins: 'Veins' } }]));
const inR = (...r) => ids.filter(i => r.includes(structures[i].region));
const presets = [
  { id: 'all', en: 'Whole body', members: ids },
  { id: 'arteries', en: 'Arteries', members: ids.filter(i => structures[i].kind === 'artery') },
  { id: 'veins', en: 'Veins', members: ids.filter(i => structures[i].kind === 'vein') },
  { id: 'head', en: 'Head and brain', members: inR('head_neck') },
  { id: 'heart', en: 'Heart', members: inR('heart') },
  { id: 'lungs', en: 'Lungs', members: inR('lungs') },
  { id: 'trunk', en: 'Trunk', members: inR('thorax', 'abdomen', 'pelvis', 'heart', 'lungs') },
  { id: 'upper_limb', en: 'Arms', members: inR('upper_limb', 'hand') },
  { id: 'hand_R', en: 'Right hand', members: inR('hand').filter(i => structures[i].side === 'right') },
  { id: 'hand_L', en: 'Left hand', members: inR('hand').filter(i => structures[i].side === 'left') },
  { id: 'lower_limb', en: 'Legs', members: inR('lower_limb', 'foot') },
  { id: 'foot_R', en: 'Right foot', members: inR('foot').filter(i => structures[i].side === 'right') },
  { id: 'foot_L', en: 'Left foot', members: inR('foot').filter(i => structures[i].side === 'left') },
].filter(p => p.members.length);
mkdirSync(join(ROOT, 'public/data/vessels'), { recursive: true });
const m = { about: 'One record per BodyParts3D 4.0 vessel surface (id = its FJ file). Names: BodyParts3D (FMA). Regions: Bones Viewer.', generated: 'tools/build_vessel_data.mjs', count: ids.length };
writeFileSync(join(ROOT, 'public/data/vessels/structures.json'), JSON.stringify({ _meta: m, regions, presets, structures: Object.fromEntries(ids.map(i => [i, structures[i]])) }));
writeFileSync(join(ROOT, 'public/data/vessels/concepts.json'), JSON.stringify({ _meta: { generated: 'tools/build_vessel_data.mjs' }, concepts }));
const byR = {}; for (const i of ids) byR[structures[i].region] = (byR[structures[i].region] ?? 0) + 1;
console.log(ids.length, 'vessels,', Object.keys(concepts).length, 'concepts', JSON.stringify(byR));
