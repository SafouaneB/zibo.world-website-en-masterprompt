"""No. 001 UNDO: a button that takes back the last five seconds."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import *

SECONDS = 13.0
SMASH, CLICK, WHOLE, CLICK2 = .75, 3.6, 5.6, 11.7     # beats in film time (s); mirrored in concepts/undo.json
FALL, SIM = 14, 64                                    # simulated frames before and after impact
G = 9.81
MX, BX = -.62, .72                                    # mug and button x
shards, track, intact, cap = [], [], None, None


def mug_bm():
    p = round_profile([(0, 0), (.36, 0), (.42, .06), (.42, .92), (.36, .92), (.36, .1), (0, .1)], [0, .05, .05, .028, .028, .08, 0])
    me = lathe(p, 72)
    bm = bmesh.new()
    bm.from_mesh(me)
    h = [(-.40 - .27 * math.sin(a), 0, .47 + .26 * math.cos(a)) for a in [math.pi * k / 18 for k in range(19)]]
    t = tube(h, .05)
    tm = bpy.data.meshes.new('t')
    t.to_mesh(tm)
    bm.from_mesh(tm)
    return bm


def shard_mesh(src, pts, i, mats):
    """Voronoi cell i of the mug: cut by the bisecting plane to every other seed and cap each cut."""
    bm = src.copy()
    for j, q in enumerate(pts):
        if i == j or not bm.faces:
            continue
        r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(pts[i] + q) / 2, plane_no=q - pts[i], clear_outer=True)
        cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
        if cut:
            new = bmesh.ops.triangle_fill(bm, edges=cut, use_beauty=True)['geom']
            for f in new:
                if isinstance(f, bmesh.types.BMFace):
                    f.material_index = 1
    if len(bm.verts) < 8:
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=-c)
    me = bpy.data.meshes.new('shard')
    bm.to_mesh(me)
    bm.free()
    o = add('shard', me, *mats)
    for poly in me.polygons:
        poly.use_smooth = poly.material_index == 0
    return o, c


def build(spp, scale):
    global intact, cap
    s = studio('#F29BB8', spp, scale)
    glaze, raw = mat('glaze', '#FFC61A', .18, coat=.6), mat('raw', '#FFF6E8', .8)
    src = mug_bm()
    me = bpy.data.meshes.new('mug')
    src.to_mesh(me)
    intact = add('mug', me, glaze)
    # the device
    base = round_profile([(0, 0), (.56, 0), (.56, .26), (.40, .30), (.40, .24), (0, .24)], [0, .04, .09, .02, .01, 0])
    b = add('base', lathe(base), mat('shell', '#FBF7F2', .3, coat=.3))
    b.location = (BX, -.25, 0)
    capm = round_profile([(0, .16), (.375, .16), (.375, .40), (.22, .47), (0, .485)], [0, .01, .09, .14, 0], 10)
    cap = add('cap', lathe(capm), mat('cap', '#1F3BFF', .22, coat=.8))
    cap.location = (BX, -.25, 0)
    # raised rewind arrow, so the button reads without text: two triangles
    bm = bmesh.new()
    for x0 in (-.17, .0):
        tri = [(x0, 0), (x0 + .16, .115), (x0 + .16, -.115)]
        lo, hi = [bm.verts.new((x, y, .44)) for x, y in tri], [bm.verts.new((x, y, .497)) for x, y in tri]
        bm.faces.new(hi)
        for k in range(3):
            bm.faces.new([lo[k], lo[(k + 1) % 3], hi[(k + 1) % 3], hi[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    im = bpy.data.meshes.new('icon')
    bm.to_mesh(im)
    ic = add('icon', im, mat('icon', '#FFFFFF', .4), smooth_faces=False)
    ic.parent = cap
    # fracture, then one rigid-body simulation that every shot replays forwards or backwards
    rnd = random.Random(7)
    pts = []
    for _ in range(34):
        a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(.30, .42)
        pts.append(Vector((r * math.cos(a), r * math.sin(a), rnd.uniform(0, .92) ** 1.15)))
    pts += [Vector((-.62, 0, .68)), Vector((-.66, 0, .42)), Vector((.05, .02, .03)), Vector((-.15, -.12, .03))]
    tilt = Matrix.Translation((MX, 0, 0)) @ Matrix.Rotation(math.radians(24), 4, 'Y') @ Matrix.Rotation(math.radians(-14), 4, 'X')
    low = min((tilt @ v.co).z for v in src.verts)
    s.frame_start, s.frame_end = 1, FALL + SIM
    bpy.ops.rigidbody.world_add()
    s.rigidbody_world.point_cache.frame_end = FALL + SIM
    s.rigidbody_world.substeps_per_frame = 20
    s.rigidbody_world.solver_iterations = 30

    def body(o, **k):
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.rigidbody.object_add()
        for a, v in k.items():
            setattr(o.rigid_body, a, v)
        o.select_set(False)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -.5))
    floor = bpy.context.object
    floor.scale = (40, 40, 1)
    body(floor, type='PASSIVE', friction=.7, restitution=.25)
    body(b, type='PASSIVE', collision_shape='CONVEX_HULL')
    for i in range(len(pts)):
        r = shard_mesh(src, pts, i, (glaze, raw))
        if not r:
            continue
        o, c = r
        shards.append((o, c))
        body(o, collision_shape='CONVEX_HULL', mass=.05, friction=.65, restitution=.22, linear_damping=.12, angular_damping=.25, use_margin=True, collision_margin=.001)
        for f in range(1, FALL + 1):   # driven fall, then handed over to physics with its speed intact
            h = .5 * G * ((FALL - f) / FPS) ** 2 + .5 * (FALL - f) / FPS
            o.matrix_world = Matrix.Translation((0, 0, h - low + .004)) @ tilt @ Matrix.Translation(c)
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_euler', frame=f)
        o.rigid_body.kinematic = True
        o.rigid_body.keyframe_insert('kinematic', frame=FALL - 1)
        o.rigid_body.kinematic = False
        o.rigid_body.keyframe_insert('kinematic', frame=FALL)
    dg = bpy.context.evaluated_depsgraph_get
    for f in range(1, FALL + SIM + 1):
        s.frame_set(f)
        track.append([o.evaluated_get(dg()).matrix_world.copy() for o, _ in shards])
    bpy.ops.rigidbody.world_remove()
    for o, _ in shards:
        o.animation_data_clear()
        o.rotation_mode = 'QUATERNION'
    bpy.data.objects.remove(floor)


def sim_time(t):
    """Film time to simulation frame: fall, smash with a short slow-motion, hold, rewind, stand, rewind to the start."""
    if t < SMASH:
        return FALL * t / SMASH
    if t < CLICK + .12:
        d = t - SMASH
        return FALL + (d * FPS * .45 if d < .7 else .7 * FPS * .45 + (d - .7) * FPS)
    k = smooth(CLICK + .12, WHOLE - .5, t)
    top = FALL + .315 * FPS + (CLICK + .12 - SMASH - .7) * FPS
    return top + (FALL * .72 - top) * k


def place(x):
    x = min(max(x, 0), FALL + SIM - 1)
    i = min(int(x), FALL + SIM - 2)
    k = x - i
    for n, (o, c) in enumerate(shards):
        a, b = track[i][n], track[i + 1][n]
        o.location = a.translation.lerp(b.translation, k)
        o.rotation_quaternion = a.to_quaternion().slerp(b.to_quaternion(), k)
    return track[0][0] if x < 1 else None


def frame(t):
    x = sim_time(t)
    whole = x <= FALL - 1.2
    intact.hide_render = not whole
    for o, _ in shards:
        o.hide_render = whole
    place(x)
    if whole:   # recover the mug's own transform from one shard
        o, c = shards[0]
        m = Matrix.Translation(o.location) @ o.rotation_quaternion.to_matrix().to_4x4() @ Matrix.Translation(-c)
        if t > CLICK:
            loc, q, _ = m.decompose()
            k = smooth(WHOLE - .75, WHOLE, t)
            k2 = smooth(CLICK2 + .1, SECONDS, t) ** 1.4
            top = track[0][0] @ Matrix.Translation(-c)
            rest = Matrix.Rotation(math.radians(-28) + (t - WHOLE) * .10, 4, 'Z')
            loc = loc.lerp(Vector((MX, 0, .0)), k).lerp(top.translation, k2)
            q = q.slerp(rest.to_quaternion(), k).slerp(top.to_quaternion(), k2)
            m = Matrix.Translation(loc) @ q.to_matrix().to_4x4()
        intact.matrix_world = m
    press = sum(smooth(c - .1, c, t) * (1 - smooth(c + .12, c + .45, t)) for c in (CLICK, CLICK2))
    cap.location.z = -.075 * press
    # camera: wide smash, push to the button, back out for the rewind, slow drift, return to the first frame
    A = ((.1, -7.2, 2.3), (.05, 0, .95))
    B = ((1.0, -4.2, 2.3), (.60, -.2, .55))
    C = ((.9, -7.0, 2.6), (.05, 0, .75))
    D = ((-.6, -6.8, 2.2), (.05, 0, .72))
    k1, k2, k3, k4 = smooth(1.9, 3.4, t), smooth(3.75, 5.2, t), smooth(5.2, 11, t), smooth(11.5, 12.9, t)
    loc, tgt = (mix(mix(mix(mix(A[i], B[i], k1), C[i], k2), D[i], k3), A[i], k4) for i in (0, 1))
    shake = .05 * math.exp(-(t - SMASH) * 9) if t >= SMASH else 0
    loc = (loc[0], loc[1], loc[2] + shake * math.sin((t - SMASH) * 75))
    aim(loc, tgt, 50)


if __name__ == '__main__':
    run(build, frame, SECONDS)
