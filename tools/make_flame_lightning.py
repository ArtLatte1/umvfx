# 화염 뇌전 일섬 (FlameLightningSlash) — 화염 뇌전 대검(FlameLightningBlade) 우클릭 기술 · 3서클 근접 무기 기술
#   vfx_flsl_cast : 발밑 황금 3서클 마법진(E) + 앞에서 교차하는 화염 베기·뇌전 베기 플립북
#   vfx_flsl_wave : 앞으로 날아가는 초승달 참격파 (화염 초승달 + 번쩍이는 뇌전 초승달 + 빛)  ← projectile 탄환 몹
#   vfx_flsl_hit  : 참격파가 끝나는 곳의 작은 화염 폭발 + 뇌전 스파크
# 프레임 사양: vfx_specs/c3_flame_slash.json, c3_volt_slash.json (spritefx slash 예제 색 변경), c3_ember_blast, c2_lance_hit
# 실행: python3 tools/make_flame_lightning.py
import os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bbm import Model, Track, group, kf, life, spin, show, tri, finish, O
from make_spells_v2 import ground_circle, flip, fx, soft_glow   # 공용 조각 재사용 (import 시 7종 모델도 다시 만들어짐)
import flipbook as fb

# ---- 시전: 발밑 황금 마법진 + 교차 베기 ----
m, tr = Model('vfx_flsl_cast'), Track()
gc = ground_circle(m, tr, 'circle', 3, 'gold', 4, .15, .8, 1.0, spin_deg=120)
f1, te1 = flip(m, tr, 'fire', 'c3_flame_slash', 7, [0, 10, -14], 48, .02, angles=(), flat=True)
v1, te2 = flip(m, tr, 'volt', 'c3_volt_slash', 7, [0, 11, -14], 42, .07, angles=(), flat=True, xform=lambda im: im.transpose(Image.FLIP_LEFT_RIGHT))
g1 = group('fire_tilt', [0, 10, -14], [f1], rotation=(-12, 0, 18))
g2 = group('volt_tilt', [0, 11, -14], [v1], rotation=(-12, 0, -20))
finish(m, tr, [gc, g1, g2], 'play', 1.0)

# ---- 날아가는 참격파 (탄환) ----
def peak(name, n=7):
    sel, an = fx(name, n)
    best = max(sel, key=lambda s: (lambda a: (a[..., 3] > 0).sum())(__import__('numpy').asarray(s[0])))
    return fb.square(best[0].rotate(90, expand=True), an)      # 초승달 볼록한 쪽이 앞(텍스처 위 = -Z)
m, tr = Model('vfx_flsl_wave'), Track()
ft, vt = m.tex('wave_fire', peak('c3_flame_slash')), m.tex('wave_volt', peak('c3_volt_slash'))
fire = group('fire', O, [m.plane('fire', 'xz', O, 56, 56, ft),
                         group('fire_up', O, [m.plane('fire_up', 'xz', [0, .5, 0], 56, 56, ft)], rotation=(0, 0, 22)),
                         group('fire_dn', O, [m.plane('fire_dn', 'xz', [0, -.5, 0], 56, 56, ft)], rotation=(0, 0, -22))])
volt = group('volt', O, [m.plane('volt', 'xz', [0, .8, 0], 50, 50, vt),
                         group('volt_up', O, [m.plane('volt_up', 'xz', [0, 1.2, 0], 50, 50, vt)], rotation=(0, 0, -25))])
for i, t in enumerate((0, .05, .1, .15, .2, .25, .3)):      # 뇌전은 번쩍번쩍 (켜짐/꺼짐), 화염은 살짝 맥동
    s = 1 if i % 2 == 0 else 0
    tr.add(volt, kf('scale', t, s, s, s))
    f = 1.0 if i % 2 == 0 else 1.06
    tr.add(fire, kf('scale', t, f, 1, f))
glow = tri(m, 'glow', O, 30, m.tex('glow', soft_glow((1, .6, .2), .45)), angles=(0, 90), flat=True)
finish(m, tr, [glow, fire, volt], 'idle', .3, 'loop')

# ---- 끝 지점: 화염 폭발 + 뇌전 스파크 ----
m, tr = Model('vfx_flsl_hit'), Track()
b, tb = flip(m, tr, 'blast', 'c3_ember_blast', 7, [0, 4, 0], 26, 0, speed=1.3, angles=(0, 60, 120))
sp, ts = flip(m, tr, 'spark', 'c2_lance_hit', 6, [0, 6, 0], 18, .03, angles=(0, 90), flat=True)
finish(m, tr, [b, sp], 'play', round(max(tb, ts) + .05, 2))
