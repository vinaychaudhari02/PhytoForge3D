import bpy
from pathlib import Path
base=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base.parent/'Anatomy/Sorghum revised.blend'),load_ui=False,use_scripts=False)
D=bpy.data
s=next(i for i in D.scenes if i.name.startswith('01'))
bpy.context.window.scene=s
s.camera=s.objects['Rover | onboard RGB']
s.frame_set(60)
import math,numpy as np
# Increase render detail while leaving the interactive preview manageable.
tex=D.textures.new('Margin flutter',type='CLOUDS')
tex.noise_scale=.063;tex.noise_depth=1
for o in s.objects:
 if o.get('class') not in ('sorghum','tiller'):continue
 n=len(o.data.vertices)
 main=n==4561
 start,r,c=(2031,23,7) if main else (n-715,13,5)
 for mod in o.modifiers:
  if mod.type=='SUBSURF':mod.render_levels=2
 group=o.vertex_groups.new(name='Free leaf margins')
 for row in range(1,r-1):
  ids=[start+(j*r+row)*c+i for j in range(11) for i in (0,c-1)]
  group.add(ids,math.sin(math.pi*row/(r-1))**.65,'REPLACE')
 mod=o.modifiers.new('Blade edge relief','DISPLACE')
 mod.texture=tex;mod.texture_coords='UV';mod.uv_layer='st'
 mod.vertex_group=group.name;mod.strength=.010 if main else .004
 mod.show_viewport=False
print('plants ready',flush=True)
for key in ['Culm','Blades','White rib','Tan rib']:
 tree=D.materials[key].node_tree
 bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
 def node(kind,x,y):
  a=tree.nodes.new('ShaderNode'+kind);a.location=(x,y);return a
 def put(inp,val):
  if hasattr(val,'node'):tree.links.new(val,inp)
  else:inp.default_value=val
 def calc(op,a,b,x,y):
  n=node('Math',x,y);n.operation=op;put(n.inputs[0],a);put(n.inputs[1],b);return n.outputs[0]
 def blend(f,a,b,x,y,op='MIX'):
  n=node('MixRGB',x,y);n.blend_type=op
  for i,v in enumerate([f,a,b]):put(n.inputs[i],v)
  return n.outputs[0]
 def noise(coord,scale,y):
  n=node('VectorMath',-2800,y);n.operation='MULTIPLY';put(n.inputs[0],coord);put(n.inputs[1],scale)
  a=node('TexNoise',-2580,y);put(a.inputs[0],n.outputs[0]);a.inputs['Scale'].default_value=1;a.inputs['Detail'].default_value=2
  return a.outputs[0]
 def remap(v,lo,hi,x,y):
  a=node('MapRange',x,y);put(a.inputs[0],v);a.inputs[1].default_value=lo;a.inputs[2].default_value=hi
  return a.outputs[0]
 flow=node('Attribute',-3290,-1050);flow.attribute_name='OrganFlow'
 coord=flow.outputs['Vector']
 sep=node('SeparateXYZ',-3050,-1320);put(sep.inputs[0],coord)
 old=bs.inputs['Base Color'].links[0].from_socket
 if key=='Culm':
  uv=node('TexCoord',-3280,-450).outputs['UV']
  fiber=noise(uv,(520,4,1),-500)
  pores=noise(uv,(720,178,1),-920)
  bloom=noise(uv,(30,5,1),-1350)
  col=blend(.38,old,blend(bloom,(.043,.089,.021,1),(.27,.38,.145,1),-2100,-1300),-1800,-1200)
  col=blend(.74,col,blend(remap(fiber,.29,.71,-2220,-460),(.54,.63,.46,1),(1.34,1.28,1.18,1),-1940,-460),-1500,-840,'MULTIPLY')
  col=blend(remap(pores,.7,.9,-1800,-1500),col,(.26,.21,.087,1),-1200,-1020)
  grain=noise(uv,(1400,940,3),-1820)
  mottled=blend(remap(grain,.3,.69,-2010,-1920),(.60,.64,.53,1),(1.31,1.33,1.25,1),-1670,-1920)
  col=blend(.56,col,mottled,-860,-1250,'MULTIPLY')
  height=blend(.53,fiber,grain,-1330,-400);strength=.36
  bs.inputs['Roughness'].default_value=.54
 elif key=='Blades':
  fiber=noise(coord,(102,7,1),-480)
  patch=noise(coord,(5,22,2),-900)
  speck=noise(coord,(64,460,5),-1350)
  # Small parallel vascular ridges, with fine variation in spacing.
  phase=calc('ADD',calc('MULTIPLY',sep.outputs[0],99,-2240,-1900),calc('MULTIPLY',fiber,.85,-2240,-1680),-2030,-1840)
  vein=remap(calc('SINE',phase,0,-1800,-1820),.69,.997,-1550,-1800)
  col=blend(.24,old,blend(patch,(.017,.064,.009,1),(.20,.296,.044,1),-2020,-950),-1740,-860)
  col=blend(.56,col,blend(remap(fiber,.25,.75,-2220,-530),(.45,.66,.38,1),(1.32,1.22,1.14,1),-1930,-510),-1440,-820,'MULTIPLY')
  col=blend(calc('MULTIPLY',vein,.23,-1340,-1660),col,(.26,.36,.09,1),-1130,-920)
  spots=remap(calc('ADD',patch,speck,-1990,-1310),1.35,1.62,-1700,-1330)
  col=blend(spots,col,(.265,.16,.034,1),-910,-1100)
  cells=noise(coord,(372,2740,8),-2220)
  grain=blend(remap(cells,.31,.67,-2150,-2270),(.58,.67,.46,1),(1.35,1.29,1.17,1),-1850,-2270)
  col=blend(.58,col,grain,-820,-2160,'MULTIPLY')
  col=blend(calc('MULTIPLY',remap(speck,.635,.87,-1430,-2510),.28,-1180,-2450),col,(.33,.34,.078,1),-510,-2070)
  height=blend(.39,vein,cells,-1050,-1540);strength=.31
  for a in tree.nodes:
   if a.type=='MIX_SHADER':a.inputs[0].default_value=.32
   if a.type=='BSDF_TRANSLUCENT':put(a.inputs[0],col)
  bs.inputs['Roughness'].default_value=.49
 else:
  height=noise(coord,(119,34,1),-650);strength=.15
  col=blend(.28,old,(.15,.214,.061,1),-1340,-650)
 put(bs.inputs['Base Color'],col)
 bump=node('Bump',-570,-820);bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=.00016
 put(bump.inputs['Height'],height)
 put(bs.inputs['Normal'],bump.outputs[0])
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=48
s.render.resolution_percentage=100;s.render.resolution_x=3840;s.render.resolution_y=2160
s.render.image_settings.file_format='PNG'
s.objects['Afternoon sun'].data.angle=.042
s.objects['Afternoon sun'].data.use_shadow_jitter=True
s.camera.data.dof.use_dof=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(base/'Sorghum 4K.blend'),compress=True)
