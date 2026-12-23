"""Builds the standing city and everything a policy can add or remove. Run: python city.py OUT_DIR"""
import sys, math, random, os
sys.path.insert(0, os.path.dirname(__file__))
from kit import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
reset(); R = random.Random(11); OUT = sys.argv[1]
PX, PZ, BW, BD = 90, 80, 64, 62          # block pitch and size; avenues at x = 45 + 90k, streets at z = 40 + 80k
city, posters, P = Mesh(), Mesh(), {}
new = lambda k: P.setdefault(k, Mesh())
BRICKS = ['#8d4a38', '#a45f48', '#7a4436', '#b5785c', '#94604f', '#6d3f35', '#c08a6a']; STONES = ['#cdbfa6', '#b9ab94', '#d8cdb9', '#a89c88', '#c7a98a']
GLASSES = ['#5d7f8c', '#4e6d80', '#6f8b90', '#3f5866', '#7d8f9c', '#58707a']; CONCS = ['#9a958c', '#87827b', '#aca69b']
IRON, DARK, WHITE = hexc('#2b2a2c'), hexc('#19191c'), hexc('#d9d5cc')

def watertower(m, x, z, y):
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): m.beam((x + a * 1.3, y, z + b * 1.3), (x + a * 1.1, y + 4, z + b * 1.1), .22, IRON)
    m.prism(x, z, 2, y + 4, y + 7.6, 12, PLAIN, hexc('#5a3f2c')); m.prism(x, z, 2.25, y + 7.6, y + 9.2, 12, PLAIN, hexc('#3b2c22'), r1=.05)
def rooftop(m, x, z, w, d, y, r, col):
    for a, b, c, e in ((x, z - d / 2 + .25, w, .5), (x, z + d / 2 - .25, w, .5), (x - w / 2 + .25, z, .5, d), (x + w / 2 - .25, z, .5, d)): m.box(a, b, c, e, y, y + 1.1, PLAIN, col)
    if w > 11 and d > 11:
        m.box(x + r.uniform(-.2, .2) * w, z + r.uniform(-.2, .2) * d, 5, 4, y, y + 3.4, PLAIN, hexc('#77706a'))
        for _ in range(r.randint(1, 4)): m.box(x + r.uniform(-.35, .35) * w, z + r.uniform(-.35, .35) * d, r.uniform(1.6, 3.4), r.uniform(1.4, 2.6), y, y + r.uniform(1, 2.2), PLAIN, hexc('#a7a7a5'))
def cornice(m, x, z, w, d, y, col, k=1.0): m.box(x, z, w + k, d + k, y - .5, y + .25, PLAIN, col, bottom=True); m.box(x, z, w + k * 1.7, d + k * 1.7, y + .25, y + .75, PLAIN, col, bottom=True)
def tint(c, r, k=.1): f = 1 + r.uniform(-k, k); return tuple(v * f for v in c)

def building(m, x, z, w, d, h, r, kind=None, shop=True, detail=False):
    kind = kind or (r.choice(['glass', 'glass', 'stone', 'deco', 'conc']) if h > 85 else r.choice(['brick', 'stone', 'deco', 'glass', 'conc', 'brick']) if h > 34 else r.choice(['brick', 'brick', 'stone', 'conc']))
    s = r.random(); y = 0
    if shop:
        base = hexc(r.choice(['#3a322d', '#6e655b', '#2c2f33', '#8a7d6c'])); m.box(x, z, w, d, 0, 5, SHOP, base, s, top=False, cell=4.2, floor=5); m.box(x, z, w + .7, d + .7, 5, 5.7, PLAIN, tint(base, r), bottom=True); y = 5.7
    if kind == 'glass':
        c = tint(hexc(r.choice(GLASSES)), r); m.box(x, z, w, d, y, h, GLASS, c, s, cell=1.9, floor=3.9)
        if h > 60: m.box(x, z, w * .72, d * .72, h, h + 9, GLASS, c, s, cell=1.9, floor=9); m.box(x, z, w * .5, d * .5, h + 9, h + 12, PLAIN, hexc('#5c6266'))
        else: rooftop(m, x, z, w, d, h, r, hexc('#59626a'))
        if h > 170: m.beam((x, h + 12, z), (x, h + 46, z), 1, WHITE)
    elif kind == 'deco' or (kind == 'stone' and h > 60):
        c = tint(hexc(r.choice(STONES + BRICKS[1:4])), r); st = STONE; t = [(1, .55), (.8, .78), (.6, .93), (.4, 1)] if h > 60 else [(1, .72), (.76, 1)]
        for q, e in t:
            m.box(x, z, w * q, d * q, y, y + (h * e - y), st, c, s); cornice(m, x, z, w * q, d * q, h * e, tint(c, r), .6); y = h * e + .75
        if h > 120: m.prism(x, z, w * .14, y, y + 14, 8, PLAIN, c); m.prism(x, z, w * .15, y + 14, y + 22, 8, PLAIN, hexc('#4f7a70'), r1=.2); m.beam((x, y + 20, z), (x, y + 40, z), .5, IRON)
        else: rooftop(m, x, z, w * t[-1][0], d * t[-1][0], y, r, c)
    else:
        st, c = {'brick': (BRICK, r.choice(BRICKS)), 'stone': (STONE, r.choice(STONES)), 'conc': (CONC, r.choice(CONCS))}[kind]; c = tint(hexc(c), r)
        m.box(x, z, w, d, y, h, st, c, s); trim = tint(hexc('#b8aa94'), r) if kind != 'conc' else c
        if kind != 'conc': cornice(m, x, z, w, d, h, trim, .9)
        rooftop(m, x, z, w, d, h + (.75 if kind != 'conc' else 0), r, c)
        if h > 16 and r.random() < .55: watertower(m, x + r.uniform(-.22, .22) * w, z + r.uniform(-.22, .22) * d, h + .7)
    if detail and kind in ('brick', 'stone', 'conc'):   # ribs and ledges catch the light on the main avenue
        for sx in (-1, 1):
            n = max(2, round(d / 9.6))
            for i in range(n + 1): m.box(x + sx * w / 2, z - d / 2 + d * i / n, .9, .9, 5.7, min(h, 70) - .5, PLAIN, tint(hexc('#a89a86'), r) if kind != 'brick' else hexc('#7d5546'))
            for yy in range(20, int(min(h, 70)) - 4, 14): m.box(x + sx * (w / 2 + .3), z, .7, d, yy, yy + .5, PLAIN, hexc('#a99c88'), bottom=True)
def fire_escape(m, x, z, side, y0, y1):
    for y in range(int(y0), int(y1), 4):
        m.box(x + side * .75, z, 1.5, 6, y, y + .12, PLAIN, DARK, bottom=True); m.box(x + side * 1.5, z, .08, 6, y + .9, y + 1, PLAIN, DARK); m.beam((x + side * .8, y, z - 2.6), (x + side * .8, y + 4, z + 2.6), .16, DARK)
def rowhouses(m, x, z, w, d, r, hmin=10, hmax=13, n=8, pitched=False):
    hw = w / n
    for side in (-1, 1):
        for i in range(n):
            hx = x - w / 2 + hw * (i + .5); hz = z + side * (d / 2 - 7); h = r.uniform(hmin, hmax); c = tint(hexc(r.choice(BRICKS + STONES[:2])), r)
            m.box(hx, hz, hw - .1, 13, 0, h, BRICK, c, r.random(), cell=2.6, floor=3.3); m.box(hx, hz + side * 6.6, hw, 1, h - .3, h + .6, PLAIN, tint(hexc('#53453c'), r), bottom=True)
            for k in range(4): m.box(hx - hw * .22, hz + side * (6.9 + .35 * (3 - k)), 1.5, .4, 0, .35 * (k + 1), PLAIN, hexc('#8a7663'))
def slab(m, x, z, w=BW, d=BD, col='#8f8c86'): m.box(x, z, w, d, 0, .16, PLAIN, hexc(col), .9)

PAPER = [i for i in range(16)]
def poster(x, z, w, h, y, face, cell, frame=True):
    """face: 'e','w','s','n' = the way the sheet looks. cell 0-15 picks a design from the 4 x 4 sheet."""
    dx, dz = {'e': (1, 0), 'w': (-1, 0), 's': (0, 1), 'n': (0, -1)}[face]; o = .55; u0, v0 = cell % 4 / 4, 1 - (cell // 4 + 1) / 4
    if dx: a, b = (x + dx * o, z + dx * w / 2), (x + dx * o, z - dx * w / 2)
    else: a, b = (x - dz * w / 2, z + dz * o), (x + dz * w / 2, z + dz * o)
    posters.quad([(a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + h, b[1]), (a[0], y + h, a[1])], [(u0, v0), (u0 + .25, v0), (u0 + .25, v0 + .25), (u0, v0 + .25)], PLAIN, .5, (1, 1, 1))
    if frame: city.box(x + dx * .2, z + dz * .2, .55 if dx else w + .8, w + .8 if dx else .55, y - .4, y + h + .4, PLAIN, DARK, bottom=True)

# ---------------------------------------------------------------- blocks
special = {(2, -1), (3, -1), (2, 0), (3, 0), (-1, 1), (-1, 0), (-3, 1), (-2, 1), (0, -2), (0, -1)}
park = {(-1, 0)}
AVE = (0, 1)
for c in range(-7, 8):
    for r_ in range(-7, 5):
        x, z = c * PX, r_ * PZ; r = random.Random(c * 101 + r_ * 7 + 3)
        slab(city, x, z)
        if (c, r_) in special: continue
        if r_ == 4:
            if -3 <= c <= 3: rowhouses(new('off_move') if c in (-1, 2) else city, x, z, BW - 9, BD - 9, r, 7.5, 9.5, 7); continue
        W, D = BW - 9, BD - 7; core = 210 * math.exp(-((c - .3) / 2.7) ** 2 - ((r_ + 4.6) / 2.2) ** 2) + 120 * math.exp(-((c + 4) / 1.6) ** 2 - ((r_ + 2) / 1.8) ** 2)
        if c in AVE:   # the main avenue: two big fronts a block, tall enough to make a canyon
            hs = [r.uniform(30, 58) + core * r.uniform(.5, 1) for _ in range(2)]
            for i, sz in enumerate((-1, 1)):
                h = hs[i] if not (c == 1 and r_ == -2) else 0
                if h: building(city, x, z + sz * D / 4, W, D / 2 - .1, h, r, detail=True)
            if c == 1 and r_ == -2:  # the terracotta landmark at the end of the view
                col = hexc('#c07a55'); y = 0; city.box(x, z, 54, 54, 0, 6, SHOP, hexc('#7c6a58'), .3, top=False, cell=4.2, floor=6); y = 6
                for w_, t in ((54, 62), (46, 92), (36, 122), (27, 146), (18, 160)): city.box(x, z, w_, w_, y, t, STONE, col, .31); cornice(city, x, z, w_, w_, t, hexc('#d6a37c'), 1.4); y = t + .75; [city.prism(x + a * w_ * .46, z + b * w_ * .46, 1.4, y, y + 5, 6, PLAIN, hexc('#d6a37c'), r1=.2) for a in (-1, 1) for b in (-1, 1)]
                cu = hexc('#4f8074'); city.prism(x, z, 7.5, y, y + 8, 8, STONE, col); city.prism(x, z, 8.2, y + 8, y + 12, 8, PLAIN, cu, r1=5); city.prism(x, z, 4.4, y + 12, y + 20, 8, PLAIN, cu); city.prism(x, z, 5.2, y + 20, y + 25, 8, PLAIN, cu, r1=.4); city.beam((x, y + 24, z), (x, y + 44, z), .5, IRON)
            continue
        if core > 60:
            if r.random() < .4: building(city, x, z, W * .92, D * .92, 40 + core * r.uniform(.7, 1.15), r)
            else:
                for sx in (-1, 1): building(city, x + sx * W / 4, z, W / 2 - 1, D, 30 + core * r.uniform(.5, 1.1), r)
        else:
            low = c in (1, 2, 3, 4) and r_ in (1, 2) or c in (-4, -3, -2, -1) and r_ in (2, 3)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    h = r.uniform(9, 15) if low else r.uniform(15, 42) + core * .6; building(city, x + sx * W / 4, z + sz * D / 4, W / 2 - .6, D / 2 - .4, h, r, shop=r.random() < .6)
                    if h < 30 and sx and r.random() < .3: fire_escape(city, x + sx * (W / 2 - .3), z + sz * D / 4, sx, 7, h - 3)
# the city beyond, simple shapes fading into haze
city.coarse = True
for i in range(-22, 23):
    for j in range(-24, 5):
        x, z = i * 62 + R.uniform(-8, 8), j * 62 + R.uniform(-8, 8)
        if abs(x) < 7 * PX + 45 and z > -7 * PZ - 45 or abs(x - 45) < 26 or z > 300: continue
        h = R.uniform(14, 48) + (R.uniform(20, 150) if R.random() < .16 else 0); st = R.choice([BRICK, STONE, GLASS, CONC]); col = {BRICK: BRICKS, STONE: STONES, GLASS: GLASSES, CONC: CONCS}[st]
        city.box(x, z, R.uniform(34, 50), R.uniform(34, 50), 0, h, st, tint(hexc(R.choice(col)), R), R.random(), cell=1.9 if st == GLASS else 3.2)
for i in range(-26, 27):
    for j in range(5):
        x, z = i * 58 + R.uniform(-9, 9), 720 + j * 70 + R.uniform(-9, 9)
        if abs(x - 45) > 40: city.box(x, z, R.uniform(26, 46), R.uniform(26, 46), 0, R.uniform(8, 30) + (R.uniform(20, 70) if R.random() < .2 else 0), R.choice([BRICK, STONE, CONC]), tint(hexc(R.choice(BRICKS + CONCS)), R), R.random())
city.coarse = False
# ---------------------------------------------------------------- billboards on the avenue
k = 0
for r_ in (3, 2, 1, 0, -1, -2, -3, -4):
    for side, bx in ((-1, 0), (1, 90)):
        if (bx // 90, r_) in special: continue
        face = 'e' if side < 0 else 'w'; wx = bx - side * (BW - 9) / 2 
        r = random.Random(r_ * 13 + side)
        for sz in (-1, 1):
            zc = r_ * PZ + sz * 13.5; big = r.random()
            if big < .5: w = r.uniform(15, 22); poster(wx, zc, w, w, r.uniform(8, 13), face, k % 16)
            else:
                w = r.uniform(7.5, 9.5)
                for i in range(2): poster(wx, zc + (i - .5) * (w + 1.4), w, w * 1, 8, face, (k + i * 5) % 16); poster(wx, zc + (i - .5) * (w + 1.4), w, w, 9.4 + w, face, (k + i * 5 + 3) % 16)
            k += 3
        poster(bx + side * 0 - side * (BW - 9) / 4, r_ * PZ + (BD - 7) / 2, 18, 18, 12, 's', (k + 7) % 16)
# ---------------------------------------------------------------- fixed landmarks
def city_hall(m, x, z):
    c = hexc('#d9d0bf'); m.box(x, z - 4, 54, 40, 0, 2, PLAIN, c); m.box(x, z - 6, 48, 30, 2, 20, STONE, c, .2, cell=4, floor=6); cornice(m, x, z - 6, 48, 30, 20, c, 1.6)
    m.box(x, z + 11, 26, 6, 18, 20.8, PLAIN, c, bottom=True)
    for i in range(8): m.prism(x - 11.6 + i * 3.32, z + 12.6, .85, 2, 18, 10, PLAIN, c)
    n = len(m.v); m.quad([(x - 14, 20.8, z + 14.2), (x + 14, 20.8, z + 14.2), (x, 27, z + 14.2)], [(0, 0)] * 3, PLAIN, .5, c); m.quad([(x + 14, 20.8, z + 14.2), (x + 14, 20.8, z), (x, 27, z), (x, 27, z + 14.2)], [(0, 0)] * 4, PLAIN, .5, hexc('#6d7f78')); m.quad([(x - 14, 20.8, z), (x - 14, 20.8, z + 14.2), (x, 27, z + 14.2), (x, 27, z)], [(0, 0)] * 4, PLAIN, .5, hexc('#6d7f78'))
    for i in range(5): m.box(x, z + 16 + i * 1.1, 28, 1.1, 0, 2 - i * .4, PLAIN, c)
    m.prism(x, z - 6, 9.5, 20.7, 33, 20, STONE, c); m.prism(x, z - 6, 10.6, 33, 34.2, 20, PLAIN, c); g = hexc('#5f8f80')
    for i in range(6): a, b = math.pi / 2 * i / 6, math.pi / 2 * (i + 1) / 6; m.prism(x, z - 6, 9.6 * math.cos(a), 34.2 + 9.6 * math.sin(a), 34.2 + 9.6 * math.sin(b), 20, PLAIN, g, r1=9.6 * math.cos(b), top=False)
    m.prism(x, z - 6, 2, 43.6, 48, 8, PLAIN, c); m.prism(x, z - 6, 2.2, 48, 51, 8, PLAIN, g, r1=.1); m.beam((x, 50, z - 6), (x, 60, z - 6), .3, IRON)
city_hall(city, 0, -2 * PZ + 2)
city.box(0, -PZ, 58, 56, .16, .3, PLAIN, hexc('#b5ab9a')); [city.box(a, -PZ + b, 20, 18, .3, .7, PLAIN, hexc('#4d6b3a')) for a in (-17, 17) for b in (-15, 15)]; city.prism(0, -PZ, 7, .3, 1.1, 24, PLAIN, WHITE); city.prism(0, -PZ, 6.4, 1.1, 1.12, 24, PLAIN, hexc('#3c6470')); city.prism(0, -PZ, 1, .3, 5, 10, PLAIN, WHITE)
city.box(-PX, 0, 60, 58, .16, .4, PLAIN, hexc('#55713f')); city.box(-PX, 0, 4, 58, .4, .46, PLAIN, hexc('#a89f8f')); city.box(-PX, 0, 60, 4, .4, .47, PLAIN, hexc('#a89f8f'))
# station: brick hall with an arched green roof
sx, sz = 3 * PX, 0; b = hexc('#a4583f'); city.box(sx, sz + 14, 52, 22, 0, 11, STONE, b, .4, cell=4.4, floor=11); cornice(city, sx, sz + 14, 52, 22, 11, hexc('#d8c7a4'), 1)
for i in range(8):
    a, q = math.pi * i / 8, math.pi * (i + 1) / 8; f = lambda t: (11.6 + 7 * math.sin(t), sz + 14 + 11 * math.cos(t)); (y0, z0), (y1, z1) = f(a), f(q)
    city.quad([(sx - 26, y0, z0), (sx + 26, y0, z0), (sx + 26, y1, z1), (sx - 26, y1, z1)], [(0, 0)] * 4, PLAIN, .5, hexc('#3f7d6d'))
city.box(sx, sz + 26, 12, 3, 0, 17, PLAIN, b); clock = lambda r, t, z: (sx + r * math.sin(t), 13.4 + r * math.cos(t), sz + z)
for r, z, c in ((2.7, 27.55, IRON), (2.35, 27.6, WHITE)): # clock face, turned to the street
    for i in range(10):
        a, q = -math.pi * i / 5, -math.pi * (i + 1) / 5; m = (a + q) / 2; city.quad([clock(0, 0, z), clock(r, a, z), clock(r, m, z), clock(r, q, z)], [(0, 0)] * 4, PLAIN, .5, c)
city.beam(clock(0, 0, 27.7), clock(1.9, .9, 27.7), .22, IRON); city.beam(clock(0, 0, 27.7), clock(1.3, -1.1, 27.7), .28, IRON)
# bridge across the river, on the avenue
bx = 45; stone = hexc('#8f7f6c'); city.box(bx, 505, 24, 270, -1.2, .1, PLAIN, hexc('#4b4a4c'), bottom=True)
for tz in (445, 565):
    for s_ in (-1, 1): city.box(bx + s_ * 13, tz, 5, 8, -8, 66, PLAIN, stone)
    city.box(bx, tz, 31, 8, 22, 28, PLAIN, stone, bottom=True); city.box(bx, tz, 31, 8, 58, 66, PLAIN, stone, bottom=True); city.box(bx, tz, 33, 10, 66, 68, PLAIN, stone)
cab = lambda z: 8 + 56 * ((z - 505) / 60) ** 2 if abs(z - 505) <= 60 else max(1.5, 64 - (abs(z - 505) - 60) * .85)
for s_ in (-1, 1):
    zs = [375 + i * 6.5 for i in range(41)]
    for a, q in zip(zs, zs[1:]): city.beam((bx + s_ * 12.4, cab(a), a), (bx + s_ * 12.4, cab(q), q), .7, IRON)
    for a in zs: city.beam((bx + s_ * 12.4, 0, a), (bx + s_ * 12.4, cab(a), a), .16, IRON)
    city.box(bx + s_ * 12, 505, .3, 270, 0, 1.4, PLAIN, IRON)
city.box(0, 371.5, 1500, 1.5, -6, .9, PLAIN, hexc('#7d786f'))
# ---------------------------------------------------------------- what the policies change
m = new('off_zone')
for c, r_ in ((2, -1), (3, -1), (2, 0)): rowhouses(m, c * PX, r_ * PZ, BW - 9, BD - 9, random.Random(c * 5 + r_), 7, 9.5, 7)
m = new('on_zone')
for c, r_ in ((2, -1), (3, -1), (2, 0)):
    r = random.Random(c * 9 + r_)
    for a in (-1, 1):
        for b_ in (-1, 1):
            x, z, h = c * PX + a * 14, r_ * PZ + b_ * 13.8, r.choice([20.5, 21.5, 22]); co = tint(hexc(r.choice(['#b56b4b', '#d2c4ab', '#8f4f3c', '#c79a74', '#7f8f92'])), r); s_ = r.random()
            m.box(x, z, 27, 26.5, 0, 4.4, SHOP, hexc('#40362f'), s_, top=False, cell=4.2, floor=4.4); m.box(x, z, 27, 26.5, 4.4, h, BRICK, co, s_, cell=2.9, floor=3.3); cornice(m, x, z, 27, 26.5, h, hexc('#cbbda6'), .7); rooftop(m, x, z, 27, 26.5, h + .7, r, co)
            for y in (8, 11.3, 14.6, 17.9):
                for q in (-8, 0, 8): m.box(x + a * 14.2, z + q, 1.5, 3.6, y - .15, y, PLAIN, hexc('#4a4744'), bottom=True); m.box(x + a * 14.9, z + q, .08, 3.6, y, y + 1, PLAIN, DARK)
x, z = -PX, PZ
m = new('off_build'); m.box(x, z, 58, 56, .16, .24, PLAIN, hexc('#6b6250')); r = random.Random(4); [m.box(x + r.uniform(-26, 26), z + r.uniform(-24, 24), r.uniform(1, 4), r.uniform(1, 3), .2, r.uniform(.5, 1.4), PLAIN, hexc('#7d705c')) for _ in range(22)]; [m.box(x + a, z, .1, 56, .2, 2.2, PLAIN, hexc('#59605f')) for a in (-29, 29)]
m = new('on_build')
for i, (a, b_, w, d, h) in enumerate(((-19, 0, 15, 50, 30), (6, -17, 32, 15, 24), (6, 17, 32, 15, 36))): co = hexc(['#b9683f', '#d7c8ab', '#4f7f7a'][i]); m.box(x + a, z + b_, w, d, 0, h, BRICK, co, .2 + i * .2, cell=2.8, floor=3); rooftop(m, x + a, z + b_, w, d, h, random.Random(i), co)
m.box(x + 8, z, 28, 16, .16, .4, PLAIN, hexc('#5f8244'))
m = new('on_land'); building(m, x + 6, z - 17, 32, 15, 18, random.Random(3), 'brick')
sx_, sz_ = -2.5 * PX, PZ
def bowl(m, x, z, rx, rz, h, rows, seats):
    n = 40; prev = None
    for i in range(rows + 1):
        t = i / rows; ring = [(x + math.cos(a / n * math.tau) * (rx * (.62 + .38 * t)), 1 + h * t, z - math.sin(a / n * math.tau) * (rz * (.62 + .38 * t))) for a in range(n + 1)]
        if prev:
            for a in range(n): m.quad([prev[a + 1], prev[a], ring[a], ring[a + 1]], [(0, 0)] * 4, PLAIN, .5, tint(seats[i % len(seats)], R, .2))
        prev = ring
    for a in range(n):
        p, q = [(x + math.cos(t / n * math.tau) * rx, z - math.sin(t / n * math.tau) * rz) for t in (a, a + 1)]
        m.quad([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], h + 2.5, q[1]), (p[0], h + 2.5, p[1])], [(a * 2, 0), (a * 2 + 2, 0), (a * 2 + 2, 4), (a * 2, 4)], STONE, .6, hexc('#b8653f'))
        if h > 12: o = 1.0; i_ = .8; A, B = p, q; I = lambda P_: (x + (P_[0] - x) * i_, z + (P_[1] - z) * i_); a2, b2 = I(A), I(B); m.quad([(A[0], h + 5, A[1]), (B[0], h + 5, B[1]), (b2[0], h + 6.5, b2[1]), (a2[0], h + 6.5, a2[1])], [(0, 0)] * 4, PLAIN, .5, WHITE); m.quad([(a2[0], h + 6.3, a2[1]), (b2[0], h + 6.3, b2[1]), (B[0], h + 4.8, B[1]), (A[0], h + 4.8, A[1])], [(0, 0)] * 4, PLAIN, .5, hexc('#8d8f92')); a % 4 == 0 and m.beam((A[0], h + 2, A[1]), (A[0], h + 5, A[1]), .5, WHITE)
    m.prism(x, z, rx * .62, .3, .9, 40, PLAIN, hexc('#4f8a3c'), sz=rz / rx)
    for i in range(-3, 4): m.box(x + i * rx * .16, z, rx * .075, rz * .8 * math.sqrt(1 - (i * .24) ** 2), .9, .93, PLAIN, hexc('#5f9b48'))
m = new('off_stad'); bowl(m, sx_, sz_, 44, 24, 6, 5, [hexc('#3e6b5a'), hexc('#48786a')])
m = new('on_stad'); bowl(m, sx_, sz_, 74, 30, 22, 12, [hexc('#a8322c'), hexc('#8f2a26')])
for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    lx, lz = sx_ + a * 66, sz_ + b_ * 27; m.beam((lx, 0, lz), (lx, 46, lz), 1.1, WHITE); m.box(lx, lz, 9, 1, 44, 50, PLAIN, hexc('#f4f1e2'), bottom=True)
m = new('on_gone'); m.box(sx_, sz_, 150, 56, .16, .2, PLAIN, hexc('#4a494a')); [m.box(sx_ - 70 + i * 5, sz_ + b_, .15, 10, .2, .22, PLAIN, WHITE) for i in range(29) for b_ in (-18, 0, 18)]
x, z = -PX, 0
m = new('on_kids'); m.box(x - 14, z + 15, 26, 18, .4, 5.4, SHOP, hexc('#e0a53a'), .7, top=True, topcol=hexc('#e9e4d8'), cell=3, floor=5); m.box(x - 14, z + 15, 28, 20, 5.4, 6, PLAIN, hexc('#c8452f'), bottom=True); [m.box(x - 24 + i * 5, z + 27, 3, 3, .4, .6 + i % 3 * .7, PLAIN, hexc(['#2f7fa8', '#e0a53a', '#c8452f', '#4f8a3c'][i % 4])) for i in range(5)]; m.beam((x + 4, .4, z + 18), (x + 4, 4, z + 14), .3, hexc('#c8452f')); m.beam((x + 4, 4, z + 14), (x + 8, .5, z + 20), .8, hexc('#e0a53a'))
m = new('on_shops'); aw = ['#a3202a', '#2f6f63', '#d9a441', '#2c4f7c', '#c8623a']
for r_ in range(-1, 4):
    for sd, bx_ in ((1, 27.5), (-1, 62.5)):
        if (0 if sd > 0 else 1, r_) in special: continue
        for i in range(5):
            zc = r_ * PZ - 21 + i * 10.5; co = hexc(aw[(i + r_ * 2 + (sd > 0)) % 5]); X0, X1 = bx_ + sd * .3, bx_ + sd * 2.6
            pts = [(X0, 4.4, zc + 4), (X1, 3.2, zc + 4), (X1, 3.2, zc - 4), (X0, 4.4, zc - 4)]; m.quad(pts if sd > 0 else pts[::-1], [(0, 0)] * 4, PLAIN, .5, co); m.quad(pts[::-1] if sd > 0 else pts, [(0, 0)] * 4, PLAIN, .5, co); m.box(X1, zc, .06, 8, 2.8, 3.2, PLAIN, WHITE)
            m.box(bx_ + sd * 2, zc + 2, 1.2, 1.2, .16, .95, PLAIN, hexc('#6b4a33'))
m = new('on_toll')
for z_ in (205, 125):
    for s_ in (-1, 1): m.box(45 + s_ * 14.4, z_, .9, .9, 0, 9, PLAIN, hexc('#3d4246'))
    m.box(45, z_, 30, 1.2, 8, 9.6, PLAIN, hexc('#3d4246'), bottom=True); [m.box(45 + a, z_ + .9, 2.6, .5, 6.6, 8, PLAIN, hexc('#2f8fb0'), bottom=True) for a in (-9, -3, 3, 9)]
m = new('on_bus'); m.box(54, -80, 3.6, 860, .02, .05, PLAIN, hexc('#8e2f28')); [(m.box(60.4, z_, 1.4, 7, 2.7, 2.9, PLAIN, DARK, bottom=True), m.box(61, z_, .1, 7, .16, 2.7, PLAIN, hexc('#7fa3ab')), m.box(60.4, z_ + 3.4, 1.4, .15, .16, 2.7, PLAIN, hexc('#a3202a'))) for z_ in (230, 150, 70, -10)]
m = new('off_road'); m.box(0, 360, 1500, 13, 0, .1, PLAIN, hexc('#3f3f42')); m.box(0, 360, 1500, .3, .1, .12, PLAIN, hexc('#c9a63a'))
m = new('on_road'); m.box(0, 363, 1500, 24, 7, 8.2, PLAIN, hexc('#4a4a4d'), bottom=True); [m.box(0, 363 + s_ * 12, 1500, .4, 8.2, 9.3, PLAIN, hexc('#a39d92')) for s_ in (-1, 1)]; [m.box(x_, 363, 1.6, 16, -5, 7, PLAIN, hexc('#8b867d')) for x_ in range(-740, 741, 30)]; [m.box(x_, 363 + s_ * 6, 4, .2, 8.2, 8.23, PLAIN, WHITE) for x_ in range(-740, 741, 10) for s_ in (-1, 1)]; m.box(0, 363, 1500, .3, 8.2, 8.23, PLAIN, hexc('#c9a63a'))
m = new('on_wall'); m.box(-262, 376, 580, 3, -6, 6, PLAIN, hexc('#a29d93')); m.box(330, 376, 540, 3, -6, 6, PLAIN, hexc('#a29d93')); [m.box(x_, 373.6, 1, 2.4, -2, 5, PLAIN, hexc('#8d8880')) for x_ in range(-540, 600, 12) if abs(x_ - 45) > 18]
m = new('on_new'); r = random.Random(8); [building(m, c * PX - 12 + 24 * i, 4 * PZ - 0, 20, 14, r.uniform(16, 26), r, 'glass') for c in (-2, 1) for i in range(2)]
m = new('on_move'); [m.box(c * PX, 4 * PZ, 60, 58, .16, .42, PLAIN, hexc('#5c7a45')) for c in (-1, 2)]
m = new('on_marsh'); r = random.Random(5); G = [hexc(q) for q in ('#6f7f3c', '#8b8f4a', '#56703a', '#a39a58')]
for (a0, a1) in ((-420, 24), (66, 420)): m.box((a0 + a1) / 2, 388, a1 - a0, 22, -6, -2.6, PLAIN, hexc('#5b5a3c'))
for _ in range(1500):
    x_ = r.uniform(-420, 420)
    if abs(x_ - 45) < 22: continue
    z_ = r.uniform(378, 399); h = r.uniform(1.4, 3.6); a = r.uniform(0, 3.1); w = r.uniform(.5, 1); q = [(x_ - math.cos(a) * w, -2.8, z_ - math.sin(a) * w), (x_ + math.cos(a) * w, -2.8, z_ + math.sin(a) * w), (x_ + math.cos(a) * w * .2, -2.8 + h, z_ + math.sin(a) * w * .2)]; co = r.choice(G); m.quad(q, [(0, 0)] * 3, PLAIN, .5, co); m.quad(q[::-1], [(0, 0)] * 3, PLAIN, .5, co)
m = new('on_price')
for x_ in (-180, -40, 130, 250): m.beam((x_, 0, 353), (x_, 5, 353), .3, IRON); m.box(x_, 353.3, 6, .3, 4, 7.2, PLAIN, hexc('#1f6f94'), bottom=True); m.box(x_, 353.5, 5, .1, 5.2, 5.7, PLAIN, WHITE, bottom=True); m.box(x_ - 1, 353.5, 3, .1, 4.5, 4.9, PLAIN, WHITE, bottom=True)
# ---------------------------------------------------------------- soft shading, traced once and stored per corner
def tree(ms):
    v, f = [], []
    for q in ms: n = len(v); v += q.v; f += [tuple(i + n for i in t) for t in q.f]
    n = len(v); v += [(-3000, -372, 0), (3000, -372, 0), (3000, 3000, 0), (-3000, 3000, 0)]; f.append((n, n + 1, n + 2, n + 3)); return BVHTree.FromPolygons(v, f)
DIRS = []
for i in range(28): t = (i + .5) / 28; a = i * 2.39996; q = math.sqrt(t); DIRS.append((q * math.cos(a), q * math.sin(a), math.sqrt(1 - t)))
def shade_faces(m, bvh, reach, lo, hi):
    ao = []
    for f in m.f[lo:hi]:
        P_ = [Vector(m.v[i]) for i in f]; c = sum(P_, Vector()) / len(P_); n = (P_[1] - P_[0]).cross(P_[-1] - P_[0])
        if n.length < 1e-6: ao += [1] * len(f); continue
        n.normalize(); u = (P_[1] - P_[0]).normalized(); w = n.cross(u); far = abs(c.x) > 560 or c.y > 480 or c.y < -640; one = max((P_[0] - q).length for q in P_) < 7
        def ray(p):
            s_ = 0
            for a, b_, h in DIRS:
                hit = bvh.ray_cast(p + n * .06, u * a + w * b_ + n * h, reach); s_ += 1 if hit[0] is None else (hit[3] / reach) ** 1.2 * .75
            return s_ / len(DIRS)
        if far: ao += [.45 + .55 * min(1, p.z / 40) for p in P_]
        elif one: ao += [ray(c)] * len(f)
        else: ao += [ray(p + (c - p) * min(.12, .7 / max((c - p).length, .01) + .02)) for p in P_]
    return ao
def job(a): return shade_faces(*JOB, a[0], a[1])
def shade(m, bvh, reach=70):
    global JOB
    import multiprocessing as mp
    JOB = (m, bvh, reach); n = len(m.f); step = 1500
    if n < 3000: return shade_faces(m, bvh, reach, 0, n)
    with mp.get_context('fork').Pool(4) as p: return [v for part in p.map(job, [(i, min(n, i + step)) for i in range(0, n, step)], 1) for v in part]
if __name__ == '__main__':
    base = tree([city] + [P[k] for k in ('off_zone', 'off_build', 'off_stad', 'off_move')]); print('faces', len(city.f), {k: len(v.f) for k, v in P.items()}, flush=True)
    obs = [m.build(f'city_{a}_{b}', o) for (a, b), (m, o) in city.split(shade(city, base)).items()]; print('chunks', len(obs), sum(len(o.data.loops) for o in obs))
    pm = posters.build('posters', shade(posters, base)); pm.data.materials.clear(); pm.data.materials.append(mat('posters')); obs.append(pm)
    full = tree([city] + [v for k, v in P.items() if k.startswith('on_') and k not in ('on_gone', 'on_land', 'on_new', 'on_move', 'on_road')])
    for k, v in P.items(): obs.append(v.build(k, shade(v, base if k.startswith('off') else full, 40)))
    import json
    def solid(m): # footprints the player cannot walk through
        out = set()
        for f in m.f:
            q = [m.v[i] for i in f]; xs, zs, ys = [p[0] for p in q], [-p[1] for p in q], [p[2] for p in q]
            if min(ys) < 1 and max(ys) > 1.6 and abs(sum(xs)/len(xs)) < 640 and -600 < sum(zs)/len(zs) < 420: out.add(tuple(round(v, 1) for v in (min(xs), min(zs), max(xs), max(zs))))
        return sorted(out)
    json.dump({'city': solid(city), **{k: solid(v) for k, v in P.items()}}, open(OUT + '/solid.json', 'w'), separators=(',', ':'))
    export(OUT + '/city.glb', obs); print('ok')
