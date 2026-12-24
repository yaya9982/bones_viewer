import './style.css';
import * as THREE from 'three';
import { Viewer } from './viewer.js';
import { buildIndex, search } from './search.js';
import { Quiz } from './quiz.js';

const $ = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const TEST = params.has('test');
// ?view=muscles / ?view=vessels: the same app on its own data and model (kept separate from the bones for now)
const VIEWS = {
  muscles: { title: 'Muscle Viewer', loading: 'Loading muscles', search: 'Search: biceps, soleus, deltoid…', quiz: ['muscle'] },
  vessels: { title: 'Blood Vessel Viewer', loading: 'Loading blood vessels', search: 'Search: aorta, femoral, jugular…', quiz: ['artery', 'vein'] },
};
const VIEW = VIEWS[params.get('view')] ? params.get('view') : null;
const DATA = VIEW ? `data/${VIEW}/` : 'data/';
const SOFT_KINDS = new Set(['cartilage', 'disc']);
const LABEL_LIMIT = 60;   // the head preset has 57 structures

const LICENCE_TEXT = {
  'CC-BY-4.0': ['CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'],
  'CC-BY-SA-2.1-JP': ['CC BY-SA 2.1 JP', 'https://creativecommons.org/licenses/by-sa/2.1/jp/deed.en'],
};
const SOURCE_TEXT = {
  bp3d4: 'BodyParts3D 4.0 (DBCLS)',
  bp3d4_isa: 'BodyParts3D 4.0 “is-a” set (DBCLS)',
  bp3d_commons: 'BodyParts3D (DBCLS), via Wikimedia Commons',
  openear: 'OpenEar dataset (Sieber et al. 2019)',
};
const KIND_TEXT = { bone: 'Bone', tooth: 'Tooth', cartilage: 'Cartilage', disc: 'Fibrocartilage', muscle: 'Muscle', tendon: 'Tendon / fascia', artery: 'Artery', vein: 'Vein' };

const state = {
  structures: {}, concepts: {}, regions: {}, presets: [],
  selected: null, hovered: null, group: null,   // group: Set of ids picked from a tree row
  hidden: new Set(), faded: new Set(),
  isolation: null,          // Set of ids or null
  preset: 'all',
  showSoft: true, labels: false,
  quizCorrect: null, quizReveal: null,
};
let viewer, quiz, index;
const treeButtons = new Map();

// ---------------------------------------------------------------------------------------------------------------
async function init() {
  const ok = (() => { try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; } })();
  if (!ok) return fail('Your browser or device does not support WebGL 2, which this 3D viewer needs.');

  const [sj, cj] = await Promise.all([fetchJSON(DATA + 'structures.json'), fetchJSON(DATA + 'concepts.json')]);
  state.structures = sj.structures; state.regions = sj.regions; state.presets = sj.presets; state.concepts = cj.concepts;
  index = buildIndex(state.structures, state.concepts);

  const coarse = matchMedia('(pointer: coarse)').matches;
  const q = params.get('quality');
  const lite = q === 'lite' || (q !== 'full' && coarse && localStorage_get('bv.quality') !== 'full');
  $('qualityToggle').checked = !lite;
  const suffix = lite ? '_lite' : '';
  const urls = VIEW ? [`models/${VIEW}${suffix}.glb`] : [`models/skeleton${suffix}.glb`, `models/skeleton${suffix}_bysa.glb`];
  setupViewSwitch();

  viewer = new Viewer($('canvasHost'));
  viewer.addEventListener('contextlost', () => fail('The graphics context was lost (the device may be low on memory). Reload the page to continue.', true));
  const t0 = performance.now();
  try {
    await viewer.load(urls, state.structures, p => {
      $('loadBar').style.width = (p * 100).toFixed(0) + '%';
      $('loadText').textContent = (p * 100).toFixed(0) + '%';
    });
  } catch (e) {
    console.error(e);
    return fail('The 3D model could not be loaded. Check your connection and reload.', true);
  }
  const loadMs = performance.now() - t0;
  $('loading').hidden = true;

  quiz = new Quiz({
    pool: () => visibleIds().filter(id => (VIEW ? VIEWS[VIEW].quiz : ['bone', 'tooth']).includes(state.structures[id].kind) && !state.faded.has(id)),
    reachable: id => !!viewer.clickablePoint(id, pickable(), 30),
    structures: state.structures,
    ui: { root: $('quiz'), target: $('quizTarget'), feedback: $('quizFeedback'), score: $('quizScore') },
    onCorrect: id => flashCorrect(id),
    onReveal: id => { state.quizReveal = id; applyMaterials(); viewer.frame([id], { minRadius: 0.08 }); },
    onEnd: () => { $('quizBtn').textContent = 'Quiz'; state.quizReveal = null; applyMaterials(); announce('Quiz ended'); },
    onNext: () => { if (state.quizReveal) { state.quizReveal = null; applyMaterials(); } },
  });

  buildPresets();
  buildTree();
  wireSearch();
  wireStage();
  wireButtons();
  wireKeys();
  applyVisibility();
  viewer.frame(visibleIds(), { direction: Viewer.VIEWS.front, instant: true });
  viewer.addEventListener('render', updateLabels);
  addEventListener('resize', updateInset);
  updateStatus();

  if (params.get('bone') && state.structures[params.get('bone')]) select(params.get('bone'), { frame: true, from: 'url' });

  if (TEST) exposeTestHooks(loadMs, lite);
  if ('serviceWorker' in navigator && !TEST && (location.protocol === 'https:' || ['localhost', '127.0.0.1'].includes(location.hostname))) {
    navigator.serviceWorker.register('sw.js')
      .then(() => navigator.serviceWorker.ready)
      .then(reg => reg.active && reg.active.postMessage({ cache: urls.map(u => new URL(u, location.href).href) }))
      .catch(() => {});
  }
}

async function fetchJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(url + ' ' + r.status);
  return r.json();
}
function localStorage_get(k) { try { return localStorage.getItem(k); } catch { return null; } }
function localStorage_set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } }

function fail(msg, keepBar) {
  const l = $('loading'); l.hidden = false; l.classList.add('error');
  l.querySelector('.loading-title').textContent = 'Something went wrong';
  $('loadText').textContent = msg;
  if (keepBar) {
    const b = document.createElement('button'); b.className = 'btn'; b.textContent = 'Reload'; b.style.marginTop = '10px';
    b.onclick = () => location.reload(); l.querySelector('.loading-card').append(b);
  }
}

// --- visibility and materials ----------------------------------------------------------------------------------
function isVisible(id) {
  const s = state.structures[id];
  if (state.hidden.has(id)) return false;
  if (state.isolation && !state.isolation.has(id)) return false;
  if (!state.showSoft && SOFT_KINDS.has(s.kind)) return false;
  return true;
}
function visibleIds() { return Object.keys(state.structures).filter(isVisible); }
function pickable() { return viewer.meshes.filter(m => m.visible && !state.faded.has(m.userData.id)); }

function applyVisibility() {
  for (const m of viewer.meshes) m.visible = isVisible(m.userData.id);
  if (state.selected && !isVisible(state.selected)) select(null);
  for (const [id, b] of treeButtons) {
    b.classList.toggle('is-hidden', !isVisible(id));
    b.classList.toggle('is-faded', state.faded.has(id));
  }
  applyMaterials();
  updateStatus();
  if (state.selected) updateIsolateBtn();
}

function applyMaterials() {
  for (const m of viewer.meshes) {
    const id = m.userData.id;
    const sel = id === state.selected || id === state.quizReveal || !!state.group?.has(id), faded = state.faded.has(id);
    const st = id === state.quizCorrect ? 'correct' : sel ? (faded ? 'selfaded' : 'selected')
      : id === state.hovered ? 'hover' : faded ? 'faded' : 'base';
    viewer.setState(id, st);
  }
  viewer.requestRender();
}

function updateStatus() {
  const vis = visibleIds().length, total = Object.keys(state.structures).length;
  const parts = [];
  if (vis < total) parts.push(`${vis} of ${total} shown`);
  if (state.faded.size) parts.push(`${state.faded.size} faded`);
  $('status').textContent = parts.join(' · ');
  $('showAllBtn').disabled = vis === total && !state.faded.size && state.showSoft;
}

// --- selection and info panel ----------------------------------------------------------------------------------
function select(id, { frame = false, from = '3d' } = {}) {
  if (id && !state.structures[id]) return;
  if (id && !isVisible(id)) {           // chosen from the tree/search/quiz: make sure it can be seen
    state.hidden.delete(id);
    if (state.isolation && !state.isolation.has(id)) { state.isolation = null; setPresetPressed(null); }
    if (!state.showSoft && SOFT_KINDS.has(state.structures[id].kind)) { state.showSoft = true; $('softToggle').checked = true; }
    applyVisibility();
  }
  state.selected = id;
  state.group = null;
  for (const g of document.querySelectorAll('#tree .grp[aria-current="true"]')) g.setAttribute('aria-current', 'false');
  for (const [bid, b] of treeButtons) b.setAttribute('aria-current', bid === id ? 'true' : 'false');
  applyMaterials();
  renderPanel();
  if (id) {
    const b = treeButtons.get(id);
    if (b && from !== 'tree') { openTreePath(b); b.scrollIntoView({ block: 'nearest' }); }
    if (frame) viewer.frame([id], { minRadius: 0.05 }); else viewer.focus(id);   // pivot zoom/orbit on this bone
    if (from !== '3d') announce(state.structures[id].label + ' selected');
    if (!TEST) setUrl(id);
  } else if (!TEST) setUrl(null);
}

function setUrl(id) {
  const u = new URLSearchParams();
  if (VIEW) u.set('view', VIEW);
  if (id) u.set('bone', id);
  if (params.get('quality')) u.set('quality', params.get('quality'));
  history.replaceState(null, '', location.pathname + (u.size ? '?' + u : ''));
}
// Header switch between the bone, muscle and vessel viewers; the other views relabel the bone-specific text.
function setupViewSwitch() {
  for (const a of document.querySelectorAll('#viewSwitch a')) a.setAttribute('aria-current', String(a.dataset.view === (VIEW ?? 'bones')));
  if (!VIEW) return;
  const v = VIEWS[VIEW];
  document.title = v.title;
  $('brandText').textContent = v.title;
  document.querySelector('.loading-title').textContent = v.loading;
  $('search').placeholder = v.search;
  $('softToggle').closest('label').hidden = true;
}

function renderPanel() {
  const id = state.selected, panel = $('panel');
  document.body.classList.toggle('panel-open', !!id);
  if (!id) { panel.hidden = true; viewer.setInsetRight(0); return; }
  const s = state.structures[id], c = state.concepts[s.concept];
  panel.hidden = false;
  updateInset();
  $('panelTitle').textContent = s.label;
  updateIsolateBtn();
  $('panelLatin').textContent = s.la || c.la;

  const tags = $('panelTags'); tags.replaceChildren();
  const tagList = [KIND_TEXT[s.kind], state.regions[s.region].en, state.regions[s.region].groups[s.group]];
  if (s.bone206 === null && s.kind === 'bone') tagList.push('not counted in the 206');
  for (const t of tagList) { const e = document.createElement('span'); e.className = 'tag'; e.textContent = t; tags.append(e); }

  $('panelDesc').textContent = c.desc || '';
  $('panelNote').textContent = s.note || '';
  $('fadeBtn').setAttribute('aria-pressed', String(state.faded.has(id)));
  $('fadeBtn').textContent = state.faded.has(id) ? 'Unfade' : 'Fade';

  const art = $('panelArt'); art.replaceChildren();
  const targets = s.art || [];   // from the geometry: tools/contacts.mjs
  if (targets.length) {
    const h = document.createElement('strong'); h.textContent = 'Articulates with'; art.append(h);
    for (const t of targets) {
      const b = document.createElement('button');
      b.textContent = state.structures[t].label;
      b.onclick = () => select(t, { frame: false, from: 'panel' });
      art.append(b);
    }
  } else if (s.attach) {          // muscles: the bones the model is fitted to reach (from the muscle tests)
    const h = document.createElement('strong'); h.textContent = 'Fitted between'; art.append(h);
    const p = document.createElement('p'); p.className = 'attach';
    p.textContent = [s.attach.from.join(', '), s.attach.to.join(', ')].filter(Boolean).join(' → ');
    art.append(p);
  } else if (s.kind === 'bone' && s.concept === 'hyoid') {
    art.textContent = 'Articulates with no other bone.';
  }

  const dl = $('panelIds'); dl.replaceChildren();
  const add = (k, v, href) => {
    const dt = document.createElement('dt'); dt.textContent = k;
    const dd = document.createElement('dd');
    if (href) { const a = document.createElement('a'); a.href = href; a.textContent = v; a.target = '_blank'; a.rel = 'noopener'; dd.append(a); }
    else dd.textContent = v;
    dl.append(dt, dd);
  };
  add('Object', id);
  if (s.ids.fma) add('FMA', s.ids.fma.replace('FMA', ''));
  if (s.ids.ta98) add('TA98', s.ids.ta98);
  if (s.ids.ta2) add('TA2', s.ids.ta2);
  if (s.ids.uberon) add('UBERON', s.ids.uberon.replace('UBERON:', ''));
  if (s.ids.wikidata) add('Wikidata', s.ids.wikidata, 'https://www.wikidata.org/wiki/' + s.ids.wikidata);
  if (s.wiki) add('Wikipedia', 'article', s.wiki);

  const [lt, lurl] = LICENCE_TEXT[s.licence];
  const src = $('panelSource'); src.replaceChildren();
  src.append(`3D mesh: ${SOURCE_TEXT[s.source]}, `);
  const a = document.createElement('a'); a.href = lurl; a.textContent = lt; a.target = '_blank'; a.rel = 'noopener license';
  src.append(a, ', modified. Text: Bones Viewer, CC BY 4.0. ');
  const cr = document.createElement('a'); cr.href = 'credits.html'; cr.textContent = 'Credits'; src.append(cr);
}

function updateInset() {
  viewer.setInsetRight(state.selected && innerWidth > 760 ? $('panel').offsetWidth + 24 : 0);
  // narrow screens: the panel is a bottom sheet; centre the view in the space above it
  requestAnimationFrame(() => {
    const sheet = state.selected && matchMedia(NARROW).matches;
    viewer.setInsetBottom(sheet ? $('stage').getBoundingClientRect().bottom - $('panel').getBoundingClientRect().top : 0);
  });
}

function flashCorrect(id) {
  state.quizCorrect = id; applyMaterials();
  setTimeout(() => { if (state.quizCorrect === id) { state.quizCorrect = null; applyMaterials(); } }, 900);
}

// --- presets, tree, search ------------------------------------------------------------------------------------
function buildPresets() {
  const nav = $('presets');
  for (const p of state.presets) {
    const b = document.createElement('button');
    b.className = 'chip'; b.textContent = p.en; b.dataset.preset = p.id; b.setAttribute('aria-pressed', String(p.id === 'all'));
    b.onclick = () => applyPreset(p.id);
    nav.append(b);
  }
}
function setPresetPressed(pid) {
  state.preset = pid;
  for (const b of $('presets').children) b.setAttribute('aria-pressed', String(b.dataset.preset === pid));
}
function applyPreset(pid, { instant = false } = {}) {
  const p = state.presets.find(x => x.id === pid); if (!p) return;
  state.isolation = pid === 'all' ? null : new Set(p.members);
  state.hidden.clear();
  setPresetPressed(pid);
  applyVisibility();
  const dir = pid === 'hand_R' || pid === 'hand_L' || pid === 'foot_R' || pid === 'foot_L' ? null : Viewer.VIEWS.front;
  viewer.frame(visibleIds(), { direction: dir || presetDirection(pid), instant });
  announce(`${p.en}: ${visibleIds().length} structures shown`);
  if (quiz.active) quiz.next();
  closeDrawer();
}
function presetDirection(pid) {
  // hands are seen palm-forward from the front; feet from above and in front
  if (pid.startsWith('foot')) return new THREE.Vector3(0, 1, 0.6);
  return Viewer.VIEWS.front;
}

function buildTree() {
  const tree = $('tree');
  const byRegion = {};
  for (const s of Object.values(state.structures)) ((byRegion[s.region] ??= {})[s.group] ??= []).push(s);
  const sideOrder = { right: 0, null: 1, left: 2 };
  // a tree row: the round ▸ button expands/collapses, the name selects every structure under it
  const node = (name, ids, cls) => {
    const n = document.createElement('div'); n.className = 'node ' + cls;
    const row = document.createElement('div'); row.className = 'row';
    const tw = document.createElement('button'); tw.className = 'twist'; tw.textContent = '▸';
    tw.setAttribute('aria-expanded', 'false'); tw.setAttribute('aria-label', 'Expand ' + name);
    const lb = document.createElement('button'); lb.className = 'grp'; lb.setAttribute('aria-current', 'false');
    lb.innerHTML = '<span class="label"></span><span class="count"></span>';
    lb.querySelector('.label').textContent = name; lb.querySelector('.count').textContent = ids.length;
    const kids = document.createElement('div'); kids.className = 'kids'; kids.hidden = true;
    tw.onclick = () => setOpen(n, kids.hidden);
    lb.onclick = () => { if (lb.getAttribute('aria-current') === 'true') return select(null); selectGroup(ids, name, lb); closeDrawer(); };
    row.append(tw, lb); n.append(row, kids);
    return [n, kids];
  };
  for (const [rid, r] of Object.entries(state.regions)) {
    const groups = byRegion[rid]; if (!groups) continue;
    const [det, rk] = node(r.en, Object.values(groups).flat().map(s => s.id), 'region');
    for (const [gid, gname] of Object.entries(r.groups)) {
      const items = groups[gid]; if (!items) continue;
      items.sort((a, b) => (sideOrder[a.side] - sideOrder[b.side]) || (a.order - b.order) || a.label.localeCompare(b.label));
      const [gd, gk] = node(gname, items.map(s => s.id), 'group');
      const ul = document.createElement('ul');
      for (const s of items) {
        const li = document.createElement('li'); const b = document.createElement('button');
        b.textContent = s.label; b.dataset.id = s.id; b.setAttribute('aria-current', 'false');
        b.onclick = () => { if (state.selected === s.id) return select(null); select(s.id, { frame: true, from: 'tree' }); closeDrawer(); };
        li.append(b); ul.append(li); treeButtons.set(s.id, b);
      }
      gk.append(ul); rk.append(gd);
    }
    tree.append(det);
  }
}
function setOpen(n, open) {
  const kids = n.querySelector(':scope > .kids'), tw = n.querySelector(':scope > .row > .twist');
  kids.hidden = !open; n.classList.toggle('open', open);
  tw.setAttribute('aria-expanded', String(open));
  tw.setAttribute('aria-label', (open ? 'Collapse ' : 'Expand ') + n.querySelector(':scope > .row .label').textContent);
}
function openTreePath(el) { for (let n = el.closest('.node'); n; n = n.parentElement.closest('.node')) setOpen(n, true); }
function selectGroup(ids, name, btn) {
  select(null);
  const hidden = ids.filter(id => !isVisible(id));
  if (hidden.length) {                    // same rule as a single pick: make the chosen bones visible
    for (const id of hidden) state.hidden.delete(id);
    if (state.isolation && ids.some(id => !state.isolation.has(id))) { state.isolation = null; setPresetPressed(null); }
    if (!state.showSoft && ids.some(id => SOFT_KINDS.has(state.structures[id].kind))) { state.showSoft = true; $('softToggle').checked = true; }
    applyVisibility();
  }
  state.group = new Set(ids);
  btn.setAttribute('aria-current', 'true');
  applyMaterials();
  viewer.frame(ids, { minRadius: 0.05 });
  announce(`${name}: ${ids.length} selected`);
}
function wireSearch() {
  const input = $('search'), list = $('results');
  let items = [], active = -1;
  const render = () => {
    list.replaceChildren();
    const qv = input.value.trim();
    if (!qv) { list.hidden = true; input.setAttribute('aria-expanded', 'false'); return; }
    items = search(index, qv, 12);
    list.hidden = false; input.setAttribute('aria-expanded', 'true');
    if (!items.length) { const li = document.createElement('li'); li.className = 'empty'; li.textContent = 'No matches'; list.append(li); return; }
    items.forEach((id, i) => {
      const s = state.structures[id], li = document.createElement('li');
      li.id = 'res-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', String(i === active));
      const t = document.createElement('span'); t.textContent = s.label;
      const l = document.createElement('small'); l.textContent = s.la || state.concepts[s.concept].la; l.lang = 'la';
      li.append(t, l);
      li.onmousedown = e => { e.preventDefault(); choose(i); };
      list.append(li);
    });
    input.setAttribute('aria-activedescendant', active >= 0 ? 'res-' + active : '');
  };
  const choose = i => {
    const id = items[i]; if (!id) return;
    select(id, { frame: true, from: 'search' });
    input.value = ''; active = -1; render(); closeDrawer();
  };
  input.addEventListener('input', () => { active = 0; render(); if (!items.length) active = -1; });
  input.addEventListener('keydown', e => {
    if (e.key === 'ArrowDown') { active = Math.min(items.length - 1, active + 1); render(); e.preventDefault(); }
    else if (e.key === 'ArrowUp') { active = Math.max(0, active - 1); render(); e.preventDefault(); }
    else if (e.key === 'Enter') { choose(active < 0 ? 0 : active); e.preventDefault(); }
    else if (e.key === 'Escape') { if (input.value) { input.value = ''; render(); e.stopPropagation(); } else input.blur(); }
  });
  input.addEventListener('blur', () => setTimeout(() => { list.hidden = true; input.setAttribute('aria-expanded', 'false'); }, 120));
  input.addEventListener('focus', render);
}

// --- canvas interaction ---------------------------------------------------------------------------------------
function wireStage() {
  const c = viewer.canvas, tip = $('tooltip');
  let down = null, pending = null, touches = 0;
  c.addEventListener('pointerdown', e => {
    touches++; down = touches === 1 ? { x: e.clientX, y: e.clientY, t: performance.now() } : null;
  });
  const end = () => { touches = Math.max(0, touches - 1); };
  c.addEventListener('pointercancel', () => { end(); down = null; });
  c.addEventListener('pointerup', e => {
    end();
    if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 6) { down = null; return; }  // a drag orbits
    down = null;
    const id = viewer.pick(e.clientX, e.clientY, pickable());
    if (quiz.active) { if (id) quiz.answer(id); return; }
    // clicking the highlighted bone (or any bone of the highlighted group) again clears the highlight
    select(id && (id === state.selected || state.group?.has(id)) ? null : id);
  });
  c.addEventListener('dblclick', e => {
    if (quiz.active) return;                 // would reveal the answer
    const id = viewer.pick(e.clientX, e.clientY, pickable());
    if (id) { select(id); viewer.frame([id], { minRadius: 0.05 }); }
  });
  c.addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse' || e.buttons) { if (state.hovered) setHover(null); tip.hidden = true; return; }
    if (pending) return;
    pending = requestAnimationFrame(() => {
      pending = null;
      const id = viewer.pick(e.clientX, e.clientY, pickable());
      setHover(id);
      if (id && !quiz.active) {
        const r = $('stage').getBoundingClientRect();
        tip.textContent = state.structures[id].label; tip.hidden = false;
        tip.style.left = (e.clientX - r.left + 14) + 'px'; tip.style.top = (e.clientY - r.top + 14) + 'px';
      } else tip.hidden = true;
    });
  });
  c.addEventListener('pointerleave', () => { setHover(null); tip.hidden = true; });
}
function setHover(id) {
  if (id === state.hovered) return;
  state.hovered = id; viewer.canvas.style.cursor = id ? 'pointer' : '';
  applyMaterials();
}

// --- buttons and keys -----------------------------------------------------------------------------------------
function hideSelected() { const id = state.selected; if (!id) return; state.hidden.add(id); state.faded.delete(id); select(null); applyVisibility(); announce(state.structures[id].label + ' hidden'); }
const isIsolated = id => !!id && state.preIso?.id === id && state.isolation?.size === 1 && state.isolation.has(id);
// Isolate toggles: the second press (button reads "Unisolate") brings back exactly what was shown before.
function isolateSelected() {
  const id = state.selected; if (!id) return;
  if (isIsolated(id)) {
    const p = state.preIso; state.preIso = null;
    state.isolation = p.isolation; state.hidden = p.hidden; setPresetPressed(p.preset);
    applyVisibility(); updateIsolateBtn(); announce(state.structures[id].label + ' unisolated'); return;
  }
  state.preIso = { id, isolation: state.isolation, hidden: new Set(state.hidden), preset: state.preset };
  state.isolation = new Set([id]); state.hidden.clear(); setPresetPressed(null); applyVisibility(); updateIsolateBtn();
  viewer.frame([id], { minRadius: 0.02 }); announce(state.structures[id].label + ' isolated');
}
function updateIsolateBtn() {
  const on = isIsolated(state.selected), b = $('isolateBtn');
  b.textContent = on ? 'Unisolate' : 'Isolate'; b.title = (on ? 'Unisolate' : 'Isolate') + ' (I)';
  b.setAttribute('aria-pressed', String(on));
}
function fadeSelected() {
  const id = state.selected; if (!id) return;
  if (state.faded.has(id)) state.faded.delete(id); else state.faded.add(id);
  const faded = state.faded.has(id);
  applyVisibility(); renderPanel(); announce(state.structures[id].label + (faded ? ' faded' : ' unfaded'));
}
function showAll() {
  state.hidden.clear(); state.faded.clear(); state.isolation = null; state.showSoft = true; $('softToggle').checked = true;
  setPresetPressed('all'); applyVisibility(); announce('All structures shown');
}
function resetView() { viewer.frame(visibleIds(), { direction: Viewer.VIEWS.front }); }

function wireButtons() {
  $('panelClose').onclick = () => select(null);
  $('focusBtn').onclick = () => state.selected && viewer.frame([state.selected], { minRadius: 0.05 });
  $('isolateBtn').onclick = isolateSelected;
  $('hideBtn').onclick = hideSelected;
  $('fadeBtn').onclick = fadeSelected;
  $('showAllBtn').onclick = () => { showAll(); resetView(); };
  $('resetBtn').onclick = resetView;
  $('viewSelect').onchange = e => {
    const v = e.target.value; if (!v) return;
    viewer.frame(visibleIds(), { direction: Viewer.VIEWS[v] }); e.target.value = '';
  };
  $('labelsBtn').onclick = toggleLabels;
  $('quizBtn').onclick = () => {
    if (quiz.active) { quiz.end(); return; }
    select(null); setHover(null);
    if (quiz.start()) $('quizBtn').textContent = 'End quiz';
  };
  $('quizReveal').onclick = () => quiz.reveal();
  $('quizSkip').onclick = () => quiz.next(true);
  $('quizEnd').onclick = () => quiz.end();
  $('softToggle').onchange = e => { state.showSoft = e.target.checked; applyVisibility(); };
  $('qualityToggle').onchange = e => {
    const full = e.target.checked; localStorage_set('bv.quality', full ? 'full' : 'lite');
    const u = new URL(location.href); u.searchParams.set('quality', full ? 'full' : 'lite'); location.href = u.toString();
  };
  $('browseBtn').onclick = () => setDrawer(!$('sidebar').classList.contains('open'));
  document.querySelector('.skip').addEventListener('click', e => { e.preventDefault(); focusSearch(); });
  matchMedia(NARROW).addEventListener('change', () => setDrawer(false));
  setDrawer(false);
}
const NARROW = '(max-width: 760px)';
// On narrow screens the sidebar is a drawer: when closed it is inert (no Tab stops, hidden from screen readers).
function setDrawer(open) {
  const narrow = matchMedia(NARROW).matches;
  $('sidebar').classList.toggle('open', open && narrow);
  $('sidebar').inert = narrow && !open;
  $('browseBtn').setAttribute('aria-expanded', String(open && narrow));
  if (open && narrow) $('search').focus();
}
function closeDrawer() { setDrawer(false); }
function focusSearch() { if (matchMedia(NARROW).matches) setDrawer(true); else $('search').focus(); }

function wireKeys() {
  addEventListener('keydown', e => {
    const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement?.tagName) && document.activeElement.type !== 'checkbox';
    if (e.key === 'Escape') {
      if ($('sidebar').classList.contains('open')) closeDrawer();
      else if (state.selected) select(null);
      return;
    }
    if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k === '/') { e.preventDefault(); focusSearch(); }
    else if (k === 'h') hideSelected();
    else if (k === 'i') isolateSelected();
    else if (k === 'x') fadeSelected();
    else if (k === 'a') { showAll(); resetView(); }
    else if (k === 'r') resetView();
    else if (k === 'l') toggleLabels();
  });
}

// --- labels -----------------------------------------------------------------------------------------------------
function toggleLabels() {
  state.labels = !state.labels;
  $('labelsBtn').setAttribute('aria-pressed', String(state.labels));
  if (state.labels && visibleIds().filter(id => !SOFT_KINDS.has(state.structures[id].kind)).length > LABEL_LIMIT) {
    announce(`Labels show when ${LABEL_LIMIT} or fewer bones are visible. Pick a region first.`, true);
  }
  updateLabels(); viewer.requestRender();
}
function updateLabels() {
  const layer = $('labels');
  if (!state.labels) { if (layer.childElementCount) layer.replaceChildren(); return; }
  let ids = visibleIds().filter(id => !SOFT_KINDS.has(state.structures[id].kind) && !state.faded.has(id));
  if (ids.length > LABEL_LIMIT) ids = state.selected ? [state.selected] : [];
  const r = $('stage').getBoundingClientRect();
  const camPos = viewer.camera.position;
  const placed = [];
  const items = ids.map(id => ({ id, c: viewer.byId.get(id).userData.center }))
    .sort((a, b) => a.c.distanceTo(camPos) - b.c.distanceTo(camPos));
  const frag = document.createDocumentFragment();
  for (const { id, c } of items) {
    const p = viewer.screenOf(c); if (p.behind) continue;
    const x = p.x - r.left, y = p.y - r.top;
    const w = state.structures[id].short.length * 6.4 + 12, h = 16;
    if (x < 0 || y < 0 || x > r.width || y > r.height) continue;
    if (placed.some(q => Math.abs(q.x - x) < (q.w + w) / 2 && Math.abs(q.y - y) < h)) continue;   // skip overlaps
    placed.push({ x, y, w });
    const el = document.createElement('span');
    el.textContent = state.structures[id].short; el.style.left = x + 'px'; el.style.top = y + 'px';
    frag.append(el);
  }
  layer.replaceChildren(frag);
}

let announceTimer;
function announce(msg, visible) {
  $('announcer').textContent = msg;
  if (visible) {
    const s = $('status'); s.textContent = msg; clearTimeout(announceTimer);
    announceTimer = setTimeout(updateStatus, 4000);
  }
}

// --- test hooks (only with ?test) -------------------------------------------------------------------------------
function exposeTestHooks(loadMs, lite) {
  window.__bv = {
    loadMs, lite,
    stats: () => ({
      meshes: viewer.meshes.length, visible: viewer.meshes.filter(m => m.visible).length,
      tris: viewer.meshes.reduce((s, m) => s + (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3, 0),
      calls: viewer.renderer.info.render.calls, fps: viewer.fps(), lastRayMs: viewer.lastRayMs,
      target: viewer.controls.target.toArray(), animating: !!viewer.anim,
      selected: state.selected, group: state.group ? [...state.group] : null, preset: state.preset, hidden: [...state.hidden], faded: [...state.faded],
      quiz: quiz.active ? { target: quiz.target, score: quiz.stats, revealed: state.quizReveal } : null,
    }),
    ids: () => Object.keys(state.structures),
    center: id => viewer.byId.get(id).userData.center.toArray(),
    // Screen point on the bone whose ray hits it first, for real-click tests.
    pickPoint: id => viewer.clickablePoint(id, pickable()),
    // Visible bones with any bounding-box corner projected outside the canvas (framing check).
    offscreen() {
      const r = viewer.canvas.getBoundingClientRect(), out = [];
      for (const m of viewer.meshes) {
        if (!m.visible) continue;
        const { min, max } = m.userData.box;
        for (let k = 0; k < 8; k++) {
          const p = viewer.screenOf(new THREE.Vector3(k & 1 ? max.x : min.x, k & 2 ? max.y : min.y, k & 4 ? max.z : min.z));
          if (p.x < r.left - 1 || p.x > r.right + 1 || p.y < r.top - 1 || p.y > r.bottom + 1) { out.push(m.userData.id); break; }
        }
      }
      return out;
    },
    select: id => select(id, { from: 'test' }),
    preset: pid => applyPreset(pid, { instant: true }),
    isolate: id => { state.isolation = new Set([id]); state.hidden.clear(); applyVisibility(); viewer.frame([id], { instant: true, direction: Viewer.VIEWS.front }); },
    frameInstant: (ids, dir) => viewer.frame(ids, { instant: true, direction: dir ? Viewer.VIEWS[dir] : null }),
    showAll: () => { showAll(); viewer.frame(visibleIds(), { instant: true, direction: Viewer.VIEWS.front }); },
    // resolves once the camera, damping and panel-inset animations have settled and a frame has been drawn
    render: () => new Promise(r => { viewer.requestRender(); const wait = () => (viewer.running ? requestAnimationFrame(wait) : r()); requestAnimationFrame(wait); }),
  };
  window.__bvReady = true;
}

init().catch(e => { console.error(e); fail('The viewer failed to start: ' + e.message, true); });
