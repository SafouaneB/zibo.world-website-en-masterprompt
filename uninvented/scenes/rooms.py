"""Real rooms for the films: scanned wood and linen, window sunlight, and the things people leave on a table.
The room beyond the table is a CC0 panorama, seen through a real depth of field. Scene scale: 1 unit = 10 cm."""
from film import *


def picture(name):
    return bpy.data.images.load(os.path.join(ASSETS, 'tex', name), check_existing=True)


def wood(name, dark, light, rough=.38, size=9., coat=.0):
    """Scanned veneer grain, tinted. size: units covered by one repeat."""
    m, n = material(name)
    p = n('ShaderNodeMapping', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=(1 / size,) * 3)
    g = n('ShaderNodeRGBToBW', Color=n('ShaderNodeTexImage', _set={'image': picture('grain.jpg'), 'projection': 'BOX', 'projection_blend': .1}, Vector=p))
    fibre = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=(3., 90., 90.)), Scale=1., Detail=4., Roughness=.6)
    k = n.math('ADD', n.math('MULTIPLY', g, .85), n.math('MULTIPLY', n.math('SUBTRACT', fibre, .5), .35), True)
    col = n.mix(n.ramp(k, .12, .85), dark, light)
    wear = n('ShaderNodeTexNoise', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=1.3, Detail=6., Roughness=.6)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=n.math('ADD', n.ramp(wear, .35, .7, rough * .8, rough * 1.2), n.math('MULTIPLY', n.math('SUBTRACT', .5, k), .15)),
            Normal=n('ShaderNodeBump', Strength=.22, Distance=.006, Height=k), Coat_Weight=coat, Coat_Roughness=.2, Specular_IOR_Level=.4))
    return m


OAK = ((.200, .095, .036, 1), (.500, .300, .150, 1))
WALNUT = ((.030, .014, .008, 1), (.125, .062, .032, 1))


def tabletop(m, x0, x1, y0, y1, thick=.32):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale, o.location = (x1 - x0, y1 - y0, thick), ((x0 + x1) / 2, (y0 + y1) / 2, -thick / 2)
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments = .05, 4
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    o.modifiers.new('n', 'WEIGHTED_NORMAL')
    o.data.materials.append(m)
    return o


def sunlight(towards, strength, col=(1, .86, .68), panes=(3, 3), pane=(1.5, 1.9), bar=.16, at=(0, 0, 0), leaves=0, seed=1):
    """Sun through a window: a hard-edged pattern of panes falling around `at`. towards = direction the light travels."""
    d = Vector(towards).normalized()
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy, l.angle, l.color = strength, math.radians(.9), col
    o = bpy.data.objects.new('sun', l)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    W_, H_ = panes[0] * (pane[0] + bar) + bar, panes[1] * (pane[1] + bar) + bar
    bm = bmesh.new()

    def quad(a, b, c, e):
        bm.faces.new([bm.verts.new((x, y, 0)) for x, y in ((a, c), (b, c), (b, e), (a, e))])
    far = 60
    quad(-far, -W_ / 2, -far, far), quad(W_ / 2, far, -far, far), quad(-W_ / 2, W_ / 2, -far, -H_ / 2), quad(-W_ / 2, W_ / 2, H_ / 2, far)
    for i in range(panes[0] + 1):
        x = -W_ / 2 + i * (pane[0] + bar)
        quad(x, x + bar, -H_ / 2, H_ / 2)
    for j in range(panes[1] + 1):
        y = -H_ / 2 + j * (pane[1] + bar)
        quad(-W_ / 2, W_ / 2, y, y + bar)
    r = random.Random(seed)
    for _ in range(leaves):        # a tree outside
        x, y, a, s = r.uniform(-W_ / 2, W_ / 2), r.uniform(-H_ / 2, H_ / 2) + H_ * .12, r.uniform(0, 6.28), r.uniform(.12, .30)
        bm.faces.new([bm.verts.new((x + s * (u * math.cos(a) - v * math.sin(a)), y + s * (u * math.sin(a) + v * math.cos(a)), 0)) for u, v in ((-1, 0), (-.4, .36), (.3, .34), (1, 0), (.3, -.34), (-.4, -.36))])
    me = bpy.data.meshes.new('window')
    bm.to_mesh(me)
    w = add('window', me, mat('black', '#000000', 1.), smooth_faces=False)
    w.location = Vector(at) - d * 14
    w.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    w.visible_camera = w.visible_glossy = w.visible_diffuse = w.visible_transmission = False
    return o


def ceramic(name, col, speck=.0, rough=.22):
    m, n = material(name)
    p = n('ShaderNodeTexCoord', 'Object')
    d = n.ramp(n('ShaderNodeTexVoronoi', Vector=p, Scale=26.), .10, .05)
    c = n.mix(n.math('MULTIPLY', d, speck), col, (.10, .06, .04, 1))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=rough, Subsurface_Weight=.08, Subsurface_Radius=(1, .8, .6), Subsurface_Scale=.03,
            Normal=n('ShaderNodeBump', Strength=.10, Distance=.02, Height=n('ShaderNodeTexNoise', Vector=p, Scale=5., Detail=3.))))
    return m


def bowl(m, r, h, at, wall=.045):
    pr = [(0, .02), (r * .42, .02), (r * .44, 0), (r * .50, 0), (r * .52, .05)] + [(r * (.52 + .48 * math.sin(a)), .05 + (h - .05) * (1 - math.cos(a))) for a in np.linspace(.15, math.pi / 2, 14)]
    inn = [(max(0, x - wall), z) for x, z in reversed(pr[5:])] + [(r * .45, .10), (0, .085)]
    o = add('bowl', lathe(pr + inn, 96), m)
    o.location = at
    return o


def lemon(m, at, s, turn):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1)
    for v in bm.verts:
        z = v.co.z
        k = 1 + .30 * max(0, abs(z) - .82) / .18
        v.co = (v.co.x * .78, v.co.y * .78, z * k)
    me = bpy.data.meshes.new('lemon')
    bm.to_mesh(me)
    o = add('lemon', me, m)
    o.location, o.scale, o.rotation_euler = at, (s,) * 3, turn
    return o


def peel():
    m, n = material('peel')
    p = n('ShaderNodeTexCoord', 'Object')
    pit = n('ShaderNodeTexVoronoi', Vector=p, Scale=17.)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n.ramp(n('ShaderNodeTexNoise', Vector=p, Scale=2.5), .4, .7), (.80, .46, .015, 1), (.72, .52, .03, 1)), Roughness=.36, Subsurface_Weight=.2, Subsurface_Radius=(1, .7, .1),
            Subsurface_Scale=.05, Normal=n('ShaderNodeBump', Strength=.35, Distance=.02, Height=n.ramp(pit, 0., .35))))
    return m


def herb(at, s=1., seed=2, stems=16):
    """A pot of basil."""
    clay, n = material('terracotta')
    p = n('ShaderNodeTexCoord', 'Object')
    no = n('ShaderNodeTexNoise', Vector=p, Scale=4., Detail=8., Roughness=.7)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n.ramp(no, .35, .7), (.36, .125, .055, 1), (.52, .26, .15, 1)), Roughness=.85, Normal=n('ShaderNodeBump', Strength=.2, Distance=.01, Height=no)))
    pot = add('pot', lathe(round_profile([(0, 0), (.36, 0), (.50, .78), (.55, .78), (.57, 1.0), (.50, 1.0), (.47, .80), (0, .80)], [0, .02, .01, .02, .02, .02, .01, 0], 4), 96), clay)
    pot.location, pot.scale = at, (s,) * 3
    soil = add('soil', lathe([(0, .84), (.475, .82), (.475, .7), (0, .7)], 48), mat('soil', '#20160f', 1.))
    soil.parent = pot
    m, n = material('leaf')
    w = n('ShaderNodeTexNoise', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=2.)
    c = n.mix(n.ramp(w, .3, .7), (.035, .115, .012, 1), (.085, .22, .022, 1))
    n.out(n('ShaderNodeMixShader', i0=.35, i1=n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.38), i2=n('ShaderNodeBsdfTranslucent', Color=(.20, .42, .03, 1))))
    r = random.Random(seed)
    bm = bmesh.new()

    def leaf(o, d, L):
        d = d.normalized()
        side = d.cross(Vector((0, 0, 1))).normalized()
        nrm = side.cross(d)
        G = []
        for i in range(8):
            u = i / 7
            wd = L * .36 * math.sin(math.pi * u ** .75) + .002
            c = o + d * L * u + nrm * L * (.22 * math.sin(u * 2.2) - .30 * u * u)
            G.append([bm.verts.new(c + side * wd * k + nrm * L * (.16 * k * k - .02 * math.sin(u * 26) * abs(k))) for k in (-1, -.5, 0, .5, 1)])
        for a, b in zip(G, G[1:]):
            for k in range(4):
                bm.faces.new([a[k], a[k + 1], b[k + 1], b[k]])
    for _ in range(stems):
        a, q = r.uniform(0, 6.28), r.uniform(.05, .42)
        base = Vector((q * .7 * math.cos(a), q * .7 * math.sin(a), .8))
        lean, H = Vector((math.cos(a), math.sin(a), 0)) * r.uniform(.1, .55), r.uniform(.5, 1.25)
        for i in range(1, 7):
            u = i / 6
            c = base + lean * u ** 1.5 + Vector((0, 0, H * u))
            b = r.uniform(0, 3.14) + i * 1.57
            for sgn in (1, -1):
                leaf(c, Vector((sgn * math.cos(b), sgn * math.sin(b), r.uniform(.1, .5))), r.uniform(.24, .40) * (1.15 - .45 * u))
    me = bpy.data.meshes.new('basil')
    bm.to_mesh(me)
    o = add('basil', me, m)
    o.parent = pot
    return pot


def linen(name, col, size=5.):
    m, n = material(name)
    p = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'cuv'})
    g = n('ShaderNodeRGBToBW', Color=n('ShaderNodeTexImage', _set={'image': picture('linen.jpg')}, Vector=n('ShaderNodeMapping', Vector=p, Scale=(1 / size,) * 3)))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n.ramp(g, .2, .8), tuple(v * .55 for v in col[:3]) + (1,), col), Roughness=.95, Sheen_Weight=.25, Specular_IOR_Level=.2,
            Normal=n('ShaderNodeBump', Strength=.55, Distance=.012, Height=g)))
    return m


def cloth(m, w, d, at, turn=0., lift=.16, seed=1, n=150, hem=True):
    """A dropped napkin: long soft folds, flat where it touches the table."""
    x, y = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, n), indexing='ij')
    r = np.random.default_rng(seed)
    z = np.zeros_like(x)
    X, Y = x + .10 * fbm(x * 3 + 5, y * 3 + 5, seed, 3), y + .10 * fbm(x * 3 + 9, y * 3 + 9, seed + 1, 3)
    for _ in range(5):
        a, o, s = r.uniform(0, math.pi), r.uniform(-.3, .3), r.uniform(.030, .060)
        q = X * math.cos(a) + Y * math.sin(a) - o
        z = np.maximum(z, r.uniform(.45, 1) * np.exp(-(q / s) ** 2) * (.4 + .6 * fbm(X * 2 + 3 * a, Y * 2, seed + 7, 2)))
    z = z * lift * 1.5 + .012 * fbm(x * 9 + 2, y * 9, seed + 3, 3) + .02
    edge = np.minimum(.5 - np.abs(x), .5 - np.abs(y))
    if hem:
        z += .012 * (edge < .022)
    P = np.stack([X * w, Y * d, z], -1).reshape(-1, 3)
    me = bpy.data.meshes.new('cloth')
    i = np.arange(n * n).reshape(n, n)
    me.from_pydata(P.tolist(), [], np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist())
    o = add('cloth', me, m)
    me.attributes.new('cuv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([x * w, y * d, 0 * x], -1).astype('f4').ravel())
    s = o.modifiers.new('t', 'SOLIDIFY')
    s.thickness = .018
    o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    return o


def mug(m, at, r=.40, h=.92, turn=0.):
    o = add('mug', lathe(round_profile([(0, 0), (r * .86, 0), (r, .10), (r, h), (r - .045, h), (r - .05, .10), (0, .07)], [0, .05, .06, .022, .022, .08, 0], 5), 96), m)
    b = tube([(r - .03 + .30 * math.sin(a), 0, h * .52 + .27 * math.cos(a)) for a in np.linspace(.05, math.pi - .05, 26)], .045)
    me = bpy.data.meshes.new('handle')
    b.to_mesh(me)
    q = add('handle', me, m)
    q.parent = o
    o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    return o
