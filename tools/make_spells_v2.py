# 마법 7종 재제작 (서클 체계 · E 스타일 마법진 · 픽셀 프레임 애니메이션)
#   2서클: 비전 창(방출) · 서리 파동(전방 광역) · 영혼 베기(근접) · 번개(지정 지점)
#   3서클: 불꽃 폭발(자기 중심 광역) · 빙결 연사(방출 5연발)
#   5서클: 대규모 섬멸(그려지는 바닥 마법진 + 하늘 3층 + 빛기둥 + 폭발 + 깎이며 소멸)
# 폭발·번개·베기 같은 프레임 애니는 vfx_specs/*.json (spritefx) → flipbook.py 로 본마다 한 장씩 교체 재생
# 모든 운반 몹 s=2 (1px = 0.125블록, 1블록 = 8px). 앞 = -Z
# 실행: python3 tools/make_spells_v2.py   (spritefx 빌드가 build/fx/ 에 캐시됨)
import math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bbm import Model, Track, group, kf, life, spin, show, tri, plane_fwd, finish, O, T
from circle_lib import e_circle, e_glow, e_reveal, e_erode, e_grid, PIXEL_PALETTES
import flipbook as fb

BPX = 8                       # 1블록 = 8px (s=2)
EYE = [0, 13, -9]             # 화면 앞 방출 마법진 위치 (눈높이 1.6블록, 앞 1.1블록)
FX = {}
def fx(name, n, skip_dark=True):
    if name not in FX: FX[name] = fb.build(name)
    fr, du, an, sz = FX[name]
    return fb.pick(fr, du, n, skip_dark), an

def pal(name): return [np.array(c, np.float32) / 255 for c in PIXEL_PALETTES[name]]
def up(arr, out=256):
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA').resize((out, out), Image.NEAREST)

def soft_glow(rgb, k=.8):
    y, x = np.mgrid[0:T, 0:T].astype(np.float32)
    R = np.hypot((x + .5) / T * 2 - 1, (y + .5) / T * 2 - 1)
    a = (np.exp(-(R / .35) ** 2) * .9 + .4 * np.exp(-(R / .7) ** 2)) * np.clip((1 - R) / .2, 0, 1) * k
    arr = np.zeros((T, T, 4), np.float32); arr[..., :3] = rgb; arr[..., 3] = a
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA')

def px_motes(p, g=32, n=22, seed=0):
    r = np.random.default_rng(seed); a = np.zeros((g, g, 4), np.float32)
    for _ in range(n):
        x, y = r.integers(2, g - 2, 2); c = p[int(r.choice([0, 1, 1, 2]))]
        a[y, x, :3] = c; a[y, x, 3] = 1
        if r.random() < .3: a[y - 1, x, :3] = p[2]; a[y - 1, x, 3] = .8
    return up(a)

def px_spike(p, g=48, h=12, crystal=False, vertical=False):
    """창/얼음 가시: 왼쪽 = 앞(뾰족), 오른쪽 = 뒤. vertical 이면 위 = 앞"""
    a = np.zeros((g, g, 4), np.float32); c = g / 2
    for x in range(g):
        t = x / (g - 1)
        if crystal: half = (t / .35) * 4 if t < .35 else 4 - (t - .35) * 3.2
        else:       half = (t / .25) * 2.6 if t < .25 else (1.4 if t < .92 else 2.4)
        half = max(0, half)
        for y in range(g):
            d = abs(y + .5 - c)
            if d < half:
                col = p[0] if d < half * .35 else (p[1] if d < half * .7 else p[2])
                if crystal and (x + y) % 7 == 0: col = p[0]
                a[y, x, :3] = col; a[y, x, 3] = 1
            elif d < half + 1 and half > 0:
                a[y, x, :3] = p[3]; a[y, x, 3] = .7
    if vertical: a = np.transpose(a, (1, 0, 2))
    return up(a)

# ---------------- 공용 조각 ----------------
def front_circle(m, tr, tier, palette, dia, t_open, t_release, t_end, pulses=()):
    """화면 앞 방출 마법진 (E 스타일) — 열림·펄스(발사 순간)·사라짐"""
    size = dia * BPX
    c = list(EYE)
    g = group('front', c, [m.plane('front_c', 'xy', c, size, size, m.tex(f'front_{tier}_{palette}', e_circle(tier, dia, palette=palette))),
                           m.plane('front_g', 'xy', [c[0], c[1], c[2] - .15], size, size, m.tex(f'front_{tier}_{palette}_g', e_glow(tier, dia, palette=palette)))])
    spin(tr, g, 'z', 200, 0, t_end)
    keys = [(0, 0), (t_open * .7, 1.12), (t_open, 1)]
    for p in (pulses or (t_release,)):
        keys += [(p - .03, 1), (p + .04, 1.25), (p + .12, 1)]
    keys += [(t_end - .15, 1.1), (t_end, 0)]
    for t, s in keys: tr.add(g, kf('scale', round(t, 3), s, s, s))
    return g

def ground_circle(m, tr, name, tier, palette, dia, t_open, t_fade, t_end, y=.2, spin_deg=40, draw=False, erode=False):
    """바닥 마법진 (E 스타일). draw=True 면 그려지는 단계, erode=True 면 바깥부터 깎여 사라짐. → 그룹"""
    size = min(32, dia * BPX); sc = dia * BPX / size
    grid = e_grid(dia)
    base = e_circle(tier, dia, palette=palette)
    glow = group(f'{name}_glow', O, [m.plane(f'{name}_glow', 'xz', [0, y - .1, 0], size, size, m.tex(f'{name}_glow', e_glow(tier, dia, palette=palette)))])
    life(tr, glow, t_open * .4, t_open, t_fade, t_end, s=sc * 1.05, s_end=sc * 1.12)
    stages = []
    if draw:
        fs = (.12, .3, .5, .7, .88)
        step = t_open / (len(fs) + 1)
        for k, f in enumerate(fs):
            g = group(f'{name}_d{k}', O, [m.plane(f'{name}_d{k}', 'xz', [0, y, 0], size, size, m.tex(f'{name}_d{k}', e_reveal(base, f, grid)))])
            show(tr, g, .05 + k * step, .05 + (k + 1) * step - .01); stages.append(g)
        t_full = .05 + len(fs) * step
    else:
        t_full = 0
    main = group(f'{name}_s0', O, [m.plane(f'{name}_s0', 'xz', [0, y, 0], size, size, m.tex(f'{name}_s0', base))])
    if draw: show(tr, main, t_full, t_fade if erode else t_end - .01)
    else:
        tr.add(main, kf('scale', 0, 0, 0, 0)); tr.add(main, kf('scale', t_open * .7, 1.08, 1.08, 1.08)); tr.add(main, kf('scale', t_open, 1, 1, 1))
        tr.add(main, kf('scale', t_fade, 1, 1, 1)); tr.add(main, kf('scale', t_end, 0 if not erode else 1, 0 if not erode else 1, 0 if not erode else 1))
    stages.append(main)
    if erode:
        cuts = (.8, .6, .4, .2)
        st = (t_end - t_fade) / len(cuts)
        for k, cut in enumerate(cuts):
            g = group(f'{name}_e{k}', O, [m.plane(f'{name}_e{k}', 'xz', [0, y, 0], size, size, m.tex(f'{name}_e{k}', e_erode(base, cut, grid, seed=k)))])
            show(tr, g, t_fade + k * st + .01, t_fade + (k + 1) * st); stages.append(g)
    sp = group(f'{name}_spin', O, stages)
    spin(tr, sp, 'y', spin_deg, 0, t_end)
    tr.add(sp, kf('scale', 0, sc, sc, sc)); tr.add(sp, kf('scale', t_end, sc, sc, sc))
    return group(name, O, [glow, sp])

def flip(m, tr, name, fxname, n, center, size, t0, speed=1.0, mode='center', angles=(0, 60, 120), flat=False, xform=None, skip_dark=True):
    sel, an = fx(fxname, n, skip_dark)
    g, t_end = fb.add_flipbook(m, tr, name, center, size, sel, t0, speed, mode, angles, flat, an, xform)
    return g, t_end

# =====================================================================
# 2서클 · 비전 창 (방출형): 화면 앞 2서클 마법진 0.6초 충전 → 픽셀 창 발사 → 착탄 스파크 플립북
# =====================================================================
A = pal('arcane')
m, tr = Model('vfx_c2_lance_cast'), Track()
fc = front_circle(m, tr, 2, 'arcane', 1.5, .15, .6, .9)
core = tri(m, 'charge', list(EYE), 6, m.tex('glow', soft_glow((.5, .75, 1), .9)), angles=(0, 90), flat=False)
for t, s in ((0, 0), (.15, .3), (.55, 1.2), (.62, 1.7), (.7, 0)): tr.add(core, kf('scale', t, s, s, s))
finish(m, tr, [fc, core], 'play', .9)

m, tr = Model('vfx_c2_lance'), Track()
side, top = m.tex('lance_side', px_spike(A)), m.tex('lance_top', px_spike(A, vertical=True))
body = group('body', O, [plane_fwd(m, 'lance_side', [0, 0, 6], 22, 6, side), m.plane('lance_top', 'xz', [0, 0, 6], 6, 22, top)])
glow = tri(m, 'tipglow', [0, 0, -3], 8, m.tex('glow', soft_glow((.45, .7, 1), .8)), angles=(0, 90))
ring_t = m.tex('ring', e_circle(1, 1, palette='arcane'))
ring = group('ring', [0, 0, 8], [m.plane('ring', 'xy', [0, 0, 8], 7, 7, ring_t)])
spin(tr, ring, 'z', 720, 0, .4)
for t, s in ((0, 1), (.2, 1.15), (.4, 1)): tr.add(glow, kf('scale', t, s, s, s))
finish(m, tr, [body, glow, ring], 'idle', .4, 'loop')

m, tr = Model('vfx_c2_lance_hit'), Track()
hit, te = flip(m, tr, 'spark', 'c2_lance_hit', 6, O, 18, 0, angles=(0, 60, 120), flat=True)
fl = tri(m, 'flash', O, 16, m.tex('glow', soft_glow((.6, .8, 1), 1)), angles=(0, 90))
life(tr, fl, 0, .03, .08, .25, s=1.2, s_end=.4)
finish(m, tr, [hit, fl], 'play', .45)

# =====================================================================
# 2서클 · 서리 파동 (전방 광역): 발밑 2서클 마법진 → 앞으로 2.5 · 5 · 7.5블록에 서리 폭발이 차례로
# =====================================================================
m, tr = Model('vfx_c2_frost_ground'), Track()
gc = ground_circle(m, tr, 'circle', 2, 'crystal', 3, .25, 1.0, 1.3)
finish(m, tr, [gc], 'play', 1.3)

m, tr = Model('vfx_c2_frost_burst'), Track()
fl, te = flip(m, tr, 'nova', 'c2_frost_burst', 10, [0, 10, 0], 26, 0, angles=(0, 60, 120), flat=True)
finish(m, tr, [fl], 'play', round(te + .05, 2))

# =====================================================================
# 2서클 · 영혼 베기 (근접): 발밑 작은 마법진 + 앞을 가르는 초승달 베기 2번 (대각선 교차)
# =====================================================================
m, tr = Model('vfx_c2_soul_slash'), Track()
gc = ground_circle(m, tr, 'circle', 2, 'soul', 2, .1, .45, .6, spin_deg=-90)
s1, te1 = flip(m, tr, 'slash1', 'c2_soul_slash', 7, [0, 11, -12], 40, .05, angles=(), flat=True)
s2, te2 = flip(m, tr, 'slash2', 'c2_soul_slash', 7, [0, 11, -12], 34, .17, angles=(), flat=True, xform=lambda im: im.transpose(Image.FLIP_LEFT_RIGHT))
g1 = group('slash1_tilt', [0, 11, -12], [s1], rotation=(-18, 0, 22))
g2 = group('slash2_tilt', [0, 11, -12], [s2], rotation=(-18, 0, -24))
finish(m, tr, [gc, g1, g2], 'play', round(max(te1, te2, .55) + .1, 2))

# =====================================================================
# 2서클 · 번개 (지정 지점): 바닥 2서클 마법진 0.5초 → 하늘에서 내리치는 번개 플립북
# =====================================================================
m, tr = Model('vfx_c2_thunder'), Track()
gc = ground_circle(m, tr, 'circle', 2, 'arcane', 3, .3, 1.3, 1.6, spin_deg=90)
bolt, te = flip(m, tr, 'bolt', 'c2_thunder_strike', 10, [0, 0, 0], 52, .5, mode='bottom', angles=(0, 90), skip_dark=True)
finish(m, tr, [gc, bolt], 'play', 1.7)

# =====================================================================
# 3서클 · 불꽃 폭발 (자기 중심 광역): 발밑 3서클 마법진 + 불씨 1.2초 → 큰 폭발 + 주변 작은 폭발 4개
# =====================================================================
E = pal('ember')
m, tr = Model('vfx_c3_ember_nova'), Track()
gc = ground_circle(m, tr, 'circle', 3, 'ember', 6, .4, 1.7, 2.1, spin_deg=70)
mt = m.tex('motes', px_motes(E, seed=3))
motes = group('motes', O, [group(f'motes_v{i}', [0, 8, 0], [m.plane(f'motes_{i}', 'xy', [0, 8, 0], 36, 16, mt)], rotation=(0, a, 0)) for i, a in enumerate((0, 60, 120))])
spin(tr, motes, 'y', 120, 0, 1.3)
for t, y, s in ((0, -4, 0), (.2, -2, .8), (1.2, 10, 1.1), (1.3, 12, 0)):
    tr.add(motes, kf('position', t, 0, y, 0)); tr.add(motes, kf('scale', t, s, s, s))
core = tri(m, 'core', [0, 10, 0], 10, m.tex('glow', soft_glow((1, .55, .15), .9)), angles=(0, 90))
for t, s in ((0, 0), (.3, .3), (1.15, 1.4), (1.22, 2.2), (1.3, 0)): tr.add(core, kf('scale', t, s, s, s))
big, te = flip(m, tr, 'blast', 'c3_ember_blast', 10, [0, 12, 0], 44, 1.2, angles=(0, 60, 120), flat=True)
smalls = []
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4
    sm, _ = flip(m, tr, f'blast{k}', 'c3_ember_blast', 6, [20 * math.sin(a), 8, -20 * math.cos(a)], 24, 1.32 + k * .06, speed=1.2, angles=(0, 90))
    smalls.append(sm)
finish(m, tr, [gc, motes, core, big] + smalls, 'play', 2.7)

# =====================================================================
# 3서클 · 빙결 연사 (방출 5연발): 화면 앞 3서클 마법진 1초 충전 → 얼음 가시 5발 (발사마다 펄스)
# =====================================================================
C = pal('crystal')
SHOTS = [1.0, 1.15, 1.3, 1.45, 1.6]
m, tr = Model('vfx_c3_glacial_cast'), Track()
fc = front_circle(m, tr, 3, 'crystal', 1.8, .25, 1.0, 1.9, pulses=SHOTS)
core = tri(m, 'charge', list(EYE), 7, m.tex('glow', soft_glow((.5, .9, 1), .9)), angles=(0, 90), flat=False)
for t, s in ((0, 0), (.25, .3), (.95, 1.2), (1.6, 1.0), (1.75, 0)): tr.add(core, kf('scale', t, s, s, s))
finish(m, tr, [fc, core], 'play', 1.9)

m, tr = Model('vfx_c3_ice_shard'), Track()
side, top = m.tex('shard_side', px_spike(C, crystal=True)), m.tex('shard_top', px_spike(C, crystal=True, vertical=True))
body = group('body', O, [plane_fwd(m, 'shard_side', [0, 0, 4], 16, 8, side), m.plane('shard_top', 'xz', [0, 0, 4], 8, 16, top)])
spin(tr, body, 'z', 540, 0, .5)
glow = tri(m, 'glow', O, 9, m.tex('glow', soft_glow((.5, .9, 1), .6)), angles=(0, 90))
finish(m, tr, [body, glow], 'idle', .5, 'loop')

m, tr = Model('vfx_c3_ice_hit'), Track()
hit, te = flip(m, tr, 'spark', 'c3_ice_hit', 6, O, 16, 0, angles=(0, 60, 120), flat=True)
nova, te2 = flip(m, tr, 'nova', 'c2_frost_burst', 7, O, 16, .02, speed=1.6, angles=(0, 90))
finish(m, tr, [hit, nova], 'play', round(max(te, te2) + .05, 2))

# =====================================================================
# 5서클 · 대규모 섬멸: 시전 위치 기준 6.5초
#   0~1.0 바닥 5서클 마법진이 그려짐 (지름 20블록) → 0.8~2.2 하늘 마법진 3층이 차례로 떠오름 (4·3·2서클, 높이 6·10·14블록)
#   1.5~ 기울어진 룬 고리 2개 회전 · 빛가루 상승 → 3.0 하늘로 솟는 빛기둥 → 3.2 중앙 대폭발 + 주변 폭발 4개
#   5.0~6.4 마법진들이 바깥부터 깎이며 빛가루를 남기고 사라짐
# =====================================================================
H = pal('holy')
LEN = 6.5
m, tr = Model('vfx_c5_annihilation'), Track()
gc = ground_circle(m, tr, 'ground', 5, 'holy', 20, 1.0, 5.0, 6.4, spin_deg=15, draw=True, erode=True)
skies = []
for i, (tier, dia, h, t0) in enumerate(((4, 12, 48, .8), (3, 8, 80, 1.3), (2, 5, 112, 1.8))):
    size = min(32, dia * BPX); sc = dia * BPX / size
    base = e_circle(tier, dia, palette='holy'); grid = e_grid(dia)
    st = []
    main = group(f'sky{i}_s0', O, [m.plane(f'sky{i}_s0', 'xz', [0, 0, 0], size, size, m.tex(f'sky{i}_s0', base)),
                                    m.plane(f'sky{i}_g', 'xz', [0, .2, 0], size, size, m.tex(f'sky{i}_g', e_glow(tier, dia, palette='holy')))])
    show(tr, main, t0, 5.0 + i * .1); st.append(main)
    for k, cut in enumerate((.7, .45, .2)):
        g = group(f'sky{i}_e{k}', O, [m.plane(f'sky{i}_e{k}', 'xz', [0, 0, 0], size, size, m.tex(f'sky{i}_e{k}', e_erode(base, cut, grid, seed=10 + i + k)))])
        show(tr, g, 5.0 + i * .1 + k * .15 + .01, 5.0 + i * .1 + (k + 1) * .15); st.append(g)
    sp = group(f'sky{i}_spin', O, st)
    spin(tr, sp, 'y', (-30, 45, -60)[i], 0, LEN)
    tr.add(sp, kf('position', 0, 0, 8, 0)); tr.add(sp, kf('position', t0, 0, 8, 0)); tr.add(sp, kf('position', t0 + .5, 0, h, 0)); tr.add(sp, kf('position', LEN, 0, h, 0))
    tr.add(sp, kf('scale', 0, sc * .3, sc * .3, sc * .3)); tr.add(sp, kf('scale', t0, sc * .3, sc * .3, sc * .3)); tr.add(sp, kf('scale', t0 + .5, sc, sc, sc)); tr.add(sp, kf('scale', LEN, sc, sc, sc))
    skies.append(sp)
rings = []
rt = m.tex('rune_ring', e_circle(1, 6, palette='holy'))
for i, (tilt, yaw) in enumerate(((70, 0), (70, 90))):
    inner = group(f'rune{i}_spin', [0, 32, 0], [m.plane(f'rune{i}', 'xz', [0, 32, 0], 32, 32, rt)])
    spin(tr, inner, 'y', 150 if i else -150, 1.5, LEN)
    life(tr, inner, 1.5, 1.9, 4.9, 5.3, s=1.4, s_end=1.7)
    rings.append(group(f'rune{i}', [0, 32, 0], [inner], rotation=(tilt, yaw, 0)))
mt = m.tex('motes', px_motes(H, n=30, seed=5))
motes = group('motes', O, [group(f'motes_v{i}', [0, 16, 0], [m.plane(f'motes_{i}', 'xy', [0, 16, 0], 32, 32, mt)], rotation=(0, a, 0)) for i, a in enumerate((0, 60, 120))])
spin(tr, motes, 'y', 60, 1.0, 5.0)
for t, y, s in ((0, 0, 0), (1.0, 0, 0), (1.4, 4, 3.5), (3.0, 40, 4), (5.0, 80, 4.5), (5.3, 90, 0)):
    tr.add(motes, kf('position', t, 0, y, 0)); tr.add(motes, kf('scale', t, s, s, s))
pillar, tp = flip(m, tr, 'pillar', 'c5_holy_beam', 12, [0, 0, 0], 32, 3.0, mode='bottom', angles=(0, 60, 120), xform=lambda im: im.rotate(90, expand=True))
pill_s = group('pillar_scale', O, [pillar])
tr.add(pill_s, kf('scale', 0, 4, 6, 4)); tr.add(pill_s, kf('scale', LEN, 4, 6, 4))
blast, tb = flip(m, tr, 'blast', 'c5_holy_blast', 10, [0, 6, 0], 32, 3.2, angles=(0, 60, 120), flat=True)
blast_s = group('blast_scale', O, [blast])
tr.add(blast_s, kf('scale', 0, 3, 3, 3)); tr.add(blast_s, kf('scale', LEN, 3, 3, 3))
around = []
for k in range(4):
    a = k * math.pi / 2
    c = [64 * math.sin(a), 8, -64 * math.cos(a)]
    b, _ = flip(m, tr, f'blast{k}', 'c5_holy_blast', 6, c, 40, 3.35 + k * .08, speed=1.1, angles=(0, 90))
    around.append(b)
flash = tri(m, 'flash', [0, 12, 0], 32, m.tex('glow', soft_glow((.8, .92, 1), 1)), angles=(0, 60, 120))
life(tr, flash, 3.15, 3.22, 3.35, 3.8, s=4, s_end=2)
finish(m, tr, [gc] + skies + rings + [motes, pill_s, blast_s] + around + [flash], 'play', LEN)
