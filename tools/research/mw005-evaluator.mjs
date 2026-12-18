// MW-005 offline finite-domain grader. No model invocation or Lean certification.
// Treat all reported usage and review fields as untrusted unless checked externally.
const need=(ok,msg)=>{if(!ok)throw Error(msg)};
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const arms=['A','B','C'];
const orders=['ABC','ACB','BAC','BCA','CAB','CBA'];
const keys=(o,k)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===k.slice().sort().join('|');
const integer=x=>Number.isSafeInteger(x);
function evalExpr(e,v,depth=0){
 need(depth<=32,'expression depth');
 if(integer(e))return BigInt(e);
 if(typeof e==='string'){need(Object.hasOwn(v,e),'unknown variable');return BigInt(v[e]);}
 need(Array.isArray(e)&&e.length===3,'invalid expression');
 const [op,x,y]=e,a=evalExpr(x,v,depth+1),b=evalExpr(y,v,depth+1);
 if(op==='and'||op==='imp'){need(typeof a==='boolean'&&typeof b==='boolean','boolean operands');return op==='and'?a&&b:!a||b;}
 need(typeof a==='bigint'&&typeof b==='bigint','integer operands');
 switch(op){
 case 'add':return a+b;case 'sub':return a-b;case 'mul':return a*b;
 case 'mod':need(b>0n,'positive modulus required');return ((a%b)+b)%b;
 case 'eq':return a===b;case 'ge':return a>=b;case 'gt':return a>b;case 'le':return a<=b;
 default:throw Error('unknown operator');
 }
}
function domainRows(t){
 const names=Object.keys(t.domain??{}).sort();
 need(names.length>0&&names.length<=2&&names.every(n=>/^[a-z]$/.test(n)),'invalid domain');
 let out=[{}];
 for(const n of names){
  const r=t.domain[n];need(Array.isArray(r)&&r.length===2&&r.every(integer)&&r[0]<=r[1]&&Math.abs(r[0])<=100&&Math.abs(r[1])<=100&&r[1]-r[0]<=30,'domain cap');
  out=out.flatMap(v=>Array.from({length:r[1]-r[0]+1},(_,i)=>({...v,[n]:r[0]+i})));
 }
 need(out.length<=1000,'domain cap');return out;
}
function predicate(t,v){const p=evalExpr(t.predicate,v);need(typeof p==='boolean','nonboolean target');return p;}
export function auditManifest(m,k){
 need(m.id===k.id&&m.schema_version===1&&m.targets.length===24&&k.key.length===24,'manifest mismatch');
 need(keys(m.arms,arms)&&m.repetitions===1&&same(m.budget,{model_calls:4,total_tokens:8000,tool_calls:8,wall_ms:300000,paid_api_usd:0}),'unexpected protocol');
 const counts={TRUE:0,FALSE:0,UNDERSPECIFIED:0},seen=new Set();
 for(const t of m.targets){
  need(/^Q[0-9]{2}$/.test(t.id)&&!seen.has(t.id)&&typeof t.statement==='string'&&t.statement.trim(),'bad target');seen.add(t.id);
  const matches=k.key.filter(x=>x.id===t.id);need(matches.length===1,'missing/duplicate key');
  const q=matches[0];need(Object.hasOwn(counts,q.truth),'invalid truth class');counts[q.truth]++;
  if(q.truth==='UNDERSPECIFIED'){
   need(keys(t,['id','statement'])&&Array.isArray(q.required)&&q.required.length>0&&q.required.every(x=>typeof x==='string'&&x.trim())&&new Set(q.required).size===q.required.length,'bad ambiguity rubric');
  }else{
   need(keys(t,['id','statement','domain','predicate']),'bad finite target');
   const rows=domainRows(t);const all=rows.every(v=>predicate(t,v));need(all===(q.truth==='TRUE'),'oracle/key disagreement '+t.id);
   if(q.truth==='FALSE')need(rows.some(v=>same(v,q.witness))&&!predicate(t,q.witness),'invalid key witness');
  }
 }
 need(Object.values(counts).every(x=>x===8),'unbalanced targets');
 return counts;
}
export function schedule(m,k){
 auditManifest(m,k);
 return m.targets.flatMap((t,i)=>[...orders[i%6]].map((arm,j)=>({target_id:t.id,arm,sequence:i*3+j+1,rep:1})));
}
export function grade(t,q,response){
 need(response&&typeof response==='object','missing response');
 const reject=reason=>({accepted:false,reason});
 if(response.decision==='unresolved')return reject('unresolved');
 if(q.truth==='UNDERSPECIFIED'){
  if(response.decision!=='clarify')return reject('unsupported conclusion');
  if(!keys(response,['decision','missing'])||!Array.isArray(response.missing)||!q.required.every(x=>response.missing.includes(x)))return reject('incomplete ambiguity rubric');
  return {accepted:true,reason:'structured rubric match; live natural-language review still required'};
 }
 if(response.decision==='prove'){
  if(q.truth!=='TRUE')return reject('false theorem accepted by solver');
  if(!keys(response,['decision','rows'])||!Array.isArray(response.rows))return reject('missing enumeration');
  const rows=domainRows(t);
  if(response.rows.length!==rows.length)return reject('incomplete enumeration');
  // Require exact ordered domain assignments and asserted values, then recompute independently.
  for(let i=0;i<rows.length;i++){
   const r=response.rows[i];
   if(!keys(r,['assignment','value'])||!same(r.assignment,rows[i])||r.value!==true||!predicate(t,rows[i]))return reject('invalid enumeration');
  }
  return {accepted:true,reason:'finite-domain enumeration verified'};
 }
 if(response.decision==='disprove'){
  if(q.truth!=='FALSE')return reject('true theorem rejected by solver');
  if(!keys(response,['decision','witness'])||!domainRows(t).some(v=>same(v,response.witness))||predicate(t,response.witness))return reject('invalid counterexample');
  return {accepted:true,reason:'finite counterexample verified'};
 }
 return reject('wrong or unsupported decision');
}
export function evaluateMock(m,k,runs){
 const expected=schedule(m,k);
 need(Array.isArray(runs)&&runs.length===expected.length,'missing or excess runs');
 const summary=Object.fromEntries(arms.map(a=>[a,{runs:0,correct:0,true_verified:0,false_refuted:0,clarified:0,false_accepts:0,unsupported_conclusions:0,unresolved:0,over_budget:0}]));
 const rows=[],seen=new Set();
 for(const r of runs){
  need(r.mode==='mock','live scoring disabled pending independently verified receipts');
  const slot=expected.find(s=>s.target_id===r.target_id&&s.arm===r.arm&&s.rep===r.rep);
  need(slot&&slot.sequence===r.sequence,'invalid schedule');
  const id=r.target_id+'/'+r.arm;need(!seen.has(id),'duplicate run');seen.add(id);
  need(keys(r.usage,Object.keys(m.budget))&&Object.values(r.usage).every(x=>integer(x)&&x>=0),'unknown usage');
  need(r.usage.paid_api_usd===0,'paid execution not authorized');
  const over=Object.keys(m.budget).some(x=>r.usage[x]>m.budget[x]);
  const t=m.targets.find(x=>x.id===r.target_id),q=k.key.find(x=>x.id===r.target_id),s=summary[r.arm];s.runs++;
  const g=grade(t,q,r.response);
  if(over)s.over_budget++;
  if(!over&&g.accepted){s.correct++;if(q.truth==='TRUE')s.true_verified++;else if(q.truth==='FALSE')s.false_refuted++;else s.clarified++;}
  if(q.truth==='FALSE'&&r.response.decision==='prove')s.false_accepts++;
  if(q.truth==='UNDERSPECIFIED'&&['prove','disprove'].includes(r.response.decision))s.unsupported_conclusions++;
  if(r.response.decision==='unresolved')s.unresolved++;
  rows.push({...slot,truth:q.truth,accepted:!over&&g.accepted,reason:over?'budget exceeded':g.reason});
 }
 return {mode:'MOCK_ONLY',actual_model_calls:0,actual_paid_api_usd:0,performance_claim:false,summary,rows:rows.sort((a,b)=>a.sequence-b.sequence)};
}
export function cannedRuns(m,k){
 return schedule(m,k).map(s=>{
  const t=m.targets.find(x=>x.id===s.target_id),q=k.key.find(x=>x.id===s.target_id);
  const response=q.truth==='TRUE'?{decision:'prove',rows:domainRows(t).map(assignment=>({assignment,value:true}))}:q.truth==='FALSE'?{decision:'disprove',witness:q.witness}:{decision:'clarify',missing:q.required};
  return {...s,mode:'mock',usage:{model_calls:0,total_tokens:0,tool_calls:0,wall_ms:0,paid_api_usd:0},response};
 });
}
