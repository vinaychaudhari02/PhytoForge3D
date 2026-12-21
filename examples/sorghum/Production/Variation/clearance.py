from pathlib import Path
import bpy,numpy as np,csv,sys
p=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(p/'Sorghum living field.blend'),load_ui=False,use_scripts=False)
s=next(x for x in bpy.data.scenes if x.name.startswith('01'))
bpy.context.window.scene=s
car=s.objects['Rover | prescribed track']
cache=[]
for o in s.objects:
 if o.get('class') not in ('sorghum','tiller'):continue
 for m in o.modifiers:m.show_viewport=False
 n=len(o.data.vertices)
 start,end,c=(2031,3802,7) if n==4561 else (n-715,n,5)
 def read(k):
  a=np.empty((n,3),'f');k.data.foreach_get('co',a.ravel());return a[start:end].copy()
 keys=o.data.shape_keys.key_blocks
 x=read(keys[0])
 cache.append((o,x,np.stack([read(k)-x for k in keys[1:]]),c))
def distance(x):
    a, b, c = x.T
    return np.minimum(
        np.hypot(
            np.maximum(0, np.hypot(a, b - np.clip(b, -0.12, 0.12)) - 0.16),
            np.maximum(0, abs(c - 0.25) - 0.19),
        )
        + np.minimum(
            0,
            np.maximum(
                np.hypot(a, b - np.clip(b, -0.12, 0.12)) - 0.16, abs(c - 0.25) - 0.19
            ),
        )
        - 0.04,
        np.sqrt(a * a + (b - 0.12) ** 2 + (c - np.clip(c, 0.40, 0.57)) ** 2) - 0.038,
    )


audit = []
for f in range(1,146):
 s.frame_set(f)
 pos=np.array(car.matrix_world.translation)
 for o,x,delta,c in cache:
  T=np.array(o.matrix_world)
  if abs(T[1,3]-pos[1])>2.5:continue
  q=x.copy()
  for k,v in zip(o.data.shape_keys.key_blocks[1:],delta):
   if k.value:q+=k.value*v
  world=q@T[:3,:3].T+T[:3,3]-pos
  distances=distance(world).reshape(11,-1).min(1)
  for j in np.nonzero(distances<0)[0]:audit.append([f,o.name,j+1,-distances[j]])
with open(p/'overlap.csv','w') as file:
 w=csv.writer(file);w.writerow(['frame','shoot','leaf','max_depth_m']);w.writerows(audit)
for section in [audit,[a for a in audit if 40<=a[0]<=87]]:
 print('frames',len(set(x[0] for x in section)),'peak',max(section,key=lambda a:a[3],default=None))
