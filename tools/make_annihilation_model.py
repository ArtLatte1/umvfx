"""Generate the BetterModel 2.2.0 annihilation effect. Requires numpy and Pillow."""
import base64
import io
import json
import math
import os
import uuid

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.join(HERE, '..', 'server', 'plugins', 'BetterModel', 'models')
T = 256
rng = np.random.default_rng(2026)
Y, X = np.mgrid[:T, :T].astype(np.float32)
u = (X + .5) / T * 2 - 1
v = (Y + .5) / T * 2 - 1
r = np.hypot(u, v)
theta = np.arctan2(v, u)

def energy(core, halo):
    alpha = np.clip(core + halo, 0, 1)
    white = np.divide(core, alpha, out=np.zeros_like(alpha), where=alpha > .001).clip(0, 1)
    rgb = np.stack((.20 + .80 * white, .73 + .27 * white, np.ones_like(white)), axis=-1)
    pixels = (np.dstack((rgb, alpha)) * 255 + .5).astype(np.uint8)
    pixels[pixels[..., 3] < 3] = 0
    return Image.fromarray(pixels, 'RGBA')

def polar(radius, angle):
    return T / 2 + radius * math.cos(angle), T / 2 + radius * math.sin(angle)

def inscribe(draw, radius, count):
    glyphs = (
        [(-3, -2), (1, -3), (3, 0), (-1, 3), (-3, -2)],
        [(-3, 0), (0, -3), (3, 0), (1, 2), (-1, 1)],
        [(-3, -3), (-1, 2), (2, 3), (1, -1), (3, -2)],
        [(-3, 2), (0, -3), (3, 2), (0, 1), (-3, 2)],
    )
    for i in range(count):
        angle = math.tau * i / count
        x, y = polar(radius, angle)
        c, s = math.cos(angle), math.sin(angle)
        path = [(x + a * c - b * s, y + a * s + b * c)
                for a, b in glyphs[i % len(glyphs)]]
        draw.line(path, fill=238, width=1)

def seal(kind):
    mask = Image.new('L', (T, T))
    d = ImageDraw.Draw(mask)
    rings = {'ground': (119, 102, 83), 'sky': (118, 96), 'rune': (114, 101)}
    for radius in rings[kind]:
        d.ellipse((128-radius, 128-radius, 128+radius, 128+radius),
                  outline=255 if radius == rings[kind][0] else 178, width=2 if kind == 'ground' else 1)
    inscribe(d, {'ground': 111, 'sky': 108, 'rune': 108}[kind], 60)
    if kind == 'ground':
        tips = [polar(83, -math.pi / 2 + i * math.tau / 5) for i in range(5)]
        d.line([tips[i] for i in (0, 2, 4, 1, 3, 0)], fill=255, width=2)
        for i, (x, y) in enumerate(tips):
            d.ellipse((x-9, y-9, x+9, y+9), outline=255, width=2)
            a = -math.pi/2 + i*math.tau/5
            d.line((polar(32, a), polar(100, a)), fill=144)
        d.ellipse((112, 112, 144, 144), outline=232, width=1)
    if kind == 'sky':
        for i in range(6):
            a = i * math.tau / 6
            d.line([polar(66+18*math.cos(k*math.pi/24), a-.36+.72*k/24)
                    for k in range(25)], fill=241, width=2)
    core = np.asarray(mask, dtype=np.float32) / 255
    halo = np.asarray(mask.filter(ImageFilter.GaussianBlur(2.7)), dtype=np.float32) / 255
    return energy(core, halo * 1.4)

def beam_texture():
    streak = rng.uniform(.72, 1.0, (1, T))
    cutoff = np.clip((1 - np.abs(v)) * 8, 0, 1)
    core = np.exp(-(u / .16) ** 2) * cutoff
    halo = np.exp(-(u / .54) ** 2) * streak * .70 * cutoff
    return energy(core, halo)

def curtain_texture():
    height = rng.uniform(.17, .96, (1, T))
    strength = rng.uniform(.14, .86, (1, T))
    above = (1 - v) / 2
    edge = np.clip((1 - np.abs(u)) * 12, 0, 1)
    ray = np.maximum(0, 1 - above / height) ** 1.8 * strength * edge
    foot = np.exp(-(above / .055) ** 2) * edge
    return energy(ray + foot * .58, foot * .29 + ray * .18)

def wave_texture():
    core = np.exp(-((r - .92) / .013) ** 2)
    halo = .5 * np.exp(-((r - .88) / .055) ** 2) * np.clip((1 - r) * 17, 0, 1)
    return energy(core, halo)

def spark_texture():
    core = np.clip(np.exp(-(u / .058) ** 2 - (v / .40) ** 2)
                   + np.exp(-(v / .053) ** 2 - (u / .38) ** 2), 0, 1)
    return energy(core, .32 * np.exp(-(r / .42) ** 2))


def data_uri(im):
    b = io.BytesIO(); im.save(b, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()

# ---------------- bbmodel 빌더 ----------------
ids = iter(range(10000))
def U():
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'umvfx/vfx_annihilation/{next(ids)}'))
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


# All meshes are small planes. Model scale 4 converts four pixels to one block.
m = Model('vfx_annihilation')
o = [0, 0, 0]
planes = {name: m.tex(name, image) for name, image in (
    ('ground_seal', seal('ground')), ('sky_seal', seal('sky')), ('rune_seal', seal('rune')),
    ('pillar', beam_texture()), ('light_curtain', curtain_texture()),
    ('shockwave', wave_texture()), ('starlight', spark_texture()),
)}

def flat(name, y, texture):
    center = [0, y, 0]
    return group(name, center, [m.plane(name, 'xz', center, 32, 32, planes[texture])])

ground = flat('ground_circle', .55, 'ground_seal')
sky = [flat(f'sky_circle_{i}', y, 'sky_seal') for i, y in enumerate((48, 96, 156), 1)]
ring_parts = []
for name, height, tilt in [('rune_ring_a', 42, (62, 0, 14)), ('rune_ring_b', 70, (-35, 0, 57))]:
    inner = flat(name + '_spin', height, 'rune_seal')
    ring_parts.append((group(name, inner['origin'], [inner], rotation=tilt), inner))

pillar = group('pillar', [0, 288, 0], [
    group(f'pillar_v{i}', [0, 288, 0],
          [m.plane(f'pillar_v{i}', 'xy', [0, 272, 0], 20, 32, planes['pillar'])],
          rotation=(0, angle, 0))
    for i, angle in enumerate((0, 45, 90, 135))
])
wall = []
for i in range(24):
    angle = math.tau * i / 24
    c = [round(13.55 * math.sin(angle), 4), 0, round(13.55 * math.cos(angle), 4)]
    tile = m.plane(f'curtain_{i}', 'xy', [c[0], 8, c[2]], 3.67, 16, planes['light_curtain'])
    wall.append(group(f'curtain_{i}', c, [tile], rotation=(0, i * 15, 0)))
curtain = group('curtain', o, wall)
wave = flat('shockwave', .85, 'shockwave')
spark_parts = []
for i in range(9):
    angle = i * 2.399963
    c = [round(math.sin(angle) * (6 + i), 4), 12 + i * 15, round(math.cos(angle) * (6 + i), 4)]
    spark_parts.append(glow_ball(m, f'star_{i}', c, 5.5, planes['starlight']))

CAST, FIRE, FADE = 2.0, 1.5, .8
def axes(frames):
    return [kf('scale', t, *values) for t, values in frames]

def slide(frames):
    return [kf('position', t, 0, dy, 0) for t, dy in frames]

def spin_from(speed, duration, start=0):
    samples = spin_track(speed, duration)
    if samples[-1]['time'] < duration:
        samples.append(kf('rotation', duration, 0, speed * duration, 0))
    while samples[-1]['time'] > duration:
        samples.pop()
    if samples[-1]['time'] != duration:
        samples.append(kf('rotation', duration, 0, speed * duration, 0))
    for item in samples:
        item['data_points'][0]['y'] += start
    return samples

def floor_scale(t, s):
    return kf('scale', t, s, 1, s)

cast, fire, fade = [], [], []
for g, size, start, end, lift, speed in [
    (ground, 7.50, 0, .62, 0, -14),
    *[(g, s, a, b, h, w) for g, s, a, b, h, w in zip(
        sky, (4.85, 3.22, 1.85), (.37, .65, .92), (1.12, 1.45, 1.75), (24, 34, 42), (24, -35, 49))],
]:
    cast.append((g, [floor_scale(0,.001), floor_scale(start + .025,.001),
                     floor_scale(end,size), floor_scale(CAST,size)]
                     + slide([(0,-lift),(start+.025,-lift),(end,0)]) + spin_from(speed,CAST)))
    fire.append((g, [floor_scale(0,size), floor_scale(.14,size*1.05), floor_scale(.48,size)]
                     + spin_from(speed,FIRE,speed*CAST)))
    fade.append((g, [floor_scale(0,size), floor_scale(FADE,.001)]
                     + slide([(0,0),(FADE,-lift*.25)]) + spin_from(speed,FADE,speed*(CAST+FIRE))))

for (_, g), size, speed in zip(ring_parts, (4.9, 3.9), (122, -148)):
    cast.append((g, [S(0,.001), S(.66,.001), S(1.5,size)] + spin_from(speed,CAST)))
    fire.append((g, [S(0,size), S(.11,size*1.10), S(.45,size)] + spin_from(speed,FIRE,speed*CAST)))
    fade.append((g, [S(0,size), S(FADE,.001)] + spin_from(speed,FADE,speed*(CAST+FIRE))))

# The pillar is anchored at its top. Raising the Y scale drops its lower end to the ground.
# Keep collapsed planes parked slightly off the center until the next state starts.
for g in [pillar, curtain, wave]:
    cast.append((g, [S(0,.001), S(CAST,.001)]))
fire.extend([
    (pillar, axes([(0,(.001,.001,.001)),(.05,(.12,.10,.12)),(.17,(1.40,9,1.40)),
                   (.38,(.90,9,.90)),(.88,(.74,9,.74)),(FIRE,(.28,9,.28))])),
    (curtain, axes([(0,(.001,.001,.001)),(.09,(7.90,.003,7.90)),(.32,(7.90,1.65,7.90)),
                    (.75,(7.90,1.28,7.90)),(FIRE,(7.90,.48,7.90))])),
    (wave, [floor_scale(0,.001), floor_scale(.13,.001), floor_scale(.32,2.4),
            floor_scale(.82,9.23), floor_scale(.85,.001)]),
])
fade.extend([
    (pillar, axes([(0,(.28,9,.28)),(.53,(.08,6,.08)),(FADE,(.001,.001,.001))])),
    (curtain, axes([(0,(7.90,.48,7.90)),(.68,(7.90,.001,7.90)),(FADE,(.001,.001,.001))])),
    (wave, [S(0,.001),S(FADE,.001)]),
])

for i, g in enumerate(spark_parts):
    lead = .16 + i * .052
    cast.append((g, [S(0,.001),S(CAST,.001)]))
    fire.append((g, [S(0,.001), S(lead,.001), S(lead+.13,.65+(i%3)*.24),
                     S(lead+.43,.40), S(lead+.65,.001)] + slide([(0,-14),(FIRE,60)])))
    fade.append((g, [S(0,.001),S(FADE,.001)]))

os.makedirs(MODELS, exist_ok=True)
m.save([ground, *sky, *(parent for parent, _ in ring_parts), pillar, curtain, wave, *spark_parts],
       [anim('cast','hold',CAST,cast), anim('fire','hold',FIRE,fire), anim('fade','once',FADE,fade)])
