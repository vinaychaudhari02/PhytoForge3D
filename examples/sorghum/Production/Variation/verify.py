from pathlib import Path
import bpy,numpy as np,hashlib,json
base=Path(__file__).resolve().parent
def read(data):
 x=np.empty((len(data),3),'f');data.foreach_get('co',x.ravel());return x
old={}
errors=[];offsets=[];lengths=[];connections=[]
def scan(path,original):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
 D=bpy.data
 heads={m.name:hashlib.sha256(read(m.vertices).tobytes()).hexdigest() for m in D.meshes if m.get('kernel_count') is not None}
 blocks=plants=anchors=0
 for m in {o.data for o in D.objects if o.get('class') in ('sorghum','tiller')}:
  x=read(m.vertices)
  start,r,c=(2031,23,7) if len(x)==4561 else (len(x)-715,13,5)
  ix=start+np.arange(11)*r*c+c//2
  if original:old[m.name]=x
  else:
   before=old[m.name]
   stride=153 if len(x)==4561 else 58
   nodes=np.arange(11)*stride+30
   changes=x-before
   connections.append(float(np.linalg.norm(changes[nodes]-changes[ix],axis=1).max()))
   assert np.linalg.norm(changes[ix[-1]])<1.e-6
   offsets.append(float(np.linalg.norm(changes,axis=1).max()))
   def length(a):return np.linalg.norm(np.diff(a[start:start+11*r*c].reshape(11,r,c,3)[:,:,c//2],axis=1),axis=-1).sum(1)
   lengths.append(float(np.max(np.abs(length(x)-length(before)))))
   assert np.isfinite(x).all() and np.any(x!=old[m.name])
  anchors+=len(ix);plants+=1
  if m.shape_keys:
   for k in m.shape_keys.key_blocks:
    blocks+=1
    key=(m.name,k.name)
    delta=read(k.data)-x
    if original:old[key]=delta
    else:errors.append(float(np.max(np.abs(old.pop(key)-delta))))
 return dict(heads=heads,meshes=plants,keys=blocks,anchors=anchors)
a=scan(base.parent/'Detail/Sorghum 4K.blend',True)
b=scan(base/'Sorghum variation.blend',False)
assert a==b and max(errors)<1e-6
b['heads']=len(b['heads'])
b['max_motion_component_error_m']=max(errors)
b.update(max_centerline_length_error_m=max(lengths),max_displacement_m=max(offsets),max_relative_node_and_blade_base_change_m=max(connections))
print(b)
(base/'verification.json').write_text(json.dumps(b,indent=2))
