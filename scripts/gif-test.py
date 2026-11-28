# Animated GIF round trips through photocraft-cli. Usage: python gif-test.py <cli.exe> <work> <out.json>
import sys, os, shutil, subprocess, json
from PIL import Image, ImageDraw, ImageSequence
cli, W, outp = sys.argv[1:4]
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
frames, durs = [], [100, 200, 300, 400, 500]
for i, d in enumerate(durs):
    im = Image.new('RGBA', (200, 120), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse([10 + i * 30, 30, 70 + i * 30, 90], fill=(255, 40 * i, 0, 255)); frames.append(im)
src = os.path.join(W, 'anim.gif')
frames[0].save(src, save_all=True, append_images=frames[1:], duration=durs, loop=0, disposal=2, transparency=0)
def desc(p):
    im = Image.open(p); fr = list(ImageSequence.Iterator(im))
    return {'frames': len(fr), 'durations_ms': [f.info.get('duration') for f in fr], 'loop': im.info.get('loop'), 'transparency': 'transparency' in im.info or im.mode in ('RGBA', 'LA')}
R = {'tested': '2026-11-28', 'source': desc(src), 'source_note': '200 x 120, 5 frames of a moving circle on a transparent background, frame times 100-500 ms, loops forever, made with Pillow', 'runs': []}
def run(name, args, out=None):
    r = subprocess.run([cli, *args], capture_output=True, text=True)
    row = {'name': name, 'exit': r.returncode, 'stderr': [l.replace(W.replace('/', '\\'), '').replace(W, '') for l in r.stderr.splitlines() if 'lossy' not in l][-3:]}
    if out and r.returncode == 0:
        p = os.path.join(W, out)
        if out.endswith('.gif'): row.update(desc(p))
        else:
            info = json.loads(subprocess.run([cli, 'info', p], capture_output=True, text=True, encoding='utf-8').stdout)
            row['layers'] = len(info.get('layers', [])); row['has_timeline'] = 'timeline' in json.dumps(info).lower() or 'frame' in json.dumps(info).lower()
    R['runs'].append(row)
run('GIF to GIF', ['convert', src, os.path.join(W, 'a.gif')], 'a.gif')
run('GIF to PSD', ['convert', src, os.path.join(W, 'b.psd')], 'b.psd')
run('GIF to PCRAFT', ['convert', src, os.path.join(W, 'c.pcraft')], 'c.pcraft')
run('GIF to PNG', ['convert', src, os.path.join(W, 'd.png')], None)
run('resize GIF to 100 px wide, save GIF', ['run', src, '--cmd', 'image.imageSize', '--params', '{"width":100}', '--out', os.path.join(W, 'e.gif')], 'e.gif')
json.dump(R, open(outp, 'w'), indent=1)
print(json.dumps(R, indent=1))
