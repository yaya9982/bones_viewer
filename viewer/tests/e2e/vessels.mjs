// Vessel viewer (?view=vessels) end-to-end checks: every control the bone viewer has, run on the vessel data.
// Needs a production build (npm run build). Run: node tests/e2e/vessels.mjs
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
import { readFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium, devices } = require('playwright');
const axeSource = readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const ROOT = fileURLToPath(new URL('../../', import.meta.url));
const OUT = ROOT + 'build/e2e_vessels/'; mkdirSync(OUT, { recursive: true });
const S = JSON.parse(readFileSync(ROOT + 'public/data/vessels/structures.json', 'utf8')).structures;
const IDS = Object.keys(S), N = IDS.length;
const PORT = 4176, BASE = `http://127.0.0.1:${PORT}/`;
const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort'], { cwd: ROOT, stdio: 'pipe', shell: process.platform === 'win32' });
for (let i = 0; i < 120; i++) { try { if ((await fetch(BASE)).ok) break; } catch {} await new Promise(r => setTimeout(r, 500)); }
const browser = await chromium.launch();

let pass = 0, fail = 0;
const assert = (c, m) => { if (!c) throw new Error(m); };
async function check(name, fn) {
  const t = Date.now();
  try { const r = await fn(); pass++; console.log('ok  ', name, `(${Date.now() - t} ms)`, r ? JSON.stringify(r) : ''); }
  catch (e) { fail++; console.log('FAIL', name, '-', e.message.slice(0, 600)); }
}
async function open(q = '', opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, ...opts });
  const page = await ctx.newPage(), errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(BASE + '?test=1&view=vessels' + q);
  await page.waitForFunction(() => window.__bvReady, null, { timeout: 120000 });
  return { ctx, page, errors };
}
const stats = p => p.evaluate(() => window.__bv.stats());
const title = p => p.textContent('#panelTitle');
const settle = p => p.waitForFunction(() => !window.__bv.stats().animating);
async function clickBone(page, id) {
  await page.evaluate(() => window.__bv.render());
  const pt = await page.evaluate(i => window.__bv.pickPoint(i), id);
  if (!pt) return false;
  await page.mouse.click(pt[0], pt[1]); return true;
}

const byLabel = l => IDS.find(i => S[i].label === l);
// a tree row button: the group row `group` under region row `region` (or the region row itself)
async function treeRow(page, region, group) {
  return page.evaluateHandle(([r, g]) => {
    const node = [...document.querySelectorAll('#tree .node')].find(n => n.querySelector(':scope > .row .label')?.textContent === r);
    if (!g) return node.querySelector(':scope > .row .grp');
    return [...node.querySelectorAll(':scope > .kids .node')].find(n => n.querySelector(':scope > .row .label')?.textContent === g).querySelector(':scope > .row .grp');
  }, [region, group]);
}

await check(`loads ${N} vessels, no errors, every record has a mesh`, async () => {
  const { ctx, page, errors } = await open();
  const s = await stats(page);
  assert(s.meshes === N && s.visible === N, 'meshes ' + s.meshes);
  assert((await page.$$eval('#tree li', l => l.length)) === N, 'tree items');
  await page.screenshot({ path: OUT + 'whole.png' });
  await ctx.close();
  assert(errors.length === 0, errors.join('; '));
  return { tris: s.tris };
});

await check('picking: a real click selects every vessel (isolated)', async () => {
  const { ctx, page } = await open(); const bad = [];
  for (const id of IDS) {
    await page.evaluate(i => window.__bv.isolate(i), id);
    if (!(await clickBone(page, id))) { bad.push(id + ' (no visible point)'); continue; }
    if ((await title(page)) !== S[id].label) bad.push(id + ': ' + (await title(page)));
  }
  await ctx.close();
  assert(bad.length === 0, bad.length + ' bad: ' + bad.slice(0, 20).join('; '));
  return { picked: N };
});

await check('presets: right members, all on screen', async () => {
  const { ctx, page } = await open(); const out = {}, off = {};
  const presets = await page.$$eval('#presets .chip', b => b.map(x => x.dataset.preset));
  for (const pid of presets) {
    await page.click(`#presets [data-preset="${pid}"]`); await settle(page);
    out[pid] = (await stats(page)).visible;
    const o = await page.evaluate(() => window.__bv.offscreen()); if (o.length) off[pid] = o.slice(0, 5);
    await page.screenshot({ path: OUT + `preset_${pid}.png` });
  }
  await ctx.close();
  assert(out.all === N && Object.values(out).every(v => v > 0), JSON.stringify(out));
  assert(!Object.keys(off).length, 'off screen ' + JSON.stringify(off));
  return out;
});

await check('highlight: tree item, group, region; click again clears; 3D click on a group member clears', async () => {
  const { ctx, page } = await open();
  const legArt = IDS.filter(i => S[i].region === 'lower_limb' && S[i].kind === 'artery'), leg = IDS.filter(i => S[i].region === 'lower_limb');
  await page.click('#tree .twist[aria-label="Expand Leg"]');
  await (await treeRow(page, 'Leg', 'Arteries')).click();
  let s = await stats(page); assert(s.group?.length === legArt.length, 'leg arteries group ' + s.group?.length);
  await (await treeRow(page, 'Leg', 'Arteries')).click();
  s = await stats(page); assert(s.group === null, 'group cleared by second click');
  await (await treeRow(page, 'Leg')).click();
  s = await stats(page); assert(s.group?.length === leg.length, 'region group ' + s.group?.length);
  await page.click('#presets [data-preset="lower_limb"]'); await settle(page);
  await (await treeRow(page, 'Leg', 'Arteries')).click(); await settle(page);
  const fem = byLabel('Right femoral artery');
  assert(await clickBone(page, fem), 'femoral artery clickable');
  s = await stats(page); assert(s.group === null && s.selected === null, 'clicking a member clears the group');
  const sap = byLabel('Left great saphenous vein');
  await page.evaluate(() => { for (const b of document.querySelectorAll('#tree .twist[aria-expanded="false"]')) b.click(); });
  await page.click(`#tree [data-id="${sap}"]`);
  assert((await stats(page)).selected === sap, 'tree select');
  await page.click(`#tree [data-id="${sap}"]`);
  assert((await stats(page)).selected === null, 'tree second click clears');
  await ctx.close();
});

await check('3D click: select, pivot on the vessel centre, click again clears', async () => {
  const { ctx, page } = await open();
  for (const id of [byLabel('Abdominal aorta'), byLabel('Right femoral artery'), byLabel('Left brachial artery')]) {
    await page.evaluate(() => window.__bv.frameInstant(window.__bv.ids(), 'front'));
    await page.evaluate(() => window.__bv.select(null));
    assert(await clickBone(page, id), 'clickable ' + S[id].label);
    assert((await stats(page)).selected === id, 'selected ' + S[id].label + ' got ' + (await stats(page)).selected);
    await settle(page);
    const s = await stats(page), c = await page.evaluate(i => window.__bv.center(i), id);
    assert(Math.hypot(...s.target.map((v, k) => v - c[k])) < 1e-4, 'pivot on ' + id);
    assert(await clickBone(page, id), 'still clickable');
    assert((await stats(page)).selected === null, 'second click clears ' + id);
  }
  await ctx.close();
});

await check('panel buttons and keys: isolate/unisolate, hide, fade/unfade, zoom to, show all', async () => {
  const { ctx, page } = await open(); const id = byLabel('Right femoral artery'), id2 = byLabel('Left femoral artery');
  await page.evaluate(i => window.__bv.select(i), id);
  assert((await page.textContent('#panel')).includes('Artery'), 'kind shown');
  await page.click('#isolateBtn'); let s = await stats(page);
  assert(s.visible === 1 && (await page.textContent('#isolateBtn')) === 'Unisolate', 'isolate');
  await page.click('#isolateBtn'); s = await stats(page);
  assert(s.visible === N && (await page.textContent('#isolateBtn')) === 'Isolate', 'unisolate');
  await page.keyboard.press('i'); assert((await stats(page)).visible === 1, 'i key');
  await page.keyboard.press('i'); assert((await stats(page)).visible === N, 'i key again');
  await page.click('#fadeBtn'); s = await stats(page); assert(s.faded.includes(id), 'fade');
  assert((await page.textContent('#fadeBtn')) === 'Unfade', 'Unfade label');
  await page.click('#fadeBtn'); assert(!(await stats(page)).faded.includes(id), 'unfade');
  await page.click('#focusBtn'); await settle(page);
  await page.click('#hideBtn'); s = await stats(page);
  assert(s.visible === N - 1 && s.hidden.includes(id) && !s.selected, 'hide');
  assert(await page.$eval(`#tree [data-id="${id}"]`, b => b.classList.contains('is-hidden')), 'tree marks hidden');
  await page.click('#showAllBtn'); assert((await stats(page)).visible === N, 'show all');
  await page.evaluate(i => window.__bv.select(i), id2); await page.keyboard.press('h');
  await page.keyboard.press('a'); assert((await stats(page)).visible === N, 'a key');
  await page.evaluate(i => window.__bv.select(i), id2); await page.keyboard.press('Escape');
  assert(await page.isHidden('#panel'), 'Escape closes panel');
  await ctx.close();
});

await check('faded vessel is click-through', async () => {
  const { ctx, page } = await open(); const hits = [];
  await page.click('#presets [data-preset="heart"]'); await settle(page);
  for (const id of IDS.filter(i => S[i].region === 'heart')) {
    const pt = await page.evaluate(i => window.__bv.pickPoint(i), id); if (!pt) continue;
    await page.evaluate(i => window.__bv.select(i), id);
    await page.keyboard.press('x'); await page.keyboard.press('Escape');
    await page.mouse.click(pt[0], pt[1]); const s = await stats(page);
    assert(s.selected !== id, 'faded vessel was picked: ' + S[id].label);
    await page.evaluate(i => { window.__bv.select(i); }, id); await page.keyboard.press('x'); await page.keyboard.press('Escape');
    if (s.selected) { hits.push(S[s.selected].label); if (hits.length >= 3) break; }
  }
  await ctx.close();
  assert(hits.length >= 1, 'no click passed through to another vessel');
  return { clickedThroughTo: hits };
});

await check('search: English names, keyboard Enter selects', async () => {
  const { ctx, page } = await open();
  await page.fill('#search', 'femoral');
  const items = await page.$$eval('#results li', l => l.map(x => x.textContent));
  assert(items.length >= 6 && items.every(t => /femoral/i.test(t)), 'results ' + items.slice(0, 8));
  await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
  assert(/femoral/i.test(await title(page)), 'enter selects: ' + (await title(page)));
  await page.fill('#search', 'zzzz'); assert((await page.textContent('#results')).includes('No matches'), 'no matches');
  await ctx.close();
});

await check('labels: shown on a small preset, none overlapping; none on the whole body', async () => {
  const { ctx, page } = await open();
  await page.click('#labelsBtn'); await page.evaluate(() => window.__bv.render());
  const whole = await page.$$eval('#labels span', s => s.length);
  await page.click('#presets [data-preset="foot_R"]'); await settle(page); await page.evaluate(() => window.__bv.render());
  const r = await page.$$eval('#labels span', s => s.map(e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }));
  const ov = r.filter((a, i) => r.some((b, j) => j > i && a[0] < b[2] - 2 && b[0] < a[2] - 2 && a[1] < b[3] - 2 && b[1] < a[3] - 2));
  await page.screenshot({ path: OUT + 'labels_foot.png' });
  await ctx.close();
  assert(whole === 0 && r.length > 0 && ov.length === 0, `whole ${whole}, foot ${r.length}, overlaps ${ov.length}`);
  return { footLabels: r.length };
});

await check('quiz: asks vessels; wrong, right, skip, reveal', async () => {
  const { ctx, page } = await open();
  await page.click('#presets [data-preset="lower_limb"]'); await settle(page);
  await page.click('#quizBtn');
  let q = (await stats(page)).quiz; assert(q?.target && ['artery', 'vein'].includes(S[q.target].kind), 'quiz target ' + q?.target);
  const vis = (await stats(page)).visible;
  let wrong = null;
  for (const id of IDS) if (id !== q.target && ['lower_limb', 'foot'].includes(S[id].region) && await page.evaluate(i => !!window.__bv.pickPoint(i), id)) { wrong = id; break; }
  await clickBone(page, wrong); assert(/Try again/.test(await page.textContent('#quizFeedback')), 'wrong');
  assert(await clickBone(page, q.target), 'target reachable'); assert(/Correct/.test(await page.textContent('#quizFeedback')), 'right');
  await page.waitForTimeout(1300);
  await page.click('#quizSkip'); assert(/Skipped/.test(await page.textContent('#quizFeedback')), 'skip');
  await page.click('#quizReveal'); const s = await stats(page); assert(s.quiz.revealed === s.quiz.target, 'reveal');
  await ctx.close();
  return { poolVisible: vis };
});

await check('deep link ?bone= opens that vessel; switch goes to the bone and muscle viewers and back', async () => {
  const id = byLabel('Right femoral artery');
  const { ctx, page } = await open('&bone=' + id);
  assert((await title(page)) === 'Right femoral artery', 'deep link: ' + (await title(page)));
  assert((await page.getAttribute('#viewSwitch [data-view="vessels"]', 'aria-current')) === 'true', 'switch marks vessels');
  await page.click('#viewSwitch [data-view="bones"]');
  await page.waitForURL(u => !u.search.includes('vessels'));
  await page.waitForFunction(() => document.querySelector('#loading')?.hidden);
  assert((await page.textContent('#brandText')) === 'Bones Viewer', 'bone viewer');
  await page.click('#viewSwitch [data-view="muscles"]');
  await page.waitForURL(u => u.search.includes('view=muscles'));
  await page.waitForFunction(() => document.querySelector('#loading')?.hidden);
  assert((await page.textContent('#brandText')) === 'Muscle Viewer', 'muscle viewer');
  await page.click('#viewSwitch [data-view="vessels"]');
  await page.waitForURL(u => u.search.includes('view=vessels'));
  await page.waitForFunction(() => document.querySelector('#loading')?.hidden);
  assert((await page.textContent('#brandText')) === 'Blood Vessel Viewer', 'back to vessels');
  await ctx.close();
});

await check('accessibility: axe finds no WCAG A/AA violations (light and dark)', async () => {
  const out = {};
  for (const scheme of ['light', 'dark']) {
    const { ctx, page } = await open('', { colorScheme: scheme });
    await page.evaluate(i => window.__bv.select(i), byLabel('Abdominal aorta'));
    await page.addScriptTag({ content: axeSource });
    const r = await page.evaluate(() => window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }));
    out[scheme] = r.violations.map(v => `${v.id}: ${v.nodes.slice(0, 2).map(n => n.target.join(' ')).join(', ')}`);
    await ctx.close();
  }
  assert(!out.light.length && !out.dark.length, JSON.stringify(out));
});

await check('phone: lite model, tap select, bottom sheet, vessel visible above it', async () => {
  const ctx = await browser.newContext({ ...devices['iPhone 13'] }); const page = await ctx.newPage(), id = byLabel('Right femoral artery');
  await page.goto(BASE + '?test=1&view=vessels'); await page.waitForFunction(() => window.__bvReady, null, { timeout: 120000 });
  const s = await stats(page); assert(await page.evaluate(() => window.__bv.lite) && s.tris < 700e3, 'lite ' + s.tris);
  await page.evaluate(() => window.__bv.render());
  const pt = await page.evaluate(i => window.__bv.pickPoint(i), id);
  await page.touchscreen.tap(pt[0], pt[1]); await page.waitForTimeout(300);
  assert((await title(page)) === 'Right femoral artery', 'tap: ' + (await title(page)));
  await settle(page); await page.evaluate(() => window.__bv.render());
  const ok = await page.evaluate(i => { const p = window.__bv.pickPoint(i); return p && p[1] < document.getElementById('panel').getBoundingClientRect().top; }, id);
  await page.screenshot({ path: OUT + 'phone_selected.png' });
  await ctx.close();
  assert(ok, 'vessel hidden behind the sheet');
  return { tris: s.tris };
});

await check('picking in context (every 5th vessel): each one visible from outside picks itself', async () => {
  const { ctx, page } = await open(); const seen = new Set(), wrong = [], SAMPLE = IDS.filter((_, i) => i % 5 === 0);
  for (const dir of ['front', 'back', 'left', 'right']) {
    await page.evaluate(d => window.__bv.frameInstant(window.__bv.ids(), d), dir);
    for (const id of SAMPLE) {
      if (seen.has(id)) continue;
      if (!(await clickBone(page, id))) continue;
      const t = await title(page);
      if (t === S[id].label) seen.add(id); else wrong.push(`${id} (${dir}): ${t}`);
      await page.keyboard.press('Escape');
    }
  }
  await ctx.close();
  assert(wrong.length === 0, wrong.slice(0, 10).join('; '));
  return { sampled: SAMPLE.length, reachableFromOutside: seen.size };
});

await browser.close();
server.kill();
if (process.platform === 'win32') try { spawn('cmd', ['/c', `for /f "tokens=5" %p in ('netstat -ano ^| findstr :${PORT} ^| findstr LISTENING') do taskkill /f /pid %p`], { stdio: 'ignore' }); } catch {}
console.log(`${pass}/${pass + fail} checks passed`);
process.exit(fail ? 1 : 0);
