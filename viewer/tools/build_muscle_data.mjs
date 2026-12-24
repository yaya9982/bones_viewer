// Builds public/data/muscles/structures.json + concepts.json for the muscle viewer (?view=muscles), same shape as the
// bone data. Inputs: build/muscles_raw.glb.tris.json (object list from tools/blender/export_muscles.py) and
// data/muscle_attach.json (bone attachments the muscle tests check, from 10_muscles/scripts/test_*.py EXP tables).
// Run: node tools/build_muscle_data.mjs
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = p => JSON.parse(readFileSync(join(ROOT, p), 'utf8'));
const objects = read('build/muscles_raw.glb.tris.json').map(([n]) => n);
const ATTACH = read('data/muscle_attach.json');
const bones = read('public/data/structures.json').structures, boneConcepts = read('public/data/concepts.json').concepts;

// region -> [title, { group: [title, [muscle base names]] }], in display order
const W = s => s.split(' ');
const REG = {
  head_neck: ['Head and neck', {
    orbit: ['Eye muscles', W('SuperiorRectus InferiorRectus MedialRectus LateralRectus SuperiorOblique InferiorOblique LevatorPalpebraeSuperioris')],
    suprahyoid: ['Suprahyoid muscles', W('Digastric Stylohyoid Mylohyoid Geniohyoid')],
    infrahyoid: ['Infrahyoid muscles', W('Sternohyoid Sternothyroid Thyrohyoid Omohyoid')],
    neck: ['Neck', W('Platysma Sternocleidomastoid ScalenusAnterior ScalenusMedius ScalenusPosterior LongusCapitis LongusColli RectusCapitisAnterior RectusCapitisLateralis')],
    suboccipital: ['Suboccipital muscles', W('RectusCapitisPosteriorMajor RectusCapitisPosteriorMinor ObliquusCapitisSuperior ObliquusCapitisInferior')],
  }],
  back: ['Back', {
    superficial: ['Superficial back', W('TrapeziusDescending TrapeziusTransverse TrapeziusAscending RhomboidMajor RhomboidMinor LevatorScapulae SerratusPosteriorSuperior SerratusPosteriorInferior')],
    splenius: ['Splenius', W('SpleniusCapitis SpleniusCervicis')],
    erector: ['Erector spinae', W('IliocostalisLumborum IliocostalisThoracis IliocostalisCervicis LongissimusThoracis LongissimusCervicis LongissimusCapitis Spinalis SpinalisThoracis')],
    transversospinal: ['Transversospinales', W('SemispinalisThoracis SemispinalisCervicis SemispinalisCapitis RotatoresLumborum RotatoresThoracis RotatoresCervicis')],
    segmental: ['Short segmental muscles', W('InterspinalesLumborum InterspinalisThoracis InterspinalesCervicis IntertransversariiLumborumLateral IntertransversariiLumborumMedial IntertransversariiCervicisAnterior IntertransversariiCervicisPosterior')],
  }],
  thorax: ['Chest and abdomen', {
    wall: ['Chest wall', W('ExternalIntercostals InternalIntercostals InnermostIntercostals TransversusThoracis LevatoresCostarumBreves LevatoresCostarumLongi')],
    diaphragm: ['Diaphragm', W('Diaphragm')],
    abdomen: ['Abdominal wall', W('ExternalOblique')],
  }],
  pelvis: ['Pelvic floor', { floor: ['Pelvic floor', W('Coccygeus Iliococcygeus Pubococcygeus Puborectalis')] }],
  upper_limb: ['Shoulder and arm', {
    shoulder: ['Shoulder', W('DeltoidClavicular DeltoidAcromial DeltoidSpinal Supraspinatus Infraspinatus TeresMinor Subscapularis TeresMajor')],
    pectoral: ['Pectoral muscles', W('PectoralisMajorClavicular PectoralisMajorSternocostal PectoralisMajorAbdominal PectoralisMinor Subclavius SerratusAnterior')],
    arm: ['Upper arm', W('BicepsLongHead BicepsShortHead Coracobrachialis Brachialis TricepsLongHead TricepsLateralHead TricepsMedialHead Anconeus')],
  }],
  forearm: ['Forearm', {
    flexors: ['Front (flexors)', W('PronatorTeresHumeralHead PronatorTeresUlnarHead FlexorCarpiRadialis PalmarisLongus FlexorCarpiUlnarisHumeralHead FlexorCarpiUlnarisUlnarHead FlexorDigitorumSuperficialis FlexorDigitorumProfundus FlexorPollicisLongus PronatorQuadratus')],
    extensors: ['Back (extensors)', W('Brachioradialis ExtensorCarpiRadialisLongus ExtensorCarpiRadialisBrevis ExtensorDigitorum ExtensorDigitiMinimi ExtensorCarpiUlnaris Supinator AbductorPollicisLongus ExtensorPollicisBrevis ExtensorPollicisLongus ExtensorIndicis')],
  }],
  hand: ['Hand', {
    thenar: ['Thumb (thenar)', W('AbductorPollicisBrevis FlexorPollicisBrevis FlexorPollicisBrevisSuperficialHead OpponensPollicis AdductorPollicisOblique AdductorPollicisTransverse')],
    hypothenar: ['Little finger (hypothenar)', W('AbductorDigitiMinimi FlexorDigitiMinimiBrevis OpponensDigitiMinimi')],
    palm: ['Palm', W('Lumbricals PalmarInterossei DorsalInterossei')],
  }],
  hip: ['Hip', {
    iliopsoas: ['Iliopsoas', W('Psoas Iliacus')],
    gluteal: ['Gluteal muscles', W('GluteusMaximus GluteusMedius GluteusMinimus TensorFasciaeLatae')],
    rotators: ['Deep hip rotators', W('Piriformis GemellusSuperior ObturatorInternus GemellusInferior QuadratusFemoris ObturatorExternus')],
  }],
  thigh: ['Thigh', {
    anterior: ['Front of thigh', W('Sartorius RectusFemoris VastusLateralis VastusIntermedius VastusMedialis IliotibialTract')],
    medial: ['Inner thigh (adductors)', W('Pectineus AdductorLongus AdductorBrevis AdductorMagnus AdductorMinimus Gracilis')],
    posterior: ['Back of thigh (hamstrings)', W('BicepsFemorisLongHead BicepsFemorisShortHead Semitendinosus Semimembranosus')],
  }],
  leg: ['Lower leg', {
    anterior: ['Front of leg', W('TibialisAnterior ExtensorHallucisLongus ExtensorDigitorumLongus FibularisTertius')],
    lateral: ['Side of leg (fibular)', W('FibularisLongus FibularisBrevis')],
    posterior: ['Calf', W('GastrocnemiusMedialHead GastrocnemiusLateralHead Soleus Plantaris CalcanealTendon Popliteus TibialisPosterior FlexorDigitorumLongus FlexorHallucisLongus')],
  }],
  foot: ['Foot', {
    dorsum: ['Top of foot', W('ExtensorHallucisBrevis')],
    sole: ['Sole', W('AbductorHallucis FlexorDigitorumBrevis AbductorDigitiMinimiFoot QuadratusPlantae Lumbrical1Foot Lumbrical2Foot Lumbrical3Foot Lumbrical4Foot FlexorHallucisBrevisMedialHead FlexorHallucisBrevisLateralHead AdductorHallucisOblique AdductorHallucisTransverse FlexorDigitiMinimiBrevisFoot OpponensDigitiMinimiFoot PlantarInterosseous1 PlantarInterosseous2 PlantarInterosseous3')],
  }],
};
const TENDON = new Set(['CalcanealTendon', 'IliotibialTract']);

// Readable names from the CamelCase object names, with the few anatomical fixes the split cannot guess.
const ORD = ['first', 'second', 'third', 'fourth'];
const NAME_FIX = { BicepsLongHead: 'Biceps brachii, long head', BicepsShortHead: 'Biceps brachii, short head',
  CalcanealTendon: 'Calcaneal (Achilles) tendon', Psoas: 'Psoas major', Spinalis: 'Spinalis cervicis', Lumbricals: 'Lumbricals (hand)',
  FlexorPollicisBrevis: 'Flexor pollicis brevis, deep head', InterspinalisThoracis: 'Interspinales thoracis' };
function label(base) {
  if (NAME_FIX[base]) return NAME_FIX[base];
  let b = base, foot = false, n = null;
  if (b.endsWith('Foot')) { foot = true; b = b.slice(0, -4); }
  const num = b.match(/^(.*?)(\d)$/); if (num) { b = num[1]; n = +num[2]; }
  const w = b.replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase().split(' ');
  let s;
  const tail = w.at(-1);
  if (w.length > 2 && tail === 'head') s = w.slice(0, -2).join(' ') + ', ' + w.slice(-2).join(' ');
  else if (['clavicular', 'acromial', 'spinal', 'sternocostal', 'abdominal', 'descending', 'transverse', 'ascending', 'oblique'].includes(tail) && w.length > 1)
    s = w.slice(0, -1).join(' ') + ', ' + tail + (w[0] === 'adductor' ? ' head' : ' part');
  else s = w.join(' ');
  if (n) s = (s.includes('lumbrical') ? ORD[n - 1] + ' ' : '') + s + (s.includes('lumbrical') ? '' : ' ' + n);
  if (foot) s += ' (foot)';
  return s[0].toUpperCase() + s.slice(1);
}

// Attachment table key for an object: exact, else the longest key that starts the name (BicepsFemoris -> ...LongHead).
const ALIAS = { Soleus: 'SoleusTendon', FlexorPollicisBrevisSuperficialHead: 'FlexorPollicisBrevisAll' };
const attachKey = base => ALIAS[base] && ATTACH[ALIAS[base]] ? ALIAS[base] : ATTACH[base] ? base : ATTACH[base + 'All'] ? base + 'All'
  : /^PlantarInterosseous/.test(base) ? 'PlantarInterossei' : Object.keys(ATTACH).filter(k => base.startsWith(k)).sort((a, b) => b.length - a.length)[0];
// Bone names in the table are bases (Clavicle, Hand_MC2, Rib1, C3, CC); show them as bone names without side.
function boneName(b) {
  if (b === 'CC') return 'costal cartilages';
  const id = bones[b] ? b : bones[b + '_R'] ? b + '_R' : null;
  if (!id) return b;
  const v = b.match(/^([CTL])(\d+)$/); if (v) return b;          // vertebrae compressed to ranges below
  const r = b.match(/^Rib(\d+)$/); if (r) return 'rib ' + r[1];
  return boneConcepts[bones[id].concept].en.replace(/^./, c => c.toLowerCase());
}
function boneList(list) {
  const out = [], vert = list.filter(b => /^[CTL]\d+$/.test(b));
  for (const b of list) if (!/^[CTL]\d+$/.test(b)) out.push(boneName(b));
  if (vert.length) out.push(vert.length > 2 ? `${vert[0]}–${vert.at(-1)} vertebrae` : vert.join(', ') + (vert.length > 1 ? ' vertebrae' : ' vertebra'));
  return [...new Set(out)];
}

const where = {};
for (const [rid, [, groups]] of Object.entries(REG)) for (const [gid, [, names]] of Object.entries(groups)) for (const n of names) where[n] = [rid, gid];
const structures = {}, concepts = {}, missing = [];
for (const id of objects) {
  const m = id.match(/^(.*)_([LR])$/), base = m ? m[1] : id, side = m ? (m[2] === 'L' ? 'left' : 'right') : null;
  if (!where[base]) { missing.push(base); continue; }
  const [region, group] = where[base], key = attachKey(base), a = key && ATTACH[key];
  const en = label(base), concept = base.replace(/[A-Z]/g, (c, i) => (i ? '_' : '') + c.toLowerCase());
  concepts[concept] ??= { en, la: '', kind: TENDON.has(base) ? 'tendon' : 'muscle', syn: [], desc: '' };
  structures[id] = {
    id, side, note: null, order: where[base] ? REG[region][1][group][1].indexOf(base) : 0, concept, region, group,
    short: en, source: 'bp3d4', licence: 'CC-BY-4.0', label: side ? `${side === 'left' ? 'Left' : 'Right'} ${en[0].toLowerCase() + en.slice(1)}` : en,
    kind: TENDON.has(base) ? 'tendon' : 'muscle', ids: {},
    attach: a ? { from: boneList(a.o), to: boneList(a.i) } : null,
  };
}
if (missing.length) throw new Error('muscles with no region/group: ' + [...new Set(missing)].join(' '));

const regions = Object.fromEntries(Object.entries(REG).map(([r, [en, g]]) => [r, { en, groups: Object.fromEntries(Object.entries(g).map(([k, [t]]) => [k, t])) }]));
const ids = Object.keys(structures), inR = (...r) => ids.filter(i => r.includes(structures[i].region));
const presets = [
  { id: 'all', en: 'Whole body', members: ids },
  { id: 'head', en: 'Head and neck', members: inR('head_neck') },
  { id: 'back', en: 'Back', members: inR('back') },
  { id: 'thorax', en: 'Trunk', members: inR('thorax', 'pelvis') },
  { id: 'upper_limb', en: 'Arms', members: inR('upper_limb', 'forearm') },
  { id: 'hand_R', en: 'Right hand', members: inR('hand').filter(i => i.endsWith('_R')) },
  { id: 'hand_L', en: 'Left hand', members: inR('hand').filter(i => i.endsWith('_L')) },
  { id: 'lower_limb', en: 'Legs', members: inR('hip', 'thigh', 'leg') },
  { id: 'foot_R', en: 'Right foot', members: inR('foot').filter(i => i.endsWith('_R')) },
  { id: 'foot_L', en: 'Left foot', members: inR('foot').filter(i => i.endsWith('_L')) },
];
mkdirSync(join(ROOT, 'public/data/muscles'), { recursive: true });
const meta = { about: 'One record per muscle mesh. Names and groups: Bones Viewer. Attachments: the bones each muscle is built and tested to reach.', generated: 'tools/build_muscle_data.mjs', count: ids.length };
writeFileSync(join(ROOT, 'public/data/muscles/structures.json'), JSON.stringify({ _meta: meta, regions, presets, structures }));
writeFileSync(join(ROOT, 'public/data/muscles/concepts.json'), JSON.stringify({ _meta: { generated: 'tools/build_muscle_data.mjs' }, concepts }));
console.log(ids.length, 'muscles,', Object.keys(concepts).length, 'concepts,', ids.filter(i => !structures[i].attach).length, 'without attachments');
