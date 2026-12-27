# Compares the stored composite of each original PSD with PhotoCraft's saved copy, and writes a screenshot contact sheet.
# usage: python compare-preview.py <dir with originals + saved-*.psd + chromium-*.png>
import sys, os, json, glob, warnings, logging
from PIL import Image, ImageChops, ImageDraw
from psd_tools import PSDImage
warnings.filterwarnings('ignore'); logging.disable(logging.CRITICAL)
d = sys.argv[1]
res = {}
for f in sorted(glob.glob(os.path.join(d, 'saved-*.psd'))):
    name = os.path.basename(f)[6:]
    try:
        a, b = (PSDImage.open(p).topil() for p in (os.path.join(d, name), f))
        if a is None or b is None:
            res[name] = {'diff_percent': None, 'note': 'no stored preview'}
            continue
        a, b = a.convert('RGBA'), b.convert('RGBA')
        if a.size != b.size:
            res[name] = {'diff_percent': None, 'note': 'size changed'}
            continue
        bands = ImageChops.difference(a, b).split()
        m = bands[0]
        for c in bands[1:]: m = ImageChops.lighter(m, c)
        h = m.histogram()
        res[name] = {'diff_percent': round(100 * sum(h[3:]) / sum(h), 2), 'max': max(i for i, n in enumerate(h) if n)}
    except Exception as e:
        res[name] = {'error': str(e)[:160]}
for k, v in res.items(): print(k, v)
json.dump(res, open(os.path.join(d, 'preview-diff.json'), 'w'), indent=1)
shots = sorted(glob.glob(os.path.join(d, 'chromium-*.png')))
sheet = Image.new('RGB', (4 * 640, ((len(shots) + 3) // 4) * 420), 'white')
for i, s in enumerate(shots):
    x, y = (i % 4) * 640, (i // 4) * 420
    sheet.paste(Image.open(s).convert('RGB').resize((640, 400)), (x, y + 20))
    ImageDraw.Draw(sheet).text((x + 6, y + 4), os.path.basename(s), fill='black')
sheet.save(os.path.join(d, 'sheet.jpg'), quality=85)
