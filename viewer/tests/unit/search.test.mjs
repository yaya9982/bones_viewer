import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildIndex, search } from '../../src/search.js';

const S = JSON.parse(readFileSync(new URL('../../public/data/structures.json', import.meta.url))).structures;
const C = JSON.parse(readFileSync(new URL('../../public/data/concepts.json', import.meta.url))).concepts;
const idx = buildIndex(S, C);
const first = q => search(idx, q)[0];

test('English, Latin, synonyms, codes and sides', () => {
  assert.match(first('femur'), /^Femur_[LR]$/);
  assert.match(first('os hamatum'), /^Hand_Hamate_[LR]$/);
  assert.equal(first('C5'), 'C5');
  assert.equal(first('T12'), 'T12');
  assert.equal(first('left scapula'), 'Scapula_L');
  assert.equal(first('scapula right'), 'Scapula_R');
  assert.equal(first('16'), 'Tooth_16');
  assert.match(first('kneecap'), /^Patella_/);
  assert.match(first('collarbone'), /^Clavicle_/);
  assert.equal(first('atlas'), 'C1');
  assert.equal(first('tailbone'), 'Coccyx');
  assert.match(first('Os cuneiforme mediale'), /^MedCuneiform_/);
  assert.match(first('proximal phalanx index'), /^Hand_PP2_/);
  assert.match(first('fémur'), /^Femur_/);    // accents ignored
});

test('no false hits and empty query', () => {
  assert.deepEqual(search(idx, ''), []);
  assert.deepEqual(search(idx, 'zzzz'), []);
});

test('all 287 labels find themselves first', () => {
  for (const s of Object.values(S)) assert.equal(first(s.label), s.id, s.label);
});

test('reviewer fixes: bare l/r are terms, dens/ilium/S1 find bones, ribs in order', () => {
  assert.notEqual(search(idx, 'r').length, 0);
  assert.equal(first('dens'), 'C2');
  assert.match(first('ilium'), /^HipBone_/);
  assert.equal(first('S1'), 'Sacrum');
  const ribs = search(idx, 'rib', 6).map(id => S[id].order);
  assert.deepEqual(ribs, [...ribs].sort((a, b) => a - b));
});
