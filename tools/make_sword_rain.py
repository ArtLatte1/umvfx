# 검우 (Sword Rain) — 지정한 지점 바닥과 하늘에 룬 마법진이 그려지고, 하늘 마법진에서 그 지점으로 수정 검이 쏟아져 꽂힌 뒤 빛가루로 흩어짐 (약 7초)
# 레퍼런스: 사용자가 준 애니메이션 장면 (구성만 참고, 그림은 전부 새로 생성)
# 레이어(본): ground_spin / sky_spin > _d0~4(위쪽부터 시계방향으로 그려지는 단계) · _s0(완성) · _s1~4(바깥부터 깎여 사라지는 단계) · _glow
#            (바닥 마법진 지름 약 19블록, 하늘 마법진 8블록 위 지름 약 24블록)
#            sword0~9 > sword_s0~3(검 본 10개 × 3번 낙하 = 30자루, 하늘 마법진에서 나와 꽂힌 뒤 손잡이부터 빛가루로 흩어짐) · _burst(결정 조각) · _shock(바닥 충격파)
#            big > big_s0~3(마지막 거대 검) · impact(섬광)
# 원점 = 지정 지점(바닥). 스킬에서 @TargetLocation에 소환, model s=2 (1px = 0.125블록)
# 출력: server/plugins/BetterModel/models/vfx_sword_rain.bbmodel  (애니메이션 play)
# 실행: python3 tools/make_sword_rain.py   (numpy, Pillow 필요)
import json, uuid, os, io, base64, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from circle_lib import e_circle, e_glow, quantize_alpha, e_grid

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
        blade = (h < .7) & (x < .30 * smooth(0, .16, h) + .03)            # 칼날 (끝은 뾰족)
        guard = (h > .7) & (h < .75) & (x < .85)
        grip = (h >= .75) & (h < .95) & (x < .12)
        pommel = (np.hypot(U / 4, (h - .96) * 1) < .035)
        shape = blade | guard | grip | pommel
        edge = np.where(blade, np.clip(1 - x / (.30 * smooth(0, .16, h) + .03), 0, 1), .5)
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

# ---------------- 단계별 소멸(깎임) 텍스처 ----------------
def to_arr(im): return np.asarray(im, np.float32) / 255

def erode(im, cut, mode, seed, dust=.05):
    """mode='radial': 바깥(R 큼)부터 깎임, cut = 남는 반지름. mode='top': 위(손잡이)부터 깎임, cut = 남는 높이(0 칼끝~1)
       깎인 경계 바로 바깥에 듬성듬성 빛가루를 남김"""
    a = to_arr(im).copy()
    r = np.random.default_rng(seed)
    noise = np.asarray(Image.fromarray((r.random((32, 32)) * 255).astype(np.uint8)).resize((T, T), Image.BICUBIC), np.float32) / 255
    if mode == 'radial':
        d = np.hypot(U, V) + (noise - .5) * .16
    else:
        d = (1 - V) / 2 + (noise - .5) * .10
    keep = d < cut
    band = (d >= cut) & (d < cut + .16)
    soft = np.clip((cut - d) / .04, 0, 1)
    a[..., 3] *= soft
    specks = (r.random((T // 4, T // 4)) < dust).astype(np.float32)
    specks = np.kron(specks, np.ones((4, 4)))[:T, :T] * band * (to_arr(im)[..., 3] > .05)
    a[..., :3] = np.where(specks[..., None] > 0, np.array([.9, 1, 1]), a[..., :3])
    a[..., 3] = np.maximum(a[..., 3], specks * .95)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')

def reveal(im, f, seed):
    """마법진이 위쪽부터 시계방향으로 그려지는 단계 (f = 0~1). 그려지는 끝은 밝은 펜 빛"""
    a = to_arr(im).copy()
    ang = np.mod(PHI, 2 * np.pi)
    lim = f * 2 * np.pi
    keep = ang <= lim
    a[..., 3] *= keep
    pen = keep & (ang > lim - .22) & (a[..., 3] > .05)
    a[..., :3] = np.where(pen[..., None], np.array([1, 1, 1]), a[..., :3])
    px, py = math.sin(lim), -math.cos(lim)
    for rr in (.93, .76, .55):                                   # 각 고리 끝의 펜 빛
        g = np.exp(-(((U - rr * px) ** 2 + (V - rr * py) ** 2) / .0025))
        a[..., :3] = a[..., :3] * (1 - g[..., None]) + g[..., None]
        a[..., 3] = np.maximum(a[..., 3], g)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')

def shatter():
    """칼이 부서질 때: 바깥으로 튀는 결정 조각 + 빛"""
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    r = np.random.default_rng(77)
    for _ in range(26):
        a = r.uniform(0, 2 * math.pi); d0 = r.uniform(.25, .6); d1 = d0 + r.uniform(.12, .3)
        w = r.uniform(.02, .05)
        tip = (S / 2 + d1 * S / 2 * math.cos(a), S / 2 + d1 * S / 2 * math.sin(a))
        bl = (S / 2 + d0 * S / 2 * math.cos(a + w), S / 2 + d0 * S / 2 * math.sin(a + w))
        br = (S / 2 + d0 * S / 2 * math.cos(a - w), S / 2 + d0 * S / 2 * math.sin(a - w))
        d.polygon([tip, bl, br], fill=255)
    for _ in range(40):
        a = r.uniform(0, 2 * math.pi); dd = r.uniform(.2, .95); q = (S / 2 + dd * S / 2 * math.cos(a), S / 2 + dd * S / 2 * math.sin(a))
        d.ellipse([q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5], fill=255)
    core = np.asarray(m.resize((T, T), Image.LANCZOS), np.float32) / 255
    glow = np.clip(np.asarray(m.filter(ImageFilter.GaussianBlur(10)).resize((T, T), Image.LANCZOS), np.float32) / 255 * 2, 0, 1)
    R = np.hypot(U, V)
    center = np.exp(-(R / .2) ** 2) * .9
    a = np.clip(core + glow * .6 + center, 0, 1)
    return img(ramp(.05 + .5 * (1 - core) * (1 - center), CRYS), a)

def shock_ring():
    R = np.hypot(U, V)
    a = np.exp(-((R - .85) / .05) ** 2) + .35 * np.exp(-((R - .75) / .15) ** 2) * (R < .85)
    return img(ramp(.15 + .5 * np.clip(np.abs(R - .85) / .2, 0, 1), CRYS), np.clip(a, 0, 1) * (R < 1))

def composite(*ims):
    base = Image.new('RGBA', (T, T), (0, 0, 0, 0))
    for im in ims: base.alpha_composite(im)
    return base

# ---------------- 조립 ----------------
def spin(tr, g, axis, deg_per_s, t0, t1, step=.25):
    t = t0
    while t <= t1 + 1e-6:
        a = deg_per_s * (t - t0)
        tr.add(g, kf('rotation', t, *(a if ax == axis else 0 for ax in 'xyz'))); t += step

def show(tr, g, t_on, t_off, s=1.0):
    """단계 본 켜기/끄기 (사이 시간에만 보임)"""
    tr.add(g, kf('scale', t_on - .01, 0, 0, 0)); tr.add(g, kf('scale', t_on, s, s, s))
    tr.add(g, kf('scale', t_off, s, s, s)); tr.add(g, kf('scale', t_off + .01, 0, 0, 0))

os.makedirs(MODELS, exist_ok=True)
m, tr = Model('vfx_sword_rain'), Track()
O = [0, 0, 0]
LEN = 7.0
SKY = 64            # 하늘 마법진 높이 (px, s=2 → 8블록). 검은 이 마법진에서 나옴
AREA = 34           # 검이 꽂히는 반경 (px, s=2 → 약 4.2블록)
OPEN = .6           # 마법진이 그려지는 시간
DRAW = (0.1, .25, .45, .65, .85)   # 그려지기 단계 (각도 비율)
DIS = 6.0           # 마법진 소멸 시작
DSTEP = .2          # 소멸 단계 간격

circle_full = e_circle(4, 24, seed=3, palette='crystal')          # 4서클 · E 스타일 (지름 약 20~24블록 → 128칸)
GRID = e_grid(24)
CUTS = (None, .82, .62, .42, .2)           # 단계 0 = 원본, 이후 바깥부터 깎임
circle_tex = [m.tex('circle_s0', circle_full)] + [m.tex(f'circle_s{k}', quantize_alpha(erode(circle_full, c, 'radial', 40 + k, dust=.06), GRID)) for k, c in enumerate(CUTS[1:], 1)]
draw_tex = [m.tex(f'circle_d{k}', quantize_alpha(reveal(circle_full, f, 80 + k), GRID)) for k, f in enumerate(DRAW)]
glow_t = m.tex('circle_glow', e_glow(4, 24, seed=3, palette='crystal'))

def magic_circle(name, y, size_scale, spin_deg, t_draw, yflip=False):
    """t_draw 부터 위쪽에서 시계방향으로 그려짐 → 완성(단계0) 유지 → DIS부터 바깥부터 깎여 사라짐"""
    stages = []
    step = OPEN / (len(DRAW) + 1)
    for k, ti in enumerate(draw_tex):                       # 그려지는 단계
        g = group(f'{name}_d{k}', O, [m.plane(f'{name}_d{k}', 'xz', [0, y, 0], 32, 32, ti)])
        tr.add(g, kf('scale', 0, 0, 0, 0)); show(tr, g, t_draw + k * step + .01, t_draw + (k + 1) * step)
        stages.append(g)
    for k, ti in enumerate(circle_tex):
        g = group(f'{name}_s{k}', O, [m.plane(f'{name}_s{k}', 'xz', [0, y, 0], 32, 32, ti)])
        tr.add(g, kf('scale', 0, 0, 0, 0))
        if k == 0:
            show(tr, g, t_draw + len(DRAW) * step + .01, DIS)
        else:
            show(tr, g, DIS + (k - 1) * DSTEP + .01, DIS + k * DSTEP)
        stages.append(g)
    sp = group(f'{name}_spin', O, stages)
    spin(tr, sp, 'y', spin_deg, t_draw + OPEN, LEN)
    tr.add(sp, kf('scale', 0, size_scale, size_scale, size_scale)); tr.add(sp, kf('scale', LEN, size_scale * 1.05, size_scale * 1.05, size_scale * 1.05))
    gl = group(f'{name}_glow', O, [m.plane(f'{name}_glow', 'xz', [0, y + (.3 if yflip else -.1), 0], 32, 32, glow_t)])
    life(tr, gl, t_draw + OPEN * .5, t_draw + OPEN, DIS, DIS + 3 * DSTEP, s=size_scale * 1.05, s_end=size_scale * 1.15)
    return sp, gl

gnd_spin, gnd_glow = magic_circle('ground', .2, 4.8, -28, .05)           # 크기 2배
sky_spin, sky_glow = magic_circle('sky', SKY, 6.0, 22, .25, yflip=True)

# 검 텍스처 (단계 0 원본 → 손잡이부터 빛가루로 흩어짐)
sword_full = crystal('sword')
SCUTS = (None, .7, .4, .15)
sword_tex = [m.tex('sword_s0', sword_full)] + [m.tex(f'sword_s{k}', erode(sword_full, c, 'top', 60 + k, dust=.08)) for k, c in enumerate(SCUTS[1:], 1)]

def sword_bone(name, w):
    stages = []
    for k, ti in enumerate(sword_tex):
        stages.append(group(f'{name}_s{k}', O, [m.plane(f'{name}_s{k}_a', 'xy', [0, 16, 0], w, 32, ti),
                                                  m.plane(f'{name}_s{k}_b', 'yz', [0, 16, 0], w, 32, ti)]))
    return stages

# 쏟아지는 검: 본 10개 × 3번 = 30자루, 0.8~5.6초
NB, DROPS = 10, 3
FALL, STUCK, ST = .22, .5, .09
sh_t, ring_t = m.tex('shatter', shatter()), m.tex('shock', shock_ring())
swords = []
for i in range(NB):
    stages = sword_bone(f'sword{i}', 6)
    bc = [0, 8, 0]
    burst = group(f'sword{i}_burst', bc, [m.plane(f'sword{i}_burst_a', 'xy', bc, 20, 20, sh_t), m.plane(f'sword{i}_burst_b', 'yz', bc, 20, 20, sh_t)])
    shock = group(f'sword{i}_shock', O, [m.plane(f'sword{i}_shock', 'xz', [0, .5, 0], 20, 20, ring_t)])
    tr.add(burst, kf('scale', 0, 0, 0, 0)); tr.add(shock, kf('scale', 0, 0, 0, 0))
    g = group(f'sword{i}', O, stages + [burst, shock], rotation=(0, float(rng.uniform(0, 90)), 0))
    tr.add(g, kf('position', 0, 0, SKY, 0)); tr.add(g, kf('scale', 0, 0, 0, 0))
    for st in stages: tr.add(st, kf('scale', 0, 0, 0, 0))
    for k in range(DROPS):
        t0 = 1.0 + (k * NB + i) * (4.4 / (NB * DROPS)) + rng.uniform(-.05, .05)
        while True:
            px, pz = rng.uniform(-AREA, AREA), rng.uniform(-AREA, AREA)
            if math.hypot(px, pz) < AREA: break
        sc = float(rng.uniform(.5, .68))
        t_land = t0 + FALL; t_dis = t_land + STUCK; t_end = t_dis + .4
        tr.add(g, kf('position', t0 - .01, px, SKY, pz))
        tr.add(g, kf('position', t_land, px, -3, pz))
        tr.add(g, kf('position', t_end + .02, px, -3, pz))
        tr.add(g, kf('scale', t0 - .01, 0, 0, 0)); tr.add(g, kf('scale', t0, sc, sc, sc))
        tr.add(g, kf('scale', t_end, sc, sc, sc)); tr.add(g, kf('scale', t_end + .01, 0, 0, 0))
        show(tr, stages[0], t0, t_dis)
        for s_i in (1, 2, 3):
            show(tr, stages[s_i], t_dis + (s_i - 1) * ST + .01, t_dis + s_i * ST)
        # 부서질 때: 결정 조각이 퍼지고 바닥에 작은 충격파
        tr.add(burst, kf('scale', t_dis - .01, 0, 0, 0)); tr.add(burst, kf('scale', t_dis + .04, .7, .7, .7))
        tr.add(burst, kf('scale', t_dis + .22, 1.5, 1.5, 1.5)); tr.add(burst, kf('scale', t_dis + .34, 0, 0, 0))
        tr.add(shock, kf('scale', t_dis - .01, 0, 0, 0)); tr.add(shock, kf('scale', t_dis + .02, .4, 1, .4))
        tr.add(shock, kf('scale', t_dis + .3, 1.6, 1, 1.6)); tr.add(shock, kf('scale', t_dis + .38, 0, 0, 0))
    swords.append(g)

# 마지막 거대 검 (5.4초) — 같은 방식으로 흩어짐
TB = 5.4
big_st = sword_bone('big', 10)
big = group('big', O, big_st)
tr.add(big, kf('position', 0, 0, SKY, 0)); tr.add(big, kf('position', TB - .01, 0, SKY, 0)); tr.add(big, kf('position', TB + .25, 0, -6, 0))
tr.add(big, kf('scale', 0, 0, 0, 0)); tr.add(big, kf('scale', TB - .01, 0, 0, 0)); tr.add(big, kf('scale', TB, 1.6, 2.4, 1.6))
for st in big_st: tr.add(st, kf('scale', 0, 0, 0, 0))
show(tr, big_st[0], TB, TB + 1.0)
for s_i in (1, 2, 3):
    show(tr, big_st[s_i], TB + 1.0 + (s_i - 1) * .12 + .01, TB + 1.0 + s_i * .12)
ht = m.tex('hot', hot_glow())
c = [0, 3, 0]
flash = group('impact', c, [group(f'impact_v{k}', c, [m.plane(f'impact_{k}', 'xy', c, 20, 20, ht)], rotation=(0, a, 0)) for k, a in enumerate((0, 60, 120))]
              + [m.plane('impact_flat', 'xz', c, 20, 20, ht)])
life(tr, flash, TB + .23, TB + .28, TB + .36, TB + .65, s=1.4, s_end=.7)

for _, ks in tr.keys.values(): ks.sort(key=lambda k: (k['channel'], k['time']))
m.save([group('root', O, [sky_glow, sky_spin, gnd_glow, gnd_spin] + swords + [big, flash])], [tr.anim('play', LEN)])
print(f'{m.name}: {len(m.elements)} layers, {len(m.textures)} textures')

if os.environ.get('PREVIEW'):
    sheet = Image.new('RGBA', (T * 5, T * 2), (40, 30, 45, 255))
    for i, t in enumerate(m.textures[:10]):
        b = base64.b64decode(t['source'].split(',')[1]); sheet.alpha_composite(Image.open(io.BytesIO(b)), ((i % 5) * T, (i // 5) * T))
    sheet.save(os.environ['PREVIEW'])
