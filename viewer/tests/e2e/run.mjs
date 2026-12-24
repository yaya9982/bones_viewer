// End-to-end tests in headless Chromium against the production build (vite preview).
// usage: npm run build && npm run test:e2e        (Playwright: the global install, or set PLAYWRIGHT_PATH)
// Writes tests/e2e/report/report.json and screenshots. Exit code 1 if any check fails.
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync, readFileSync, existsSync } from 'node:fs';
import { execSync } from 'node:child_process';

const require = createRequire(import.meta.url);
const pwPath = process.env.PLAYWRIGHT_PATH || (() => {
  try { return require.resolve('playwright'); } catch { return execSync('npm root -g').toString().trim() + '/playwright'; }
})();
const { chromium, devices } = require(pwPath);
const axeSource = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');

const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const OUT = ROOT + 'tests/e2e/report/';
mkdirSync(OUT, { recursive: true });
const PORT = 4173, BASE = `http://127.0.0.1:${PORT}/`;
const S = JSON.parse(readFileSync(ROOT + 'public/data/structures.json', 'utf8')).structures;
const ONLY = process.argv[2] ? new RegExp(process.argv[2]) : null;

if (!existsSync(ROOT + 'dist/index.html')) { console.error('Run `npm run build` first.'); process.exit(2); }
const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort'], { cwd: ROOT, stdio: 'pipe', shell: process.platform === 'win32' });
await waitFor(async () => { try { return (await fetch(BASE)).ok; } catch { return false; } }, 20000);

const browser = await chromium.launch();
const results = [];
let failed = 0;

async function check(name, fn) {
  if (ONLY && !ONLY.test(name)) return;
  const t0 = Date.now();
  try {
    const info = await fn();
    results.push({ name, ok: true, ms: Date.now() - t0, info });
    console.log(`ok   ${name} (${Date.now() - t0} ms)${info ? ' ' + JSON.stringify(info) : ''}`);
  } catch (e) {
    failed++;
    results.push({ name, ok: false, ms: Date.now() - t0, error: String(e.stack || e) });
    console.log(`FAIL ${name}: ${e.message}`);
  }
}
function assert(c, msg) { if (!c) throw new Error(msg); }
async function waitFor(f, ms) { const t = Date.now(); while (Date.now() - t < ms) { if (await f()) return; await new Promise(r => setTimeout(r, 100)); } throw new Error('timeout'); }

async function open(url = '?test=1', opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, ...opts });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('requestfailed', r => errors.push('request failed: ' + r.url()));
  const t0 = Date.now();
  await page.goto(BASE + url);
  await page.waitForFunction(() => window.__bvReady, null, { timeout: 120000 });
  return { ctx, page, errors, readyMs: Date.now() - t0 };
}
const stats = page => page.evaluate(() => window.__bv.stats());
const title = page => page.textContent('#panelTitle');
async function clickBone(page, id) {
  await page.evaluate(() => window.__bv.render());
  const pt = await page.evaluate(i => window.__bv.pickPoint(i), id);
  if (!pt) return false;
  await page.mouse.click(pt[0], pt[1]);
  return true;
}

// ------------------------------------------------------------------------------------------------------------
await check('desktop: loads 287 bones (~860k triangles) with no errors', async () => {
  const { ctx, page, errors, readyMs } = await open();
  const s = await stats(page);
  assert(s.meshes === 287, 'meshes ' + s.meshes);
  assert(s.tris > 800e3 && s.tris < 900e3, 'tris ' + s.tris);
  assert(!(await page.evaluate(() => window.__bv.lite)), 'desktop should load the full-detail model');
  await page.waitForTimeout(300);
  await page.screenshot({ path: OUT + 'desktop.png' });
  assert(errors.length === 0, errors.join('\n'));
  const loadMs = await page.evaluate(() => window.__bv.loadMs);
  await ctx.close();
  return { readyMs, modelLoadMs: Math.round(loadMs), drawCalls: s.calls, tris: s.tris };
});

await check('picking: a real click selects every one of the 287 structures (isolated)', async () => {
  const { ctx, page } = await open();
  const bad = [];
  for (const id of Object.keys(S)) {
    await page.evaluate(i => window.__bv.isolate(i), id);
    if (!(await clickBone(page, id))) { bad.push(id + ' (no visible point)'); continue; }
    const t = await title(page);
    if (t !== S[id].label) bad.push(`${id}: got "${t}"`);
  }
  await ctx.close();
  assert(bad.length === 0, bad.join('; '));
  return { picked: Object.keys(S).length };
});

await check('picking in context: every bone visible from front/back/sides of the whole skeleton picks correctly', async () => {
  const { ctx, page } = await open();
  const seen = new Set(), wrong = [];
  for (const dir of ['front', 'back', 'left', 'right']) {
    await page.evaluate(d => window.__bv.frameInstant(window.__bv.ids(), d), dir);
    await page.evaluate(() => window.__bv.render());
    for (const id of Object.keys(S)) {
      if (seen.has(id)) continue;
      if (!(await clickBone(page, id))) continue;
      const t = await title(page);
      if (t === S[id].label) seen.add(id); else wrong.push(`${id} (${dir}): "${t}"`);
    }
  }
  await ctx.close();
  assert(wrong.length === 0, wrong.slice(0, 10).join('; '));
  return { reachableFromOutside: seen.size, hiddenInside: 287 - seen.size };
});

await check('presets isolate the right structures and frame them inside the viewport', async () => {
  const { ctx, page } = await open();
  const presets = await page.evaluate(() => [...document.querySelectorAll('#presets .chip')].map(b => b.dataset.preset));
  const out = {};
  for (const pid of presets) {
    await page.click(`#presets [data-preset="${pid}"]`);
    await page.waitForTimeout(700);    // camera fly
    const s = await stats(page);
    out[pid] = s.visible;
    await page.screenshot({ path: OUT + `preset_${pid}.png` });
  }
  await ctx.close();
  assert(out.all === 287 && out.hand_R === 30 && out.foot_L === 28 && out.head === 57, JSON.stringify(out));
  return out;
});

await check('framing: every preset keeps all its bones on screen', async () => {
  const { ctx, page } = await open();
  const off = await page.evaluate(async () => {
    const res = {};
    for (const b of document.querySelectorAll('#presets .chip')) {
      window.__bv.preset(b.dataset.preset);
      await window.__bv.render();
      res[b.dataset.preset] = window.__bv.offscreen();
    }
    return res;
  });
  await ctx.close();
  assert(Object.values(off).every(l => l.length === 0), JSON.stringify(off));
  return Object.fromEntries(Object.entries(off).map(([k, v]) => [k, v.length]));
});

await check('panel: content, articulations, identifiers and licence line', async () => {
  const { ctx, page } = await open();
  await page.evaluate(() => window.__bv.select('Hand_Scaphoid_R'));
  assert((await title(page)) === 'Right scaphoid', 'title');
  assert((await page.textContent('#panelLatin')) === 'Os scaphoideum', 'latin');
  assert((await page.textContent('#panelSource')).includes('CC BY-SA 2.1 JP'), 'BY-SA licence line for hand');
  const arts = await page.$$eval('#panelArt button', bs => bs.map(b => b.textContent));
  assert(arts.includes('Right radius') && arts.includes('Right lunate'), 'articulations ' + arts);
  await page.click('#panelArt button:text("Right radius")');
  assert((await title(page)) === 'Right radius', 'articulation click');
  assert((await page.textContent('#panelSource')).includes('CC BY 4.0'), 'BY licence line for radius');
  await page.click('.ids summary');
  assert((await page.textContent('#panelIds')).includes('A02.4.05.001'), 'TA98 for radius');
  await page.evaluate(() => window.__bv.select('Stapes_L'));
  assert((await page.textContent('#panelSource')).includes('OpenEar'), 'ossicle source');
  await page.screenshot({ path: OUT + 'panel.png' });
  await ctx.close();
  return { arts };
});

await check('hide / isolate / fade / show all via buttons and keys', async () => {
  const { ctx, page } = await open();
  await page.evaluate(() => window.__bv.select('Femur_R'));
  await page.click('#hideBtn');
  let s = await stats(page);
  assert(s.visible === 286 && s.hidden.includes('Femur_R') && !s.selected, 'hide');
  assert(await page.$eval('#tree [data-id="Femur_R"]', b => b.classList.contains('is-hidden')), 'tree shows hidden');
  await page.keyboard.press('a');
  s = await stats(page); assert(s.visible === 287, 'show all key');
  await page.evaluate(() => window.__bv.select('Humerus_L'));
  await page.keyboard.press('i');
  s = await stats(page); assert(s.visible === 1, 'isolate key ' + s.visible);
  assert((await page.textContent('#isolateBtn')) === 'Unisolate', 'button becomes Unisolate');
  await page.click('#isolateBtn');
  s = await stats(page); assert(s.visible === 287 && s.selected === 'Humerus_L', 'unisolate brings all back ' + s.visible);
  assert((await page.textContent('#isolateBtn')) === 'Isolate', 'button back to Isolate');
  await page.click('#presets [data-preset="thorax"]');
  await page.evaluate(() => window.__bv.select('Rib3_L'));
  const thorax = (await stats(page)).visible;
  await page.click('#isolateBtn'); await page.click('#isolateBtn');
  s = await stats(page); assert(s.visible === thorax && s.preset === 'thorax', 'unisolate restores the preset view');
  await page.keyboard.press('i');
  await page.click('#showAllBtn');
  s = await stats(page); assert(s.visible === 287, 'show all button');
  await page.evaluate(() => window.__bv.select('Scapula_L'));
  await page.keyboard.press('x');
  s = await stats(page); assert(s.faded.includes('Scapula_L'), 'fade');
  // faded bones are click-through: the rib behind becomes pickable
  await page.keyboard.press('x');
  s = await stats(page); assert(!s.faded.includes('Scapula_L'), 'unfade');
  await page.evaluate(() => window.__bv.select('Scapula_L'));
  await page.keyboard.press('h');
  await page.keyboard.press('Escape');
  await ctx.close();
});

await check('faded bones are not clickable (click goes through)', async () => {
  const { ctx, page } = await open();
  await page.evaluate(() => window.__bv.preset('thorax'));
  await page.evaluate(() => window.__bv.select('SternumBody'));
  const pt = await page.evaluate(() => window.__bv.pickPoint('SternumBody'));
  await page.click('#fadeBtn');
  await page.evaluate(() => window.__bv.render());
  await page.mouse.click(pt[0], pt[1]);
  const t = await title(page).catch(() => '');
  await ctx.close();
  assert(t !== 'Body of sternum', 'faded sternum was picked');
  return { clickedThroughTo: t || '(nothing)' };
});

await check('search: English, Latin and codes; keyboard navigation', async () => {
  const { ctx, page } = await open();
  await page.keyboard.press('/');
  assert(await page.evaluate(() => document.activeElement.id === 'search'), '/ focuses search');
  await page.keyboard.type('os hamatum');
  await page.waitForSelector('#results li[role=option]');
  const first = await page.textContent('#results li[role=option] span');
  assert(/hamate/i.test(first), 'first result ' + first);
  await page.keyboard.press('Enter');
  assert(/hamate/i.test(await title(page)), 'enter selects');
  await page.fill('#search', 'C5');
  await page.keyboard.press('Enter');
  assert((await title(page)) === 'Fifth cervical vertebra (C5)', 'code search');
  await page.fill('#search', 'left kneecap');
  await page.keyboard.press('ArrowDown'); await page.keyboard.press('ArrowUp'); await page.keyboard.press('Enter');
  assert((await title(page)) === 'Left patella', 'synonym + side');
  await page.fill('#search', 'qqqq');
  assert((await page.textContent('#results')).includes('No matches'), 'no matches');
  await ctx.close();
});

await check('tree: selecting from the tree selects, frames, and marks the item', async () => {
  const { ctx, page } = await open();
  await page.click('#tree .twist[aria-label="Expand Foot"]');
  await page.click('#tree .twist[aria-label="Expand Tarsal bones"]');
  await page.click('#tree [data-id="Talus_L"]');
  assert((await title(page)) === 'Left talus', 'title');
  assert((await page.getAttribute('#tree [data-id="Talus_L"]', 'aria-current')) === 'true', 'aria-current');
  await page.click('#tree [data-id="Talus_L"]');
  assert((await stats(page)).selected === null, 'second click clears the selection');
  await page.click('#tree [data-id="Talus_L"]');
  // selecting a hidden bone from the tree un-hides it
  await page.keyboard.press('h');
  await page.click('#tree [data-id="Talus_L"]');
  const s = await stats(page);
  assert(s.selected === 'Talus_L' && !s.hidden.includes('Talus_L'), 'unhide on tree select');
  await ctx.close();
});

await check('tree: a group name selects the whole group; only the round button expands it', async () => {
  const { ctx, page } = await open();
  await page.click('#tree .twist[aria-label="Expand Thorax"]');
  await page.click('#tree .grp:has-text("Ribs")');
  const s = await stats(page);
  assert(s.selected === null && s.group && s.group.length >= 24 && s.group.every(id => /rib/i.test(id)), `group ${s.group && s.group.length}`);
  assert(await page.locator('#tree .twist[aria-label="Expand Ribs"]').isVisible(), 'ribs still collapsed');
  assert((await page.getAttribute('#tree .grp:has-text("Ribs")', 'aria-current')) === 'true', 'group marked');
  await page.click('#tree .grp:has-text("Ribs")');
  assert((await stats(page)).group === null, 'second click clears the group');
  await page.click('#tree .grp:has-text("Ribs")');
  await page.click('#tree .twist[aria-label="Expand Ribs"]');
  assert(await page.locator('#tree .twist[aria-label="Collapse Ribs"]').isVisible(), 'expands on the button');
  await ctx.close();
});

await check('3D: clicking the highlighted bone, or a bone of the highlighted group, clears it', async () => {
  const { ctx, page } = await open();
  await clickBone(page, 'Femur_R');
  assert((await stats(page)).selected === 'Femur_R', 'selected');
  await clickBone(page, 'Femur_R');
  assert((await stats(page)).selected === null, 'cleared');
  await page.click('#tree .twist[aria-label="Expand Thorax"]');
  await page.click('#tree .grp:has-text("Ribs")');
  await clickBone(page, 'Rib7_L');
  const s = await stats(page);
  assert(s.group === null && s.selected === null, 'group cleared from 3D');
  await ctx.close();
});

await check('3D: clicking a bone makes its centre the zoom/orbit pivot (leg, then finger)', async () => {
  const { ctx, page } = await open();
  const pivotOn = async id => {
    await page.waitForFunction(() => !window.__bv.stats().animating);
    const s = await stats(page), c = await page.evaluate(i => window.__bv.center(i), id);
    return Math.hypot(...s.target.map((v, k) => v - c[k])) < 1e-4;
  };
  for (const id of ['Femur_R', 'Hand_DP2_R']) {
    if (id !== 'Femur_R') { await page.click('#presets [data-preset="hand_R"]'); await page.waitForFunction(() => !window.__bv.stats().animating); }
    assert(await clickBone(page, id), 'clickable ' + id);
    assert(await pivotOn(id), 'pivot on ' + id);
  }
  // zooming in moves the camera toward the pinned bone
  const before = await stats(page);
  const box = await page.$eval('canvas', e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; });
  await page.mouse.move(box[0], box[1]); await page.mouse.wheel(0, -400); await page.waitForTimeout(600);
  const after = await stats(page);
  assert(Math.hypot(...after.target.map((v, k) => v - before.target[k])) < 1e-4, 'pivot kept while zooming');
  await ctx.close();
});

await check('labels: shown for an isolated region, no overlaps; hidden for the whole body', async () => {
  const { ctx, page } = await open();
  await page.click('#labelsBtn');
  await page.evaluate(() => window.__bv.render());
  const whole = await page.$$eval('#labels span', s => s.length);
  await page.click('#presets [data-preset="hand_R"]');
  await page.waitForTimeout(800);
  await page.evaluate(() => window.__bv.render());
  const rects = await page.$$eval('#labels span', s => s.map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom, e.textContent]; }));
  const overlaps = rects.filter((a, i) => rects.some((b, j) => j > i && a[0] < b[2] - 2 && b[0] < a[2] - 2 && a[1] < b[3] - 2 && b[1] < a[3] - 2));
  await page.screenshot({ path: OUT + 'labels_hand.png' });
  await ctx.close();
  assert(whole === 0, 'labels on whole body: ' + whole);
  assert(rects.length >= 10, 'hand labels ' + rects.length);
  assert(overlaps.length === 0, 'overlapping labels ' + overlaps.map(o => o[4]));
  return { handLabels: rects.length };
});

await check('quiz: right answer, wrong answer, skip, reveal; score kept in localStorage', async () => {
  const { ctx, page } = await open();
  await page.click('#presets [data-preset="upper_limb"]');
  await page.waitForTimeout(700);
  await page.click('#quizBtn');
  let q = (await stats(page)).quiz;
  assert(q && q.target, 'quiz started');
  const wrong = Object.keys(S).find(id => S[id].region === 'upper_limb' && id !== q.target);
  await clickBone(page, wrong);
  assert(/Try again/.test(await page.textContent('#quizFeedback')), 'wrong feedback');
  await clickBone(page, q.target);
  assert(/Correct/.test(await page.textContent('#quizFeedback')), 'right feedback');
  await page.waitForTimeout(1300);
  const q2 = (await stats(page)).quiz;
  assert(q2.target && q2.target !== q.target, 'next question');
  await page.click('#quizSkip');
  assert(/Skipped/.test(await page.textContent('#quizFeedback')), 'skip');
  await page.click('#quizReveal');
  const st = await stats(page);
  assert(st.quiz.revealed === st.quiz.target && !st.selected, 'reveal highlights the target without opening the panel');
  await page.screenshot({ path: OUT + 'quiz.png' });
  const stored = await page.evaluate(() => JSON.parse(localStorage.getItem('bv.quiz')));
  assert(stored.asked >= 3 && stored.firstTry === 0, 'stored ' + JSON.stringify(stored));
  await page.click('#quizEnd');
  assert(await page.isHidden('#quiz'), 'quiz ends');
  await ctx.close();
  return { stored };
});

await check('keyboard: skip link, Escape closes the panel, shortcuts ignored while typing', async () => {
  const { ctx, page } = await open();
  await page.keyboard.press('Tab');
  assert(await page.evaluate(() => document.activeElement.classList.contains('skip')), 'skip link first');
  await page.keyboard.press('Enter');
  await page.evaluate(() => window.__bv.select('Ulna_R'));
  await page.keyboard.press('Escape');
  assert(await page.isHidden('#panel'), 'esc closes panel');
  await page.focus('#search'); await page.keyboard.type('hia');
  assert((await stats(page)).visible === 287, 'typing h/i/a did not trigger shortcuts');
  await ctx.close();
});

await check('accessibility: axe-core finds no WCAG 2.x A/AA violations (light and dark)', async () => {
  const out = {};
  for (const scheme of ['light', 'dark']) {
    const { ctx, page } = await open('?test=1', { colorScheme: scheme });
    await page.evaluate(() => window.__bv.select('Femur_L'));
    await page.click('.ids summary');
    await page.addScriptTag({ content: axeSource });
    const r = await page.evaluate(() => window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }));
    out[scheme] = r.violations.map(v => `${v.id} (${v.nodes.length}): ${v.nodes.slice(0, 2).map(n => n.target.join(' ')).join(', ')}`);
    await page.screenshot({ path: OUT + `theme_${scheme}.png` });
    await ctx.close();
  }
  assert(out.light.length === 0 && out.dark.length === 0, JSON.stringify(out));
});

await check('muscle viewer: loads 373 muscles; switch, tree, isolate/unisolate, search work the same', async () => {
  const { ctx, page, errors } = await open('?test=1&view=muscles');
  let s = await stats(page);
  assert(s.meshes === 373 && s.visible === 373, 'muscles ' + s.meshes);
  assert((await page.textContent('#brandText')) === 'Muscle Viewer', 'brand');
  assert((await page.getAttribute('#viewSwitch [data-view="muscles"]', 'aria-current')) === 'true', 'switch marks muscles');
  await page.click('#tree .twist[aria-label="Expand Shoulder and arm"]');
  await page.click('#tree .grp:has-text("Upper arm")');
  s = await stats(page); assert(s.group && s.group.length === 16, 'group select ' + (s.group && s.group.length));
  await page.click('#tree .twist[aria-label="Expand Upper arm"]');
  await page.click('#tree [data-id="BicepsLongHead_R"]');
  assert((await title(page)) === 'Right biceps brachii, long head', 'title');
  assert((await page.textContent('#panelArt')).includes('scapula → radius'), 'attachments shown');
  await page.click('#isolateBtn'); s = await stats(page); assert(s.visible === 1, 'isolate');
  await page.click('#isolateBtn'); s = await stats(page); assert(s.visible === 373, 'unisolate');
  await page.fill('#search', 'soleus');
  assert((await page.textContent('#results')).includes('soleus'), 'search');
  await page.click('#viewSwitch [data-view="bones"]');
  await page.waitForURL(u => !u.search.includes('muscles'));
  assert(errors.length === 0, errors.join('; '));
  await ctx.close();
});

await check('credits page: renders, model downloads are served', async () => {
  const { ctx, page } = await open();
  await page.goto(BASE + 'credits.html');
  assert((await page.textContent('h1')) === 'Credits and licences', 'h1');
  const links = await page.$$eval('a[download]', a => a.map(x => x.getAttribute('href')));
  assert(links.length === 8, 'download links ' + links);
  for (const l of links) {
    const r = await fetch(BASE + l);
    assert(r.ok && (await r.arrayBuffer()).byteLength > 300e3, l);
  }
  await page.addScriptTag({ content: axeSource });
  const v = await page.evaluate(() => window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa'] }));
  assert(v.violations.length === 0, v.violations.map(x => x.id).join());
  await page.screenshot({ path: OUT + 'credits.png', fullPage: true });
  await ctx.close();
  return { links };
});

await check('phone (iPhone 13, 4x CPU throttle, 10 Mbit/s): lite model, tap to select, bottom sheet, drawer', async () => {
  const ctx = await browser.newContext({ ...devices['iPhone 13'] });
  const page = await ctx.newPage();
  const errors = []; page.on('pageerror', e => errors.push(String(e)));
  const cdp = await ctx.newCDPSession(page);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 10e6 / 8, uploadThroughput: 2e6 / 8 });
  const t0 = Date.now();
  await page.goto(BASE + '?test=1');
  await page.waitForFunction(() => window.__bvReady, null, { timeout: 120000 });
  const readyMs = Date.now() - t0;
  assert(await page.evaluate(() => window.__bv.lite), 'phone should load the lite model');
  const s = await stats(page);
  assert(s.tris < 480e3, 'lite tris ' + s.tris);
  await page.screenshot({ path: OUT + 'phone.png' });
  await page.evaluate(() => window.__bv.render());
  const pt = await page.evaluate(() => window.__bv.pickPoint('Femur_R'));
  await page.touchscreen.tap(pt[0], pt[1]);
  await page.waitForTimeout(300);
  assert((await title(page)) === 'Right femur', 'tap select: ' + (await title(page)));
  const box = await page.$eval('#panel', e => { const r = e.getBoundingClientRect(); return [r.left, r.bottom, innerWidth, innerHeight]; });
  assert(box[0] === 0 && Math.abs(box[1] - box[3]) < 2, 'panel is a bottom sheet ' + box);
  await page.evaluate(() => window.__bv.render());
  const visible = await page.evaluate(() => {
    const [x, y, z] = window.__bv.center('Femur_R'); const p = window.__bv.pickPoint('Femur_R');
    return p && p[1] < document.getElementById('panel').getBoundingClientRect().top;
  });
  assert(visible, 'selected bone is visible above the bottom sheet');
  await page.screenshot({ path: OUT + 'phone_selected.png' });
  await page.tap('#browseBtn');
  await page.waitForTimeout(300);
  assert(await page.$eval('#sidebar', e => e.getBoundingClientRect().left >= -1), 'drawer opens');
  await page.screenshot({ path: OUT + 'phone_drawer.png' });
  const noHScroll = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  assert(noHScroll, 'horizontal scroll');
  await ctx.close();
  assert(errors.length === 0, errors.join('\n'));
  return { readyMs, tris: s.tris };
});

await check('offline: after one visit the app and model load with the network off (service worker)', async () => {
  const ctx = await browser.newContext({ viewport: { width: 1000, height: 700 } });
  const page = await ctx.newPage();
  const url = `http://localhost:${PORT}/`;
  await page.goto(url);
  await page.waitForSelector('#loading[hidden]', { state: 'attached', timeout: 60000 });
  await page.evaluate(async () => { await navigator.serviceWorker.ready; });
  await page.reload();                                   // second load goes through the worker and fills the model cache
  await page.waitForSelector('#loading[hidden]', { state: 'attached', timeout: 60000 });
  await ctx.setOffline(true);
  await page.reload();
  await page.waitForSelector('#loading[hidden]', { state: 'attached', timeout: 60000 });
  const n = await page.$$eval('#tree li', l => l.length);
  await page.goto(url + 'credits.html');
  const h = await page.textContent('h1');
  await ctx.close();
  assert(n === 287 && h === 'Credits and licences', `offline tree ${n}, credits ${h}`);
});

await check('performance: orbit frame rate and ray-cast time (software GPU in this container)', async () => {
  const { ctx, page } = await open();
  const c = await page.$('canvas'); const b = await c.boundingBox();
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2); await page.mouse.down();
  for (let i = 0; i < 60; i++) { await page.mouse.move(b.x + b.width / 2 + 4 * i, b.y + b.height / 2 + i); }
  await page.mouse.up();
  const s = await stats(page);
  await page.mouse.move(b.x + b.width / 2 + 10, b.y + b.height / 2);
  await page.waitForTimeout(200);
  const s2 = await stats(page);
  const renderer = await page.evaluate(() => { const gl = document.createElement('canvas').getContext('webgl2'); const e = gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown'; });
  await ctx.close();
  return { fps: Math.round(s.fps), rayMs: +s2.lastRayMs.toFixed(1), renderer };
});

await browser.close();
server.kill();
writeFileSync(OUT + 'report.json', JSON.stringify({ when: new Date().toISOString(), failed, results }, null, 1));
console.log(`\n${results.length - failed}/${results.length} checks passed`);
process.exit(failed ? 1 : 0);
