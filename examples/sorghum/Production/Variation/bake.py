import math
from pathlib import Path
from mathutils import Vector,Matrix
exec((Path(__file__).resolve().parent/'wind.py').read_text())
Q=np.array([r['q'] for r in json.load(open(p/'motion.json'))])
groups={}
for i,leaf in enumerate(pack['leaves']):
 if abs(Q[:,i]).max()>0:groups.setdefault(leaf['name'],[]).append((i,leaf['rank']))
def bend(blade, q, rib=None):
    n, w, _ = blade.shape
    mid = blade[:, w // 2].copy()
    c = mid[0]
    v = Vector(q)
    for j in range(1, n):
        R = np.array(
            Matrix.Rotation(
                v.length * (1 - math.exp(-30 * j / (n - 1))), 3, v.normalized()
            )
        )
        c = c + R @ (mid[j] - mid[j - 1])
        blade[j] = (blade[j] - mid[j]) @ R.T + c
        if rib is not None:
            rib[j] = (rib[j] - mid[j]) @ R.T + c


for name,items in groups.items():
 o=s.objects[name]
 if o.data.users>1:o.data=o.data.copy()
 key=o.data.shape_keys
 ad=key.animation_data
 handle=ad.action_slot_handle
 ad.action=ad.action.copy()
 ad.action_slot_handle=handle
 bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
 basis=coords(key.key_blocks[0])
 for t in range(145):
  if max(np.linalg.norm(Q[t,i]) for i,l in items)<1e-7:continue
  orig,T=states[name,t];R=np.asarray(Matrix(T.tolist()).to_quaternion().to_matrix())
  v=orig.copy().astype(float)
  for i,l in items:
   if np.linalg.norm(Q[t,i])<1e-8:continue
   if len(v)==4561:bend(v[2031:3802].reshape(11,23,7,3)[l],R.T@Q[t,i],v[3802:].reshape(11,23,3,3)[l])
   else:bend(v[-715:].reshape(11,13,5,3)[l],R.T@Q[t,i])
  label=f"Rover {t+1:03}"
  k=key.key_blocks.get(label)
  if k is None:
   k=o.shape_key_add(name=label,from_mix=False)
   curve=bag.fcurves.new(data_path=k.path_from_id('value'),index=0)
   curve.keyframe_points.add(3)
   curve.keyframe_points.foreach_set('co',np.array([t,0,t+1,1,t+2,0],'f'))
   for pt in curve.keyframe_points:pt.interpolation='LINEAR'
   curve.update()
  k.data.foreach_set('co',(basis+(v-orig)).astype('f').ravel())
s.frame_set(60)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(p/'Sorghum living field.blend'),compress=True)
