# UMVFX Atmosphere: glowing sun texture (soft disc + warm halo). Vanilla sun disc spans ~56% of its quad; this one is ~26% (smaller sun)
# here the disc is ~44% so the halo fits inside the same quad. Additive blending in-game makes the halo glow.
# 실행: python3 tools/make_atmosphere_sun.py
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'server', 'resourcepack', 'UMVFX_Atmosphere', 'assets', 'minecraft',
                   'textures', 'environment', 'sun.png')
N = 128
y, x = np.mgrid[0:N, 0:N]
r = np.hypot(x - (N - 1) / 2, y - (N - 1) / 2) / N          # 0 at centre, 0.5 at edge
disc = np.clip((0.13 - r) / 0.012, 0, 1)
halo = 0.45 * np.exp(-np.maximum(r - 0.12, 0) / 0.06) * np.clip((0.5 - r) / 0.12, 0, 1)
a = np.clip(disc + halo * (1 - disc), 0, 1)
core = np.array([1.0, 0.98, 0.90])
warm = np.array([1.0, 0.80, 0.52])
rgb = disc[..., None] * core + (1 - disc[..., None]) * warm
img = np.dstack([rgb * 255, a * 255]).clip(0, 255).astype(np.uint8)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
Image.fromarray(img, 'RGBA').save(OUT)
print('sun ok', OUT)
