// Single-tab preview only. This in-memory adapter is not shipped to Lambda.
let demo = null;
const seed=()=>({counts:[12,4,8],ready:[0,9,15],capacity:24,limit:20,stale:[false,false,false],seated:[],approved:null,history:[]});
function score(s){
 const opts=i=>s.stale[i]?[[0,.15],[5,.25],[12,.35],[22,.25]]:[[-2,.15],[0,.5],[2,.25],[5,.1]];
 const curve=[], chances=[];
 for(let d=0;d<=s.limit;d++){
   let boarded=0,wait=0,prob=[0,0,0];
   for(const [a,p] of opts(1))for(const [b,q] of opts(2)){
     const t=[0,Math.max(0,s.ready[1]+a),Math.max(0,s.ready[2]+b)];
     let seats=s.capacity;
     for(const i of [0,1,2].sort((i,j)=>t[i]-t[j]))if(t[i]<=d){
       prob[i]+=p*q;
       const n=Math.min(seats,s.counts[i]);
       boarded+=p*q*n;wait+=p*q*n*(d-t[i]);seats-=n;
     }
   }
   const loss=wait+40*(s.counts.reduce((a,b)=>a+b)-boarded);
   curve.push({d,boarded:+boarded.toFixed(2),wait:+wait.toFixed(2),loss:+loss.toFixed(3)});
   chances.push(prob.map(p=>Math.round(100*p)));
 }
 const best=curve.reduce((a,b)=>a.loss<=b.loss?a:b);
 return {curve,best,chance:chances[best.d]};
}
async function call(action,a){
 if(!demo||action==='new')demo={state:seed(),room:'offline',rev:0,coordinator:true,runtime:'Offline preview · one tab only'};
 const s=demo.state;
 if(action==='reset')demo.state=seed();
 if(action==='approve')s.approved=score(s).best.d;
 if(action==='claim'&&s.approved!==null&&s.seated.length<s.capacity&&!s.seated.includes(a.seat))s.seated.push(a.seat);
 if(action==='edit'&&!s.seated.length){
   for(const i of [1,2]){s.counts[i]=a['count'+i];s.ready[i]=a['ready'+i];s.stale[i]=a['stale'+i]}
   s.capacity=a.capacity;s.limit=a.limit;s.approved=null;
 }
 if(action!=='read')demo.rev++;
 demo.plan=score(demo.state);
 return JSON.parse(JSON.stringify(demo));
}
