# 검우 (Sword Rain) — 시전자 발밑 대형 룬 마법진 + 떠 있는 룬 고리 + 룬 고리를 두른 수정 검이 사선으로 쏟아짐 + 거대 수정 기둥 2개
# 레퍼런스: 사용자가 준 애니메이션 장면 (구성만 참고, 그림은 전부 새로 생성)
# 레이어(본): circle_glow / circle_outer(룬 띠 2겹) / circle_inner · float_ring0~3(가장자리에 기울어 떠 있는 룬 고리)
#            sword_i(기울임 고정) > fall_i(로컬 Y축으로 떨어짐: 칼날 판 2장 + 룬 고리) · pillar_a/b(거대 수정 기둥)
# 원점 = 시전자 발밑 중심. 스킬에서 시전자 위치에 소환, model s=2 (1px = 0.125블록)
# 출력: server/plugins/BetterModel/models/vfx_sword_rain.bbmodel  (애니메이션 play)
# 실행: python3 tools/make_sword_rain.py   (numpy, Pillow 필요)
import json, uuid, os, io, base64, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, '..', 'server', 'plugins', 'BetterModel', 'models')
T = 256

WHITE = (1, 1, 1); ICE = (.82, .98, 1); CYAN = (.45, .92, 1); TEAL = (.22, .72, .95); BLUE = (.12, .42, .85)
CRYS = [(0, WHITE), (.25, ICE), (.55, CYAN), (.8, TEAL), (1, BLUE)]
def ramp(t, stops):
    t = np.clip(t, 0, 1); out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3): out[..., c] = np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops])
    return out
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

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
S = 1024
rng = np.random.default_rng(21)

def finish(mask, glow_r=12, k=.8, base=.12):
    core = np.asarray(mask.resize((T, T), Image.LANCZOS), np.float32) / 255
    glow = np.clip(np.asarray(mask.filter(ImageFilter.GaussianBlur(glow_r)).resize((T, T), Image.LANCZOS), np.float32) / 255 * 2.2, 0, 1)
    return img(ramp(np.where(core > .3, base, base + .5 * (1 - core)), CRYS), np.clip(core + glow * k, 0, 1))

def P(r, ang): return (S / 2 + r * S / 2 * math.sin(ang), S / 2 - r * S / 2 * math.cos(ang))
def ring(d, r, w): d.ellipse([S / 2 - r * S / 2, S / 2 - r * S / 2, S / 2 + r * S / 2, S / 2 + r * S / 2], outline=255, width=w)

def glyph_band(d, r0, r1, n, seed, w=5):
    """두 반지름 사이 띠에 접선 방향 룬 글자 n개"""
    r = np.random.default_rng(seed)
    for i in range(n):
        a0 = i / n * 2 * math.pi; span = math.pi / n * .8
        for _ in range(r.integers(2, 4)):
            pts = [P(r.uniform(r0, r1), a0 + r.uniform(-span, span)) for _ in range(r.integers(2, 4))]
            d.line(pts, fill=255, width=w)

def circle_outer():
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    for rr, w in ((.97, 6), (.90, 4), (.80, 4), (.72, 6)): ring(d, rr, w)
    glyph_band(d, .912, .958, 40, 1); glyph_band(d, .735, .785, 30, 2)
    return finish(m)

def circle_inner():
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    for rr, w in ((.60, 5), (.52, 3), (.30, 4)): ring(d, rr, w)
    glyph_band(d, .53, .59, 22, 3, 4)
    for k in range(5):                                   # 오각 별
        a, b = k * 2 * math.pi / 5, (k + 2) * 2 * math.pi / 5
        d.line([P(.52, a), P(.52, b)], fill=255, width=4)
    for k in range(10): d.line([P(.30, k * math.pi / 5), P(.36, k * math.pi / 5)], fill=255, width=3)
    return finish(m)

def circle_glow():
    R = np.hypot(U, V)
    a = (np.exp(-((R - .93) / .1) ** 2) * .5 + np.exp(-((R - .76) / .08) ** 2) * .35 + .12 * (R < .95)) * (R < 1)
    return img(ramp(.45 + .4 * R, CRYS), a * .8)

def rune_ring(seed):
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    ring(d, .96, 6); ring(d, .80, 5); glyph_band(d, .825, .935, 18, seed, 6)
    return finish(m, glow_r=10, k=.6)

def crystal(kind):
    """칼(sword): 8x32 판용 (가로 1 : 세로 4). 아래 = 칼끝. 기둥(pillar): 끝이 뾰족한 거대 수정."""
    h = (1 - V) / 2                                   # 0 아래(칼끝) ~ 1 위
    x = np.abs(U)
    if kind == 'sword':
        blade = (h < .7) & (x < .42 * smooth(0, .14, h) + .03)            # 칼날 (끝은 뾰족)
        guard = (h > .7) & (h < .76) & (x < .98)
        grip = (h >= .76) & (h < .95) & (x < .16)
        pommel = (np.hypot(U / 4, (h - .96) * 1) < .035)
        shape = blade | guard | grip | pommel
        edge = np.where(blade, np.clip(1 - x / (.42 * smooth(0, .14, h) + .03), 0, 1), .5)
    else:
        shape = (x < .9 * smooth(0, .2, h)) & (h < .985)
        edge = np.clip(1 - x / (.9 * smooth(0, .2, h) + 1e-3), 0, 1)
    # 반짝이는 결정 알갱이 (칸 단위 노이즈)
    cells = rng.random((64, 16)); cells = np.kron(cells, np.ones((4, 16)))[:T, :T]
    sparkle = np.where(cells > .82, 1.0, .55 + .3 * cells)
    soft = np.asarray(Image.fromarray((shape * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), np.float32) / 255
    a = np.clip(shape * (.55 + .45 * sparkle) + soft * .55, 0, 1)
    t = np.where(shape, .45 - .4 * edge * sparkle, .6)
    return img(ramp(t, CRYS), a)

def hot_glow():
    R = np.hypot(U, V)
    a = np.exp(-(R / .26) ** 2) + .45 * np.exp(-(R / .62) ** 2) * smooth(1, .8, R)
    return img(ramp(R * 1.1, CRYS), np.clip(a, 0, 1))

# ---------------- 조립 ----------------
def spin(tr, g, axis, deg_per_s, t0, t1, step=.25):
    t = t0
    while t <= t1 + 1e-6:
        a = deg_per_s * (t - t0)
        tr.add(g, kf('rotation', t, *(a if ax == axis else 0 for ax in 'xyz'))); t += step

os.makedirs(MODELS, exist_ok=True)
m, tr = Model('vfx_sword_rain'), Track()
O = [0, 0, 0]
LEN = 3.2
TILT = (0, 0, -28)          # 모든 검이 같은 사선 방향으로 떨어짐 (위 → 아래로 기울어진 축)

# 1. 바닥 대형 룬 마법진
cg = group('circle_glow', O, [m.plane('circle_glow', 'xz', [0, .1, 0], 32, 32, m.tex('circle_glow', circle_glow()))])
co = group('circle_outer', O, [m.plane('circle_outer', 'xz', [0, .2, 0], 32, 32, m.tex('circle_outer', circle_outer()))])
ci = group('circle_inner', O, [m.plane('circle_inner', 'xz', [0, .3, 0], 32, 32, m.tex('circle_inner', circle_inner()))])
for g, sp, sc in ((cg, 0, 2.3), (co, 25, 2.2), (ci, -40, 2.2)):
    life(tr, g, 0, .4, 2.7, 3.1, s=sc, s_end=sc * 1.04)
    if sp: spin(tr, g, 'y', sp, 0, LEN)

# 2. 가장자리에 기울어 떠 있는 룬 고리 4개
rrt = [m.tex('rune_ring_a', rune_ring(5)), m.tex('rune_ring_b', rune_ring(6))]
floats = []
for i, (ang, tilt, size, y) in enumerate(((40, 70, 16, 6), (150, 60, 12, 4), (230, 75, 18, 7), (320, 65, 10, 3))):
    c = [30 * math.sin(math.radians(ang)), y, -30 * math.cos(math.radians(ang))]
    inner = group(f'float_ring{i}_spin', c, [m.plane(f'float_ring{i}', 'xz', c, size, size, rrt[i % 2])])
    spin(tr, inner, 'y', 60 if i % 2 else -50, .3, LEN)
    life(tr, inner, .3 + i * .08, .6 + i * .08, 2.6, 3.0, s=1.0)
    floats.append(group(f'float_ring{i}', c, [inner], rotation=(tilt, ang, 0)))

# 3. 쏟아지는 수정 검 (룬 고리 두름)
st = m.tex('sword', crystal('sword'))
swords = []
N = 16
for i in range(N):
    while True:
        px, pz = rng.uniform(-30, 30), rng.uniform(-30, 30)
        if 9 < math.hypot(px, pz) < 31: break
    t0 = .45 + i * .09 + rng.uniform(0, .05)
    sc = rng.uniform(.5, .75)
    P0 = [px, 0, pz]
    blade_a = m.plane(f'sword{i}_a', 'xy', [px, 16, pz], 8, 32, st)
    blade_b = group(f'sword{i}_b', P0, [m.plane(f'sword{i}_b', 'xy', [px, 16, pz], 8, 32, st)], rotation=(0, 90, 0))
    rc = [px, 9, pz]
    ring_g = group(f'sword{i}_ring', rc, [m.plane(f'sword{i}_ring', 'xz', rc, 13, 13, rrt[i % 2])])
    spin(tr, ring_g, 'y', 240 if i % 2 else -240, t0, min(LEN, t0 + 1.2))
    fall = group(f'fall{i}', P0, [blade_a, blade_b, ring_g])
    L = 70
    tr.add(fall, kf('position', 0, 0, L, 0)); tr.add(fall, kf('position', t0, 0, L, 0)); tr.add(fall, kf('position', t0 + .22, 0, 0, 0))
    tr.add(fall, kf('scale', 0, 0, 0, 0)); tr.add(fall, kf('scale', t0, 0, 0, 0)); tr.add(fall, kf('scale', t0 + .03, sc, sc, sc))
    tr.add(fall, kf('scale', t0 + .55, sc, sc, sc)); tr.add(fall, kf('scale', t0 + .62, sc * 1.25, sc * .4, sc * 1.25)); tr.add(fall, kf('scale', t0 + .75, 0, 0, 0))
    swords.append(group(f'sword{i}', P0, [fall], rotation=TILT))

# 4. 거대 수정 기둥 2개 (마지막에 크게 꽂힘)
pt = m.tex('pillar', crystal('pillar'))
pillars = []
for i, (px, pz, t0) in enumerate(((22, -14, 1.75), (-20, 18, 2.05))):
    P0 = [px, 0, pz]
    pa = m.plane(f'pillar{i}_a', 'xy', [px, 16, pz], 12, 32, pt)
    pb = group(f'pillar{i}_b', P0, [m.plane(f'pillar{i}_b', 'xy', [px, 16, pz], 12, 32, pt)], rotation=(0, 90, 0))
    fall = group(f'pillar_fall{i}', P0, [pa, pb])
    tr.add(fall, kf('position', 0, 0, 120, 0)); tr.add(fall, kf('position', t0, 0, 120, 0)); tr.add(fall, kf('position', t0 + .2, 0, -6, 0))
    tr.add(fall, kf('scale', 0, 0, 0, 0)); tr.add(fall, kf('scale', t0, 0, 0, 0)); tr.add(fall, kf('scale', t0 + .03, 1.6, 3.2, 1.6))
    tr.add(fall, kf('scale', t0 + .7, 1.6, 3.2, 1.6)); tr.add(fall, kf('scale', t0 + .85, 2.2, 1.0, 2.2)); tr.add(fall, kf('scale', t0 + 1.0, 0, 0, 0))
    pillars.append(group(f'pillar{i}', P0, [fall], rotation=TILT))

# 5. 기둥 착지 섬광
ht = m.tex('hot', hot_glow())
flashes = []
for i, (px, pz, t0) in enumerate(((22, -14, 1.95), (-20, 18, 2.25))):
    c = [px, 3, pz]
    f = group(f'impact{i}', c, [group(f'impact{i}_v{k}', c, [m.plane(f'impact{i}_{k}', 'xy', c, 20, 20, ht)], rotation=(0, a, 0)) for k, a in enumerate((0, 60, 120))]
              + [m.plane(f'impact{i}_flat', 'xz', c, 20, 20, ht)])
    life(tr, f, t0, t0 + .05, t0 + .15, t0 + .5, s=1.6, s_end=.8)
    flashes.append(f)

m.save([group('root', O, [cg, co, ci] + floats + swords + pillars + flashes)], [tr.anim('play', LEN)])
print(f'{m.name}: {len(m.elements)} layers, {len(m.textures)} textures')

if os.environ.get('PREVIEW'):
    sheet = Image.new('RGBA', (T * 4, T * 2), (40, 30, 45, 255))
    for i, t in enumerate(m.textures):
        b = base64.b64decode(t['source'].split(',')[1]); sheet.alpha_composite(Image.open(io.BytesIO(b)), ((i % 4) * T, (i // 4) * T))
    sheet.save(os.environ['PREVIEW'])
