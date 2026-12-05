// CI QA screenshot harness (full playwright package — browser installed via
// `npx playwright install --with-deps chromium` on the runner).
// Usage: node shot.js <url> <outPrefix> <waitMs> [clickX,clickY,clickWaitMs,shotName ...]
const { chromium } = require("playwright");

(async () => {
  const [url, prefix, waitMsStr, ...clicks] = process.argv.slice(2);
  const waitMs = parseInt(waitMsStr || "5000", 10);
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  const logs = [];
  page.on("console", (m) => logs.push(`[${m.type()}] ${m.text()}`));
  page.on("pageerror", (e) => logs.push(`[PAGEERROR] ${e.message}`));
  page.on("requestfailed", (r) =>
    logs.push(`[REQFAIL] ${r.url()} ${r.failure()?.errorText}`)
  );

  await page
    .goto(url, { waitUntil: "domcontentloaded", timeout: 60000 })
    .catch((e) => logs.push(`[GOTO] ${e.message}`));
  await page.waitForTimeout(waitMs);
  await page.screenshot({ path: `${prefix}_01.png` });
  logs.push(`shot ${prefix}_01.png at ${waitMs}ms`);

  for (let i = 0; i + 3 < clicks.length + 1 && clicks.length >= 4; i += 4) {
    const [x, y, w, name] = [
      parseInt(clicks[i]),
      parseInt(clicks[i + 1]),
      parseInt(clicks[i + 2]),
      clicks[i + 3],
    ];
    await page.mouse.click(x, y);
    await page.waitForTimeout(w);
    await page.screenshot({ path: `${prefix}_${name}.png` });
    logs.push(`clicked ${x},${y} -> ${prefix}_${name}.png after ${w}ms`);
    if (clicks.length < 4) break;
  }

  console.log(logs.join("\n"));
  await browser.close();
})().catch((e) => {
  console.error("FATAL", e);
  process.exit(1);
});
