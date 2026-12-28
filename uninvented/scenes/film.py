"""Photographic studio for the premium films: real-room lighting, lens-true depth of field, glass, brushed metal,
stone and particle meshes. Scene scale: 1 unit = 10 cm."""
import os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import *
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')


class Nodes:
    """Terse shader graphs: n('ShaderNodeX', input=value or socket, _attr=value)."""
    def __init__(self, tree):
        self.t = tree

    def __call__(self, kind, _out=0, _set=None, **k):
        n = self.t.nodes.new(kind)
        for a, v in (_set or {}).items():
            setattr(n, a, v)
        for a, v in k.items():
            i = n.inputs[int(a[1:])] if a[0] == 'i' and a[1:].isdigit() else n.inputs[a.replace('_', ' ')]
            self.t.links.new(v, i) if isinstance(v, bpy.types.NodeSocket) else setattr(i, 'default_value', v)
        return n.outputs[_out]

    def math(self, op, a, b=0., clamp=False):
        return self('ShaderNodeMath', _set={'operation': op, 'use_clamp': clamp}, i0=a, i1=b)

    def ramp(self, x, lo, hi, a=0., b=1.):
        return self('ShaderNodeMapRange', _set={'interpolation_type': 'SMOOTHSTEP'}, i0=x, i1=lo, i2=hi, i3=a, i4=b)

    def mix(self, f, a, b):
        return self('ShaderNodeMix', 2, _set={'data_type': 'RGBA'}, i0=f, i6=a, i7=b)

    def value(self, name, v=0.):
        n = self.t.nodes.new('ShaderNodeValue')
        n.name, n.outputs[0].default_value = name, v
        return n.outputs[0]

    def out(self, s, where='Surface'):
        o = self.t.nodes.get('Material Output') or self.t.nodes.new('ShaderNodeOutputMaterial')
        self.t.links.new(s, o.inputs[where])


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, Nodes(m.node_tree)


def photo_studio(spp, scale, hdri, strength, turn, cool=.62, soften=2.2):
    """cool: how far the room is pushed towards blue; soften: blur of the panorama in pixels."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage, s.render.fps = W, H, scale, FPS
    s.render.use_persistent_data = True
    s.render.image_settings.file_format, s.render.image_settings.color_depth, s.render.image_settings.compression = 'PNG', '16', 30
    c = s.cycles
    c.samples, c.use_denoising, c.use_adaptive_sampling, c.adaptive_threshold = spp, True, True, .02
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.volume_bounces, c.transparent_max_bounces = 14, 2, 4, 12, 2, 12
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.blur_glossy = 6, .5
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = .4
    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes.clear()
    n = Nodes(w.node_tree)
    img = bpy.data.images.load(os.path.join(ASSETS, 'hdri', hdri))
    if soften:
        px = np.array(img.pixels[:], 'f4').reshape(img.size[1], img.size[0], 4)      # small capture: smooth away its compression ringing
        f = [np.exp(-2 * (math.pi * soften * np.fft.fftfreq(k)) ** 2) for k in px.shape[:2]]
        for ch in range(3):
            px[..., ch] = np.maximum(np.fft.ifft2(np.fft.fft2(px[..., ch]) * f[0][:, None] * f[1][None]).real, 0)
        img.pixels.foreach_set(px.ravel())
        img.pack()
    v = n('ShaderNodeMapping', Vector=n('ShaderNodeTexCoord', 'Generated'), Rotation=(0, 0, math.radians(turn)))
    col = n('ShaderNodeTexEnvironment', _set={'image': img}, Vector=v)
    col = n.mix(cool, col, n('ShaderNodeMix', 2, _set={'data_type': 'RGBA', 'blend_type': 'MULTIPLY'}, i0=1., i6=col, i7=(.42, .62, 1., 1)))
    bg = n('ShaderNodeBackground', Color=col, Strength=strength)
    o = w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg, o.inputs[0])
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam)
    s.camera = cam
    cam.data.clip_start = .02
    return s


def softbox(name, loc, tgt, sx, sy, power, col=(1, 1, 1)):
    o = area(name, loc, tgt, sx, power, col)
    o.data.shape, o.data.size_y = 'RECTANGLE', sy
    o.visible_camera = False
    return o


def shoot(loc, tgt, lens, fstop, focus=None):
    """f-stop as on a real camera; the scene is ten times life size, so the aperture is scaled to match."""
    aim(loc, tgt, lens, fstop / 10)
    bpy.context.scene.camera.data.dof.focus_distance = (Vector(focus or tgt) - Vector(loc)).length


def glass(name='glass', ior=1.47, tint=(1, 1, 1, 1), rough=0.):
    """Clear refraction for the eye, plain transparency for shadow rays so light reaches the contents without caustic noise."""
    m, n = material(name)
    g = n('ShaderNodeBsdfPrincipled', Base_Color=tint, Roughness=rough, IOR=ior, Transmission_Weight=1.)
    t = n('ShaderNodeBsdfTransparent', Color=(.93, .96, .97, 1))
    n.out(n('ShaderNodeMixShader', i0=n('ShaderNodeLightPath', 'Is Shadow Ray'), i1=g, i2=t))
    return m


def brushed(name, color, rough=.28, axis='ring', coat=0.):
    """Metal with fine machining lines running around the axis ('ring') or turned on a lathe ('face')."""
    m, n = material(name)
    p = n('ShaderNodeSeparateXYZ', Vector=n('ShaderNodeTexCoord', 'Object'))
    x, y, z = p, p.node.outputs[1], p.node.outputs[2]
    r = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'LENGTH'}, i0=n('ShaderNodeCombineXYZ', X=x, Y=y))
    a = n.math('ARCTAN2', y, x)
    line = z if axis == 'ring' else r
    v = n('ShaderNodeCombineXYZ', X=n.math('MULTIPLY', a, .8), Y=n.math('MULTIPLY', line, 240.), Z=n.math('MULTIPLY', line, 90.))
    tex = n('ShaderNodeTexNoise', Vector=v, Scale=1., Detail=3., Roughness=.65)
    ro = n.ramp(tex, .3, .7, rough * .7, rough * 1.35)
    b = n('ShaderNodeBump', Strength=.10, Distance=.004, Height=tex)
    tan = n('ShaderNodeTangent', _set={'direction_type': 'RADIAL', 'axis': 'Z'})
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=lin(color), Metallic=1., Roughness=ro, Anisotropic=.75, Tangent=tan, Normal=b, Coat_Weight=coat))
    return m


class Cloudlet:
    """Many copies of a small mesh as one object, rewritten each frame: rain, snow, spray, condensation."""
    def __init__(self, name, unit, count, material):
        self.v = np.array([p.co for p in unit.vertices], 'f4')
        f = [list(p.vertices) for p in unit.polygons]
        k = len(self.v)
        self.o = add(name, bpy.data.meshes.new(name), material)
        self.o.data.from_pydata(np.zeros((k * count, 3)).tolist(), [], [[i + k * c for i in q] for c in range(count) for q in f])
        self.o.data.materials.clear()
        self.o.data.materials.append(material)
        self.o.data.polygons.foreach_set('use_smooth', [True] * len(self.o.data.polygons))
        self.n = count

    def set(self, pos, scale, rot=None):
        """pos (n,3); scale (n,3); rot (n,3,3) or None. Unused copies shrink to nothing."""
        P = np.zeros((self.n, len(self.v), 3), 'f4')
        m = len(pos)
        if m:
            q = self.v[None] * np.asarray(scale, 'f4')[:, None]
            if rot is not None:
                q = np.einsum('nij,nkj->nki', rot, q)
            P[:m] = q + np.asarray(pos, 'f4')[:, None]
        P[m:] = (0, 0, -5)
        self.o.data.vertices.foreach_set('co', P.ravel())
        self.o.data.update()
        self.o.hide_render = m == 0


def ball(seg=8, rings=6, dent=0., seed=0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1)
    r = random.Random(seed)
    for v in bm.verts:
        v.co *= 1 + r.uniform(-dent, dent)
    me = bpy.data.meshes.new('u')
    bm.to_mesh(me)
    bm.free()
    return me


def fbm(x, y, seed=0, octaves=6, ridged=False):
    """Fractal value noise on arrays."""
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros_like(x), 1., 0.
    for o in range(octaves):
        g = rng.random((64, 64))
        f = 2 ** o
        u, v = x * f + rng.uniform(0, 50), y * f + rng.uniform(0, 50)
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        s = lambda p, q: g[p % 64, q % 64]
        n = (s(i, j) * (1 - a) + s(i + 1, j) * a) * (1 - b) + (s(i, j + 1) * (1 - a) + s(i + 1, j + 1) * a) * b
        if ridged:
            n = 1 - np.abs(2 * n - 1)
        out += amp * n
        tot += amp
        amp *= .5
    return out / tot


# --- the gloved hand ---
FINGERS = {     # knuckle, two joints, tip (hand space: fingers point down, palm faces +y); found on the mesh
    'thumb': [(.19, .06, .25), (.40, .14, .15), (.56, .20, -.14), (.72, .26, -.46)],
    'index': [(.19, -.06, -.54), (.27, -.09, -.81), (.33, -.0, -1.07), (.35, .10, -1.24)],
    'middle': [(-.08, -.07, -.57), (-.06, -.10, -.89), (-.03, .02, -1.15), (.01, .13, -1.39)],
    'ring': [(-.32, -.05, -.54), (-.35, -.07, -.81), (-.32, .04, -1.07), (-.29, .13, -1.27)],
    'little': [(-.50, -.02, -.46), (-.60, -.02, -.64), (-.64, .05, -.83), (-.66, .10, -1.0)]}


def glove(grain_scale=62., relief=.35):
    """The gloved hand on its finger rig. Returns the rig and the visible parts."""
    d = np.load(os.path.join(ASSETS, 'hand.npz'))
    me = bpy.data.meshes.new('hand')
    me.from_pydata(d['v'].tolist(), [], [tuple(int(i) for i in q if i >= 0) for q in d['q']])
    m, n = material('glove')
    p = n('ShaderNodeTexCoord', 'Object')
    grain = n('ShaderNodeTexVoronoi', _set={'feature': 'DISTANCE_TO_EDGE'}, Vector=p, Scale=grain_scale)
    crease = n('ShaderNodeTexNoise', Vector=p, Scale=9., Detail=7., Roughness=.6)
    ht = n.math('ADD', n.ramp(grain, 0., .12), n.math('MULTIPLY', crease, 1.2))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=(.012, .012, .013, 1), Roughness=n.ramp(crease, .3, .7, .36, .52), Normal=n('ShaderNodeBump', Strength=relief, Distance=.006 * 62 / grain_scale, Height=ht), Specular_IOR_Level=.32))
    o = add('hand', me, m)
    ad = bpy.data.armatures.new('rig')
    rig = bpy.data.objects.new('rig', ad)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    root = ad.edit_bones.new('root')
    root.head, root.tail = (0, 0, 2.0), (0, 0, .1)
    for name, pts in FINGERS.items():
        prev = root
        for i in range(3):
            b = ad.edit_bones.new(f'{name}{i}')
            b.head, b.tail = pts[i], pts[i + 1]
            b.parent, b.use_connect = prev, i > 0
            prev = b
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    bpy.ops.object.select_all(action='DESELECT')
    sd = o.modifiers.new('s', 'SUBSURF')
    sd.levels = sd.render_levels = 1
    # sleeve
    cuff = add('cuff', lathe(round_profile([(0, .92), (.36, .92), (.40, .90), (.44, 1.2), (.47, 3.4), (0, 3.4)], [0, .02, .02, .1, .1, 0]), 64), mat('wool', '#0b0d12', .95))
    cuff.scale = (1, .86, 1)
    cuff.parent = rig
    return rig, [o, cuff]


def stone_table():
    m, n = material('stone')
    p = n('ShaderNodeTexCoord', 'Object')
    big, fine = n('ShaderNodeTexNoise', Vector=p, Scale=.9, Detail=9., Roughness=.62), n('ShaderNodeTexNoise', Vector=p, Scale=22., Detail=8., Roughness=.7)
    vein = n.math('ABSOLUTE', n.math('SUBTRACT', n('ShaderNodeTexNoise', Vector=p, Scale=.55, Detail=7., Distortion=1.2), .5))
    col = n.mix(big, (.010, .011, .013, 1), (.040, .041, .044, 1))
    col = n.mix(n.ramp(vein, .012, .0, 0., .45), col, (.22, .21, .20, 1))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=n.ramp(n.math('ADD', big, n.math('MULTIPLY', fine, .3)), .4, .85, .16, .42), Normal=n('ShaderNodeBump', Strength=.12, Distance=.01, Height=fine)))
    bpy.ops.mesh.primitive_plane_add(size=1)
    t = bpy.context.object
    t.scale, t.location = (22, 9, 1), (0, 1.5, 0)
    t.data.materials.append(m)
    return t
