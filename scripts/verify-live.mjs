// Fetches every file of the official web zip from the LIVE site and compares SHA-256 with the zip's own file.
// Also checks the one added folder (editor/app/snippets/) matches editor/snippets/.
import { readdirSync, statSync, readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join, relative } from 'node:path';
const zipDir = process.argv[2]; const base = 'https://photocraft.ca/editor/';
const walk = (d) => readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]));
const sha = (b) => createHash('sha256').update(b).digest('hex');
const files = walk(zipDir).map((f) => relative(zipDir, f).replaceAll('\\', '/'));
const extra = files.filter((f) => f.startsWith('snippets/')).map((f) => 'app/' + f);
let same = 0, diff = [], bytes = 0;
for (const f of [...files, ...extra]) {
  const want = sha(readFileSync(join(zipDir, f.startsWith('app/snippets/') ? f.slice(4) : f)));
  const r = await fetch(base + f.split('/').map(encodeURIComponent).join('/') + '?verify=1');
  const got = r.ok ? Buffer.from(await r.arrayBuffer()) : null;
  if (got && sha(got) === want) { same++; bytes += got.length; } else diff.push(`${f} ${r.status}`);
}
const out = { checked: files.length + extra.length, zipFiles: files.length, addedCopies: extra.length, identical: same, mismatches: diff, bytes };
console.log(JSON.stringify(out));
writeFileSync(process.argv[3], JSON.stringify(out, null, 1));
