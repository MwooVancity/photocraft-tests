// Photopea round trip via its embedding API: postMessage(ArrayBuffer) opens a file,
// postMessage(script) runs it, saveToOE('psd') posts the saved file back to the parent.
// Logs every network request made after Photopea finished loading (method, host, body size).
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from 'node:fs';
const pw = createRequire('~/Desktop/calcscrape/package.json')('playwright');
const FX = './fixtures/';
const OUT = './photopea/';
mkdirSync(OUT, { recursive: true });
const harness = `<!doctype html><body style="margin:0"><iframe id="pp" src="https://www.photopea.com#%7B%7D" style="width:1280px;height:800px;border:0"></iframe>
<script>window.msgs=[];window.addEventListener('message',e=>{window.msgs.push(e.data instanceof ArrayBuffer?{buf:Array.from(new Uint8Array(e.data))}:e.data)});</script></body>`;
const b = await pw.chromium.launch({ headless: false });
const ctx = await b.newContext({ viewport: { width: 1300, height: 820 } });
const p = await ctx.newPage();
p.on('websocket', (w) => { ws.push({ url: w.url(), phase }); w.on('framesent', (f) => ws.push({ sent: (f.payload || '').length, phase })); });
await p.route('http://harness.test/**', (r) => r.fulfill({ body: harness, contentType: 'text/html' }));
const reqs = []; let phase = 'load';
ctx.on('request', (q) => { try { const u = new URL(q.url()); reqs.push({ phase, m: q.method(), host: u.host, path: u.pathname, queryLen: u.search.length, type: q.resourceType(), body: (q.postDataBuffer() || Buffer.alloc(0)).length, hdrBytes: JSON.stringify(q.headers()).length }); } catch {} });
const ws = []; p0: ctx.on('page', () => {});
ctx.on('websocket', () => {});
await p.goto('http://harness.test/');
// wait for Photopea's first "done" message (ready)
await p.waitForFunction(() => window.msgs.includes('done'), null, { timeout: 120000 });
const files = readdirSync(FX).filter((f) => f.endsWith('.psd') && !['2layers.psd', 'layer_mask_data.psd'].includes(f)).sort();
const log = [];
for (const f of files) {
  phase = f;
  const bytes = Array.from(readFileSync(FX + f));
  const t = Date.now();
  const row = { file: f };
  try {
    await p.evaluate((arr) => { window.msgs = []; const u = new Uint8Array(arr); document.getElementById('pp').contentWindow.postMessage(u.buffer, '*', [u.buffer]); }, bytes);
    await p.waitForFunction(() => window.msgs.includes('done'), null, { timeout: 60000 });
    row.open_s = (Date.now() - t) / 1000;
    const t2 = Date.now();
    await p.evaluate(() => { window.msgs = []; document.getElementById('pp').contentWindow.postMessage("app.activeDocument.saveToOE('psd'); app.activeDocument.close(SaveOptions.DONOTSAVECHANGES);", '*'); });
    await p.waitForFunction(() => window.msgs.some((m) => m && m.buf), null, { timeout: 60000 });
    row.save_s = (Date.now() - t2) / 1000;
    const buf = await p.evaluate(() => window.msgs.find((m) => m && m.buf).buf);
    writeFileSync(OUT + f, Buffer.from(buf));
    row.saved_bytes = buf.length;
  } catch (e) { row.error = String(e).slice(0, 160); }
  log.push(row); console.log(JSON.stringify(row));
}
await p.screenshot({ path: OUT + 'photopea.png' });
const after = reqs.filter((r) => r.phase !== 'load');
writeFileSync(OUT + 'requests-full.json', JSON.stringify({ during: after, websockets: ws }, null, 1));
console.log('methods:', [...new Set(after.map((r) => r.m))].join(','), 'types:', [...new Set(after.map((r) => r.type))].join(','), 'max query chars:', Math.max(0, ...after.map((r) => r.queryLen)), 'paths:', [...new Set(after.map((r) => r.host + r.path))].slice(0, 12).join(' '), 'websockets:', ws.length);
writeFileSync(OUT + 'log.json', JSON.stringify({ log, requestsDuringTests: after.length, postsWithBody: after.filter((r) => r.body > 0), hostsDuringTests: [...new Set(after.map((r) => r.host))], hostsAtLoad: [...new Set(reqs.filter((r) => r.phase === 'load').map((r) => r.host))] }, null, 1));
console.log('requests during tests:', after.length, 'posts with body:', after.filter((r) => r.body > 0).length, 'hosts:', [...new Set(after.map((r) => r.host))].join(' '));
await b.close();
