import bpy,numpy as np,hashlib,json
from pathlib import Path
base=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(base.parent/'Foliage/Sorghum foliage.blend'),load_ui=False,use_scripts=False)
D=bpy.data
def norm(a):return np.linalg.norm(a,axis=-1,keepdims=True)
def unit(a):return a/np.maximum(norm(a),1e-9)
def read(data):
 x=np.empty((len(data),3),'f');data.foreach_get('co',x.ravel());return x
def reshape(m):
 x=read(m.vertices);d=np.zeros_like(x)
 main=len(x)==4561
 start,r,c=(2031,23,7) if main else (len(x)-715,13,5)
 end=start+11*r*c
 blades=x[start:end].reshape(11,r,c,3)
 rng=np.random.default_rng(int.from_bytes(hashlib.sha256(m.name.encode()).digest()[:8],'little'))
 def rand(a,b):return rng.uniform(a,b,(11,1,1))
 t=np.linspace(0,1,r)[None,:,None]
 mid=blades[:,:,c//2]
 along=unit(np.gradient(mid,axis=1))
 side=unit(blades[:,:,-1]-blades[:,:,0])
 up=unit(np.cross(along,side))
 side=unit(np.cross(up,along))
 length=norm(np.diff(mid,axis=1)).sum(axis=1,keepdims=True)
 phase=rand(0,6.283)
 # Curvature develops away from the anchored blade base.
 arc=t*t*(3-2*t)
 offset=side*(length*arc*rand(-.047,.047))+up*(length*np.sin(np.pi*t)**2*rand(-.021,.021))
 offset[:,:,2:3]-=length*arc*rand(.002,.048)
 twist=arc*rand(-.69,.69)+np.sin(np.pi*t)**2*.23*np.sin(7*t+phase)
 u=np.linspace(-1,1,c)[None,None,:,None]
 a=blades-mid[:,:,None]
 w=(a*side[:,:,None]).sum(-1,keepdims=True)
 h=(a*up[:,:,None]).sum(-1,keepdims=True)
 fade=np.sin(np.pi*t)**.8
 wave=np.sin((t*rand(21,35)+phase)[:,:,None]+np.sign(u)*1.2)
 w2=w*(1+fade[:,:,None]*abs(u)**2*(.057*wave+.027*np.sin(14*t+phase)[:,:,None]))
 h2=h+abs(w)*abs(u)**1.4*fade[:,:,None]*(.22*wave+.105*np.sin(9*t+phase)[:,:,None]+.055)
 co=np.cos(twist)[:,:,None];si=np.sin(twist)[:,:,None]
 shift=offset[:,:,None]+side[:,:,None]*(co*w2-si*h2-w)+up[:,:,None]*(si*w2+co*h2-h)
 # Broaden the shoulders above the fixed first row, leaving the midrib centered.
 shift+=side[:,:,None]*w*.28*np.exp(-((t[:,:,None]-.065)/.068)**2)*abs(u)**2
 shift[:,0]=0
 d[start:end]=shift.reshape(-1,3)
 stride=153 if main else 58
 ids=np.arange(11)[:,None]*stride
 # Radial reference at each internode end, excluding the duplicate seam point.
 stem=x[ids+np.arange(40)].reshape(11,4,10,3)
 centers=stem[:,:,:9].mean(2)
 axis=unit(centers[:,3]-centers[:,0])
 forward=unit(mid[:,1]-mid[:,0])
 front=unit(forward-axis*(axis*forward).sum(1,keepdims=True))
 if main:
  # The overlapping sheath lip opens toward its blade. Keep its foot fixed.
  ix=ids+58+np.arange(45)
  sheath=x[ix].reshape(11,5,9,3)
  q=np.linspace(0,1,5)[None,:,None,None]
  center=centers[:,0,None,None]*(1-q)+centers[:,3,None,None]*q
  v=sheath-center
  radial=unit(v-axis[:,None,None]*(axis[:,None,None]*v).sum(-1,keepdims=True))
  facing=(radial*front[:,None,None]).sum(-1,keepdims=True)
  seam=np.linspace(-1,1,9)[None,None,:,None]
  lip=(.0011+.0016*np.maximum(facing,0)**2+.0013*seam**5)
  delta=radial*(q**3*lip+.0005*np.sin(q*np.pi))+axis[:,None,None]*q**3*(.004*facing+.002*seam)
  # Open the back seam and taper the lip down to a V.
  height=norm(centers[:,3]-centers[:,0])[:,None,None]
  drop=np.minimum(.037,height*.22)*q**3*abs(seam)**6
  delta-=axis[:,None,None]*drop
  # Fit the sheath to the stem with a narrow opening on its far side.
  theta=seam*(3.21-.42*q**4)
  out=front[:,None,None]*np.cos(theta)+np.cross(axis,front)[:,None,None]*np.sin(theta)
  radii=norm(stem[:,:,:9]-centers[:,:,None]).mean(2)
  radius=radii[:,0,None,None]*(1-q)+radii[:,3,None,None]*q
  newpos=center+out*(radius*(.94+.165*np.minimum(q*4,1))+.00045+.00065*q**3+.0003*seam**3)
  newpos+=axis[:,None,None]*(.0025*q**3*np.cos(theta)-drop)
  d[ix]=(newpos-sheath).reshape(11,45,3)
  band=np.zeros(len(x),'f')
  m.attributes['NodeBand'].data.foreach_get('value',band)
  band[ix]=np.broadcast_to(.14+.8*abs(seam)**8*q**2+.33*q**8,(11,5,9,1)).clip(0,1).reshape(11,45)
  m.attributes['NodeBand'].data.foreach_set('value',band)
  # Raised, slightly sloping node rings.
  ix=ids+103+np.arange(50)
  rings=x[ix].reshape(11,5,10,3)
  radial=unit(rings-rings[:,:,:9].mean(2,keepdims=True))
  facing=(radial*front[:,None,None]).sum(-1,keepdims=True)
  bulge=np.array([0,.0007,.00145,.0008,0])[None,:,None,None]
  ringcenter=rings[:,:,:9].mean(2,keepdims=True)
  d[ix]=(ringcenter+radial*(radii[:,3,None,None]*1.007+bulge*.38)+axis[:,None,None]*(.0013*facing)-rings).reshape(11,50,3)
  d[end:]=shift[:,:,2:5].reshape(-1,3)
 else:
  # Tillers have narrower internodes without separate sheath shells.
  ix=ids+np.arange(40)
  d[ix]=(unit(stem-centers[:,:,None])*np.array([0,.00015,.00025,.00075])[None,:,None,None]).reshape(11,40,3)
  d[ids+49+np.arange(9)]=d[ids+30+np.arange(9)]
 assert np.isfinite(d).all() and np.max(norm(d))<.22
 if m.shape_keys:
  for k in m.shape_keys.key_blocks:
   k.data.foreach_set('co',(read(k.data)+d).ravel())
 m.vertices.foreach_set('co',(x+d).ravel())
 m.update()
 return [int(main),float(norm(d).max())]
meshes={o.data for o in D.objects if o.get('class') in ('sorghum','tiller')}
stats=[reshape(m) for m in meshes]
print('count',len(stats),'main',sum(a for a,b in stats),'max displacement',max(b for a,b in stats),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(base/'Sorghum revised.blend'),compress=True)
