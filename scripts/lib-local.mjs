// Serves an unpacked PhotoCraft web build from disk at a fake local host; every other host is refused and logged.
// Set PW_FROM to a package.json next to a node_modules that has playwright.
import { createRequire } from 'node:module';
import { readFileSync, existsSync, statSync } from 'node:fs';
import { resolve } from 'node:path';
import assert from 'node:assert/strict';
export const pw = createRequire(resolve(process.env.PW_FROM || 'package.json'))('playwright');
const types = { html: 'text/html', js: 'text/javascript', wasm: 'application/wasm', txt: 'text/plain' };

export async function start(build, engine = 'chromium', { fix = true, headless = !!process.env.HEADLESS, query = process.env.QUERY || '' } = {}) {
  const root = resolve(build);
  assert.ok(existsSync(root + '/index.html'), 'not a web build: ' + build);
  const browser = await pw[engine].launch({ headless, args: engine === 'chromium' && headless ? ['--enable-unsafe-swiftshader'] : [],
    // Firefox draws in a hidden window only with software WebGL forced on (run it with HEADLESS=1)
    ...(engine === 'firefox' ? { firefoxUserPrefs: { 'webgl.force-enabled': true, 'gfx.webrender.software': true } } : {}) });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, acceptDownloads: true });
  const log = { outside: [], missing: [], errors: [], requests: 0 };
  await ctx.route('**/*', (route) => {
    const u = new URL(route.request().url());
    if (u.host !== 'pc.test') { log.outside.push(u.host); return route.abort(); }
    log.requests++;
    let p = decodeURIComponent(u.pathname.slice(1)) || 'index.html';
    if (fix && p.startsWith('app/snippets/')) p = p.slice(4); // packaging fix: the zip ships snippets/ only at the root
    const f = root + '/' + p;
    if (!existsSync(f) || statSync(f).isDirectory()) { log.missing.push(u.pathname); return route.fulfill({ status: 404, body: '' }); }
    route.fulfill({ body: readFileSync(f), contentType: types[p.split('.').pop()] ?? 'application/octet-stream' });
  });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => log.errors.push(e.message.slice(0, 160)));
  const t0 = Date.now();
  await page.goto('http://pc.test/' + query);
  const started = await page.waitForFunction(() => !document.getElementById('photocraft_loading'), null, { timeout: 90000 }).then(() => true, () => false);
  const startSeconds = (Date.now() - t0) / 1000;
  await page.waitForTimeout(3000);
  return { browser, page, log, started, startSeconds };
}

// egui ignores a press and release delivered in the same frame, so hold the button briefly
// x, y are where the control appears in a screenshot. On a Windows PC at 125% display scaling the automated browser
// draws the canvas at 1.25x while reporting pixel ratio 1, so pointer positions have to be scaled by the same factor.
export async function click(page, x, y) {
  const k = await page.evaluate(() => { const c = document.querySelector('canvas'); return c.width / c.clientWidth / devicePixelRatio; });
  x *= k; y *= k;
  await page.mouse.move(x, y, { steps: 3 });
  await page.waitForTimeout(300);
  await page.mouse.down();
  await page.waitForTimeout(150);
  await page.mouse.up();
}
