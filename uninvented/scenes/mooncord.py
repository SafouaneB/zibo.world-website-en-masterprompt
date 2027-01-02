"""MOONCORD: a pull cord that switches the moon. Night, the end of a jetty on a mountain lake; each pull changes the phase, the last one puts it out.
Scene scale: 1 unit = 10 cm. The moon, the stars and the cord are laid out again for every shot, so the cord always ends at the moon."""
from people import *
from rooms import *

SECONDS = 16.0
WIDE, TEA, HALF, GRIP, END = 2.8, 5.3, 7.7, 10.5, 12.7
ON, TO_HALF, TO_SLIVER, OFF = .80, 6.55, 8.75, 12.25              # the four clicks
DECK = 5.0
HAND = np.array([0., 2., DECK + 12.5])                            # the pull, at rest (its top)
MUG = np.array([2.55, -5.2, DECK + 4.2])
FARAWAY = 12000.
st = {}


def ss(a, b, t):
    x = np.clip((np.asarray(t, 'f8') - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def lit(t):
    """How much moonlight there is: on with a soft surge like a filament, less at every phase."""
    return float(ss(ON, ON + .38, t) * (1 - .42 * ss(TO_HALF, TO_HALF + .45, t) - .30 * ss(TO_SLIVER, TO_SLIVER + .45, t)) * (1 - ss(OFF, OFF + .22, t)))


def phase(t):
    """Angle between the viewer and the light on the moon, degrees."""
    return 9 + 79 * float(ss(TO_HALF, TO_HALF + .45, t)) + 47 * float(ss(TO_SLIVER, TO_SLIVER + .45, t))


def grid(name, P, m):
    a, b = P.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.reshape(-1, 3).tolist(), [], np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist())
    return add(name, me, m)


def box(name, m, lo, hi, bevel=.02, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = [b - a for a, b in zip(lo, hi)]
    o.location = [(a + b) / 2 for a, b in zip(lo, hi)]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments = bevel, seg
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    o.modifiers.new('n', 'WEIGHTED_NORMAL')
    o.data.materials.append(m)
    return o


# --- the moon ---------------------------------------------------------------------------------------------------------
# dark plains of the near side: x to the east, y to the north, half width, half height
MARIA = ((-.27, .53, .30, .27), (.27, .46, .20, .18), (.45, .16, .26, .19), (.80, .29, .065, .10), (.71, -.06, .12, .19), (.56, -.24, .10, .11), (.62, .04, .12, .10), (.36, .33, .10, .12), (-.70, .30, .20, .30), (-.66, .0, .22, .20),
         (-.58, -.40, .10, .11), (-.24, -.34, .18, .13), (-.36, -.14, .15, .12), (-.10, .83, .42, .045), (.06, .22, .085, .07), (-.33, .05, .20, .13), (.30, .28, .10, .10))
RAYS = ((-.14, -.685, .030, 1.25, 1.), (-.33, .165, .030, .36, .75), (-.60, .14, .018, .24, .6), (-.68, .40, .022, .16, .9), (.60, -.60, .02, .25, .35), (.84, .0, .015, .2, .5), (.12, .78, .018, .16, .4))


def moon_maps(k=2048):
    """Albedo and surface slope of the near side, as a flat disc."""
    g = (np.arange(k) + .5) / k * 2 - 1
    x, y = np.meshgrid(g, g)
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 1e-4, 1))
    wx, wy = x + .34 * (fbm(x * 2.6 + 7, y * 2.6 + 7, 1, 7) - .5) + .07 * (fbm(x * 13, y * 13, 31, 5) - .5), y + .07 * (fbm(x * 13 + 5, y * 13, 32, 5) - .5) + .34 * (fbm(x * 2.6 + 20, y * 2.6 + 3, 2, 7) - .5)
    sea = np.zeros_like(x)
    for a, b, p, q in MARIA:
        d = np.hypot((wx - a) / p, (wy - b) / q)
        sea = 1 - (1 - sea) * (1 - .93 * np.clip((1.42 - d) / .72, 0, 1) ** 1.5)
    sea = np.clip(sea * (.80 + .55 * (fbm(x * 7 + 3, y * 7 + 9, 21, 7) - .35)), 0, 1)
    mott = fbm(x * 9 + 4, y * 9 + 11, 3, 7)
    alb = .80 + .30 * (mott - .5) + .10 * (fbm(x * 40, y * 40, 5, 4) - .5)
    alb = alb * (1 - sea) + sea * (.33 + .30 * (fbm(x * 5, y * 5, 8, 6) - .5))
    h = .014 * (1 - sea) * (fbm(x * 14 + 2, y * 14 + 2, 6, 6) - .5) * 2
    rng = np.random.default_rng(4)
    n = 5200
    rad = np.minimum(.0026 * rng.random(n) ** (-1 / 1.75), .036)
    a, b = rng.uniform(-1, 1, (2, n))
    for cx, cy, R in sorted(zip(a, b, rad), key=lambda q: -q[2]):
        if cx * cx + cy * cy > .985:
            continue
        i, j = int((cy + 1) / 2 * k), int((cx + 1) / 2 * k)
        if sea[min(i, k - 1), min(j, k - 1)] > .5 and rng.random() < .80:
            continue
        cz = math.sqrt(1 - cx * cx - cy * cy)
        w = int(2.2 * R * k / 2) + 2
        s = (slice(max(0, i - w), i + w), slice(max(0, j - w), j + w))
        # circles on the sphere: foreshortened towards the limb
        ur, rr = np.array([cx, cy]) / max(1e-6, math.hypot(cx, cy)), None
        dx, dy = x[s] - cx, y[s] - cy
        along = (dx * ur[0] + dy * ur[1]) / max(cz, .12)
        across = -dx * ur[1] + dy * ur[0]
        rr = np.hypot(along, across) / R
        bowl_ = np.where(rr < 1, rr ** 2 - 1, 0) * .28 + .11 * np.exp(-((rr - 1.03) / .16) ** 2)
        h[s] += bowl_ * R * min(1, .5 + .012 / R)
        fresh = rng.random() < .10
        alb[s] += (.16 if fresh else .035) * np.exp(-(rr / 1.15) ** 4)
    for cx, cy, R, L, g_ in RAYS:
        dx, dy = x - cx, y - cy
        d, an = np.hypot(dx, dy), np.arctan2(dy, dx)
        sp = np.zeros_like(x)
        q = np.random.default_rng(int(abs(cx) * 1000))
        for _ in range(17):
            a0, wd, ln = q.uniform(-math.pi, math.pi), q.uniform(.012, .05), L * q.uniform(.3, 1)
            da = np.abs((an - a0 + math.pi) % (2 * math.pi) - math.pi)
            sp = np.maximum(sp, np.exp(-(da * np.maximum(d, .03) / (wd * .55)) ** 2) * np.clip(1 - d / ln, 0, 1) * q.uniform(.4, 1))
        sp *= .45 + 1.1 * (fbm(x * 12 + 1, y * 12 + 5, 12, 5) - .2)
        alb += g_ * (.24 * np.clip(sp, 0, 1) + .30 * np.exp(-(d / (R * 2.0)) ** 2))
        rr = d / R
        h += (np.where(rr < 1, rr ** 2 - 1, 0) * .28 + .12 * np.exp(-((rr - 1.03) / .16) ** 2)) * R * (rr < 3)
    gy, gx = np.gradient(h, 2 / k)
    N = np.stack([x - gx * .85 * z, y - gy * .85 * z, z], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    edge = np.clip((1 - np.sqrt(r2)) * k / 2 / 1.6, 0, 1)
    return np.clip(alb, .1, 1.25), N, edge


def picture_from(name, a):
    k = a.shape[0]
    i = bpy.data.images.new(name, k, k, alpha=True, float_buffer=True, is_data=True)
    i.pixels.foreach_set(a.astype('f4').ravel())
    i.pack()
    return i


def moon():
    f = os.path.join(os.path.dirname(ASSETS), 'data', 'moon.npz')              # takes half a minute to make, so it is kept
    if not os.path.exists(f):
        np.savez(f, *(q.astype('f4') for q in moon_maps()))
    alb, N, edge = np.load(f).values()
    im = picture_from('albedo', np.dstack([alb, alb, alb, edge]))
    nm = picture_from('normal', np.dstack([N * .5 + .5, np.ones_like(alb)]))
    m, n = material('moon')
    uv = n('ShaderNodeTexCoord', 'UV')
    tex = n('ShaderNodeTexImage', _set={'image': im, 'extension': 'CLIP'}, Vector=uv)
    a, al = tex, tex.node.outputs[1]
    nn = n('ShaderNodeVectorMath', _set={'operation': 'MULTIPLY_ADD'}, i0=n('ShaderNodeTexImage', _set={'image': nm, 'extension': 'EXTEND'}, Vector=uv), i1=(2, 2, 2), i2=(-1, -1, -1))
    L = n('ShaderNodeCombineXYZ', X=n.value('lx'), Y=n.value('ly'), Z=n.value('lz', 1.))
    dot = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'DOT_PRODUCT'}, i0=nn, i1=L)
    sh = n.math('POWER', n.math('MAXIMUM', dot, 0.), .62)
    grey = n.mix(n.ramp(a, .35, .95), (.80, .88, 1., 1), (1., .965, .90, 1))
    lev = n.math('MULTIPLY', n.math('MULTIPLY', sh, n.math('POWER', a, 1.35)), n.math('MULTIPLY', n.value('on'), n.value('gain', 1.12)))
    lev = n.math('MULTIPLY', lev, n.math('ADD', 1., n.math('MULTIPLY', n('ShaderNodeLightPath', 'Is Glossy Ray'), n.value('mirror'))))
    lev = n.math('ADD', lev, n.math('MULTIPLY', a, n.value('earth', .01)))             # the dark side is faintly there
    n.out(n('ShaderNodeAddShader', i0=n('ShaderNodeBsdfTransparent'), i1=n('ShaderNodeEmission', Color=grey, Strength=n.math('MULTIPLY', lev, al))))      # air is in front of it: the dark side is the colour of the sky
    bpy.ops.mesh.primitive_plane_add(size=2)
    o = st['moon'] = bpy.context.object
    o.data.materials.append(m)
    st['moon_n'] = m.node_tree.nodes
    # the glow the air makes around it
    m, n = material('halo')
    p = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'LENGTH'}, i0=n('ShaderNodeTexCoord', 'Object'))
    f = n.math('POWER', n.math('SUBTRACT', 1., p, True), 3.2)
    n.out(n('ShaderNodeAddShader', i0=n('ShaderNodeBsdfTransparent'), i1=n('ShaderNodeEmission', Color=(.36, .55, 1., 1), Strength=n.math('MULTIPLY', f, n.value('glow')))))
    bpy.ops.mesh.primitive_circle_add(radius=1, vertices=64, fill_type='NGON')
    h = st['halo'] = bpy.context.object
    h.data.materials.append(m)
    st['halo_n'] = m.node_tree.nodes
    for q in (o, h):
        q.visible_shadow = q.visible_diffuse = False
    l = bpy.data.lights.new('moonlight', 'SUN')
    l.angle, l.color = math.radians(2.2), (.70, .82, 1.)
    st['light'] = bpy.data.objects.new('moonlight', l)
    bpy.context.collection.objects.link(st['light'])
    l = bpy.data.lights.new('side', 'SUN')
    l.angle, l.color = math.radians(14), (.52, .69, 1.)
    st['side'] = bpy.data.objects.new('side', l)
    bpy.context.collection.objects.link(st['side'])


def stars():
    r = np.random.default_rng(11)
    n = 5200
    u = r.normal(0, 1, (n * 3, 3))
    u /= np.linalg.norm(u, axis=1)[:, None]
    band = np.abs(u @ st['galaxy'])
    u = u[(u[:, 2] > .01) & (r.random(len(u)) < .35 + .65 * np.exp(-(band / .22) ** 2))][:n]
    b = np.minimum(.10 * r.random(len(u)) ** (-1 / 1.5), 3.2)
    st['star'] = (u, b)
    m, k = material('star')
    c = k.mix(k('ShaderNodeAttribute', 2, _set={'attribute_name': 'hue'}), (1., .80, .62, 1), (.66, .80, 1., 1))
    k.out(k('ShaderNodeAddShader', i0=k('ShaderNodeBsdfTransparent'), i1=k('ShaderNodeEmission', Color=c, Strength=k.math('MULTIPLY', k('ShaderNodeAttribute', 2, _set={'attribute_name': 'mag'}), k.value('stars')))))
    st['star_n'] = m.node_tree.nodes
    me = bpy.data.meshes.new('stars')
    s = 8
    me.from_pydata(np.zeros((len(u) * s, 3)).tolist(), [], np.arange(len(u) * s).reshape(-1, s).tolist())
    o = st['stars'] = add('stars', me, m, smooth_faces=False)
    for name, v in (('mag', b), ('hue', r.random(len(u)) ** .6)):
        me.attributes.new(name, 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(v, s).astype('f4'))
    o.visible_shadow = o.visible_diffuse = False


def set_stars(px_angle, soft, moon_d, moon_r):
    """Stars a little larger than one pixel, so they neither vanish nor crawl; wide soft discs when the lens is focused close."""
    u, b = st['star']
    size = px_angle * (np.clip(.85 + .55 * np.sqrt(b), .9, 2.3) if not soft else np.where(b > .33, soft * .5, 0))
    size = np.where(u @ moon_d > math.cos(moon_r * 1.01), 0, size)
    e = np.cross(u, [0, 0, 1.])
    e /= np.linalg.norm(e, axis=1)[:, None]
    f = np.cross(u, e)
    a = np.arange(8) / 8 * 2 * math.pi
    P = (u[:, None] + size[:, None, None] * (np.cos(a)[None, :, None] * e[:, None] + np.sin(a)[None, :, None] * f[:, None])) * FARAWAY * 1.3
    st['stars'].data.vertices.foreach_set('co', P.astype('f4').ravel())
    st['stars'].data.update()


def sky():
    w = bpy.context.scene.world
    w.node_tree.nodes.clear()
    n = Nodes(w.node_tree)
    d = n('ShaderNodeTexCoord', 'Generated')
    z = n('ShaderNodeSeparateXYZ', 2, Vector=d)
    G = st['galaxy']
    night = n.mix(n.ramp(z, -.02, .55), (.020, .046, .098, 1), (.0032, .0085, .026, 1))
    moonlit = n.mix(n.ramp(z, -.02, .60), (.030, .068, .135, 1), (.0036, .0108, .033, 1))
    col = n.mix(n.value('moonsky'), night, moonlit)
    q = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'DOT_PRODUCT'}, i0=d, i1=tuple(G))
    cl = n('ShaderNodeTexNoise', Vector=d, Scale=4.5, Detail=9., Roughness=.62, Distortion=.1)
    fine = n('ShaderNodeTexNoise', Vector=d, Scale=13., Detail=10., Roughness=.72, Distortion=.15)
    belt = n.math('EXPONENT', n.math('MULTIPLY', n.math('POWER', n.math('ABSOLUTE', n.math('DIVIDE', n.math('ADD', q, n.math('MULTIPLY', n.math('SUBTRACT', cl, .5), .22)), .17)), 2.), -1.))
    lane = n.ramp(n.math('ADD', n.math('MULTIPLY', n.math('ABSOLUTE', n.math('ADD', q, n.math('MULTIPLY', n.math('SUBTRACT', fine, .5), .24))), 9.), n.math('MULTIPLY', cl, .5)), .28, .80)
    milk = n.math('MULTIPLY', n.math('MULTIPLY', belt, n.math('ADD', n.math('MULTIPLY', lane, .85), .15)), n.ramp(fine, .25, .75, .35, 1.))
    milky = n('ShaderNodeBackground', Color=n.mix(n.ramp(fine, .35, .65), (.36, .48, .86, 1), (.80, .74, .76, 1)), Strength=n.math('MULTIPLY', milk, n.value('milk')))
    o = w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(n('ShaderNodeAddShader', i0=n('ShaderNodeBackground', Color=col, Strength=1.), i1=milky), o.inputs[0])
    st['sky_n'] = w.node_tree.nodes


# --- the lake ---------------------------------------------------------------------------------------------------------
def hazy(n, surface, near=500., far=6500., most=.80):
    """Distance fades into the colour of the night air."""
    dist = n('ShaderNodeCameraData', 2)
    air = n.mix(n.value('moonsky'), (.015, .034, .073, 1), (.025, .057, .114, 1))
    return n('ShaderNodeMixShader', i0=n.ramp(dist, near, far, 0., most), i1=surface, i2=n('ShaderNodeEmission', Color=air, Strength=1.))


def land():
    m, n = material('mountain')
    p = n('ShaderNodeNewGeometry')
    nz = n('ShaderNodeSeparateXYZ', 2, Vector=n('ShaderNodeNewGeometry', 'Normal'))
    z = n('ShaderNodeSeparateXYZ', 2, Vector=p)
    big = n('ShaderNodeTexNoise', Vector=p, Scale=.006, Detail=8., Roughness=.65)
    fine = n('ShaderNodeTexNoise', Vector=p, Scale=.03, Detail=8., Roughness=.7)
    rock = n.mix(n.ramp(fine, .3, .7), (.045, .050, .058, 1), (.17, .175, .185, 1))
    wood_ = n.mix(fine, (.006, .013, .009, 1), (.030, .046, .026, 1))
    line = n.math('ADD', z, n.math('MULTIPLY', n.math('SUBTRACT', big, .5), 380.))
    col = n.mix(n.ramp(line, 190., 330.), wood_, rock)
    snow = n.math('MULTIPLY', n.ramp(line, 420., 560.), n.ramp(n.math('ADD', nz, n.math('MULTIPLY', fine, .35)), .62, .86))
    col = n.mix(snow, col, (.72, .78, .86, 1))
    n.out(hazy(n, n('ShaderNodeBsdfDiffuse', Color=col, Normal=n('ShaderNodeBump', Strength=.9, Distance=18., Height=n.math('ADD', big, n.math('MULTIPLY', fine, .5))))))
    st['air'] = [m.node_tree.nodes]
    th, r = np.meshgrid(np.radians(np.linspace(-62, 62, 620)), np.geomspace(760, 7600, 300), indexing='ij')
    x, y = r * np.sin(th), r * np.cos(th)
    shore = 1000 + 420 * (fbm(th * 1.6 + 4, th * 0 + 1, 3, 4) - .5) + 1100 * np.clip(.34 - np.abs(th), 0, 1) ** 1.0
    inland = np.clip((r - shore) / 2600, 0, 1.5)
    rid = fbm(x / 1700 + 3.3, y / 1700 + 8.1, 7, 8, True)
    valley = 1 - .70 * np.exp(-(th / .17) ** 2)
    z_ = np.where(r > shore, 6 + 1250 * inland ** 1.15 * (.18 + 1.0 * rid ** 1.8) * valley + 40 * fbm(x / 120, y / 120, 9, 5) * np.clip(inland * 9, 0, 1), -6)
    grid('mountains', np.stack([x, y, z_], -1), m)
    st['land'] = (th, r, z_)
    # water
    m, n = material('lake')
    p = n('ShaderNodeNewGeometry')
    tt = n.value('time')
    dist = n('ShaderNodeCameraData', 2)
    w1 = n('ShaderNodeTexNoise', _set={'noise_dimensions': '4D'}, Vector=n('ShaderNodeMapping', Vector=p, Scale=(.10, .22, .1)), W=n.math('MULTIPLY', tt, .45), Scale=1., Detail=3., Roughness=.5)
    w2 = n('ShaderNodeTexNoise', _set={'noise_dimensions': '4D'}, Vector=n('ShaderNodeMapping', Vector=p, Scale=(.5, 1.0, .5)), W=n.math('MULTIPLY', tt, .9), Scale=1., Detail=3., Roughness=.55)
    hgt = n.math('ADD', n.math('MULTIPLY', w1, 1.), n.math('MULTIPLY', w2, .18))
    bump = n('ShaderNodeBump', Strength=n.ramp(dist, 40., 1500., .30, .10), Distance=1.5, Height=hgt)
    n.out(hazy(n, n('ShaderNodeBsdfPrincipled', Base_Color=(.004, .010, .016, 1), Roughness=n.ramp(dist, 30., 1200., .05, .16), IOR=1.333, Normal=bump), 900, 9000, .5))
    st['air'].append(m.node_tree.nodes)
    st['lake_n'] = m.node_tree.nodes
    bpy.ops.mesh.primitive_plane_add(size=18000)
    bpy.context.object.data.materials.append(m)


def pines():
    m, n = material('needle')
    n.out(hazy(n, n('ShaderNodeBsdfDiffuse', Color=n.mix(n('ShaderNodeObjectInfo', 'Random'), (.007, .017, .010, 1), (.020, .036, .018, 1))), 500, 6500, .8))
    st['air'].append(m.node_tree.nodes)
    kinds = []
    for s in range(4):
        r = np.random.default_rng(s)
        v, f = [], []
        for w in range(30):
            h = .07 + .93 * w / 30
            for b in range(7):
                a = r.uniform(0, 6.283)
                L = (.21 * (1 - h) ** .8 + .012) * r.uniform(.6, 1.15)
                d = np.array([math.cos(a), math.sin(a), 0])
                e = np.array([-d[1], d[0], 0])
                for q in range(5):
                    u0, u1 = q / 5, (q + 1.35) / 5
                    c0 = np.array([0, 0, h]) + d * L * u0 + [0, 0, -.38 * L * u0]
                    c1 = np.array([0, 0, h]) + d * L * u1 + [0, 0, -.38 * L * u1 - .02]
                    wd = .30 * L * (1.1 - u0) * r.uniform(.6, 1.3)
                    i = len(v)
                    v += [c0 - e * wd * .3, c0 + e * wd * .3, c1 + e * wd + [0, 0, -.012], c1 - e * wd + [0, 0, -.012]]
                    f += [(i, i + 1, i + 2, i + 3)]
        v += [(-.008, 0, 0), (.008, 0, 0), (0, 0, 1.02), (0, -.008, 0), (0, .008, 0)]
        i = len(v) - 5
        f += [(i, i + 1, i + 2), (i + 3, i + 4, i + 2)]
        me = bpy.data.meshes.new('pine')
        me.from_pydata([tuple(map(float, q)) for q in v], [], f)
        me.materials.append(m)
        kinds.append(me)
    r = np.random.default_rng(3)
    th, rr, z = st['land']
    ok = np.argwhere((z > 7) & (z < 230) & (rr < 3300))
    w = 1 / rr[tuple(ok.T)] ** 1.2
    for i, j in ok[r.choice(len(ok), 1500, False, w / w.sum())]:
        o = bpy.data.objects.new('pine', kinds[r.integers(4)])
        bpy.context.collection.objects.link(o)
        a, q, s = th[i, j] + r.normal(0, .003), rr[i, j], r.uniform(85, 190)
        o.location, o.scale, o.rotation_euler = (q * math.sin(a), q * math.cos(a), z[i, j] - 5), (s * r.uniform(.8, 1.15), s * r.uniform(.8, 1.15), s), (0, 0, r.uniform(0, 6.28))


def jetty():
    woods = [wood(f'plank{i}', tuple(c * k for c in (.105, .088, .072)) + (1,), tuple(c * k for c in (.300, .262, .222)) + (1,), .62, 7.) for i, k in enumerate((1., .82, 1.16))]
    r = random.Random(4)
    y = 6.4
    while y > -46:
        w = r.uniform(1.28, 1.42)
        o = box('plank', woods[r.randrange(3)], (-6 + r.uniform(-.14, .14), y - w, DECK - .32), (6 + r.uniform(-.14, .14), y, DECK), .05)
        o.rotation_euler = (r.uniform(-.004, .004), r.uniform(-.004, .004), r.uniform(-.006, .006))
        y -= w + r.uniform(.06, .11)
    for x in (-5.0, 5.0):
        box('beam', woods[1], (x - .4, -46, DECK - 1.5), (x + .4, 6.0, DECK - .33), .05)
    for x in (-6.35, 6.35):
        for y in (4.9, -13, -31):
            p = add('post', lathe(round_profile([(0, -9), (.62, -9), (.60, 7.6), (0, 7.75)], [0, 0, .12, 0], 5), 40), woods[0])
            p.location, p.rotation_euler = (x, y, 0), (0, r.uniform(-.02, .02), r.uniform(0, 6))


def boat():
    """A rowing boat tied up beside the jetty."""
    paint, n = material('paint')
    p = n('ShaderNodeTexCoord', 'Object')
    w = n.ramp(n('ShaderNodeTexNoise', Vector=p, Scale=1.1, Detail=8., Roughness=.7), .60, .68)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(w, (.50, .55, .55, 1), (.20, .15, .11, 1)), Roughness=.42))
    inside = wood('inside', (.10, .055, .028, 1), (.30, .18, .095, 1), .5, 8.)
    u, a = np.meshgrid(np.linspace(0, 1, 60), np.linspace(-1, 1, 41), indexing='ij')
    half = 5.6 * np.clip(np.sin(math.pi * np.clip(.10 + .90 * u, 0, 1) ** .80), 0, 1) ** .62 * (u < 1)
    half = np.where(u < .02, half * .98, half)
    sheer = 4.1 + 2.4 * (u - .42) ** 2 * 2.2 + 1.3 * u ** 6
    keel = -1.2 + 3.6 * u ** 7
    prof = np.abs(a) ** 2.6
    P = np.stack([half * np.sign(a) * np.abs(a) ** .62, -16 + 33 * u, keel + (sheer - keel) * prof], -1)
    root = bpy.data.objects.new('boat', None)
    bpy.context.collection.objects.link(root)
    o = grid('hull', P, paint)
    s = o.modifiers.new('s', 'SOLIDIFY')
    s.thickness, s.offset, s.material_offset = .28, 0, 1
    o.data.materials.append(inside)
    parts = [o]
    for side in (0, -1):
        q = P[:, side].copy()
        q = q[q[:, 1] < 16.6]
        parts.append(rod('rail', q, .24, inside))
    k = lambda y: 5.6 * math.sin(math.pi * (.10 + .90 * (y + 16) / 33) ** .80) ** .62 * .93
    for y in (-9, 1, 9):
        parts.append(box('seat', inside, (-k(y), y - 1.1, 2.5), (k(y), y + 1.1, 2.75), .05))
    T = [(-3.4, -14.5, 3.6), (-2.2, 12., 3.35)], [(3.1, -13.5, 3.6), (1.9, 12.6, 3.35)]
    for p0, p1 in T:
        L = np.linspace(0, 1, 30)
        pts = np.array(p0)[None] + L[:, None] * (np.array(p1) - p0)
        parts.append(rod('oar', pts, np.stack([.16 + .55 * ss(.80, .86, L) * (1 - .3 * ss(.97, 1, L)), .16 - .08 * ss(.80, .86, L)], 1), inside, 20))
    for q in parts:
        q.parent = root
    root.location, root.rotation_euler = (-12.8, 27., .2), (0, 0, .10)
    st['boat'] = root
    rope = mat('rope', '#9d8b6c', .95)
    t = np.linspace(0, 1, 30)
    A, B = np.array([-6.35, 4.9, 6.6]), np.array([-11.6, 11.6, 4.6])
    rod('rope', A + t[:, None] * (B - A) - np.stack([0 * t, 0 * t, 4.6 * t * (1 - t) * 2], -1), .09, rope, 10)


def rod(name, pts, rad, m, n=14):
    P = np.asarray(pts, 'f8')
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([1., 0, 0])
    U = ref - (T @ ref)[:, None] * T
    U /= np.linalg.norm(U, axis=1)[:, None]
    V = np.cross(T, U)
    R = np.broadcast_to(np.asarray(rad, 'f8'), (len(P),)) if np.ndim(rad) < 2 else np.asarray(rad)
    R = np.stack([R, R], 1) if R.ndim == 1 else R
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    Q = P[:, None] + R[:, :1, None] * np.cos(a)[None, :, None] * U[:, None] + R[:, 1:, None] * np.sin(a)[None, :, None] * V[:, None]
    k = len(P)
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)] + [list(range(n))[::-1], [(k - 1) * n + j for j in range(n)]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(Q.reshape(-1, 3).tolist(), [], f)
    return add(name, me, m)


def things():
    """Somebody has been sitting here: a stool, tea, a blanket, a lantern."""
    w = wood('stool', (.13, .070, .036, 1), (.36, .215, .115, 1), .42, 5.)
    x, y, z = MUG
    o = add('seat', lathe(round_profile([(0, -.36), (1.55, -.36), (1.75, -.20), (1.75, -.02), (1.66, 0), (0, 0)], [0, .1, .1, .06, .06, 0], 5), 96), w)
    o.location = (x, y, z)
    for a in (.5, .5 + 2.094, .5 + 4.189):
        t = np.linspace(0, 1, 12)
        d = np.array([math.cos(a), math.sin(a), 0])
        rod('leg', np.array([x, y, z - .3]) + d * (1.05 + .55 * t)[:, None] + np.stack([0 * t, 0 * t, -3.9 * t], -1), .17 - .05 * t, w, 20)
    c = ceramic('enamel', (.66, .68, .66, 1), .25, .2)
    st['mug'] = mug(c, (x, y, z), .43, .88, -35)
    m, n = material('tea')
    p = n('ShaderNodeTexCoord', 'Object')
    wv = n('ShaderNodeTexNoise', _set={'noise_dimensions': '4D'}, Vector=p, W=n.value('time'), Scale=2.6, Detail=1.)
    r_ = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'LENGTH'}, i0=p)
    ring = n.math('MULTIPLY', n.math('SINE', n.math('SUBTRACT', n.math('MULTIPLY', r_, 40.), n.value('ring'))), n.value('amp'))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=(.030, .008, .002, 1), Roughness=.02, IOR=1.6, Specular_IOR_Level=.9, Normal=n('ShaderNodeBump', Strength=.5, Distance=.006, Height=n.math('ADD', n.math('MULTIPLY', wv, .55), ring))))
    st['tea_n'] = m.node_tree.nodes
    t = add('tea', lathe([(0, 0), (.383, 0), (.383, -.02), (0, -.02)], 96), m, smooth_faces=False)
    t.location = (x, y, z + .79)
    b = cloth(linen('blanket', (.34, .085, .060, 1), 3.), 5.2, 4.2, (-3.0, -7.6, DECK + .02), 12, .26, 5)
    b.modifiers['t'].thickness = .07
    # lantern
    black = mat('iron', '#15171a', .45, metal=.8)
    L = st['lantern'] = bpy.data.objects.new('lantern', None)
    bpy.context.collection.objects.link(L)
    parts = [add('base', lathe(round_profile([(0, 0), (.80, 0), (.80, .28), (.62, .42), (0, .42)], [0, .05, .05, .05, 0], 4), 64), black),
             add('cap', lathe(round_profile([(0, 2.30), (.66, 2.30), (.72, 2.42), (.30, 2.82), (.30, 3.0), (0, 3.02)], [0, .03, .05, .1, .05, 0], 4), 64), black),
             add('chimney', lathe([(.50, .42), (.60, .8), (.60, 1.7), (.48, 2.30), (.455, 2.30), (.575, 1.7), (.575, .8), (.475, .42), (.50, .42)], 64), glass('chimney'))]
    for a in range(4):
        q = a * math.pi / 2 + .4
        parts.append(rod('wire', [(.70 * math.cos(q), .70 * math.sin(q), h) for h in np.linspace(.3, 2.4, 6)], .035, black, 10))
    a = np.linspace(0, math.pi, 30)
    parts.append(rod('bail', np.stack([.72 * np.cos(a), 0 * a, 2.35 + 1.15 * np.sin(a)], -1), .035, black, 10))
    fl, n = material('flame')
    h = n('ShaderNodeSeparateXYZ', 2, Vector=n('ShaderNodeTexCoord', 'Object'))
    n.out(n('ShaderNodeEmission', Color=n.mix(n.ramp(h, 0., .55), (1., .33, .055, 1), (1., .66, .26, 1)), Strength=7.))
    f = st['flame'] = add('flame', lathe([(0, -.02), (.085, .06), (.11, .18), (.075, .36), (.03, .52), (0, .60)], 24), fl)
    f.location = (0, 0, .62)
    parts.append(f)
    pl = bpy.data.lights.new('flame', 'POINT')
    pl.energy, pl.color, pl.shadow_soft_size = 260, (1., .52, .20), .18
    q = st['flamelight'] = bpy.data.objects.new('flamelight', pl)
    bpy.context.collection.objects.link(q)
    q.location = (0, 0, 1.)
    parts.append(q)
    for p_ in parts:
        p_.parent = L
    L.location = (4.1, 1.2, DECK)


# --- the cord ---------------------------------------------------------------------------------------------------------
def metal(name, col, rough):
    """Polished, and handled for years: faint scratches, a duller film in patches."""
    m, n = material(name)
    p = n('ShaderNodeTexCoord', 'Object')
    film = n('ShaderNodeTexNoise', Vector=p, Scale=5., Detail=6., Roughness=.65)
    hair = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=p, Scale=(30., 30., 420.)), Scale=1., Detail=2.)
    k = n.ramp(film, .38, .68)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(k, col, tuple(c * .62 for c in col[:3]) + (1,)), Metallic=1., Roughness=n.math('ADD', n.math('MULTIPLY', k, .16), rough), Normal=n('ShaderNodeBump', Strength=.05, Distance=.003, Height=hair)))
    return m


def pull():
    brass, dark = metal('brass', (.93, .47, .23, 1), .15), metal('bronze', (.30, .15, .065, 1), .30)
    root = st['pull'] = bpy.data.objects.new('pull', None)
    bpy.context.collection.objects.link(root)
    pr = [(0, -.98), (.060, -.975), (.140, -.90), (.172, -.78), (.160, -.62), (.110, -.42), (.078, -.27), (.074, -.20)]
    from scipy.interpolate import PchipInterpolator
    k = np.linspace(0, 1, 70)
    s = np.linspace(0, 1, len(pr))
    body = [(max(0., float(a)), float(b)) for a, b in zip(PchipInterpolator(s, [p[0] for p in pr])(k), PchipInterpolator(s, [p[1] for p in pr])(k))]
    groove = lambda r, z: r - .010 * (math.exp(-((z + .55) / .008) ** 2) + math.exp(-((z + .515) / .008) ** 2) + math.exp(-((z + .24) / .007) ** 2))
    body = [(groove(r, z) if r > .02 else r, z) for r, z in body]
    parts = [add('drop', lathe(body + [(.092, -.195), (.098, -.17), (.092, -.145), (.052, -.13), (.044, -.06), (.030, -.045), (0, -.045)], 96), brass)]
    unit_ = ball(20, 14)
    for i in range(5):
        b = add('bead', unit_.copy(), brass)
        b.scale, b.location = (.036,) * 3, (0, 0, -.035 + i * .088)
        parts.append(b)
    parts.append(add('clasp', lathe(round_profile([(0, .36), (.045, .36), (.052, .39), (.052, .52), (.036, .57), (0, .57)], [0, .01, .01, .01, .01, 0], 3), 48), dark))
    w = rod('wire', [(0, 0, z) for z in np.linspace(-.05, .38, 8)], .010, dark, 8)
    parts.append(w)
    for p in parts:
        p.parent = root
    m, n = material('cord')
    p = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'cuv'})
    sx = n('ShaderNodeSeparateXYZ', Vector=p)
    x, y = sx, sx.node.outputs[1]
    a = n.math('SINE', n.math('ADD', n.math('MULTIPLY', x, 2 * math.pi * 4), n.math('MULTIPLY', y, 60.)))
    b = n.math('SINE', n.math('SUBTRACT', n.math('MULTIPLY', x, 2 * math.pi * 4), n.math('MULTIPLY', y, 60.)))
    h = n.math('MAXIMUM', a, b)
    near = n.value('thin')
    d = n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n.ramp(h, -.2, 1.), (.30, .26, .20, 1), (.80, .75, .64, 1)), Roughness=.85, Sheen_Weight=.3, Normal=n('ShaderNodeBump', Strength=.6, Distance=.008, Height=h))
    e = n('ShaderNodeEmission', Color=(.80, .88, 1., 1), Strength=n.value('far'))
    n.out(n('ShaderNodeMixShader', i0=near, i1=d, i2=e))
    st['cord_n'] = m.node_tree.nodes
    N, K = 260, 12
    me = bpy.data.meshes.new('cord')
    me.from_pydata(np.zeros((N * K, 3)).tolist(), [], [[i * K + j, i * K + (j + 1) % K, (i + 1) * K + (j + 1) % K, (i + 1) * K + j] for i in range(N - 1) for j in range(K)])
    o = st['cord'] = add('cord', me, m)
    o.visible_shadow = False
    st['cord_s'] = np.linspace(0, 2.2, N)
    uv = np.stack([np.tile(np.arange(K) / K, N), np.repeat(st['cord_s'], K), np.zeros(N * K)], -1)
    me.attributes.new('cuv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', uv.astype('f4').ravel())


def set_cord(top, swing, end, cam, px_angle):
    """Hangs straight down near the hand and runs off to the lower edge of the moon; never thinner than a pixel and a half."""
    s = st['cord_s']
    # seen from the lens it climbs in a straight line to the moon's lower edge, drawing away to a few times the distance of the hand
    f = s / s[-1]
    near, far = top - cam, unit(end - cam)
    d0 = np.linalg.norm(near)
    a, b = near / (near @ st['fwd']), far / (far @ st['fwd'])
    deep = (near @ st['fwd']) * (1 + 1.1 * f ** 1.3)
    P = cam + (a + (b - a) * f[:, None]) * deep[:, None]
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    view = P - cam
    d = np.linalg.norm(view, axis=1)
    U = np.cross(T, view)
    U /= np.maximum(np.linalg.norm(U, axis=1), 1e-9)[:, None]
    V = np.cross(T, U)
    R = np.maximum(.033, d * px_angle * .85)
    a = np.arange(12) / 12 * 2 * math.pi
    Q = P[:, None] + R[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * V[:, None])
    me = st['cord'].data
    me.vertices.foreach_set('co', Q.astype('f4').ravel())
    me.update()


# --- the hand ---------------------------------------------------------------------------------------------------------
HOLD = {'thumb': (16, 24, 14), 'index': (40, 42, 24), 'middle': (46, 46, 26), 'ring': (56, 58, 32), 'little': (60, 62, 34)}
WAY, PALM = (-.80, .22, .38), (-.28, .62, -.55)


def hand():
    a = st['arm'] = Arm('light', {'knit': False, 'color': (.46, .25, .065, 1), 'fold': .8})
    k = lambda ang, r, z: (r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)), z)
    M = a.grasp(WAY, PALM, {'thumb': k(-75, .165, -.66), 'index': k(95, .150, -.56), 'middle': k(60, .172, -.80)}, HOLD)
    v = np.empty(len(a.o.data.vertices) * 3, 'f4')
    a.o.data.vertices.foreach_get('co', v)
    st['grip'] = M
    print('pull: fingertips within', round(a.miss, 3), flush=True)


def tug(t, click, grab=None):
    """Height of the pull around one click: drawn down, let go, a small bounce."""
    if t < click - .34:
        return 0.
    if t < click + .10:
        return -.50 * float(ss(click - .34, click, t))
    s = t - click - .10
    return -.50 * math.exp(-5.2 * s) * math.cos(17 * s)


SHOTS = (  # start, end, hand arrives, click, hand leaves
    (0., WIDE, -.2, ON), (HALF, GRIP, HALF + .55, TO_SLIVER), (GRIP, END, GRIP + .75, OFF))


def hands(t):
    a = st['arm']
    shot = next((s for s in SHOTS if s[0] <= t < s[1]), None)
    a.show(shot is not None)
    dz, swing = 0., (0., 0.)
    for c in (ON, TO_HALF, TO_SLIVER, OFF):
        if t > c - .4:
            dz = tug(t, c)
            s = max(0., t - c - .10)
            k = .016 * math.exp(-.55 * s) * min(1, s * 4)
            swing = (k * math.sin(3.3 * s), .6 * k * math.sin(3.3 * s + .5))
    top = HAND + [0, 0, dz] - np.array([swing[0], swing[1], 0]) * 4
    st['pull'].location = tuple(top)
    st['pull'].rotation_euler = (-swing[1] * 2.2, swing[0] * 2.2, .5)
    if shot:
        _, _, grab, click = shot
        come = np.array([2.3, -.5, -1.3]) * (1 - float(ss(grab - .75, grab, t)))
        go = float(ss(click + .10, click + 1.0, t)) if click != OFF else 0.
        at = (HAND + [0, 0, dz] if t < click + .10 else HAND + [0, 0, -.50]) + come + np.array([2.6, -.9, -1.5]) * go
        for o in a.parts:
            o.matrix_world = Matrix.Translation(tuple(at)) @ st['grip']
    return top, swing


# --- shots ------------------------------------------------------------------------------------------------------------
def L_(a, b, t, p, q):
    return tuple(np.asarray(a, 'f8') + (np.asarray(b, 'f8') - np.asarray(a, 'f8')) * (t - p) / (q - p))


def camera(t):
    """location, target, lens, f-stop, focus; then the place of the moon in the picture (px) and its radius (px)."""
    h = HAND
    if t < WIDE:
        return L_(h + [-.60, -8.1, -1.75], h + [-.50, -7.4, -1.65], t, 0, WIDE), L_(h + [.16, 0, .92], h + [.12, 0, .86], t, 0, WIDE), 62, 13, h + [0, -.1, -.6], (None, 655), 225
    if t < TEA:
        return L_((-2.2, -37, 15.5), (-1.7, -34.5, 15.8), t, WIDE, TEA), L_((.0, 0, 20.5), (0., 0, 20.9), t, WIDE, TEA), 30, 8, h, (None, 690), 190
    if t < HALF:
        m = MUG + [0, 0, .76]
        return L_(m + [-.85, -3.75, 3.25], m + [-.72, -3.4, 2.95], t, TEA, HALF), L_(m + [0, .1, .05], m + [0, .1, .05], t, TEA, HALF), 62, 13, m + [0, -.25, .1], 'tea', 0
    if t < GRIP:
        return L_(h + [-1.6, -10.8, -1.6], h + [-1.4, -9.9, -1.5], t, HALF, GRIP), L_(h + [.25, 0, 1.55], h + [.2, 0, 1.45], t, HALF, GRIP), 44, 11, h + [0, 0, -.5], (None, 660), 240
    if t < END:
        return L_(h + [.45, -7.4, -1.1], h + [.40, -6.9, -1.05], t, GRIP, END), L_(h + [.12, 0, .88], h + [.10, 0, .83], t, GRIP, END), 62, 13, h + [0, -.1, -.6], (None, 650), 220
    return L_((-1.2, -41, 13.6), (-.9, -38.5, 13.9), t, END, SECONDS), L_((0, 0, 21.8), (0, 0, 22.4), t, END, SECONDS), 28, 8, h, (None, 740), 120


def view(t):
    loc, tgt, lens, *_ = camera(t)
    f = unit(np.asarray(tgt) - loc)
    r = unit(np.cross(f, [0, 0, 1]))
    return np.asarray(loc), f, r, np.cross(r, f), lens / 36 * H          # focal length in pixels


def place_moon(t):
    """Same place in the sky for a whole shot: worked out from its middle frame."""
    a, b = next((p, q) for p, q in zip((0, WIDE, TEA, HALF, GRIP, END), (WIDE, TEA, HALF, GRIP, END, SECONDS)) if p <= t < q or q == SECONDS)
    c = (a + b) / 2
    loc, f, r, u, px = view(c)
    spot, rad = camera(c)[5:]
    if spot == 'tea':                         # where the tea reflects it
        d = unit(MUG + [0, .07, .76] - loc)
        d = d * [1, 1, -1]
        size = .034
    else:
        y = (H / 2 - spot[1]) / px
        x = 0.
        for _ in range(8):                    # straight above the pull
            d = unit(f + r * x + u * y)
            az = HAND[:2] - loc[:2]
            x -= (d[0] * az[1] - d[1] * az[0]) / np.linalg.norm(az)
        size = rad / px
    at = loc + d * FARAWAY
    R = size * FARAWAY
    M = Matrix(np.stack([unit(np.cross(d, [0, 0, 1])), np.cross(unit(np.cross(d, [0, 0, 1])), d), -d], 1).tolist()).to_4x4()
    M.translation = Vector(at)
    st['moon'].matrix_world = M @ Matrix.Scale(R, 4)
    M.translation = Vector(loc + d * FARAWAY * 1.02)
    st['halo'].matrix_world = M @ Matrix.Scale(R * 7.5, 4)
    st['light'].rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler()
    side = unit(np.array([d[0] * .25 - 1.15 * d[1], d[1] * .25 + 1.15 * d[0], .75]))
    st['side'].rotation_euler = Vector(side).to_track_quat('Z', 'Y').to_euler()
    st['moon_d'], st['moon_r'] = d, size
    return at - np.array(M.to_3x3() @ Vector((0, 1, 0))) * R * .995


def frame(t):
    loc, tgt, lens, fstop, focus, *_ = camera(t)
    shoot(loc, tgt, lens, fstop, tuple(focus))
    bpy.context.scene.camera.data.clip_end = FARAWAY * 3
    px = 36 / lens / H
    end = place_moon(t)
    k, ph = lit(t), math.radians(phase(t))
    n = st['moon_n']
    n['on'].outputs[0].default_value = float(ss(ON, ON + .38, t) * (1 - ss(OFF, OFF + .22, t)))
    tilt = .28
    for q, v in (('lx', math.sin(ph) * math.cos(tilt)), ('ly', math.sin(ph) * math.sin(tilt)), ('lz', math.cos(ph))):
        n[q].outputs[0].default_value = v
    n['earth'].outputs[0].default_value = .010 + .030 * k * (1 - math.cos(ph)) / 2
    st['halo_n']['glow'].outputs[0].default_value = .15 * k
    st['light'].data.energy = .02 + 3.6 * k + .25 * (lens < 40) * (1 - k)
    st['side'].data.energy = .34 + 1.11 * k + .5 * (lens < 40) * (1 - k)
    out = 1 - k
    final = float(ss(END - .2, END + 1.6, t))
    st['sky_n']['moonsky'].outputs[0].default_value = k
    for nn in st['air']:
        nn['moonsky'].outputs[0].default_value = k
    macro = lens > 50
    wake = .55 + .45 * final if t > OFF else .55
    st['sky_n']['milk'].outputs[0].default_value = (.02 + .30 * out ** 2) * (wake if t > OFF or t < ON + .4 else .5)
    st['star_n']['stars'].outputs[0].default_value = (.22 + 1.5 * out ** 2 * wake) * (.10 if macro else 1.)
    set_stars(px, 24 if macro else 0, st['moon_d'], st['moon_r'])
    n['mirror'].outputs[0].default_value = 6. if TEA <= t < HALF else 1.
    st['light'].visible_glossy = not TEA <= t < HALF and k > .04
    st['lake_n']['time'].outputs[0].default_value = t
    for q in ('time',):
        st['tea_n'][q].outputs[0].default_value = t * .35
    s = t - TO_HALF
    st['tea_n']['ring'].outputs[0].default_value = 20 * s
    st['tea_n']['amp'].outputs[0].default_value = .20 * math.exp(-3.4 * s) * min(1, s * 12) if s > 0 else 0.
    top, swing = hands(t)
    top = top + [0, 0, .55]
    st['fwd'] = view(t)[1]
    st['cord_n']['thin'].outputs[0].default_value = 0. if lens > 40 else .8
    set_cord(top, swing, end, np.asarray(loc), px)
    st['cord_n']['far'].outputs[0].default_value = .06 + .55 * k
    fl = 1 + .05 * math.sin(11 * t) + .04 * math.sin(17.3 * t + 1)
    st['flame'].scale = (1, 1, fl)
    st['flamelight'].data.energy = (900 if lens < 40 else 300) * fl
    b = st['boat']
    b.location[2], b.rotation_euler[1] = .2 + .10 * math.sin(1.3 * t), .018 * math.sin(1.1 * t + 1)
    st['warm'].data.energy = 30 if macro or HALF <= t < GRIP else 1e-3


def build(spp, scale):
    s = photo_studio(spp, scale, 'urban_street_04.exr', 1., 0, 0., 0)
    s.view_settings.exposure = float(os.environ.get('EXP', .9))
    s.cycles.max_bounces, s.cycles.glossy_bounces, s.cycles.transmission_bounces, s.cycles.transparent_max_bounces = 8, 3, 6, 8
    st['galaxy'] = unit((.86, -.16, -.34))
    sky()
    moon()
    stars()
    land()
    pines()
    jetty()
    boat()
    things()
    pull()
    hand()
    st['warm'] = softbox('warm', tuple(HAND + [3.4, -2.6, -2.2]), tuple(HAND + [0, 0, -.5]), 1.6, 1.6, 24, (1., .70, .45))


if __name__ == '__main__':
    run(build, frame, SECONDS, 16)
