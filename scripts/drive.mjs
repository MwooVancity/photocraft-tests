// Drives the local editor with a list of steps; screenshots named steps; saves downloads.
// usage: node drive.mjs <file-in-feat-or-pc-files> '<json steps>'
// steps: ["click",x,y] ["dbl",x,y] ["drag",x1,y1,x2,y2] ["key","Control+s"] ["type","text"] ["wait",ms] ["shot","name"] ["save","outname"]
import { createRequire } from 'node:module';
import { readFileSync, existsSync, statSync } from 'node:fs';
const pw = createRequire('~/Desktop/calcscrape/package.json')('playwright');
const S = './';
const root = '~/Desktop/apicheck/site-photocraft/dist/editor/';
const types = { html: 'text/html', js: 'text/javascript', wasm: 'application/wasm' };
const [file, stepsJson] = process.argv.slice(2);
const steps = JSON.parse(stepsJson);
const b = await pw.chromium.launch(process.env.HEADLESS ? { args: ['--enable-unsafe-swiftshader'] } : { headless: false });
const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, acceptDownloads: true });
const p = await ctx.newPage();
await ctx.route('**/*', (route) => { const u = new URL(route.request().url()); if (u.host !== 'pc.test') return route.abort();
  const f = root + (u.pathname === '/' ? 'index.html' : decodeURIComponent(u.pathname.slice(1)));
  if (!existsSync(f) || statSync(f).isDirectory()) return route.fulfill({ status: 404, body: '' });
  route.fulfill({ body: readFileSync(f), contentType: types[f.split('.').pop()] ?? 'application/octet-stream' }); });
await p.goto('http://pc.test/');
await p.waitForFunction(() => !document.getElementById('photocraft_loading'), null, { timeout: 90000 });
await p.waitForTimeout(3000);
if (file && file !== '-') {
  const ch = p.waitForEvent('filechooser', { timeout: 15000 });
  await p.mouse.click(100, 155);
  await (await ch).setFiles(existsSync(S + 'feat/' + file) ? S + 'feat/' + file : S + 'pc-files/' + file);
  await p.waitForTimeout(6000);
}
for (const [op, ...a] of steps) {
  if (op === 'click') await p.mouse.click(a[0], a[1]);
  else if (op === 'dbl') await p.mouse.dblclick(a[0], a[1]);
  else if (op === 'drag') { await p.mouse.move(a[0], a[1]); await p.mouse.down(); for (let i = 1; i <= 20; i++) await p.mouse.move(a[0] + (a[2] - a[0]) * i / 20, a[1] + (a[3] - a[1]) * i / 20); await p.mouse.up(); }
  else if (op === 'key') await p.keyboard.press(a[0]);
  else if (op === 'type') await p.keyboard.type(a[0], { delay: 40 });
  else if (op === 'wait') await p.waitForTimeout(a[0]);
  else if (op === 'shot') await p.screenshot({ path: S + 'drv-' + a[0] + '.png' });
  else if (op === 'save') { const dl = p.waitForEvent('download', { timeout: 20000 }).catch(() => null); await p.keyboard.press('Control+s'); const d = await dl; if (d) { await d.saveAs(S + 'feat/' + a[0]); console.log('saved', a[0]); } else console.log('no download'); }
  await p.waitForTimeout(400);
}
await b.close();
