# CARRIER 보스 코어 모델 생성 → server/plugins/BetterModel/models/vfx_carrier_core.bbmodel
# 금 간 어두운 코어 + 기울어진 빛 고리 2개 (애니메이션: idle 회전, exposed 맥동)
# 실행: python3 tools/make_carrier_model.py   (표준 라이브러리만 사용)
import json, uuid, zlib, struct, base64, math, os

def png(w, h, px):
    raw = b''.join(b'\x00' + bytes([c for x in range(w) for c in px(x, y)]) for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return 'data:image/png;base64,' + base64.b64encode(
        b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
        + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')).decode()

# 64x32 텍스처: 왼쪽 32x32 = 코어 면(어두운 판 + 금빛 균열), 오른쪽 32x32 = 빛 고리
CRACKS = [((3, 4), (12, 11)), ((12, 11), (16, 9)), ((12, 11), (14, 20)), ((14, 20), (8, 27)),
          ((14, 20), (22, 24)), ((22, 24), (28, 29)), ((16, 9), (25, 5)), ((22, 24), (27, 15)), ((27, 15), (25, 5))]

def seg_dist(px, py, a, b):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

def tex(x, y):
    if x < 32:
        d = min(seg_dist(x + .5, y + .5, a, b) for a, b in CRACKS)
        if d < 0.55: return (255, 236, 150, 255)
        if d < 1.05: return (235, 170, 40, 255)
        edge = min(x, y, 31 - x, 31 - y)
        if edge < 1: return (70, 62, 52, 255)
        n = (x * 7 + y * 13) % 5
        return (32 + n * 3, 30 + n * 3, 34 + n * 3, 255)
    cx, cy = x - 32 - 15.5, y - 15.5
    d = math.hypot(cx, cy)
    a = math.atan2(cy, cx)
    if 13.2 <= d <= 15.6 and math.cos(a * 6) > -0.55: return (255, 225, 90, 255)
    if 10.6 <= d <= 11.6: return (255, 200, 60, 255)
    return (0, 0, 0, 0)

U = lambda: str(uuid.uuid4())

def cube(name, f, t, faces):
    return {'name': name, 'box_uv': False, 'rescale': False, 'locked': False, 'render_order': 'default',
            'allow_mirror_modeling': True, 'from': f, 'to': t, 'autouv': 0, 'color': 0, 'origin': [0, 0, 0],
            'faces': {k: {'uv': v, 'texture': 0} for k, v in faces.items()}, 'type': 'cube', 'uuid': U()}

def group(name, origin, children, rotation=(0, 0, 0)):
    return {'name': name, 'origin': origin, 'rotation': list(rotation), 'color': 0, 'uuid': U(), 'export': True,
            'mirror_uv': False, 'isOpen': True, 'locked': False, 'visibility': True, 'autouv': 0, 'children': children}

def kf(ch, t, x, y, z):
    return {'channel': ch, 'data_points': [{'x': x, 'y': y, 'z': z}], 'uuid': U(), 'time': t, 'color': -1,
            'interpolation': 'linear'}

C = 18  # 코어 중심 높이 (픽셀, 16px = 1블록, model s=2.2 적용 시 약 2.5블록)
CORE_UV = [0, 0, 32, 32]
RING_UV = [32, 0, 64, 32]
core = cube('core', [-8, C - 8, -8], [8, C + 8, 8], {k: CORE_UV for k in ['north', 'east', 'south', 'west', 'up', 'down']})
ring_a = cube('ring_a', [-14, C - 0.1, -14], [14, C + 0.1, 14], {'up': RING_UV, 'down': RING_UV,
              **{k: [32, 0, 33, 1] for k in ['north', 'east', 'south', 'west']}})
ring_b = cube('ring_b', [-16, C - 0.1, -16], [16, C + 0.1, 16], {'up': RING_UV, 'down': RING_UV,
              **{k: [32, 0, 33, 1] for k in ['north', 'east', 'south', 'west']}})

g_core = group('core', [0, C, 0], [core['uuid']])
g_spin_a = group('spin_a', [0, C, 0], [ring_a['uuid']])
g_spin_b = group('spin_b', [0, C, 0], [ring_b['uuid']])
g_tilt_a = group('tilt_a', [0, C, 0], [g_spin_a], rotation=(60, 0, 0))
g_tilt_b = group('tilt_b', [0, C, 0], [g_spin_b], rotation=(-35, 0, 55))
outliner = [g_core, g_tilt_a, g_tilt_b]

def animator(g, kfs): return {g['uuid']: {'name': g['name'], 'type': 'bone', 'keyframes': kfs}}

def anim(name, loop, length, animators):
    a = {'uuid': U(), 'name': name, 'loop': loop, 'override': False, 'length': length, 'snapping': 20,
         'selected': False, 'anim_time_update': '', 'blend_weight': '', 'start_delay': '', 'loop_delay': '',
         'animators': {}}
    for x in animators: a['animators'].update(x)
    return a

# idle: 고리 A/B 반대 방향 회전, 코어는 천천히 회전 (4초 루프)
idle = anim('idle', 'loop', 4, [
    animator(g_spin_a, [kf('rotation', t, 0, -90 * t, 0) for t in range(5)]),
    animator(g_spin_b, [kf('rotation', t, 0, 180 * t, 0) for t in range(5)]),
    animator(g_core, [kf('rotation', t, 0, 22.5 * t, 0) for t in range(5)]),
])
# exposed: 페이즈 전환 시 코어가 커졌다 돌아옴, 고리는 빠르게 회전 (1.2초)
exposed = anim('exposed', 'once', 1.2, [
    animator(g_core, [kf('scale', 0, 1, 1, 1), kf('scale', .2, 1.35, 1.35, 1.35), kf('scale', 1.2, 1, 1, 1)]),
    animator(g_spin_a, [kf('rotation', 0, 0, 0, 0), kf('rotation', .6, 0, -180, 0), kf('rotation', 1.2, 0, -360, 0)]),
    animator(g_spin_b, [kf('rotation', 0, 0, 0, 0), kf('rotation', .6, 0, 180, 0), kf('rotation', 1.2, 0, 360, 0)]),
])

name = 'vfx_carrier_core'
model = {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': name,
         'model_identifier': '', 'visible_box': [1, 1, 0], 'variable_placeholders': '',
         'variable_placeholder_buttons': [], 'timeline_setups': [], 'resolution': {'width': 64, 'height': 32},
         'elements': [core, ring_a, ring_b], 'outliner': outliner,
         'textures': [{'path': '', 'name': name + '.png', 'folder': '', 'namespace': '', 'id': '0', 'group': '',
                       'width': 64, 'height': 32, 'uv_width': 64, 'uv_height': 32, 'particle': False,
                       'use_as_default': False, 'layers_enabled': False, 'sync_to_project': '',
                       'render_mode': 'emissive', 'render_sides': 'auto', 'frame_time': 1, 'frame_order_type': 'loop',
                       'frame_order': '', 'frame_interpolate': False, 'visible': True, 'internal': True,
                       'saved': False, 'uuid': U(), 'relative_path': '', 'source': png(64, 32, tex)}],
         'animations': [idle, exposed]}

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, '..', 'server', 'plugins', 'BetterModel', 'models', name + '.bbmodel')
open(out, 'w').write(json.dumps(model))
print(out)
