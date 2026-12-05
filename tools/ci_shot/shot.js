// QA screenshots for the Unity WebGL build (CI).
// Usage: node shot.js <url> <outdir> <prefix> <waitTitle> <waitLoading> <waitWorld>
// The title's "لعب جديد" button sits at canvas (610,465) for a 1600x900 canvas.
// Under SwiftShader the procedural city takes a while to build, so the world
// shot waits long after New Game; loading auto-advances (no second click).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const url = process.argv[2];
  const out = process.argv[3];
  const prefix = process.argv[4] || 'qa';
  const waitTitle = parseInt(process.argv[5] || '25000', 10);
  const waitLoading = parseInt(process.argv[6] || '3000', 10);
  const waitWorld = parseInt(process.argv[7] || '75000', 10);

  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({
    args: ['--no-sandbox', '--disable-gpu', '--enable-unsafe-swiftshader', '--use-angle=swiftshader'],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') console.log(`[${m.type()}] ${m.text().slice(0, 300)}`);
  });
  page.on('pageerror', (e) => console.log('[pageerror]', String(e).slice(0, 300)));

  console.log('goto', url);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 180000 });
  await page.waitForSelector('canvas', { timeout: 180000 });
  console.log('canvas found, waiting for title', waitTitle);
  await page.waitForTimeout(waitTitle);

  const shot = async (name) => {
    const p = path.join(out, `${prefix}_${name}.png`);
    await page.screenshot({ path: p });
    const st = fs.statSync(p);
    console.log('shot', p, st.size);
  };

  await shot('01_title');

  // hover then click New Game (canvas may resize from letterbox to fullscreen)
  const box = await page.locator('canvas').boundingBox();
  const cx = box ? box.x + (610 / 1600) * box.width : 610;
  const cy = box ? box.y + (465 / 900) * box.height : 465;
  await page.mouse.move(cx, cy);
  await page.waitForTimeout(300);
  await page.mouse.click(cx, cy);
  console.log('clicked New Game at', Math.round(cx), Math.round(cy), 'canvas box', JSON.stringify(box));
  await page.waitForTimeout(waitLoading);
  await shot('02_loading');

  console.log('waiting for world build', waitWorld);
  await page.waitForTimeout(waitWorld);
  await shot('03_world');

  await browser.close();
  console.log('done');
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
