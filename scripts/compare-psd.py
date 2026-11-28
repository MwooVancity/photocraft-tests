# Compares each original PSD with PhotoCraft's saved copy: layer tree, kinds, text, effects, masks, size, mode, depth.
import sys, json, os
from psd_tools import PSDImage
d = sys.argv[1]
def walk(g, out, depth=0):
    for l in g:
        info = {'name': l.name, 'kind': l.kind, 'depth': depth, 'visible': l.visible,
                'mask': l.has_mask(), 'vmask': l.has_vector_mask(), 'effects': len(l.effects) if l.has_effects() else 0,
                'clip': bool(getattr(l, 'clipping', False) or getattr(l, 'clipping_layer', False)), 'blend': str(l.blend_mode).split('.')[-1]}
        if l.kind == 'type':
            try: info['text'] = l.text[:30]
            except Exception: pass
        out.append(info)
        if l.is_group(): walk(l, out, depth + 1)
    return out
res = {}
for f in sorted(os.listdir(d)):
    if not f.endswith('.psd') or f.startswith('saved-'): continue
    s = os.path.join(d, 'saved-' + f)
    row = {}
    for tag, p in (('orig', os.path.join(d, f)), ('saved', s)):
        try:
            psd = PSDImage.open(p)
            row[tag] = {'size': psd.size, 'mode': str(psd.color_mode).split('.')[-1], 'bits': psd.depth, 'layers': walk(psd, [])}
        except Exception as e:
            row[tag] = {'error': str(e)[:120]}
    res[f] = row
    o, v = row['orig'], row['saved']
    def kinds(x): return sorted(l['kind'] for l in x.get('layers', []))
    def count(x, k): return sum(1 for l in x.get('layers', []) if l[k])
    print(f"{f}: size {o.get('size')}->{v.get('size')} mode {o.get('mode')}/{o.get('bits')}->{v.get('mode')}/{v.get('bits')} | kinds {kinds(o)} -> {kinds(v)} | masks {count(o,'mask')}->{count(v,'mask')} vmasks {count(o,'vmask')}->{count(v,'vmask')} effects {sum(l['effects'] for l in o.get('layers',[]))}->{sum(l['effects'] for l in v.get('layers',[]))} clip {count(o,'clip')}->{count(v,'clip')}" + (f" ERR {v.get('error')}" if 'error' in v else ''))
json.dump(res, open(os.path.join(d, 'compare.json'), 'w'), indent=1, default=str)
