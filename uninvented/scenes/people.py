"""A bare hand and forearm: modelled nails, procedural skin, fingers posed joint by joint. Scene scale: 1 unit = 10 cm."""
from film import *

FINGER = {'thumb': 1, 'index': 2, 'middle': 3, 'ring': 4, 'little': 5}


def rot(axis, deg):
    x, y, z = unit(axis)                 # in full precision: grasp() differentiates through this
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def unit(v):
    return np.asarray(v, 'f8') / np.linalg.norm(v)


class Arm:
    """pose({'index': (a, b, c, spread), ...}) curls each joint in degrees; place() puts a fingertip on a point."""

    def __init__(self, tone='light', sleeve=None):
        d = np.load(os.path.join(ASSETS, 'arm.npz'))
        self.names = [str(n) for n in d['names']]
        self.at = {n: i for i, n in enumerate(self.names)}
        self.parent = [self.at.get(str(p), -1) for p in d['parent']]
        o = d['head'][self.at['wrist.R']].astype('f8')
        self.rest, self.h, self.t, self.w = d['v'] - o, d['head'] - o, d['tail'] - o, d['w'] / np.maximum(d['w'].sum(1), 1e-6)[:, None]
        k = lambda f, j: self.h[self.at[f'finger{FINGER[f]}-{j}.R']]
        self.down = unit(k('middle', 1))                                        # wrist to knuckles
        across = k('index', 1) - k('little', 1)
        self.palm = unit(np.cross(self.down, across))                           # out of the palm
        if (k('thumb', 3) - k('thumb', 1)) @ self.palm < 0:
            self.palm = -self.palm
        self.side = np.cross(self.palm, self.down)
        self.tips = {f: self.t[self.at[f'finger{n}-3.R']] for f, n in FINGER.items()}
        me = bpy.data.meshes.new('arm')
        me.from_pydata(self.rest.tolist(), [], [tuple(int(i) for i in q if i >= 0) for q in d['q']])
        self.o = add('arm', me, skin(tone))
        self.marks(me)
        s = self.o.modifiers.new('s', 'SUBSURF')
        s.levels = s.render_levels = 3
        self.parts = [self.o]
        self.M = np.repeat(np.eye(4)[None], len(self.names), 0)
        self.sleeve = None
        if sleeve:
            self.sleeve = sleeve_mesh(self, sleeve)
            self.parts.append(self.sleeve)

    def marks(self, me):
        """Where the skin is red, creased or nail; kept on the mesh so it follows the pose."""
        n = np.zeros(len(self.rest) * 3, 'f4')
        me.vertices.foreach_get('normal', n)
        n = n.reshape(-1, 3)
        nail, red, crease = (np.zeros(len(self.rest)) for _ in range(3))
        for f, i in FINGER.items():
            J = [self.h[self.at[f'finger{i}-{j}.R']] for j in (1, 2, 3)] + [self.tips[f]]
            own = self.w[:, [self.at[f'finger{i}-{j}.R'] for j in (1, 2, 3)]].sum(1)
            ax = unit(J[3] - J[2])
            back = self.back(f)
            s = (self.rest - J[2]) @ ax / np.linalg.norm(J[3] - J[2])
            up = n @ back
            nail = np.maximum(nail, own * (s > .50) * (up > .80))
            red = np.maximum(red, own * np.clip((s - .3) / .5, 0, 1) * .8)
            for j, amp in ((0, .55), (1, 1.), (2, .8)):
                r = np.linalg.norm(self.rest - J[j], axis=1)
                g = np.exp(-(r / (.16 if j else .22)) ** 2)
                red = np.maximum(red, g * amp * np.clip(up + .3, 0, 1))
                if j:
                    crease = np.maximum(crease, own * np.exp(-(((self.rest - J[j]) @ ax) / .075) ** 2) * amp)
        for name, v in (('nail', nail), ('red', red), ('crease', crease)):
            me.attributes.new(name, 'FLOAT', 'POINT').data.foreach_set('value', v.astype('f4'))
        me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', self.rest.astype('f4').ravel())
        along = np.zeros(len(self.rest))
        for f, i in FINGER.items():
            ids = [self.at[f'finger{i}-{j}.R'] for j in (1, 2, 3)]
            ax = unit(self.tips[f] - self.h[ids[1]])
            own = self.w[:, ids].sum(1) > .5
            along[own] = (self.rest[own] - self.h[ids[1]]) @ ax
        me.attributes.new('along', 'FLOAT', 'POINT').data.foreach_set('value', along.astype('f4'))

    def back(self, f):
        """Direction the nail faces."""
        i = FINGER[f]
        a, b, c = (self.h[self.at[f'finger{i}-{j}.R']] for j in (1, 2, 3))
        ax = unit(self.tips[f] - a)
        v = -self.palm if f != 'thumb' else unit(-self.palm * .75 + self.side * np.sign((a - self.h[self.at['finger3-1.R']]) @ self.side) * .65)
        return unit(v - (v @ ax) * ax)

    def solve(self, curls, wrist=(0, 0)):
        """Forward kinematics on the original joints. wrist = (bend towards the palm, tilt sideways)."""
        G = [None] * len(self.names)
        local = {}
        for f, c in curls.items():
            i = FINGER[f]
            a = unit(self.tips[f] - self.h[self.at[f'finger{i}-1.R']])
            flex = np.cross(-self.back(f), a) * -1
            for j in (1, 2, 3):
                R = rot(flex, c[j - 1])
                if j == 1 and len(c) > 3:
                    R = R @ rot(self.back(f), c[3])
                local[self.at[f'finger{i}-{j}.R']] = R
        local[self.at['wrist.R']] = rot(np.cross(self.down, self.palm), wrist[0]) @ rot(self.palm, wrist[1])

        def world(i):
            if G[i] is None:
                M = np.eye(4)
                if i in local:
                    M[:3, :3] = local[i]
                    M[:3, 3] = self.h[i] - local[i] @ self.h[i]
                G[i] = world(self.parent[i]) @ M if self.parent[i] >= 0 else M
            return G[i]
        return np.array([world(i) for i in range(len(self.names))])

    def pose(self, curls, wrist=(0, 0)):
        self.M = self.solve(curls, wrist)
        # lengths are kept by blending rotations about the joints; the subdivision hides the rest
        v = np.einsum('nk,kij,nj->ni', self.w, self.M[:, :3], np.c_[self.rest, np.ones(len(self.rest))])
        self.o.data.vertices.foreach_set('co', v.astype('f4').ravel())
        self.o.data.update()

    def tip(self, f, pad=.0, M=None):
        """The fingertip after posing; pad moves it from the bone end towards the soft side."""
        m = (self.M if M is None else M)[self.at[f'finger{FINGER[f]}-3.R']]
        return m[:3, :3] @ (self.tips[f] - self.back(f) * pad) + m[:3, 3]

    def place(self, down, palm, tip=None, to=(0, 0, 0), pad=.05):
        """Turn the hand so the fingers run along `down` and the palm faces `palm`; put fingertip `tip` (or the wrist) on `to`."""
        d = unit(down)
        p = unit(np.asarray(palm) - (np.asarray(palm) @ d) * d)
        R = np.stack([d, p, np.cross(p, d)], 1) @ np.stack([self.down, self.palm, self.side], 1).T
        a = self.tip(tip, pad) if tip else np.zeros(3)
        m = Matrix(R.tolist()).to_4x4()
        m.translation = Vector(np.asarray(to) - R @ a)
        for o in self.parts:
            o.matrix_world = m

    def grasp(self, down, palm, touch, start, pad=.075):
        """Close the hand on something: find finger curls and a position that bring each fingertip pad to its point.
        touch = {finger: (x, y, z)}; the other fingers keep the curls in `start`. Returns the curls and the wrist position."""
        from scipy.optimize import least_squares
        d = unit(down)
        p = unit(np.asarray(palm) - (np.asarray(palm) @ d) * d)
        R = np.stack([d, p, np.cross(p, d)], 1) @ np.stack([self.down, self.palm, self.side], 1).T
        fs = list(touch)
        x0 = np.concatenate([[start[f][0], start[f][1], 0.] for f in fs] + [np.zeros(3)])
        rest = x0.copy()

        def curls(x):
            return {**start, **{f: (x[3 * i], x[3 * i + 1], x[3 * i + 1] * .62, x[3 * i + 2]) for i, f in enumerate(fs)}}

        def err(x):
            M = self.solve(curls(x))
            e = [np.asarray(touch[f]) - (R @ self.tip(f, pad, M) + x[-3:]) for f in fs]
            return np.concatenate([np.concatenate(e) * 40, (x[:-3] - rest[:-3]) * np.tile([.03, .03, .10], len(fs))])
        a = np.mean([np.asarray(touch[f]) - R @ self.tip(f, pad, self.solve(curls(x0))) for f in fs], 0)
        x0[-3:] = a
        lo = np.concatenate([[-45., -5., -50.] if f == 'thumb' else [-25., 0., -20.] for f in fs] + [[-50] * 3])       # a thumb swings much wider than a finger
        hi = np.concatenate([[60., 75., 50.] if f == 'thumb' else [85., 95., 20.] for f in fs] + [[50] * 3])
        s = least_squares(err, np.clip(x0, lo + .01, hi - .01), bounds=(lo, hi), max_nfev=60)
        self.pose(curls(s.x))
        m = Matrix(R.tolist()).to_4x4()
        m.translation = Vector(s.x[-3:])
        self.miss = float(np.abs(err(s.x)[:3 * len(fs)]).max() / 40)
        return m

    def show(self, on):
        for o in self.parts:
            o.hide_render = not on


def skin(tone):
    base, flush = {'light': ((.575, .375, .285, 1), (.60, .255, .195, 1)), 'warm': ((.42, .215, .125, 1), (.40, .13, .075, 1)), 'deep': ((.13, .058, .032, 1), (.17, .055, .035, 1))}[tone]
    life, polish = {'light': (.22, (1.12, .98, 1.08)), 'warm': (.36, (1.34, 1.22, 1.36)), 'deep': (.30, (1.7, 1.5, 1.6))}[tone]
    m, n = material('skin')
    a = lambda k, out=2: n('ShaderNodeAttribute', out, _set={'attribute_name': k})
    p = a('rest', 1)
    nail = n.ramp(a('nail'), .35, .65)
    blotch = n('ShaderNodeTexNoise', Vector=p, Scale=5., Detail=5., Roughness=.6)
    fine = n('ShaderNodeTexNoise', Vector=p, Scale=60., Detail=4., Roughness=.6)
    red = n.math('ADD', n.math('MULTIPLY', a('red'), .62), n.ramp(blotch, .42, .72, 0., .30), True)
    col = n.mix(red, base, flush)
    col = n.mix(n.ramp(fine, .35, .7, 0., life), col, tuple(x * .78 for x in base[:3]) + (1,))
    veins = n.math('ABSOLUTE', n.math('SUBTRACT', n('ShaderNodeTexNoise', Vector=p, Scale=2.1, Detail=1., Distortion=.8), .5))
    col = n.mix(n.ramp(veins, .03, .0, 0., .16), col, (base[0] * .62, base[1] * .95, base[2] * 1.15, 1))
    col = n.mix(nail, col, tuple(min(1, x * k) for x, k in zip(base, polish)) + (1,))
    # crossed skin lines, pores, and the folds over each joint
    warp = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=p, i1=n('ShaderNodeVectorMath', _set={'operation': 'SCALE'}, i0=n('ShaderNodeTexNoise', 1, Vector=p, Scale=38.), Scale=.016))
    lines = n('ShaderNodeTexVoronoi', _set={'feature': 'DISTANCE_TO_EDGE'}, Vector=warp, Scale=95.)
    pores = n('ShaderNodeTexVoronoi', _set={'feature': 'F1'}, Vector=p, Scale=150.)
    s = n.math('ADD', a('along'), n.math('MULTIPLY', n('ShaderNodeTexNoise', Vector=p, Scale=14., Detail=3.), .045))
    fold = n.math('POWER', n.math('ABSOLUTE', n.math('SINE', n.math('MULTIPLY', s, 118.))), .5)
    h = n.math('ADD', n.math('MULTIPLY', n.ramp(lines, 0., .22), .11), n.math('MULTIPLY', n.ramp(pores, 0., .5), .14))
    h = n.math('ADD', h, n.math('MULTIPLY', n.math('MULTIPLY', fold, a('crease')), 1.7))
    h = n.math('MULTIPLY', h, n.math('SUBTRACT', 1., nail))
    b = n('ShaderNodeBump', Strength=.42 if tone == 'light' else .75, Distance=.0045, Height=h)
    rough = n.mix(nail, n.ramp(fine, .3, .7, .40, .54), (.24, .24, .24, 1))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=rough, Subsurface_Weight=n.ramp(nail, 0., 1., .32, .15), Subsurface_Radius=(1., .36, .21), Subsurface_Scale=.030,
            Specular_IOR_Level=.42, Coat_Weight=n.math('MULTIPLY', nail, .35), Coat_Roughness=.12, Normal=b))
    return m


def sleeve_mesh(arm, look):
    """A soft cuff around the forearm, pushed into folds."""
    up = unit(arm.h[arm.at['lowerarm01.R']])
    e1 = unit(np.cross(up, arm.palm))
    e2 = np.cross(up, e1)
    fore = arm.rest[(arm.rest @ up) > .25]
    N, L = 96, 90
    rows = []
    rng = np.random.default_rng(5)
    ph = rng.uniform(0, 6.28, 6)
    centre, girth = [], []
    for i in range(L):
        s = .30 + 2.6 * i / (L - 1)
        near = fore[np.abs(fore @ up - min(s, (fore @ up).max() - .05)) < .22]
        centre.append(near.mean(0) - (near.mean(0) @ up) * up)
        girth.append(np.linalg.norm(near - np.outer(near @ up, up) - centre[-1], axis=1).max())
    if 'fold' in look:                    # the arm mesh is coarse; without this its rings show through as pleats
        from scipy.ndimage import gaussian_filter1d
        centre, girth = gaussian_filter1d(np.array(centre), 9, 0), gaussian_filter1d(np.array(girth), 9)
    for i in range(L):
        u = i / (L - 1)
        s = .30 + 2.6 * u
        c, r = centre[i], girth[i] + .055 + .05 * u
        th = np.linspace(0, 2 * math.pi, N, endpoint=False)
        k = min(1, max(0, (s - .55) / .35))
        f = .016 * k * np.sin(s * 7 + 2.6 * np.sin(th + ph[0]) + ph[1]) * (1 + np.sin(th + ph[4])) / 2 + .012 * k * np.sin(s * 13 + 3.2 * np.sin(2 * th + ph[2]) + ph[5]) * (1 + np.sin(2 * th + ph[1])) / 2 + .008 * np.sin(3 * th + ph[3] + s * 3)
        f *= look.get('fold', 1.)
        f += .012 * (s < .56) * (1 - ((s - .43) / .13) ** 2)
        rows.append(c + up * s + (r + f)[:, None] * (np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2 * .86))
    inner = [x + (c - x) * .10 for x, c in ((rows[0], rows[0].mean(0)), (rows[6], rows[6].mean(0)))]
    R = np.concatenate([inner[1][None], inner[0][None], np.array(rows)])
    faces = [[a * N + k, a * N + (k + 1) % N, (a + 1) * N + (k + 1) % N, (a + 1) * N + k] for a in range(len(R) - 1) for k in range(N)]
    me = bpy.data.meshes.new('sleeve')
    me.from_pydata(R.reshape(-1, 3).tolist(), [], faces)
    uv = np.zeros((len(R) * N, 3), 'f4')
    uv[:, 0], uv[:, 1] = np.tile(np.arange(N) / N, len(R)), np.repeat(np.arange(len(R)) / len(R), N)
    m, n = material('cloth')
    t = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'cuv'})
    sep = n('ShaderNodeSeparateXYZ', Vector=t)
    x, y = sep, sep.node.outputs[1]
    TAU = 2 * math.pi
    if look['knit']:      # columns of leaning stitches; ribbed at the cuff
        nx, ny = look.get('count', 46), look.get('count', 46) * 1.55
        zig = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY', x, nx)), .5))
        st = n.math('SINE', n.math('MULTIPLY', n.math('ADD', n.math('MULTIPLY', y, ny * 1.), n.math('MULTIPLY', zig, 1.1)), TAU))
        ht = n.math('ADD', n.math('MULTIPLY', st, .5), n.math('SINE', n.math('MULTIPLY', zig, TAU)))
        fuzz = n('ShaderNodeTexNoise', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=60., Detail=6., Roughness=.75)
        ht = n.math('ADD', ht, n.math('MULTIPLY', fuzz, .9))
        dist, stre = .014, .8
    else:
        wx, wy = n.math('SINE', n.math('MULTIPLY', x, TAU * 420)), n.math('SINE', n.math('MULTIPLY', y, TAU * 420))
        slub = n('ShaderNodeTexNoise', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=26., Detail=5.)
        ht = n.math('ADD', n.math('MULTIPLY', n.math('ADD', wx, wy), .4), slub)
        dist, stre = .004, .5
    c = look['color']
    col = n.mix(n.ramp(ht, -1.4, 1.4), tuple(v * .62 for v in c[:3]) + (1,), c)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=.95, Sheen_Weight=.35, Sheen_Roughness=.4, Specular_IOR_Level=.2, Normal=n('ShaderNodeBump', Strength=stre, Distance=dist, Height=ht)))
    o = add('sleeve', me, m)
    me.attributes.new('cuv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', uv.ravel())
    sd = o.modifiers.new('s', 'SUBSURF')
    sd.levels = sd.render_levels = 1
    return o


POINTING = {'thumb': (14, 22, 18), 'index': (16, 20, 12), 'middle': (48, 62, 34), 'ring': (56, 68, 38), 'little': (58, 66, 38)}
