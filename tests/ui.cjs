// Minimal DOM harness. Runs actual UI event handlers against the local HTTP service.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const base='http://127.0.0.1:8080', nodes={}, saved={};
global.document={getElementById(id){return nodes[id]??={classList:{toggle(){}},showModal(){this.open=true},close(){this.open=false}}}};
global.localStorage={getItem:k=>saved[k],setItem:(k,v)=>saved[k]=v};
global.history={replaceState(){}};
global.location={origin:base,hash:'',pathname:'/'};
const realFetch=global.fetch;
global.fetch=(path,opts)=>realFetch(base+path,opts);
global.setInterval=()=>{};
vm.runInThisContext(fs.readFileSync('app/app.js','utf8'));
(async()=>{
  for(let n=0;n<50&&!nodes.approve;n++)await new Promise(r=>setTimeout(r,50));
  assert.match(nodes.view.innerHTML,/22:17/);
  await nodes.fog.onclick();
  assert.match(nodes.view.innerHTML,/22:11/);
  nodes.why.onclick();
  assert.match(nodes.view.innerHTML,/Lowest expected cost/);
  nodes.ops.onclick();nodes.edit.onclick();assert.match(nodes.form.innerHTML,/Recompute/);
  nodes.close.onclick();await nodes.approve.onclick();nodes.ride.onclick();
  assert.match(nodes.view.innerHTML,/backup pickup/);
  nodes.rider.onchange({target:{value:0}});
  await nodes.claim.onclick();
  assert.match(nodes.view.innerHTML,/Seat claimed/);
  nodes.ops.onclick();await nodes.reset.onclick();
  assert.match(nodes.view.innerHTML,/22:17/);
  console.log('PASS: dispatch, disruption, analysis, editor, approval, rider, seat and reset');
})().catch(e=>{console.error(e);process.exit(1)});
