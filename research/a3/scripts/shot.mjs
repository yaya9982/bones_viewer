// usage: node shot.mjs <playwright module dir> <url> <out.png> [mobile]
// Loads the PoC headless, orbits for a few seconds, clicks the centre, screenshots, prints stats.
const [, , pwDir, url, out, mobile] = process.argv;
const { chromium } = await import(`file:///${pwDir}/node_modules/playwright/index.mjs`);
const exe = `${process.env.LOCALAPPDATA}/ms-playwright/chromium-1243/chrome-win64/chrome.exe`;
const browser = await chromium.launch({ executablePath: exe, args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const page = await browser.newPage(mobile ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true }
                                          : { viewport: { width: 1280, height: 800 } });
const errs = [];
page.on('pageerror', e => errs.push(String(e)));
page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
if (mobile) {  // rough mid-range phone: 4x slower CPU, ~10 Mbit/s, 60 ms RTT. GPU is still the desktop iGPU.
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 10e6 / 8, uploadThroughput: 2e6 / 8 });
}
const t0 = Date.now();
await page.goto(url);
await page.waitForFunction(() => window.__poc, null, { timeout: 120000 });
const wall = Date.now() - t0;
const gpu = await page.evaluate(() => {
  const gl = document.createElement('canvas').getContext('webgl2');
  const e = gl.getExtension('WEBGL_debug_renderer_info');
  return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown';
});
const vp = page.viewportSize();
const cx = vp.width / 2, cy = vp.height / 2;
await page.mouse.move(cx, cy); await page.mouse.down();          // orbit drag to measure fps under motion
for (let i = 0; i < 60; i++) { await page.mouse.move(cx + 3 * i, cy + i); await page.waitForTimeout(30); }
await page.mouse.up();
await page.waitForTimeout(1500);
const s1 = await page.evaluate(() => window.__poc());
await page.mouse.move(cx, cy); await page.mouse.down(); await page.mouse.up();   // click = pick
await page.waitForTimeout(500);
const s2 = await page.evaluate(() => ({ ...window.__poc(), popup: document.querySelector('#info h2').textContent }));
await page.screenshot({ path: out });
let s3 = null;
if (await page.$('button[data-region="Hand_R"]')) {                    // isolate a region, then pick in its centre
  await page.click('button[data-region="Hand_R"]'); await page.waitForTimeout(500);
  const [px, py] = await page.evaluate(() => window.__screenOf('Hand_Capitate_R'));
  await page.mouse.move(px, py); await page.mouse.down(); await page.mouse.up(); await page.waitForTimeout(500);
  s3 = await page.evaluate(() => ({ ...window.__poc(), popup: document.querySelector('#info h2').textContent }));
  await page.screenshot({ path: out.replace('.png', '_hand.png') });
}
console.log(JSON.stringify({ url, wall_ms_to_ready: wall, gpu, orbit: s1, afterClick: s2, isolatedHand: s3, errs }, null, 1));
await browser.close();
