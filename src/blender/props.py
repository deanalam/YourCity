"""Vehicles, trees and street furniture. Vertex colour alpha: 1 painted (tinted per car), .8 glass, .6 plain, .4 glowing. Run: python props.py OUT_DIR"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
from kit import *
import bmesh
reset(); OUT = sys.argv[1]; PAINT, GL, PL, GLOW = 1, .8, .6, .4
class Prop:
    def __init__(s): s.v, s.f, s.c, s.sm = [], [], [], []
    def add(s, V, fs, col, k, smooth=False): n = len(s.v); s.v += [(p[0], -p[2], p[1]) for p in V]; s.f += [tuple(i + n for i in f) for f in fs]; s.c += [(*col, k)] * len(fs); s.sm += [smooth] * len(fs)
    def box(s, x, y, z, w, h, d, col, k=PL):  # centred in x,z; y is the base
        V = [(x + a * w / 2, y + b * h, z + c * d / 2) for a, b, c in ((-1, 0, 1), (1, 0, 1), (1, 1, 1), (-1, 1, 1), (-1, 0, -1), (1, 0, -1), (1, 1, -1), (-1, 1, -1))]; s.add(V, [(0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7), (4, 5, 1, 0)], col, k)
    def cyl(s, a, b, r, col, k=PL, n=10, r2=None, cap=True):
        a, b = Vector(a), Vector(b); r2 = r if r2 is None else r2; d = (b - a).normalized(); u = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized(); w = d.cross(u); V = []
        for p, q in ((a, r), (b, r2)): V += [p + (u * math.cos(i / n * math.tau) + w * math.sin(i / n * math.tau)) * q for i in range(n)]
        s.add(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], col, k, True)
        if cap: s.add(V, [tuple(range(n))[::-1], tuple(range(n, 2 * n))], col, k)
    def loft(s, secs, col, k, n=5):
        """secs: (z, half width, y low, y high, roundness) sections joined front to back."""
        V, fs = [], []; ring = []
        for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
            for i in range(n): t = i / (n - 1) * math.pi / 2; ring.append((sx, sy, *((math.sin(t), math.cos(t)) if (sx > 0) == (sy < 0) else (math.cos(t), math.sin(t)))))
        for z, w, y0, y1, r in secs:
            for sx, sy, cx, cy in ring: V.append((sx * (w - r + r * cx), (y0 if sy < 0 else y1) + sy * (-r + r * cy), z))
        m = len(ring)
        for a in range(len(secs) - 1):
            for i in range(m): j = (i + 1) % m; fs.append((a * m + i, a * m + j, (a + 1) * m + j, (a + 1) * m + i))
        fs += [tuple(range(m))[::-1], tuple(range((len(secs) - 1) * m, len(secs) * m))]; s.add(V, fs, col, k, True)
    def wheel(s, x, z, r=.34, w=.24):
        o = 1 if x > 0 else -1; s.cyl((x - o * w * .7, r, z), (x + o * .02, r, z), r, (.012, .012, .013), PL, 18); s.cyl((x + o * .02, r, z), (x + o * .035, r, z), r * .64, (.35, .36, .38), PL, 14); s.cyl((x + o * .03, r, z), (x + o * .045, r, z), r * .2, (.08, .08, .08), PL, 8)
        s.cyl((x - o * w, r + .03, z), (x + o * .004, r + .03, z), r * 1.17, (.006, .006, .007), PL, 18)
    def build(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', [q for f, c in zip(s.f, s.c) for _ in f for q in c]); me.polygons.foreach_set('use_smooth', s.sm)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat('prop')); bpy.context.view_layer.objects.active = ob; ob.select_set(True); m = ob.modifiers.new('e', 'EDGE_SPLIT'); m.split_angle = math.radians(38); return ob
W3, GLASSC, RED, HEAD, TRIM = (1, 1, 1), (.012, .016, .02), (1, .03, .02), (1, .93, .78), (.02, .02, .022)
obs = []
def car(name, body, cabin, wz, ln, w, r=.34, extra=None):
    p = Prop(); p.loft(body, W3, PAINT); p.loft(cabin, GLASSC, GL); z0, z1 = body[0][0], body[-1][0]
    top = [(z, hw * .97, y1 - .05, y1 + .012, .02) for z, hw, y0, y1, q in cabin[1:-1]]; p.loft(top, W3, PAINT, 3)
    for sx in (-1, 1):
        for z in wz: p.wheel(sx * (w - .01), z, r)
        fy = body[1][3] - .2; p.box(sx * (w - .28), fy, z1 - .1, .4, .13, .2, HEAD, GLOW); p.box(sx * (w - .26), body[0][3] - .24, z0 + .06, .42, .13, .16, RED, GLOW); p.box(sx * (w + .06), 1.0, cabin[-1][0] - .55, .16, .11, .1, W3, PAINT)
        mid = (cabin[1][0] + cabin[-2][0]) / 2; p.box(sx * (cabin[1][1] - .035), body[3][3] - .06, mid, .05, cabin[1][3] - body[3][3] + .04, .09, W3, PAINT)
        for dz in (0, 1.0): p.box(sx * (w + .001), .42, mid + dz - .1, .006, .42, .012, TRIM); p.box(sx * (w + .008), .8, mid + dz - .28, .02, .025, .14, (.3, .3, .3))
    p.box(0, .38, z1 - .02, w * 1.2, .16, .08, TRIM); p.box(0, .26, z1 - .06, w * 1.7, .1, .14, TRIM); p.box(0, .26, z0 + .06, w * 1.7, .12, .14, TRIM); p.box(0, .5, z0 - .005, .5, .11, .02, (.75, .62, .15))
    if extra: extra(p)
    obs.append(p.build(name))
sedan = [(-2.35, .74, .42, .78, .12), (-2.25, .84, .3, .93, .14), (-1.3, .92, .2, .97, .13), (0, .93, .19, .93, .12), (1.1, .92, .2, .92, .13), (2.0, .86, .24, .8, .14), (2.3, .72, .34, .68, .14)]
car('sedan', sedan, [(-1.95, .62, .8, .95, .05), (-1.15, .68, .85, 1.36, .12), (-.2, .7, .85, 1.43, .12), (.35, .69, .85, 1.38, .12), (1.25, .7, .8, .92, .05)], (-1.4, 1.42), 4.6, .92)
car('taxi', sedan, [(-1.95, .62, .8, .95, .05), (-1.15, .68, .85, 1.36, .12), (-.2, .7, .85, 1.43, .12), (.35, .69, .85, 1.38, .12), (1.25, .7, .8, .92, .05)], (-1.4, 1.42), 4.6, .92, extra=lambda p: (p.box(0, 1.44, -.1, .62, .16, .2, (1, .85, .45), GLOW), [p.box(s_ * .932, .66, z * .16 - .8, .006, .07, .08, TRIM) for s_ in (-1, 1) for z in range(12)]))
car('suv', [(-2.35, .82, .45, 1.0, .12), (-2.28, .92, .34, 1.1, .12), (-1.2, .97, .26, 1.1, .11), (0, .98, .26, 1.08, .1), (1.1, .97, .26, 1.08, .11), (2.05, .93, .3, 1.0, .12), (2.35, .82, .42, .9, .12)], [(-2.28, .74, 1.0, 1.1, .05), (-2.0, .78, 1.0, 1.66, .1), (-.5, .8, 1.0, 1.76, .1), (.35, .78, 1.0, 1.7, .1), (1.2, .78, 1.0, 1.08, .05)], (-1.42, 1.45), 4.7, .97, .39)
p = Prop(); p.loft([(1.2, 1.0, .5, 2.2, .1), (2.4, 1.0, .45, 2.2, .14), (2.95, .98, .45, 1.35, .14), (3.4, .9, .5, 1.2, .14)], W3, PAINT); p.loft([(2.35, .9, 1.35, 2.1, .06), (2.98, .88, 1.32, 1.42, .04)], GLASSC, GL); p.box(0, .75, -1.2, 2.2, 2.55, 4.9, (.72, .71, .68)); p.box(0, .5, -1.2, 2.0, .25, 4.9, TRIM); p.box(0, .95, -3.66, 1.9, 2.1, .04, (.55, .55, .54))
for sx in (-1, 1): [p.wheel(sx * 1.0, z, .43) for z in (-2.3, 2.35)]; p.box(sx * .85, .62, -3.68, .2, .2, .05, RED, GLOW); p.box(sx * .7, .78, 3.4, .28, .16, .06, HEAD, GLOW); p.box(sx * 1.0, 1.35, 1.75, .02, .62, .8, GLASSC, GL)
obs.append(p.build('truck'))
p = Prop(); p.loft([(-5.9, 1.2, .5, 2.95, .14), (-5.7, 1.27, .36, 3.08, .16), (5.7, 1.27, .36, 3.08, .16), (5.95, 1.2, .5, 2.95, .14)], (.75, .76, .76), PL); p.box(0, 1.02, 0, 2.56, .3, 11.3, (.45, .04, .035)); p.box(0, 1.45, 5.93, 2.2, 1.2, .08, GLASSC, GL); p.box(0, 2.72, 5.94, 1.5, .24, .08, (1, .6, .15), GLOW); p.box(0, 1.55, -5.9, 1.9, .9, .06, GLASSC, GL); p.box(0, 3.05, -2, 1.7, .28, 4, (.6, .6, .6))
for sx in (-1, 1): [p.box(sx * 1.272, 1.5, -5 + i * 1.25, .03, 1.08, 1.13, GLASSC, GL) for i in range(9)]; [p.wheel(sx * 1.25, z, .5) for z in (-3.6, 3.7)]; p.box(sx * .85, .75, 5.95, .3, .2, .06, HEAD, GLOW); p.box(sx * .95, .9, -5.92, .22, .3, .06, RED, GLOW)
obs.append(p.build('bus'))
IRONC = (.018, .022, .022)
p = Prop(); p.cyl((0, 0, 0), (0, .9, 0), .14, IRONC, PL, 8, .1); p.cyl((0, .9, 0), (0, 7.4, 0), .085, IRONC, PL, 8, .06); p.cyl((0, 7.3, 0), (1.0, 8, 0), .05, IRONC, PL, 6); p.cyl((1.0, 8, 0), (2.2, 8.05, 0), .045, IRONC, PL, 6); p.box(2.1, 7.92, 0, .8, .14, .3, IRONC); p.box(2.1, 7.88, 0, .62, .05, .22, (1, .8, .5), GLOW); p.box(0, 3.4, .3, .5, 1.4, .03, (.4, .05, .04)); obs.append(p.build('lamp'))
p = Prop(); p.cyl((0, 0, 0), (0, 3, 0), .07, (.02, .09, .06), PL, 8); p.cyl((0, 2.95, 0), (0, 3.05, 0), .16, (.02, .09, .06), PL, 10)
for k in range(5): a, b = math.pi * k / 5, math.pi * (k + 1) / 5; p.cyl((0, 3.27 - .22 * math.cos(a), 0), (0, 3.27 - .22 * math.cos(b), 0), max(.01, .22 * math.sin(a)), ((.95, 1, .9) if k < 3 else (.05, .5, .25)), GLOW, 12, max(.01, .22 * math.sin(b)), False)
obs.append(p.build('globe'))
p = Prop(); p.cyl((0, 0, 0), (0, 5.6, 0), .09, IRONC, PL, 8); p.cyl((0, 5.5, 0), (-5.2, 5.9, 0), .06, IRONC, PL, 6)
for x in (-3, -5): p.box(x, 4.85, 0, .34, 1.0, .3, (.62, .45, .03))
p.box(.2, 2.3, .1, .3, .36, .25, IRONC); obs.append(p.build('signal'))
p = Prop(); p.cyl((0, 0, 0), (0, .62, 0), .13, (.5, .04, .03), PL, 10); p.cyl((0, .62, 0), (0, .78, 0), .15, (.5, .04, .03), PL, 10, .05); p.cyl((-.22, .42, 0), (.22, .42, 0), .06, (.5, .04, .03), PL, 8); obs.append(p.build('hydrant'))
p = Prop(); p.box(0, .15, 0, .6, 1.0, .55, (.02, .06, .2)); p.cyl((-.3, 1.15, 0), (.3, 1.15, 0), .275, (.02, .06, .2), PL, 14); obs.append(p.build('mailbox'))
p = Prop(); [p.box(0, .42, z, 1.8, .04, .1, (.16, .08, .035)) for z in (-.18, -.05, .08)]; [p.box(0, y, -.27, 1.8, .1, .04, (.16, .08, .035)) for y in (.6, .76)]; [p.box(x, 0, -.08, .05, .8, .42, IRONC) for x in (-.8, .8)]; obs.append(p.build('bench'))
p = Prop(); p.box(0, 0, 0, 1.2, 1.12, .55, (.13, .065, .03)); p.box(0, 1.12, .02, 1.34, .05, .68, (.2, .1, .045)); p.box(0, .35, .285, .7, .5, .02, (.5, .38, .14)); p.box(-.1, 1.17, .05, .34, .012, .44, (.85, .83, .78)); obs.append(p.build('podium'))
for name, tones, H in (('tree', [(.16, .26, .05), (.26, .32, .07), (.36, .31, .06)], 7), ('tree2', [(.42, .22, .03), (.5, .32, .05), (.3, .28, .06)], 5.6)):
    r = random.Random(H); p = Prop(); p.cyl((0, 0, 0), (.1, H * .45, 0), .16, (.05, .036, .026), PL, 8, .1); tips = []
    for i in range(7): a = i * 2.4; q = (math.cos(a) * r.uniform(.8, 1.7), H * r.uniform(.6, .85), math.sin(a) * r.uniform(.8, 1.7)); p.cyl((.1, H * r.uniform(.34, .45), 0), q, .07, (.05, .036, .026), PL, 5, .02, False); tips.append(q)
    for i in range(620):
        c = r.choice(tips + [(0, H * .8, 0)]); d = [r.gauss(0, .52), r.gauss(0, .45), r.gauss(0, .52)]; o = Vector(c) + Vector(d); u = Vector((r.gauss(0, 1), r.gauss(0, .5), r.gauss(0, 1))).normalized(); w = u.cross(Vector((r.gauss(0, 1), 1.2, r.gauss(0, 1)))).normalized(); L = r.uniform(.2, .36); t = r.choice(tones); f = r.uniform(.6, 1.25) * (.6 + .4 * min(1, max(0, (d[1] + .6)))); p.add([o - u * L, o + w * L * .55, o + u * L, o - w * L * .55], [(0, 1, 2, 3)], tuple(q * f for q in t), PL)
    obs.append(p.build(name))
export(OUT + '/props.glb', obs); print('props ok', [(o.name, len(o.data.polygons)) for o in obs])
