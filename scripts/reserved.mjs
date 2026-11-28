// Real OS key presses (Windows SendKeys) into a visible Chromium running the editor: do browser-reserved keys reach the page?
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
const pw = createRequire('../package.json')('playwright');
const b = await pw.chromium.launch({ headless: false, args: ['--window-size=1280,860'] });
const ctx = await b.newContext({ viewport: null });
const p = await ctx.newPage();
await p.goto('https://photocraft.ca/editor/'); await p.waitForFunction(() => !document.getElementById('photocraft_loading'), null, { timeout: 90000 }); await p.waitForTimeout(3000);
await p.evaluate(() => { document.title = 'ZQKEYTEST'; new MutationObserver(() => { if (document.title !== 'ZQKEYTEST') document.title = 'ZQKEYTEST'; }).observe(document.querySelector('title') || document.head, { childList: true, subtree: true, characterData: true }); window.__keys = []; addEventListener('keydown', (e) => __keys.push((e.ctrlKey ? 'Ctrl+' : '') + (e.shiftKey ? 'Shift+' : '') + e.key), true); });
const send = (k) => execFileSync('powershell', ['-NoProfile', '-Command', `$w=New-Object -ComObject WScript.Shell; if (-not $w.AppActivate('ZQKEYTEST')) { throw 'test window not found' }; Start-Sleep -Milliseconds 400; $w.SendKeys('${k}')`]);
const R = { tested: '2026-11-28', browser: 'Playwright Chromium 148, visible window, keys sent by Windows SendKeys (real OS key presses)', keys: [] };
for (const [label, k] of [['Ctrl+T (Photoshop: Free Transform)', '^t'], ['Ctrl+N (Photoshop: New)', '^n'], ['Ctrl+J (Photoshop: Layer via copy)', '^j'], ['Ctrl+D (Photoshop: Deselect)', '^d'], ['Ctrl+L (Photoshop: Levels)', '^l'], ['Ctrl+W (Photoshop: Close)', '^w']]) {
  const pagesBefore = ctx.pages().length; const windowsBefore = b.contexts().length;
  await p.bringToFront(); await p.evaluate(() => (window.__keys = []));
  send(k); await new Promise((r) => setTimeout(r, 1500));
  const seen = p.isClosed() ? 'page closed' : await p.evaluate(() => __keys.join(' ')).catch(() => 'page closed');
  R.keys.push({ label, page_received: seen || 'nothing', new_tabs: ctx.pages().length - pagesBefore, editor_tab_closed: p.isClosed() });
  for (const extra of ctx.pages().filter((x) => x !== p)) await extra.close();
  if (p.isClosed()) break;
}
writeFileSync('../prototypes/photocraft/reserved-keys-2026-11-28.json', JSON.stringify(R, null, 1));
console.log(JSON.stringify(R.keys, null, 1)); await b.close();
