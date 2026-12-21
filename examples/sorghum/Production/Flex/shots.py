# Camera blocking. Everything here acts on the open Blender copy only.
if kind.startswith("G"):
 s=D.scenes.new('Native portraits')
 win.scene=s
 s.world=full.world
 # Link the original outer row and shoot through the uncongested side.
 prefix=kind+'_R1_P01'
 for o in full.objects:
  if o.name.startswith(prefix) or o.name=='Afternoon sun':
   s.collection.objects.link(o)
 s.frame_set(start)
 bpy.context.view_layer.update()
 plant=next(o for o in s.objects if o.get('class')=='sorghum')
 heads=sorted([o for o in s.objects if o.parent==plant and o.get('organ')=='panicle'],key=lambda o:o['tier'])
 assert len(heads)==4
 v=[]
 for o in heads:
  a=np.empty(3*len(o.data.vertices),'f');o.data.vertices.foreach_get('co',a)
  m=np.array(o.matrix_world);v.append(a.reshape(-1,3)@m[:3,:3].T+m[:3,3])
 xyz=np.vstack(v)
 center=Vector((xyz.min(0)+xyz.max(0))/2)
 direction=heads[-1].matrix_world.translation-heads[0].matrix_world.translation
 angle=math.atan2(direction.y,direction.x)
 cam=D.objects.new('Portrait',D.cameras.new('Portrait'));s.collection.objects.link(cam)
 cam.data.clip_start=.01
 cam.data.type='ORTHO'
 # Fit the real grain envelope at both endpoints of the orbit.
 maxsize=0
 for a in [angle-.32,angle,angle+.32]:
  eye=center+Vector((math.sin(a),-math.cos(a),.38))*1.8
  camera(eye,center,65)
  local=(xyz-np.array(center))@np.array(cam.rotation_euler.to_matrix())
  maxsize=max(maxsize,np.abs(local[:,0]).max()*2,np.abs(local[:,1]).max()*2*16/9)
 cam.data.ortho_scale=maxsize*1.30
 for f in range(start,start+count):
  a=angle-.32*math.cos(math.pi*(f-start)/(count-1))
  eye=center+Vector((math.sin(a),-math.cos(a),.38))*1.8
  move(f,eye,center,65)
 info('target',plant.name,len(xyz),center[:],cam.data.ortho_scale)
elif kind in ['plot','neighbors','fleet']:
 s=main
 cam=D.objects.new('Lane',D.cameras.new('Lane'));s.collection.objects.link(cam)
 if kind=='plot':
  move(1,(.42,-9.7,7.8),(0,-5.3,1.18),39)
  move(74,(0,-9.1,7.5),(0,-5.3,1.18),39)
 if kind=='neighbors':
  move(1,(-2.57,-7.17,2.93),(-1.2,-5.87,2.26),43)
  move(74,(-2.65,-6.92,2.85),(-1.2,-5.65,2.26),43)
 if kind=='fleet':
  # Directly link adjoining genotype objects from the full field scene.
  for o in full.objects:
   if o.name.startswith(('G05_','G07_')) and o.name not in s.objects:s.collection.objects.link(o)
  # Collection instances inherit the original track and animated wheels.
  coll=D.collections['Rover | central pass']
  for dx in (-4.42,4.42):
   inst=D.objects.new('Adjacent rover',None)
   inst.instance_type='COLLECTION';inst.instance_collection=coll
   inst.location.x=dx;s.collection.objects.link(inst)
  move(1,(1.1,-13.25,5.5),(0,-6.55,.5),25)
  move(97,(.25,-11.7,7),(0,-5.18,.5),26)
elif kind in ['day','cloud','low']:
 s=main;cam=s.objects['Rover | onboard RGB']
 s.render.engine='BLENDER_EEVEE'
 s.eevee.taa_samples=1
 sun=s.objects['Afternoon sun']
 tree=s.world.node_tree
 bg=tree.nodes['Background'];sky=tree.nodes['Sky Texture']
 if kind=='cloud':
  for link in list(bg.inputs[0].links):tree.links.remove(link)
  bg.inputs[0].default_value=(.76,.85,1,1);bg.inputs[1].default_value=.85
  sun.data.energy=0
 else:
  low=kind=='low'
  sky.sun_elevation=math.radians(12 if low else 51)
  sky.sun_rotation=math.radians(34)
  bg.inputs[1].default_value=.14
  sun.data.energy=5 if low else 4.3
  sun.data.color=(1,.56,.28) if low else (1,.893,.737)
  if low:sun.rotation_euler=Vector((.9,-.45,-.214)).to_track_quat('-Z','Y').to_euler()
elif kind=='macro':
 s=main
 cam=next(o for o in s.objects if o.type=='CAMERA' and 'grain and branches' in o.name)
 s.render.engine='BLENDER_EEVEE'
 s.eevee.taa_samples=1
elif kind=='opening':
 s=main
 cam=next(o for o in s.objects if o.type=='CAMERA' and 'grain and branches' in o.name)
 for f,lens in [(1,145),(108,87)]:
  cam.data.lens=lens;cam.data.keyframe_insert('lens',frame=f)
 cam.data.dof.aperture_fstop=11
