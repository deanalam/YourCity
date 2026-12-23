"""Dresses the CC0 MakeHuman base body as a cast of townspeople. Run: python people.py MPFB_DATA_DIR OUT_DIR"""
import sys, os, json, gzip, math, random
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from kit import *
import bmesh
D, OUT = sys.argv[1], sys.argv[2]
SKIN, HAIR, EYE, SHIRT, COAT, PANTS, LEATHER, METAL = range(8)
# ---- base mesh
V0, UVS, F, G = [], [], [], {}
g = None
for l in open(D + '/3dobjs/base.obj'):
    t = l.split()
    if not t: continue
    if t[0] == 'v': V0.append([float(x) for x in t[1:4]])
    elif t[0] == 'g': g = t[1]
    elif t[0] == 'f': G.setdefault(g, []).append(len(F)); F.append([int(x.split('/')[0]) - 1 for x in t[1:]])
V0 = np.array(V0); RIG = json.load(open(D + '/rigs/standard/rig.game_engine.json')); RIG = RIG.get('bones', RIG)
W = json.load(open(D + '/rigs/standard/weights.game_engine.json')); W = W.get('weights', W); WB = list(W); WM = np.zeros((len(V0), len(WB)))
for i, b in enumerate(WB):
    for v, w in W[b]: WM[v, i] = w
WM /= np.maximum(WM.sum(1, keepdims=True), 1e-6)
def target(name):
    p = f'{D}/targets/macrodetails/{name}.target.gz'; d = np.zeros_like(V0)
    if not os.path.exists(p): print('missing', name); return d
    for l in gzip.open(p, 'rt'):
        t = l.split()
        if len(t) == 4 and t[0] != '#': d[int(t[0])] = [float(x) for x in t[1:]]
    return d
verts_of = lambda gr: np.unique([v for f in G[gr] for v in F[f]])
def smooth(P, faces, it, keep_edge=True, lam=.5):
    n = len(P); e = np.array([(a, b) for f in faces for a, b in zip(f, f[1:] + f[:1])]); u, c = np.unique(np.sort(e, 1), axis=0, return_counts=True)
    A = np.concatenate([u, u[:, ::-1]]); deg = np.bincount(A[:, 0], minlength=n)[:, None]; edge = np.unique(u[c == 1]); P = P.copy(); EA = np.concatenate([u[c == 1], u[c == 1][:, ::-1]]); ed = np.bincount(EA[:, 0], minlength=n)[:, None]
    for _ in range(it):
        s = np.zeros_like(P); np.add.at(s, A[:, 0], P[A[:, 1]]); Q = P + lam * (s / np.maximum(deg, 1) - P)
        if keep_edge:
            es = np.zeros_like(P); np.add.at(es, EA[:, 0], P[EA[:, 1]]); Q[edge] = P[edge] * .5 + .5 * es[edge] / np.maximum(ed[edge], 1)
        P = np.where(deg > 0, Q, P)
    return P
def normals(P, faces):
    N = np.zeros_like(P)
    for f in faces: a, b, c = P[f[0]], P[f[1]], P[f[-1]]; n = np.cross(b - a, c - a); N[f] += n
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

class Body:
    def __init__(s, sex, race, age='young', muscle='averagemuscle', weight='averageweight', mix=None, scale=1.0):
        d = target(f'universal-{sex}-{age}-{muscle}-{weight}') + target(f'{race}-{sex}-{age}')
        if mix: d = d * (1 - mix[1]) + (target(f'universal-{sex}-{mix[0]}-{muscle}-{weight}') + target(f'{race}-{sex}-{mix[0]}')) * mix[1]
        P = (V0 + d) * .1; P *= scale; s.sex = sex; s.P = P; P[:, 1] -= P[verts_of('body'), 1].min(); s.v, s.f, s.c, s.w = [], [], [], []
        s.J = {b: (s.joint(i['head']), s.joint(i['tail'])) for b, i in RIG.items()}
    def joint(s, j):
        if j['strategy'] == 'CUBE': return s.P[verts_of(j['cube_name'])].mean(0)
        if j['strategy'] == 'VERTEX': return s.P[j['vertex_index']]
        return s.P[j['vertex_indices']].mean(0)
    def add(s, P, faces, col, slot, w):
        """col: rgb or per-vertex array; w: bone name or weight matrix."""
        n = len(s.v); s.v += P.tolist() if hasattr(P, 'tolist') else P; s.f += [[i + n for i in f] for f in faces]; k = len(P)
        col = np.broadcast_to(np.array(col, float), (k, 3)); s.c += [(*c, slot / 8 + .0625) for c in col.tolist()]
        if isinstance(w, str): m = np.zeros((k, len(WB))); m[:, WB.index(w)] = 1; w = m
        s.w.append(w)
    def part(s, group, pred, col, slot, inflate=0, it=0, shape=None, thick=0, flat=0):
        fs = [F[i] for gr in group for i in G[gr]]; ok = pred(s.P); fs = [f for f in fs if all(ok[v] for v in f)]
        if not fs: print('empty part'); return None
        ids = np.unique([v for f in fs for v in f]); m = -np.ones(len(s.P), int); m[ids] = range(len(ids)); fs = [[int(m[v]) for v in f] for f in fs]; P = s.P[ids]
        if it: P = smooth(P, fs, it)
        N = normals(P, fs); P = P + N * (np.reshape(inflate(P), (-1, 1)) if callable(inflate) else inflate)
        if shape: P = shape(P)
        w = WM[ids]; c = col(P, N) if callable(col) else col
        s.add(P, fs, c, slot, w)
        if thick:  # turn the open edge inward so cloth has a visible thickness
            cnt = {}
            for f in fs:
                for a, b in zip(f, f[1:] + f[:1]): cnt[(a, b)] = 1
            ed = [(a, b) for a, b in cnt if (b, a) not in cnt]; vs = sorted({v for e in ed for v in e}); k = {v: i + len(vs) for i, v in enumerate(vs)}; o = {v: i for i, v in enumerate(vs)}
            Q = np.concatenate([P[vs], P[vs] - N[vs] * thick]); cc = np.broadcast_to(np.array(c, float), (len(P), 3))[vs]; s.add(Q, [[o[b], o[a], k[a], k[b]] for a, b in ed], np.concatenate([cc * .75, cc * .4]), slot, np.concatenate([w[vs]] * 2))
        return P
    def ring(s, y, h, out, col, slot, bone, P, tilt=0, n=32, drop=0):
        """Band around the body at height y, following the cloth beneath."""
        sl = P[(abs(P[:, 1] - y) < .03) & (abs(P[:, 0]) < .3)]; c = sl.mean(0); V, fs = [], []; ang = np.arctan2(sl[:, 2] - c[2], sl[:, 0] - c[0]); rad = np.hypot(sl[:, 2] - c[2], sl[:, 0] - c[0])
        R_ = [max([q for a, q in zip(ang, rad) if abs((a - t + math.pi) % math.tau - math.pi) < .28] or [rad.mean()]) if not drop else .054 + .012 * abs(math.cos(t)) for t in np.arange(n) / n * math.tau]
        for i in range(n):
            t = i / n * math.tau; r = (R_[i - 1] + R_[i] * 2 + R_[(i + 1) % n]) / 4 + out
            for dy, dr in ((-h / 2, -.012), (-h / 2, 0), (h / 2, 0), (h / 2, -.012)): V.append([c[0] + math.cos(t) * (r + dr), y + dy - drop * math.sin(t), c[2] * (0 if drop else 1) + (s.J['neck_01'][0][2] + .012 if drop else 0) + math.sin(t) * (r + dr)])
        for i in range(n):
            a, b = i * 4, (i + 1) % n * 4
            for k in range(3): fs.append([a + k, a + k + 1, b + k + 1, b + k])
        s.add(V, fs, col, slot, bone); return c, R_
    def disc(s, c, r, h, col, slot, bone, axis='z', n=10):
        V = []; fs = []
        for i in range(n): a = i / n * math.tau; V += [[c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2]], [c[0] + math.cos(a) * r * .8, c[1] + math.sin(a) * r * .8, c[2] + h]]
        for i in range(n): a, b = i * 2, (i + 1) % n * 2; fs.append([a, b, b + 1, a + 1])
        fs.append([i * 2 + 1 for i in range(n)]); s.add(V, fs, col, slot, bone)
    def blocks(s, c, d, col, slot, bone, rot=0):
        x, y, z = [q / 2 for q in d]; ca, sa = math.cos(rot), math.sin(rot); V = [[c[0] + a * x * ca - b * y * sa, c[1] + a * x * sa + b * y * ca, c[2] + e * z] for a, b, e in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        s.add(V, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [3, 0, 4, 7]], col, slot, bone)
    def lathe(s, c, prof, col, slot, bone, n=36, fn=None):
        prof = [(r, y) for r, y in prof]
        V, fs = [], []
        for r, y in prof:
            for i in range(n): a = i / n * math.tau; p = [math.cos(a) * r, y, math.sin(a) * r * 1.18]; p = fn(p, r, a) if fn else p; V.append([c[0] + p[0], c[1] + p[1], c[2] + p[2]])
        for k in range(len(prof) - 1):
            for i in range(n): j = (i + 1) % n; fs.append([k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j])
        s.add(V, fs, col, slot, bone)
    def finish(s, name, ratio=None):
        me = bpy.data.meshes.new(name); me.from_pydata([(x, -z, y) for x, y, z in s.v], [], s.f); me.validate(); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', [q for c in s.c for q in c])
        uv = me.uv_layers.new(name='UVMap'); vs = np.array(s.v); li = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', li); a = vs[li]; uv.data.foreach_set('uv', np.stack([a[:, 0] + a[:, 2] * .8, a[:, 1]], 1).ravel())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat('person')); wm = np.concatenate(s.w)
        for i, b in enumerate(WB):
            vg = ob.vertex_groups.new(name=b); nz = np.nonzero(wm[:, i] > .01)[0]
            for v in nz: vg.add([int(v)], float(wm[v, i]), 'REPLACE')
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
        if ratio: md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = ratio; bpy.ops.object.modifier_apply(modifier='d')
        ar = bpy.data.armatures.new(name + '_rig'); ao = bpy.data.objects.new(name + '_rig', ar); bpy.context.scene.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT'); B = lambda p: (p[0], -p[2], p[1])
        for b, (h, t) in s.J.items(): eb = ar.edit_bones.new(b); eb.head = B(h); eb.tail = B(t) if np.linalg.norm(h - t) > .005 else (h[0], -h[2], h[1] + .05)
        for b, i in RIG.items():
            if i.get('parent'): ar.edit_bones[b].parent = ar.edit_bones[i['parent']]
        bpy.ops.object.mode_set(mode='OBJECT'); ob.parent = ao; md = ob.modifiers.new('a', 'ARMATURE'); md.object = ao; print(name, len(me.vertices), len(me.polygons)); return [ao, ob]

rnd = np.random.RandomState(3); K = [(rnd.randn(3) * f, rnd.rand() * 6) for f in (9, 9, 17, 17, 34, 34, 70, 70)]
noise = lambda P, lo=0, hi=8: sum(np.sin(P @ k + p) for k, p in K[lo:hi]) / (hi - lo) ** .5
def person(name, sex, race, skin, hair, shirt, pants, shoes, coat=None, hat=None, beard=0, vest=None, tie=None, scarf=None, glasses=False, hairdo='short', belt=True, opencoat=True, ratio=None, **kw):
    b = Body(sex, race, **kw); J, P = b.J, b.P; H = lambda c: np.array(hexc(c)); skin, hairc, shirt, pants, shoes = map(H, (skin, hair, shirt, pants, shoes)); top = P[verts_of('body'), 1].max()
    pel, neck, head = J['pelvis'][0], J['neck_01'][0], J['head'][0]; waist = J['spine_01'][0][1] + .02; crotch = J['thigh_l'][0][1] - .07; ankle = J['foot_l'][0][1]; wrist = J['hand_l'][0]; sh = J['upperarm_l'][0]; col_y = neck[1] + .035
    eyeL, eyeR = P[verts_of('helper-l-eye')].mean(0), P[verts_of('helper-r-eye')].mean(0); er = np.ptp(P[verts_of('helper-l-eye'), 1]) / 2; ey = eyeL[1]; mouth = np.array([0, ey - .066, 0])
    armax = (wrist - sh) / np.linalg.norm(wrist - sh); al = np.linalg.norm(wrist - sh)
    def armt(Q): A = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1) - sh; t = A @ armax; return np.where(np.linalg.norm(A - np.outer(t, armax), axis=1) < .13, t, -1)
    face_z = P[(abs(P[:, 0]) < .01) & (abs(P[:, 1] - ey) < .02)][:, 2].max()
    AW = WM[:, [i for i, q in enumerate(WB) if q.startswith(('upperarm', 'lowerarm', 'hand'))]].sum(1); NW = WM[:, [WB.index('neck_01'), WB.index('head')]].sum(1); bv = verts_of('body'); NP = P[bv][(NW[bv] > .6) & (np.abs(P[bv, 0]) < .08)]
    # skin
    def skincol(Q, N):
        n = noise(Q * 3) * .035; c = skin * (1 + n)[:, None]; front = np.clip((Q[:, 2] - (face_z - .075)) / .03, 0, 1); x, y = np.abs(Q[:, 0]), Q[:, 1]
        blush = np.exp(-((x - .035) / .02) ** 2 - ((y - ey + .04) / .02) ** 2) + np.exp(-(x / .014) ** 2 - ((y - ey + .038) / .014) ** 2) + np.exp(-((x - .075) / .012) ** 2 - ((y - ey + .02) / .03) ** 2); c = c * (1 + np.outer(np.minimum(blush, 1), [.12, -.12, -.12]))
        sock = np.exp(-((x - abs(eyeL[0])) / .02) ** 2 - ((y - ey) / .011) ** 2) * front; c = c * (1 - .38 * sock[:, None])
        brow = np.clip(1.3 - np.abs((y - (ey + .0215 - ((x - .03) / .03) ** 2 * .005)) / .0045), 0, 1) * np.clip((x - .009) / .006, 0, 1) * np.clip((.055 - x) / .008, 0, 1) * front; c = c * (1 - .85 * brow[:, None]) + hairc * .6 * .85 * brow[:, None]
        lip = np.clip(1.5 - np.hypot(x / .023, (y - mouth[1]) / .0085), 0, 1) * front; lc = skin * np.array([.85, .5, .5]) * (1.15 if sex == 'female' else .95); c = c * (1 - .7 * lip[:, None]) + lc * .7 * lip[:, None]
        if beard:
            jaw = np.clip((ey - .043 - y + (x / .07) ** 2 * .03) / .012, 0, 1) * np.clip((y - (ey - .135)) / .02, 0, 1) * np.clip((Q[:, 2] - head[2] + .005) / .02, 0, 1) * (1 - np.clip(1.25 - np.hypot(x / .024, (y - mouth[1]) / .0095), 0, 1)); c = c * (1 - (beard * jaw)[:, None]) + hairc * .8 * (beard * jaw)[:, None]
        if '-v' in sys.argv: print('ey', ey, 'mouth', mouth, 'head', head, 'face_z', face_z, 'neck', neck, 'chin', Q[(x < .01) & (Q[:, 2] > face_z - .03)][:, 1].min(), beard and jaw.max())
        scalp = np.clip((y - (ey + .062 - np.clip((face_z - .05 - Q[:, 2]) / .08, 0, 1) * .085)) / .01, 0, 1) * (Q[:, 1] > ey - .06); 
        return np.clip(c * (1 - .8 * scalp[:, None]) + hairc * .5 * .8 * scalp[:, None], 0, 1)
    b.part(['body'], lambda Q: (Q[:, 1] > neck[1] - .06) & (np.abs(Q[:, 0]) < .125), skincol, SKIN)
    b.part(['body'], lambda Q: armt(Q) > al - .045, skincol, SKIN)
    for g_ in ('helper-l-eyelashes-1', 'helper-r-eyelashes-1'): b.part([g_], lambda Q: Q[:, 0] < 9, hairc * .3, HAIR)
    for e in (eyeL, eyeR):
        n = 18; pr = [(0, 1), (.2, .98), (.24, .97), (.46, .888), (.5, .866), (.8, .6), (1, 0)]; V, fs, cs = [], [], []
        for k, (r, z) in enumerate(pr):
            for i in range(n): a = i / n * math.tau; V.append([e[0] + math.cos(a) * r * er, e[1] + math.sin(a) * r * er, e[2] + z * er]); cs.append([(.01, .01, .01), (.01, .01, .01), kw_iris, kw_iris * .55, (.62, .59, .56), (.6, .55, .52), (.5, .42, .4)][k])
        for k in range(len(pr) - 1):
            for i in range(n): j = (i + 1) % n; fs.append([k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j])
        b.add(V, fs, np.array([list(q) for q in cs]), EYE, 'head')
    # hair
    line = lambda Q: ey + .064 - np.clip((face_z - .045 - Q[:, 2]) / .07, 0, 1) * .075 - np.clip((head[2] + .0 - Q[:, 2]) / .05, 0, 1) * .055
    if hairdo != 'bald':
        th = {'short': .011, 'mid': .02, 'long': .024, 'bun': .013}[hairdo] * (.6 if hat else 1)
        b.part(['body'], lambda Q: (Q[:, 1] > line(Q)) & (np.abs(Q[:, 0]) < .12), lambda Q, N: hairc * (1 + .22 * noise(Q * [3, 1, 3], 4))[:, None], HAIR, inflate=lambda Q: th * (.35 + .65 * np.clip((Q[:, 1] - line(Q)) / .03, 0, 1)) * (1 + .22 * noise(Q * 2, 2)), it=2)
        if hairdo == 'long': b.part(['helper-hair'], lambda Q: (Q[:, 1] > neck[1] - .1) & ~((Q[:, 2] > head[2] + .035) & (Q[:, 1] < ey + .055) & (np.abs(Q[:, 0]) < .1)), lambda Q, N: hairc * (1 + .25 * noise(Q * [4, .7, 4], 4))[:, None], HAIR, it=2, inflate=lambda Q: .004 * noise(Q * 2, 3))
        if hairdo == 'bun': c = np.array([0, ey + .05, head[2] - .1]); b.lathe(c, [(.001, -.04), (.025, -.032), (.04, 0), (.026, .032), (.001, .04)], hairc, HAIR, 'head', 14)
    if beard > .6: b.part(['body'], lambda Q: (Q[:, 1] < ey - .055 + (Q[:, 0] / .07) ** 2 * .03) & (Q[:, 1] > ey - .125) & (Q[:, 2] > head[2] + .01) & (np.hypot(Q[:, 0] / .026, (Q[:, 1] - mouth[1]) / .011) > 1), lambda Q, N: hairc * (1 + .2 * noise(Q * 3, 4))[:, None], HAIR, inflate=lambda Q: .0045 * (1 + .4 * noise(Q * 3, 4)))
    # clothes from the body's own undersuit, loosened so muscles do not show through
    T = ['helper-tights']; wr = lambda k: (lambda Q: k[0] + k[1] * noise(Q * [1, 2.2, 1], 0, 6))
    def legs(cuff):
        def f(Q):
            for s_ in (1, -1):
                k, a, h = [q * [s_, 1, 1] for q in (J['calf_l'][0], J['foot_l'][0], J['thigh_l'][0])]; m = (Q[:, 0] * s_ > 0) & (Q[:, 1] < crotch); y = Q[:, 1]; t = np.clip((k[1] - y) / (k[1] - a[1]), 0, 1); u = np.clip((h[1] - y) / (h[1] - k[1]), 0, 1); ax = np.where((y < k[1])[:, None], k + (a - k) * t[:, None], h + (k - h) * u[:, None]); d = Q - ax; d[:, 1] = 0; r = np.linalg.norm(d, axis=1); want = np.where(y < k[1], .068 + (cuff - .068) * t, 0); nr = np.maximum(r, want * (1 + .05 * noise(Q * [1, 3, 1], 0, 4))); Q = np.where(m[:, None], Q + d * ((nr / np.maximum(r, 1e-4)) - 1)[:, None], Q)
            return Q
        return f
    def sleeve(rmin):
        def f(Q):
            t = np.clip(armt(Q) / al, 0, 1); s_ = np.sign(Q[:, 0]); ax = np.stack([s_ * (sh[0] + (wrist - sh)[0] * t), sh[1] + (wrist - sh)[1] * t, sh[2] + (wrist - sh)[2] * t], 1); d = Q - ax; r = np.linalg.norm(d, axis=1); m = armt(Q) > .1; nr = np.maximum(r, rmin * (1.04 - .2 * t) * (1 + .06 * noise(Q * [3, 1, 1], 0, 4))); return np.where(m[:, None], Q + d * (nr / np.maximum(r, 1e-4) - 1)[:, None], Q)
        return f
    denim = lambda Q, N: pants * (1 + .16 * noise(Q * [1, 1.4, 1], 0, 6) + .5 * np.exp(-((Q[:, 1] - J['calf_l'][0][1] - .1) / .13) ** 2) * (Q[:, 2] > J['calf_l'][0][2]) * kw_fade)[:, None]
    Pp = b.part(T, lambda Q: (Q[:, 1] < waist + .02) & (Q[:, 1] > ankle - .022) & (AW < .5), denim, PANTS, inflate=wr((.011, .0035)), it=5, shape=legs(.08 if kw_boot else .068), thick=.012)
    Ps = b.part(T, lambda Q: (Q[:, 1] > waist - .03) & (Q[:, 1] < col_y - .01) & (armt(Q) < al - .015) & ((AW < .5) | (armt(Q) > al - .07) if coat else True), lambda Q, N: shirt * (1 + .07 * noise(Q * [1, 1.5, 1], 0, 6))[:, None], SHIRT, inflate=wr((.012, .003)), it=5, shape=sleeve(.044), thick=.01)
    fz = lambda y, Q, x=0: Q[(np.abs(Q[:, 0] - x) < .025) & (np.abs(Q[:, 1] - y) < .025)][:, 2].max()
    if coat or vest:
        cc = H(coat or vest); hem = waist - (.1 if coat else .0); gap = lambda Q: (.012 + np.clip((Q[:, 1] - waist) / (sh[1] - waist), 0, 1) ** 1.3 * (.085 if vest else .065)) + np.clip((waist - Q[:, 1]) / .1, 0, 1) * .03
        pr = lambda Q: (Q[:, 1] > hem) & (Q[:, 1] < col_y - .012) & (True if coat else AW < .42) & (((Q[:, 2] < J['spine_03'][0][2] + .02) | (np.abs(Q[:, 0]) > gap(Q))) if opencoat else (Q[:, 1] > 0)) & ((np.abs(Q[:, 0]) > .06) | (Q[:, 1] < col_y - .04))
        Pc = b.part(T, pr, lambda Q, N: cc * (1 + .1 * noise(Q * [1, 1.5, 1], 0, 6))[:, None], COAT, inflate=wr((.024 if coat else .021, .003)), it=6, shape=sleeve(.052) if coat else None, thick=.012)
    else: Pc = Ps
    # collar, buttons, belt
    b.ring(neck[1] + .004, .034, .006, shirt * 1.05, SHIRT, 'neck_01', NP, drop=.022)
    if not tie and opencoat:
        for i in range(6): y = waist + .05 + i * .062; b.disc((0, y, fz(y, Ps) + .001), .0065, .003, np.array([.35, .28, .2]), LEATHER, 'spine_02' if i < 3 else 'spine_03')
    if tie:
        tc = H(tie); ys = np.linspace(neck[1] - .012, waist + .03, 9); V, fs = [], []
        for i, y in enumerate(ys): w_ = .012 + .03 * (i / 8) ** .8 * (1 if i < 8 else .1); z = (fz(min(y, col_y - .06), Ps) if y < col_y - .05 else fz(col_y - .06, Ps)) + .008; V += [[-w_, y, z - .004], [0, y, z + .003], [w_, y, z - .004]]
        for i in range(8): a = i * 3; fs += [[a, a + 3, a + 4, a + 1], [a + 1, a + 4, a + 5, a + 2]]
        b.add(V, fs, tc, COAT, 'spine_03'); b.blocks((0, neck[1] - .012, V[1][2] + .004), (.03, .03, .02), tc * .9, COAT, 'spine_03')
    if belt:
        lc = shoes * .8; c, _ = b.ring(waist - .035, .042, .008, lc, LEATHER, 'pelvis', Pp); z = fz(waist - .035, Pp) + .012; b.blocks((0, waist - .035, z), (.058, .046, .008), np.array([.55, .45, .28]), METAL, 'pelvis'); b.blocks((0, waist - .035, z + .003), (.036, .026, .008), lc, LEATHER, 'pelvis')
    if scarf: b.ring(neck[1] + .006, .036, .013, H(scarf), COAT, 'neck_01', NP, n=24, drop=.026); b.blocks((.02, neck[1] - .03, fz(col_y - .06, Ps) + .012), (.03, .09, .012), H(scarf), COAT, 'spine_03', .25)
    # shoes: a smoothed foot with a flat sole
    def shoe(Q):
        Q = Q.copy(); az = J['foot_l'][0][2]; Q[:, 2] = az + (Q[:, 2] - az) * np.where(Q[:, 2] > az, 1.12, 1.05); Q[:, 1] = np.where(Q[:, 1] < .022, 0, Q[:, 1]); return Q
    b.part(['body'], lambda Q: Q[:, 1] < ankle + (.1 if kw_boot else .035), lambda Q, N: shoes * np.where(Q[:, 1] < .02, .35, 1 + .08 * noise(Q * 2))[:, None], LEATHER, inflate=.012, it=14, shape=shoe)
    # head gear
    hc = np.array([0, ey + .058, head[2] + .012]); hw = np.ptp(P[(P[:, 1] > ey + .04)][:, 0]) / 2 if False else .083
    if hat and hat[0] == 'cowboy':
        c = H(hat[1]); curl = lambda p, r, a: [p[0], p[1] + (.055 * abs(math.cos(a)) ** 2.2 * max(0, (r - .1) / .08) ** 1.4 - .018 * abs(math.sin(a)) * max(0, (r - .1) / .08)) if r > .1 else p[1] - (.03 * math.exp(-(p[0] / .022) ** 2) if p[1] > .1 else 0) - (.012 if p[2] < 0 and p[1] > .08 else 0), p[2]]
        b.lathe(hc, [(.148, -.006), (.163, 0), (.148, .003), (.12, .003), (.094, .006), (.092, .02), (.09, .05), (.085, .09), (.074, .112), (.05, .118), (.001, .116)], c, LEATHER, 'head', 48, curl); b.lathe(hc, [(.095, .008), (.096, .028), (.09, .029)], c * .45, LEATHER, 'head', 40)
    if hat and hat[0] == 'hard': c = H(hat[1]); b.lathe(hc, [(.10, -.004), (.122, 0), (.105, .006), (.1, .04), (.085, .085), (.055, .112), (.001, .122)], c, METAL, 'head', 36, lambda p, r, a: [p[0], p[1], p[2] + (.03 if r > .11 and math.sin(a) > .3 else 0)]); b.blocks((0, hc[1] + .1, hc[2]), (.02, .035, .16), c, METAL, 'head')
    if hat and hat[0] == 'cap': c = H(hat[1]); b.lathe(hc, [(.094, 0), (.096, .03), (.09, .065), (.06, .092), (.001, .1)], c, COAT, 'head', 32); b.lathe(hc, [(.09, .004), (.15, -.006), (.15, -.002), (.09, .01)], c * .7, COAT, 'head', 32, lambda p, r, a: [p[0] * (.78 if r > .1 else 1), p[1], p[2] + (.0 if math.sin(a) > .2 else (.07 if r > .1 else 0))])
    if glasses:
        for e in (eyeL, eyeR):
            n = 16; V = [[e[0] + math.cos(i / n * math.tau) * r_ * 1.2, e[1] - .002 + math.sin(i / n * math.tau) * r_, e[2] + er + .008 + dz] for i in range(n) for r_, dz in ((.0165, 0), (.019, .002))]; b.add(V, [q for i in range(n) for q in ([i * 2, i * 2 + 1, (i + 1) % n * 2 + 1, (i + 1) % n * 2],)], (.02, .02, .02), METAL, 'head'); s_ = np.sign(e[0]); b.blocks((e[0] + s_ * .03, e[1] + .003, e[2] - .025), (.003, .004, .1), (.02, .02, .02), METAL, 'head')
        b.blocks((0, ey + .003, eyeL[2] + er + .008), (.02, .003, .003), (.02, .02, .02), METAL, 'head')
    return b
kw_iris = np.array([.12, .16, .2]); kw_fade = 1; kw_boot = False
CAST = {
 'mayor': dict(sex='male', race='caucasian', age='young', mix=('old', .32), muscle='averagemuscle', skin='#c08a68', hair='#4a3222', shirt='#c9c4a8', pants='#8496aa', shoes='#6b3d26', vest='#5f7f9c', hat=('cowboy', '#6b3a22'), beard=.8, scarf='#1f1c1c', boot=True),
 'planner': dict(sex='female', race='asian', skin='#d3a27e', hair='#17120f', shirt='#e9e4da', pants='#2c2f3a', shoes='#1d1a1a', coat='#3a4a5c', hairdo='long', belt=False),
 'banker': dict(sex='male', race='caucasian', mix=('old', .6), weight='maxweight', skin='#cf9c80', hair='#8b8680', shirt='#dfe3e8', pants='#23252c', shoes='#1a1412', coat='#2a2d36', tie='#7c1f27', hairdo='short'),
 'builder': dict(sex='male', race='caucasian', muscle='maxmuscle', skin='#b87a58', hair='#6a3b1c', shirt='#44506a', pants='#6f5a40', shoes='#7a5232', vest='#d96a1c', hat=('hard', '#e0b020'), beard=1, boot=True),
 'driver': dict(sex='male', race='african', mix=('old', .35), skin='#6b4430', hair='#14100e', shirt='#8fa6b8', pants='#232a38', shoes='#17130f', vest='#26364e', hat=('cap', '#1f2c42'), beard=.35),
 'parent': dict(sex='female', race='african', skin='#7d5038', hair='#1a1210', shirt='#c9a23c', pants='#60759a', shoes='#8a7a68', coat='#7a4a3c', hairdo='bun', belt=False),
 'retiree': dict(sex='female', race='caucasian', age='old', skin='#d6a88e', hair='#c9c5bd', shirt='#8a9c8c', pants='#5c5148', shoes='#4a3428', coat='#6d5a78', hairdo='mid', glasses=True, belt=False),
 'economist': dict(sex='male', race='asian', mix=('old', .5), weight='averageweight', skin='#c99a74', hair='#3b3836', shirt='#e6dcc4', pants='#4a4238', shoes='#4a2c1a', coat='#7a6244', tie='#2d5a4a', hairdo='short', glasses=True),
 'tenant': dict(sex='male', race='african', muscle='minmuscle', skin='#8a5a3e', hair='#120d0b', shirt='#a8382e', pants='#5d7090', shoes='#d8d4cc', hairdo='short', belt=False),
 'activist': dict(sex='female', race='caucasian', skin='#d9a78a', hair='#7a3a1c', shirt='#3f7f74', pants='#5b6a80', shoes='#5a3a28', coat='#5d6b48', hairdo='long', scarf='#b5502f', belt=False) }
if __name__ == '__main__':
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else CAST
    for n in only:
        reset(); k = dict(CAST[n]); kw_boot = k.pop('boot', False); kw_fade = .9 if kw_boot else .25; kw_iris = np.array([.1, .16, .2] if k['race'] == 'caucasian' else [.05, .028, .015]); b = person(n, **k); export(f'{OUT}/{n}.glb', b.finish(n))
        reset(); export(f'{OUT}/{n}_far.glb', b.finish(n + '_far', .4))
