// Data integrity: structures.json / concepts.json against the HANDOFF bone table and licence split.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const S = JSON.parse(readFileSync(new URL('../../public/data/structures.json', import.meta.url)));
const C = JSON.parse(readFileSync(new URL('../../public/data/concepts.json', import.meta.url))).concepts;
const all = Object.values(S.structures);

test('287 structures, all with a known concept and region/group', () => {
  assert.equal(all.length, 287);
  for (const s of all) {
    assert.ok(C[s.concept], `${s.id}: concept ${s.concept}`);
    assert.ok(S.regions[s.region]?.groups[s.group], `${s.id}: region/group ${s.region}/${s.group}`);
    assert.ok(s.label && s.short, `${s.id}: label/short`);
    assert.equal(s.kind, C[s.concept].kind);
  }
});

test('exactly 206 bones, matching the HANDOFF §4 table per region', () => {
  const groups = new Set(all.filter(s => s.bone206).map(s => s.bone206));
  assert.equal(groups.size, 206);
  const count = f => new Set(all.filter(s => s.bone206 && f(s)).map(s => s.bone206)).size;
  const expect = {
    skull: [22, s => s.region === 'head' && ['cranium', 'face', 'mandible'].includes(s.group)],
    ossicles: [6, s => s.group === 'ossicles'], hyoid: [1, s => s.group === 'hyoid'],
    spine: [26, s => s.region === 'spine'], ribs: [24, s => s.group === 'ribs'], sternum: [1, s => s.group === 'sternum'],
    shoulder: [4, s => s.group === 'shoulder'], arms: [6, s => s.group === 'arm'], hands: [54, s => s.region === 'hand'],
    pelvis: [2, s => s.region === 'pelvis'], legs: [8, s => s.region === 'lower_limb'], feet: [52, s => s.region === 'foot'],
  };
  for (const [k, [n, f]] of Object.entries(expect)) assert.equal(count(f), n, k);
});

test('extras: 28 teeth (no third molars), 10 sesamoids, 23+1 discs, 16 costal cartilages', () => {
  const teeth = all.filter(s => s.kind === 'tooth');
  assert.equal(teeth.length, 28);
  assert.ok(teeth.every(t => !/8$/.test(t.id)));
  assert.equal(all.filter(s => s.group === 'sesamoids').length, 10);
  assert.equal(all.filter(s => s.concept === 'intervertebral_disc').length, 23);
  assert.equal(all.filter(s => s.concept === 'costal_cartilage').length, 16);
});

test('licences: hands, feet and CC8_10 are CC BY-SA 2.1 JP (118 objects); everything else CC BY 4.0', () => {
  const sa = all.filter(s => s.licence === 'CC-BY-SA-2.1-JP').map(s => s.id);
  assert.equal(sa.length, 118);
  for (const id of sa) assert.match(id, /^(Hand_|CC8_10_|Calcaneus|Talus|Navicular|Cuboid|(Med|Int|Lat)Cuneiform|MT\d|PP\d|MP\d|DP\d|Sesamoid_)/);
  for (const s of all) if (s.licence === 'CC-BY-4.0') assert.notEqual(s.source, 'bp3d_commons');
  assert.ok(all.filter(s => s.group === 'ossicles').every(s => s.source === 'openear'));
});

test('labels are unique and side-correct', () => {
  const labels = all.map(s => s.label);
  assert.equal(new Set(labels).size, labels.length);
  for (const s of all) {
    if (/_L$/.test(s.id)) { assert.equal(s.side, 'left'); assert.match(s.label, /left/i, s.id); }
    if (/_R$/.test(s.id)) { assert.equal(s.side, 'right'); assert.match(s.label, /right/i, s.id); }
  }
  assert.equal(S.structures.Tooth_16.label, 'Upper right first molar (tooth 16)');
  assert.equal(S.structures.Tooth_36.label, 'Lower left first molar (tooth 36)');
  assert.equal(S.structures.Disc_C7.label, 'Intervertebral disc C7–T1');
  assert.equal(S.structures.Disc_L5.label, 'Intervertebral disc L5–S1');
  assert.equal(S.structures.Rib8_L.label, 'Left eighth rib (false rib)');
  assert.equal(S.structures.Rib11_R.label, 'Right eleventh rib (floating rib)');
});

test('concept content: every concept used, articulations point to real concepts, text present', () => {
  const used = new Set(all.map(s => s.concept));
  for (const [id, c] of Object.entries(C)) {
    assert.ok(used.has(id), `unused concept ${id}`);
    assert.ok(c.en && c.la && c.desc && c.desc.length > 30, `content ${id}`);
    for (const a of c.art) assert.ok(C[a], `${id} articulates with unknown ${a}`);
  }
});

test('presets reference real structures', () => {
  for (const p of S.presets) {
    assert.ok(p.members.length > 0, p.id);
    for (const m of p.members) assert.ok(S.structures[m], `${p.id}: ${m}`);
  }
  assert.equal(S.presets.find(p => p.id === 'hand_R').members.length, 30);
  assert.equal(S.presets.find(p => p.id === 'foot_L').members.length, 28);
});

test('Latin names agree with Wikidata, except reviewed differences', () => {
  // Reviewed differences. Wikidata uses a plural ("Ossa temporalia"), an old synonym ("astragalus"), the TA98 long form
  // for C1/C2, or the other TA98 synonym (Os femoris / Femur; Cuneiforme / Os cuneiforme; Os metacarpale / Os metacarpi).
  const REVIEWED = {
    temporal: ['Ossa temporalia'], talus: ['astragalus'], atlas: ['Atlas, vertebra cervicalis I'], axis: ['Axis, vertebra cervicalis II'],
    femur: ['Os femoris'], cuneiform_medial: ['Cuneiforme mediale'], cuneiform_intermediate: ['Cuneiforme intermedium'],
    cuneiform_lateral: ['Cuneiforme laterale'], metacarpal: ['Os metacarpale I', 'Os metacarpale IV', 'Os metacarpale V'],
    metatarsal: ['Os metatarsale I', 'Os metatarsale IV', 'Os metatarsale V'],
  };
  const diff = [];
  for (const s of all) {
    if (!s.wd_la) continue;
    const ours = (s.la || C[s.concept].la).toLowerCase(), theirs = s.wd_la.toLowerCase();
    if (ours !== theirs && !REVIEWED[s.concept]?.includes(s.wd_la)) diff.push(`${s.concept}: ours "${s.la || C[s.concept].la}" vs Wikidata "${s.wd_la}"`);
  }
  assert.deepEqual([...new Set(diff)], []);
});

test('articulations (from geometry): symmetric, adjacent vertebrae only, phalanges within their own digit', () => {
  for (const s of all) for (const t of s.art) assert.ok(S.structures[t].art.includes(s.id), `${s.id} -> ${t} not symmetric`);
  const A = id => S.structures[id].art;
  assert.deepEqual(new Set(A('T5').filter(x => /^[CTL]\d/.test(x))), new Set(['T4', 'T6']));
  assert.deepEqual(new Set(A('C4')), new Set(['C3', 'C5']));
  assert.ok(!A('T8').includes('C7') && !A('L2').includes('Sacrum'));
  for (const d of [2, 3, 4, 5]) for (const side of ['L', 'R']) {
    assert.ok(!A(`Hand_PP${d}_${side}`).includes(`Hand_DP${d}_${side}`), `finger ${d}: PP-DP`);
    for (const x of A(`Hand_MC${d}_${side}`)) if (/PP/.test(x)) assert.equal(x, `Hand_PP${d}_${side}`);
  }
  assert.ok(A('Hand_PP1_R').includes('Hand_DP1_R'), 'thumb PP-DP');
  for (const k of ['Femur_R', 'Humerus_L', 'Mandible', 'C1']) assert.ok(A(k).length >= 2, k);
  assert.deepEqual(A('Hyoid'), []);
  assert.deepEqual(new Set(A('Hand_Capitate_R').filter(x => /MC/.test(x))), new Set(['Hand_MC2_R', 'Hand_MC3_R', 'Hand_MC4_R']));
});
