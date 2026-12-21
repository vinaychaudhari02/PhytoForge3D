import bpy,numpy as np,hashlib
D=bpy.data
def fingerprint():
 out={}
 for m in D.meshes:
  if m.get('kernel_count') is not None:
   a=np.empty(len(m.vertices)*3,'f')
   m.vertices.foreach_get('co',a)
   out[m.name]=hashlib.sha256(a.tobytes()).hexdigest()
 return out
before=fingerprint()
assert len(before)==132
seen=set()
for o in D.objects:
 if o.get('class') not in ('sorghum','tiller'):continue
 m=o.data
 if len(m.vertices) not in (4561,1353,1421):continue
 if o.name.startswith('G06_'):
  for mod in o.modifiers:
   if mod.type=='SUBSURF':mod.levels=1
 if m in seen:continue
 seen.add(m)
 n=len(m.vertices);mainplant=n==4561
 startblade,rows,cols=(2031,23,7) if mainplant else (n-715,13,5)
 xyz=np.empty(n*3,'f');m.vertices.foreach_get('co',xyz);xyz=xyz.reshape(-1,3)
 coords=np.zeros((n,3),'f')
 j,t,u=np.mgrid[0:11,0:1:complex(rows),-1:1:complex(cols)]
 end=startblade+j.size
 # Follow leaf coordinates even when a blade flexes in the contact animation.
 coords[startblade:end]=np.stack([u,t,j],-1).reshape(-1,3)
 levels=xyz[startblade:end].reshape(11,rows,cols,3)[:,0,cols//2,2]
 z=xyz[:startblade,2]
 dz=z[:,None]-levels[None,:]
 nearest=dz[np.arange(len(z)),np.abs(dz).argmin(1)]
 ring=np.exp(-((nearest+.004)/.009)**2)
 sheath=np.exp(-((nearest+.024)/.035)**2)
 coords[:startblade,:2]=xyz[:startblade,:2]*29
 coords[:startblade,2]=z*1.8
 joint=np.zeros(n,'f');joint[:startblade]=np.maximum(.72*sheath,ring)*(z>.055)
 if mainplant:
  j,t,u=np.mgrid[0:11,0:1:23j,-1:1:3j]
  coords[end:]=np.stack([u*.06,t,j],-1).reshape(-1,3)
 for key,values,typ,attr in [('OrganFlow',coords,'FLOAT_VECTOR','vector'),('NodeBand',joint,'FLOAT','value')]:
  m.attributes.new(key,typ,'POINT').data.foreach_set(attr,values.ravel())
 m.update()
print('meshes',len(seen),flush=True)
for key in ('Culm','Blades','White rib','Tan rib'):
 mat=D.materials[key];tree=mat.node_tree
 bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
 link=tree.links.new
 def new(kind,x,y):
  a=tree.nodes.new('ShaderNode'+kind);a.location=(x,y);return a
 def attribute(name,y):
  a=new('Attribute',-2400,y);a.attribute_name=name;return a
 flow=attribute('OrganFlow',1350)
 def noise(scale,y):
  v=new('VectorMath',-2150,y);v.operation='MULTIPLY';v.inputs[1].default_value=scale;link(flow.outputs['Vector'],v.inputs[0])
  a=new('TexNoise',-1940,y);a.inputs['Scale'].default_value=1;a.inputs['Detail'].default_value=2.6
  link(v.outputs[0],a.inputs[0]);return a.outputs['Fac']
 def ramp(signal,lo,hi,x,y):
  a=new('ValToRGB',x,y);link(signal,a.inputs[0])
  for el,col,pos in zip(a.color_ramp.elements,[lo,hi],[.23,.78]):el.position=pos;el.color=(*col,1)
  return a.outputs[0]
 def mix(f,a,b,x,y,op='MIX'):
  n=new('MixRGB',x,y);n.blend_type=op
  for i,v in enumerate([f,a,b]):
   if hasattr(v,'node'):link(v,n.inputs[i])
   else:n.inputs[i].default_value=v
  return n.outputs[0]
 bc=bs.inputs['Base Color']
 source=bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)
 bs.inputs['Roughness'].default_value=.55
 if key=='Culm':
  grains=noise((28,28,4),1100)
  ground=ramp(noise((5,5,5),1550),(.048,.095,.027),(.245,.327,.098),-1600,1550)
  col=mix(.63,source,ground,-1250,1300)
  col=mix(.45,col,ramp(grains,(.48,.53,.44),(1.15,1.12,.93),-1610,1110),-1020,1200,'MULTIPLY')
  col=mix(attribute('NodeBand',810).outputs['Fac'],col,(.245,.231,.092,1),-780,1180)
  bs.inputs['Roughness'].default_value=.44
 elif key=='Blades':
  grains=noise((31,5,2),1140)
  tone=ramp(noise((2.4,4,1.1),1550),(.49,.58,.52),(1.02,1.08,.95),-1620,1500)
  col=mix(.76,source,tone,-1250,1300,'MULTIPLY')
  col=mix(.61,col,ramp(grains,(.44,.61,.48),(1.21,1.16,1.02),-1600,1090),-1030,1250,'MULTIPLY')
  vec=new('SeparateXYZ',-1560,770);link(flow.outputs['Vector'],vec.inputs[0])
  absnode=new('Math',-1300,760);absnode.operation='ABSOLUTE';link(vec.outputs[0],absnode.inputs[0])
  edge=new('MapRange',-1080,790);edge.inputs[1].default_value=.86;edge.inputs[2].default_value=1;edge.inputs[4].default_value=.24
  link(absnode.outputs[0],edge.inputs[0])
  col=mix(edge.outputs[0],col,(.31,.28,.064,1),-740,1180)
  for a in tree.nodes:
   if a.type=='BSDF_TRANSLUCENT':link(col,a.inputs[0])
 else:
  grains=noise((32,12,2),1130)
  col=ramp(grains,(.16,.204,.073),(.49,.505,.26) if key=='White rib' else (.36,.308,.103),-1550,1100)
  vec=new('SeparateXYZ',-1560,700);link(flow.outputs['Vector'],vec.inputs[0])
  col=mix(vec.outputs[1],col,(.097,.15,.039,1),-1050,1170)
 link(col,bc)
 bump=new('Bump',-410,840);bump.inputs['Strength'].default_value=.21;bump.inputs['Distance'].default_value=.00013
 normal=bs.inputs['Normal']
 if normal.is_linked:link(normal.links[0].from_socket,bump.inputs['Normal'])
 link(grains,bump.inputs['Height']);link(bump.outputs[0],normal)
assert fingerprint()==before
