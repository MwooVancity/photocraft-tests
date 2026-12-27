// The YouTube-thumbnail task, scripted: new 1280 x 720 document, gradient, headline, Export As JPG.
// usage: node web-thumbnail.mjs <web build dir> <out dir>
import { mkdirSync } from 'node:fs';
import { start, click } from './lib-local.mjs';

const [build, out] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const t0 = Date.now();
const x = await start(build, 'chromium');
const p = x.page;
const shot = (n) => p.screenshot({ path: `${out}/${n}.png` });
const wait = (ms = 1500) => p.waitForTimeout(ms);
const retype = async (cx, cy, value) => { await click(p, cx, cy); await click(p, cx, cy); await p.keyboard.press('Control+a'); await p.keyboard.type(value, { delay: 40 }); await p.keyboard.press('Tab'); await wait(600); };

await p.keyboard.press('Control+n'); await wait();
await retype(778, 293, '1280');
await retype(778, 332, '720');
await shot('s1');
await click(p, 937, 606); await wait(2500); // Create
await p.keyboard.press('g'); await wait(800);
const k = await p.evaluate(() => { const c = document.querySelector('canvas'); return c.width / c.clientWidth / devicePixelRatio; });
await p.mouse.move(250 * k, 200 * k); await wait(300); await p.mouse.down(); await wait(200);
await p.mouse.move(700 * k, 600 * k, { steps: 20 }); await wait(300); await p.mouse.up(); await wait(2000);
await shot('s2');
await p.keyboard.press('t'); await wait(800);
await retype(375, 40, '150'); // type size
await shot('s3-tool');
await click(p, 330, 420); await wait(800);
await p.keyboard.type('I TESTED IT', { delay: 60 });
await p.keyboard.press('Control+Enter'); await wait(2000);
await shot('s3');
await p.keyboard.press('Alt+Shift+Control+w'); await wait(2500);
await click(p, 503, 238); await wait(800); // Format list
await shot('s4-list');
for (let i = 0; i < 1; i++) { const [fx, fy] = (process.env.JPG || '460,282').split(',').map(Number); await click(p, fx, fy); }
await wait(1500);
await shot('s4');
const download = p.waitForEvent('download', { timeout: 30000 }).catch(() => null);
await click(p, 869, 624);
const d = await download;
if (d) await d.saveAs(`${out}/${d.suggestedFilename()}`);
console.log('saved', d ? d.suggestedFilename() : null);
console.log(JSON.stringify({ seconds: Math.round((Date.now() - t0) / 1000), errors: x.log.errors, outside: x.log.outside }));
await x.browser.close();
