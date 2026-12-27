// Opens a PNG, exports it with the Export As dialog (Alt+Shift+Ctrl+W) and saves the download.
// usage: node web-export.mjs <web build dir> <chromium|firefox|webkit> <out dir> <png>
import { start, click } from './lib-local.mjs';

const [build, engine, out, file] = process.argv.slice(2);
const x = await start(build, engine);
const chooser = x.page.waitForEvent('filechooser', { timeout: 30000 });
await x.page.keyboard.press('Control+o');
await (await chooser).setFiles(file);
await x.page.waitForTimeout(6000);
await x.page.keyboard.press('Alt+Shift+Control+w');
await x.page.waitForTimeout(3000);
await x.page.screenshot({ path: `${out}/${engine}-exportas.png` });
const download = x.page.waitForEvent('download', { timeout: 30000 }).catch(() => null);
await click(x.page, ...(engine === 'chromium' ? [869, 624] : [927, 680])); // the Export... button in the 1280 x 800 window
await x.page.waitForTimeout(4000);
await x.page.screenshot({ path: `${out}/${engine}-after-export.png` });
const d = await download;
if (d) await d.saveAs(`${out}/${engine}-export-${d.suggestedFilename()}`);
console.log(JSON.stringify({ engine, exported: d ? d.suggestedFilename() : null, outside: x.log.outside, errors: x.log.errors }));
await x.browser.close();
