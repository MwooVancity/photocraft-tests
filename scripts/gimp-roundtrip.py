# GIMP 3 batch: open each PSD, save it back as PSD, log time and layer count. Run via gimp-console --batch-interpreter python-fu-eval.
import os, time, json
from gi.repository import Gimp, Gio
D = './feat/'
OUT = './gimp/'
os.makedirs(OUT, exist_ok=True)
log = []
for f in sorted(os.listdir(D)):
    if not f.endswith('.psd') or f.startswith(('saved-', 'edited-')):
        continue
    row = {'file': f}
    try:
        t = time.time()
        img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path(D + f))
        row['open_s'] = round(time.time() - t, 2)
        def count(items):
            n = 0
            for it in items:
                n += 1
                if it.is_group():
                    n += count(it.get_children())
            return n
        row['layers'] = count(img.get_layers())
        row['text_layers'] = sum(1 for l in img.get_layers() if l.is_text_layer())
        t = time.time()
        Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path(OUT + f), None)
        row['save_s'] = round(time.time() - t, 2)
        img.delete()
    except Exception as e:
        row['error'] = str(e)[:200]
    log.append(row)
open(OUT + 'log.json', 'w').write(json.dumps(log, indent=1))
