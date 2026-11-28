# CARRIER 보스 코어 모델 생성 → server/plugins/BetterModel/models/vfx_carrier_core.bbmodel
# 금 간 어두운 코어 (애니메이션: idle 회전·부유, exposed 맥동). 빛 고리·광원은 VFX_Glow item_display
# 실행: python3 tools/make_carrier_model.py   (표준 라이브러리만 사용)
import json, uuid, zlib, struct, base64, math, os

def png(w, h, px):
    raw = b''.join(b'\x00' + bytes([c for x in range(w) for c in px(x, y)]) for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return 'data:image/png;base64,' + base64.b64encode(
        b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
        + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')).decode()

# 64x64 텍스처: 어두운 결정 표면 + 부드럽게 번지는 금빛 균열 (emissive)
CRACKS = [((6, 8), (24, 22)), ((24, 22), (32, 18)), ((24, 22), (28, 40)), ((28, 40), (16, 54)),
          ((28, 40), (44, 48)), ((44, 48), (56, 58)), ((32, 18), (50, 10)), ((44, 48), (54, 30)),
          ((54, 30), (50, 10)), ((28, 40), (38, 30)), ((16, 54), (4, 60))]

def seg_dist(px, py, a, b):
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def tex(x, y):
    d = min(seg_dist(x + .5, y + .5, a, b) for a, b in CRACKS)
    n = ((x * 73856093) ^ (y * 19349663)) % 7
    base = (26 + n * 2, 22 + n * 2, 30 + n * 3)
    edge = min(x, y, 63 - x, 63 - y)
    if edge < 2: base = mix(base, (90, 70, 40), .6)
    if d < .9: return (255, 248, 215, 255)
    if d < 1.8: return (255, 214, 110, 255)
    g = math.exp(-((d - 1.8) / 2.6) ** 2)
    return mix(base, (230, 140, 40), g * .85) + (255,)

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
CORE_UV = [0, 0, 64, 64]
core = cube('core', [-8, C - 8, -8], [8, C + 8, 8], {k: CORE_UV for k in ['north', 'east', 'south', 'west', 'up', 'down']})
g_core = group('core', [0, C, 0], [core['uuid']])
outliner = [g_core]

def animator(g, kfs): return {g['uuid']: {'name': g['name'], 'type': 'bone', 'keyframes': kfs}}

def anim(name, loop, length, animators):
    a = {'uuid': U(), 'name': name, 'loop': loop, 'override': False, 'length': length, 'snapping': 20,
         'selected': False, 'anim_time_update': '', 'blend_weight': '', 'start_delay': '', 'loop_delay': '',
         'animators': {}}
    for x in animators: a['animators'].update(x)
    return a

# idle: 코어가 천천히 회전하며 살짝 떠오름 (4초 루프)
idle = anim('idle', 'loop', 4, [
    animator(g_core, [kf('rotation', t, 0, 22.5 * t, 0) for t in range(5)]
             + [kf('position', t, 0, [0, 1.2, 0, -1.2, 0][t], 0) for t in range(5)]),
])
# exposed: 페이즈 전환 시 코어가 커졌다 돌아옴, 고리는 빠르게 회전 (1.2초)
exposed = anim('exposed', 'once', 1.2, [
    animator(g_core, [kf('scale', 0, 1, 1, 1), kf('scale', .2, 1.35, 1.35, 1.35), kf('scale', 1.2, 1, 1, 1),
                      kf('rotation', 0, 0, 0, 0), kf('rotation', .6, 25, 90, 15), kf('rotation', 1.2, 0, 180, 0)]),
])

name = 'vfx_carrier_core'
model = {'meta': {'format_version': '4.10', 'model_format': 'free', 'box_uv': False}, 'name': name,
         'model_identifier': '', 'visible_box': [1, 1, 0], 'variable_placeholders': '',
         'variable_placeholder_buttons': [], 'timeline_setups': [], 'resolution': {'width': 64, 'height': 64},
         'elements': [core], 'outliner': outliner,
         'textures': [{'path': '', 'name': name + '.png', 'folder': '', 'namespace': '', 'id': '0', 'group': '',
                       'width': 64, 'height': 64, 'uv_width': 64, 'uv_height': 64, 'particle': False,
                       'use_as_default': False, 'layers_enabled': False, 'sync_to_project': '',
                       'render_mode': 'emissive', 'render_sides': 'auto', 'frame_time': 1, 'frame_order_type': 'loop',
                       'frame_order': '', 'frame_interpolate': False, 'visible': True, 'internal': True,
                       'saved': False, 'uuid': U(), 'relative_path': '', 'source': png(64, 64, tex)}],
         'animations': [idle, exposed]}

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, '..', 'server', 'plugins', 'BetterModel', 'models', name + '.bbmodel')
open(out, 'w').write(json.dumps(model))
print(out)
