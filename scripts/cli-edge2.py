# Round 2 CLI edge cases (ChatGPT review 2026-11-28). Usage: python cli-edge2.py <cli.exe> <workdir> <edge.json to extend>
import sys, os, shutil, subprocess, hashlib, json, time
from PIL import Image
cli, W, prev = sys.argv[1], sys.argv[2], sys.argv[3]
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
act = os.path.join(W, 'a.json'); open(act, 'w').write('[["image.imageSize",{"width":400}]]')
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def img(p, size=(1200, 800), color=(0, 0, 255)): os.makedirs(os.path.dirname(p), exist_ok=True); Image.new('RGB', size, color).save(p)
def run(*a): r = subprocess.run([cli, *a], capture_output=True, text=True); return r.returncode, [l for l in (r.stderr or '').splitlines() if 'lossy' not in l][-3:]
px = lambda p: Image.open(p).convert('RGB').getpixel((5, 5))
out = json.load(open(prev))

# A --in-place with a corrupt file among valid ones
i = f'{W}/a'; img(f'{i}/g1.jpg', color=(0, 255, 0)); img(f'{i}/g2.jpg', color=(0, 255, 0)); open(f'{i}/bad.jpg', 'wb').write(b'\xff\xd8\xff\xe0' + b'x' * 100)
hb = h(f'{i}/bad.jpg'); rc, err = run('batch', '--actions', act, '--in', i, '--out', i, '--in-place')
out['in_place_with_corrupt'] = {'exit': rc, 'stderr_tail': err, 'files_after': sorted(os.listdir(i)), 'valid_resized': [Image.open(f'{i}/g{n}.jpg').size for n in (1, 2)], 'corrupt_file_unchanged': h(f'{i}/bad.jpg') == hb, 'backup_files_created': [f for f in os.listdir(i) if f not in ('g1.jpg', 'g2.jpg', 'bad.jpg')]}

# B interrupt while replacing an existing destination (large file)
i, o = f'{W}/b/in', f'{W}/b/out'; img(f'{i}/huge.png', (12000, 9000), (200, 50, 50)); img(f'{o}/huge.png', (300, 200), (0, 0, 0)); old = h(f'{o}/huge.png')
p = subprocess.Popen([cli, 'convert', f'{i}/huge.png', f'{o}/huge.png'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
kill_ms = None
for t in range(400):  # kill at the first sign the destination changed, else after 20 s
    time.sleep(0.05)
    try: changed = h(f'{o}/huge.png') != old
    except Exception: changed = True
    if changed or p.poll() is not None: kill_ms = t * 50; break
alive = p.poll() is None; p.kill(); p.wait()
state = 'unchanged old file' if os.path.exists(f'{o}/huge.png') and h(f'{o}/huge.png') == old else 'other'
if state == 'other':
    try: Image.open(f'{o}/huge.png').load(); state = f'readable new file {Image.open(f"{o}/huge.png").size}'
    except Exception as e: state = f'UNREADABLE ({type(e).__name__})'
out['interrupt_during_replace'] = {'process_still_running_when_killed': alive, 'ms_until_kill': kill_ms, 'destination_after_kill': state, 'other_files_in_out': sorted(f for f in os.listdir(o) if f != 'huge.png')}

# C case-insensitive collision
i, o = f'{W}/c/in', f'{W}/c/out'; img(f'{i}/Logo.png', color=(0, 255, 0)); img(f'{i}/logo.jpg', color=(255, 0, 0))
rc, err = run('batch', '--actions', act, '--in', i, '--out', o, '--format', 'jpg')
out['case_insensitive_collision'] = {'exit': rc, 'stderr_tail': err, 'outputs': sorted(os.listdir(o)), 'surviving_color': px(f'{o}/{os.listdir(o)[0]}'), 'note': 'green = Logo.png, red = logo.jpg'}

# D --naming with same-stem inputs
i = f'{W}/d/in'; img(f'{i}/pic.png', color=(0, 255, 0)); img(f'{i}/pic.jpg', color=(255, 0, 0))
nm = {}
for tpl in ['{name}_{serial}', '{name}.{ext}', '{name}']:
    o = f'{W}/d/out_{len(nm)}'; rc, err = run('batch', '--actions', act, '--in', i, '--out', o, '--format', 'jpg', '--naming', tpl)
    nm[tpl] = {'exit': rc, 'stderr_tail': err, 'outputs': sorted(os.listdir(o)) if os.path.isdir(o) else []}
out['naming_templates_same_stem'] = nm

# E existing destination, different source format (convert photo.png -> existing photo.jpg)
d = f'{W}/e'; img(f'{d}/photo.png', color=(0, 255, 0)); img(f'{d}/photo.jpg', (50, 50), (255, 0, 0))
rc, err = run('convert', f'{d}/photo.png', f'{d}/photo.jpg')
out['convert_onto_other_existing_file'] = {'exit': rc, 'stderr_tail': err, 'existing_jpg_replaced': Image.open(f'{d}/photo.jpg').size != (50, 50)}

# pic.png vs pic.jpg winner evidence (round 1 used green PNG, red JPG)
out['same_stem_two_extensions']['marker'] = 'pic.png was pure green, pic.jpg pure red; surviving output pixel (0,255,1) = pic.png'
out['not_tested'] = ['disk full (needs an admin-created small volume)', 'symlinks and junctions', 'Unicode-equivalent names', 'long paths and reserved Windows names', 'duplicate droplet inputs', 'full packet capture']
json.dump(out, open(prev, 'w'), indent=1, default=str)
print(json.dumps({k: out[k] for k in ['in_place_with_corrupt', 'interrupt_during_replace', 'case_insensitive_collision', 'naming_templates_same_stem', 'convert_onto_other_existing_file']}, indent=1, default=str))
