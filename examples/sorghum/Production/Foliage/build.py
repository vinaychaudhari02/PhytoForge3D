from pathlib import Path
import bpy
base=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base.parents[1]/'Rover/Contact/Sorghum rover.blend'),load_ui=False,use_scripts=False)
exec((base/'organs.py').read_text())
s=next(s for s in D.scenes if s.name.startswith('01'))
s.camera=s.objects['Rover | onboard RGB']
s.frame_set(40)
s.render.engine='BLENDER_EEVEE'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(base/'Sorghum foliage.blend'),compress=True)
