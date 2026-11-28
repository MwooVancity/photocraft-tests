# Builds the CLI batch test folder: 6 photos-like images, 4 PSD fixtures, 1 corrupt JPG, 1 nested same-name file.
import sys, os, shutil, hashlib, json
from PIL import Image, ImageDraw
root, fixtures = sys.argv[1], sys.argv[2]
inp = os.path.join(root, 'in'); shutil.rmtree(root, ignore_errors=True); os.makedirs(os.path.join(inp, 'sub'))
for i, (ext, size) in enumerate([('jpg', (4000, 3000)), ('jpg', (1920, 1080)), ('png', (2400, 1600)), ('png', (800, 800)), ('webp', (3000, 2000)), ('tif', (1600, 1200))]):
    im = Image.new('RGB', size, (40 * i % 255, 120, 200)); d = ImageDraw.Draw(im)
    d.ellipse([size[0] // 4, size[1] // 4, size[0] * 3 // 4, size[1] * 3 // 4], fill=(250, 200, 30)); d.text((20, 20), f'test {i}', fill=(0, 0, 0))
    im.save(os.path.join(inp, f'photo{i}.{ext}'))
for f in ['2layers.psd', 'layer_mask_data.psd', 'cardtemplate.psd', 'BookIconTemplate.psd']:
    shutil.copy(os.path.join(fixtures, f), inp)
with open(os.path.join(inp, 'broken.jpg'), 'wb') as fh: fh.write(b'\xff\xd8\xff\xe0' + b'not really a jpeg' * 50)
Image.new('RGB', (640, 480), (255, 0, 0)).save(os.path.join(inp, 'sub', 'photo0.jpg'))
hashes = {}
for dp, _, fs in os.walk(inp):
    for f in fs:
        p = os.path.join(dp, f); hashes[os.path.relpath(p, inp)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
json.dump(hashes, open(os.path.join(root, 'hashes-before.json'), 'w'), indent=1)
print(len(hashes), 'files')
