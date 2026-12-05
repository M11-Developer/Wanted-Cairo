// QA screenshots for the Unity WebGL build (CI).
// Usage: node shot.js <url> <outdir> <prefix> <waitTitle> <waitLoading> <waitWorldMax>
// Robustness: Unity's loader overlay swallows early clicks, so we (1) wait until
// the canvas goes fullscreen (loader done), (2) click New Game (610,465 @1600x900)
// with retries until the frame actually changes, (3) poll until the world frame
// differs from the loading frame (SwiftShader city build can take >60s).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

(async () => {
  const url = process.argv[2];
  const out = process.argv[3];
  const prefix = process.argv[4] || 'qa';
  const waitTitle = parseInt(process.argv[5] || '25000', 10);
  const waitLoading = parseInt(process.argv[6] || '3000', 10);
  const waitWorldMax = parseInt(process.argv[7] || '75000', 10);

  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({
    args: ['--no-sandbox', '--disable-gpu', '--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  page.on('console', (m) => {
    if (m.type() === 'error') console.log(`[error] ${m.text().slice(0, 300)}`);
  });
  page.on('pageerror', (e) => console.log('[pageerror]', String(e).slice(0, 300)));

  console.log('goto', url);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 180000 });
  await page.waitForSelector('canvas', { timeout: 180000 });

  // 1) wait for Unity loader to finish (canvas resizes letterbox -> fullscreen)
  try {
    await page.waitForFunction(() => {
      const c = document.querySelector('canvas');
      if (!c) return false;
      const r = c.getBoundingClientRect();
      return r.width >= 1500 && r.height >= 850;
    }, { timeout: 120000 });
    console.log('canvas fullscreen');
  } catch (e) {
    console.log('WARN: canvas never went fullscreen, continuing anyway');
  }
  await page.waitForTimeout(waitTitle);

  const shot = async (name) => {
    const p = path.join(out, `${prefix}_${name}.png`);
    await page.screenshot({ path: p });
    const buf = fs.readFileSync(p);
    console.log('shot', p, buf.length, crypto.createHash('md5').update(buf).digest('hex'));
    return buf;
  };

  const titleBuf = await shot('01_title');

  // 2) click New Game with retries until the frame changes
  const box = await page.locator('canvas').boundingBox();
  const cx = box ? box.x + (610 / 1600) * box.width : 610;
  const cy = box ? box.y + (465 / 900) * box.height : 465;
  let clicked = false;
  for (let i = 0; i < 8; i++) {
    await page.mouse.move(cx, cy);
    await page.waitForTimeout(250);
    await page.mouse.click(cx, cy);
    console.log('click try', i, 'at', Math.round(cx), Math.round(cy));
    await page.waitForTimeout(1500);
    const now = await page.screenshot();
    if (!now.equals(titleBuf)) { console.log('frame changed after click', i); clicked = true; break; }
  }
  if (!clicked) console.log('WARN: frame never changed after clicks');

  await page.waitForTimeout(waitLoading);
  const loadingBuf = await shot('02_loading');

  // 3) poll until world differs from loading (auto-advance, SwiftShader build)
  let worldBuf = loadingBuf;
  const step = 10000;
  for (let waited = 0; waited < waitWorldMax; waited += step) {
    await page.waitForTimeout(step);
    worldBuf = await shot('03_world');
    if (!worldBuf.equals(loadingBuf)) { console.log('world ready after', waited + step, 'ms'); break; }
    console.log('still loading...', waited + step);
  }
  if (worldBuf.equals(loadingBuf)) console.log('WARN: still on loading frame at max wait');

  await browser.close();
  console.log('done');
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
