import bpy,numpy as np,hashlib,json
from pathlib import Path
base=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base.parent/'Detail/Sorghum 4K.blend'),load_ui=False,use_scripts=False)
D=bpy.data
def norm(a):return np.linalg.norm(a,axis=-1,keepdims=True)
def unit(a):return a/np.maximum(norm(a),1e-9)
def read(data):
 x=np.empty((len(data),3),'f');data.foreach_get('co',x.ravel());return x
def reshape(m):
 x=read(m.vertices);d=np.zeros_like(x)
 rng=np.random.default_rng(int.from_bytes(hashlib.sha256(m.name.encode()).digest()[:8],'little'))
 main=len(x)==4561
 start,r,c=(2031,23,7) if main else (len(x)-715,13,5)
 end=start+11*r*c
 a=x[start:end].reshape(11,r,c,3)
 mid=a[:,:,c//2]
 rank=np.linspace(1,0,11)[:,None,None]
 t=np.linspace(0,1,r)[None,:,None]
 u=np.linspace(-1,1,c)[None,None,:]
 def rand(lo,hi):return rng.uniform(lo,hi,(11,1,1))
 # A continuous lean across sheaths and internodes. Keep both endpoints fixed.
 ztop=mid[-1,0,2]
 theta=rng.uniform(0,6.283)
 direction=np.array([np.cos(theta),np.sin(theta)])
 bow=rng.uniform(.007,.027)*ztop
 def lean(z):
  f=np.clip(z/ztop,0,1)
  return np.sin(np.pi*f[...,None])**2*bow*(direction+.31*np.sin(7*f[...,None]+theta)*direction[::-1])
 d[:start,:2]=lean(x[:start,2])
 stride=153 if main else 58
 marks=np.zeros((len(x),3),'f')
 tone=rng.uniform(0,1)
 for j in range(11):
  lo=j*stride;hi=lo+stride
  p=x[lo:hi];base=p[:9].mean(0);tip=p[30:39].mean(0)
  q=np.clip((p[:,2]-base[2])/(tip[2]-base[2]),0,1)
  rad=p[:,:2]-base[:2]-q[:,None]*(tip-base)[:2]
  # Slight narrowing between nodes and a localized widening below the next leaf.
  node=np.exp(-((q-.972)/.053)**2)
  swell=node*rng.uniform(.055,.126)-np.sin(q*np.pi)*rng.uniform(.02,.078)
  d[lo:hi,:2]+=rad*swell[:,None]
  marks[lo:hi,0]=node
  marks[lo:hi,1]=tone*.7+.3*rng.random()
  marks[lo:hi,2]=np.clip(.16+.73*(1-q)**3+.17*rank[j,0,0],0,1)
 along=unit(np.gradient(mid,axis=1))
 up=unit(np.cross(along,a[:,:,-1]-a[:,:,0]))
 side=unit(np.cross(up,along))
 half=norm(a[:,:,-1]-a[:,:,0])*.5
 length=norm(np.diff(mid,axis=1)).sum(1,keepdims=True)
 old=np.clip(rank**1.6*rand(.6,1.25)+rand(-.11,.16),0,1)
 # Integrate a changing tangent at fixed segment lengths to avoid stretching blades.
 seg=np.diff(mid,axis=1)
 slope=rand(-.13,.12)-.33*old
 tangent=unit(seg)+side[:,1:]*rand(-.18,.18)*np.sin(t[:,1:]*4)*t[:,1:]
 tangent[:,:,2:3]+=slope*t[:,1:]**1.4
 offset=np.zeros_like(mid)
 offset[:,1:]=np.cumsum(unit(tangent)*norm(seg)-seg,axis=1)
 offset[:,:,:2]+=lean(mid[:,0,2])[:,None,:]
 roll=rand(-.68,.68)*t**1.4+rand(-.24,.24)*np.sin(t*7)*t
 lateral=(a-mid[:,:,None])*side[:,:,None]
 w=lateral.sum(-1)
 h=((a-mid[:,:,None])*up[:,:,None]).sum(-1)
 fold=rand(-.06,.36)+old*.24
 phase=rand(0,6.28)
 edge=abs(u)**2*np.sin(t*np.pi)
 crease=edge*(fold+.19*np.sin(t*rand(13,26)+phase+u*1.4))
 w2=w*(1-.25*abs(crease)+rand(-.13,.12)*np.sin(np.pi*t))
 h2=h+half*crease
 shift=offset[:,:,None]+side[:,:,None]*(np.cos(roll)*w2-np.sin(roll)*h2-w)[...,None]+up[:,:,None]*(np.sin(roll)*w2+np.cos(roll)*h2-h)[...,None]
 d[start:end]=shift.reshape(-1,3)
 # Tip and edge drying varies by leaf rank, plant and side of the blade.
 stress=old*.46+t**4*(.21+.61*old)+abs(u)**4*(.09+.18*old)+.04*np.sin(phase+11*t+3*u)
 hue=.48*tone+.52*rand(0,1)+.12*np.sin(t*5+phase+u)
 props=np.stack(np.broadcast_arrays(stress,hue,old),axis=-1)
 marks[start:end]=props.reshape(-1,3)
 if main:
  d[end:]=shift[:,:,2:5].reshape(-1,3)
  marks[end:]=props[:,:,2:5].reshape(-1,3)
 m.attributes.new('Tissue','FLOAT_VECTOR','POINT').data.foreach_set('vector',marks.ravel())
 assert np.isfinite(d).all()
 if m.shape_keys:
  for k in m.shape_keys.key_blocks:k.data.foreach_set('co',(read(k.data)+d).ravel())
 m.vertices.foreach_set('co',(x+d).ravel());m.update()
 return float(norm(d).max())
meshes={o.data for o in D.objects if o.get('class') in ('sorghum','tiller')}
print('peak offset',max(reshape(m) for m in meshes),flush=True)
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
 attr=node('Attribute',-3200,-3100);attr.attribute_name='Tissue'
 split=node('SeparateXYZ',-2900,-3100);put(split.inputs[0],attr.outputs['Vector'])
 wear,hue,age=split.outputs[:3]
 if key=='Culm':
  p=noise(coord,(9,9,13),-3700)
  pale=blend(hue,(.65,.81,.79,1),(1.31,1.16,.67,1),-2330,-3100)
  col=blend(.85,old,pale,-2030,-3100,'MULTIPLY')
  wax=calc('MULTIPLY',age,remap(p,.24,.77,-2280,-3730),-1930,-3600)
  col=blend(calc('MULTIPLY',wax,.61,-1620,-3720),col,(.34,.41,.282,1),-1250,-3350)
  dots=noise(coord,(65,65,227),-4220)
  col=blend(calc('MULTIPLY',remap(calc('ADD',dots,p,-2400,-4190),1.27,1.58,-2130,-4190),.51,-1900,-4200),col,(.24,.143,.039,1),-1520,-4140)
  col=blend(calc('MULTIPLY',wear,.49,-1660,-3100),col,blend(hue,(.16,.104,.047,1),(.33,.30,.125,1),-1660,-3400),-890,-3210)
 else:
  p=noise(coord,(9,34,1),-3430)
  tone=blend(hue,(.48,.83,.87,1),(1.39,1.18,.66,1),-2300,-3040)
  col=blend(.85,old,tone,-2000,-3040,'MULTIPLY')
  uneven=calc('ADD',wear,calc('MULTIPLY',p,.34,-2240,-3450),-1960,-3370)
  pale=remap(uneven,.51,1.06,-1680,-3400)
  col=blend(calc('MULTIPLY',pale,.67,-1420,-3390),col,(.326,.302,.047,1),-1140,-3070)
  dry=remap(uneven,.94,1.21,-1410,-3750)
  col=blend(dry,col,blend(p,(.105,.045,.014,1),(.53,.34,.113,1),-1110,-3720),-805,-3430)
  if key=='Blades':
   # Keep the lightened patches aligned with the veins as the blade bends.
   local=noise(coord,(23,92,7),-4090)
   fleck=noise(coord,(83,630,2),-4500)
   broken=calc('ADD',local,fleck,-2210,-4500)
   edge=remap(calc('ABSOLUTE',sep.outputs[0],0,-2050,-4910),.82,.995,-1830,-4910)
   fade=calc('MULTIPLY',remap(local,.37,.73,-1970,-4040),edge,-1450,-4670)
   col=blend(calc('MULTIPLY',fade,.57,-1150,-4670),col,(.37,.30,.069,1),-710,-4700)
   # Sparsely interrupted fine streaks and uneven yellowing.
   col=blend(calc('MULTIPLY',remap(broken,1.22,1.48,-1760,-4340),.32,-1440,-4290),col,(.32,.343,.069,1),-410,-4300)
   col=blend(remap(broken,1.47,1.67,-1150,-4160),col,(.118,.051,.012,1),-160,-4090)
   col=blend(calc('MULTIPLY',remap(p,.51,.78,-1950,-5300),.15,-1600,-5280),col,(.185,.269,.04,1),-1200,-5280)
  for n in tree.nodes:
   if n.type=='BSDF_TRANSLUCENT':put(n.inputs[0],col)
 put(bs.inputs['Base Color'],col)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(base/'Sorghum variation.blend'),compress=True)
