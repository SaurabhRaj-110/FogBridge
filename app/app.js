'use strict';
const $ = id => document.getElementById(id);
const at = d => '22:' + String(d).padStart(2,'0');
const names = ['At Gate 2','Lucknow Express','Delhi Express'];
const params = new URLSearchParams(location.hash.slice(1));
let room = params.get('room') || localStorage.getItem('room');
let token = localStorage.getItem('owner:'+room) || '';
let mode = params.has('room') ? 'ride':'ops', data, pending=false, rider=16, timer;
function notify(msg) {
  $('toast').textContent=msg;
  clearTimeout(timer);
  timer=setTimeout(()=>$('toast').textContent='',4000);
}
async function call(action,extra={}) {
  const res=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({room,token,rev:data?.rev,action,...extra})});
  const r=await res.json();
  if(!res.ok) throw Object.assign(new Error(r.error || 'Service unavailable'),{status:res.status});
  return r;
}
async function update(action,extra={},silent=false) {
  if(pending && silent)return;
  if(!silent)pending=true;
  try {
    const res=await call(action,extra);
    if(action==='new'){
      room=res.room; token=res.token;
      localStorage.setItem('room',room);
      localStorage.setItem('owner:'+room,token);
      history.replaceState(null,'',location.pathname);
      mode='ops'; data=null;
    }
    $('online').textContent='Connected · v'+Math.max(res.rev,data?.rev||0);
    if(res.room===room && (!data||res.rev>data.rev)){
      data=res;
      if($('modal').open)$('modal').close();
      render();
    }
  } catch(e){
    if(e.status===404 && !params.has('room') && action==='read')return update('new');
    if(!data)$('view').textContent='Can’t open this room. Check the link or start a new room.';
    $('online').textContent=e.status?'Refresh needed':'Offline · last known plan';
    if(!silent)notify(e.message);
    if(e.status===409)await update('read');
  }finally{if(!silent)pending=false}
}
function render(){
  const {state:s,plan:p,coordinator,runtime}=data;
  const {d,boarded}=p.best, total=s.counts.reduce((x,y)=>x+y), approved=s.approved!==null;
  if(mode==='ops'&&!coordinator)mode='ride';
  $('ops').hidden=!coordinator;
  for(const key of ['ops','ride','lab'])$(key).classList.toggle('active',key===mode);
  $('runtime').textContent=runtime+' · Room '+room.slice(0,6);
  $('title').textContent={ops:'Last shuttle',ride:'Your pickup',lab:'Why this departure?'}[mode];
  const metrics=(items)=>'<div class="metrics">'+items.map(([value,title])=>'<div><strong>'+value+'</strong><small>'+title+'</small></div>').join('')+'</div>';
  const blocked=p.chance.reduce((n,c,i)=>n+(c===0?s.counts[i]:0),0);
  const note=blocked?blocked+' riders cannot reach this plan in any modelled case. Flag them for the campus desk.':
    d===0?'Waiting longer doesn’t improve the modelled trade-off.':
    'Waiting '+d+' min adds an estimated '+Number((boarded-p.curve[0].boarded).toFixed(2))+' riders compared with leaving now.';
  const hero=(label,copy,btn)=>`<div class="hero"><div class="eyebrow">${label}</div><div class="time">${at(d)}</div><p>${copy}</p>${btn}</div>`;
  if(mode==='ops'){
    const option=(id,icon,title,desc)=>`<button class="option" id="${id}" ${s.seated.length?'disabled':''}><span>${icon}</span><span>${title}<small>${desc}</small></span><b>›</b></button>`;
    const scale=Math.max(30,s.limit,...s.ready);
    $('view').innerHTML=`<div class="grid"><div>
    ${hero(approved?'APPROVED DEPARTURE':'RECOMMENDED DEPARTURE',note,
      approved?'<button id="approve">Open rider view →</button>':'<button id="approve">Approve departure &nbsp; →</button>')}
    <div class="box metrics">${[[boarded+' / '+total,'Expected aboard'],[s.seated.length+' / '+s.capacity,'Seats claimed'],[at(s.limit),'Hard cutoff']].map(([v,k])=>'<div><strong>'+v+'</strong><small>'+k+'</small></div>').join('')}</div></div>
    <div class="box stack"><div class="row"><h2>Replay controls</h2><button class="link" id="reset">Reset ↺</button></div>
    <small>${s.seated.length?'Boarding locked. Reset for a fresh run.':'Change one input and watch the plan adapt.'}</small>
    ${option('fog','≋','Add 15 min of fog','Delhi Express · ready '+at(s.ready[2]))}
    ${option('stale','◷',s.stale[2]?'Restore fresh update':'Simulate stale data','Delhi Express · '+(s.stale[2]?'stale estimate':'fresh estimate'))}
    ${option('edit','±','Edit trip inputs','Capacity, cutoff and arrivals')}
    <button id="why" class="link">Compare departure options ↗</button></div>
    <div class="box timeline"><div class="row"><h2>Pickup timeline</h2><div class="tags"><b>┆ Plan ${at(d)}</b><span>│ Cutoff ${at(s.limit)}</span></div></div>
    <div class="track axis"><small>Group · riders</small><div class="tick">${[0,.25,.5,.75,1].map(x=>at(Math.round(x*scale))).map(t=>'<span>'+t+'</span>').join('')}</div><small class="right">Ready by plan</small></div>
    ${names.map((n,i)=>`<div class="track"><div><b>${n} · ${s.counts[i]}</b><small>${i?'Gate ETA '+at(s.ready[i])+(s.stale[i]?' · stale':''):'Waiting now'}</small></div><div class="rail"><b class="${s.ready[i]>d?'late':''}" style="width:${s.ready[i]/scale*100}%"></b><i style="left:${d/scale*100}%"></i><em style="left:${s.limit/scale*100}%"></em></div><div class="right ${p.chance[i]<75?'warn':'good'}">${p.chance[i]}%<small>${p.chance[i]===0?'Desk fallback':p.chance[i]===100?'On track':'Uncertain'}</small></div></div>`).join('')}
    <small>Gate ETAs include walking time. Readiness estimates exclude seat availability.</small>
    ${s.history.length?'<div class="log space"><b>Recent actions</b> · '+s.history.join(' · ')+'</div>':''}</div></div>`;
    $('approve').onclick=()=>approved?go('ride'):update('approve');
    $('why').onclick=()=>go('lab');
    $('reset').onclick=()=>update('reset');
    $('fog').onclick=()=>update('edit',{...inputs(s),ready2:Math.min(59,s.ready[2]+15)});
    $('stale').onclick=()=>update('edit',{...inputs(s),stale2:!s.stale[2]});
    $('edit').onclick=()=>edit(s);
  } else if(mode==='ride'){
    rider=Math.min(rider,total-1);
    const group=i=>i<12?0:i<12+s.counts[1]?1:2;
    const i=group(rider), full=s.seated.length>=s.capacity, mine=s.seated.includes(rider);
    const fallback=full||!p.chance[i];
    const status=mine?'Checked in':full?'Shuttle full':fallback?'Ask for a backup pickup':approved?'Departure confirmed':'Awaiting dispatch approval';
    $('view').innerHTML=`<div class="board"><label>Choose a simulated passenger<select id="rider">${Array.from({length:total},(_,j)=>`<option value="${j}" ${j===rider?'selected':''}>Rider ${j+1} · ${names[group(j)]}</option>`).join('')}</select></label>
      ${hero(approved?'APPROVED DEPARTURE':'PROPOSED DEPARTURE',status,'<button id="claim" '+(!approved||full||mine?'disabled':'')+'>'+(mine?'Seat claimed ✓':'I’m at Gate 2 · Check in')+'</button>')}
      <div class="box"><h2>${mine?'Board at Gate 2':fallback?'Campus desk · Gate 2':'Meet at Gate 2'}</h2><p>${mine?'Your seat is recorded.':fallback?'Contact the campus desk to request another ride. No backup is booked.': 'Check in only when you reach the gate. Seats are first come, first served.'}</p>
      ${metrics([[at(s.ready[i]),'Gate ETA'],[p.chance[i]+'%','Ready by plan'],[s.capacity-s.seated.length,'Seats open']])}</div></div>`;
    $('rider').onchange=e=>{rider=Number(e.target.value);render()};
    $('claim').onclick=()=>update('claim',{seat:rider});
  }else{
    const options=[...new Set([0,Math.min(15,s.limit),s.limit,d])].sort((a,b)=>a-b);
    const mx=Math.max(...p.curve.map(r=>r.loss),1);
    $('view').innerHTML=`<div class="box"><h2>Lowest expected cost · ${at(d)}</h2><p>${note} Compare every minute through the cutoff. Shorter bars mean lower cost.</p>
      <div class="chart">${p.curve.map(r=>`<div class="${r.d===d?'best':''}" title="${at(r.d)} · ${r.loss}" style="height:${Math.max(2,100*r.loss/mx)}%"></div>`).join('')}</div>
      <div class="tick"><span>22:00</span><b>Best · ${at(d)}</b><span>${at(s.limit)}</span></div>
      <label>Explore a departure <input type="range" id="minute" min="0" max="${s.limit}" value="${d}"></label><div id="estimate"></div>
      <table class="space"><thead><tr><th>Depart</th><th>Expected aboard</th><th>Wait (rider-min)</th><th>Cost</th></tr></thead>
      <tbody>${options.map(k=>{const r=p.curve[k];return `<tr class="${k===d?'chosen':''}"><td>${at(k)}</td><td>${r.boarded}</td><td>${r.wait}</td><td>${r.loss}</td></tr>`}).join('')}</tbody></table></div>
      <div class="box space"><h2>What counts as a cost?</h2><p>Each rider left behind costs 40 equivalent minutes, plus one minute per minute a boarding rider waits. The model averages 16 possible arrival combinations. The earliest time wins ties.</p><small>These are illustrative assumptions. Stale updates shift the possible arrival times later. The model assumes independent groups and cannot guarantee a seat or predict real train delays.</small></div>`;
    $('minute').value=d;
    $('minute').oninput=()=>{const r=p.curve[+$('minute').value];$('estimate').textContent=at(r.d)+' · '+r.boarded+' expected aboard · '+r.loss+' cost'};
    $('minute').oninput();
  }
  if(data.execution){
    const trace=document.createElement('div');
    trace.className='box space';
    const x=data.execution;
    trace.textContent='AWS Lambda · '+x.region+' · DynamoDB '+x.operation+' · Room v'+data.rev+' · Request '+x.request;
    trace.style.overflowWrap='anywhere';
    $('view').appendChild(trace);
  }
}
function inputs(s){
 const a={limit:s.limit,capacity:s.capacity};
 for(const i of [1,2])Object.assign(a,{['count'+i]:s.counts[i],['ready'+i]:s.ready[i],['stale'+i]:s.stale[i]});
 return a;
}
function edit(s){
 const a=inputs(s);
 const field=(k,t,min,max)=>`<label>${t}<input type="number" name="${k}" required min="${min}" max="${max}" value="${a[k]}"></label>`;
 $('form').innerHTML=`<div class="row"><h2>Trip inputs</h2><button type="button" id="close">Close</button></div><small>All minutes after 22:00. Editing revokes approval.</small>
 <div class="row">${field('capacity','Seats',1,40)}${field('limit','Cutoff (min)',0,45)}</div>
 ${[1,2].map(i=>`<h3>${names[i]}</h3><div class="row">${field('count'+i,'Riders',1,30)}${field('ready'+i,'Ready (min)',0,59)}</div><label><input type="checkbox" name="stale${i}" ${a['stale'+i]?'checked':''}> Stale estimate</label>`).join('')}
 <button class="wide primary">Recompute plan</button>`;
 $('close').onclick=()=>$('modal').close();
 $('form').onsubmit=e=>{e.preventDefault();const f=new FormData(e.target);for(const k in a)a[k]=k.startsWith('stale')?f.has(k):Number(f.get(k));$('modal').close();update('edit',a)};
 $('modal').showModal();
}
function go(key){if(data){mode=key;render()}}
for(const key of ['ops','ride','lab'])$(key).onclick=()=>go(key);
$('share').onclick=async()=>{if(!data)return;const url=location.origin+'/#room='+room;try{await navigator.clipboard.writeText(url);notify('Rider link copied · valid for the room’s 24-hour lifetime')}catch{prompt('Copy rider link',url)}};
$('new').onclick=()=>update('new');
update(room?'read':'new');
setInterval(()=>{if(data&&!document.hidden)update('read',{},true)},4000);
