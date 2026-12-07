# BetterModel .bbmodel 공용 빌더 (make_tide_blade.py 등에서 쓰던 헬퍼를 모음)
#   Model / group / kf / Track / life / spin / show / tri / plane_fwd / finish
# 좌표: 1px = 1/16블록 (모델 s 배율 곱), 앞 = -Z. 판(plane): 'xz' 수평(텍스처 위 = -Z) · 'xy' 정면 · 'yz' 옆면
import json, uuid, os, io, base64
import numpy as np
from PIL import Image

T = 256
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server', 'plugins', 'BetterModel', 'models')
UID = lambda: str(uuid.uuid4())
O = [0, 0, 0]

def data_uri(im):
    b = io.BytesIO(); im.save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()

class Model:
    def __init__(self, name, tex_size=T):
        self.name, self.elements, self.textures, self.tex_index, self.ts = name, [], [], {}, tex_size
    def tex(self, key, im):
        if key not in self.tex_index:
            w, h = im.size
            self.tex_index[key] = len(self.textures)
            self.textures.append({'path': '', 'name': key + '.png', 'folder': '', 'namespace': '', 'id': str(len(self.textures)),
                                  'group': '', 'width': w, 'height': h, 'uv_width': w, 'uv_height': h, 'particle': False,
                                  'use_as_default': False, 'layers_enabled': False, 'sync_to_project': '',
                                  'render_mode': 'emissive', 'render_sides': 'double', 'frame_time': 1,
                                  'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False, 'visible': True,
                                  'internal': True, 'saved': True, 'uuid': UID(), 'relative_path': '', 'source': data_uri(im)})
        return self.tex_index[key]
    def _uvfull(self, ti):
        t = self.textures[ti]; return [0, 0, t['uv_width'], t['uv_height']]
    def cube(self, name, f, t, faces, origin):
        el = {'name': name, 'box_uv': False, 'rescale': False, 'locked': False, 'render_order': 'default',
              'allow_mirror_modeling': True, 'from': f, 'to': t, 'autouv': 0, 'color': 0, 'origin': origin,
              'faces': {k: ({'uv': self._uvfull(faces[k]), 'texture': faces[k]} if k in faces else {'uv': [0, 0, 0, 0], 'texture': None})
                        for k in ['north', 'east', 'south', 'west', 'up', 'down']},
              'type': 'cube', 'uuid': UID()}
        self.elements.append(el); return el['uuid']
    def plane(self, name, kind, c, w, h, ti):
        cx, cy, cz = c
        if kind == 'xz': return self.cube(name, [cx - w / 2, cy, cz - h / 2], [cx + w / 2, cy, cz + h / 2], {'up': ti, 'down': ti}, c)
        if kind == 'xy': return self.cube(name, [cx - w / 2, cy - h / 2, cz], [cx + w / 2, cy + h / 2, cz], {'north': ti, 'south': ti}, c)
        if kind == 'yz': return self.cube(name, [cx, cy - h / 2, cz - w / 2], [cx, cy + h / 2, cz + w / 2], {'east': ti, 'west': ti}, c)
        raise ValueError(kind)
    def save(self, outliner, animations):
        m = {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': self.name,
             'model_identifier': '', 'visible_box': [1, 1, 0], 'variable_placeholders': '',
             'variable_placeholder_buttons': [], 'timeline_setups': [], 'resolution': {'width': T, 'height': T},
             'elements': self.elements, 'outliner': outliner, 'textures': self.textures, 'animations': animations}
        os.makedirs(MODELS, exist_ok=True)
        open(os.path.join(MODELS, self.name + '.bbmodel'), 'w').write(json.dumps(m))
        return self

def group(name, origin, children, rotation=(0, 0, 0)):
    return {'name': name, 'origin': list(origin), 'rotation': list(rotation), 'color': 0, 'uuid': UID(), 'export': True,
            'mirror_uv': False, 'isOpen': True, 'locked': False, 'visibility': True, 'autouv': 0, 'children': children}

def kf(ch, t, x, y, z):
    return {'channel': ch, 'data_points': [{'x': round(x, 3), 'y': round(y, 3), 'z': round(z, 3)}], 'uuid': UID(),
            'time': round(t, 3), 'color': -1, 'interpolation': 'linear'}

class Track:
    """본별 키프레임 모음 (같은 본에 animator 를 두 번 만들지 않게 한 곳에 모음)"""
    def __init__(self): self.keys = {}
    def add(self, g, k): self.keys.setdefault(g['uuid'], (g, []))[1].append(k)
    def anim(self, name, length, loop='once'):
        for _, ks in self.keys.values():
            ks.sort(key=lambda k: (k['channel'], k['time']))
            seen = set(); dedup = []
            for k in ks:                                   # 같은 채널·같은 시각 중복 제거 (나중 값 우선)
                key = (k['channel'], k['time'])
                if key in seen: dedup = [d for d in dedup if (d['channel'], d['time']) != key]
                seen.add(key); dedup.append(k)
            ks[:] = dedup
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

def spin(tr, g, axis, deg_per_s, t0, t1, step=.25):
    t = t0
    while t <= t1 + 1e-6:
        a = deg_per_s * (t - t0)
        tr.add(g, kf('rotation', t, *(a if ax == axis else 0 for ax in 'xyz'))); t += step

def show(tr, g, t_on, t_off, s=1.0):
    """본 켜기/끄기 (t_on~t_off 사이만 보임). 처음엔 0"""
    tr.add(g, kf('scale', 0, 0, 0, 0))
    if t_on - .01 > 0: tr.add(g, kf('scale', t_on - .01, 0, 0, 0))
    tr.add(g, kf('scale', t_on, s, s, s)); tr.add(g, kf('scale', t_off, s, s, s)); tr.add(g, kf('scale', t_off + .01, 0, 0, 0))

def tri(m, name, c, size, ti, angles=(0, 60, 120), flat=True):
    """같은 그림을 Y축 둘레 여러 각도 + 수평 판 (어느 방향에서 봐도 보이게)"""
    kids = [group(f'{name}_v{i}', c, [m.plane(f'{name}_{i}', 'xy', c, size, size, ti)], rotation=(0, a, 0)) for i, a in enumerate(angles)]
    if flat: kids.append(m.plane(f'{name}_flat', 'xz', c, size, size, ti))
    return group(name, c, kids)

def plane_fwd(m, name, c, w, h, ti):
    """Z축(앞뒤)을 따라 놓인 세로 판. 동쪽 면 UV를 뒤집어 양쪽에서 텍스처 왼쪽 = 앞(-Z)"""
    uid = m.plane(name, 'yz', c, w, h, ti)
    el = next(e for e in m.elements if e['uuid'] == uid)
    u = el['faces']['east']['uv']; el['faces']['east']['uv'] = [u[2], u[1], u[0], u[3]]
    return uid

def finish(m, tr, kids, anim='play', length=1.0, loop='once'):
    m.save([group('root', O, kids)], [tr.anim(anim, length, loop)])
    print(f'{m.name}: {len(m.elements)} layers, {len(m.textures)} textures, {len(tr.keys)} animated bones')
    return m
