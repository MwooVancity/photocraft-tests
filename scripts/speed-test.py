# Same PC, same 24-megapixel PNG, three apps: seconds until the photo is visible, and memory with it open.
# Browser apps: fresh Chromium each run, live sites. Visible = magenta test block found in a screenshot (same rule for both).
# Desktop apps: launched with the file; visible = magenta found in a full-screen grab. Memory = sum of private memory of the
# app's processes 5 s after the image appeared. CONTROL: the magenta must be absent before opening. Median of 3 runs.
import json, os, subprocess, sys, time, statistics, psutil, io
from PIL import Image, ImageGrab
import numpy as np
from playwright.sync_api import sync_playwright
W = os.path.abspath(sys.argv[1]); PC = sys.argv[2]; GIMP = sys.argv[3]; OUT = sys.argv[4]
os.makedirs(W, exist_ok=True)
FILE = os.path.join(W, 'speed-24mp.png')
if not os.path.exists(FILE):
    rng = np.random.default_rng(1)
    a = np.kron(rng.integers(0, 255, (500, 750, 3), dtype=np.uint8), np.ones((8, 8, 1), dtype=np.uint8))
    a[:, :, 1] //= 2
    a[1000:3000, 1500:4500] = (255, 0, 255)
    Image.fromarray(a).save(FILE)
def magenta(img):
    a = np.asarray(img.convert('RGB')).astype(int)
    return int(((a[:, :, 0] > 235) & (a[:, :, 1] < 25) & (a[:, :, 2] > 235)).sum())
def private(procs):
    s = 0
    for p in procs:
        try: s += p.memory_info().private
        except Exception: pass
    return s >> 20
def tree(pid):
    try: r = psutil.Process(pid); return [r] + r.children(recursive=True)
    except Exception: return []
def free(): return psutil.virtual_memory().available >> 20
def need():  # 2026-11-29: free memory fell from 3.9 GB to 0.3 GB mid-test; each run now waits for room or is refused
    end = time.time() + 600
    while not os.environ.get('SMOKE') and free() < 2500:
        assert time.time() < end, f'only {free()} MB free before this run'
        time.sleep(5)
    return free()
def pwtree(): return [p for p in psutil.process_iter(['exe']) if 'ms-playwright' in (p.info['exe'] or '')]
rows = []
def add(**k): rows.append(k); print(json.dumps(k), flush=True); json.dump({'file_bytes': os.path.getsize(FILE), 'runs': rows}, open(OUT, 'w'), indent=1)
def web(app, p):
    before_mb = need()
    b = p.chromium.launch(headless=False, args=['--window-position=0,0'])
    pg = b.new_page(viewport={'width': 1280, 'height': 800}); size = [0]
    pg.on('response', lambda r: size.__setitem__(0, size[0] + int(r.headers.get('content-length') or 0)))
    shot = lambda: magenta(Image.open(io.BytesIO(pg.screenshot())))
    try:
        base = private(pwtree())
        t = time.time()
        if app == 'PhotoCraft web':
            pg.goto('https://photocraft.ca/editor/')
            pg.wait_for_function("!document.getElementById('photocraft_loading')", timeout=120000)
            ready = time.time() - t
        else:
            pg.route('http://harness.test/**', lambda r: r.fulfill(body="<body style='margin:0'><input type=file id=f><iframe id=pp src='https://www.photopea.com#%7B%7D' style='width:1280px;height:760px;border:0'></iframe><script>window.msgs=[];addEventListener('message',e=>msgs.push(e.data));f.onchange=async()=>{const b=await f.files[0].arrayBuffer();pp.contentWindow.postMessage(b,'*',[b])}</script>", content_type='text/html'))
            pg.goto('http://harness.test/')
            pg.wait_for_function("msgs.includes('done')", timeout=120000)
            ready = time.time() - t
        time.sleep(4); mem0 = private(pwtree()); before = shot(); assert before < 200, ('control', before)
        if app == 'PhotoCraft web':
            with pg.expect_file_chooser(timeout=20000) as fc: pg.mouse.click(100, 155)
            t = time.time(); fc.value.set_files(FILE)
        else:
            t = time.time(); pg.set_input_files('#f', FILE)
        while time.time() - t < 90 and shot() < 5000: pass
        vis = time.time() - t; ok = shot() >= 5000
        time.sleep(5)
        add(app=app, ready_s=round(ready, 1), open_s=round(vis, 1) if ok else None, mem_blank_mb=base, mem_ready_mb=mem0, mem_open_mb=private(pwtree()), free_before_mb=before_mb, download_mb=round(size[0] / 1e6, 1), free_mb=free())
        pg.screenshot(path=os.path.join(W, app.replace(' ', '-') + '.png'))
    finally: b.close(); time.sleep(3)
import ctypes
from ctypes import wintypes
U = ctypes.windll.user32
U.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def topmost(pids):  # first run 2026-11-28 failed: the app windows opened behind the chat window, so no photo was ever on screen
    def cb(h, _):
        pid = wintypes.DWORD(); U.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pids and U.IsWindowVisible(h): U.SetWindowPos(h, -1, 0, 0, 0, 0, 0x13)
        return True
    U.EnumWindows(PROC(cb), 0)
def closeall(pids, names):
    def cb(h, _):
        pid = wintypes.DWORD(); U.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pids and U.IsWindowVisible(h): U.PostMessageW(wintypes.HWND(h), 0x10, 0, 0)
        return True
    end = time.time() + 25
    while time.time() < end and [p for p in psutil.process_iter(['name']) if p.info['name'] in names]:
        U.EnumWindows(PROC(cb), 0); time.sleep(3)
    left = [p.info['name'] for p in psutil.process_iter(['name']) if p.info['name'] in names]
    print('closed normally' if not left else f'KILLED, did not close: {left}', flush=True)
def desk(app, cmd, names, keep=True):
    before_mb = need()
    assert not [p for p in psutil.process_iter(['name']) if p.info['name'] in names], 'already running: ' + app
    before = magenta(ImageGrab.grab()); assert before < 200, ('control', before)
    t = time.time(); pr = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok = False
    try:
        while time.time() - t < 90:
            topmost({p.pid for p in psutil.process_iter(['name']) if p.info['name'] in names})
            if magenta(ImageGrab.grab()) >= 5000: ok = True; break
            time.sleep(.05)
        vis = time.time() - t; time.sleep(5)
        ImageGrab.grab().crop((0, 0, 1600, 900)).save(os.path.join(W, app.replace(' ', '-') + '.png'))
        if keep: add(app=app, free_before_mb=before_mb, launch_to_photo_s=round(vis, 1) if ok else None, mem_open_mb=private([p for p in psutil.process_iter(['name']) if p.info['name'] in names]), free_mb=free())
    finally:
        closeall({p.pid for p in psutil.process_iter(['name']) if p.info['name'] in names}, names)  # normal close so first-run state is saved (GIMP welcome window, 2026-11-29)
        for p in tree(pr.pid) + [p for p in psutil.process_iter(['name']) if p.info['name'] in names]:
            try: p.kill()
            except Exception: pass
        time.sleep(4)
SMOKE = os.environ.get('SMOKE')  # one desktop round, any free memory: proves the script works, never for publishing
assert SMOKE or free() > 2500, f'only {free()} MB free: results would measure the PC, not the apps'
with sync_playwright() as p:
    for _ in range(0 if SMOKE else 3):
        for a in ('PhotoCraft web', 'Photopea'):
            try: web(a, p)
            except Exception as e: add(app=a, error=str(e)[:300])
for k in range(2 if SMOKE else 4):  # round 0 is a warm-up and is not recorded
    for a, c, n in (('PhotoCraft Windows', [PC, FILE], ['photocraft.exe']), ('GIMP', [GIMP, FILE], ['gimp-3.exe', 'gimp-3.2.exe'])):
        try: desk(a, c, n, k > 0)
        except Exception as e: add(app=a, error=str(e)[:300])
