// Offline test of the live web editor: load online, go offline, open + export; then reload offline; then fresh visit offline.
import { createRequire } from 'node:module';
import { writeFileSync } from 'node:fs';
const pw = createRequire('../package.json')('playwright');
const S = './';
const URL_ = 'https://photocraft.ca/editor/';
const R = { tested: '2026-11-28', browser: 'Playwright Chromium 148, headless, Windows 11', url: URL_ };
const b = await pw.chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, acceptDownloads: true });
const p = await ctx.newPage();
const reqs = []; p.on('request', (r) => reqs.push(r.url()));
const ready = async (ms) => { try { await p.waitForFunction(() => !document.getElementById('photocraft_loading'), null, { timeout: ms }); await p.waitForTimeout(3000); return true; } catch { return false; } };
await p.goto(URL_); R.loaded_online = await ready(90000);
R.service_worker = await p.evaluate(async () => !!(navigator.serviceWorker && (await navigator.serviceWorker.getRegistrations()).length));
await ctx.setOffline(true); const before = reqs.length;
const ch = p.waitForEvent('filechooser', { timeout: 15000 }); await p.mouse.click(100, 155); await (await ch).setFiles(S + 'kodak/kodim23.png'); await p.waitForTimeout(5000);
await p.keyboard.press('Control+Alt+Shift+w'); await p.waitForTimeout(1500);
const dl = p.waitForEvent('download', { timeout: 20000 }).catch(() => null); await p.mouse.click(803, 644); const d = await dl;
R.offline_open_and_export = d ? 'worked' : 'no download'; if (d) await d.saveAs(S + 'offline-export.png');
R.requests_while_offline = reqs.length - before;
await p.screenshot({ path: S + 'off-1.png' });
try { await p.reload({ timeout: 20000 }); } catch (e) { R.reload_error = e.message.split('\n')[0]; }
R.reload_offline_editor_started = await ready(30000);
await p.screenshot({ path: S + 'off-2.png' });
const p2 = await ctx.newPage(); try { await p2.goto(URL_, { timeout: 20000 }); R.new_tab_offline = 'page loaded'; } catch (e) { R.new_tab_offline = e.message.split('\n')[0]; }
writeFileSync('../prototypes/photocraft/offline-test-2026-11-28.json', JSON.stringify(R, null, 1));
console.log(JSON.stringify(R, null, 1)); await b.close();
