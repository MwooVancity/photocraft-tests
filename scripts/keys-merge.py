# Merges the headless key run, my screenshot verification and the real-key Chrome run into one results file.
import json, sys
S, out = sys.argv[1], sys.argv[2]
runs = json.load(open(S + '/keys-full/results.json'))
seen = {  # what the screenshot after each key showed (checked by eye on contact sheets 2026-11-28)
 'v': 'Move tool was already active (start state); no change expected', 'm': 'Marquee options (Feather, Style)', 'l': 'Lasso options', 'w': 'Object Finder / Select Subject options',
 'c': 'Crop box and crop options', 'i': 'Eyedropper options (Sample Size) when pressed from the Move tool; while a crop was active it changed the crop preset instead',
 'k': 'Frame tool options (rectangle/ellipse frame)', 'j': 'Spot Healing options (Content-Aware)', 'b': 'Brush options (Mode, Opacity, Flow, Smoothing)', 's': 'Clone Stamp options (Aligned, Sample)',
 'y': 'History Brush ("Paints from the document\'s opening state")', 'e': 'Eraser options', 'g': 'Gradient options', 'o': 'Dodge options (Range, Exposure)', 'p': 'Pen options (Path, Auto Add/Delete)',
 't': 'Type options (font, size)', 'a': 'Path Selection ("Drag to move the selected path")', 'u': 'Shape options (Fill, Stroke, Radius)', 'h': 'Hand options (Fit Screen, Fill Screen)',
 'r': 'Rotate View options (Angle, Reset View)', 'z': 'Zoom options', 'q': 'Quick Mask on (title shows Quick Mask)', 'd': 'colours were already the defaults; no change expected', 'x': 'foreground and background swapped',
 'Ctrl+t': 'Free Transform handles appeared', 'Ctrl+j': 'new layer "Background copy"', 'Shift+Ctrl+j': 'new "Layer 1" (via cut)', 'Ctrl+z': 'last step undone',
 'Shift+F5': 'Fill dialog', 'Shift+F6': 'status bar: "Feather is not available: no selection" (no selection existed)', 'Shift+F7': 'status bar: "Inverse is not available: no selection"',
 'F5': 'Brush Settings panel shown', 'F6': 'Color panel hidden', 'F7': 'Layers panel hidden', 'F8': 'Info panel shown', 'F9': 'History/Actions panel shown',
 'F12': 'status bar: "Revert is not available on the web (no file system)"', 'Ctrl+Alt+p': 'only one document was open, so nothing to close',
}
for r in runs:
    k = r['key'].replace('Ctrl', 'Ctrl').replace('Control', 'Ctrl')
    r['what_we_saw'] = seen.get(r['key'], seen.get(r['key'].replace('Ctrl+', 'Ctrl+'), ''))
    r.pop('screen_changed', None)
res = {'tested': '2026-11-28', 'reference': "Adobe, 'Keyboard shortcuts | Photoshop' PDF on helpx.adobe.com (Windows column)",
       'method_headless': 'PhotoCraft 0.23.1 web editor in Playwright Chromium 148 (keys delivered straight to the page), kodim23.png open; screenshot after each key, read by eye',
       'keys': runs, 'real_browser': json.load(open(out.replace('photoshop-shortcuts', 'reserved-keys')))}
json.dump(res, open(out, 'w'), indent=1)
print(len(runs), 'keys;', sum(1 for r in runs if r['what_we_saw']), 'annotated')
