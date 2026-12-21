// SI units. Angular modes act relative to each wind-deformed control blade.
const rate=typeof process!=="undefined"?Number(process.env.RATE||96):96,dt=1/rate,zero=()=>[0,0,0],add=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul=(a,s)=>[a[0]*s,a[1]*s,a[2]*s],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],len=a=>Math.sqrt(dot(a,a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],mix=(a,b,s)=>add(a,mul(sub(b,a),s))
function rot(v,q,s){
 const t=len(q)
 if(t<1e-10)return v
 const a=mul(q,1/t),c=Math.cos(t*s)
 return add(add(mul(v,c),mul(cross(a,v),Math.sin(t*s))),mul(a,dot(v,a)*(1-c)))
}
function bend(pts,q){
 let x=pts[0].slice(0,3),arm=zero()
 const shape=[]
 for(let i=0;i<pts.length;i++){
  const w=1-Math.exp(-30*i/(pts.length-1))
  if(i){const d=rot(sub(pts[i],pts[i-1]),q,w);x=add(x,d);arm=add(arm,mul(d,w))}
  shape.push({x,arm,h:rot(pts[i].slice(3,6),q,w),r:pts[i][6]})
 }
 return shape
}
// Rounded envelope of wheelbase and shell, plus mast capsule.
function sdf(x,car){
 let a=x[0]-car[0],b=x[1]-car[1],c=x[2]-.25
 const by=b-Math.min(.12,Math.max(-.12,b)),rho=Math.hypot(a,by)
 const u=rho-.16,w=Math.abs(c)-.19
 let nx=Math.max(0,u)*a/(rho||1),ny=Math.max(0,u)*by/(rho||1),nz=Math.max(0,w)*Math.sign(c)
 let r=Math.hypot(nx,ny,nz),s=r+Math.min(0,Math.max(u,w))-.04
 if(r<1e-12){
  if(u>=w){nx=a/(rho||1);ny=by/(rho||1)}
  else nz=c>=0?1:-1
  r=1
 }
 const z=x[2]-Math.max(.40,Math.min(.57,x[2])),dy=b-.12,m=Math.sqrt(a*a+dy*dy+z*z)
 if(m-.038<s)return [m-.038,[a/(m||1),dy/(m||1),z/(m||1)]]
 return [s,[nx/r,ny/r,nz/r]]
}
function deepest(shape,car){
 let best=0,hit=null
 for(let i=1;i<shape.length;i++){
  const a=shape[i-1],b=shape[i],gap=len(sub(a.x,b.x))
  if(Math.abs(b.x[1]-car[1])>.32+b.r+a.r+gap+.01||Math.abs(b.x[0]-car[0])>.20+b.r+a.r+gap+.01||b.x[2]>.61+b.r+a.r+gap+.01)continue
  const n=Math.max(2,Math.ceil(gap/.014))
  for(let j=0;j<=n;j++){
   const t=j/n,x=mix(a.x,b.x,t),[dist,normal]=sdf(x,car),depth=Math.max(a.r,b.r)+.002-dist
   if(depth>best){best=depth;hit={depth,normal,x,arm:mix(a.arm,b.arm,t)}}
  }
 }
 return hit
}
class Simulation{
 constructor(data,frequency=1,friction=.26){
  this.data=data;this.mu=friction;this.tick=0
  this.bodies=data.leaves.map(leaf=>({leaf,q:zero(),v:zero(),inertia:.24*leaf.area*leaf.length**2/3,omega:2*Math.PI*frequency*Math.max(1.15,Math.min(3.5,1.75*.65/leaf.length))}))
 }
 step(car){
  const time=this.tick*24/rate,frame=Math.floor(time),a=time-frame
  const vel=mul(sub(car,this.car||car),1/dt)
  this.car=car;let total=0,peak=0,overlap=0,contacts=0
  for(const body of this.bodies){
   const {leaf,inertia,omega}=body,prev=body.q,pts=leaf.points[frame].map((x,j)=>x.map((v,k)=>v+(leaf.points[Math.min(144,frame+1)][j][k]-v)*a))
   let v=sub(mul(body.v,1-dt*2*.56*omega),mul(prev,dt*omega**2))
   let q=add(prev,mul(v,dt)),shape=bend(pts,q)
   let force=0,load=0,slip=zero()
   for(let k=0;k<14;k++){
    const hit=deepest(shape,car)
    if(!hit||hit.depth<.00001)break
    const {normal,arm,depth}=hit,g=cross(arm,normal)
    const g2=dot(g,g)
    if(g2<.00001)break
    const lambda=Math.min(depth/g2,.065/Math.sqrt(g2))
    const corr=mul(g,lambda)
    q=add(q,corr);load+=lambda
    if(!k){
     body.contactArm=arm
     const rel=sub(cross(v,arm),vel),t=sub(rel,mul(normal,dot(rel,normal)))
     if(len(t)>.00001)slip=mul(t,-1/len(t))
    }
    if(len(q)>2.8)q=mul(q,2.8/len(q))
    shape=bend(pts,q)
   }
   if(load){
    contacts++
    force=load*inertia/(dt*dt)
    const r=deepest(shape,car)
    overlap=Math.max(overlap,r?r.depth:0)
    v=mul(sub(q,prev),1/dt)
    const arm=body.contactArm
    if(arm&&len(slip)){
     const j=cross(arm,slip),d=dot(j,j)
     if(d>1e-10){
      const speed=Math.max(0,dot(sub(vel,cross(v,arm)),slip))
      v=add(v,mul(j,Math.min(this.mu*load/dt,speed/d)))
     }
    }
   }
   if(len(v)>8)v=mul(v,8/len(v))
   body.v=v;body.q=q;body.shape=shape;body.force=force
   body.tip=len(sub(shape[shape.length-1].x,pts[pts.length-1]))
   total+=force;peak=Math.max(peak,body.tip)
  }
  this.tick++
  return {total,peak,contacts,overlap}
 }
}
if(typeof module!=='undefined')module.exports={Simulation,dt,sdf,rate,route}

function route(t){
 const s=Math.min(t,5.5),end=Math.max(0,s-5)
 return -1.05+.95*(s-end*end)
}
