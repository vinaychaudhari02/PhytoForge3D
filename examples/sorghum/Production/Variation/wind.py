import bpy,numpy as np,json
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'Sorghum variation.blend'),load_ui=False,use_scripts=False)
s=next(x for x in bpy.data.scenes if x.name.startswith('01'))
bpy.context.window.scene=s
offset=json.load(open(p.parents[1]/'Rover/Contact/G06.json'))['offset']
pack=dict(plot='G06',offset=offset,leaves=[],stems=[])
def coords(k):
 v=np.empty((len(k.data),3),'f')
 k.data.foreach_get('co',v.ravel());return v
def shoot(o):
 keys=o.data.shape_keys.key_blocks
 v=coords(keys[0])
 for k in keys[1:]:
  if k.name.startswith('Rover '):k.data.foreach_set('co',v.ravel())
 return (o,v,[(k,coords(k)-v) for k in keys[1:] if not k.name.startswith('Rover ')])
cache=[shoot(o) for o in s.objects if o.get('class') in ('sorghum','tiller')]
states={}
for t in range(145):
 s.frame_set(t+1)
 for o,x,delta in cache:
  T=np.array(o.matrix_world)
  v=x.copy()
  for k,d in delta:
   if k.value:v+=k.value*d
  states[o.name,t]=(v,T)
for j,(o,x,_) in enumerate(cache):
 w=7 if len(x)==4561 else 5
 world=[]
 for t in range(145):
  v,T=states[o.name,t]
  local=(v[2031:3802] if w==7 else v[-715:]).reshape(11,-1,w,3)
  world.append(local@T[:3,:3].T+T[:3,3]-offset)
 world=np.array(world)
 for l in range(11):
  a=world[:,l]
  c=a[:,:,w//2]
  r=np.linalg.norm(a-c[:,:,None],axis=3).max(2)
  if not np.any((abs(c[:,:,0])<.40+r)&(c[:,:,2]<.61+r)&(c[:,:,2]>-.04-r)):continue
  half=(a[:,:,-1]-a[:,:,0])*.5
  d=np.concatenate([c,half,r[:,:,None]],axis=2)
  length=np.linalg.norm(np.diff(c[0],axis=0),axis=1)
  pack['leaves'].append(dict(shoot=j,rank=l,name=o.name,length=float(length.sum()),area=float(np.sum(length*(r[0,1:]+r[0,:-1]))),points=np.round(d,6).tolist()))
(p/'G06.json').write_text(json.dumps(pack,separators=(',',':')))
print('candidates',len(pack['leaves']))
