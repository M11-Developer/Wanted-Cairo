// QA screenshots for the Unity WebGL build (CI) — v5.
// Usage: node shot.js <url> <outdir> <prefix> <sleepTitle> <sleepAfterClick> <worldPollMax>
// v5: NO waitForFunction/evaluate (they hang on a frozen Unity renderer);
// only driver-side sleeps + screenshots (proven to work), plus a Node watchdog
// that force-exits so the job fails fast with logs instead of burning the timeout.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

setTimeout(() => { console.log('WATCHDOG: force exit after 9 minutes'); process.exit(2); }, 9 * 60 * 1000);

(async () => {
  const url = process.argv[2];
  const out = process.argv[3];
  const prefix = process.argv[4] || 'qa';
  const sleepTitle = parseInt(process.argv[5] || '20000', 10);
  const sleepAfterClick = parseInt(process.argv[6] || '4000', 10);
  const worldPollMax = parseInt(process.argv[7] || '60000', 10);

  fs.mkdirSync(out, { recursive: true });
  console.log('launch browser');
  const browser = await chromium.launch({
    args: ['--no-sandbox', '--disable-gpu', '--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  page.on('console', (m) => {
    if (m.type() === 'error') console.log(`[error] ${m.text().slice(0, 300)}`);
  });
  page.on('pageerror', (e) => console.log('[pageerror]', String(e).slice(0, 300)));

  console.log('goto', url);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  console.log('goto done; waiting for canvas');
  await page.waitForSelector('canvas', { timeout: 60000 });
  console.log('canvas present; sleeping', sleepTitle);
  await page.waitForTimeout(sleepTitle);

  const shot = async (name) => {
    const p = path.join(out, `${prefix}_${name}.png`);
    await page.screenshot({ path: p, timeout: 30000 });
    const buf = fs.readFileSync(p);
    console.log('shot', p, buf.length, crypto.createHash('md5').update(buf).digest('hex'));
    return buf;
  };

  const titleBuf = await shot('01_title');

  // click New Game with a fresh canvas box each try; stop when the frame changes
  let clicked = false;
  for (let i = 0; i < 5; i++) {
    const box = await page.locator('canvas').boundingBox({ timeout: 10000 });
    const cx = box ? box.x + (610 / 1600) * box.width : 610;
    const cy = box ? box.y + (465 / 900) * box.height : 465;
    await page.mouse.move(cx, cy);
    await page.waitForTimeout(250);
    await page.mouse.click(cx, cy);
    console.log('click try', i, 'at', Math.round(cx), Math.round(cy), 'box', JSON.stringify(box));
    await page.waitForTimeout(1500);
    const now = await page.screenshot({ timeout: 30000 });
    if (!now.equals(titleBuf)) { console.log('frame changed after click', i); clicked = true; break; }
  }
  if (!clicked) console.log('WARN: frame never changed after clicks');

  await page.waitForTimeout(sleepAfterClick);
  const loadingBuf = await shot('02_loading');

  let worldBuf = loadingBuf;
  const step = 10000;
  for (let waited = 0; waited < worldPollMax; waited += step) {
    await page.waitForTimeout(step);
    worldBuf = await shot('03_world');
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
