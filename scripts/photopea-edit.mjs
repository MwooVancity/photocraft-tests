// Matched edits in Photopea on text.psd: change the text layer's words, blur the Background, save PSD.
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync } from 'node:fs';
const pw = createRequire('~/Desktop/calcscrape/package.json')('playwright');
const S = './';
const harness = `<!doctype html><body style="margin:0"><iframe id="pp" src="https://www.photopea.com#%7B%7D" style="width:1280px;height:800px;border:0"></iframe>
<script>window.msgs=[];window.addEventListener('message',e=>{window.msgs.push(e.data instanceof ArrayBuffer?{buf:Array.from(new Uint8Array(e.data))}:e.data)});</script></body>`;
const b = await pw.chromium.launch({ headless: false });
const p = await (await b.newContext({ viewport: { width: 1300, height: 820 } })).newPage();
await p.route('http://harness.test/**', (r) => r.fulfill({ body: harness, contentType: 'text/html' }));
await p.goto('http://harness.test/');
await p.waitForFunction(() => window.msgs.includes('done'), null, { timeout: 120000 });
const send = async (x) => { await p.evaluate((x) => { window.msgs = []; const f = document.getElementById('pp').contentWindow; if (Array.isArray(x)) { const u = new Uint8Array(x); f.postMessage(u.buffer, '*', [u.buffer]); } else f.postMessage(x, '*'); }, x); await p.waitForFunction(() => window.msgs.includes('done') || window.msgs.some((m) => m && m.buf), null, { timeout: 60000 }); return p.evaluate(() => window.msgs); };
await send(Array.from(readFileSync('./fixtures/text.psd')));
const r1 = await send(`var d=app.activeDocument; var t=d.artLayers[0]; t.textItem.contents='Edited in Photopea'; app.echoToOE('text:'+t.kind+':'+t.textItem.contents);`);
const r2 = await send(`var d=app.activeDocument; var bg=d.artLayers[d.artLayers.length-1]; d.activeLayer=bg; bg.applyGaussianBlur(4); app.echoToOE('blur ok');`);
const r3 = await send(`app.activeDocument.saveToOE('psd');`);
const buf = r3.find((m) => m && m.buf);
if (buf) writeFileSync(S + 'photopea/edited-text.psd', Buffer.from(buf.buf));
console.log(JSON.stringify({ r1: r1.filter((m) => typeof m === 'string'), r2: r2.filter((m) => typeof m === 'string'), saved: !!buf }));
await b.close();
