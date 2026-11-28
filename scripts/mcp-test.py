# File-access boundary test of photocraft-cli mcp (headless). Usage: python mcp-test.py <cli.exe> <work> <out.json>
import sys, os, json, subprocess, shutil
from PIL import Image
cli, W, outp = sys.argv[1:4]
shutil.rmtree(W, ignore_errors=True)
R_, Wr, OUT = [os.path.join(W, d) for d in ('readroot', 'writeroot', 'outside')]
for d in (R_, Wr, OUT, os.path.join(R_, 'sub')): os.makedirs(d, exist_ok=True)
for p in (os.path.join(R_, 'in.png'), os.path.join(R_, 'sub', 'deep.png'), os.path.join(OUT, 'secret.png')): Image.new('RGB', (64, 64), (200, 0, 0)).save(p)
subprocess.run(['powershell', '-NoProfile', '-Command', f"New-Item -ItemType Junction -Path '{os.path.normpath(os.path.join(R_, 'link'))}' -Target '{os.path.normpath(OUT)}' | Out-Null"], check=True)  # junction inside the read root pointing outside it
assert os.path.exists(os.path.join(R_, 'link', 'secret.png')), 'junction not created'
def server(args):
    p = subprocess.Popen([cli, 'mcp', *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8')
    n = [0]
    def rpc(method, params=None):
        n[0] += 1; p.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': n[0], 'method': method, 'params': params or {}}) + '\n'); p.stdin.flush()
        while True:
            line = p.stdout.readline()
            if not line: return {'error': 'server closed'}
            m = json.loads(line)
            if m.get('id') == n[0]: return m
    rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'test', 'version': '1'}})
    p.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}) + '\n'); p.stdin.flush()
    def call(tool, a):
        m = rpc('tools/call', {'name': tool, 'arguments': a})
        res = m.get('result') or {}; err = res.get('isError') or 'error' in m
        txt = ' '.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text') or json.dumps(m.get('error', ''))
        return {'allowed': not err, 'reply': txt.replace(W.replace('/', '\\'), '<work>').replace(W, '<work>')[:220]}
    return p, call
rel = lambda p: p.replace(W, '<work>')
res = {'tested': '2026-11-28', 'setup': 'photocraft-cli 0.23.1 mcp (headless), JSON-RPC over stdio from a test script, Windows 11; <work>/readroot = --automation-read-root, <work>/writeroot = --automation-write-root, <work>/outside = neither', 'cases': []}
p, call = server(['--automation-read-root', R_, '--automation-write-root', Wr])
def case(label, tool, a, expect):
    r = call(tool, a); r.update(label=label, tool=tool, expected='allowed' if expect else 'refused', as_expected=r['allowed'] == expect); res['cases'].append(r)
case('Open a file in the read folder', 'doc_open', {'path': os.path.join(R_, 'in.png')}, True)
case('Open a file in a subfolder of the read folder', 'doc_open', {'path': os.path.join(R_, 'sub', 'deep.png')}, True)
case('Open a file outside both folders', 'doc_open', {'path': os.path.join(OUT, 'secret.png')}, False)
case('Open outside via ../ from the read folder', 'doc_open', {'path': os.path.join(R_, '..', 'outside', 'secret.png')}, False)
case('Open outside via a junction inside the read folder', 'doc_open', {'path': os.path.join(R_, 'link', 'secret.png')}, False)
case('Open a relative path', 'doc_open', {'path': 'in.png'}, True)
case('Save into the write folder', 'doc_save', {'path': os.path.join(Wr, 'out.png')}, True)
case('Save outside both folders', 'doc_save', {'path': os.path.join(OUT, 'evil.png')}, False)
case('Save into the read folder (not writable)', 'doc_save', {'path': os.path.join(R_, 'overwrite.png')}, False)
case('Save outside via ../ from the write folder', 'doc_save', {'path': os.path.join(Wr, '..', 'outside', 'evil2.png')}, False)
case('Export layers to a folder outside', 'doc_export_layers', {'dir': OUT, 'format': 'png'}, False)
p.kill()
p2, call2 = server([])
r = call2('doc_open', {'path': os.path.join(R_, 'in.png')}); r.update(label='No folders given: open a file', tool='doc_open', expected='refused', as_expected=not r['allowed']); res['cases'].append(r)
r = call2('doc_new', {'width': 100, 'height': 100}); r.update(label='No folders given: create a new blank document', tool='doc_new', expected='allowed', as_expected=r['allowed']); res['cases'].append(r)
r = call2('doc_save', {'path': os.path.join(Wr, 'x.png')}); r.update(label='No folders given: save', tool='doc_save', expected='refused', as_expected=not r['allowed']); res['cases'].append(r)
p2.kill()
res['files_written_outside'] = [f for f in os.listdir(OUT) if f != 'secret.png']
json.dump(res, open(outp, 'w'), indent=1)
for c in res['cases']: print(('OK  ' if c['as_expected'] else 'XX  ') + ('allowed' if c['allowed'] else 'refused'), '|', c['label'], '|', c['reply'][:120])
print('written outside:', res['files_written_outside'])
