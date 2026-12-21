const fs=require('fs'),{Simulation,dt,rate,route}=require('./physics.js')
const data=JSON.parse(fs.readFileSync('G06.json'))
const results=[],traces=[]
for(const [name,x,freq,mu] of [['center',0,1,.26],['left',-.025,1,.26],['right',.025,1,.26],['soft',0,.75,.26],['stiff',0,1.25,.26],['smooth',0,1,0],['pilot_left',-.14,1,.26],['pilot_right',.14,1,.26],['clear',3,1,.26]]){
 let sim=new Simulation(data,freq,mu),rows=[],peakForce=0,peakTip=0,active=new Set(),worst=0
 for(let step=0;step<=6*rate;step++){
   const car=[x,route(step*dt),0],r=sim.step(car)
   peakForce=Math.max(peakForce,r.total);peakTip=Math.max(peakTip,r.peak);worst=Math.max(worst,r.overlap)
   sim.bodies.forEach((b,i)=>{if(b.force>0)active.add(i)})
   traces.push([name,step,step*dt,x,car[1],r.contacts,r.total,r.peak,r.overlap])
   if(step%(rate/24)===0&&name==='center')rows.push({car,q:sim.bodies.map(b=>b.q),force:sim.bodies.map(b=>b.force)})
 }
 if(rate===96 && rows.length)fs.writeFileSync('motion.json',JSON.stringify(rows))
 const result=[name,x,freq,mu,active.size,peakForce,peakTip,worst,Math.max(...sim.bodies.map(b=>b.tip))]
 console.log(result.join(' '));results.push(result)
}
fs.writeFileSync(rate===96?'summary.csv':'sensitivity.csv','run,x_m,frequency_factor,friction,blades,peak_normal_N,peak_tip_m,peak_proxy_residual_m,final_max_tip_m\n'+results.map(a=>a.join(',')).join('\n')+'\n')
fs.writeFileSync(rate===96?'traces.csv':'sensitivity_traces.csv','run,step,time_s,x_m,y_m,contacts,normal_N,tip_m,proxy_residual_m\n'+traces.map(a=>a.join(',')).join('\n')+'\n')
