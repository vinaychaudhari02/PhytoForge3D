import bpy,gpu,time,numpy as np,traceback,sys,math,os
from mathutils import Vector,Matrix
from pathlib import Path
base=Path(__file__).resolve().parent
import csv
j=int(sys.argv[-1])
row=list(csv.DictReader(open(base/'plan.csv')))[j]
tag=row['source']
kind=dict(trial='plot',canopy='neighbors',drive='follow').get(tag,tag)
start=int(row['start']);count=int(row['count'])
info=print
bpy.ops.wm.open_mainfile(filepath=str(base/'Sorghum flex.blend'),load_ui=False,use_scripts=False)
D=bpy.data
main,full=[next(sc for sc in D.scenes if sc.name.startswith(n)) for n in ('01','02')]
win=bpy.context.window_manager.windows[0]
def camera(pos,target,lens):
 cam.location=Vector(pos)
 cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=lens
 cam.data.clip_end=300
def move(f,pos,target,lens):
 prev=cam.rotation_euler.copy()
 camera(pos,target,lens)
 if f>start:cam.rotation_euler.make_compatible(prev)
 cam.keyframe_insert('location',frame=f)
 cam.keyframe_insert('rotation_euler',frame=f)
s=main
if kind in ['wide','out']:
 s=full
 cam=s.objects['01    Field overview'].copy()
 cam.data=cam.data.copy()
 s.collection.objects.link(cam)
 cam.data.type='PERSP';cam.data.sensor_width=36;cam.data.sensor_fit='HORIZONTAL'
 cam.data.dof.use_dof=False
 if kind=='wide':
  move(1,(6,-43,42),(0,0,.4),35)
  move(110,(2,-40,38),(0,0,.4),35)
 else:
  move(1,(31,-19,15),(4,-1,.6),32)
  move(145,(37,-25,19),(2,-1,.6),32)
elif kind=='eyes':cam=s.objects['Rover | right upper']
else:cam=s.objects['Rover | follow']
exec((base/'shots.py').read_text())
if not kind.startswith('G'):exec((base/'instances.py').read_text())
if kind in ['cloud','low']:
 cam=D.objects.new('Field camera',D.cameras.new('Field camera'));s.collection.objects.link(cam)
 if kind=='cloud':
  move(33,(-2.59,-7.35,1.02),(-1.13,-6.03,1.08),40)
  move(80,(-2.57,-6.68,1.08),(-1.12,-5.36,1.18),40)
 else:
  move(33,(2.72,-6.18,1.86),(1.14,-5.76,2.14),39)
  move(80,(2.64,-5.56,1.98),(1.14,-5.29,2.18),39)
win.scene=s
s.camera=cam
s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.render.fps=24;s.render.fps_base=1
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=8
s.frame_start=start;s.frame_end=start+count-1
s.render.filepath=str(base/'frames'/str(j)/'f')
s.render.use_overwrite=False
if kind.startswith('G') or kind in ['wide','out']:
 s.render.engine='BLENDER_WORKBENCH'
 sh=s.display.shading
 sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL'
 sh.show_cavity=True;sh.cavity_type='WORLD';sh.cavity_valley_factor=1.4
 sh.show_object_outline=False;sh.show_shadows=False;sh.show_specular_highlight=True
 s.display.render_aa='FXAA'
 if kind.startswith('G'):
  s.world=bpy.data.worlds.new('Portrait backdrop');s.world.color=(.012,.021,.018)
 else:
  s.render.use_simplify=True;s.render.simplify_subdivision_render=0
else:
 s.render.engine='BLENDER_EEVEE'
 s.eevee.taa_render_samples=16
 if kind=='day':
  optics=cam.data.dof;optics.use_dof=True;optics.focus_object=None
  optics.focus_distance=.34;optics.aperture_fstop=13
 if kind=='fleet':
  s.render.use_simplify=True;s.render.simplify_subdivision_render=1
s.frame_set(start)
print('take',j,kind,s.render.engine,start,count,len(s.objects),flush=True)
bpy.ops.render.render(animation=True,scene=s.name)
