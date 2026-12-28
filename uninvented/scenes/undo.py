"""No. 001 UNDO: on a sunlit kitchen table a broken glass becomes whole again. Then we see how: it falls, a finger presses a button, and the accident runs backwards.
The break is simulated once (glass fragments as rigid bodies, water as particles) and replayed at any speed, in either direction."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import *
from rooms import *
from mathutils.geometry import delaunay_2d_cdt
import liquid

SECONDS = 15.0
# cuts in film time; mirrored in concepts/undo.json
OPEN, CALM, FALL, PRESS, REWIND, END = 0., 2.2, 4.4, 6.8, 8.7, 11.5
CLICK = 7.72
R, TH, HT, BASE = .38, .032, .95, .11           # tumbler: outer radius, wall, height, base thickness
LEVEL = .62                                     # water line
LEAN = math.radians(6)
BX, BY = 1.30, -.95                             # where the button stands
BR, BTOP = .40, .215                            # its radius and the top of its glass
LAST = 1.6                                      # seconds of simulated accident
st = {}


# --- the accident ------------------------------------------------------------------------------------------------------
def lean():
    """The glass lands on the edge of its base."""
    m = np.array(Matrix.Rotation(LEAN, 3, Vector((.3, 1, 0)).normalized()), 'f8')
    c = np.array([[R * math.cos(a), R * math.sin(a), 0] for a in np.linspace(0, 2 * math.pi, 90)]) @ m.T
    return m, np.array([0, 0, -c[:, 2].min()])


def cells(seeds, clip, copies=((0, 0),)):
    """Voronoi cells of 2-D seeds as polygons, clipped to a convex outline."""
    every = np.concatenate([seeds + c for c in copies])
    out = []
    for s in seeds:
        poly = [np.array(p, 'f8') for p in clip(s)]
        for o in sorted(every, key=lambda q: ((q - s) ** 2).sum())[1:40]:
            d, mid = o - s, (o + s) / 2
            new = []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                fa, fb = (a - mid) @ d, (b - mid) @ d
                if fa <= 0:
                    new.append(a)
                if fa * fb < 0:
                    new.append(a + (b - a) * fa / (fa - fb))
            poly = new
            if len(poly) < 3:
                break
        if len(poly) >= 3:
            out.append(np.array(poly))
    return out


def fragment(poly, outer, inner, warp):
    """A piece of wall or base: the polygon laid on both surfaces and joined by a sharp broken edge."""
    edge = []
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        k = max(1, int(np.linalg.norm(b - a) / .022))
        edge += [a + (b - a) * i / k for i in range(k)]
    edge = np.array(edge)
    lo, hi = edge.min(0), edge.max(0)
    g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], .035), np.arange(lo[1], hi[1], .035)), -1).reshape(-1, 2)
    d = np.roll(poly, -1, 0) - poly
    turn = np.sign(np.cross(np.r_[d[0], 0], np.r_[d[1], 0])[2]) or 1
    inside = np.ones(len(g), bool)
    for p, e in zip(poly, d):
        L = np.linalg.norm(e)
        if L > 1e-6:
            inside &= turn * (e[0] * (g[:, 1] - p[1]) - e[1] * (g[:, 0] - p[0])) / L > .012
    pts = np.concatenate([edge, g[inside]])
    ne = len(edge)
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [list(range(ne))], 1, 1e-7)
    if len(v) != len(pts):
        return None
    q = warp(np.array(v))
    f = [list(t) for t in f]
    n = len(q)
    faces = f + [[i + n for i in t[::-1]] for t in f]
    side = [[i, i + n, (i + 1) % ne + n, (i + 1) % ne] for i in range(ne)]
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in np.concatenate([outer(q), inner(q)])]
    for t in faces:
        bm.faces.new([vs[i] for i in t]).smooth = True
    for t in side:
        bm.faces.new([vs[i] for i in t]).smooth = False
    for i in range(ne):
        for a, b in ((i, (i + 1) % ne), (i + n, (i + 1) % ne + n)):
            e = bm.edges.get((vs[a], vs[b]))
            if e:
                e.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def wobble(q):
    """Same bend for every piece, so neighbours still fit together."""
    x, y = q[:, 0], q[:, 1]
    d = np.stack([np.sin(y * 21 + 1.3) + .6 * np.sin(y * 47), np.sin(x * 19 + .4) + .6 * np.sin(x * 43 + 2)], -1) * .007
    return q + d


def rim(z):
    """Half thickness of the wall, rounding off at the lip."""
    return TH / 2 * np.sqrt(np.clip(1 - np.clip((z - (HT - TH / 2)) / (TH / 2), 0, 1) ** 2, .0004, 1))


def wall(sign):
    def f(q):
        z = q[:, 1]
        r = R - TH / 2 + sign * rim(z)
        a = q[:, 0] / R
        return np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    return f


def shatter():
    """Fragments as Blender objects with their centre as origin."""
    rng = np.random.default_rng(4)
    per = 2 * math.pi * R
    z = BASE + (HT - BASE) * rng.random(84) ** 1.25
    seeds = np.stack([rng.uniform(0, per, 84), z], -1)

    def bend(q):          # periodic across the seam, and flat along the lip and base
        k = np.clip((q[:, 1] - BASE) * 14, 0, 1) * np.clip((HT - q[:, 1]) * 14, 0, 1)
        a = q[:, 0] / R
        return q + np.stack([.007 * np.sin(q[:, 1] * 21 + 1.3) + .004 * np.sin(q[:, 1] * 47), .007 * np.sin(a * 7 + .4) + .004 * np.sin(a * 16)], -1) * k[:, None]
    walls = cells(seeds, lambda s: [(s[0] - .8, BASE), (s[0] + .8, BASE), (s[0] + .8, HT), (s[0] - .8, HT)], ((0, 0), (per, 0), (-per, 0)))
    disc = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 72, endpoint=False)]
    foot = [np.array(disc)]
    # the heavy base survives, with a jagged piece of the wall still on it
    keep = [p for p in walls if (p[:, 1].min() < BASE + .01 and p[:, 1].max() < .42) or (abs((p[:, 0].mean() / R - 1.9 + math.pi) % (2 * math.pi) - math.pi) < .85 and p[:, 1].mean() < .5)]
    walls = [p for p in walls if not any(p is q for q in keep)]
    bms = [fragment(p, wall(1), wall(-1), bend) for p in walls]

    def flat(h):
        return lambda q: np.c_[q, np.full(len(q), h)]

    def inside(q):
        k = np.clip((R - np.hypot(q[:, 0], q[:, 1])) * 12, 0, 1)[:, None]
        return q + (wobble(q) - q) * k
    stump = fragment(foot[0], flat(0.), flat(BASE), inside)
    for p in keep:
        b = fragment(p, wall(1), wall(-1), bend)
        me = bpy.data.meshes.new('part')
        b.to_mesh(me)
        stump.from_mesh(me)
    bms.append(stump)
    g = glass('shards', 1.50, (.985, 1, .995, 1))
    out = []
    for bm in filter(None, bms):
        v = np.array([p.co for p in bm.verts])
        c = v.mean(0)
        for p in bm.verts:
            p.co -= Vector(c)
        me = bpy.data.meshes.new('shard')
        bm.to_mesh(me)
        bm.free()
        o = add('shard', me, g, smooth_faces=False)
        o.rotation_mode = 'QUATERNION'
        out.append((o, c, v - c))
    return out


def tumble(parts):
    """Rigid fragments against the stone. Returns position and rotation matrix of each at every cached moment."""
    rng = np.random.default_rng(8)
    m, up = lean()
    n = len(parts)
    c0 = np.array([p[1] for p in parts])
    K = 24
    pts = np.zeros((n, K, 3))
    for i, p in enumerate(parts):      # the outermost points in many directions stand in for the shape
        dirs = rng.normal(size=(K, 3))
        pts[i] = p[2][np.argmax(p[2] @ dirs.T, 0)]
    x, Q = c0 @ m.T + up, np.repeat(m[None], n, 0)
    r = np.hypot(c0[:, 0], c0[:, 1])
    out = np.c_[c0[:, :2] / np.maximum(r, .05)[:, None], np.zeros(n)]
    h = c0[:, 2] / HT
    foot = np.arange(n) == n - 1
    v = out * (rng.uniform(5, 17, n) * (1.25 - .55 * h) * np.where(foot, .12, 1))[:, None]
    v[:, 2] = np.where(foot, rng.uniform(1, 2, n), rng.uniform(-5, 9, n) + 5 * (1 - h) + 6 * rng.random(n) ** 4)
    v[:, :2] += rng.normal(0, 1.6, (n, 2)) + np.where(foot[:, None], .6, 1) * (2.2, -.6)
    w = rng.normal(0, 1, (n, 3)) * np.where(foot, 2.5, 20)[:, None]
    size = np.array([np.ptp(p[2], 0) for p in parts])
    I = np.maximum((size ** 2).sum(1)[:, None] - size ** 2, .004) / 12
    X, M = [], []
    dt, k = 2.5e-4, 0
    for e in MOMENTS:
        while k * dt < e - 1e-9:
            v[:, 2] -= 98.1 * dt
            for _ in range(2):
                rel = np.einsum('nij,nkj->nki', Q, pts)
                low = np.argmin(rel[:, :, 2], 1)
                a = rel[np.arange(n), low]
                deep = -(x[:, 2] + a[:, 2])
                va = v + np.cross(w, a)
                hit = (deep > 0) & (va[:, 2] < .02)
                Ii = np.einsum('nij,nj,nkj->nik', Q, 1 / I, Q)
                for axis in (2, 0, 1):
                    u = np.eye(3)[axis]
                    va = v + np.cross(w, a)
                    ra = np.cross(a, u)
                    den = 1 + np.einsum('ni,nij,nj->n', ra, Ii, ra)
                    if axis == 2:
                        bounce = np.where(va[:, 2] < -3, .32, 0.)
                        J = jn = np.where(hit, np.maximum(-(1 + bounce) * va[:, 2], 0) / den, 0)
                    else:
                        J = np.where(hit, np.clip(-va[:, axis] / den, -.38 * jn, .38 * jn), 0)
                    v += J[:, None] * u
                    w += np.einsum('nij,nj->ni', Ii, ra) * J[:, None]
            x[:, 2] += np.maximum(deep, 0) * .35
            d = x[:, :2] - (BX, BY)            # the button is in the way
            dist = np.hypot(*d.T)
            near = (dist < BR + .10) & (x[:, 2] < BTOP + .1)
            nn = d / dist[:, None]
            vn = (v[:, :2] * nn).sum(1)
            v[:, :2] -= np.where(near & (vn < 0), 1.3 * vn, 0)[:, None] * nn
            x[:, :2] += np.where(near, (BR + .10 - dist) * .2, 0)[:, None] * nn
            calm = np.where(x[:, 2] < size.max(1) * .6, np.exp(-dt * (1.5 + 14 * smooth(.08, .16, e))), 1)
            v[:, :2] *= 1 - dt * 16 * smooth(.075, .11, e)
            v *= calm[:, None]
            w *= calm[:, None]
            x += v * dt
            L = np.linalg.norm(w, axis=1)
            w *= np.minimum(1, 60 / np.maximum(L, 1e-9))[:, None]
            ax = w * dt
            S = np.zeros((n, 3, 3))
            S[:, 0, 1], S[:, 0, 2], S[:, 1, 2] = -ax[:, 2], ax[:, 1], -ax[:, 0]
            S -= S.transpose(0, 2, 1)
            Q = Q + S @ Q + .5 * S @ S @ Q
            if k % 40 == 0:
                U, _, Vt = np.linalg.svd(Q)
                Q = U @ Vt
            k += 1
        X.append(x.copy())
        M.append(Q.copy())
    return np.array(X), np.array(M)


MOMENTS = np.r_[np.arange(0, .12, .001), np.arange(.12, LAST + .001, .01)]
SPAN = 4.0


def spill():
    s = .0165
    g = np.arange(-R, R, s)
    p = np.stack(np.meshgrid(g, g, np.arange(BASE + s / 2, LEVEL, s), indexing='ij'), -1).reshape(-1, 3)
    p = p[np.hypot(p[:, 0], p[:, 1]) < R - TH - .006] + np.random.default_rng(1).uniform(-.004, .004, (1, 3))
    p = p + np.random.default_rng(2).uniform(-.25, .25, p.shape) * s
    m, up = lean()
    v = np.tile([2.4, -.8, -30.], (len(p), 1))
    tank = liquid.Tank(p @ m.T + up, v, SPAN, 2.6, .04, s)
    out, now = [], 0
    for e in MOMENTS:
        if e > now + 1e-9:
            early = e < .15
            dt = 1e-4 if early else 2e-4
            k = max(0., 1 - now / .022)
            tank.step(dt, round((e - now) / dt), 2e4 if early else 5e3, (BX, BY, BR + .02, .15),
                      (0, 0, R - .07, .05 * k, .85), 16 + 34 * smooth(.02, .20, now))
            now = e
        out.append(np.round((tank.pos() + (SPAN, SPAN, 0)) / 8 * 65535).clip(0, 65535).astype('u2'))
    return np.array(out)


def accident():
    st['shards'] = shatter()
    src = open(__file__).read()
    key = liquid.hashlib.sha1((src[src.index('# --- the accident'):src.index('# --- the set')] + open(os.path.join(liquid.HERE, 'liquid.c')).read() + repr((R, TH, HT, BASE, LEVEL, LEAN, BX, BY, BR, BTOP, LAST))).encode()).hexdigest()[:12]
    p = os.path.join(liquid.DATA, f'undo-{key}.npz')
    if not os.path.exists(p):
        X, M = tumble(st['shards'])
        np.savez(p, X=X, M=M, water=spill())
    d = np.load(p)
    st['X'], st['M'], st['water'] = d['X'], d['M'], d['water']


# --- the set -----------------------------------------------------------------------------------------------------------
def at(e):
    """Cache index and blend for a moment of the accident."""
    e = min(max(e, 0.), LAST)
    i = min(int(np.searchsorted(MOMENTS, e, 'right')) - 1, len(MOMENTS) - 2)
    return i, float((e - MOMENTS[i]) / (MOMENTS[i + 1] - MOMENTS[i]))


def show_accident(e):
    """e: seconds since impact. Below zero the glass is whole and still falling."""
    whole = e <= 0
    for o in (st['tumbler'], st['still']):
        o.hide_render = not whole
    for o, _, _ in st['shards']:
        o.hide_render = whole
    st['spill'].hide_render = whole
    st['chips'].o.hide_render = whole
    if whole:
        m, up = lean()
        M = Matrix.Translation(Vector(up) + Vector((2.4, -.8, -30)) * e) @ Matrix(m).to_4x4()
        st['tumbler'].matrix_world = st['still'].matrix_world = M
        return
    i, f = at(e)
    X = st['X'][i] * (1 - f) + st['X'][i + 1] * f
    for k, (o, _, _) in enumerate(st['shards']):
        a, b = Matrix(st['M'][i][k]).to_quaternion(), Matrix(st['M'][i + 1][k]).to_quaternion()
        o.location, o.rotation_quaternion = X[k], a.slerp(b, f)
    w = (st['water'][i].astype('f4') * (1 - f) + st['water'][i + 1].astype('f4') * f) / 65535 * 8 - (SPAN, SPAN, 0)
    if len(st.get('stray', ())) != len(w):          # drops in the air drift off the solver's even spacing
        st['stray'] = np.random.default_rng(9).normal(0, 1, w.shape).clip(-2, 2)
    w = w + st['stray'] * (.075 * np.clip((w[:, 2:] - .10) / .5, 0, 1) * smooth(.02, .10, e))
    fine = e < .16
    calm = smooth(.12, .5, e)            # drops pull together into a sheet as the water comes to rest
    v, t = liquid.surface(w, .017 if fine else .022, .050 + .040 * calm, .42 + 1.5 * calm)
    me = st['spill'].data
    me.clear_geometry()
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.astype('f4').ravel())
    me.loops.add(len(t) * 3)
    me.loops.foreach_set('vertex_index', t.astype('i4').ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set('loop_start', np.arange(0, len(t) * 3, 3, dtype='i4'))
    me.polygons.foreach_set('use_smooth', np.ones(len(t), bool))
    me.update(calc_edges=True)
    st['spill'].data.materials.clear()
    st['spill'].data.materials.append(st['aqua'])
    # splinters: ballistic arcs, one small bounce, then rest
    p, u, s, spin = st['splinters']
    g = 98.1
    t1 = (u[:, 2] + np.sqrt(u[:, 2] ** 2 + 2 * g * p[:, 2])) / g
    t2 = t1 + 2 * .3 * (g * t1 - u[:, 2]) / g
    a, b = np.minimum(e, t1), np.clip(e - t1, 0, t2 - t1)
    z = np.where(e < t1, p[:, 2] + u[:, 2] * a - g / 2 * a * a, .3 * (g * t1 - u[:, 2]) * b - g / 2 * b * b)
    run = (a + .45 * b)
    run = np.minimum(run, .07 + .25 * np.maximum(run - .07, 0))
    q = np.c_[p[:, :2] + u[:, :2] * run[:, None], np.maximum(z, 0) + s * .3]
    th = spin[:, 0] + spin[:, 1] * np.minimum(e, t2)
    c, d, o, n = np.cos(th), np.sin(th), np.zeros(len(th)), np.ones(len(th))
    rot = np.stack([np.stack([c, -d, o], -1), np.stack([d * .7, c * .7, -n * .714], -1), np.stack([d * .714, c * .714, n * .7], -1)], 1)
    ok = np.hypot(q[:, 0] - BX, q[:, 1] - BY) > BR + .03
    st['chips'].set(q[ok], np.c_[s, s * .55, s * .16][ok], rot[ok])


def stand(t, since):
    """The mended glass rocks once and comes to rest; its water settles with it."""
    for o in (st['tumbler'], st['still']):
        o.hide_render = False
    for o, _, _ in st['shards']:
        o.hide_render = True
    st['spill'].hide_render = st['chips'].o.hide_render = True
    k = math.exp(-since * 5.5) * math.cos(since * 13)
    ax = Vector((.3, 1, 0)).normalized()
    m = Matrix.Rotation(LEAN * k, 3, ax)
    low = min((m @ Vector((R * math.cos(a), R * math.sin(a), 0))).z for a in np.linspace(0, 6.283, 60))
    st['tumbler'].matrix_world = Matrix.Translation((0, 0, -low)) @ m.to_4x4()
    st['still'].matrix_world = st['tumbler'].matrix_world
    sway = .10 * math.exp(-since * 1.5) * math.sin(since * 11)
    v = st['stillco'].copy()
    top = st['stilltop']
    r = np.hypot(v[top, 0], v[top, 1])
    v[top, 2] += v[top, 0] * sway + .013 * math.exp(-since * .8) * np.cos(r * 26 - since * 15)
    st['still'].data.vertices.foreach_set('co', v.astype('f4').ravel())
    st['still'].data.update()


def tumbler():
    ro = round_profile([(0, 0), (R, 0), (R, HT), (R - TH, HT), (R - TH, BASE), (0, BASE)], [0, .012, .0155, .0155, .03, 0], 8)
    st['tumbler'] = add('tumbler', lathe(ro, 160), glass('crystal', 1.50, (.985, 1, .995, 1)))
    st['aqua'] = glass('aqua', 1.333, (.985, .995, 1, 1))
    ri = R - TH + .003
    rr = np.linspace(0, ri, 34)
    prof = [(0, BASE - .003), (ri - .02, BASE - .003), (ri, BASE + .02), (ri, LEVEL - .03)] + [(float(r), LEVEL + .010 * float(np.exp((r - ri) / .03))) for r in rr[::-1]]
    prof[-1] = (0, LEVEL)
    o = st['still'] = add('still', lathe(prof, 128), st['aqua'])
    v = np.zeros(len(o.data.vertices) * 3, 'f4')
    o.data.vertices.foreach_get('co', v)
    st['stillco'] = v.reshape(-1, 3)
    st['stilltop'] = st['stillco'][:, 2] > LEVEL - .001
    st['spill'] = add('spill', bpy.data.meshes.new('spill'), st['aqua'])
    rng = np.random.default_rng(3)
    n = 420
    a = rng.uniform(0, 2 * math.pi, n)
    z = rng.uniform(.02, .9, n) ** 1.5
    p = np.c_[R * np.cos(a), R * np.sin(a), z]
    sp = rng.uniform(4, 26, n)
    u = np.c_[np.cos(a) * sp + 2.2, np.sin(a) * sp - .6, rng.uniform(-2, 24, n) * (1 - .4 * z)]
    st['splinters'] = p, u, rng.lognormal(math.log(.012), .5, n).clip(.004, .035), np.c_[rng.uniform(0, 6, n), rng.uniform(-60, 60, n)]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=1, radius2=.55, depth=1.4)
    me = bpy.data.meshes.new('chip')
    bm.to_mesh(me)
    bm.free()
    st['chips'] = Cloudlet('chips', me, n, st['shards'][0][0].data.materials[0])
    st['chips'].o.data.polygons.foreach_set('use_smooth', [False] * len(st['chips'].o.data.polygons))


def button():
    """A knurled metal puck with a solid glass dome; the arrow glows underneath the glass."""
    root = bpy.data.objects.new('button', None)
    bpy.context.collection.objects.link(root)
    root.location = (BX, BY, 0)
    root.rotation_euler[2] = math.radians(8)
    dark, face = brushed('gunmetal', '#4a4d53', .30), brushed('turned', '#b9bdc3', .22, 'face')
    kn = 120
    bm = bmesh.new()
    rows = [[bm.verts.new(((r - (.007 * d if k % 2 else 0)) * math.cos(math.pi * k / kn), (r - (.007 * d if k % 2 else 0)) * math.sin(math.pi * k / kn), z)) for k in range(kn * 2)]
            for z, r, d in ((.006, BR - .012, 0), (.014, BR, 0), (.028, BR, 1), (.098, BR, 1), (.110, BR, 0), (.116, BR - .006, 0))]
    for a, b in zip(rows, rows[1:]):
        for k in range(kn * 2):
            j = (k + 1) % (kn * 2)
            bm.faces.new([a[k], a[j], b[j], b[k]])
    me = bpy.data.meshes.new('knurl')
    bm.to_mesh(me)
    parts = [add('knurl', me, dark, smooth_faces=False)]
    RI = .255
    parts.append(add('plate', lathe(round_profile([(0, .03), (BR - .007, .03), (BR - .007, .117), (BR - .02, .128), (RI, .124), (RI, .05), (0, .05)], [0, 0, .003, .012, .006, .002, 0], 6), 224), face))
    m, n = material('halo')
    n.out(n('ShaderNodeEmission', Color=(1., .80, .58, 1), Strength=n.value('glow', 1.)))
    st['halo'] = m
    parts.append(add('halo', lathe([(0, .052), (RI - .002, .052), (RI - .002, .060), (0, .060)], 160), m))
    cap = bpy.data.objects.new('cap', None)
    bpy.context.collection.objects.link(cap)
    cap.parent = root
    st['cap'] = cap
    rc = RI - .014
    dome = [(0, .150), (rc, .150), (rc, .176)] + [(rc * math.sin(a), .176 + (BTOP - .176) * math.cos(a)) for a in np.linspace(math.pi / 2, 0, 26)[1:]]
    dome[-1] = (0, BTOP)
    add('dome', lathe(round_profile(dome[:3], [0, .006, 0], 5) + dome[3:], 192), glass('lens', 1.46)).parent = cap
    add('plate2', lathe([(0, .066), (rc, .066), (rc, .1465), (0, .1465)], 160), mat('under', '#0a0b0d', .35)).parent = cap
    # arrow: three quarters of a ring with a head, pointing back
    a0, a1, r, w = math.radians(-40), math.radians(215), .105, .013
    bm = bmesh.new()
    arc = [(bm.verts.new(((r - w) * math.cos(a), (r - w) * math.sin(a), .1475)), bm.verts.new(((r + w) * math.cos(a), (r + w) * math.sin(a), .1475))) for a in np.linspace(a0, a1, 60)]
    for p, q in zip(arc, arc[1:]):
        bm.faces.new([p[0], p[1], q[1], q[0]])
    c, s = math.cos(a1), math.sin(a1)
    tx, ty = -s, c
    bm.faces.new([bm.verts.new((x, y, .1475)) for x, y in (((r - .042) * c, (r - .042) * s), ((r + .042) * c, (r + .042) * s), (r * c + .072 * tx, r * s + .072 * ty))])
    me = bpy.data.meshes.new('arrow')
    bm.to_mesh(me)
    m, n = material('arrow')
    n.out(n('ShaderNodeEmission', Color=(1., .93, .84, 1), Strength=n.value('glow', 1.6)))
    st['arrow'] = m
    add('arrow', me, m).parent = cap
    ink = mat('ink', '#0c0d0f', .5)
    font = bpy.data.fonts.load(os.path.join(ASSETS, '..', 'fonts', 'HankenGrotesk-Medium.ttf'))
    word = 'UNDO'
    for i, ch in enumerate(word):
        c = bpy.data.curves.new(ch, 'FONT')
        c.body, c.font, c.size, c.align_x, c.align_y, c.extrude = ch, font, .070, 'CENTER', 'CENTER', .0006
        o = bpy.data.objects.new(ch, c)
        bpy.context.collection.objects.link(o)
        c.materials.append(ink)
        a = math.radians(-90 + (i - 1.5) * 10.5)
        o.location, o.rotation_euler = (.322 * math.cos(a), .322 * math.sin(a), .1272), (0, 0, a + math.pi / 2)
        parts.append(o)
    for o in parts:
        o.parent = root


def kitchen():
    """Somebody's breakfast table."""
    tabletop(wood('oak', *OAK), -8, 8, -4.7, 4.3)
    st['sun'] = sunlight((.75, -.80, -.62), 11, (1, .84, .64), at=(.35, .1, 0), leaves=60)
    stone = ceramic('stone', (.62, .57, .49, 1), .7)
    bowl(stone, 1.05, .62, (-2.7, 2.9, 0))
    p = peel()
    for at_, s, turn in (((-2.95, 2.85, .52), .40, (1.4, .3, 0)), ((-2.25, 3.05, .50), .38, (1.5, .2, 1.2)), ((-2.6, 2.5, .55), .37, (1.3, 0, 2.4)), ((-2.65, 3.0, .92), .39, (1.5, .4, .6))):
        lemon(p, at_, s, turn)
    herb((3.1, 3.1, 0), 1.15)
    mug(ceramic('blue', (.10, .17, .22, 1), .3), (1.05, 3.6, 0), turn=200)
    cloth(linen('napkin', (.60, .56, .48, 1)), 3.0, 2.2, (-4.6, .8, 0), 24)


def hand():
    a = st['arm'] = Arm('light', {'knit': True, 'color': (.62, .55, .44, 1)})
    a.pose(POINTING)
    st['fill'] = softbox('fill', (-1.9, -3.4, 2.7), (BX, BY, .7), 1.1, 1.1, 0, (1, .92, .82))


def reach(off):
    st['arm'].place((-.86, .16, -.36), (.45, .22, -.85), 'index', Vector((BX + .03, BY + .07, BTOP - .012)) + Vector(off), .055)


def build(spp, scale):
    photo_studio(spp, scale, 'kitchen_6e97c99a.exr', .62, 270, 0, 0)
    accident()
    tumbler()
    button()
    kitchen()
    hand()


def lerp(x, y, p, q, t):
    return mix(x, y, (t - p) / (q - p))


def moment(t):
    """Film time to accident time; None once the glass is whole and standing."""
    if t < CALM:          # hangs in the air, then closes
        return None if t >= 1.55 else float(np.interp(t, [0, .35, .70, 1.0, 1.25, 1.42, 1.55], [.078, .070, .055, .038, .022, .010, 0.]))
    if t < FALL:
        return None
    if t < PRESS:
        return float(np.interp(t - FALL, [0, .42, 1.55, 2.0, 2.4], [-.030, 0., .062, .16, .42]))
    if t < REWIND:
        return LAST
    if t >= REWIND + 1.95:
        return None
    return float(np.interp(t - REWIND, [0, .2, .45, .75, 1.1, 1.45, 1.75, 1.95], [1.25, .70, .22, .095, .062, .036, .012, 0.]))


def frame(t):
    e = moment(t)
    if e is None:
        stand(t, t - 1.55 if t < FALL else t - REWIND - 1.95)
    else:
        show_accident(e)
    push = smooth(CLICK - .10, CLICK, t) * (1 - smooth(CLICK + .30, CLICK + .5, t))
    st['cap'].location[2] = -.030 * push
    after = REWIND + 1.95
    if t < CALM:
        pulse = 1 - .7 * smooth(1.5, 2.1, t)
    elif t < CLICK - .02:
        pulse = .25
    elif t < after:
        pulse = smooth(CLICK - .02, CLICK + .06, t) * (.75 + .25 * math.cos((t - CLICK) * 9))
    else:
        pulse = .3 + .7 * (1 - smooth(after, after + 1.2, t))
    st['halo'].node_tree.nodes['glow'].outputs[0].default_value = 1.5 + 14 * pulse
    st['arrow'].node_tree.nodes['glow'].outputs[0].default_value = 2.5 + 8 * pulse
    hands = PRESS <= t < REWIND
    st['arm'].show(hands)
    st['fill'].data.energy = 46 if hands else 0
    if hands:
        come = 1 - smooth(PRESS - .3, CLICK - .25, t)
        z = .13 * (1 - smooth(CLICK - .34, CLICK - .09, t))
        go = smooth(CLICK + .34, REWIND + .4, t)
        reach((.40 * come + .30 * go, .45 * come + .35 * go, .50 * come + z + .42 * go - .030 * push))
    if t < CALM:            # the impossible, first
        shoot(lerp((-.95, -4.9, .95), (-.55, -4.3, .92), OPEN, CALM, t), lerp((.12, 0, .74), (.08, 0, .72), OPEN, CALM, t), 58, 8, (0, -.25, .4))
    elif t < FALL:          # calm water, whole glass
        shoot(lerp((-1.30, -2.35, 1.72), (-.85, -2.30, 1.52), CALM, FALL, t), lerp((.02, 0, .60), (.02, 0, .58), CALM, FALL, t), 66, 5.6, (0, -.30, .64))
    elif t < PRESS:         # how it broke: the whole kitchen looks on
        shoot(lerp((1.75, -7.0, 1.95), (1.45, -6.2, 1.70), FALL, PRESS, t), lerp((.62, 0, .86), (.62, 0, .74), FALL, PRESS, t), 56, 5.6, (.1, -.3, .4))
    elif t < REWIND:        # the press
        shoot(lerp((.10, -2.95, 1.55), (.35, -2.80, 1.38), PRESS, REWIND, t), (BX + .06, BY + .04, .30), 66, 4.5, (BX - .02, BY - .1, BTOP))
    elif t < END:           # it all comes back while the camera walks round
        a = math.radians(-122 + 52 * smooth(REWIND, END, t))
        d = 5.0 - .6 * smooth(REWIND, END, t)
        shoot((d * math.cos(a), d * math.sin(a), 1.30 - .35 * smooth(REWIND, END, t)), (.10, 0, .60), 56, 8, (0, 0, .4))
    else:                   # breakfast goes on
        shoot(lerp((2.9, -6.4, 2.3), (2.5, -5.9, 2.05), END, SECONDS, t), lerp((.52, -.2, 1.02), (.55, -.2, .98), END, SECONDS, t), 54, 4.5, (.7, -.65, .3))


if __name__ == '__main__':
    run(build, frame, SECONDS, 16)
