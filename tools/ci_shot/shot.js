// QA screenshots for the Unity WebGL build (CI) — v6.
// Usage: node shot.js <url> <outdir> <prefix> <initialSleep> <afterClickSleep> <worldPollMax>
// v6: wait until the title frame is STABLE (two consecutive identical screenshots =
// Unity loader finished, canvas fullscreen), THEN click New Game so the break-on-change
// can only mean the loading screen. Also echoes Unity [BOOT] logs for crash triage.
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
  const afterClickSleep = parseInt(process.argv[6] || '4000', 10);
  const worldPollMax = parseInt(process.argv[7] || '60000', 10);

  fs.mkdirSync(out, { recursive: true });
  console.log('launch browser');
  const browser = await chromium.launch({
    args: ['--no-sandbox', '--disable-gpu', '--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  page.on('console', (m) => {
    const t = m.text();
    if (m.type() === 'error') console.log(`[error] ${t.slice(0, 300)}`);
    else if (m.type() === 'warning') console.log(`[warn] ${t.slice(0, 300)}`);
    else if (t.indexOf('[BOOT]') >= 0) console.log(`[boot] ${t.slice(0, 300)}`);
  });
  page.on('pageerror', (e) => console.log('[pageerror]', String(e).slice(0, 300)));

  console.log('goto', url);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  console.log('goto done; waiting for canvas');
  await page.waitForSelector('canvas', { timeout: 60000 });
  console.log('canvas present; initial sleep', initialSleep);
  await page.waitForTimeout(initialSleep);

  // poll canvas box via CDP (works even if in-page JS is busy) until loader done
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

  // wait for a stable title frame (loader done): two consecutive identical shots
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

  // click New Game with a fresh canvas box; frame change now means loading appeared
  let clicked = false;
  for (let i = 0; i < 5; i++) {
    const box = await page.locator('canvas').boundingBox({ timeout: 10000 });
    const cx = box ? box.x + (610 / 1600) * box.width : 610;
    const cy = box ? box.y + (465 / 900) * box.height : 465;
    await page.mouse.move(cx, cy);
    await page.waitForTimeout(250);
    await page.mouse.click(cx, cy);
    console.log('click try', i, 'at', Math.round(cx), Math.round(cy), 'box', JSON.stringify(box));
    await page.waitForTimeout(1800);
    const now = await page.screenshot({ timeout: 30000 });
    if (!now.equals(titleBuf)) { console.log('frame changed after click', i); clicked = true; break; }
  }
  if (!clicked) console.log('WARN: frame never changed after clicks');

  await page.waitForTimeout(afterClickSleep);
  const loadingBuf = await shotBuf('02_loading');

  let worldBuf = loadingBuf;
  const step = 10000;
  for (let waited = 0; waited < worldPollMax; waited += step) {
    await page.waitForTimeout(step);
    worldBuf = await shotBuf('03_world');
    if (!worldBuf.equals(loadingBuf)) { console.log('world ready after', waited + step, 'ms'); break; }
    console.log('still loading...', waited + step);
  }
  if (worldBuf.equals(loadingBuf)) console.log('WARN: still on loading frame at max wait');

  await browser.close();
  console.log('done');
  process.exit(0);
})().catch((e) => {
  console.error('FATAL', e);
  process.exit(1);
});
