// QA screenshots for the Unity WebGL build (CI) — v8 (touch chain).
// Usage: node shot.js <url> <outdir> <prefix> <initialSleep> <afterClickSleep> <worldPollMax>
// v8: runs with hasTouch and uses touchscreen.tap like a phone; drives the whole
// chain title -> loading -> world(HUD) -> map -> phone, keyed on [BOOT] console
// markers so a dead button or frozen loading screen is obvious in the log.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

setTimeout(() => { console.log('WATCHDOG: force exit after 9 minutes'); process.exit(2); }, 9 * 60 * 1000);

(async () => {
  const url = process.argv[2];
  const out = process.argv[3];
  const prefix = process.argv[4] || 'qa';
  const initialSleep = parseInt(process.argv[5] || '8000', 10);
  const worldPollMax = parseInt(process.argv[7] || '60000', 10);

  fs.mkdirSync(out, { recursive: true });
  console.log('launch browser (touch enabled)');
  const browser = await chromium.launch({
    args: ['--no-sandbox', '--disable-gpu', '--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
  });
  const page = await browser.newPage({
    viewport: { width: 1600, height: 900 },
    hasTouch: true,
    isMobile: false,
  });

  let bootLog = '';
  const markerWaiters = [];
  page.on('console', (m) => {
    const t = m.text();
    if (m.type() === 'error') console.log(`[error] ${t.slice(0, 300)}`);
    else if (m.type() === 'warning') console.log(`[warn] ${t.slice(0, 300)}`);
    else if (t.indexOf('[BOOT]') >= 0) {
      console.log(`[boot] ${t.slice(0, 300)}`);
      bootLog += t + '\n';
      for (let i = markerWaiters.length - 1; i >= 0; i--) {
        if (t.indexOf(markerWaiters[i].name) >= 0) { markerWaiters[i].resolve(); markerWaiters.splice(i, 1); }
      }
    }
  });
  page.on('pageerror', (e) => console.log('[pageerror]', String(e).slice(0, 300)));

  const waitMarker = (name, timeoutMs) => new Promise((resolve) => {
    if (bootLog.indexOf(name) >= 0) { resolve(true); return; }
    const w = { name, resolve: () => resolve(true) };
    markerWaiters.push(w);
    setTimeout(() => {
      const i = markerWaiters.indexOf(w);
      if (i >= 0) { markerWaiters.splice(i, 1); resolve(false); }
    }, timeoutMs);
  });

  console.log('goto', url);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  console.log('goto done; waiting for canvas');
  await page.waitForSelector('canvas', { timeout: 60000 });
  console.log('canvas present; initial sleep', initialSleep);
  await page.waitForTimeout(initialSleep);

  // poll canvas box until the Unity loader hands over (fullscreen canvas)
  let fsOk = false;
  for (let i = 0; i < 30 && !fsOk; i++) {
    try {
      const b = await page.locator('canvas').boundingBox({ timeout: 5000 });
      console.log('box poll', i, JSON.stringify(b));
      if (b && b.width >= 1500 && b.height >= 850) fsOk = true;
    } catch (e) { console.log('box poll error', i, String(e).slice(0, 120)); }
    if (!fsOk) await page.waitForTimeout(3000);
  }
  if (!fsOk) console.log('WARN: canvas never went fullscreen');
  else console.log('canvas fullscreen confirmed');

  const md5 = (b) => crypto.createHash('md5').update(b).digest('hex');
  const shotBuf = async (name) => {
    const p = path.join(out, `${prefix}_${name}.png`);
    await page.screenshot({ path: p, timeout: 30000 });
    const buf = fs.readFileSync(p);
    console.log('shot', p, buf.length, md5(buf));
    return buf;
  };

  // stable title frame = loader finished
  let prev = await shotBuf('01_title');
  let stable = false;
  for (let i = 0; i < 8 && !stable; i++) {
    await page.waitForTimeout(4000);
    const now = await shotBuf('01_title');
    if (now.equals(prev)) { stable = true; console.log('title stable at extra', (i + 1) * 4, 's'); }
    prev = now;
  }
  if (!stable) console.log('WARN: title never stabilized');
  const titleBuf = prev;

  // tap New Game (canvas coords 610,465 at 1600x900) until the frame changes
  let clicked = false;
  for (let i = 0; i < 5 && !clicked; i++) {
    const box = await page.locator('canvas').boundingBox({ timeout: 10000 });
    const cx = box ? box.x + (610 / 1600) * box.width : 610;
    const cy = box ? box.y + (465 / 900) * box.height : 465;
    console.log('tap try', i, 'at', Math.round(cx), Math.round(cy), 'box', JSON.stringify(box));
    await page.touchscreen.tap(cx, cy);
    const gotLoading = await waitMarker('[BOOT] loading', 6000);
    if (gotLoading) { console.log('loading marker after tap', i); clicked = true; break; }
    const now = await page.screenshot({ timeout: 30000 });
    if (!now.equals(titleBuf)) { console.log('frame changed after tap', i); clicked = true; break; }
  }
  if (!clicked) console.log('WARN: New Game tap did nothing (dead button?)');
  await page.waitForTimeout(1500);
  await shotBuf('02_loading');

  // wait for the HUD (world playable) — loading freeze shows up here
  const gotHud = await waitMarker('[BOOT] hud', worldPollMax);
  if (!gotHud) console.log('WARN: hud marker never arrived (loading frozen?)');
  await page.waitForTimeout(2500);
  await shotBuf('03_world');

  // map: button center (1510,615); back (800,825)
  await page.touchscreen.tap(1510, 615);
  await page.waitForTimeout(1200);
  await shotBuf('04_map');
  await page.touchscreen.tap(800, 825);
  await page.waitForTimeout(900);

  // phone: button center (1280,690)
  await page.touchscreen.tap(1280, 690);
  await page.waitForTimeout(1400);
  await shotBuf('05_phone');

  console.log('BOOT log:\n' + bootLog);
  await browser.close();
  console.log('done');
  process.exit(0);
})().catch((e) => {
  console.error('FATAL', e);
  process.exit(1);
});
