"""Export the full character (all cosmetics as separate nodes) to one GLB."""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
from zibo_model import *
build(); show(); pose()
for o in bpy.data.objects:
    o.hide_render = False
    if o.type != 'MESH': continue
    n = len(o.data.polygons); t = 9000 if o.name == 'skin_head' else 2600 if 'arm' in o.name and 'skin' in o.name else 5200 if 'shell' in o.name or 'cape' in o.name else 1100
    if n > t and o.name[:4] not in ('eyeb', 'iris', 'pupi'): m = o.modifiers.new('d', 'DECIMATE'); m.ratio = t / n
bpy.ops.export_scene.gltf(filepath=sys.argv[-1], export_format='GLB', export_apply=True, export_yup=True, export_animations=False, export_texcoords=False, export_materials='EXPORT')
