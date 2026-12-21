import bpy,numpy as np,json,csv
from pathlib import Path
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'Sorghum flex.blend'),load_ui=False,use_scripts=False)
s=next(x for x in bpy.data.scenes if x.name.startswith('01'))
bpy.context.window.scene=s
def get(k):
 a=np.empty((len(k.data),3),'f');k.data.foreach_get('co',a.ravel());return a
n={}
cache=[]
for m in bpy.data.meshes:
 if not m.shape_keys:continue
 keys=m.shape_keys.key_blocks
 for name in ['Stalk bend','Tiller bend','Blade flex','Branch flex 1','Branch flex 2']:
  if name not in keys:continue
  n[name]=n.get(name,0)+1
  d=get(keys[name])-get(keys[0])
  assert np.isfinite(d).all() and abs(d).max()>0,(m.name,name)
  if name.startswith('Branch'):assert np.all(d[:23]==0)
  if name=='Blade flex':
   a,r,c=(2031,23,7) if len(d)==4561 else (len(d)-715,13,5)
   assert np.max(abs(d[a:a+11*r*c].reshape(11,r,c,3)[:,0]))<1e-6
  if m.name.startswith('G06'):
   cache.append((keys[name],name,np.linalg.norm(d,axis=1).max()))
print(n,len(cache),flush=True)
assert n['Branch flex 1']==132 and n['Branch flex 2']==132 and n['Blade flex']>=2685
labels=sorted(n)
with open(p/'motion-check.csv','w') as file:
 w=csv.writer(file);w.writerow(['frame']+labels)
 rows=[]
 for f in range(1,146):
  s.frame_set(f)
  row=[max((abs(k.value)*v for k,kind,v in cache if kind==a),default=0)*1000 for a in labels]
  w.writerow([f]+row);rows.append(row)
rows=np.array(rows)
print('peak G06 by mode mm',dict(zip(labels,rows.max(0).tolist())),flush=True)
assert rows.max(0).min()>0 and abs(rows[[0,-1]]).max()<.01
