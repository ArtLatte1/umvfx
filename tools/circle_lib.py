# 서클(등급)별 공용 마법진 텍스처 — 서클이 오를수록 고리·룬 띠·별이 늘어남 (보기만 해도 몇 서클인지 알 수 있게)
#   1서클: 고리 1 + 룬 띠 1
#   2서클: 고리 2 + 룬 띠 1 + 안쪽 원
#   3서클: 고리 2 + 룬 띠 1 + 육망성 + 안쪽 원
#   4서클: 고리 3 + 룬 띠 2 + 육망성 + 눈금 + 안쪽 원 2
#   5서클: 고리 4 + 룬 띠 3 + 육망성 + 바깥 장식 꼭짓점 8 + 눈금 + 안쪽 원 2
# 사용: from circle_lib import circle_image;  im = circle_image(3, seed=1, palette='arcane')  → 256x256 RGBA (PIL)
#       palette: 'arcane'(청백) · 'crystal'(하늘색) · 'ember'(주황) · 'void'(보라)
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

T, S = 256, 1024
PALETTES = {
    'arcane':  [(0, (1, 1, 1)), (.2, (.82, .95, 1)), (.5, (.45, .76, 1)), (.8, (.2, .46, 1)), (1, (.1, .24, .85))],
    'crystal': [(0, (1, 1, 1)), (.25, (.82, .98, 1)), (.55, (.45, .92, 1)), (.8, (.22, .72, .95)), (1, (.12, .42, .85))],
    'ember':   [(0, (1, 1, .9)), (.25, (1, .85, .5)), (.55, (1, .55, .2)), (.8, (.9, .28, .08)), (1, (.55, .1, .04))],
    'void':    [(0, (1, .95, 1)), (.25, (.88, .75, 1)), (.55, (.65, .4, 1)), (.8, (.42, .18, .85)), (1, (.22, .06, .5))],
    'soul':    [(0, (1, 1, 1)), (.25, (.65, .97, .84)), (.55, (.18, .82, .63)), (.8, (.07, .48, .42)), (1, (.05, .18, .2))],
    'holy':    [(0, (1, 1, 1)), (.25, (.85, .96, 1)), (.55, (.5, .83, 1)), (.8, (.23, .48, .84)), (1, (.12, .2, .44))],
    'gold':    [(0, (1, 1, .92)), (.25, (1, .9, .5)), (.55, (.98, .72, .2)), (.8, (.75, .45, .08)), (1, (.4, .2, .04))],
}

def _ramp(t, stops):
    t = np.clip(t, 0, 1); out = np.zeros(t.shape + (3,), np.float32)
    for c in range(3): out[..., c] = np.interp(t, [s[0] for s in stops], [s[1][c] for s in stops])
    return out

def _P(r, a): return (S / 2 + r * S / 2 * math.sin(a), S / 2 - r * S / 2 * math.cos(a))
def _ring(d, r, w): d.ellipse([S / 2 - r * S / 2, S / 2 - r * S / 2, S / 2 + r * S / 2, S / 2 + r * S / 2], outline=255, width=w)

def _glyphs(d, r0, r1, n, rng, w=5):
    for i in range(n):
        a0 = i / n * 2 * math.pi; span = math.pi / n * .8
        for _ in range(rng.integers(2, 4)):
            d.line([_P(rng.uniform(r0, r1), a0 + rng.uniform(-span, span)) for _ in range(rng.integers(2, 4))], fill=255, width=w)

def _star(d, r, k, rot=0, w=5):
    if k == 6:
        for j in range(2):
            pts = [_P(r, rot + j * math.pi / 3 + i * 2 * math.pi / 3) for i in range(3)]
            d.line(pts + [pts[0]], fill=255, width=w)
    else:
        pts = [_P(r, rot + i * 4 * math.pi / 5) for i in range(5)]
        d.line(pts + [pts[0]], fill=255, width=w)

def _ticks(d, r, n, l=.04, w=3):
    for i in range(n):
        a = i / n * 2 * math.pi
        d.line([_P(r, a), _P(r - (l * 1.8 if i % 4 == 0 else l), a)], fill=255, width=w)

def circle_mask(tier, seed=0):
    rng = np.random.default_rng(seed + tier * 101)
    m = Image.new('L', (S, S), 0); d = ImageDraw.Draw(m)
    tier = max(1, min(5, int(tier)))
    if tier == 1:
        _ring(d, .95, 8); _ring(d, .80, 5); _glyphs(d, .82, .93, 14, rng, 7)
    elif tier == 2:
        _ring(d, .96, 7); _ring(d, .84, 5); _glyphs(d, .855, .945, 20, rng, 6)
        _ring(d, .55, 5); _ring(d, .25, 4)
    elif tier == 3:
        _ring(d, .97, 7); _ring(d, .86, 5); _glyphs(d, .875, .955, 26, rng, 6)
        _ring(d, .62, 5); _star(d, .62, 6); _ring(d, .30, 4)
        _ticks(d, .62, 24, .05, 4)
    elif tier == 4:
        _ring(d, .975, 7); _ring(d, .90, 4); _glyphs(d, .91, .965, 34, rng, 5)
        _ring(d, .78, 5); _ring(d, .70, 4); _glyphs(d, .71, .77, 24, rng, 5)
        _star(d, .70, 6); _ring(d, .38, 4); _ring(d, .16, 4); _ticks(d, .38, 32, .04, 3)
    else:
        for k in range(8):                                   # 바깥 장식 꼭짓점
            a = k * math.pi / 4
            d.polygon([_P(1.0, a), _P(.93, a - .05), _P(.93, a + .05)], fill=255)
        _ring(d, .93, 6); _ring(d, .87, 4); _glyphs(d, .875, .925, 40, rng, 5)
        _ring(d, .80, 5); _ring(d, .74, 3); _glyphs(d, .745, .795, 32, rng, 4)
        _ring(d, .62, 5); _star(d, .62, 6); _star(d, .62, 6, rot=math.pi / 6, w=3)
        _ring(d, .45, 4); _glyphs(d, .455, .52, 20, rng, 4); _ring(d, .30, 4); _ring(d, .12, 4)
        _ticks(d, .30, 24, .035, 3)
    return m

def circle_image(tier, seed=0, palette='arcane', glow_r=10, glow_k=.65):
    mask = circle_mask(tier, seed)
    core = np.asarray(mask.resize((T, T), Image.LANCZOS), np.float32) / 255
    glow = np.clip(np.asarray(mask.filter(ImageFilter.GaussianBlur(glow_r)).resize((T, T), Image.LANCZOS), np.float32) / 255 * 2.2, 0, 1)
    a = np.clip(core + glow * glow_k, 0, 1)
    t = np.where(core > .3, .1, .1 + .5 * (1 - core))
    rgb = _ramp(t, PALETTES[palette])
    arr = (np.concatenate([rgb, a[..., None]], -1) * 255 + .5).astype(np.uint8)
    arr[a < 1 / 255] = 0
    return Image.fromarray(arr, 'RGBA')

if __name__ == '__main__':                                    # 미리보기: python3 tools/circle_lib.py out.png
    import sys
    sheet = Image.new('RGBA', (T * 5, T), (20, 24, 34, 255))
    for i in range(5): sheet.alpha_composite(circle_image(i + 1), (i * T, 0))
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else 'circles_preview.png')


# ================= 픽셀 스타일 마법진 =================
# 작은 격자(grid)에 안티앨리어싱 없이 1픽셀 선으로 그리고 정수배로 확대 → 마인크래프트 텍스처처럼 또렷한 도트
# 색: 고리 = 흰색, 룬·별 = 밝은색, 바깥 1픽셀 어두운 테두리(반투명) — 빛 번짐 대신 도트 외곽선
PIXEL_PALETTES = {
    'arcane':  [(255, 255, 255), (150, 215, 255), (70, 140, 250), (25, 55, 160)],
    'crystal': [(255, 255, 255), (165, 240, 255), (60, 190, 235), (20, 85, 150)],
    'ember':   [(255, 250, 220), (255, 195, 90), (235, 105, 30), (120, 30, 10)],
    'void':    [(255, 240, 255), (210, 165, 255), (145, 75, 235), (55, 20, 115)],
    'soul':    [(240, 255, 250), (150, 245, 210), (45, 205, 160), (15, 85, 80)],
    'holy':    [(255, 255, 255), (215, 245, 255), (125, 210, 255), (40, 95, 190)],
    'gold':    [(255, 252, 225), (255, 222, 110), (245, 170, 40), (130, 70, 10)],
}
# 3x5 룬 글자 (1 = 칠함)
_RUNES = [
    ["111", "100", "110", "100", "111"], ["101", "101", "111", "001", "001"], ["010", "111", "010", "010", "010"],
    ["110", "101", "110", "101", "110"], ["111", "001", "010", "100", "111"], ["101", "010", "101", "010", "101"],
    ["100", "110", "101", "110", "100"], ["011", "100", "010", "001", "110"], ["111", "101", "101", "101", "111"],
    ["010", "101", "111", "101", "010"], ["001", "011", "101", "011", "001"], ["110", "010", "011", "010", "110"],
]
RING, DETAIL = 2, 1

def _px_ring(g, c, r):
    """1픽셀 두께 원 (8방향 연결)"""
    n = int(2 * math.pi * r * 3)
    for i in range(n):
        a = i / n * 2 * math.pi
        x, y = int(math.floor(c + r * math.sin(a))), int(math.floor(c - r * math.cos(a)))
        if 0 <= y < g.shape[0] and 0 <= x < g.shape[1]: g[y, x] = RING

def _px_line(g, p0, p1, v=DETAIL):
    (x0, y0), (x1, y1) = [(int(math.floor(a)), int(math.floor(b))) for a, b in (p0, p1)]
    dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1; err = dx + dy
    while True:
        if 0 <= y0 < g.shape[0] and 0 <= x0 < g.shape[1] and g[y0, x0] == 0: g[y0, x0] = v
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy

def _px_P(c, r, a): return (c + r * math.sin(a), c - r * math.cos(a))

def _px_runes(g, c, r, pitch, rng):
    """룬 글자를 원 둘레에 pitch 픽셀 간격으로 배치 (접선 방향으로 돌려서 픽셀에 맞춤)"""
    n = max(6, int(2 * math.pi * r / pitch))
    for i in range(n):
        a = i / n * 2 * math.pi
        glyph = _RUNES[rng.integers(len(_RUNES))]
        ca, sa = math.cos(a), math.sin(a)
        cx, cy = c + r * math.sin(a), c - r * math.cos(a)
        for gy, row in enumerate(glyph):
            for gx, ch in enumerate(row):
                if ch != '1': continue
                lx, ly = gx - 1, gy - 2
                px = cx + lx * ca - ly * sa; py = cy + lx * sa + ly * ca
                xi, yi = int(math.floor(px)), int(math.floor(py))
                if 0 <= yi < g.shape[0] and 0 <= xi < g.shape[1] and g[yi, xi] == 0: g[yi, xi] = DETAIL

def _px_dots(g, c, r, pitch):
    n = max(8, int(2 * math.pi * r / pitch))
    for i in range(n):
        x, y = _px_P(c, r, i / n * 2 * math.pi)
        xi, yi = int(math.floor(x)), int(math.floor(y))
        if 0 <= yi < g.shape[0] and 0 <= xi < g.shape[1]: g[yi, xi] = DETAIL

def _px_star(g, c, r, k, rot=0.0):
    m = 3 if k == 6 else 5; step = 2 * math.pi / 3 if k == 6 else 4 * math.pi / 5
    for j in range(2 if k == 6 else 1):
        pts = [_px_P(c, r, rot + j * math.pi / 3 + i * step) for i in range(m)]
        for i in range(m): _px_line(g, pts[i], pts[(i + 1) % m])

def pixel_circle_mask(tier, grid=64, seed=0):
    """grid x grid 배열 (0 빈칸 · 1 룬/별 · 2 고리). 작은 격자(<=40)는 룬 대신 점선"""
    rng = np.random.default_rng(seed + tier * 101)
    g = np.zeros((grid, grid), np.uint8); c = grid / 2; R = grid / 2 - 1.5
    small = grid <= 40
    band = (lambda r: _px_dots(g, c, r, 3)) if small else (lambda r: _px_runes(g, c, r, 7, rng))
    tier = max(1, min(5, int(tier)))
    if tier == 1:
        _px_ring(g, c, R); band(R - 4.5 if not small else R - 2.5); _px_ring(g, c, R - 9 if not small else R - 5)
    elif tier == 2:
        _px_ring(g, c, R); band(R - 4.5 if not small else R - 2.5); _px_ring(g, c, R - 9 if not small else R - 5)
        _px_ring(g, c, R * .42); _px_ring(g, c, R * .16)
    elif tier == 3:
        _px_ring(g, c, R); band(R - 4.5 if not small else R - 2.5); _px_ring(g, c, R - 9 if not small else R - 5)
        _px_star(g, c, R * .62, 6); _px_ring(g, c, R * .62); _px_ring(g, c, R * .22)
    elif tier == 4:
        _px_ring(g, c, R); band(R - 4.5 if not small else R - 2.5); _px_ring(g, c, R - 9 if not small else R - 5)
        if not small:
            band(R - 13.5); _px_ring(g, c, R - 18)
            _px_star(g, c, R - 18, 6); _px_ring(g, c, R * .26); _px_dots(g, c, R * .34, 2)
        else:
            _px_star(g, c, R * .6, 6); _px_ring(g, c, R * .6); _px_ring(g, c, R * .2)
    else:
        for k in range(8):
            a = k * math.pi / 4; _px_line(g, _px_P(c, R + 1.2, a), _px_P(c, R - 3, a), RING)
        _px_ring(g, c, R - 2); band(R - 6.5 if not small else R - 4.5); _px_ring(g, c, R - 11 if not small else R - 7)
        if not small:
            band(R - 15.5); _px_ring(g, c, R - 20)
            _px_star(g, c, R - 20, 6); _px_star(g, c, R - 20, 6, math.pi / 6)
            _px_ring(g, c, R * .22); _px_dots(g, c, R * .30, 2)
        else:
            _px_star(g, c, R * .55, 6); _px_ring(g, c, R * .55); _px_ring(g, c, R * .18)
    return g

def _dilate(m):
    o = m.copy(); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o

def pixel_circle_image(tier, grid=64, seed=0, palette='arcane', out=256, outline=True):
    """픽셀 마법진 RGBA (out x out, 최근접 확대). outline = 바깥 1픽셀 어두운 테두리"""
    m = pixel_circle_mask(tier, grid, seed)
    pal = PIXEL_PALETTES[palette]
    im = np.zeros((grid, grid, 4), np.uint8)
    lines = m > 0
    if outline:
        halo = _dilate(lines) & ~lines
        im[halo] = (*pal[3], 150)
    im[m == DETAIL] = (*pal[1], 255)
    im[m == RING] = (*pal[0], 255)
    return Image.fromarray(im, 'RGBA').resize((out, out), Image.NEAREST)


# ================= E 스타일 (확정): 픽셀 마법진 + 아래 은은한 빛 판 =================
# 도트 밀도: 마법진 지름(블록)에 맞춰 격자 칸 수를 정함 → 작은 마법진도 서클 구분이 되고, 큰 마법진도 도트가 너무 커지지 않음
#   지름 12블록 미만 → 64칸, 12블록 이상 → 128칸 (256/512 텍스처를 정확히 나눠서 도트 크기가 고르게)
def e_grid(diameter_blocks):
    return 64 if diameter_blocks < 12 else 128

def e_circle(tier, diameter_blocks, seed=0, palette='arcane', out=256):
    """E 스타일 마법진 본체 (픽셀 선 + 1픽셀 어두운 외곽). out은 256 또는 512"""
    return pixel_circle_image(tier, e_grid(diameter_blocks), seed=seed, palette=palette, out=out)

def e_glow(tier, diameter_blocks, seed=0, palette='arcane', strength=.75, out=256):
    """E 스타일 빛 판: 같은 마법진 모양을 흐리게 번진 색 빛. 마법진 판 바로 아래(뒤)에 같은 크기로 깔기"""
    g = e_grid(diameter_blocks)
    m = (pixel_circle_mask(tier, g, seed) > 0).astype(np.uint8) * 255
    im = Image.fromarray(m).resize((out, out), Image.NEAREST).filter(ImageFilter.GaussianBlur(out / 28))
    a = np.clip(np.asarray(im, np.float32) / 255 * 1.8, 0, 1) * strength
    col = np.array(PIXEL_PALETTES[palette][2], np.float32) / 255
    arr = np.zeros((out, out, 4), np.float32); arr[..., :3] = col; arr[..., 3] = a
    return Image.fromarray((arr * 255).astype(np.uint8), 'RGBA')

def quantize_alpha(im, grid):
    """깎임·그려짐 같은 후처리 뒤에도 도트가 유지되도록 알파를 격자 단위로 맞춤"""
    a = np.asarray(im).copy()
    n = a.shape[0]; k = n // grid
    if k <= 1: return im
    blk = a[..., 3].reshape(grid, k, grid, k).max(axis=(1, 3))
    a[..., 3] = np.kron(blk, np.ones((k, k), np.uint8))
    rgb = a[..., :3].reshape(grid, k, grid, k, 3)[:, 0, :, 0, :]
    a[..., :3] = np.kron(rgb, np.ones((k, k, 1), np.uint8))
    return Image.fromarray(a, 'RGBA')


# ================= 그려짐 / 깎임 단계 (E 스타일용 공용) =================
def _uvphi(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    U = (x + .5) / n * 2 - 1; V = (y + .5) / n * 2 - 1
    return U, V, np.arctan2(U, -V)

def e_reveal(im, f, grid):
    """위쪽부터 시계방향으로 f(0~1)만큼 그려진 마법진 + 끝에 밝은 펜 빛 (도트 유지)"""
    a = np.asarray(im, np.float32).copy() / 255; n = a.shape[0]
    U, V, PHI = _uvphi(n)
    ang = np.mod(PHI, 2 * np.pi); lim = f * 2 * np.pi
    keep = ang <= lim
    a[..., 3] *= keep
    pen = keep & (ang > lim - .22) & (a[..., 3] > .05)
    a[..., :3] = np.where(pen[..., None], 1.0, a[..., :3])
    return quantize_alpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA'), grid)

def e_erode(im, cut, grid, seed=0, dust=.06):
    """바깥부터 깎여 cut(남는 반지름 비율)만 남음 + 경계 바깥 빛가루 (도트 유지)"""
    a = np.asarray(im, np.float32).copy() / 255; n = a.shape[0]
    U, V, _ = _uvphi(n)
    r = np.random.default_rng(seed)
    noise = np.asarray(Image.fromarray((r.random((32, 32)) * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255
    d = np.hypot(U, V) + (noise - .5) * .16
    base_a = a[..., 3].copy()
    a[..., 3] *= np.clip((cut - d) / .04, 0, 1)
    band = (d >= cut) & (d < cut + .16)
    k = max(1, n // grid)
    specks = (r.random((n // k, n // k)) < dust).astype(np.float32)
    specks = np.kron(specks, np.ones((k, k)))[:n, :n] * band * (base_a > .05)
    a[..., :3] = np.where(specks[..., None] > 0, np.array([.9, 1, 1]), a[..., :3])
    a[..., 3] = np.maximum(a[..., 3], specks * .95)
    return quantize_alpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA'), grid)
