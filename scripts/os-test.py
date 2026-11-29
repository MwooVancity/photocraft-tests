# Runs PhotoCraft on a GitHub-hosted runner. Usage: python os-test.py <app> <cli> <outdir>
# 1. CLI converts every fixture PSD to PNG; pixel hashes are recorded so systems can be compared.
# 2. The app opens a test PNG; visible = its magenta block is in a screenshot. CONTROL: absent before launch.
# Hosted runners have no real GPU and share hardware: timings are recorded but are not a speed benchmark.
import sys, os, glob, json, time, hashlib, platform, subprocess, shutil
from PIL import Image, ImageGrab
app, cli, out = [os.path.abspath(a) for a in sys.argv[1:4]]
os.makedirs(out, exist_ok=True)
r = {'system': platform.system(), 'release': platform.mac_ver()[0] or platform.release(), 'machine': platform.machine(), 'psd': {}}
def save(): json.dump(r, open(os.path.join(out, 'result.json'), 'w'), indent=1)
v = subprocess.run([cli, '--version'], capture_output=True, text=True, timeout=120)
r['cli_version'] = (v.stdout + v.stderr).strip()[:200]; save()
for f in sorted(glob.glob('fixtures/*.psd')):
    n = os.path.basename(f); o = os.path.join(out, n + '.png'); e = {}
    try:
        p = subprocess.run([cli, 'convert', f, o], capture_output=True, text=True, timeout=180)
        e['exit'] = p.returncode
        if os.path.exists(o):
            m = Image.open(o).convert('RGBA'); e['size'] = m.size; e['sha256'] = hashlib.sha256(m.tobytes()).hexdigest()
        else: e['stderr'] = p.stderr[-300:]
    except Exception as x: e['error'] = str(x)[:300]
    r['psd'][n] = e; save()
png = os.path.join(out, 'opened.png')
im = Image.new('RGB', (1200, 800), (40, 90, 60)); im.paste((255, 0, 255), (300, 200, 900, 600)); im.save(png)
def shot(name):
    p = os.path.join(out, name)
    if platform.system() == 'Darwin': subprocess.run(['screencapture', '-x', p], timeout=60)
    elif platform.system() == 'Linux': subprocess.run(['import', '-window', 'root', p], timeout=60)
    else: ImageGrab.grab().save(p)
    m = Image.open(p).convert('RGB')
    return sum(c for c, (a, b, d) in (m.getcolors(1 << 24) or []) if a > 220 and b < 70 and d > 220)
g = r['gui'] = {}
try:
    g['magenta_before'] = shot('before.png'); t = time.time()
    with open(os.path.join(out, 'app.log'), 'w') as log:
        cmd = ['open', '-a', app, png] if app.endswith('.app') else [app, png]
        p = subprocess.Popen(cmd, stdout=log, stderr=log)
        g['magenta_after'] = 0
        while time.time() - t < 90:
            g['magenta_after'] = shot('after.png')
            if g['magenta_after'] - g['magenta_before'] > 5000: break
            time.sleep(2)
        g['photo_visible'] = g['magenta_after'] - g['magenta_before'] > 5000
        g['seconds'] = round(time.time() - t, 1); time.sleep(5); shot('final.png'); g['launcher_exit'] = p.poll()
        if not app.endswith('.app'): p.kill()
except Exception as x: g['error'] = str(x)[:300]
save(); print(json.dumps(r, indent=1))
