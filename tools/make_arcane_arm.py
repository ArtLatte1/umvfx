# 1인칭 시전 팔 아이템 모델 생성 → server/resourcepack/VFX_Glow/assets/umvfx/...
#   umvfx:arcane_arm  (UmvfxCaster 플러그인의 시전 아이템)
#   - 평소: 어두운 팔 + 희미한 팔찌 자국
#   - 우클릭을 누르는 동안(use_duration): 팔찌 2개가 손목부터 차례로 감기고, 손바닥 앞 마법진이 펼쳐짐 (0~32틱, 9단계)
#   - 마법진 텍스처는 애니메이션 텍스처(.mcmeta)로 계속 회전
# 실행: python3 tools/make_arcane_arm.py   (numpy, Pillow 필요). make_carrier_model.py 다음에 실행 (VFX_Glow 덮어쓰지 않음)
import json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, '..', 'server', 'resourcepack', 'VFX_Glow', 'assets', 'umvfx')
TX = os.path.join(A, 'textures', 'item')
MD = os.path.join(A, 'models', 'item')
IT = os.path.join(A, 'items')
for d in (TX, MD, IT): os.makedirs(d, exist_ok=True)

FRAMES = 9          # 충전 단계 수
STEP = 4            # 단계당 틱 → 0,4,...,32틱 (플러그인 full-charge-ticks 32와 맞춤)
rng = np.random.default_rng(3)

def save(name, arr, anim=None):
    Image.fromarray(np.clip(arr * 255 + .5, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(TX, name + '.png'))
    if anim: json.dump({'animation': anim}, open(os.path.join(TX, name + '.png.mcmeta'), 'w'), indent=2)

GLOW = np.array([.82, .98, 1.0])   # 흰 시안
CORE = np.array([1.0, 1.0, 1.0])

# ---------- 팔(어두운 장갑·소매) ----------
y, x = np.mgrid[0:16, 0:16]
n = rng.random((16, 16)) * .05
arm = np.zeros((16, 16, 4)); arm[..., 0] = .09 + n; arm[..., 1] = .10 + n; arm[..., 2] = .13 + n; arm[..., 3] = 1
arm[(x == 0) | (x == 15), :3] *= .7
save('arcane_arm_skin', arm)

# ---------- 룬 띠 (팔찌): 4면 × 9단계, 손목부터 감기듯 드러남 ----------
def rune_strip(w, h, seed):
    r = np.random.default_rng(seed)
    a = np.zeros((h, w))
    a[0, :] = a[-1, :] = 1                              # 위아래 테두리 선
    x0 = 1
    while x0 < w - 4:                                    # 창작 룬: 세로획 + 사선/가로 획
        gw = r.integers(3, 5)
        a[3:h - 3, x0] = 1
        k = r.integers(0, 4)
        if k == 0: a[3, x0:x0 + gw] = 1
        if k == 1: a[h // 2, x0:x0 + gw] = 1
        if k == 2:
            for i in range(gw): a[3 + i, x0 + i] = 1
        if k == 3:
            for i in range(gw): a[h - 4 - i, x0 + i] = 1
        x0 += gw + 2
    return a

BAND_W, BAND_H = 64, 16
strips = [rune_strip(BAND_W, BAND_H, s) for s in range(4)]

def band_texture(progress, ghost):
    # 4행(위·동·아래·서) × 64열. progress 0~1 만큼 둘레를 따라 드러남
    tex = np.zeros((BAND_H * 4, BAND_W, 4))
    for side in range(4):
        cols = (side + (np.arange(BAND_W) + .5) / BAND_W) / 4      # 둘레 위치 0~1
        shown = cols <= progress
        edge = np.clip(1 - np.abs(cols - progress) * 40, 0, 1)        # 감기는 끝부분 반짝
        s = strips[side]
        alpha = np.where(shown[None, :], s * .95 + .25, s * ghost)
        alpha = np.maximum(alpha, edge[None, :] * .9)
        glow = np.where(shown[None, :], .35, 0) * np.exp(-((np.arange(BAND_H)[:, None] - 7.5) / 6) ** 2)
        alpha = np.clip(alpha + glow, 0, 1)
        col = GLOW[None, None, :] * (1 - s[..., None] * .2) + CORE * s[..., None] * .2
        t = tex[side * BAND_H:(side + 1) * BAND_H]
        t[..., :3] = col; t[..., 3] = alpha
    return tex

# ---------- 손바닥 앞 마법진 (회전 애니메이션 8프레임) ----------
def circle_frames(N=128, frames=8):
    yy, xx = np.mgrid[0:N, 0:N]
    u = (xx + .5) / N * 2 - 1; v = (yy + .5) / N * 2 - 1
    r = np.hypot(u, v); out = []
    for f in range(frames):
        th = np.arctan2(v, u) + f / frames * (2 * np.pi / 12)      # 12분의 1바퀴씩 → 이어 붙이면 계속 회전
        a = np.zeros((N, N))
        a += np.exp(-((r - .95) / .012) ** 2) + np.exp(-((r - .78) / .01) ** 2)
        runes = (np.cos(th * 48) > .55) & (r > .81) & (r < .92) & (np.cos(th * 6) > -.85)
        a += runes * .9
        for k in range(6):                                          # 육각별
            ang = th - k * np.pi / 3
            d = np.abs(r * np.cos(ang) - .39)
            a += np.exp(-(d / .012) ** 2) * (r < .79)
        a += np.exp(-((r - .25) / .01) ** 2) + .35 * np.exp(-(r / .2) ** 2)
        a = np.clip(a, 0, 1) * (r < 1)
        img = np.zeros((N, N, 4)); img[..., :3] = GLOW * (1 - a[..., None] * .3) + CORE * a[..., None] * .3; img[..., 3] = a
        out.append(img)
    return np.concatenate(out, 0)

save('arcane_arm_circle', circle_frames(), {'frametime': 2, 'interpolate': True})

# ---------- 모델 ----------
def face(tex, uv, light=False):
    return {'texture': tex, 'uv': uv, **({'tintindex': -1} if False else {})}

def box(f, t, faces, light=0):
    e = {'from': f, 'to': t, 'faces': faces, 'shade': False}
    if light: e['light_emission'] = light
    return e

SKIN = '#skin'
ALL6 = lambda tex, uv=[0, 0, 16, 16]: {k: {'texture': tex, 'uv': uv} for k in ['north', 'south', 'east', 'west', 'up', 'down']}

def arm_elements():
    els = [box([6.5, 6.5, 4], [9.5, 9.5, 31], ALL6(SKIN))]                 # 팔뚝 (z+ = 카메라 쪽)
    els.append(box([5.6, 6.8, 0.5], [10.4, 9.2, 4.5], ALL6(SKIN)))          # 손바닥
    for i, xx in enumerate([5.7, 6.95, 8.2, 9.45]):                         # 손가락 4개 (펼침)
        els.append(box([xx, 7.3, -4.5 + abs(i - 1.5) * .6], [xx + .9, 8.6, 0.7], ALL6(SKIN)))
    els.append(box([10.2, 7.1, 1.5], [11.2, 8.3, 4], ALL6(SKIN)))           # 엄지
    return els

def bracelet(z0, z1, pad, tex):
    lo, hi = 6.5 - pad, 9.5 + pad
    rows = {'up': 0, 'east': 1, 'down': 2, 'west': 3}
    faces = {k: {'texture': tex, 'uv': [0, r * 4, 16, r * 4 + 4]} for k, r in rows.items()}
    return box([lo, lo, z0], [hi, hi, z1], faces, light=15)

DISPLAY = {
    # 1인칭: 화면 오른쪽 아래에서 앞으로 뻗은 팔 (위치가 어긋나면 이 값만 조정)
    'firstperson_righthand': {'rotation': [-4, 12, 0], 'translation': [-3, -1.5, -3], 'scale': [0.9, 0.9, 0.9]},
    'firstperson_lefthand': {'rotation': [-4, -12, 0], 'translation': [-3, -1.5, -3], 'scale': [0.9, 0.9, 0.9]},
    # 3인칭·바닥·액자: 작게
    'thirdperson_righthand': {'rotation': [0, 0, 0], 'translation': [0, 2, 1], 'scale': [0.3, 0.3, 0.3]},
    'thirdperson_lefthand': {'rotation': [0, 0, 0], 'translation': [0, 2, 1], 'scale': [0.3, 0.3, 0.3]},
    'ground': {'rotation': [0, 0, 0], 'translation': [0, 2, 0], 'scale': [0.3, 0.3, 0.3]},
    'gui': {'rotation': [25, 135, 0], 'translation': [0, 0, 0], 'scale': [0.5, 0.5, 0.5]},
    'fixed': {'rotation': [0, 180, 0], 'translation': [0, 0, 0], 'scale': [0.5, 0.5, 0.5]},
}

entries = []
for k in range(FRAMES):
    p = k / (FRAMES - 1)
    p1, p2 = min(1, p * 2), max(0, p * 2 - 1)             # 손목 팔찌 먼저, 다음 팔찌가 이어서
    save(f'arcane_arm_band_{k}', np.concatenate([band_texture(p1, .18), band_texture(p2, .12)], 0))
    textures = {'skin': 'umvfx:item/arcane_arm_skin', 'band': f'umvfx:item/arcane_arm_band_{k}',
                'circle': 'umvfx:item/arcane_arm_circle', 'particle': 'umvfx:item/arcane_arm_skin'}
    els = arm_elements()
    # 팔찌 텍스처는 위 절반(0~8행 범위 uv 0~8)=손목 팔찌, 아래 절반=두 번째 팔찌
    b1 = bracelet(6.0, 9.0, .35, '#band'); b2 = bracelet(13.0, 15.5, .55, '#band')
    for f in b1['faces'].values(): f['uv'] = [f['uv'][0], f['uv'][1] / 2, f['uv'][2], f['uv'][3] / 2]
    for f in b2['faces'].values(): f['uv'] = [f['uv'][0], f['uv'][1] / 2 + 8, f['uv'][2], f['uv'][3] / 2 + 8]
    els += [b1, b2]
    if k >= 2:                                             # 마법진: 3단계부터 펼쳐짐
        s = 1.5 + 6.5 * min(1, (k - 2) / (FRAMES - 3))
        els.append(box([8 - s, 8 - s, -7.5], [8 + s, 8 + s, -7.5],
                       {'north': {'texture': '#circle', 'uv': [0, 0, 16, 16]}, 'south': {'texture': '#circle', 'uv': [0, 0, 16, 16]}}, light=15))
    json.dump({'textures': textures, 'elements': els, 'display': DISPLAY, 'gui_light': 'front'},
              open(os.path.join(MD, f'arcane_arm_{k}.json'), 'w'), indent=1)
    entries.append({'threshold': k * STEP, 'model': {'type': 'minecraft:model', 'model': f'umvfx:item/arcane_arm_{k}'}})

json.dump({'model': {
    'type': 'minecraft:condition', 'property': 'minecraft:using_item',
    'on_false': {'type': 'minecraft:model', 'model': 'umvfx:item/arcane_arm_0'},
    'on_true': {'type': 'minecraft:range_dispatch', 'property': 'minecraft:use_duration',
                'entries': entries, 'fallback': {'type': 'minecraft:model', 'model': 'umvfx:item/arcane_arm_0'}}}},
    open(os.path.join(IT, 'arcane_arm.json'), 'w'), indent=1)
print('arcane_arm:', FRAMES, 'frames')
