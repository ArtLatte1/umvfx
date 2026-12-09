# 마나 스트림 (Mana Stream) — 지팡이 끝 충전 → 발사 마법진 → 앞으로 뻗어 나가는 광선 + 광선을 둘러싸는 룬 마법진들
# 레퍼런스: 사용자가 준 INFERNO 'Mana Stream' 녹화 (구성만 참고, 그림은 전부 새로 생성)
# 3서클 · 방출형: 화면 바로 앞(눈높이)에 작은 3서클 마법진이 열리고 그 중심에서 광선이 나감
# 레이어(본): charge(지팡이 끝 빛) · motes(빛가루) · flash(시전 섬광) · launch(화면 앞 작은 3서클 마법진, circle_lib)
#            beam(앞으로 뻗어 나가는 원뿔 광선 4장) · head(앞으로 날아가는 광선 머리, position 키프레임)
#            helix(광선을 감는 점선 나선) · ring0~4(머리가 지나갈 때 하나씩 열리며 광선을 둘러싸는 룬 마법진)
# 원점 = 시전자 발밑, 앞 = -Z. 스킬에서 시전자 위치에 소환, model s=2 (1px = 0.125블록)
# 출력: server/plugins/BetterModel/models/vfx_mana_stream.bbmodel  (애니메이션 play)
# 실행: python3 tools/make_mana_stream.py   (numpy, Pillow 필요)
import json, uuid, os, io, base64, math
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from circle_lib import circle_image, e_circle, e_glow   # 서클별 공용 마법진 (E 스타일)
MODELS = os.path.join(HERE, '..', 'server', 'plugins', 'BetterModel', 'models')
T = 256

WHITE = (1, 1, 1); ICE = (.84, .97, 1); CYAN = (.5, .9, 1); TEAL = (.25, .7, .95); BLUE = (.15, .4, .9)
MANA = [(0, WHITE), (.25, ICE), (.55, CYAN), (.8, TEAL), (1, BLUE)]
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
u_ = (U + 1) / 2          # 0 = 텍스처 왼쪽 = 광선 앞(-Z) 끝, 1 = 시전자 쪽

def hot_glow():
    R = np.hypot(U, V)
    a = np.exp(-(R / .26) ** 2) + .5 * np.exp(-(R / .62) ** 2) * smooth(1, .8, R)
    return img(ramp(R * 1.1, MANA), np.clip(a, 0, 1))

def cone():
    w = .07 + .78 * (1 - u_) ** .85                                   # 앞으로 갈수록 넓어짐
    q = np.abs(V) / w
    streak = .75 + .25 * np.sin(V / w * 9 + np.sin(u_ * 11) * 1.5) ** 2
    core = np.exp(-(q / .45) ** 2)
    body = np.exp(-(q / .95) ** 4) * streak
    ends = smooth(0, .18, u_) * smooth(1, .9, u_)
    a = np.clip(core * 1.1 + body * .75, 0, 1) * ends
    return img(ramp(q * .9, MANA), a)

def dots_mask(points, r=6):
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im)
    for x, y, rr in points:
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)
    return im

def finish(mask, glow_r=9, k=.7, base=.15):
    core = np.asarray(mask.resize((T, T), Image.LANCZOS), np.float32) / 255
    glow = np.clip(np.asarray(mask.filter(ImageFilter.GaussianBlur(glow_r)).resize((T, T), Image.LANCZOS), np.float32) / 255 * 2.5, 0, 1)
    return img(ramp(base + .5 * (1 - core), MANA), np.clip(core + glow * k, 0, 1))

def helix(seed):
    r = np.random.default_rng(int(seed * 10)); pts = []
    for ph in (0, math.pi):
        for i in range(260):
            u = i / 259
            w = .07 + .78 * (1 - u) ** .85
            v = .85 * w * math.sin(u * 5 * math.pi + ph + seed)
            if math.sin(u * 140) > -.2 and smooth(0, .12, u) * smooth(1, .88, u) > .05:
                pts.append((u * S, (v + 1) / 2 * S, r.uniform(3, 6) * (1.2 - .5 * u)))
    return finish(dots_mask(pts), glow_r=7, k=.5)

def rune_ring(seed):
    r = np.random.default_rng(int(seed * 10)); pts = []
    turns = 1.35
    for i in range(240):                                               # 점선 나선 (안 → 밖)
        t = i / 239; th = t * turns * 2 * math.pi + seed
        R = .42 + .5 * t
        if math.sin(t * 90) > -.1:
            pts.append((S / 2 + R * S / 2 * math.cos(th), S / 2 + R * S / 2 * math.sin(th), r.uniform(4, 8) * (.6 + .6 * t)))
    for _ in range(40):                                                # 흩어진 빛가루
        th = r.uniform(0, 2 * math.pi); R = r.uniform(.5, .98)
        pts.append((S / 2 + R * S / 2 * math.cos(th), S / 2 + R * S / 2 * math.sin(th), r.uniform(3, 6)))
    m = dots_mask(pts); d = ImageDraw.Draw(m)
    for _ in range(7):                                                 # 룬 조각 (작은 사각 글자)
        th = r.uniform(0, 2 * math.pi); R = r.uniform(.6, .9)
        cx, cy = S / 2 + R * S / 2 * math.cos(th), S / 2 + R * S / 2 * math.sin(th); s = r.uniform(18, 30)
        a = r.uniform(0, math.pi)
        box = [(cx + s * math.cos(a + k * math.pi / 2), cy + s * math.sin(a + k * math.pi / 2)) for k in range(4)]
        d.line(box + [box[0]], fill=255, width=5)
        d.line([box[0], box[2]], fill=255, width=4)
    return finish(m, glow_r=8, k=.6, base=.1)

def rune_circle(seed, star=6):
    """광선을 둘러싸는 세로 마법진: 룬 띠 + 이중 고리 + 별"""
    r = np.random.default_rng(seed)
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    def P(rr, a): return (S / 2 + rr * S / 2 * math.sin(a), S / 2 - rr * S / 2 * math.cos(a))
    def ring(rr, w): d.ellipse([S / 2 - rr * S / 2, S / 2 - rr * S / 2, S / 2 + rr * S / 2, S / 2 + rr * S / 2], outline=255, width=w)
    for rr, w in ((.97, 7), (.86, 5), (.62, 5), (.30, 4)): ring(rr, w)
    n = 26
    for i in range(n):
        a0 = i / n * 2 * math.pi
        for _ in range(r.integers(2, 4)):
            d.line([P(r.uniform(.875, .955), a0 + r.uniform(-.07, .07)) for _ in range(r.integers(2, 4))], fill=255, width=6)
    if star == 6:
        for j in range(2):
            pts = [P(.62, j * math.pi / 3 + i * 2 * math.pi / 3) for i in range(3)]
            d.line(pts + [pts[0]], fill=255, width=5)
    else:
        pts = [P(.62, i * 4 * math.pi / 5) for i in range(5)]
        d.line(pts + [pts[0]], fill=255, width=5)
    for i in range(24): d.line([P(.62, i * math.pi / 12), P(.68 if i % 2 else .72, i * math.pi / 12)], fill=255, width=4)
    return finish(m, glow_r=10, k=.65, base=.1)

def motes(seed):
    r = np.random.default_rng(seed)
    pts = [(r.uniform(.15, .85) * S, r.uniform(.05, .95) * S, r.uniform(4, 9)) for _ in range(26)]
    return finish(dots_mask(pts), glow_r=10, k=.8, base=.05)

# ---------------- 조립 ----------------
def plane_fwd(m, name, c, w, h, ti):
    """Z축을 따라 놓인 세로 판. 동쪽 면 UV를 뒤집어 양쪽에서 모두 텍스처 왼쪽 = 앞(-Z)"""
    uid = m.plane(name, 'yz', c, w, h, ti)
    el = next(e for e in m.elements if e['uuid'] == uid)
    el['faces']['east']['uv'] = [T, 0, 0, T]
    return uid

def spin(tr, g, axis, deg_per_s, t0, t1, step=.25):
    t = t0
    while t <= t1 + 1e-6:
        a = deg_per_s * (t - t0)
        tr.add(g, kf('rotation', t, *(a if ax == axis else 0 for ax in 'xyz'))); t += step

os.makedirs(MODELS, exist_ok=True)
m, tr = Model('vfx_mana_stream'), Track()
O = [0, 0, 0]
LEN = 2.4
REL = 1.1                     # 발사 시각
TIP = [5, 18, -1]             # 지팡이 끝 (오른손 위)
CIRCLE = 3                    # 3서클 마법
B0 = [0, 13, -9]              # 광선 시작점 = 화면 바로 앞 작은 마법진 (눈높이 1.6블록, 앞 1.1블록)

ht = m.tex('hot', hot_glow())
def ball(name, c, size):
    kids = [group(f'{name}_v{i}', c, [m.plane(f'{name}_{i}', 'xy', c, size, size, ht)], rotation=(0, a, 0)) for i, a in enumerate((0, 45, 90, 135))]
    kids.append(m.plane(f'{name}_flat', 'xz', c, size, size, ht))
    return group(name, c, kids)

# 1. 충전: 지팡이 끝 빛 (맥동) + 떠오르는 빛가루
charge = ball('charge', TIP, 8)
tr.add(charge, kf('scale', 0, 0, 0, 0))
for i, (t, s) in enumerate(((.15, .6), (.35, .9), (.55, .75), (.75, 1.1), (.95, .95), (1.05, 1.3), (REL + .05, 1.8), (REL + .2, 0))):
    tr.add(charge, kf('scale', t, s, s, s))
mt = m.tex('motes', motes(3))
mc = [TIP[0], TIP[1] + 2, TIP[2]]
mote_g = group('motes', mc, [group(f'motes_v{i}', mc, [m.plane(f'motes_{i}', 'xy', mc, 10, 14, mt)], rotation=(0, a, 0)) for i, a in enumerate((0, 60, 120))])
spin(tr, mote_g, 'y', 70, 0, REL + .3)
tr.add(mote_g, kf('scale', 0, .3, .3, .3)); tr.add(mote_g, kf('scale', .6, .9, 1.2, .9)); tr.add(mote_g, kf('scale', REL, 1.1, 1.5, 1.1)); tr.add(mote_g, kf('scale', REL + .25, 0, 0, 0))

# 2. 시전 섬광 (몸 앞)
fc = list(B0)
flash = ball('flash', fc, 14)
life(tr, flash, REL - .02, REL + .06, REL + .12, REL + .45, s=1.6, s_end=.9)

# 3. 화면 앞 작은 발사 마법진 (방출형 규칙: 눈앞에 작게 열리고 그 중심에서 방출)
lc = list(B0)
launch = group('launch', lc, [m.plane('launch', 'xy', lc, 11, 11, m.tex('circle_c3', e_circle(CIRCLE, 1.4, seed=2, palette='crystal'))),
                              m.plane('launch_glow', 'xy', [lc[0], lc[1], lc[2] - .15], 11, 11, m.tex('circle_c3_glow', e_glow(CIRCLE, 1.4, seed=2, palette='crystal')))])
spin(tr, launch, 'z', 160, REL - .35, LEN)
tr.add(launch, kf('scale', 0, 0, 0, 0)); tr.add(launch, kf('scale', REL - .35, 0, 0, 0)); tr.add(launch, kf('scale', REL - .15, 1.1, 1.1, 1.1))
tr.add(launch, kf('scale', REL - .05, 1, 1, 1)); tr.add(launch, kf('scale', REL + .04, 1.25, 1.25, 1.25)); tr.add(launch, kf('scale', REL + .12, 1, 1, 1))
tr.add(launch, kf('scale', REL + .8, 1, 1, 1)); tr.add(launch, kf('scale', REL + .95, 1.3, 1.3, 1.3)); tr.add(launch, kf('scale', REL + 1.02, 0, 0, 0))

# 4. 앞으로 뻗어 나가는 원뿔 광선 (Z축 둘레 4장) — 0.3초 동안 앞으로 자라남
ZS = 2.6; TRAVEL = .3; REACH = 32 * ZS
ct = m.tex('cone', cone())
bc = [B0[0], B0[1], B0[2] - 16]
beam = group('beam', B0, [group(f'beam_r{i}', B0, [plane_fwd(m, f'beam_{i}', bc, 32, 26, ct)], rotation=(0, 0, a)) for i, a in enumerate((0, 45, 90, 135))])
tr.add(beam, kf('scale', 0, 0, 0, 0)); tr.add(beam, kf('scale', REL, 0, 0, 0)); tr.add(beam, kf('scale', REL + .03, .9, .9, .1))
tr.add(beam, kf('scale', REL + TRAVEL, 1.1, 1.1, ZS)); tr.add(beam, kf('scale', REL + .75, 1, 1, ZS))
tr.add(beam, kf('scale', REL + .9, .4, .4, ZS)); tr.add(beam, kf('scale', REL + 1.0, 0, 0, ZS))

# 광선 머리 (앞으로 날아가는 빛 덩어리)
head = ball('head', B0, 16)
tr.add(head, kf('position', 0, 0, 0, 0)); tr.add(head, kf('position', REL, 0, 0, 0)); tr.add(head, kf('position', REL + TRAVEL, 0, 0, -REACH))
tr.add(head, kf('scale', 0, 0, 0, 0)); tr.add(head, kf('scale', REL, 0, 0, 0)); tr.add(head, kf('scale', REL + .03, 1.2, 1.2, 1.2))
tr.add(head, kf('scale', REL + TRAVEL, 1.4, 1.4, 1.4)); tr.add(head, kf('scale', REL + TRAVEL + .2, 0, 0, 0))

# 5. 광선을 감는 점선 나선 (2장, Z축 회전)
hx = [m.tex('helix_a', helix(0)), m.tex('helix_b', helix(1.3))]
helix_g = group('helix', B0, [group(f'helix_r{i}', B0, [plane_fwd(m, f'helix_{i}', bc, 32, 26, hx[i])], rotation=(0, 0, a)) for i, a in enumerate((0, 90))])
spin(tr, helix_g, 'z', -540, REL, REL + 1.1)
tr.add(helix_g, kf('scale', 0, 0, 0, 0)); tr.add(helix_g, kf('scale', REL + .02, 0, 0, 0)); tr.add(helix_g, kf('scale', REL + TRAVEL, 1.15, 1.15, ZS))
tr.add(helix_g, kf('scale', REL + .7, 1.25, 1.25, ZS)); tr.add(helix_g, kf('scale', REL + .95, 0, 0, ZS))

# 6. 광선을 둘러싸는 룬 마법진 — 머리가 지나가는 순간 하나씩 열림
circ_tex = [m.tex('circle_a', e_circle(CIRCLE, 3, seed=11, palette='crystal')), m.tex('circle_b', e_circle(CIRCLE, 3, seed=12, palette='crystal'))]
circ_glow = [m.tex('circle_a_glow', e_glow(CIRCLE, 3, seed=11, palette='crystal')), m.tex('circle_b_glow', e_glow(CIRCLE, 3, seed=12, palette='crystal'))]
rings = []
for i, (dz, size) in enumerate(((15, 15), (31, 20), (47, 24), (63, 28), (77, 31))):
    z = B0[2] - dz
    rc = [0, B0[1], z]
    g = group(f'ring{i}', rc, [m.plane(f'ring{i}', 'xy', rc, size, size, circ_tex[i % 2]),
                               m.plane(f'ring{i}_glow', 'xy', [rc[0], rc[1], rc[2] - .15], size, size, circ_glow[i % 2])])
    t0 = REL + TRAVEL * dz / REACH
    spin(tr, g, 'z', 200 if i % 2 else -200, t0, LEN)
    tr.add(g, kf('scale', 0, 0, 0, 0)); tr.add(g, kf('scale', t0, 0, 0, 0)); tr.add(g, kf('scale', t0 + .06, 1.25, 1.25, 1.25))
    tr.add(g, kf('scale', t0 + .14, 1, 1, 1)); tr.add(g, kf('scale', REL + .85, 1.02, 1.02, 1.02))
    tr.add(g, kf('scale', REL + 1.05, 1.3, 1.3, 1.3)); tr.add(g, kf('scale', REL + 1.15, 0, 0, 0))
    rings.append(g)

m.save([group('root', O, [charge, mote_g, flash, launch, beam, head, helix_g] + rings)], [tr.anim('play', LEN)])
print(f'{m.name}: {len(m.elements)} layers, {len(m.textures)} textures')

if os.environ.get('PREVIEW'):
    sheet = Image.new('RGBA', (T * 4, T * 2), (24, 30, 40, 255))
    for i, t in enumerate(m.textures):
        b = base64.b64decode(t['source'].split(',')[1]); sheet.alpha_composite(Image.open(io.BytesIO(b)), ((i % 4) * T, (i // 4) * T))
    sheet.save(os.environ['PREVIEW'])
