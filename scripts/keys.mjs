// Presses Adobe's documented Photoshop (Windows) shortcuts in the PhotoCraft web editor and records whether the screen reacted.
import { createRequire } from 'node:module';
import { writeFileSync, readFileSync, existsSync, statSync, mkdirSync } from 'node:fs';
const req = createRequire('../package.json');
const pw = req('playwright');
const S = './';
const root = '../site-photocraft/dist/editor/';
mkdirSync(S + 'keys', { recursive: true });
// [label, key, kind] from Adobe's "Keyboard shortcuts | Photoshop" PDF (helpx), Windows column
const KEYS = [
  ['Move tool', 'v', 'tool'], ['Rectangular Marquee', 'm', 'tool'], ['Lasso', 'l', 'tool'], ['Magic Wand / Quick / Object Selection', 'w', 'tool'], ['Crop', 'c', 'tool'],
  ['Eyedropper', 'i', 'tool'], ['Frame tool', 'k', 'tool'], ['Spot Healing / Healing / Patch', 'j', 'tool'], ['Brush', 'b', 'tool'], ['Clone Stamp', 's', 'tool'],
  ['History Brush', 'y', 'tool'], ['Eraser', 'e', 'tool'], ['Gradient / Paint Bucket', 'g', 'tool'], ['Dodge / Burn / Sponge', 'o', 'tool'], ['Pen', 'p', 'tool'],
  ['Horizontal Type', 't', 'tool'], ['Path Selection', 'a', 'tool'], ['Rectangle / shapes', 'u', 'tool'], ['Hand', 'h', 'tool'], ['Rotate View', 'r', 'tool'], ['Zoom', 'z', 'tool'],
  ['Quick Mask toggle', 'q', 'state'], ['Default colours', 'd', 'state'], ['Swap colours', 'x', 'state'],
  ['Free Transform', 'Control+t', 'cmd'], ['New layer via copy', 'Control+j', 'cmd'], ['New layer via cut', 'Shift+Control+j', 'cmd'], ['Undo', 'Control+z', 'cmd'],
  ['Fill', 'Shift+F5', 'dialog'], ['Feather selection', 'Shift+F6', 'dialog'], ['Inverse selection', 'Shift+F7', 'cmd'],
  ['Show/Hide Brush panel', 'F5', 'panel'], ['Show/Hide Color panel', 'F6', 'panel'], ['Show/Hide Layers panel', 'F7', 'panel'], ['Show/Hide Info panel', 'F8', 'panel'], ['Show/Hide Actions panel', 'F9', 'panel'],
  ['Revert', 'F12', 'cmd'], ['Close others', 'Control+Alt+p', 'cmd'],
];
const b = await pw.chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
const ctx = await b.newContext({ viewport: { width: 1280, height: 800 } });
const p = await ctx.newPage();
const types = { html: 'text/html', js: 'text/javascript', wasm: 'application/wasm' };
await ctx.route('**/*', (route) => { const u = new URL(route.request().url()); if (u.host !== 'pc.test') return route.abort();
  const f = root + (u.pathname === '/' ? 'index.html' : decodeURIComponent(u.pathname.slice(1)));
  if (!existsSync(f) || statSync(f).isDirectory()) return route.fulfill({ status: 404, body: '' });
  route.fulfill({ body: readFileSync(f), contentType: types[f.split('.').pop()] ?? 'application/octet-stream' }); });
await p.goto('http://pc.test/'); await p.waitForFunction(() => !document.getElementById('photocraft_loading'), null, { timeout: 90000 }); await p.waitForTimeout(3000);
const ch = p.waitForEvent('filechooser'); await p.mouse.click(100, 155); await (await ch).setFiles(S + 'kodak/kodim23.png'); await p.waitForTimeout(5000);
await p.mouse.move(500, 450);
const shot = () => p.screenshot();
const diff = (a, c) => { let n = 0; for (let i = 0; i < a.length; i += 97) if (a[i] !== c[i]) n++; return n; }; // ponytail: sampled byte diff of PNG streams = "changed or not", not where
const out = [];
const only = process.argv[2]?.split(',');
for (const [label, key, kind] of KEYS.filter(([, k]) => !only || only.includes(k))) {
  await p.keyboard.press('Escape'); await p.waitForTimeout(250);
  if (only) { await p.keyboard.press('Enter'); await p.keyboard.press('v'); await p.waitForTimeout(300); }
  const before = await shot(); await p.keyboard.press(key); await p.waitForTimeout(700);
  const after = await shot(); const n = diff(before, after);
  writeFileSync(`${S}keys/${String(out.length).padStart(2, '0')}-${key.replace(/\W+/g, '_')}.png`, after);
  out.push({ label, key: key.replace('Control', 'Ctrl'), kind, screen_changed: n > 0 && before.length !== after.length || n > 0 });
  if (kind === 'cmd' || kind === 'dialog') { await p.keyboard.press('Escape'); await p.keyboard.press('Enter').catch(() => {}); }
}
writeFileSync(S + 'keys/results.json', JSON.stringify(out, null, 1));
console.log(out.map((o) => `${o.screen_changed ? 'CHANGED' : 'no change'}  ${o.key}  ${o.label}`).join('\n'));
await b.close();
