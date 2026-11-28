# CLI data-loss edge cases (ChatGPT list 2026-11-28). Usage: python cli-edge.py <cli.exe> <workdir>
import sys, os, shutil, subprocess, hashlib, json, time, stat
from PIL import Image
cli, W = sys.argv[1], sys.argv[2]
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
act = os.path.join(W, 'a.json'); open(act, 'w').write('[["image.imageSize",{"width":400}]]')
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def img(p, size=(1200, 800), color=(0, 0, 255)): os.makedirs(os.path.dirname(p), exist_ok=True); Image.new('RGB', size, color).save(p)
def run(*a): r = subprocess.run([cli, *a], capture_output=True, text=True); return r.returncode, (r.stderr or '').strip().splitlines()[-3:]
def color(p): return Image.open(p).convert('RGB').getpixel((5, 5))
out = {}

# 1 existing file in --out
i, o = f'{W}/c1/in', f'{W}/c1/out'; img(f'{i}/photo.jpg'); img(f'{o}/photo.jpg', (50, 50), (255, 0, 0))
rc, err = run('batch', '--actions', act, '--in', i, '--out', o)
out['existing_output_file'] = {'exit': rc, 'stderr_tail': err, 'result_size': Image.open(f'{o}/photo.jpg').size, 'overwritten': Image.open(f'{o}/photo.jpg').size != (50, 50)}

# 2 same stem, different extension
i, o = f'{W}/c2/in', f'{W}/c2/out'; img(f'{i}/pic.png', color=(0, 255, 0)); img(f'{i}/pic.jpg', color=(255, 0, 0))
rc, err = run('batch', '--actions', act, '--in', i, '--out', o, '--format', 'jpg')
out['same_stem_two_extensions'] = {'exit': rc, 'stderr_tail': err, 'outputs': sorted(os.listdir(o)), 'kept_color': color(f'{o}/pic.jpg')}

# 3 interrupted batch: kill after 1.5 s
i, o = f'{W}/c3/in', f'{W}/c3/out'
for n in range(40): img(f'{i}/big{n:02}.png', (3000, 2000), (n * 6, 100, 150))
before = {f: h(f'{i}/{f}') for f in os.listdir(i)}
p = subprocess.Popen([cli, 'batch', '--actions', act, '--in', i, '--out', o], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5); p.kill(); p.wait()
done = sorted(os.listdir(o)) if os.path.isdir(o) else []
broken = []
for f in done:
    try: Image.open(f'{o}/{f}').load()
    except Exception as e: broken.append(f)
out['interrupted_batch'] = {'inputs': 40, 'outputs_present': len(done), 'unreadable_outputs': broken, 'temp_or_partial_files': [f for f in done if not f.endswith('.png')], 'originals_unchanged': all(h(f'{i}/{f}') == v for f, v in before.items())}

# 4 read-only input; read-only existing output
i, o = f'{W}/c4/in', f'{W}/c4/out'; img(f'{i}/ro.jpg'); img(f'{i}/ok.jpg'); os.chmod(f'{i}/ro.jpg', stat.S_IREAD)
img(f'{o}/ok.jpg', (50, 50)); os.chmod(f'{o}/ok.jpg', stat.S_IREAD)
rc, err = run('batch', '--actions', act, '--in', i, '--out', o)
out['read_only'] = {'exit': rc, 'stderr_tail': err, 'readonly_input_processed': os.path.exists(f'{o}/ro.jpg'), 'readonly_output_replaced': Image.open(f'{o}/ok.jpg').size != (50, 50)}
os.chmod(f'{o}/ok.jpg', stat.S_IWRITE); os.chmod(f'{i}/ro.jpg', stat.S_IWRITE)

# 5 --out inside --in with --recursive
i = f'{W}/c5/in'; img(f'{i}/a.jpg'); img(f'{i}/b.jpg')
rc, err = run('batch', '--actions', act, '--in', i, '--out', f'{i}/out', '--recursive')
rc2, err2 = run('batch', '--actions', act, '--in', i, '--out', f'{i}/out', '--recursive')
out['out_inside_in_recursive'] = {'exit_first': rc, 'exit_second_run': rc2, 'stderr_second': err2, 'outputs': sorted(os.listdir(f'{i}/out'))}

# 6 originals never overwritten without --in-place (convert onto itself, batch into same folder)
i = f'{W}/c6'; img(f'{i}/x.jpg'); hx = h(f'{i}/x.jpg')
r1 = run('convert', f'{i}/x.jpg', f'{i}/x.jpg'); r2 = run('batch', '--actions', act, '--in', i, '--out', i)
out['source_protection'] = {'convert_exit': r1[0], 'batch_exit': r2[0], 'original_unchanged': h(f'{i}/x.jpg') == hx}

json.dump(out, open(os.path.join(W, 'edge.json'), 'w'), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
