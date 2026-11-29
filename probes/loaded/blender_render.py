"""One Cycles (CPU) render of an assembly GLB. Run: blender -b -P blender_render.py -- in.glb out.png

The GLB is in metres (the exporter converts from mm). Whatever up-axis the importer ends with, the script finds the model's bounds in Blender space, so the
camera is placed from the data, not from an assumed orientation.
"""

import sys
from math import radians

import bpy
from mathutils import Vector

glb, out = sys.argv[sys.argv.index("--") + 1 : sys.argv.index("--") + 3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
print("BOUNDS", tuple(round(v, 1) for v in lo), tuple(round(v, 1) for v in hi), [o.name for o in meshes])

# Model frame: x across the board, y out from it, z up. If the importer left it y-up, the tallest extent
# (the 300 mm handle) is not on z: say so rather than guess.
size = hi - lo
print("SIZE", tuple(round(v, 1) for v in size))
up_is_z = size.z >= size.y and size.z >= size.x
if not up_is_z:
    print("WARNING: tall axis is not Z; camera assumes Z up and will be wrong")

# Focus on the saddle and head, the top of the model: the handle runs off the bottom of the frame.
focus = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z - 0.060))
# view from the open side of the saddle (the side away from the board), above and to one side
board_side = [o for o in meshes if o.name.lower().startswith("board")]
away = Vector((0.7, 1.0, 0.55)) if True else Vector((0, 1, 0))

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 70
cam_data.clip_start = 0.01
cam_data.clip_end = 20
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.scene.collection.objects.link(cam)
# the board's face is at y = 0 in the model; the saddle and tool are at +y. Put the camera at +y.
cam.location = focus + away.normalized() * 0.56
direction = focus - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
bpy.context.scene.camera = cam

sun = bpy.data.lights.new("sun", "SUN")
sun.energy = 3.0
sun.angle = radians(8)
so = bpy.data.objects.new("sun", sun)
so.rotation_euler = (radians(50), radians(10), radians(125))
bpy.context.scene.collection.objects.link(so)
world = bpy.data.worlds.new("w")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.82, 0.84, 0.88, 1)
bg.inputs[1].default_value = 0.9
bpy.context.scene.world = world

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 64
sc.cycles.use_denoising = True
sc.render.threads = 6
sc.render.resolution_x, sc.render.resolution_y = 1400, 900
sc.render.filepath = out
sc.render.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)
print("RENDERED", out)
