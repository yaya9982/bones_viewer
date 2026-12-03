// Small ranked search over English labels, Latin names, synonyms and codes. No dependencies.
export const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[–—-]/g, ' ').replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();

export function buildIndex(structures, concepts) {
  return Object.values(structures).map(s => {
    const c = concepts[s.concept];
    return {
      id: s.id,
      label: norm(s.label),
      concept: norm(c.en),
      latin: norm(s.la || c.la),
      syn: [...c.syn, ...(s.wd_la ? [s.wd_la] : []), ...(s.la ? [c.la] : [])].map(norm),
      codes: [norm(s.id.replace(/_/g, ' ')), norm(s.short)],
      side: s.side,
      bone: s.kind === 'bone' ? 0 : 1,
      order: s.order || 0,
    };
  });
}

// Score one field: whole-field match > prefix > word prefix > substring. Higher is better, 0 = no match.
function fieldScore(field, q, words) {
  if (!field) return 0;
  if (field === q) return 100;
  if (field.startsWith(q)) return 80;
  const fw = field.split(' ');
  if (words.every(w => fw.some(f => f.startsWith(w)))) return 60;
  if (field.includes(q)) return 40;
  return 0;
}

export function search(index, query, limit = 12) {
  const q = norm(query); if (!q) return [];
  let words = q.split(' ');
  // "left"/"right"/"l"/"r" narrow by side instead of having to appear in the label text
  let side = null;
  const rest = words.filter(w => {
    if (w === 'left' || w === 'l' || w === 'sinister' || w === 'sinistra') { side = 'left'; return false; }
    if (w === 'right' || w === 'r' || w === 'dexter' || w === 'dextra') { side = 'right'; return false; }
    return true;
  });
  const full = words.slice();
  if (!rest.length) side = null;     // a bare "l" or "r" is a search term, not a side filter
  if (side) words = rest;
  const qq = words.join(' ');
  const out = [];
  for (const e of index) {
    if (side && e.side && e.side !== side) continue;
    const s = Math.max(
      fieldScore(e.label, qq, words) + 5,
      fieldScore(e.label, q, full) + 6,
      fieldScore(e.concept, qq, words) + 3,
      fieldScore(e.latin, qq, words),
      ...e.syn.map(x => fieldScore(x, qq, words) - 2),
      ...e.codes.map(x => (x === qq ? 110 : fieldScore(x, qq, words) - 10)),
    );
    if (s > 10) out.push([s - e.bone, e.order, e.label.length, e.id]);
  }
  out.sort((a, b) => b[0] - a[0] || a[1] - b[1] || a[2] - b[2] || a[3].localeCompare(b[3]));
  return out.slice(0, limit).map(x => x[3]);
}
