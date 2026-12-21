import bpy,numpy as np,gzip,json,hashlib,math,csv
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p.parent/'Variation/Sorghum living field.blend'),load_ui=False,use_scripts=False)
D=bpy.data
s=next(x for x in D.scenes if x.name.startswith('01'))
full=next(x for x in D.scenes if x.name.startswith('02'))
bpy.context.window.scene=s
s.frame_set(1)
data=json.load(gzip.open(p.parents[1]/'Detail/Packing/geometry.json.gz'))
def arr(m):
 v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel());return v
def rand(name):return np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8],'little'))
def response(freq,zeta,lag,phase):
 # Modal response about gravity-loaded rest, integrated at 96 Hz.
 time=np.arange(577)/96
 t=time-lag
 u=sum(h*np.exp(-((t-c)/w)**2) for c,w,h in [(1.17,.40,.94),(2.97,.49,1),(4.29,.38,.86)])
 pressure=u*u*(.79+.24*np.sin(10*t+phase)+.13*np.sin(18*t+.4*phase))
 x=v=0.;w=2*np.pi*freq;out=[]
 for i,load in enumerate(pressure):
  v+=(w*w*(load-x)-2*zeta*w*v)/96
  x+=v/96
  if i%4==0:out.append(x)
 out=np.array(out);out*=np.clip((6-time[::4])/.55,0,1)**2
 out[0]=0
 return out
report=[]
def add(o,v,d,name,freq,zeta,lag,phase):
 if not o.data.shape_keys:o.shape_key_add(name='Rest',from_mix=False)
 key=o.shape_key_add(name=name,from_mix=False)
 key.data.foreach_set('co',(v+d).astype('f').ravel())
 key.slider_min=-2;key.slider_max=2
 a=response(freq,zeta,lag,phase)
 key.value=0
 key.keyframe_insert('value',frame=1)
 ad=o.data.shape_keys.animation_data
 bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
 curve=bag.fcurves.find(key.path_from_id('value'),index=0)
 if curve is None:curve=next(c for c in bag.fcurves if c.data_path==key.path_from_id('value'))
 curve.keyframe_points.add(145-len(curve.keyframe_points))
 curve.keyframe_points.foreach_set('co',np.column_stack([np.arange(1,146),a]).astype('f').ravel())
 for pt in curve.keyframe_points:pt.interpolation='LINEAR'
 curve.update()
 report.append([o.name,name,freq,zeta,lag,float(np.linalg.norm(d,axis=1).max()*np.max(abs(a)))])
def branch(o):
 m=o.data;v=arr(m);rng=rand(m.name)
 tier=int(m.name.split('tier ')[1].split('.')[0])-1
 paths=np.array(data[m.name[:3]]['tiers'][tier]['branches'])
 # Match nine five-vertex rings to each recorded centerline.
 radii=np.linalg.norm(v[:,:2],axis=1)
 ix=np.where(radii<.00082)[0]
 ix=ix[ix+45<=len(v)]
 centers=v[ix[:,None]+np.arange(45)].reshape(-1,9,5,3).mean(2)
 starts=[]
 for path in paths:
  dist=np.linalg.norm(centers-path,axis=2).max(1)
  assert dist.min()<.00001,(m.name,dist.min(),path[0])
  starts.append(ix[dist.argmin()])
 assert min(np.diff(starts))>45
 deltas=[np.zeros_like(v),np.zeros_like(v)]
 for b,(a,e) in enumerate(zip(starts,starts[1:]+[len(v)])):
  path=paths[b];axis=path[-1]-path[0]
  length=np.linalg.norm(np.diff(path,axis=0),axis=1).sum()
  direction=np.array([.81,.5,.22])+rng.normal(0,.18,3)
  direction-=axis*(axis@direction)/(axis@axis)
  direction/=max(np.linalg.norm(direction),.1)
  # Keep grain clusters rigid relative to their own branch section.
  h=np.linspace(0,1,9)
  offset=direction[None,:]*(h*h*(3-h)*.5)[:,None]*min(.012,length*.117)*rng.uniform(.73,1.14)
  d=deltas[b%2]
  d[a:a+45]=np.repeat(offset,5,axis=0)
  # Raceme stalk tubes start at the matching branch ring.
  first=int(np.linalg.norm(path-v[a+45:a+50].mean(0),axis=1).argmin())
  cut=[]
  for k in range(first,9):
   candidates=np.where(np.linalg.norm(v[a+45:e]-path[k],axis=1)<.0006)[0]+a+45
   candidates=candidates[candidates+5<=e]
   test=np.linalg.norm(v[candidates[:,None]+np.arange(5)].mean(1)-path[k],axis=1)
   assert len(test) and test.min()<.00001,(m.name,b,k)
   cut.append(candidates[test.argmin()])
  assert cut[0]==a+45 and min(np.diff(cut))>5,(m.name,a,e,cut,first)
  for k,(lo,hi) in enumerate(zip(cut,cut[1:]+[e]),first):d[lo:hi]=offset[k]
 for b,d in enumerate(deltas):
  add(o,v,d,'Branch flex '+str(b+1),rng.uniform(2.2,3.7),.28,.025+.065*b,rng.random()*6)
 return len(paths)
seen=set();branches=0
for o in full.objects:
 if o.get('organ')!='panicle' or o.data.name in seen:continue
 seen.add(o.data.name)
 branches+=branch(o)
print('branches',branches,len(seen),flush=True)
# Independent flexural response in the frame moving with each shoot.
seen=set()
for o in list(s.objects)+list(full.objects):
 if o.get('class') not in ('sorghum','tiller') or o.data.name in seen:continue
 m=o.data;seen.add(m.name);v=arr(m);rng=rand(m.name)
 ad=m.shape_keys.animation_data
 if ad and ad.action and ad.action.users>1:
  handle=ad.action_slot_handle;ad.action=ad.action.copy();ad.action_slot_handle=handle
 main=len(v)==4561
 start,r,c=(2031,23,7) if main else (len(v)-715,13,5)
 end=start+11*r*c
 blades=v[start:end].reshape(11,r,c,3)
 center=blades[:,:,c//2]
 z0=center[:,0,2]
 h=z0[-1]
 wind=np.linalg.inv(np.array(o.matrix_world)[:3,:3])@np.array([1.,.24,0.])
 wind[2]=0;wind/=np.linalg.norm(wind)
 amp=h*rng.uniform(.009,.017) if main else h*rng.uniform(.014,.025)
 def beam(z):
  q=np.clip(z/h,0,1)
  return (-amp*16*q**2*(1-q)**2)[...,None]*wind
 B=np.zeros_like(v)
 B[:start]=beam(v[:start,2])
 B[start:end]=np.repeat(beam(z0),r*c,axis=0)
 if main:B[end:]=np.repeat(beam(z0),r*3,axis=0)
 add(o,v,B,'Stalk bend' if main else 'Tiller bend',rng.uniform(.83,1.29) if main else rng.uniform(1.3,1.95),.32,rng.uniform(.0,.19),rng.uniform(0,6))
 # Tip flutter relative to the moving blade base, with a small torsional mode.
 L=np.zeros_like(v)
 t=np.linspace(0,1,r)[None,:,None]
 span=np.linalg.norm(np.diff(center,axis=1),axis=2).sum(1)[:,None,None]
 across=blades[:,:,-1]-blades[:,:,0]
 normal=np.cross(np.gradient(center,axis=1),across)
 normal/=np.maximum(1e-7,np.linalg.norm(normal,axis=2,keepdims=True))
 direction=.63*wind+.37*normal*rng.choice([-1,1],(11,1,1))
 shift=span*rng.uniform(.04,.105,(11,1,1))*t**2*(3-t)*.5*direction
 edge=(blades-center[:,:,None])*normal[:,:,None]
 roll=normal[:,:,None]*np.linalg.norm(blades-center[:,:,None],axis=-1,keepdims=True)*np.linspace(-1,1,c)[None,None,:,None]*t[:,:,None]*rng.uniform(-.46,.46,(11,1,1,1))
 delta=shift[:,:,None]+roll
 L[start:end]=delta.reshape(-1,3)
 if main:L[end:]=delta[:,:,2:5].reshape(-1,3)
 add(o,v,L,'Blade flex',rng.uniform(1.7,3.25),.26,rng.uniform(.025,.18),rng.uniform(0,6))
print('shoot meshes',len(seen),flush=True)
with open(p/'modes.csv','w') as f:
 w=csv.writer(f);w.writerow(['object','mode','Hz','damping','lag_s','peak_local_m']);w.writerows(report)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(p/'Flex rest.blend'),compress=True)
