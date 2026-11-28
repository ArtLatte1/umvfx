# CARRIER 보스 발광 리소스팩(VFX_Glow) 텍스처·모델 생성
# 실행: python3 tools/make_carrier_glow.py   (numpy, Pillow 필요)
# 출력: server/resourcepack/VFX_Glow/assets/umvfx/...
import json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
RP = os.path.join(HERE, '..', 'server', 'resourcepack', 'VFX_Glow')
A = os.path.join(RP, 'assets', 'umvfx')
rng = np.random.default_rng(7)

def grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x + .5) / w * 2 - 1
    v = (y + .5) / h * 2 - 1
    return u, v

def ramp(t, stops):
    # t 0..1 → 색 (stops: [(t, (r,g,b)), ...])
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), np.float32)
    ts = [s[0] for s in stops]
    for c in range(3):
        out[..., c] = np.interp(t, ts, [s[1][c] for s in stops])
    return out

GOLD = [(0, (1, 1, .97)), (.25, (1, .95, .74)), (.55, (1, .83, .4)), (1, (1, .66, .22))]

def to_img(rgb, a):
    a = np.clip(a, 0, 1)
    img = np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1)
    img = (img * 255 + .5).astype(np.uint8)
    img[a < 1 / 255] = 0
    return Image.fromarray(img, 'RGBA')

def save(name, frames, frametime=None):
    p = os.path.join(A, 'textures', 'item', name + '.png')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if len(frames) == 1:
        frames[0].save(p)
    else:
        w, h = frames[0].size
        sheet = Image.new('RGBA', (w, h * len(frames)))
        for i, f in enumerate(frames): sheet.paste(f, (0, i * h))
        sheet.save(p)
        json.dump({'animation': {'frametime': frametime, 'interpolate': True}}, open(p + '.mcmeta', 'w'), indent=2)

def noise1d(n, k):
    # 각도 방향 부드러운 잡음 (k 성분 합)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    s = np.zeros(n)
    for f in range(3, k):
        s += rng.normal() / f ** .7 * np.cos(f * th + rng.uniform(0, 6.3))
    return (s - s.min()) / (s.max() - s.min())

N = 256
u, v = grid(N, N)
r = np.sqrt(u * u + v * v)
th = np.arctan2(v, u)

# 1. halo: 넓게 번지는 금빛 광원 (블룸 느낌: 좁은 가우시안 + 넓은 꼬리)
a = .55 * np.exp(-(r / .22) ** 2) + .45 * np.exp(-(r / .55) ** 2) + .18 * np.exp(-r / .35)
a *= np.clip((1 - r) / .15, 0, 1)
save('carrier_halo', [to_img(ramp(r / .9, GOLD), a)])

# 2. core: 아주 뜨거운 흰 중심
a = np.exp(-(r / .3) ** 2) * np.clip((1 - r) / .2, 0, 1)
save('carrier_core', [to_img(ramp(r / .6, [(0, (1, 1, 1)), (.5, (1, .96, .82)), (1, (1, .8, .4))]), a)])

# 3. god rays: 각도 잡음 기반 방사광, 천천히 회전시켜 씀
tab = noise1d(2048, 40)
idx = ((th + np.pi) / (2 * np.pi) * 2048).astype(int) % 2048
ray = tab[idx] ** 3.5
a = ray * np.exp(-r / .38) * np.clip(r / .12, 0, 1) * np.clip((1 - r) / .2, 0, 1) * 1.4
save('carrier_rays', [to_img(ramp(r, GOLD), a)])

# 4. flare: 가로로 길게 뻗는 렌즈 플레어 (아나모픽 줄)
fu, fv = grid(512, 64)
a = np.exp(-(fv / .12) ** 2) * (np.exp(-(np.abs(fu) / .25) ** 1.2) * .9 + .25 * np.exp(-(np.abs(fu) / .8) ** 2))
a += .5 * np.exp(-(fv / .035) ** 2) * np.exp(-(np.abs(fu) / .5) ** 1.5)
col = ramp(np.abs(fu), [(0, (1, 1, .95)), (.3, (1, .9, .65)), (1, (1, .6, .25))])
save('carrier_flare', [to_img(col, a)])

# 5. ring: 빛 고리, 에너지 줄기가 흐르는 8프레임 애니메이션
frames = []
for f in range(8):
    ph = f / 8 * 2 * np.pi / 5
    flow = .45 + .55 * np.clip(np.cos(5 * th - ph * 5), 0, 1) ** 3
    flow2 = .6 + .4 * np.cos(13 * th + ph * 13 * .6)
    core = np.exp(-((r - .86) / .012) ** 2)
    glow = np.exp(-((r - .86) / .055) ** 2)
    inner = .35 * np.exp(-((r - .7) / .01) ** 2) * (.5 + .5 * np.cos(24 * th - ph * 8))
    a = core * .95 + glow * .8 * flow * flow2 + inner
    t = np.clip(1 - core - .4 * glow * flow, 0, 1) * .9
    frames.append(to_img(ramp(t, GOLD), a))
save('carrier_ring', frames, 2)

# 6. shock: 충격파 앞머리(밝은 테) + 안쪽 잔광
a = np.exp(-((r - .9) / .02) ** 2) + .5 * np.exp(-((r - .86) / .08) ** 2) * (r < .92) + .12 * np.clip(r / .9, 0, 1) ** 4 * (r < .9)
save('carrier_shock', [to_img(ramp(np.clip(1 - np.exp(-((r - .9) / .03) ** 2), 0, 1), GOLD), a)])

# 7. warn: 빛기둥 낙하 예고 원 (점선 테 + 안쪽 엷은 채움)
dash = (np.cos(16 * th) > -.2).astype(np.float32)
a = np.exp(-((r - .9) / .025) ** 2) * dash + .18 * (r < .9) * (.6 + .4 * (r / .9) ** 3) + .6 * np.exp(-((r - .3) / .015) ** 2)
save('carrier_warn', [to_img(ramp(.6 + .4 * r, [(0, (1, .9, .5)), (.7, (1, .6, .15)), (1, (1, .35, .08))]), a)])

# 8. beam: 세로 빛기둥, 위로 흐르는 결 8프레임
bu, bv = grid(64, 256)
streak = rng.random((1, 64)).astype(np.float32)
frames = []
for f in range(8):
    yy = (bv + 1) / 2
    flow = .7 + .3 * np.sin((yy * 6 + f / 8) * 2 * np.pi + streak * 6.28)
    core = np.exp(-(bu / .08) ** 2)
    glow = np.exp(-(bu / .38) ** 2)
    a = (core + .6 * glow * flow) * np.clip(yy / .06, 0, 1) * (.55 + .45 * yy)
    t = np.clip(1 - core * 1.1, 0, 1) * .8
    frames.append(to_img(ramp(t, GOLD), a))
save('carrier_beam', frames, 1)

# 9. 화면 플래시용 폰트 글리프 (흰색, title 색으로 물들임)
fp = os.path.join(A, 'textures', 'font', 'flash.png')
os.makedirs(os.path.dirname(fp), exist_ok=True)
fu, fv = grid(16, 16)
Image.fromarray(np.dstack([np.full((16, 16), 255, np.uint8)] * 3 + [np.full((16, 16), 150, np.uint8)]), 'RGBA').save(fp)
os.makedirs(os.path.join(A, 'font'), exist_ok=True)
json.dump({'providers': [{'type': 'bitmap', 'file': 'umvfx:font/flash.png', 'height': 256, 'ascent': 140, 'chars': ['']}]},
          open(os.path.join(A, 'font', 'flash.json'), 'w'), indent=2)

# 아이템 모델 (양면 판) + 아이템 정의 (1.21.4 item_model)
names = ['halo', 'core', 'rays', 'flare', 'ring', 'shock', 'warn', 'beam']
for n in names:
    md = os.path.join(A, 'models', 'item'); os.makedirs(md, exist_ok=True)
    tx = f'umvfx:item/carrier_{n}'
    json.dump({'textures': {'0': tx, 'particle': tx},
               'elements': [{'from': [0, 0, 8], 'to': [16, 16, 8], 'shade': False,
                             'faces': {'north': {'uv': [16, 0, 0, 16], 'texture': '#0'},
                                       'south': {'uv': [0, 0, 16, 16], 'texture': '#0'}}}]},
              open(os.path.join(md, f'carrier_{n}.json'), 'w'), indent=2)
    idir = os.path.join(A, 'items'); os.makedirs(idir, exist_ok=True)
    json.dump({'model': {'type': 'minecraft:model', 'model': f'umvfx:item/carrier_{n}'}},
              open(os.path.join(idir, f'carrier_{n}.json'), 'w'), indent=2)

json.dump({'pack': {'pack_format': 46, 'description': 'umvfx 발광 연출 (CARRIER)'}},
          open(os.path.join(RP, 'pack.mcmeta'), 'w'), indent=2, ensure_ascii=False)
print('ok', names)
