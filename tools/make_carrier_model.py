# CARRIER 보스 BetterModel 모델 3종 생성 (명령어·item_display 없이 모델 본과 애니메이션만 사용)
#   vfx_carrier_core  : 금 간 코어 + halo·뜨거운 중심광·방사광(교차 판) + 빛 고리 2개 + 렌즈 플레어
#                       애니메이션 idle(루프) / exposed(페이즈 전환)
#   vfx_carrier_shock : 바닥으로 퍼지는 충격파 2겹 (burst)
#   vfx_carrier_beam  : 바닥 예고 원 → 빛기둥 낙하 → 착지 충격파 (strike)
# + 화면 플래시용 폰트 글리프 리소스팩 server/resourcepack/VFX_Glow (U+E000)
# 실행: python3 tools/make_carrier_model.py   (numpy, Pillow 필요)
import json, uuid, os, io, base64, shutil
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, '..', 'server', 'plugins', 'BetterModel', 'models')
GLOW_RP = os.path.join(HERE, '..', 'server', 'resourcepack', 'VFX_Glow')
rng = np.random.default_rng(7)
T = 256  # 모든 텍스처 256x256 (BetterModel 권장 512 이하)

# ---------------- 텍스처 ----------------
def grid(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1

def ramp(t, stops):
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops])
    return out

GOLD = [(0, (1, 1, .97)), (.25, (1, .95, .74)), (.55, (1, .83, .4)), (1, (1, .66, .22))]

def img(rgb, a):
    a = np.clip(a, 0, 1)
    arr = (np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1) * 255 + .5).astype(np.uint8)
    arr[a < 1 / 255] = 0
    return Image.fromarray(arr, 'RGBA')

u, v = grid(T, T)
r = np.sqrt(u * u + v * v)
th = np.arctan2(v, u)
edge = np.clip((1 - r) / .15, 0, 1)

def tex_halo():
    a = (.55 * np.exp(-(r / .22) ** 2) + .45 * np.exp(-(r / .55) ** 2) + .18 * np.exp(-r / .35)) * edge
    return img(ramp(r / .9, GOLD), a * .8)

def tex_hot():
    a = np.exp(-(r / .3) ** 2) * edge
    return img(ramp(r / .6, [(0, (1, 1, 1)), (.5, (1, .96, .82)), (1, (1, .8, .4))]), a)

def tex_rays():
    n = 2048
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    s = sum(rng.normal() / f ** .7 * np.cos(f * t + rng.uniform(0, 6.3)) for f in range(3, 40))
    s = (s - s.min()) / (s.max() - s.min())
    ray = s[((th + np.pi) / (2 * np.pi) * n).astype(int) % n] ** 3.5
    a = ray * np.exp(-r / .38) * np.clip(r / .12, 0, 1) * np.clip((1 - r) / .2, 0, 1) * 1.4
    return img(ramp(r, GOLD), a)

def tex_ring(dashes=False):
    if dashes:
        flow = np.clip(np.cos(5 * th), 0, 1) ** 3
        a = np.exp(-((r - .86) / .05) ** 2) * flow * .9 + .35 * np.exp(-((r - .7) / .012) ** 2) * (np.cos(24 * th) > .3)
        t = np.clip(1 - flow, 0, 1) * .6
    else:
        core = np.exp(-((r - .86) / .012) ** 2)
        glow = np.exp(-((r - .86) / .055) ** 2)
        a = core * .95 + glow * .45
        t = np.clip(1 - core, 0, 1) * .9
    return img(ramp(t, GOLD), a)

def tex_flare():
    a = np.exp(-(v / .1) ** 2) * (np.exp(-(np.abs(u) / .25) ** 1.2) * .9 + .25 * np.exp(-(np.abs(u) / .8) ** 2))
    a += .5 * np.exp(-(v / .03) ** 2) * np.exp(-(np.abs(u) / .5) ** 1.5)
    return img(ramp(np.abs(u), [(0, (1, 1, .95)), (.3, (1, .9, .65)), (1, (1, .6, .25))]), a)

def tex_shock():
    a = np.exp(-((r - .9) / .02) ** 2) + .5 * np.exp(-((r - .86) / .08) ** 2) * (r < .92) + .12 * np.clip(r / .9, 0, 1) ** 4 * (r < .9)
    return img(ramp(np.clip(1 - np.exp(-((r - .9) / .03) ** 2), 0, 1), GOLD), a)

def tex_warn():
    dash = (np.cos(16 * th) > -.2).astype(np.float32)
    a = np.exp(-((r - .9) / .025) ** 2) * dash + .18 * (r < .9) * (.6 + .4 * (r / .9) ** 3) + .6 * np.exp(-((r - .3) / .015) ** 2)
    return img(ramp(.6 + .4 * r, [(0, (1, .9, .5)), (.7, (1, .6, .15)), (1, (1, .35, .08))]), a)

def tex_beam():
    core = np.exp(-(u / .08) ** 2)
    glow = np.exp(-(u / .38) ** 2)
    yy = (v + 1) / 2
    streak = rng.random((1, T)).astype(np.float32)
    flow = .7 + .3 * np.sin(yy * 6 * 2 * np.pi + streak * 6.28)
    a = (core + .6 * glow * flow) * np.clip((1 - yy) / .06, 0, 1) * (.55 + .45 * (1 - yy))
    return img(ramp(np.clip(1 - core * 1.1, 0, 1) * .8, GOLD), a)

CRACKS = [((6, 8), (24, 22)), ((24, 22), (32, 18)), ((24, 22), (28, 40)), ((28, 40), (16, 54)),
          ((28, 40), (44, 48)), ((44, 48), (56, 58)), ((32, 18), (50, 10)), ((44, 48), (54, 30)),
          ((54, 30), (50, 10)), ((28, 40), (38, 30)), ((16, 54), (4, 60))]

def tex_core():
    y, x = np.mgrid[0:64, 0:64].astype(np.float32) + .5
    d = np.full(x.shape, 99.0, np.float32)
    for (ax, ay), (bx, by) in CRACKS:
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * dx, y - ay - t * dy))
    n = ((np.arange(64)[None, :] * 73856093) ^ (np.arange(64)[:, None] * 19349663)) % 7
    base = np.stack([26 + n * 2, 22 + n * 2, 30 + n * 3], -1).astype(np.float32) / 255
    e = np.minimum(np.minimum(x, y), np.minimum(64 - x, 64 - y))
    base = np.where((e < 2)[..., None], base * .4 + np.array([90, 70, 40]) / 255 * .6, base)
    g = np.exp(-(np.maximum(d - 1.8, 0) / 2.6) ** 2)[..., None]
    col = base * (1 - g * .85) + np.array([230, 140, 40]) / 255 * g * .85
    col = np.where((d < 1.8)[..., None], np.array([1, .84, .43]), col)
    col = np.where((d < .9)[..., None], np.array([1, .97, .84]), col)
    return img(col, np.ones(d.shape, np.float32)).resize((T, T), Image.NEAREST)

def data_uri(im):
    b = io.BytesIO(); im.save(b, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()

# ---------------- bbmodel 빌더 ----------------
U = lambda: str(uuid.uuid4())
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
                                  'internal': True, 'saved': True, 'uuid': U(), 'relative_path': '', 'source': data_uri(im)})
        return self.tex_index[key]
    def cube(self, name, f, t, faces, origin):
        el = {'name': name, 'box_uv': False, 'rescale': False, 'locked': False, 'render_order': 'default',
              'allow_mirror_modeling': True, 'from': f, 'to': t, 'autouv': 0, 'color': 0, 'origin': origin,
              'faces': {k: ({'uv': FULL, 'texture': faces[k]} if k in faces else {'uv': [0, 0, 0, 0], 'texture': None})
                        for k in ['north', 'east', 'south', 'west', 'up', 'down']},
              'type': 'cube', 'uuid': U()}
        self.elements.append(el)
        return el['uuid']
    # 판: 'xy'(세로, 정면) 'xz'(바닥과 평행) — 크기 w×h 픽셀, 중심 c
    def plane(self, name, kind, c, w, h, ti):
        cx, cy, cz = c
        if kind == 'xy':
            return self.cube(name, [cx - w / 2, cy - h / 2, cz], [cx + w / 2, cy + h / 2, cz], {'north': ti, 'south': ti}, c)
        return self.cube(name, [cx - w / 2, cy, cz - h / 2], [cx + w / 2, cy, cz + h / 2], {'up': ti, 'down': ti}, c)
    def save(self, outliner, animations):
        m = {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': self.name,
             'model_identifier': '', 'visible_box': [1, 1, 0], 'variable_placeholders': '',
             'variable_placeholder_buttons': [], 'timeline_setups': [], 'resolution': {'width': T, 'height': T},
             'elements': self.elements, 'outliner': outliner, 'textures': self.textures, 'animations': animations}
        open(os.path.join(MODELS, self.name + '.bbmodel'), 'w').write(json.dumps(m))
        print(self.name, len(self.elements), 'elements', len(self.textures), 'textures')

def group(name, origin, children, rotation=(0, 0, 0)):
    return {'name': name, 'origin': list(origin), 'rotation': list(rotation), 'color': 0, 'uuid': U(), 'export': True,
            'mirror_uv': False, 'isOpen': True, 'locked': False, 'visibility': True, 'autouv': 0, 'children': children}

def kf(ch, t, x, y, z):
    return {'channel': ch, 'data_points': [{'x': x, 'y': y, 'z': z}], 'uuid': U(), 'time': round(t, 3), 'color': -1,
            'interpolation': 'linear'}

def anim(name, loop, length, tracks):
    # tracks: [(group, [keyframes...]), ...]
    return {'uuid': U(), 'name': name, 'loop': loop, 'override': False, 'length': length, 'snapping': 20,
            'selected': False, 'anim_time_update': '', 'blend_weight': '', 'start_delay': '', 'loop_delay': '',
            'animators': {g['uuid']: {'name': g['name'], 'type': 'bone', 'keyframes': k} for g, k in tracks}}

def S(t, s):  # 균일 스케일 키프레임
    return kf('scale', t, s, s, s)

def glow_ball(m, name, c, size, ti):
    # 세로 판 4장(45도 간격) + 수평 판 1장 → 어느 각도에서 봐도 둥근 광원처럼 보이게
    kids = []
    for i, ang in enumerate([0, 45, 90, 135]):
        e = m.plane(f'{name}_{i}', 'xy', c, size, size, ti)
        kids.append(group(f'{name}_v{i}', c, [e], rotation=(0, ang, 0)))
    kids.append(m.plane(f'{name}_flat', 'xz', c, size, size, ti))
    return group(name, c, kids)

def spin_track(deg_per_s, length):
    n = int(round(length * 4))
    return [kf('rotation', i / 4, 0, deg_per_s * i / 4, 0) for i in range(n + 1)]

os.makedirs(MODELS, exist_ok=True)

# ---------------- 1. 코어 ----------------
C = 18  # 코어 중심 높이(px). model s=2.2 → 약 2.5블록
cen = [0, C, 0]
m = Model('vfx_carrier_core')
t_core = m.tex('core', tex_core())
t_halo = m.tex('halo', tex_halo())
t_hot = m.tex('hot', tex_hot())
t_rays = m.tex('rays', tex_rays())
t_ring = m.tex('ring', tex_ring())
t_dash = m.tex('ring_flow', tex_ring(True))
t_flare = m.tex('flare', tex_flare())

g_core = group('core', cen, [m.cube('core', [-8, C - 8, -8], [8, C + 8, 8], {k: t_core for k in ['north', 'east', 'south', 'west', 'up', 'down']}, cen)])
g_halo = glow_ball(m, 'halo', cen, 32, t_halo)
g_hot = glow_ball(m, 'hot', cen, 20, t_hot)
g_rays = group('rays', cen, [group(f'rays_v{i}', cen, [m.plane(f'rays_{i}', 'xy', cen, 32, 32, t_rays)], rotation=(0, a, 0))
                             for i, a in enumerate([0, 60, 120])])

def ring(name, size, tilt):
    spin = group(f'{name}_spin', cen, [m.plane(f'{name}_line', 'xz', cen, size, size, t_ring)])
    flow = group(f'{name}_flow', cen, [m.plane(f'{name}_flow', 'xz', cen, size, size, t_dash)])
    return group(f'{name}_tilt', cen, [spin, flow], rotation=tilt), spin, flow

g_ra, s_ra, f_ra = ring('ring_a', 28, (60, 0, 0))
g_rb, s_rb, f_rb = ring('ring_b', 32, (-35, 0, 55))
g_flare = group('flare', cen, [group('flare_a', cen, [m.plane('flare_a', 'xy', cen, 32, 4, t_flare)]),
                               group('flare_b', cen, [m.plane('flare_b', 'xy', cen, 32, 4, t_flare)], rotation=(0, 90, 0))])

L = 4
idle = anim('idle', 'loop', L, [
    (g_core, spin_track(22.5, L) + [kf('position', t, 0, [0, 1.2, 0, -1.2, 0][t], 0) for t in range(5)]),
    (g_halo, [S(0, 1.6), S(1, 1.85), S(2, 1.6), S(3, 1.85), S(4, 1.6)]),
    (g_hot, [S(0, 1.0), S(1, 1.15), S(2, 1.0), S(3, 1.15), S(4, 1.0)]),
    (g_rays, spin_track(-30, L) + [S(0, 2.4), S(2, 2.7), S(4, 2.4)]),
    (s_ra, spin_track(-90, L)), (f_ra, spin_track(180, L)),
    (s_rb, spin_track(90, L)), (f_rb, spin_track(-180, L)),
    (g_flare, [kf('scale', 0, 2.4, 1, 1), kf('scale', 1, 2.8, 1.15, 1), kf('scale', 2, 2.4, 1, 1),
               kf('scale', 3, 2.8, 1.15, 1), kf('scale', 4, 2.4, 1, 1)]),
])
E = 1.4
exposed = anim('exposed', 'once', E, [
    (g_core, [S(0, 1), S(.15, 1.35), S(E, 1), kf('rotation', 0, 0, 0, 0), kf('rotation', .7, 25, 90, 15), kf('rotation', E, 0, 180, 0)]),
    (g_halo, [S(0, 1.6), S(.12, 3.6), S(E, 1.6)]),
    (g_hot, [S(0, 1.0), S(.1, 2.4), S(E, 1.0)]),
    (g_rays, [S(0, 2.4), S(.12, 4.8), S(E, 2.4), kf('rotation', 0, 0, 0, 0), kf('rotation', E, 0, -120, 0)]),
    (s_ra, spin_track(-540, E)), (f_ra, spin_track(720, E)),
    (s_rb, spin_track(540, E)), (f_rb, spin_track(-720, E)),
    (g_flare, [kf('scale', 0, 2.4, 1, 1), kf('scale', .12, 5.5, 1.8, 1), kf('scale', E, 2.4, 1, 1)]),
])
m.save([g_core, g_rays, g_halo, g_hot, g_ra, g_rb, g_flare], [idle, exposed])

# ---------------- 2. 충격파 ----------------
o = [0, 0, 0]
m = Model('vfx_carrier_shock')
t_sh = m.tex('shock', tex_shock())
g1 = group('wave_a', o, [m.plane('wave_a', 'xz', [0, .5, 0], 32, 32, t_sh)])
g2 = group('wave_b', o, [m.plane('wave_b', 'xz', [0, .4, 0], 32, 32, t_sh)])
burst = anim('burst', 'once', 1.2, [
    (g1, [S(0, .1), S(.6, 6), kf('scale', .75, 6.6, 1, 6.6), S(.8, 0)]),
    (g2, [S(0, 0), S(.15, .1), S(.95, 9), kf('scale', 1.1, 9.8, 1, 9.8), S(1.15, 0)]),
])
m.save([g1, g2], [burst])

# ---------------- 3. 빛기둥 ----------------
m = Model('vfx_carrier_beam')
t_w, t_b, t_s = m.tex('warn', tex_warn()), m.tex('beam', tex_beam()), m.tex('impact', tex_shock())
g_w = group('warn', o, [m.plane('warn', 'xz', [0, .3, 0], 32, 32, t_w)])
g_b = group('beam', o, [group(f'beam_v{i}', o, [m.plane(f'beam_{i}', 'xy', [0, 16, 0], 16, 32, t_b)], rotation=(0, a, 0))
                        for i, a in enumerate([0, 45, 90, 135])])
g_i = group('impact', o, [m.plane('impact', 'xz', [0, .4, 0], 32, 32, t_s)])
strike = anim('strike', 'once', 2.4, [
    (g_w, [S(0, 0), S(.3, 1.2), S(1.0, 1.2), S(1.25, 0), kf('rotation', 0, 0, 0, 0), kf('rotation', 1.25, 0, 90, 0)]),
    (g_b, [S(0, 0), S(.98, 0), kf('scale', 1.02, .2, 8, .2), kf('scale', 1.12, 1.6, 8, 1.6), kf('scale', 1.9, 1.3, 8, 1.3), kf('scale', 2.3, 0, 8, 0)]),
    (g_i, [S(0, 0), S(1.0, 0), S(1.05, .3), S(1.5, 3.2), kf('scale', 1.6, 3.4, 1, 3.4), S(1.65, 0)]),
])
m.save([g_w, g_b, g_i], [strike])

# ---------------- 4. 화면 플래시 폰트 (VFX_Glow) ----------------
shutil.rmtree(GLOW_RP, ignore_errors=True)
fd = os.path.join(GLOW_RP, 'assets', 'umvfx', 'textures', 'font'); os.makedirs(fd)
Image.fromarray(np.dstack([np.full((16, 16), 255, np.uint8)] * 3 + [np.full((16, 16), 150, np.uint8)]), 'RGBA').save(os.path.join(fd, 'flash.png'))
dd = os.path.join(GLOW_RP, 'assets', 'minecraft', 'font'); os.makedirs(dd)
json.dump({'providers': [{'type': 'bitmap', 'file': 'umvfx:font/flash.png', 'height': 256, 'ascent': 140, 'chars': ['']}]},
          open(os.path.join(dd, 'default.json'), 'w'), indent=2)
json.dump({'pack': {'pack_format': 46, 'description': 'umvfx 화면 플래시 글리프 (U+E000)'}},
          open(os.path.join(GLOW_RP, 'pack.mcmeta'), 'w'), indent=2, ensure_ascii=False)
print('VFX_Glow font ok')
