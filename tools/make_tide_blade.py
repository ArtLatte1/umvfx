# 청류검 (Tide Blade) 검술 10종 BetterModel 모델 생성
# 레퍼런스: 사용자가 준 푸른 검기 스프라이트 시트 (동작 구성만 참고, 그림은 전부 새로 생성)
# 각 동작은 레이어(본)로 나뉨:
#   glow(넓은 푸른 번짐) · body(검기 본체 그라데이션) · core(칼날 끝 흰 선) · wisp_a/wisp_b(뒤따르는 잔류 줄기) · foam(물보라 방울)
#   번개 동작은 bolt_*(변형 2종을 번갈아 켜서 깜빡임) 추가
# 레이어마다 시작·끝 시간이 조금씩 달라서 겹겹이 휘감기는 느낌이 남
# 출력: server/plugins/BetterModel/models/vfx_tide_<동작>.bbmodel  (애니메이션 이름은 모두 play)
# 실행: python3 tools/make_tide_blade.py   (numpy, Pillow 필요)
import json, uuid, os, io, base64, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, '..', 'server', 'plugins', 'BetterModel', 'models')
T = 256
rng = np.random.default_rng(11)

# ---------------- 색 ----------------
WHITE = (1, 1, 1); ICE = (.78, .95, 1); CYAN = (.32, .80, 1); BLUE = (.12, .42, .95); DEEP = (.06, .2, .72)
def ramp(t, stops):
    t = np.clip(t, 0, 1); out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3): out[..., c] = np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops])
    return out
TIDE = [(0, WHITE), (.18, ICE), (.45, CYAN), (.75, BLUE), (1, DEEP)]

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

# ---------------- 초승달 검기 텍스처 (꼬리 → 머리로 굵어짐) ----------------
TAIL, HEAD = math.radians(105), math.radians(75)
def crescent(kind, seed=0):
    s = np.clip((PHI + TAIL) / (TAIL + HEAD), 0, 1)                 # 0 꼬리 ~ 1 머리
    inside = (PHI > -TAIL) & (PHI < HEAD)
    head_round = smooth(1.0, .9, s)                                  # 머리 끝 둥글게 닫힘
    w = (.05 + .34 * s ** 1.35) * head_round                         # 굵기 (머리 쪽이 두꺼운 액체 검기)
    Ro = .93
    t = np.clip((Ro - R) / np.maximum(w, 1e-3), -1, 2)              # 0 바깥 날 ~ 1 안쪽
    band = inside & (t >= 0) & (t <= 1)
    tailfade = smooth(0, .35, s)
    if kind == 'body':
        a = np.where(band, (1 - np.clip(t, 0, 1) ** 1.7) * .95, 0) * tailfade
        return img(ramp(t * .95, TIDE), a)
    if kind == 'core':
        a = np.where(inside, np.exp(-((R - Ro + .008) / .012) ** 2), 0) * smooth(0, .5, s) * head_round
        return img(ramp(np.zeros_like(R), TIDE), a)
    if kind == 'glow':
        mid = Ro - w * .5
        ang = smooth(-TAIL - .25, -TAIL + .5, PHI) * smooth(HEAD + .3, HEAD - .05, PHI)
        a = np.exp(-((R - mid) / (w * .6 + .08)) ** 2) * ang * (.25 + .75 * s) * .6
        return img(ramp(.55 + .45 * np.clip(np.abs(R - mid) / .2, 0, 1), TIDE), a)
    if kind == 'wisp':
        n = angle_noise(28, seed)
        streak = smooth(.45, .75, n)
        Rw = Ro - .06 - .05 * seed % 3 * .02
        a = np.where(inside, np.exp(-((R - Rw) / (.012 + .03 * s)) ** 2), 0) * streak * tailfade
        a += np.where(inside, np.exp(-((R - (Rw - .12)) / .008) ** 2), 0) * smooth(.6, .85, n) * .7 * tailfade
        return img(ramp(.2 + .6 * (1 - streak), TIDE), a)
    if kind == 'foam':
        a = np.zeros_like(R)
        r = np.random.default_rng(seed + 100)
        for _ in range(70):
            ph = r.uniform(-TAIL * .9, HEAD); rr = Ro + r.normal(0, .05); sz = r.uniform(.006, .022)
            cx, cy = rr * math.sin(ph), -rr * math.cos(ph)
            a = np.maximum(a, np.exp(-(((U - cx) ** 2 + (V - cy) ** 2) / sz ** 2)))
        return img(ramp(.15 + .4 * (1 - a), TIDE), a)
    raise ValueError(kind)

# ---------------- 회오리 고리 (혜성 꼬리 3개) ----------------
def swirl(kind, seed=0):
    a = np.zeros_like(R)
    for k in range(3):
        d = np.mod(PHI - k * 2 * np.pi / 3, 2 * np.pi)               # 머리에서 뒤로 거리
        tail = np.exp(-d / 1.3) * smooth(0, .18, d)                  # 머리 끝은 부드럽게
        Rk = .82 - .05 * k
        if kind == 'body':
            a += np.exp(-((R - Rk) / (.02 + .07 * tail)) ** 2) * tail
        elif kind == 'core':
            a += np.exp(-((R - Rk - .03) / .01) ** 2) * tail ** .6
        elif kind == 'glow':
            a += np.exp(-((R - Rk) / .14) ** 2) * tail * .45
        elif kind == 'wisp':
            a += np.exp(-((R - Rk + .12) / .01) ** 2) * smooth(.5, .8, angle_noise(24, seed + k)) * tail ** .5
    a = np.clip(a, 0, 1) * (R < 1)
    t = {'body': .35, 'core': 0, 'glow': .7, 'wisp': .25}[kind]
    return img(ramp(np.full_like(R, t) + (1 - a) * .25, TIDE), a)

# ---------------- 번개 (가로 방향, 변형 seed) ----------------
def bolt(seed, branches=3):
    W = T; H = T
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); glow = Image.new('L', (W, H), 0)
    d, dg = ImageDraw.Draw(im), ImageDraw.Draw(glow)
    r = np.random.default_rng(seed)
    def path(x0, y0, x1, y1, n, amp):
        pts = [(x0, y0)]
        for i in range(1, n):
            t = i / n
            pts.append((x0 + (x1 - x0) * t + r.normal(0, amp * .3), y0 + (y1 - y0) * t + r.normal(0, amp)))
        pts.append((x1, y1)); return pts
    main = path(4, H / 2, W - 4, H / 2 + r.normal(0, 10), 14, 12)
    paths = [(main, 3)]
    for _ in range(branches):
        i = r.integers(2, 10); x0, y0 = main[i]
        paths.append((path(x0, y0, x0 + r.uniform(40, 90), y0 + r.choice([-1, 1]) * r.uniform(25, 60), 6, 7), 2))
    for p, wdt in paths:
        dg.line(p, fill=255, width=wdt * 6); d.line(p, fill=(255, 255, 255, 255), width=wdt)
    g = np.asarray(glow.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
    core = np.asarray(im, np.float32)[..., 3] / 255
    a = np.clip(core + g * .75, 0, 1)
    col = ramp(1 - np.clip(core + g * .4, 0, 1), [(0, WHITE), (.4, ICE), (1, CYAN)])
    return img(col, a)

# ---------------- 찌르기 줄기 (가로 방향, 앞쪽=왼쪽 u=0 이 끝) ----------------
def spear(kind):
    u = (U + 1) / 2                                                  # 0 끝(앞) ~ 1 손잡이 쪽
    taper = smooth(0, .12, u) * (1 - .4 * u)
    if kind == 'core':
        a = np.exp(-(V / (.025 + .05 * u)) ** 2) * taper
        return img(ramp(np.abs(V) * 3, TIDE), a)
    if kind == 'glow':
        a = np.exp(-(V / (.12 + .18 * u)) ** 2) * smooth(0, .2, u) * .6
        return img(ramp(.4 + np.abs(V), TIDE), a)
    if kind == 'ribbon':                                             # 나선으로 감기는 띠
        a = np.zeros_like(U)
        for ph in (0, np.pi):
            yc = (.08 + .25 * u) * np.sin(u * 6 * np.pi + ph)
            a = np.maximum(a, np.exp(-((V - yc) / (.012 + .02 * u)) ** 2) * smooth(.02, .2, u) * (1 - u * .6))
        return img(ramp(.2 + .5 * u, TIDE), a)
    raise ValueError(kind)

def hot_glow():
    a = np.exp(-(R / .3) ** 2) * smooth(1, .8, R) + .4 * np.exp(-(R / .7) ** 2) * smooth(1, .85, R)
    return img(ramp(R * 1.2, TIDE), a)

def splash():
    u = (U + 1) / 2; h = (1 - V) / 2                                 # h 0 바닥 ~ 1 위
    crest = .5 + .18 * np.sin(u * 2 * np.pi * 1.5 + .7) * np.sin(u * np.pi) + .06 * np.sin(u * 23)
    body = smooth(crest + .03, crest - .1, h) * smooth(0, .12, u) * smooth(1, .88, u)
    streaks = .55 + .45 * np.sin(u * 90 + np.sin(h * 9) * 2) ** 2              # 세로 물줄기 결
    lip = np.exp(-((h - crest + .02) / .025) ** 2) * smooth(0, .12, u) * smooth(1, .88, u)
    a = body * streaks * (.25 + .6 * h / np.maximum(crest, .1)) + lip
    r = np.random.default_rng(9)
    for _ in range(55):
        cx = r.uniform(.12, .88); cy = r.uniform(.5, 1.0) * (.6 + .4 * cx * (1 - cx) * 4); sz = r.uniform(.006, .018)
        a = np.maximum(a, np.exp(-(((u - cx) ** 2 + (h - cy) ** 2 * .6) / sz ** 2)))
    return img(ramp(.1 + .75 * (1 - np.clip(h / .6, 0, 1)), TIDE), np.clip(a, 0, 1))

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

def ease_out(x): return 1 - (1 - x) ** 3

def sweep(tr, g, axis, a0, a1, t0, dur, step=.05):
    """회전 휘두르기 (ease-out), 0.05초 간격으로 쪼개 180도 넘는 회전도 정확히"""
    n = max(2, int(round(dur / step)))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * ease_out(i / n)
        tr.add(g, kf('rotation', t0 + dur * i / n, *(a if ax == axis else 0 for ax in 'xyz')))

def life(tr, g, t0, t_full, t_end, t_gone, s=1.0, s_end=None, sx=None):
    """나타남(0→s) · 유지 · 사라짐(s_end→0). 시작 전엔 0"""
    s_end = s if s_end is None else s_end
    sx = sx or (1, 1, 1)
    if t0 > 0: tr.add(g, kf('scale', 0, 0, 0, 0))
    tr.add(g, kf('scale', t0, 0, 0, 0))
    tr.add(g, kf('scale', t_full, s * sx[0], s * sx[1], s * sx[2]))
    tr.add(g, kf('scale', t_end, s_end * sx[0], s_end * sx[1], s_end * sx[2]))
    tr.add(g, kf('scale', t_gone, 0, 0, 0))

def flicker(tr, ga, gb, t0, t1, s=1.0, step=.05):
    """번개 변형 두 개를 번갈아 켜서 깜빡임"""
    tr.add(ga, kf('scale', 0, 0, 0, 0)); tr.add(gb, kf('scale', 0, 0, 0, 0))
    t, i = t0, 0
    while t < t1 - 1e-6:
        on, off = (ga, gb) if i % 2 == 0 else (gb, ga)
        tr.add(on, kf('scale', t, s, s, s)); tr.add(off, kf('scale', t, 0, 0, 0))
        t += step; i += 1
    tr.add(ga, kf('scale', t1, 0, 0, 0)); tr.add(gb, kf('scale', t1, 0, 0, 0))

# ---------------- 동작 조립 헬퍼 ----------------
O = [0, 0, 0]

def slash_layers(m, tr, name, orient, a0, a1, t0, dur, size=32, scale=1.0, fade=.35, wisp=True, foam=True, c=O):
    """초승달 검기 레이어 묶음. orient=판 방향(본 회전), a0→a1 = 판 안에서 휘두르는 각도(Y축)"""
    tex = {k: m.tex(f'cres_{k}', crescent(k, 1 if k == 'wisp' else 0)) for k in ('glow', 'body', 'core', 'foam')}
    tex['wisp_b'] = m.tex('cres_wisp_b', crescent('wisp', 2)); tex['wisp'] = m.tex('cres_wisp', crescent('wisp', 1))
    layers = [('glow', .02, 1.08, .12), ('body', 0, 1.0, 0), ('core', 0, 1.0, 0)]
    if wisp: layers += [('wisp', .05, .94, .12), ('wisp_b', .09, .86, .18)]
    if foam: layers += [('foam', .06, 1.1, .1)]
    spins = []
    for key, lag, sc, extra in layers:
        el = m.plane(f'{name}_{key}', 'xz', c, size, size, tex[key])
        spin = group(f'{name}_{key}_spin', c, [el])
        spins.append(spin)
        sweep(tr, spin, 'y', a0, a1, t0 + lag, dur + extra * .5)
        life(tr, spin, t0 + lag, t0 + lag + .04, t0 + lag + dur + extra, t0 + lag + dur + extra + fade, s=scale * sc,
             s_end=scale * sc * 1.08)
    return group(name, c, spins, rotation=orient)

def swirl_layers(m, tr, name, orient, spin_deg, t0, dur, size=32, scale=1.0, grow=(.6, 1.1), fade=.3, c=O):
    tex = {k: m.tex(f'swirl_{k}', swirl(k, 3)) for k in ('glow', 'body', 'core', 'wisp')}
    kids = []
    for key, lag, sc in (('glow', .03, 1.1), ('body', 0, 1), ('core', 0, 1), ('wisp', .06, .92)):
        spin = group(f'{name}_{key}_spin', c, [m.plane(f'{name}_{key}', 'xz', c, size, size, tex[key])])
        sweep(tr, spin, 'y', 0, spin_deg, t0 + lag, dur)
        s0, s1 = grow
        if t0 + lag > 0: tr.add(spin, kf('scale', 0, 0, 0, 0))
        tr.add(spin, kf('scale', t0 + lag, s0 * scale * sc, s0 * scale * sc, s0 * scale * sc))
        tr.add(spin, kf('scale', t0 + lag + dur, s1 * scale * sc, s1 * scale * sc, s1 * scale * sc))
        tr.add(spin, kf('scale', t0 + lag + dur + fade, 0, 0, 0))
        kids.append(spin)
    return group(name, c, kids, rotation=orient)

def bolt_pair(m, name, kind, c, w, h, seeds=(1, 2)):
    ga = group(f'{name}_a', c, [m.plane(f'{name}_a', kind, c, w, h, m.tex(f'bolt_{seeds[0]}', bolt(seeds[0])))])
    gb = group(f'{name}_b', c, [m.plane(f'{name}_b', kind, c, w, h, m.tex(f'bolt_{seeds[1]}', bolt(seeds[1])))])
    return ga, gb

def glow_ball(m, name, c, size, key='hot'):
    ti = m.tex(key, hot_glow())
    kids = [group(f'{name}_v{i}', c, [m.plane(f'{name}_{i}', 'xy', c, size, size, ti)], rotation=(0, a, 0)) for i, a in enumerate((0, 45, 90, 135))]
    kids.append(m.plane(f'{name}_flat', 'xz', c, size, size, ti))
    return group(name, c, kids)

H = 0  # 모델 원점 = 시전 높이 (스킬에서 발밑 +1.1블록에 소환, model s=2 → 바닥은 약 -9px)
os.makedirs(MODELS, exist_ok=True)
built = []

# 1. 초승달 내려베기 — 세로 판, 머리 뒤 위에서 앞 아래로
m, tr = Model('vfx_tide_crescent'), Track()
arc = slash_layers(m, tr, 'arc', (0, 0, 90), 120, -75, 0, .2, scale=1.0)
built.append(m.save([group('root', O, [arc])], [tr.anim('play', .75)]))

# 2. 번개 부채 베기 — 얇은 검기 + 앞 아래로 퍼지는 번개 5줄기
m, tr = Model('vfx_tide_thunder_fan'), Track()
arc = slash_layers(m, tr, 'arc', (0, 0, 90), 110, -60, 0, .16, scale=.95, foam=False)
bolts = []
for i, ang in enumerate((15, 30, 45, 60, 75)):
    piv = [0, 4, 0]; c = [0, 4, -16]
    ga, gb = bolt_pair(m, f'bolt{i}', 'yz', c, 32, 10, seeds=(10 + i, 20 + i))
    ga['origin'] = gb['origin'] = piv
    flicker(tr, ga, gb, .04 + i * .035, .34 + i * .035, s=1.2)
    bolts.append(group(f'bolt{i}', piv, [ga, gb], rotation=(-ang, 0, 0)))
built.append(m.save([group('root', O, [arc] + bolts)], [tr.anim('play', .8)]))

# 3. 물결 올려베기 — 대각선 아래→위 + 발밑 회오리
m, tr = Model('vfx_tide_rising_wave'), Track()
arc = slash_layers(m, tr, 'arc', (0, 0, -50), -70, 125, .02, .22, scale=1.05)
sw = swirl_layers(m, tr, 'swirl', (0, 0, 0), -300, 0, .45, scale=.8, grow=(.4, 1.15), c=[0, -8, 0])
built.append(m.save([group('root', O, [arc, sw])], [tr.anim('play', .85)]))

# 4. 관통 찌르기 — 칼끝에 모이는 빛(차징) → 앞으로 뻗는 줄기 + 나선 띠 + 끝 섬광
m, tr = Model('vfx_tide_pierce'), Track()
t_core, t_glow, t_rib = m.tex('spear_core', spear('core')), m.tex('spear_glow', spear('glow')), m.tex('spear_ribbon', spear('ribbon'))
mid = [0, 0, -20]
charge = glow_ball(m, 'charge', [0, 0, -4], 10)
life(tr, charge, 0, .12, .3, .36, s=1.0)
spark_a, spark_b = bolt_pair(m, 'spark', 'xy', [0, 0, -4], 14, 14, seeds=(31, 32))
flicker(tr, spark_a, spark_b, .05, .32, s=.9)
shaft = group('shaft', mid, [m.plane('shaft_core_side', 'yz', mid, 32, 8, t_core), m.plane('shaft_core_top', 'xz', mid, 8, 32, t_core),
                             m.plane('shaft_glow_side', 'yz', mid, 32, 14, t_glow), m.plane('shaft_glow_top', 'xz', mid, 14, 32, t_glow)])
tr.add(shaft, kf('scale', 0, 0, 0, 0)); tr.add(shaft, kf('scale', .3, .2, .2, .05)); tr.add(shaft, kf('scale', .36, 1, 1, 1.25))
tr.add(shaft, kf('scale', .6, .9, .9, 1.35)); tr.add(shaft, kf('scale', .75, 0, 0, 1.4))
rib_spin = group('ribbon_spin', mid, [m.plane('ribbon_side', 'yz', mid, 32, 12, t_rib), m.plane('ribbon_top', 'xz', mid, 12, 32, t_rib)])
for i in range(13):
    tr.add(rib_spin, kf('rotation', .3 + i * .04, 0, 0, -i * 45))
tr.add(rib_spin, kf('scale', 0, 0, 0, 0)); tr.add(rib_spin, kf('scale', .32, .3, .3, .1)); tr.add(rib_spin, kf('scale', .4, 1, 1, 1.2))
tr.add(rib_spin, kf('scale', .7, 1.1, 1.1, 1.3)); tr.add(rib_spin, kf('scale', .82, 0, 0, 1.3))
tip = glow_ball(m, 'tip', [0, 0, -42], 12)
life(tr, tip, .34, .38, .5, .62, s=1.2, s_end=1.6)
built.append(m.save([group('root', O, [charge, spark_a, spark_b, shaft, rib_spin, tip])], [tr.anim('play', .9)]))

# 5. 수평 회전베기 — 몸 주위를 휘감는 회오리 2겹
m, tr = Model('vfx_tide_whirl'), Track()
w1 = swirl_layers(m, tr, 'whirl_a', (0, 0, 0), -540, 0, .45, scale=1.1, grow=(.7, 1.2))
w2 = swirl_layers(m, tr, 'whirl_b', (12, 0, -8), -480, .08, .45, scale=.9, grow=(.6, 1.1), c=[0, -3, 0])
built.append(m.save([group('root', O, [w1, w2])], [tr.anim('play', .9)]))

# 6. 뇌운 회전베기 — 기울어진 회오리 + 머리 위 번개
m, tr = Model('vfx_tide_storm_whirl'), Track()
w1 = swirl_layers(m, tr, 'whirl', (18, 0, 10), -600, 0, .5, scale=1.1, grow=(.7, 1.25))
bolts = []
for i, yaw in enumerate((0, 60, 120)):
    c = [0, 18, 0]
    ga, gb = bolt_pair(m, f'sky{i}', 'xy', c, 32, 12, seeds=(40 + i, 50 + i))
    flicker(tr, ga, gb, .1 + i * .05, .5 + i * .05, s=1.1)
    bolts.append(group(f'sky{i}', c, [ga, gb], rotation=(0, yaw, 15)))
built.append(m.save([group('root', O, [w1] + bolts)], [tr.anim('play', 1.0)]))

# 7. 원형 소용돌이 — 정면에 세운 소용돌이 3겹 (반지름·속도 다름) + 중심광
m, tr = Model('vfx_tide_vortex'), Track()
fc = [0, 0, -20]
vs = [swirl_layers(m, tr, f'vortex{i}', (90, 0, 0), deg, lag, .6, scale=sc, grow=(.3, 1.0), fade=.25, c=fc)
      for i, (deg, sc, lag) in enumerate(((-720, 1.0, 0), (540, .75, .05), (-900, .5, .1)))]
center = glow_ball(m, 'center', fc, 12)
life(tr, center, .05, .2, .6, .8, s=.9, s_end=1.3)
built.append(m.save([group('root', O, vs + [center])], [tr.anim('play', 1.0)]))

# 8. 하단 쓸어베기 — 발목 높이의 넓은 수평 검기 + 물보라
m, tr = Model('vfx_tide_low_sweep'), Track()
arc = slash_layers(m, tr, 'arc', (0, 0, 0), 115, -115, 0, .24, scale=1.3, c=[0, -7, 0])
sp = m.tex('splash', splash())
spl = group('splash', [0, -9, 0], [group(f'splash_v{i}', [0, -9, 0], [m.plane(f'splash_{i}', 'xy', [0, -1, -14], 28, 16, sp)], rotation=(0, a, 0))
                                    for i, a in enumerate((-50, 0, 50))])
tr.add(spl, kf('scale', 0, 0, 0, 0)); tr.add(spl, kf('scale', .12, 1, .1, 1)); tr.add(spl, kf('scale', .3, 1.1, 1, 1.1)); tr.add(spl, kf('scale', .55, 1.2, 0, 1.2))
built.append(m.save([group('root', O, [arc, spl])], [tr.anim('play', .8)]))

# 9. 번개 내려찍기 — 하늘에서 떨어지는 번개 기둥 + 대각선 내려베기 + 바닥 충격 고리
m, tr = Model('vfx_tide_thunder_drop'), Track()
arc = slash_layers(m, tr, 'arc', (0, 0, 60), 120, -80, .12, .16, scale=1.05)
pc = [0, 10, -24]
pillar = []
for i, yaw in enumerate((0, 90)):
    ga, gb = bolt_pair(m, f'drop{i}', 'xy', pc, 32, 14, seeds=(60 + i, 70 + i))
    flicker(tr, ga, gb, .05, .45, s=1.0)
    pillar.append(group(f'drop{i}', pc, [ga, gb], rotation=(0, yaw, 90)))
drop = group('drop', pc, pillar)
tr.add(drop, kf('scale', 0, 1, 2.6, 1))
ring = swirl_layers(m, tr, 'impact', (0, 0, 0), -200, .14, .35, scale=.9, grow=(.2, 1.3), fade=.2, c=[0, -8.5, -24])
built.append(m.save([group('root', O, [arc, drop, ring])], [tr.anim('play', .85)]))

# 10. 물보라 올려베기 — 아래에서 위로 크게 올려베기 + 앞쪽 바닥에서 솟는 물보라 벽
m, tr = Model('vfx_tide_upper'), Track()
arc = slash_layers(m, tr, 'arc', (0, 0, -88), -110, 85, .05, .2, scale=1.15)
sp = m.tex('splash', splash())
sc = [0, -9, -12]
spl = group('splash', sc, [group(f'splash_v{i}', sc, [m.plane(f'splash_{i}', 'xy', [0, 1, -12], 32, 20, sp)], rotation=(0, a, 0))
                           for i, a in enumerate((-35, 0, 35))])
tr.add(spl, kf('scale', 0, 0, 0, 0)); tr.add(spl, kf('scale', .05, 1, 0, 1)); tr.add(spl, kf('scale', .22, 1, 1.2, 1))
tr.add(spl, kf('scale', .45, 1.1, 1.3, 1.1)); tr.add(spl, kf('scale', .65, 1.2, 0, 1.2))
built.append(m.save([group('root', O, [arc, spl])], [tr.anim('play', .85)]))

for b in built:
    print(f'{b.name}: {len(b.elements)} layers, {len(b.textures)} textures')
