// For each PSD: fresh page, open via Open..., screenshot, Ctrl+S save, keep the download.
// Logs EVERY request (any host, incl. same-origin) with method and body size, plus websockets and service workers.
import { createRequire } from 'node:module';
import { readFileSync, existsSync, statSync, writeFileSync } from 'node:fs';
const pw = createRequire('~/Desktop/calcscrape/package.json')('playwright');
const S = './';
const root = '~/Desktop/apicheck/site-photocraft/dist/editor/';
const files = process.argv.slice(2);
const types = { html: 'text/html', js: 'text/javascript', wasm: 'application/wasm', txt: 'text/plain' };
const browser = await pw.chromium.launch({ headless: false });
const report = [];
for (const file of files) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, acceptDownloads: true });
  const page = await ctx.newPage();
  const reqs = [], ws = [];
  page.on('websocket', (w) => ws.push(w.url()));
  await ctx.route('**/*', (route) => {
    const q = route.request(); const u = new URL(q.url());
    reqs.push({ m: q.method(), host: u.host, path: u.pathname, body: (q.postDataBuffer() || Buffer.alloc(0)).length });
    if (u.host !== 'pc.test') return route.abort();
    const f = root + (u.pathname === '/' ? 'index.html' : decodeURIComponent(u.pathname.slice(1)));
    if (!existsSync(f) || statSync(f).isDirectory()) return route.fulfill({ status: 404, body: '' });
    route.fulfill({ body: readFileSync(f), contentType: types[f.split('.').pop()] ?? 'application/octet-stream' });
  });
  await page.goto('http://pc.test/');
  await page.waitForFunction(() => !document.getElementById('photocraft_loading'), null, { timeout: 90000 });
  await page.waitForTimeout(4000);
  const loadCount = reqs.length;
  const chooser = page.waitForEvent('filechooser', { timeout: 15000 }).catch(() => null);
  await page.mouse.click(100, 155);
  const fc = await chooser; if (fc) await fc.setFiles(S + 'feat/' + file);
  await page.waitForTimeout(10000);
  await page.screenshot({ path: S + 'feat/shot-' + file + '.png' });
  const dl = page.waitForEvent('download', { timeout: 20000 }).catch(() => null);
  await page.mouse.click(640, 400); await page.keyboard.press('Control+s');
  const d = await dl; let saved = null;
  if (d) { saved = S + 'feat/saved-' + file; await d.saveAs(saved); }
  const sw = await page.evaluate(async () => (navigator.serviceWorker ? (await navigator.serviceWorker.getRegistrations()).length : -1));
  const after = reqs.slice(loadCount);
  report.push({ file, opened: !!fc, saved: !!saved, requestsAfterLoad: after, bodiesSent: reqs.filter((r) => r.body > 0).length, otherHosts: [...new Set(reqs.filter((r) => r.host !== 'pc.test').map((r) => r.host))], websockets: ws, serviceWorkers: sw });
  console.log(JSON.stringify(report.at(-1)));
  await ctx.close();
}
writeFileSync(S + 'feat/report.json', JSON.stringify(report, null, 1));
await browser.close();
