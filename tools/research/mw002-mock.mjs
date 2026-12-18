// MW-002 offline smoke only. No subprocess, credentials, network or live model adapter.
// Mock receipt semantics are deliberately separate from a Lean proof verdict.
const must=(ok,msg)=>{if(!ok)throw Error(msg)};
const sha=s=>typeof s==='string'&&/^[a-f0-9]{40}$/.test(s);
const str=s=>typeof s==='string'&&s.trim().length>0;
const keys=(o,expected)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===expected.slice().sort().join('|');
export function preflight(m){
 must(keys(m,['schema_version','id','execution','allow_paid_api','allow_network','allow_live_models','pins','roles','limits','targets']),'unexpected manifest fields');
 must(m.schema_version===1&&m.id==='MW-002-offline-pilot','unsupported pilot');
 must(m.execution==='mock-only'&&m.allow_paid_api===false&&m.allow_network===false&&m.allow_live_models===false,'offline policy required');
 must(keys(m.limits,['max_calls','max_attempts','paid_api_usd'])&&m.limits.paid_api_usd===0&&m.limits.max_calls===3&&m.limits.max_attempts===1,'fixed pilot budget required');
 must(Array.isArray(m.roles)&&m.roles.length===3&&m.roles.every((r,i)=>keys(r,['id','provider'])&&r.id===['author','referee','kernel'][i]&&r.provider==='mock'),'mock roles only');
 must(Array.isArray(m.pins)&&m.pins.length===4&&m.pins.every(p=>keys(p,['repo','commit','path','blob_sha'])&&str(p.repo)&&str(p.path)&&sha(p.commit)&&sha(p.blob_sha)),'invalid upstream pins');
 must(new Set(m.pins.map(p=>p.repo+'/'+p.path)).size===4,'duplicate upstream pins');
 must(Array.isArray(m.targets)&&m.targets.length===4&&new Set(m.targets.map(t=>t.id)).size===4,'fixed targets required');
 for(const t of m.targets){
  must(str(t.id)&&str(t.statement)&&['TRUE','FALSE','UNDERSPECIFIED'].includes(t.classification)&&typeof t.candidate==='string'&&['accept','reject','unresolved'].includes(t.oracle),'malformed target');
  must(t.candidate_statement===undefined||str(t.candidate_statement),'malformed candidate statement');
 }
 return true;
}
export function runMock(m,t){
 preflight(m);must(m.targets.includes(t),'target not in manifest');
 const receipts=[];const record=(role,result)=>{must(receipts.length<m.limits.max_calls,'mock call budget exceeded');receipts.push({role,provider:'mock',result});};
 const end=(decision,reason)=>({target_id:t.id,decision,reason,receipts,formal_verified:false,actual_model_calls:0,actual_paid_api_usd:0});
 if(t.classification==='UNDERSPECIFIED')return end('unresolved','specification incomplete');
 if(!str(t.candidate))return end('unresolved','candidate absent');
 const candidateStatement=t.candidate_statement??t.statement;
 record('author',{statement:candidateStatement,proof:t.candidate});
 const aligned=candidateStatement===t.statement;
 record('referee',{aligned});
 if(!aligned)return end('reject','literal statement drift');
 // Deliberate canned controls, not Lean or a general-purpose theorem prover.
 const known=t.statement==='∀ n : Nat, n + 0 = n'&&t.candidate==='by intro n; exact Nat.add_zero n';
 const falseControl=t.statement==='∀ n : Nat, n + 1 = n';
 const result=known?'mock-accept':falseControl?'mock-reject':'mock-unknown';
 record('kernel',{result});
 return end(known?'accept':falseControl?'reject':'unresolved','canned mock outcome; kernel not executed');
}
export function smoke(m){
 preflight(m);return m.targets.map(t=>{const r=runMock(m,t);return {...r,expected:t.oracle,passed:r.decision===t.oracle};});
}
