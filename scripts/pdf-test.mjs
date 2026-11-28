// Makes a 3-page test PDF with Chromium, then runs photocraft-cli PDF imports and records results.
import { createRequire } from 'node:module';
import { writeFileSync, readFileSync, mkdirSync, rmSync, statSync } from 'node:fs';
import { execFileSync, spawnSync } from 'node:child_process';
const pw = createRequire('../package.json')('playwright');
const S = process.argv[2], cli = S + 'winbuild/app/photocraft-cli.exe', W = S + 'pdftest/';
rmSync(W, { recursive: true, force: true }); mkdirSync(W);
const img = 'data:image/png;base64,' + readFileSync(S + 'kodak/kodim23.png').toString('base64');
const html = `<html><body style="margin:0;font-family:Arial">
<section style="page-break-after:always;padding:40px"><h1 style="font-size:40px">Invoice 2026-001</h1><p style="font-size:16px">Plain body text on page one, Arial 16 px. Second sentence for line layout.</p>
<svg width="400" height="200"><rect x="10" y="10" width="180" height="120" fill="#e33"/><circle cx="300" cy="80" r="60" fill="#36c" fill-opacity="0.5"/><path d="M10 180 L390 150" stroke="#000" stroke-width="4"/></svg></section>
<section style="page-break-after:always;padding:40px"><h2 style="font-family:'Times New Roman'">Page two: a photo</h2><img src="${img}" style="width:500px"></section>
<section style="padding:40px"><p style="font-family:'Courier New';font-size:20px">Page three: monospaced text</p><div style="width:300px;height:150px;background:linear-gradient(90deg,#f00,#00f)"></div></section></body></html>`;
const b = await pw.chromium.launch(); const p = await b.newPage(); await p.setContent(html); await p.pdf({ path: W + 'test.pdf', format: 'A4', printBackground: true }); await b.close();
const R = { tested: '2026-11-28', source: 'test.pdf made by Chromium print-to-PDF: A4, 3 pages; p1 heading + body text (Arial) + vector rectangle, half-transparent circle and line; p2 heading (Times New Roman) + embedded photo; p3 Courier New text + gradient box', runs: [] };
const run = (name, args, out) => { const t = Date.now(); const r = spawnSync(cli, args, { encoding: 'utf8' }); const row = { name, args: args.join(' ').replaceAll(W, ''), exit: r.status, seconds: (Date.now() - t) / 1000, stderr: (r.stderr || '').split('\n').filter((l) => l && !l.includes('lossy')).slice(-3).map((l) => l.replaceAll(W.replaceAll('/', '\\'), '').replaceAll(W, '')) };
  if (out) { try { row.bytes = statSync(W + out).size; const info = JSON.parse(execFileSync(cli, ['info', W + out], { encoding: 'utf8', maxBuffer: 1e8 })); row.size = [info.width, info.height]; row.layers = JSON.stringify(info.layers ?? info.layerTree ?? '').match(/"kind":"[a-zA-Z]+"/g)?.reduce((m, k) => { k = k.slice(8, -1); m[k] = (m[k] || 0) + 1; return m; }, {}); } catch (e) { row.info_error = String(e).slice(0, 120); } }
  R.runs.push(row); };
run('PDF to PNG, default (300 dpi, all pages)', ['convert', W + 'test.pdf', W + 'a.png'], 'a.png');
run('PDF page 2 only to PNG at 150 dpi', ['convert', W + 'test.pdf', W + 'b.png', '--pdf-pages', '2', '--pdf-dpi', '150'], 'b.png');
run('PDF to PSD, default', ['convert', W + 'test.pdf', W + 'c.psd'], 'c.psd');
run('PDF to PSD with --pdf-editable', ['convert', W + 'test.pdf', W + 'd.psd', '--pdf-editable'], 'd.psd');
run('PDF page 1 to PSD with --pdf-editable', ['convert', W + 'test.pdf', W + 'e.psd', '--pdf-editable', '--pdf-pages', '1'], 'e.psd');
run('Editable page 1 back to PDF', ['convert', W + 'e.psd', W + 'f.pdf'], 'f.pdf');
writeFileSync('./results/pdf-test-2026-11-28.json', JSON.stringify(R, null, 1));
console.log(JSON.stringify(R, null, 1));
