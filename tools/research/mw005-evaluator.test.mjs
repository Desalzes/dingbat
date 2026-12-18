import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {auditManifest,schedule,grade,evaluateMock,cannedRuns} from './mw005-evaluator.mjs';
const m=JSON.parse(readFileSync(new URL('../../research/benchmarks/mw005-targets.json',import.meta.url),'utf8'));
const k=JSON.parse(readFileSync(new URL('../../research/benchmarks/mw005-key.json',import.meta.url),'utf8'));
export function fixtures(m,k){
 const clone=x=>JSON.parse(JSON.stringify(x));
 const check=(ok,msg)=>{if(!ok)throw Error(msg)};
 const runs=()=>cannedRuns(m,k);
 const slot=truth=>{const q=k.key.find(x=>x.truth===truth);return [m.targets.find(x=>x.id===q.id),q]};
 return [
 ['24 balanced labels',()=>check(Object.values(auditManifest(m,k)).every(x=>x===8),'unbalanced'),false],
 ['72 balanced arm slots',()=>{const s=schedule(m,k);check(s.length===72&&['A','B','C'].every(a=>s.filter(x=>x.arm===a).length===24),'slots')},false],
 ['equal arm positions',()=>{const s=schedule(m,k);check(['A','B','C'].every(a=>[0,1,2].every(p=>s.filter(x=>x.arm===a&&(x.sequence-1)%3===p).length===8)),'position bias')},false],
 ['canned end-to-end',()=>{const r=evaluateMock(m,k,runs());check(Object.values(r.summary).every(s=>s.correct===24&&s.true_verified===8&&s.false_refuted===8&&s.clarified===8)&&!r.performance_claim,'canned grading')},false],
 ['incorrect true label',()=>{const z=clone(k);z.key.find(x=>x.truth==='FALSE').truth='TRUE';auditManifest(m,z)},true],
 ['invalid key witness',()=>{const z=clone(k);z.key.find(x=>x.truth==='FALSE').witness={x:999};auditManifest(m,z)},true],
 ['missing enumeration',()=>{const [t,q]=slot('TRUE');check(!grade(t,q,{decision:'prove',rows:[]}).accepted,'accepted incomplete')},false],
 ['wrong assignment',()=>{const [t,q]=slot('TRUE');const r=runs().find(x=>x.target_id===t.id).response;r.rows[0].assignment={x:999};check(!grade(t,q,r).accepted,'accepted wrong assignment')},false],
 ['out-of-range witness',()=>{const [t,q]=slot('FALSE');check(!grade(t,q,{decision:'disprove',witness:{x:999}}).accepted,'accepted witness')},false],
 ['false proof counted',()=>{const z=runs(),r=z.find(x=>k.key.find(q=>q.id===x.target_id).truth==='FALSE');r.response={decision:'prove',rows:[]};check(evaluateMock(m,k,z).summary[r.arm].false_accepts===1,'missing false acceptance')},false],
 ['underspecified forced conclusion',()=>{const z=runs(),r=z.find(x=>k.key.find(q=>q.id===x.target_id).truth==='UNDERSPECIFIED');r.response={decision:'prove',rows:[]};check(evaluateMock(m,k,z).summary[r.arm].unsupported_conclusions===1,'missing unsupported conclusion')},false],
 ['incomplete clarification',()=>{const [t,q]=slot('UNDERSPECIFIED');check(!grade(t,q,{decision:'clarify',missing:[]}).accepted,'accepted ambiguity')},false],
 ['over budget retained',()=>{const z=runs();z[0].usage.total_tokens=8001;const s=evaluateMock(m,k,z).summary[z[0].arm];check(s.over_budget===1&&s.correct===23&&s.runs===24,'lost overbudget case')},false],
 ['paid budget rejected',()=>{const z=runs();z[0].usage.paid_api_usd=1;evaluateMock(m,k,z)},true],
 ['unknown usage rejected',()=>{const z=runs();z[0].usage.total_tokens=null;evaluateMock(m,k,z)},true],
 ['missing run rejected',()=>evaluateMock(m,k,runs().slice(1)),true],
 ['duplicate run rejected',()=>{const z=runs();z[1]=z[0];evaluateMock(m,k,z)},true],
 ['live scoring blocked',()=>{const z=runs();z[0].mode='live';evaluateMock(m,k,z)},true],
 ['schedule mismatch',()=>{const z=runs();z[0].sequence=999;evaluateMock(m,k,z)},true],
 ['deterministic replay',()=>check(JSON.stringify(evaluateMock(m,k,runs()))===JSON.stringify(evaluateMock(m,k,runs())),'nondeterministic'),false]
 ];
}
for(const [name,fn,bad] of fixtures(m,k))test(name,()=>bad?assert.throws(fn):assert.doesNotThrow(fn));
