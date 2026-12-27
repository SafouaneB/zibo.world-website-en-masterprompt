import bpy, math
from mathutils import Vector
def setup(w, h, spp=48, transparent=True):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = spp; c.use_denoising = True; c.max_bounces = 6; c.use_adaptive_sampling = True
    s.render.resolution_x = w; s.render.resolution_y = h; s.render.film_transparent = transparent; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'; return s
def area(name, loc, tgt, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.size = size; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def world(col, st):
    w = bpy.context.scene.world or bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = st
def cam(loc, tgt, lens, dof=None, f=4):
    s = bpy.context.scene; c = s.camera
    if not c: c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(c); s.camera = c
    c.location = loc; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens; c.data.dof.use_dof = bool(dof)
    if dof: c.data.dof.focus_distance = dof; c.data.dof.aperture_fstop = f
    return c
def studio():
    world((.05, .09, .16), .8); area('key', (-2.2, -3., 3.4), (0, 0, 1.2), 1.6, 190, (1, .93, .84)); area('fill', (2.8, -2.4, 1.2), (0, 0, 1.1), 2.5, 45, (.6, .8, 1)); area('rim', (2.0, 2.4, 2.8), (0, 0, 1.3), 1.2, 210, (.55, .8, 1)); area('rim2', (-2.4, 2.0, 1.4), (0, 0, 1.1), 1., 110, (1, .6, .3))
def render(path): bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
