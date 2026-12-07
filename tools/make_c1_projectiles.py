# 1서클 투사체 마법 (불꽃탄 · 공허탄) — 진짜 투사체: MythicMobs projectile{bulletType=MOB} 의 탄환 몹에 BetterModel 모델을 씌움
# 방출형 규칙(AGENTS.md 10장): 화면 앞 작은 1서클 픽셀 마법진이 0.25초 열리고 그 중심에서 발사
# 모델:
#   vfx_c1_cast_ember / vfx_c1_cast_void : 화면 앞 1서클 픽셀 마법진 + 은은한 빛 (play)
#   vfx_c1_fireball   : 픽셀 불덩이(3면) + 회전하는 불꽃 껍질 + 꼬리 + 빛 (idle 반복)
#   vfx_c1_fireball_boom : 폭발 섬광 + 픽셀 불꽃 고리 + 파편 (play)
#   vfx_c1_void_orb   : 검은 핵 + 보라 테두리 + 궤도 고리 2개 (idle 반복)
#   vfx_c1_void_burst : 고리가 안으로 빨려 들어간 뒤 터짐 (play)
# 원점 = 탄환 중심 (탄환 몹 위치). 캐스트 모델은 원점 = 시전자 발밑, s=2
# 실행: python3 tools/make_c1_projectiles.py
import json, uuid, os, io, base64, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from circle_lib import pixel_circle_image, PIXEL_PALETTES, e_circle, e_glow
MODELS = os.path.join(HERE, '..', 'server', 'plugins', 'BetterModel', 'models')
T = 256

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


# ---------------- 픽셀 스프라이트 ----------------
def pal(name): return [np.array(c, np.float32) / 255 for c in PIXEL_PALETTES[name]]

def up(arr):                                    # (g,g,4) float → 256 RGBA, 최근접 확대
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA')
    return im.resize((T, T), Image.NEAREST)

def px_orb(p, g=16, dark_core=False, seed=0):
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:g, 0:g] + .5; c = g / 2
    d = np.hypot(x - c, y - c) + (r.random((g, g)) - .5) * .7
    a = np.zeros((g, g, 4), np.float32)
    shells = [(6.3, p[3], .75), (5.2, p[2], 1), (3.8, p[1], 1), (2.2, p[0], 1)]
    if dark_core: shells = [(6.3, p[1], .9), (5.3, p[2], 1), (4.2, p[3], 1), (3.0, np.array([.04, .0, .08]), 1)]
    for rr, col, al in shells:
        m = d < rr; a[m, :3] = col; a[m, 3] = al
    return up(a)

def px_flames(p, g=24, seed=0):
    """원 둘레에서 바깥으로 뻗는 픽셀 불꽃 혀"""
    r = np.random.default_rng(seed)
    a = np.zeros((g, g, 4), np.float32); c = g / 2
    for i in range(9):
        ang = i / 9 * 2 * math.pi + r.uniform(-.2, .2); L = r.uniform(4, 8)
        for t in np.linspace(0, 1, 18):
            rr = 5 + L * t; w = (1 - t) * 1.6
            px, py = c + rr * math.cos(ang), c + rr * math.sin(ang)
            for dx in np.arange(-w, w + .01, .5):
                xi, yi = int(px + dx * -math.sin(ang)), int(py + dx * math.cos(ang))
                if 0 <= xi < g and 0 <= yi < g:
                    col = p[1] if t < .35 else (p[2] if t < .7 else p[3])
                    a[yi, xi, :3] = col; a[yi, xi, 3] = 1 if t < .7 else .7
    return up(a)

def px_tail(p, g=32, vertical=False, seed=0):
    """꼬리: 앞(머리) → 뒤로 가늘어지며 도트가 흩어짐. 가로: 왼쪽=앞. 세로: 위=앞"""
    r = np.random.default_rng(seed)
    a = np.zeros((g, g, 4), np.float32)
    for xi in range(g):
        t = xi / (g - 1)
        half = (1 - t) * 5 + .5
        for yi in range(g):
            dy = abs(yi + .5 - g / 2)
            if dy < half and r.random() > t * .85:
                col = p[0] if (dy < half * .35 and t < .3) else (p[1] if t < .45 else (p[2] if t < .75 else p[3]))
                a[yi, xi, :3] = col; a[yi, xi, 3] = 1 if t < .7 else .75
    if vertical: a = np.transpose(a, (1, 0, 2))
    return up(a)

def px_ring(p, g=32, r_frac=.85, gaps=0, seed=0, spikes=0):
    r = np.random.default_rng(seed)
    a = np.zeros((g, g, 4), np.float32); c = g / 2; R = g / 2 * r_frac
    n = int(2 * math.pi * R * 3)
    for i in range(n):
        ang = i / n * 2 * math.pi
        if gaps and (math.sin(ang * gaps) < -.3): continue
        xi, yi = int(c + R * math.cos(ang)), int(c + R * math.sin(ang))
        a[yi, xi, :3] = p[0]; a[yi, xi, 3] = 1
        xo, yo = int(c + (R + 1) * math.cos(ang)), int(c + (R + 1) * math.sin(ang))
        if 0 <= xo < g and 0 <= yo < g and a[yo, xo, 3] == 0: a[yo, xo, :3] = p[2]; a[yo, xo, 3] = .8
    for i in range(spikes):
        ang = i / spikes * 2 * math.pi + r.uniform(-.15, .15)
        for t in range(int(r.uniform(2, 5))):
            xi, yi = int(c + (R - 2 - t) * math.cos(ang)), int(c + (R - 2 - t) * math.sin(ang))
            if 0 <= xi < g and 0 <= yi < g: a[yi, xi, :3] = p[1]; a[yi, xi, 3] = 1
    return up(a)

def px_shards(p, g=32, seed=0):
    r = np.random.default_rng(seed)
    a = np.zeros((g, g, 4), np.float32); c = g / 2
    for _ in range(26):
        ang = r.uniform(0, 2 * math.pi); d = r.uniform(4, 14); sz = int(r.choice([1, 1, 2]))
        xi, yi = int(c + d * math.cos(ang)), int(c + d * math.sin(ang))
        col = p[int(r.choice([0, 1, 1, 2]))]
        a[max(0, yi):min(g, yi + sz), max(0, xi):min(g, xi + sz), :3] = col
        a[max(0, yi):min(g, yi + sz), max(0, xi):min(g, xi + sz), 3] = 1
    return up(a)

def soft_glow(rgb, k=.8):
    U_, V_ = np.mgrid[0:T, 0:T].astype(np.float32)
    R = np.hypot((U_ + .5) / T * 2 - 1, (V_ + .5) / T * 2 - 1)
    a = (np.exp(-(R / .35) ** 2) * .9 + .4 * np.exp(-(R / .7) ** 2)) * smooth(1, .8, R) * k
    arr = np.zeros((T, T, 4), np.float32); arr[..., :3] = np.array(rgb); arr[..., 3] = a
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA')

# ---------------- 조립 헬퍼 ----------------
O = [0, 0, 0]
def spin(tr, g, axis, deg_per_s, t0, t1, step=.25):
    t = t0
    while t <= t1 + 1e-6:
        a = deg_per_s * (t - t0)
        tr.add(g, kf('rotation', t, *(a if ax == axis else 0 for ax in 'xyz'))); t += step

def tri(m, name, c, size, ti, angles=(0, 60, 120), flat=True):
    """같은 그림을 Y축 둘레 여러 각도 + 수평 판으로 (어느 방향에서 봐도 둥글게)"""
    kids = [group(f'{name}_v{i}', c, [m.plane(f'{name}_{i}', 'xy', c, size, size, ti)], rotation=(0, a, 0)) for i, a in enumerate(angles)]
    if flat: kids.append(m.plane(f'{name}_flat', 'xz', c, size, size, ti))
    return group(name, c, kids)

def plane_fwd(m, name, c, w, h, ti):
    uid = m.plane(name, 'yz', c, w, h, ti)
    el = next(e for e in m.elements if e['uuid'] == uid); el['faces']['east']['uv'] = [T, 0, 0, T]
    return uid

def finish(m, tr, kids, name, length, loop='once'):
    for _, ks in tr.keys.values(): ks.sort(key=lambda k: (k['channel'], k['time']))
    m.save([group('root', O, kids)], [tr.anim(name, length, loop)])
    print(f'{m.name}: {len(m.elements)} layers, {len(m.textures)} textures')

os.makedirs(MODELS, exist_ok=True)

# ---------------- 1. 화면 앞 1서클 캐스트 마법진 ----------------
def cast_model(name, palette, glow_rgb):
    m, tr = Model(name), Track()
    C = [0, 13, -9]
    circ = group('circle', C, [m.plane('circle', 'xy', C, 10, 10, m.tex('c1', e_circle(1, 1.3, palette=palette)))])
    glow = group('glow', C, [m.plane('glow', 'xy', [0, 13, -9.15], 10, 10, m.tex('glow', e_glow(1, 1.3, palette=palette)))])
    spin(tr, circ, 'z', 240, 0, .6)
    for g, k in ((circ, 1), (glow, 1.1)):
        tr.add(g, kf('scale', 0, 0, 0, 0)); tr.add(g, kf('scale', .1, 1.1 * k, 1.1 * k, 1.1 * k)); tr.add(g, kf('scale', .16, k, k, k))
        tr.add(g, kf('scale', .25, 1.3 * k, 1.3 * k, 1.3 * k)); tr.add(g, kf('scale', .32, k, k, k))
        tr.add(g, kf('scale', .42, 1.15 * k, 1.15 * k, 1.15 * k)); tr.add(g, kf('scale', .55, 0, 0, 0))
    finish(m, tr, [glow, circ], 'play', .6)

cast_model('vfx_c1_cast_ember', 'ember', (1, .55, .15))
cast_model('vfx_c1_cast_void', 'void', (.6, .3, 1))

# ---------------- 2. 불꽃탄 (탄환) ----------------
E = pal('ember')
m, tr = Model('vfx_c1_fireball'), Track()
glow = tri(m, 'glow', O, 16, m.tex('glow', soft_glow((1, .5, .12), .7)), angles=(0, 90))
cores = [m.tex(f'core{i}', px_orb(E, seed=i)) for i in range(2)]
core_a = tri(m, 'core_a', O, 7, cores[0]); core_b = tri(m, 'core_b', O, 7, cores[1])
shell = tri(m, 'shell', O, 12, m.tex('flames', px_flames(E, seed=3)), angles=(0, 90), flat=True)
spin(tr, shell, 'z', 720, 0, .5); spin(tr, core_a, 'y', 360, 0, .5)
for i, t in enumerate((0, .1, .2, .3, .4, .5)):                 # 핵 두 장 번갈아 깜빡임 + 껍질 맥동
    on, off = (core_a, core_b) if i % 2 == 0 else (core_b, core_a)
    tr.add(on, kf('scale', t, 1, 1, 1)); tr.add(off, kf('scale', t, .85, .85, .85))
    s = 1.0 if i % 2 == 0 else 1.15
    tr.add(shell, kf('scale', t, s, s, s))
tail_s, tail_t = m.tex('tail_side', px_tail(E)), m.tex('tail_top', px_tail(E, vertical=True, seed=1))
tc = [0, 0, 9]                                                   # 꼬리는 뒤쪽(+Z)
tail = group('tail', [0, 0, 2], [plane_fwd(m, 'tail_side', tc, 16, 8, tail_s), m.plane('tail_top', 'xz', tc, 8, 16, tail_t)])
tr.add(tail, kf('scale', 0, 1, 1, 1)); tr.add(tail, kf('scale', .25, 1.1, 1.1, .85)); tr.add(tail, kf('scale', .5, 1, 1, 1))
finish(m, tr, [glow, core_a, core_b, shell, tail], 'idle', .5, 'loop')

# ---------------- 3. 불꽃탄 폭발 ----------------
m, tr = Model('vfx_c1_fireball_boom'), Track()
flash = tri(m, 'flash', O, 24, m.tex('glow', soft_glow((1, .7, .3), 1)), angles=(0, 60, 120))
life(tr, flash, 0, .04, .1, .35, s=1.3, s_end=.6)
ring_t = m.tex('ring', px_ring(E, spikes=10, seed=2))
ring_h = group('ring_h', O, [m.plane('ring_h', 'xz', O, 20, 20, ring_t)])
ring_v = tri(m, 'ring_v', O, 20, ring_t, angles=(0, 90), flat=False)
for g in (ring_h, ring_v):
    tr.add(g, kf('scale', 0, .2, .2, .2)); tr.add(g, kf('scale', .25, 1.3, 1.3, 1.3)); tr.add(g, kf('scale', .4, 1.5, 1.5, 1.5)); tr.add(g, kf('scale', .45, 0, 0, 0))
shards = tri(m, 'shards', O, 22, m.tex('shards', px_shards(E, seed=4)))
spin(tr, shards, 'y', 200, 0, .6)
tr.add(shards, kf('scale', 0, .3, .3, .3)); tr.add(shards, kf('scale', .3, 1.4, 1.4, 1.4)); tr.add(shards, kf('scale', .5, 1.7, 1.7, 1.7)); tr.add(shards, kf('scale', .56, 0, 0, 0))
core = tri(m, 'core', O, 9, m.tex('core', px_orb(E, seed=7)))
life(tr, core, 0, .03, .08, .22, s=1.4, s_end=.3)
finish(m, tr, [flash, ring_h, ring_v, shards, core], 'play', .6)

# ---------------- 4. 공허탄 (탄환) ----------------
Vp = pal('void')
m, tr = Model('vfx_c1_void_orb'), Track()
glow = tri(m, 'glow', O, 16, m.tex('glow', soft_glow((.55, .25, 1), .6)), angles=(0, 90))
core = tri(m, 'core', O, 8, m.tex('core', px_orb(Vp, dark_core=True, seed=1)))
spin(tr, core, 'y', -180, 0, 1.0)
rt = m.tex('ring', px_ring(Vp, r_frac=.88, gaps=3, seed=5))
r1 = group('ring1_spin', O, [m.plane('ring1', 'xz', O, 14, 14, rt)]); spin(tr, r1, 'y', 540, 0, 1.0)
r2 = group('ring2_spin', O, [m.plane('ring2', 'xz', O, 12, 12, rt)]); spin(tr, r2, 'y', -720, 0, 1.0)
ring1 = group('ring1', O, [r1], rotation=(60, 0, 20)); ring2 = group('ring2', O, [r2], rotation=(-50, 0, -30))
tr.add(glow, kf('scale', 0, 1, 1, 1)); tr.add(glow, kf('scale', .5, 1.15, 1.15, 1.15)); tr.add(glow, kf('scale', 1.0, 1, 1, 1))
finish(m, tr, [glow, core, ring1, ring2], 'idle', 1.0, 'loop')

# ---------------- 5. 공허탄 폭발 (빨려 들어갔다 터짐) ----------------
m, tr = Model('vfx_c1_void_burst'), Track()
rt = m.tex('ring', px_ring(Vp, r_frac=.88, gaps=4, seed=6))
rings = []
for i, rot in enumerate(((0, 0, 0), (90, 0, 0), (90, 90, 0))):
    g = group(f'implode{i}', O, [m.plane(f'implode{i}', 'xz', O, 24, 24, rt)], rotation=rot)
    tr.add(g, kf('scale', 0, 1.4, 1.4, 1.4)); tr.add(g, kf('scale', .25, .15, .15, .15)); tr.add(g, kf('scale', .27, 0, 0, 0))
    rings.append(g)
core = tri(m, 'core', O, 8, m.tex('core', px_orb(Vp, dark_core=True, seed=2)))
tr.add(core, kf('scale', 0, .6, .6, .6)); tr.add(core, kf('scale', .25, 1.3, 1.3, 1.3)); tr.add(core, kf('scale', .28, 0, 0, 0))
flash = tri(m, 'flash', O, 22, m.tex('glow', soft_glow((.75, .45, 1), 1)), angles=(0, 60, 120))
tr.add(flash, kf('scale', 0, 0, 0, 0)); tr.add(flash, kf('scale', .26, 0, 0, 0)); tr.add(flash, kf('scale', .3, 1.3, 1.3, 1.3)); tr.add(flash, kf('scale', .6, 0, 0, 0))
shards = tri(m, 'shards', O, 22, m.tex('shards', px_shards(Vp, seed=8)))
tr.add(shards, kf('scale', 0, 0, 0, 0)); tr.add(shards, kf('scale', .26, 0, 0, 0)); tr.add(shards, kf('scale', .28, .3, .3, .3))
tr.add(shards, kf('scale', .55, 1.6, 1.6, 1.6)); tr.add(shards, kf('scale', .62, 0, 0, 0))
finish(m, tr, rings + [core, flash, shards], 'play', .7)

if os.environ.get('PREVIEW'):
    ims = [px_orb(E), px_flames(E, seed=3), px_tail(E), px_ring(E, spikes=10, seed=2), px_shards(E, seed=4),
           px_orb(Vp, dark_core=True, seed=1), px_ring(Vp, r_frac=.88, gaps=3, seed=5), px_shards(Vp, seed=8),
           pixel_circle_image(1, 48, palette='ember'), pixel_circle_image(1, 48, palette='void')]
    sheet = Image.new('RGBA', (T * 5, T * 2), (22, 26, 36, 255))
    for i, im in enumerate(ims): sheet.alpha_composite(im, ((i % 5) * T, (i // 5) * T))
    sheet.save(os.environ['PREVIEW'])
