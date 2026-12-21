"""Executed by Blender only. Pack procedural materials, motion and camera."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

path, output, render = sys.argv[sys.argv.index("--") + 1 :]
data = json.loads(Path(path).read_text())
out = Path(output)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.render.fps = 24
scene.frame_end = len(data["motion"])
cloud = []
for name, m in data["organs"].items():
    rest, *gust = m["poses"]
    cloud.extend(rest)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(rest, [], m["faces"])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*m["color"], 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bs = nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = 0.59
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 42
    ramp = nodes.new("ShaderNodeValToRGB")
    for e, k in zip(ramp.color_ramp.elements, (0.52, 1.32)):
        e.color = (*(c * k for c in m["color"]), 1)
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs[0], bs.inputs["Base Color"])
    mesh.materials.append(mat)
    obj.shape_key_add(name="Rest")
    for sign, coords in zip([1, -1], gust):
        key = obj.shape_key_add(name="Gust " + str(sign))
        key.data.foreach_set("co", [x for v in coords for x in v])
        for frame, value in enumerate(data["motion"], 1):
            key.value = max(0, min(1, sign * value))
            key.keyframe_insert(data_path="value", frame=frame)
scene.frame_set(1)
world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.80, 0.88, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.52


def aim(obj, point):
    obj.rotation_euler = (point - obj.location).to_track_quat("-Z", "Y").to_euler()


nodes = world.node_tree.nodes
links = world.node_tree.links
lightpath = nodes.new("ShaderNodeLightPath")
mix = nodes.new("ShaderNodeMixRGB")
mix.inputs[1].default_value = (0.82, 0.87, 1, 1)
mix.inputs[2].default_value = (0.027, 0.058, 0.065, 1)
links.new(lightpath.outputs["Is Camera Ray"], mix.inputs[0])
links.new(mix.outputs[0], nodes["Background"].inputs[0])
cam = bpy.data.cameras.new("Plant portrait")
cam.type = "ORTHO"
camera = bpy.data.objects.new("Portrait", cam)
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (6, -7, 3.1)
aim(camera, Vector((0, 0, 0)))
rotation = camera.rotation_euler.to_matrix()
pts = [rotation.transposed() @ Vector(v) for v in cloud]
low = Vector([min(v[i] for v in pts) for i in range(3)])
high = Vector([max(v[i] for v in pts) for i in range(3)])
cam.ortho_scale = max((high - low).x * 1.25, (high - low).y) * 1.25
camera.location = rotation @ ((low + high) * 0.5 + Vector((0, 0, 3 * cam.ortho_scale)))
cam.clip_end = 2000
cam.clip_start = 0.001
for loc, power in [((3, -4, 6), 3.2), ((-4, 2, 3), 2.3)]:
    light = bpy.data.lights.new("Sun", "SUN")
    light.energy = power
    light.angle = 0.3
    ob = bpy.data.objects.new("Sun", light)
    scene.collection.objects.link(ob)
    ob.location = loc
    aim(ob, Vector((0, 0, 0)))
scene.render.engine = "CYCLES"
scene.cycles.samples = 10
scene.cycles.use_denoising = True
scene.render.resolution_x = 800
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.filepath = "//preview.png"
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_perspective = "CAMERA"
        area.spaces.active.shading.color_type = "MATERIAL"
        area.spaces.active.overlay.show_overlays = False
bpy.ops.wm.save_as_mainfile(filepath=str(out / "plant.blend"), compress=True)
if int(render):
    bpy.ops.render.render(write_still=True)
