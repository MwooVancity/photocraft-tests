# Writes a large layered PSD (noise layers, so it does not compress) for the PhotoCraft large-file test.
# usage: python make-big-psd.py <out.psd> <width> <height> <layers>
import sys, numpy as np
from PIL import Image
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer

out, w, h, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
psd = PSDImage.new('RGB', (w, h))
rng = np.random.default_rng(1)
for i in range(n):
    arr = rng.integers(0, 256, (h, w, 3), dtype=np.uint8)
    psd.append(PixelLayer.frompil(Image.fromarray(arr), psd, f'noise {i}'))
psd.save(out)
import os; print(out, os.path.getsize(out) // 1_000_000, 'MB')
