# Compression, EXIF/GPS and ICC tests for photocraft-cli. Usage: python cli-media.py <cli.exe> <kodak dir> <icc dir> <work> <out.json>
import sys, os, shutil, subprocess, json, io
import numpy as np
from PIL import Image
cli, kodak, iccdir, W, outp = sys.argv[1:6]
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
def run(*a):
    r = subprocess.run([cli, *a], capture_output=True, text=True); return r.returncode, [l for l in r.stderr.splitlines() if 'lossy' not in l][-2:]
def psnr(a, b):
    a = np.asarray(Image.open(a).convert('RGB'), dtype=np.float64); b = np.asarray(Image.open(b).convert('RGB'), dtype=np.float64)
    m = np.mean((a - b) ** 2); return round(99.0 if m == 0 else 10 * np.log10(255 ** 2 / m), 2)
R = {'tested': '2026-11-28', 'photos': 'Kodak Lossless True Color Image Suite kodim01/03/05/15/20/23 (768x512 PNG, released by Kodak for unrestricted usage, r0k.us/graphics/kodak)'}

# 1 compression: PhotoCraft vs PIL (libjpeg / libwebp) at the same quality setting
settings = [('jpg', 60), ('jpg', 75), ('jpg', 85), ('jpg', 95), ('webp', 75), ('webp', 85), ('webp', None), ('png', None)]
rows = []
for f in sorted(os.listdir(kodak)):
    src = os.path.join(kodak, f); orig = os.path.getsize(src)
    for ext, q in settings:
        dst = os.path.join(W, f'{f[:-4]}_{ext}{q or ""}.{ext}')
        args = ['convert', src, dst] + (['--quality', str(q)] if q else [])
        rc, err = run(*args)
        ref = io.BytesIO(); im = Image.open(src).convert('RGB')
        if ext == 'jpg': im.save(ref, 'JPEG', quality=q)
        elif ext == 'webp': im.save(ref, 'WEBP', quality=q) if q else im.save(ref, 'WEBP', lossless=True)
        else: im.save(ref, 'PNG', optimize=True)
        refp = os.path.join(W, 'ref.' + ext); open(refp, 'wb').write(ref.getvalue())
        rows.append({'photo': f, 'format': ext, 'quality': q, 'exit': rc, 'source_png_bytes': orig, 'photocraft_bytes': os.path.getsize(dst) if rc == 0 else None,
                     'photocraft_psnr_db': psnr(src, dst) if rc == 0 else None, 'pillow_bytes': len(ref.getvalue()), 'pillow_psnr_db': psnr(src, refp)})
R['compression'] = rows
summ = {}
for ext, q in settings:
    rs = [r for r in rows if r['format'] == ext and r['quality'] == q and r['photocraft_bytes']]
    summ[f'{ext} {q or ("lossless" if ext == "webp" else "")}'.strip()] = {
        'avg_kb': round(sum(r['photocraft_bytes'] for r in rs) / len(rs) / 1024, 1), 'avg_psnr': round(sum(r['photocraft_psnr_db'] for r in rs) / len(rs), 2),
        'pillow_avg_kb': round(sum(r['pillow_bytes'] for r in rs) / len(rs) / 1024, 1), 'pillow_avg_psnr': round(sum(r['pillow_psnr_db'] for r in rs) / len(rs), 2),
        'avg_source_png_kb': round(sum(r['source_png_bytes'] for r in rs) / len(rs) / 1024, 1)}
R['compression_summary'] = summ

# 2 EXIF / GPS: what survives each route
exif_src = os.path.join(W, 'gps.jpg'); im = Image.open(os.path.join(kodak, 'kodim23.png')).convert('RGB')
ex = Image.Exif(); ex[0x010F] = 'TestMake'; ex[0x0110] = 'TestModel'; ex[0x0132] = '2026:11:28 10:00:00'; ex[0x013B] = 'Test Author'
gps = ex.get_ifd(0x8825); gps[1] = 'N'; gps[2] = (49.0, 16.0, 30.0); gps[3] = 'W'; gps[4] = (123.0, 7.0, 0.0)
im.save(exif_src, 'JPEG', quality=95, exif=ex)
def tags(p):
    e = Image.open(p).getexif(); g = e.get_ifd(0x8825)
    return {'make': e.get(0x010F), 'model': e.get(0x0110), 'datetime': e.get(0x0132), 'artist': e.get(0x013B), 'gps': bool(g)}
ex_rows = {'source': tags(exif_src)}
act = os.path.join(W, 'a.json'); open(act, 'w').write('[["image.imageSize",{"width":400}]]')
for name, args, dst in [
    ('convert to JPG', [], 'e1.jpg'), ('convert to JPG --metadata none', ['--metadata', 'none'], 'e2.jpg'),
    ('convert to PNG', [], 'e3.png'), ('convert to WebP', ['--quality', '85'], 'e4.webp'), ('convert to TIFF', [], 'e6.tif')]:
    d = os.path.join(W, dst); rc, err = run('convert', exif_src, d, *args)
    try: ex_rows[name] = {'exit': rc, **tags(d)}
    except Exception as e: ex_rows[name] = {'exit': rc, 'error': str(e)}
d = os.path.join(W, 'e5.jpg'); rc, err = run('run', exif_src, '--cmd', 'image.imageSize', '--params', '{"width":400}', '--out', d)
ex_rows['resize then save JPG'] = {'exit': rc, **tags(d)}
R['exif'] = ex_rows

# 3 ICC: Display P3 and Adobe RGB-compatible sources
icc_rows = {}
for prof in ['DisplayP3-v4.icc', 'AdobeCompat-v4.icc']:
    icc = open(os.path.join(iccdir, prof), 'rb').read()
    for sext in ['png', 'jpg']:
        s = os.path.join(W, f'{prof[:-4]}.{sext}'); base = Image.open(os.path.join(kodak, 'kodim03.png')).convert('RGB')
        base.save(s, 'PNG' if sext == 'png' else 'JPEG', icc_profile=icc, **({} if sext == 'png' else {'quality': 100}))
        for dext in ['png', 'jpg', 'webp', 'tif']:
            d = os.path.join(W, f'{prof[:-4]}_{sext}_to.{dext}'); rc, err = run('convert', s, d, *(['--quality', '95'] if dext in ('jpg', 'webp') else []))
            if rc: icc_rows[f'{prof} {sext}->{dext}'] = {'exit': rc, 'err': err}; continue
            out_icc = Image.open(d).info.get('icc_profile')
            icc_rows[f'{prof} {sext}->{dext}'] = {'exit': rc, 'profile_kept': out_icc is not None, 'profile_identical': out_icc == icc, 'psnr_vs_source_pixels': psnr(s, d)}
R['icc'] = icc_rows
json.dump(R, open(outp, 'w'), indent=1)
print(json.dumps({'compression_summary': summ, 'exif': ex_rows, 'icc': icc_rows}, indent=1))
