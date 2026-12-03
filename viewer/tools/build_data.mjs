// Builds public/data/structures.json (one record per Blender object) and public/data/concepts.json
// from: research/a2/objects.json (object list), research/a2/fma_map.json (FMA ids), research/a2/wd_xref.json
// (Wikidata, CC0) and data/concepts.json (hand-written content). Run: node tools/build_data.mjs
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, '..');
const RESEARCH = join(ROOT, '..', 'research', 'a2');
const read = p => JSON.parse(readFileSync(p, 'utf8'));

const ORD = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth'];
const FINGER = { 1: 'thumb', 2: 'index finger', 3: 'middle finger', 4: 'ring finger', 5: 'little finger' };
const TOE = { 1: 'big toe', 2: 'second toe', 3: 'third toe', 4: 'fourth toe', 5: 'little toe' };
const PH = { PP: 'proximal', MP: 'middle', DP: 'distal' };
const SPINE = { C: 'cervical', T: 'thoracic', L: 'lumbar' };
const SIDE_WORD = { L: 'left', R: 'right' };
const cap = s => s[0].toUpperCase() + s.slice(1);
const lowerFirst = s => s[0].toLowerCase() + s.slice(1);

const PAIRED = {
  Parietal: ['parietal', 'head', 'cranium'], Temporal: ['temporal', 'head', 'cranium'],
  Maxilla: ['maxilla', 'head', 'face'], Zygomatic: ['zygomatic', 'head', 'face'], Nasal: ['nasal', 'head', 'face'],
  Lacrimal: ['lacrimal', 'head', 'face'], Palatine: ['palatine', 'head', 'face'], InfConcha: ['inferior_concha', 'head', 'face'],
  Malleus: ['malleus', 'head', 'ossicles'], Incus: ['incus', 'head', 'ossicles'], Stapes: ['stapes', 'head', 'ossicles'],
  Clavicle: ['clavicle', 'upper_limb', 'shoulder'], Scapula: ['scapula', 'upper_limb', 'shoulder'],
  Humerus: ['humerus', 'upper_limb', 'arm'], Radius: ['radius', 'upper_limb', 'arm'], Ulna: ['ulna', 'upper_limb', 'arm'],
  HipBone: ['hip_bone', 'pelvis', 'hip'], Femur: ['femur', 'lower_limb', 'thigh'], Patella: ['patella', 'lower_limb', 'thigh'],
  Tibia: ['tibia', 'lower_limb', 'leg'], Fibula: ['fibula', 'lower_limb', 'leg'],
  Talus: ['talus', 'foot', 'tarsals'], Calcaneus: ['calcaneus', 'foot', 'tarsals'], Navicular: ['navicular', 'foot', 'tarsals'],
  Cuboid: ['cuboid', 'foot', 'tarsals'], MedCuneiform: ['cuneiform_medial', 'foot', 'tarsals'],
  IntCuneiform: ['cuneiform_intermediate', 'foot', 'tarsals'], LatCuneiform: ['cuneiform_lateral', 'foot', 'tarsals'],
  'Hand_Scaphoid': ['scaphoid', 'hand', 'carpals'], 'Hand_Lunate': ['lunate', 'hand', 'carpals'],
  'Hand_Triquetrum': ['triquetrum', 'hand', 'carpals'], 'Hand_Pisiform': ['pisiform', 'hand', 'carpals'],
  'Hand_Trapezium': ['trapezium', 'hand', 'carpals'], 'Hand_Trapezoid': ['trapezoid', 'hand', 'carpals'],
  'Hand_Capitate': ['capitate', 'hand', 'carpals'], 'Hand_Hamate': ['hamate', 'hand', 'carpals'],
};
const SINGLE = {
  Frontal: ['frontal', 'head', 'cranium'], Occipital: ['occipital', 'head', 'cranium'], Sphenoid: ['sphenoid', 'head', 'cranium'],
  Ethmoid: ['ethmoid', 'head', 'cranium'], Vomer: ['vomer', 'head', 'face'], Mandible: ['mandible', 'head', 'mandible'],
  Hyoid: ['hyoid', 'head', 'hyoid'], C1: ['atlas', 'spine', 'cervical'], C2: ['axis', 'spine', 'cervical'],
  C7: ['vertebra_prominens', 'spine', 'cervical'], Sacrum: ['sacrum', 'spine', 'sacrum_coccyx'],
  Coccyx: ['coccyx', 'spine', 'sacrum_coccyx'], Manubrium: ['manubrium', 'thorax', 'sternum'],
  SternumBody: ['sternum_body', 'thorax', 'sternum'], Xiphoid: ['xiphoid', 'thorax', 'sternum'],
  PubicSymphysis: ['pubic_symphysis', 'pelvis', 'joints'], Disc_SacroCoccygeal: ['sacrococcygeal_disc', 'spine', 'discs'],
};
// Wikidata items with several UBERON values: the pull kept the first. Checked against the UBERON release (reviewer B).
const UBERON_FIX = { FMA16585: '0001272' };   // hip bone = innominate bone, not 0001270 bony pelvis
const TOOTH = ['incisor_central', 'incisor_lateral', 'canine', 'premolar_first', 'premolar_second', 'molar_first', 'molar_second'];
const SPINE_ORDER = [...Array(7)].map((_, i) => 'C' + (i + 1)).concat([...Array(12)].map((_, i) => 'T' + (i + 1)), [...Array(5)].map((_, i) => 'L' + (i + 1)), ['S1']);

// Tree labels and preset framing, in display order.
export const REGIONS = {
  head: { en: 'Head and neck', groups: { cranium: 'Cranium', face: 'Face', mandible: 'Mandible', teeth: 'Teeth', ossicles: 'Ear ossicles', hyoid: 'Hyoid' } },
  spine: { en: 'Vertebral column', groups: { cervical: 'Cervical vertebrae', thoracic: 'Thoracic vertebrae', lumbar: 'Lumbar vertebrae', sacrum_coccyx: 'Sacrum and coccyx', discs: 'Intervertebral discs' } },
  thorax: { en: 'Thorax', groups: { sternum: 'Sternum', ribs: 'Ribs', cartilage: 'Costal cartilages' } },
  upper_limb: { en: 'Shoulder and arm', groups: { shoulder: 'Shoulder girdle', arm: 'Arm and forearm' } },
  hand: { en: 'Hand', groups: { carpals: 'Carpal bones', metacarpals: 'Metacarpals', phalanges: 'Phalanges', sesamoids: 'Sesamoid bones' } },
  pelvis: { en: 'Pelvis', groups: { hip: 'Hip bones', joints: 'Pubic symphysis' } },
  lower_limb: { en: 'Thigh and leg', groups: { thigh: 'Thigh and knee', leg: 'Leg' } },
  foot: { en: 'Foot', groups: { tarsals: 'Tarsal bones', metatarsals: 'Metatarsals', phalanges: 'Phalanges', sesamoids: 'Sesamoid bones' } },
};

export function describe(name, collection) {
  let m, side = null, base = name;
  if ((m = name.match(/^(.+)_([LR])$/))) { base = m[1]; side = m[2]; }
  const sw = side ? SIDE_WORD[side] : null;
  const r = { id: name, side: sw, note: null, order: 0 };
  const sideLabel = en => (sw ? cap(sw) + ' ' + lowerFirst(en) : en);

  if (SINGLE[name]) { [r.concept, r.region, r.group] = SINGLE[name]; }
  else if (PAIRED[base]) { [r.concept, r.region, r.group] = PAIRED[base]; }
  else if ((m = name.match(/^([CTL])(\d+)$/))) {
    const k = +m[2];
    r.region = 'spine'; r.group = SPINE[m[1]];
    r.concept = r.concept || { C: 'cervical_vertebra', T: 'thoracic_vertebra', L: 'lumbar_vertebra' }[m[1]];
    r.label = `${cap(ORD[k - 1])} ${SPINE[m[1]]} vertebra (${name})`;
    r.order = SPINE_ORDER.indexOf(name);
  } else if ((m = name.match(/^Disc_([CTL]\d+)$/))) {
    const i = SPINE_ORDER.indexOf(m[1]);
    Object.assign(r, { concept: 'intervertebral_disc', region: 'spine', group: 'discs', order: i,
      label: `Intervertebral disc ${m[1]}–${SPINE_ORDER[i + 1]}` });
  } else if ((m = name.match(/^Tooth_(\d)(\d)$/))) {
    const q = +m[1], t = +m[2];
    const where = { 1: 'upper right', 2: 'upper left', 3: 'lower left', 4: 'lower right' }[q];
    r.side = q === 1 || q === 4 ? 'right' : 'left';
    Object.assign(r, { concept: TOOTH[t - 1], region: 'head', group: 'teeth', order: q * 10 + t, jaw: q <= 2 ? 'upper' : 'lower' });
    r.labelFn = c => `${cap(where)} ${lowerFirst(c.en)} (tooth ${name.slice(6)})`;
    r.note = `FDI tooth number ${name.slice(6)}: quadrant ${q} (${where}), position ${t} from the midline.`;
  } else if ((m = base.match(/^Rib(\d+)$/))) {
    const k = +m[1];
    const type = k <= 7 ? 'true rib' : k <= 10 ? 'false rib' : 'floating rib';
    Object.assign(r, { concept: 'rib', region: 'thorax', group: 'ribs', order: k,
      label: `${cap(sw)} ${ORD[k - 1]} rib (${type})` });
  } else if ((m = base.match(/^CC(\d+)(?:_(\d+))?$/))) {
    const a = +m[1], b = m[2] ? +m[2] : null;
    Object.assign(r, { concept: 'costal_cartilage', region: 'thorax', group: 'cartilage', order: a,
      label: b ? `${cap(sw)} costal cartilages of ribs ${a}–${b}` : `${cap(sw)} costal cartilage of rib ${a}` });
    if (b) r.note = 'The cartilages of ribs 8, 9 and 10 are modelled as one piece: each joins the cartilage above, forming the costal margin.';
  } else if ((m = base.match(/^Hand_MC(\d)$/))) {
    const k = +m[1];
    Object.assign(r, { concept: 'metacarpal', region: 'hand', group: 'metacarpals', order: k, la: `Os metacarpi ${['', 'I', 'II', 'III', 'IV', 'V'][k]}`,
      label: `${cap(sw)} ${ORD[k - 1]} metacarpal (${FINGER[k]})` });
  } else if ((m = base.match(/^Hand_(PP|MP|DP)(\d)$/))) {
    const k = +m[2];
    Object.assign(r, { concept: `${PH[m[1]]}_phalanx_hand`, region: 'hand', group: 'phalanges', order: k * 10 + ['PP', 'MP', 'DP'].indexOf(m[1]),
      label: `${cap(PH[m[1]])} phalanx of ${sw} ${FINGER[k]}` });
  } else if ((m = base.match(/^Hand_Sesamoid_MC(\d)_([ab])$/))) {
    const k = +m[1];
    Object.assign(r, { concept: 'sesamoid_hand', region: 'hand', group: 'sesamoids', order: k * 10 + (m[2] === 'a' ? 0 : 1),
      label: k === 1 ? `${cap(sw)} thumb sesamoid (${m[2] === 'a' ? '1' : '2'})` : `${cap(sw)} ${FINGER[k]} sesamoid` });
  } else if ((m = base.match(/^MT(\d)$/))) {
    const k = +m[1];
    Object.assign(r, { concept: 'metatarsal', region: 'foot', group: 'metatarsals', order: k, la: `Os metatarsi ${['', 'I', 'II', 'III', 'IV', 'V'][k]}`,
      label: `${cap(sw)} ${ORD[k - 1]} metatarsal (${TOE[k]})` });
  } else if ((m = base.match(/^(PP|MP|DP)(\d)$/))) {
    const k = +m[2];
    Object.assign(r, { concept: `${PH[m[1]]}_phalanx_foot`, region: 'foot', group: 'phalanges', order: k * 10 + ['PP', 'MP', 'DP'].indexOf(m[1]),
      label: `${cap(PH[m[1]])} phalanx of ${sw} ${TOE[k]}` });
  } else if ((m = base.match(/^Sesamoid_(med|lat)$/))) {
    Object.assign(r, { concept: 'sesamoid_foot', region: 'foot', group: 'sesamoids', order: m[1] === 'med' ? 0 : 1,
      label: `${cap(sw)} ${m[1] === 'med' ? 'medial' : 'lateral'} sesamoid of big toe` });
  } else {
    throw new Error('No rule for object ' + name);
  }
  if (!r.label && !r.labelFn) r.labelFn = c => sideLabel(c.en);
  // Short on-screen label (labels toggle): compact code where anatomists use one, else the concept name.
  const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V'];
  const sfx = side ? ` ${side}` : '';
  if (/^[CTL]\d+$/.test(name)) r.short = name;
  else if ((m = name.match(/^Disc_([CTL]\d+)$/))) r.short = r.label.replace('Intervertebral disc ', 'Disc ');
  else if (name.startsWith('Tooth_')) r.short = name.slice(6);
  else if ((m = base.match(/^Rib(\d+)$/))) r.short = `Rib ${m[1]}${sfx}`;
  else if ((m = base.match(/^CC(\d+(?:_\d+)?)$/))) r.short = `CC ${m[1].replace('_', '–')}${sfx}`;
  else if ((m = base.match(/^Hand_(MC)(\d)$/)) || (m = base.match(/^(MT)(\d)$/))) r.short = `${m[1]} ${ROMAN[+m[2]]}${sfx}`;
  else if ((m = base.match(/^(?:Hand_)?(PP|MP|DP)(\d)$/))) r.short = `${m[1]}${m[2]}${sfx}`;
  else if (/Sesamoid/.test(base)) r.short = `Sesamoid${sfx}`;
  else r.shortFn = c => c.en.replace(/ \(C\d\)$/, '') + sfx;

  // Mesh provenance and licence (HANDOFF §5; feet treated as BY-SA per HANDOFF even though CREDITS.txt names only hands).
  const bysa = collection === 'Hand_R' || collection === 'Hand_L' || collection === 'Foot_R' || collection === 'Foot_L' || base === 'CC8_10';
  r.source = bysa ? 'bp3d_commons' : r.group === 'ossicles' ? 'openear' : r.group === 'teeth' ? 'bp3d4_isa' : 'bp3d4';
  r.licence = bysa ? 'CC-BY-SA-2.1-JP' : 'CC-BY-4.0';
  // Which of the 206 adult bones this object belongs to (null = not one of the 206: teeth, sesamoids, cartilage, discs).
  const KIND_206 = !['teeth', 'discs', 'cartilage', 'sesamoids', 'joints'].includes(r.group);
  r.bone206 = KIND_206 ? (r.group === 'sternum' ? 'Sternum' : name) : null;
  return r;
}

export const PRESETS = [
  { id: 'all', en: 'Whole skeleton', match: () => true },
  { id: 'head', en: 'Head', match: s => s.region === 'head' },
  { id: 'spine', en: 'Spine', match: s => s.region === 'spine' },
  { id: 'thorax', en: 'Thorax', match: s => s.region === 'thorax' || ['T1', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'T8', 'T9', 'T10', 'T11', 'T12'].includes(s.id) },
  { id: 'upper_limb', en: 'Arms', match: s => s.region === 'upper_limb' },
  { id: 'hand_R', en: 'Right hand', match: s => s.region === 'hand' && s.side === 'right' },
  { id: 'hand_L', en: 'Left hand', match: s => s.region === 'hand' && s.side === 'left' },
  { id: 'pelvis', en: 'Pelvis', match: s => s.region === 'pelvis' || ['Sacrum', 'Coccyx', 'Disc_SacroCoccygeal', 'L5', 'Disc_L5'].includes(s.id) },
  { id: 'lower_limb', en: 'Legs', match: s => s.region === 'lower_limb' },
  { id: 'foot_R', en: 'Right foot', match: s => s.region === 'foot' && s.side === 'right' },
  { id: 'foot_L', en: 'Left foot', match: s => s.region === 'foot' && s.side === 'left' },
];

function main() {
  const objects = read(join(RESEARCH, 'objects.json'));
  const fma = read(join(RESEARCH, 'fma_map.json'));
  const wd = read(join(RESEARCH, 'wd_xref.json'));
  const concepts = read(join(ROOT, 'data', 'concepts.json'));
  const meta = concepts._meta; delete concepts._meta;

  // Attach Wikidata ids to concepts through the generic FMA id of any object that maps to them.
  const structures = {};
  for (const o of objects) {
    const r = describe(o.name, o.collections[0]);
    const c = concepts[r.concept];
    if (!c) throw new Error(`Object ${o.name}: unknown concept ${r.concept}`);
    r.label = r.label || r.labelFn(c); delete r.labelFn;
    r.short = r.short || r.shortFn(c); delete r.shortFn;
    r.kind = c.kind;
    const f = fma[o.name];
    r.ids = {};
    if (f) {
      r.ids.fma = f.fma;
      const w = wd[f.generic_fma];
      if (w) {
        // Instance-level Wikidata entry (e.g. "third cervical vertebra"): keep its id next to the concept's.
        r.ids.wikidata = w.item; r.ids.fma_generic = f.generic_fma;
        if (w.uberon) r.ids.uberon = 'UBERON:' + (UBERON_FIX[f.generic_fma] || w.uberon);
        if (w.ta98) r.ids.ta98 = w.ta98;
        if (w.ta2) r.ids.ta2 = w.ta2;
        if (w.enwiki) r.wiki = w.enwiki;
        if (w.la) r.wd_la = w.la;   // kept only so tests can compare with our Latin
      }
    }
    structures[o.name] = r;
  }

  const outDir = join(ROOT, 'public', 'data');
  mkdirSync(outDir, { recursive: true });
  const regions = REGIONS;
  writeFileSync(join(outDir, 'structures.json'), JSON.stringify({
    _meta: {
      about: 'One record per mesh object. ids from Wikidata (CC0) and BodyParts3D parts lists (CC BY 4.0).',
      generated: 'tools/build_data.mjs', count: Object.keys(structures).length,
    },
    regions, presets: PRESETS.map(({ id, en, match }) => ({ id, en, members: Object.values(structures).filter(match).map(s => s.id) })), structures,
  }));
  writeFileSync(join(outDir, 'concepts.json'), JSON.stringify({ _meta: meta, concepts }));
  console.log('structures', Object.keys(structures).length, 'concepts', Object.keys(concepts).length);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) main();
