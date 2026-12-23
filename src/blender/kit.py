"""Shared mesh helpers. World is x = east, y = up, z = south; Blender gets (x, -z, y)."""
import bpy, math, random
from mathutils import Vector
PLAIN, BRICK, STONE, GLASS, SHOP, CONC, ROOF, LEAF = range(8)   # facade styles read by the Godot shader

def hexc(h):
    h = h.lstrip('#'); f = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))

class Mesh:
    """Quads with metre positions, window-cell UVs, a style and seed (UV2) and a tint."""
    def __init__(s): s.v, s.f, s.uv, s.uv2, s.col, s.coarse = [], [], [], [], [], False
    def quad(s, pts, uvs, style, seed, col):
        n = len(s.v); s.v += [(p[0], -p[2], p[1]) for p in pts]; s.f.append(tuple(range(n, n + len(pts))))
        s.uv += uvs; s.uv2 += [(style / 8 + .0625, seed)] * len(pts); s.col += [col] * len(pts)
    def wall(s, a, b, y0, y1, style, seed, col, cell=3.2, floor=3.6, nx=None):
        """Vertical wall from a=(x,z) to b=(x,z), outside on the right of a->b, split so shading can vary."""
        L = math.dist(a, b); cu = max(1, round(L / cell)); cv = max(1, round((y1 - y0) / floor)); uo = round(seed * 997) % 61
        hs = [0] + [h for h in (4, 12, 28, 60, 110) if h < (y1 - y0) * .85] + [y1 - y0]; k = nx or (2 if L > 14 else 1)
        if s.coarse: hs, k = [0, y1 - y0], 1
        for i in range(k):
            p, q = i / k, (i + 1) / k; A = (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p); B = (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
            for h0, h1 in zip(hs, hs[1:]):
                v0, v1 = cv * h0 / (y1 - y0), cv * h1 / (y1 - y0)
                s.quad([(A[0], y0 + h0, A[1]), (B[0], y0 + h0, B[1]), (B[0], y0 + h1, B[1]), (A[0], y0 + h1, A[1])],
                       [(uo + cu * p, v0), (uo + cu * q, v0), (uo + cu * q, v1), (uo + cu * p, v1)], style, seed, col)
    def box(s, x, z, w, d, y0, y1, style=PLAIN, col=(.5, .5, .5), seed=.5, top=True, topcol=None, cell=3.2, floor=3.6, bottom=False):
        """Centred at x,z."""
        x0, x1, z0, z1 = x - w / 2, x + w / 2, z - d / 2, z + d / 2
        small = style in (PLAIN, ROOF) and max(w, d, y1 - y0) < 20
        for i, (a, b) in enumerate((((x0, z1), (x1, z1)), ((x1, z1), (x1, z0)), ((x1, z0), (x0, z0)), ((x0, z0), (x0, z1)))):
            if small: s.quad([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], [(0, 0), (1, 0), (1, 1), (0, 1)], style, seed, col)
            else: s.wall(a, b, y0, y1, style, (seed + i * .137) % 1, col, cell, floor)
        if top: s.quad([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], [(x0, z1), (x1, z1), (x1, z0), (x0, z0)], ROOF if style != PLAIN else PLAIN, seed, topcol or (col if style == PLAIN else (.16, .15, .15)))
        if bottom: s.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], [(0, 0)] * 4, PLAIN, seed, col)
    def prism(s, x, z, r, y0, y1, n=12, style=PLAIN, col=(.5, .5, .5), r1=None, top=True, seed=.5, sz=1, rot=0):
        r1 = r if r1 is None else r1; P = lambda i, q: (x + math.cos(rot + i / n * math.tau) * q, z - math.sin(rot + i / n * math.tau) * q * sz)
        for i in range(n):
            a, b, c, d = P(i, r), P(i + 1, r), P(i + 1, r1), P(i, r1); cu = max(1, round(math.dist(a, b) / 3.2)); cv = max(1, round((y1 - y0) / 3.6))
            s.quad([(a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], y1, c[1]), (d[0], y1, d[1])], [(i * cu, 0), (i * cu + cu, 0), (i * cu + cu, cv), (i * cu, cv)], style, seed, col)
        if top and r1 > .01: s.quad([(*P(i, r1),) and (P(i, r1)[0], y1, P(i, r1)[1]) for i in range(n)], [(0, 0)] * n, ROOF if style != PLAIN else PLAIN, seed, col if style == PLAIN else (.2, .2, .2))
    def beam(s, a, b, t, col, style=PLAIN):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.cross(Vector((0, 1, 0)) if abs(d.y) < .95 else Vector((1, 0, 0))).normalized() * t / 2; w = d.cross(u).normalized() * t / 2
        c = [u + w, w - u, -u - w, u - w]
        for i in range(4): s.quad([a + c[(i + 1) % 4], a + c[i], b + c[i], b + c[(i + 1) % 4]], [(0, 0)] * 4, style, .5, col)
    def split(s, ao, cell=240):
        """Cut into squares so whatever is off screen is skipped."""
        out, k = {}, 0
        for f in s.f:
            p = s.v[f[0]]; m, a = out.setdefault((round(p[0] / cell), round(p[1] / cell)), (Mesh(), [])); n = len(m.v); L = len(f)
            m.v += [s.v[i] for i in f]; m.f.append(tuple(range(n, n + L))); m.uv += s.uv[k:k + L]; m.uv2 += s.uv2[k:k + L]; m.col += s.col[k:k + L]; a += ao[k:k + L]; k += L
        return out
    def build(s, name, ao=None, coll=None):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); L = len(me.loops)
        for nm, data in (('UVMap', s.uv), ('UV2', s.uv2)):
            la = me.uv_layers.new(name=nm); la.data.foreach_set('uv', [c for t in data for c in t])
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); a = ao or [1] * L
        ca.data.foreach_set('color', [c for t, o in zip(s.col, a) for c in (*t[:3], o)])
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.data.materials.append(mat('city')); return ob

def mat(name, col=(.8, .8, .8), rough=.6, metal=0, emit=0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m

def export(path, obs, **k):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_yup=True, export_apply=True, export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_animations=False, **k)
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
