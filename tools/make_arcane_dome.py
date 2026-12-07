# 비전 돔 (Arcane Dome) — 바닥 마법진 + 반구 결계 + 빛기둥 + 파편 폭발 · BetterModel 레이어 모델
# 레퍼런스: 사용자가 준 INFERNO 마법 시전 스크린샷 (구성만 참고, 그림은 전부 새로 생성)
# 레이어(본):
#   circle_glow / circle_outer(룬 고리, 시계방향) / circle_inner(육망성, 반시계)
#   pillar(빛기둥) · flare(중심 섬광) · dome(경선 6장 + 위도 고리 2장, 반구 격자) · sparks(위로 튀는 파편 3장) · shock(바닥 충격파 고리)
# 원점 = 바닥 중심 (스킬에서 바닥에 소환, model s=2.5 → 돔 반지름 약 2.5블록)
# 출력: server/plugins/BetterModel/models/vfx_arcane_dome.bbmodel  (애니메이션 play)
# 실행: python3 tools/make_arcane_dome.py   (numpy, Pillow 필요)
import json, uuid, os, io, base64, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circle_lib import e_circle, e_glow   # E 스타일 공용 마법진

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, '..', 'server', 'plugins', 'BetterModel', 'models')
T = 256

WHITE = (1, 1, 1); ICE = (.82, .95, 1); SKY = (.45, .76, 1); BLUE = (.2, .46, 1); DEEP = (.1, .24, .85)
ARC = [(0, WHITE), (.2, ICE), (.5, SKY), (.8, BLUE), (1, DEEP)]
def ramp(t, stops):
    t = np.clip(t, 0, 1); out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3): out[..., c] = np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops])
    return out

def img(rgb, a):
    a = np.clip(a, 0, 1)
    arr = (np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1) * 255 + .5).astype(np.uint8)
    arr[a < 1 / 255] = 0
    return Image.fromarray(arr, 'RGBA')

y_, x_ = np.mgrid[0:T, 0:T].astype(np.float32)
U = (x_ + .5) / T * 2 - 1; V = (y_ + .5) / T * 2 - 1
R = np.hypot(U, V)
PHI = np.arctan2(U, -V)   # 0 = 텍스처 위쪽(=모델 앞 -Z), +는 오른쪽

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def angle_noise(k=30, seed=0):
    r = np.random.default_rng(seed); n = 4096
    th = np.linspace(-np.pi, np.pi, n, endpoint=False)
    s = sum(r.normal() / f ** .8 * np.cos(f * th + r.uniform(0, 6.3)) for f in range(2, k))
    s = (s - s.min()) / (s.max() - s.min())
    return s[((PHI + np.pi) / (2 * np.pi) * n).astype(int) % n]

def data_uri(im):
    b = io.BytesIO(); im.save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()

# ---------------- bbmodel 빌더 (make_carrier_model.py 와 같은 형식) ----------------
UID = lambda: str(uuid.uuid4())
FULL = [0, 0, T, T]

class Model:
    def __init__(self, name):
        self.name, self.elements, self.textures, self.tex_index = name, [], [], {}
    def tex(self, key, im):
        if key not in self.tex_index:
            self.tex_index[key] = len(self.textures)
            self.textures.append({'path': '', 'name': key + '.png', 'folder': '', 'namespace': '', 'id': str(len(self.textures)),
                                  'group': '', 'width': T, 'height': T, 'uv_width': T, 'uv_height': T, 'particle': False,
                                  'use_as_default': False, 'layers_enabled': False, 'sync_to_project': '',
                                  'render_mode': 'emissive', 'render_sides': 'double', 'frame_time': 1,
                                  'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False, 'visible': True,
                                  'internal': True, 'saved': True, 'uuid': UID(), 'relative_path': '', 'source': data_uri(im)})
        return self.tex_index[key]
    def cube(self, name, f, t, faces, origin):
        el = {'name': name, 'box_uv': False, 'rescale': False, 'locked': False, 'render_order': 'default',
              'allow_mirror_modeling': True, 'from': f, 'to': t, 'autouv': 0, 'color': 0, 'origin': origin,
              'faces': {k: ({'uv': FULL, 'texture': faces[k]} if k in faces else {'uv': [0, 0, 0, 0], 'texture': None})
                        for k in ['north', 'east', 'south', 'west', 'up', 'down']},
              'type': 'cube', 'uuid': UID()}
        self.elements.append(el); return el['uuid']
    def plane(self, name, kind, c, w, h, ti):
        cx, cy, cz = c
        if kind == 'xz':   # 수평 (텍스처 위쪽 = -Z 앞)
            return self.cube(name, [cx - w / 2, cy, cz - h / 2], [cx + w / 2, cy, cz + h / 2], {'up': ti, 'down': ti}, c)
        if kind == 'xy':   # 정면을 보는 세로 판
            return self.cube(name, [cx - w / 2, cy - h / 2, cz], [cx + w / 2, cy + h / 2, cz], {'north': ti, 'south': ti}, c)
        if kind == 'yz':   # 옆에서 보는 세로 판 (가로 = Z 방향)
            return self.cube(name, [cx, cy - h / 2, cz - w / 2], [cx, cy + h / 2, cz + w / 2], {'east': ti, 'west': ti}, c)
        raise ValueError(kind)
    def save(self, outliner, animations):
        m = {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': self.name,
             'model_identifier': '', 'visible_box': [1, 1, 0], 'variable_placeholders': '',
             'variable_placeholder_buttons': [], 'timeline_setups': [], 'resolution': {'width': T, 'height': T},
             'elements': self.elements, 'outliner': outliner, 'textures': self.textures, 'animations': animations}
        open(os.path.join(MODELS, self.name + '.bbmodel'), 'w').write(json.dumps(m))
        return self

def group(name, origin, children, rotation=(0, 0, 0)):
    return {'name': name, 'origin': list(origin), 'rotation': list(rotation), 'color': 0, 'uuid': UID(), 'export': True,
            'mirror_uv': False, 'isOpen': True, 'locked': False, 'visibility': True, 'autouv': 0, 'children': children}

def kf(ch, t, x, y, z):
    return {'channel': ch, 'data_points': [{'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3)}], 'uuid': UID(),
            'time': round(t, 3), 'color': -1, 'interpolation': 'linear'}

class Track:
    """본 하나의 키프레임 모음 (같은 본에 animator 를 두 번 만들지 않도록 한 곳에 모음)"""
    def __init__(self): self.keys = {}
    def add(self, g, k): self.keys.setdefault(g['uuid'], (g, []))[1].append(k)
    def anim(self, name, length, loop='once'):
        return {'uuid': UID(), 'name': name, 'loop': loop, 'override': False, 'length': length, 'snapping': 20,
                'selected': False, 'anim_time_update': '', 'blend_weight': '', 'start_delay': '', 'loop_delay': '',
                'animators': {u: {'name': g['name'], 'type': 'bone', 'keyframes': ks} for u, (g, ks) in self.keys.items()}}

def life(tr, g, t0, t_full, t_end, t_gone, s=1.0, s_end=None, sx=None):
    """나타남(0→s) · 유지 · 사라짐(s_end→0). 시작 전엔 0"""
    s_end = s if s_end is None else s_end
    sx = sx or (1, 1, 1)
    if t0 > 0: tr.add(g, kf('scale', 0, 0, 0, 0))
    tr.add(g, kf('scale', t0, 0, 0, 0))
    tr.add(g, kf('scale', t_full, s * sx[0], s * sx[1], s * sx[2]))
    tr.add(g, kf('scale', t_end, s_end * sx[0], s_end * sx[1], s_end * sx[2]))
    tr.add(g, kf('scale', t_gone, 0, 0, 0))


# ---------------- 텍스처 ----------------
S = 1024  # 선 그림은 4배로 그린 뒤 줄여서 부드럽게
def lines_to_img(draw_fn, glow_r=14, glow_k=.85, col_core=.1, col_glow=.6):
    mask = Image.new('L', (S, S), 0); draw_fn(ImageDraw.Draw(mask))
    core = np.asarray(mask.resize((T, T), Image.LANCZOS), np.float32) / 255
    glow = np.asarray(mask.filter(ImageFilter.GaussianBlur(glow_r)).resize((T, T), Image.LANCZOS), np.float32) / 255
    glow = np.clip(glow * 2.2, 0, 1)
    a = np.clip(core + glow * glow_k, 0, 1)
    t = np.where(core > .3, col_core, col_core + (col_glow - col_core) * (1 - core))
    return img(ramp(t, ARC), a)

def P(r, ang):  # 원 좌표 (텍스처 위쪽 = 각도 0)
    return (S / 2 + r * S / 2 * math.sin(ang), S / 2 - r * S / 2 * math.cos(ang))

def ring(d, r, w):
    d.ellipse([S / 2 - r * S / 2, S / 2 - r * S / 2, S / 2 + r * S / 2, S / 2 + r * S / 2], outline=255, width=w)

def draw_outer(d):
    ring(d, .955, 7); ring(d, .875, 5); ring(d, .80, 3)
    r = np.random.default_rng(5)
    n = 28
    for i in range(n):                              # 룬 글자 (고리 사이 띠에 접선 방향으로)
        a0 = i / n * 2 * math.pi
        strokes = r.integers(2, 4)
        for _ in range(strokes):
            pts = []
            for _ in range(r.integers(2, 4)):
                da = r.uniform(-.045, .045); rr = r.uniform(.885, .945)
                pts.append(P(rr, a0 + da))
            d.line(pts, fill=255, width=5)
        if i % 2 == 0: d.ellipse([*[v - 6 for v in P(.84, a0 + math.pi / n)], *[v + 6 for v in P(.84, a0 + math.pi / n)]], fill=255)
    for i in range(72):                             # 눈금
        a = i / 72 * 2 * math.pi
        d.line([P(.80, a), P(.80 - (.035 if i % 6 == 0 else .015), a)], fill=255, width=3)

def draw_inner(d):
    ring(d, .70, 6); ring(d, .36, 4); ring(d, .14, 4)
    for k in range(2):                              # 육망성
        pts = [P(.70, k * math.pi / 3 + j * 2 * math.pi / 3) for j in range(3)]
        d.line(pts + [pts[0]], fill=255, width=5)
    for j in range(6):                              # 꼭짓점 작은 원 + 안쪽 선
        a = j * math.pi / 3
        c = P(.70, a); d.ellipse([c[0] - 14, c[1] - 14, c[0] + 14, c[1] + 14], outline=255, width=4)
        d.line([P(.36, a + math.pi / 6), P(.14, a + math.pi / 6)], fill=255, width=3)
    for j in range(12):
        a = j * math.pi / 6
        d.line([P(.36, a), P(.42, a)], fill=255, width=3)

def circle_glow():
    R = np.hypot(U, V)
    a = (np.exp(-((R - .9) / .12) ** 2) * .55 + np.exp(-((R - .7) / .1) ** 2) * .35 + np.exp(-(R / .25) ** 2) * .4) * (R < 1)
    return img(ramp(.45 + .4 * R, ARC), a * .8)

def ring_tex(width=.03, soft=.12):
    R = np.hypot(U, V)
    a = np.exp(-((R - .9) / width) ** 2) + .5 * np.exp(-((R - .86) / soft) ** 2) * (R < .9)
    return img(ramp(.1 + .6 * np.clip(np.abs(R - .9) / .2, 0, 1), ARC), np.clip(a, 0, 1) * (R < 1))

def dome_meridian():
    # 32x16 판에 붙는 반원 (바닥 = 텍스처 아래쪽 가운데). 테두리 밝고 안쪽은 바깥으로 갈수록 진해지는 얇은 막
    Rd = np.hypot(U, (1 - V) / 2)
    inside = Rd < .97
    rim = np.exp(-((Rd - .95) / .018) ** 2)
    film = inside * (.04 + .22 * np.clip(Rd, 0, 1) ** 6)
    a = np.clip(rim + film, 0, 1)
    return img(ramp(np.where(rim > .3, .1, .55), ARC), a)

def hot_glow():
    R = np.hypot(U, V)
    a = np.exp(-(R / .28) ** 2) + .45 * np.exp(-(R / .65) ** 2) * smooth(1, .8, R)
    return img(ramp(R * 1.1, ARC), np.clip(a, 0, 1))

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def beam():
    h = (1 - V) / 2   # 0 바닥 ~ 1 위
    a = (np.exp(-(U / .1) ** 2) + .5 * np.exp(-(U / .35) ** 2)) * smooth(1, .55, h) * smooth(0, .05, h)
    return img(ramp(np.abs(U) * 2, ARC), np.clip(a, 0, 1))

def sparks(seed):
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    bx, by = S / 2, S * .98
    for _ in range(46):
        ang = r.normal(0, .55); ang = max(-1.25, min(1.25, ang))
        d0 = r.uniform(.15, .75); d1 = d0 + r.uniform(.05, .18)
        p0 = (bx + math.sin(ang) * d0 * S * .5, by - math.cos(ang) * d0 * S * .95)
        p1 = (bx + math.sin(ang) * d1 * S * .5, by - math.cos(ang) * d1 * S * .95)
        d.line([p0, p1], fill=255, width=int(r.integers(3, 7)))
        if r.random() < .5:
            q = (bx + math.sin(ang) * (d1 + .06) * S * .5, by - math.cos(ang) * (d1 + .06) * S * .95)
            d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=255)
    core = np.asarray(im.resize((T, T), Image.LANCZOS), np.float32) / 255
    glow = np.clip(np.asarray(im.filter(ImageFilter.GaussianBlur(10)).resize((T, T), Image.LANCZOS), np.float32) / 255 * 2, 0, 1)
    return img(ramp(.05 + .55 * (1 - core), ARC), np.clip(core + glow * .7, 0, 1))

# ---------------- 조립 ----------------
def spin(tr, g, deg_per_s, t0, t1, step=.25):
    t = t0
    while t <= t1 + 1e-6:
        tr.add(g, kf('rotation', t, 0, deg_per_s * (t - t0), 0)); t += step

os.makedirs(MODELS, exist_ok=True)
m, tr = Model('vfx_arcane_dome'), Track()
O = [0, 0, 0]
LEN = 1.8

# 1. 바닥 마법진 (글로우 · 바깥 룬 고리 · 안쪽 육망성) — 0~0.25 펼쳐짐, 1.4까지 유지, 1.7 사라짐
# 3서클 · E 스타일: 바깥 = 3서클 마법진(시계방향), 안쪽 = 작은 1서클 고리(반시계), 아래 = 같은 모양 빛 판
cg = group('circle_glow', O, [m.plane('circle_glow', 'xz', [0, .1, 0], 32, 32, m.tex('circle_glow', e_glow(3, 5.8, seed=1, palette='arcane')))])
co = group('circle_outer', O, [m.plane('circle_outer', 'xz', [0, .2, 0], 32, 32, m.tex('circle_outer', e_circle(3, 5.8, seed=1, palette='arcane')))])
ci = group('circle_inner', O, [m.plane('circle_inner', 'xz', [0, .3, 0], 13, 13, m.tex('circle_inner', e_circle(1, 2.4, seed=4, palette='arcane')))])
for g, sp, sc in ((cg, 0, 1.15), (co, 60, 1.15), (ci, -90, 1.15)):
    life(tr, g, 0, .25, 1.4, 1.7, s=sc, s_end=sc * 1.05)
    if sp: spin(tr, g, sp, 0, LEN)

# 2. 빛기둥 + 중심 섬광 (0.3초에 터짐)
bt = m.tex('beam', beam())
pillar = group('pillar', O, [group(f'pillar_v{i}', O, [m.plane(f'pillar_{i}', 'xy', [0, 16, 0], 8, 32, bt)], rotation=(0, a, 0)) for i, a in enumerate((0, 60, 120))])
life(tr, pillar, .28, .34, .55, .8, s=1, sx=(1, 2.4, 1))
ht = m.tex('hot', hot_glow())
fc = [0, 4, 0]
flare = group('flare', fc, [group(f'flare_v{i}', fc, [m.plane(f'flare_{i}', 'xy', fc, 24, 24, ht)], rotation=(0, a, 0)) for i, a in enumerate((0, 45, 90, 135))]
              + [m.plane('flare_flat', 'xz', fc, 24, 24, ht)])
life(tr, flare, .3, .36, .5, .85, s=1.5, s_end=.6)

# 3. 반구 결계 — 경선 6장 + 위도 고리 2장, 0.34~0.5 부풀고 1.3까지 유지
mt = m.tex('dome_meridian', dome_meridian())
rt = m.tex('dome_ring', ring_tex(.025, .1))
mer = [group(f'dome_m{i}', O, [m.plane(f'dome_m{i}', 'xy', [0, 8, 0], 32, 16, mt)], rotation=(0, i * 30, 0)) for i in range(6)]
lat = [m.plane('dome_lat1', 'xz', [0, 8, 0], 29.6, 29.6, rt), m.plane('dome_lat2', 'xz', [0, 13, 0], 19.6, 19.6, rt)]
dome_spin = group('dome_spin', O, mer + lat)
spin(tr, dome_spin, 25, .34, LEN)
dome = group('dome', O, [dome_spin])
tr.add(dome, kf('scale', 0, 0, 0, 0)); tr.add(dome, kf('scale', .33, 0, 0, 0)); tr.add(dome, kf('scale', .36, .35, .35, .35))
tr.add(dome, kf('scale', .42, .85, .85, .85)); tr.add(dome, kf('scale', .5, 1.04, 1.04, 1.04)); tr.add(dome, kf('scale', .58, 1, 1, 1))
tr.add(dome, kf('scale', 1.3, 1.03, 1.03, 1.03)); tr.add(dome, kf('scale', 1.42, 1.12, .9, 1.12)); tr.add(dome, kf('scale', 1.55, 0, 0, 0))

# 4. 파편 폭발 — 위로 튀는 빛 조각 3장 (서로 다른 모양)
sp_groups = []
for i, a in enumerate((0, 60, 120)):
    sp_groups.append(group(f'sparks_v{i}', O, [m.plane(f'sparks_{i}', 'xy', [0, 16, 0], 32, 32, m.tex(f'sparks_{i}', sparks(10 + i)))], rotation=(0, a, 0)))
sparks_g = group('sparks', O, sp_groups)
tr.add(sparks_g, kf('scale', 0, 0, 0, 0)); tr.add(sparks_g, kf('scale', .33, 0, 0, 0)); tr.add(sparks_g, kf('scale', .36, .35, .3, .35))
tr.add(sparks_g, kf('scale', .6, 1.05, 1.0, 1.05)); tr.add(sparks_g, kf('scale', .85, 1.25, 1.15, 1.25)); tr.add(sparks_g, kf('scale', 1.0, 0, 0, 0))

# 5. 바닥 충격파 고리
shock = group('shock', O, [m.plane('shock', 'xz', [0, .4, 0], 32, 32, m.tex('shock', ring_tex(.035, .14)))])
tr.add(shock, kf('scale', 0, 0, 0, 0)); tr.add(shock, kf('scale', .34, 0, 0, 0)); tr.add(shock, kf('scale', .36, .3, 1, .3))
tr.add(shock, kf('scale', .7, 1.9, 1, 1.9)); tr.add(shock, kf('scale', .82, 0, 0, 0))

m.save([group('root', O, [cg, co, ci, pillar, flare, dome, sparks_g, shock])], [tr.anim('play', LEN)])
print(f'{m.name}: {len(m.elements)} layers, {len(m.textures)} textures')

# 미리보기 (텍스처 시트)
if os.environ.get('PREVIEW'):
    sheet = Image.new('RGBA', (T * 5, T * 2), (20, 28, 40, 255))
    for i, t in enumerate(m.textures):
        b = base64.b64decode(t['source'].split(',')[1]); im = Image.open(io.BytesIO(b))
        sheet.alpha_composite(im, ((i % 5) * T, (i // 5) * T))
    sheet.save(os.environ['PREVIEW'])
