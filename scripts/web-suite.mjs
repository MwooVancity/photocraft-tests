// Opens each test file through the Open... button, saves PSDs unchanged with Ctrl+S, screenshots every file.
// usage: node web-suite.mjs <web build dir> <chromium|firefox|webkit> <out dir> <file> [file ...]
import { mkdirSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { start } from './lib-local.mjs';

const [build, engine, out, ...files] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const results = [];
for (const file of files) {
  const x = await start(build, engine); // fresh page per file, as in the 0.23.1 run
  const name = basename(file);
  const row = { file: name, engine, started: x.started, startSeconds: x.startSeconds };
  try {
    const before = x.log.requests;
    const chooser = x.page.waitForEvent('filechooser', { timeout: 30000 });
    await x.page.keyboard.press('Control+o'); // the keyboard shortcut avoids screen coordinates, which differ with display scaling
    await (await chooser).setFiles(file);
    await x.page.waitForTimeout(+process.env.WAIT || 8000);
    await x.page.screenshot({ path: `${out}/${engine}-${name}.png`, timeout: 150000 });
    if (name.endsWith('.psd')) {
      const download = x.page.waitForEvent('download', { timeout: 30000 }).catch(() => null);
      await x.page.keyboard.press('Control+s');
      const d = await download;
      if (d) await d.saveAs(`${out}/saved-${name}`);
      else await x.page.screenshot({ path: `${out}/${engine}-${name}-nosave.png` });
      row.saved = !!d;
    }
    row.requestsAfterLoad = x.log.requests - before;
  } catch (e) { row.error = e.message.slice(0, 200); await x.page.screenshot({ path: `${out}/${engine}-${name}-error.png` }); }
  Object.assign(row, { outside: [...new Set(x.log.outside)], missing: [...new Set(x.log.missing)], errors: x.log.errors });
  results.push(row);
  console.log(JSON.stringify(row));
  await x.browser.close();
}
writeFileSync(`${out}/${engine}.json`, JSON.stringify(results, null, 1));
