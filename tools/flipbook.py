# 픽셀 프레임 애니메이션(플립북) 헬퍼
#   1) spritefx(.claude/skills/spritefx)로 JSON 사양을 빌드해 프레임 시트를 만들고
#   2) 프레임을 6~12장으로 추려
#   3) BetterModel 본마다 한 프레임씩 붙여 scale 키프레임으로 차례로 켜고 끕니다 (애니메이션 텍스처와 달리 항상 첫 프레임부터 재생)
# 사양 파일: vfx_specs/<이름>.json (파일 이름 = 효과 이름). 결과 캐시: build/fx/<이름>/
import json, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SKILL = os.path.join(ROOT, '.claude', 'skills', 'spritefx')
SPECS = os.path.join(ROOT, 'vfx_specs')
OUT = os.path.join(ROOT, 'build', 'fx')

def build(name):
    """spritefx 빌드 → (프레임 이미지 목록, 프레임 길이 초 목록, 앵커 (x,y), 셀 크기)"""
    spec = os.path.join(SPECS, name + '.json')
    r = subprocess.run([sys.executable, '-m', 'fx', 'build', spec, '--out', OUT], cwd=SKILL, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'spritefx build failed for {name}:\n{r.stdout[-2000:]}\n{r.stderr[-1000:]}')
    meta = json.load(open(os.path.join(OUT, name, 'sheets', name + '.json')))
    strip = Image.open(os.path.join(OUT, name, 'sheets', name + '.png')).convert('RGBA')
    frames, durs = [], []
    for f in meta['frames']:
        frames.append(strip.crop((f['x'], f['y'], f['x'] + f['w'], f['y'] + f['h'])))
        durs.append(f['duration'] / 1000)
    return frames, durs, tuple(meta['anchor']), tuple(meta['frame_size'])

def _dark(im):
    a = np.asarray(im).astype(np.float32) / 255
    m = a[..., 3] > 0
    if not m.any(): return True
    l = (.2126 * a[..., 0] + .7152 * a[..., 1] + .0722 * a[..., 2])[m].mean()
    return l < .16

def pick(frames, durs, n, skip_dark=True):
    """총 길이를 n칸으로 나눠 칸마다 그 시각의 프레임 하나. → [(이미지, 시작초, 끝초)]
       빈 프레임, 그리고 skip_dark 면 맨 앞의 어두운 '대비' 프레임(3D에선 검은 원반처럼 보임)은 건너뜀"""
    starts = np.cumsum([0] + durs[:-1]); total = sum(durs)
    out = []
    for i in range(n):
        t = total * i / n
        j = int(np.searchsorted(starts, t, side='right') - 1)
        im = frames[j]
        if np.asarray(im)[..., 3].max() == 0: continue
        if skip_dark and not out and _dark(im): continue
        out.append((im, round(t, 3), round(total * (i + 1) / n, 3)))
    return out

def square(im, anchor, mode='center', size=256):
    """셀을 정사각형으로 맞추고(앵커 기준) 최근접 정수배 확대 → size x size"""
    w, h = im.size
    side = max(w, h)
    canvas = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    if mode == 'bottom': canvas.paste(im, ((side - w) // 2, side - h))
    else: canvas.paste(im, ((side - w) // 2, (side - h) // 2))
    k = max(1, size // side)
    big = canvas.resize((side * k, side * k), Image.NEAREST)
    out = Image.new('RGBA', (size, size), (0, 0, 0, 0)); out.paste(big, ((size - side * k) // 2, (size - side * k) // 2))
    return out

def add_flipbook(m, tr, name, center, size, sel, t0=0.0, speed=1.0, mode='center', angles=(0, 60, 120), flat=False, anchor=None, xform=None):
    """sel(pick 결과) 를 본 하나씩 교차 판에 붙여 t0부터 순서대로 켬. speed>1 이면 빨리 재생. → 묶음 그룹"""
    from bbm import group, show
    cx, cy, cz = center
    pc = [cx, cy + size / 2, cz] if mode == 'bottom' else list(center)     # bottom: center 는 바닥점
    kids = []
    for i, (im, a, b) in enumerate(sel):
        if xform: im = xform(im)
        ti = m.tex(f'{name}_f{i}', square(im, anchor, mode))
        planes = [group(f'{name}_f{i}_v{k}', pc, [m.plane(f'{name}_f{i}_{k}', 'xy', pc, size, size, ti)], rotation=(0, ang, 0)) for k, ang in enumerate(angles)]
        if flat: planes.append(m.plane(f'{name}_f{i}_flat', 'xz', [cx, cy + .3, cz], size, size, ti))
        g = group(f'{name}_f{i}', pc, planes)
        show(tr, g, t0 + a / speed, t0 + b / speed - .01)
        kids.append(g)
    return group(name, pc, kids), (t0 + (sel[-1][2] / speed if sel else 0))
