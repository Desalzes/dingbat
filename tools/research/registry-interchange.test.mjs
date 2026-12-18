import test from 'node:test';
import assert from 'node:assert/strict';
import {ingest,lookup,dependencyHints} from './registry-interchange.mjs';
export const fixtures=()=>{
 const h='a'.repeat(40),m={repo:'fixture/calc',commit:h,edition:'fixture',lean_version:'4.36.0',mathlib_commit:h,modules:['Demo'],exporter_commit:h,exporter_blob:h,exit_code:0};
 const row={name:'Demo.add_zero',module:'Demo',kind:'theorem',type:'∀ n : Nat, n + 0 = n',type_refs:['Nat'],body_refs:['Nat.add_zero'],body_available:true,axioms:[]};
 const other={...row,name:'Nat.add_zero',kind:'theorem',body_refs:[]};
 const log=(...rs)=>rs.map(r=>'CALC_JSON '+JSON.stringify(r)).join('\n');
 const bad=(name,fn)=>[name,fn,true];
 return [
 ['valid export',()=>{const s=ingest(log(row),m);if(s.records[0].reusable_as_verified||s.records[0].trust!=='EXPORTED_UNREVIEWED')throw Error('incorrect promotion')},false],
 ['stable ordering',()=>{if(JSON.stringify(ingest(log(row,other),m))!==JSON.stringify(ingest(log(other,row),m)))throw Error('unstable')},false],
 ['same name across revisions preserved',()=>{const a=ingest(log(row),m),b=ingest(log(row),{...m,commit:'b'.repeat(40)});if(lookup([a,b],row.name).length!==2)throw Error('dedup collision')},false],
 ['same export dependency',()=>{const d=dependencyHints(ingest(log(row,other),m),row.name);if(!d.some(x=>x.name===other.name&&x.resolution==='SAME_EXPORT'&&!x.verified)||!d.some(x=>x.name==='Nat'&&x.resolution==='EXTERNAL_UNRESOLVED'))throw Error('wrong resolution')},false],
 ['unexpected axiom flagged',()=>{const r=ingest(log({...row,axioms:['sorryAx','propext']}),m).records[0];if(r.unexpected_axioms.join()!=='sorryAx'||r.reusable_as_verified)throw Error('bad axiom policy')},false],
 ['missing body preserved',()=>{const r=ingest(log({...row,body_available:false,body_refs:[]}),m).records[0];if(r.body_available||r.reusable_as_verified)throw Error('bad body status')},false],
 bad('failed export',()=>ingest(log(row),{...m,exit_code:1})),
 bad('cancelled export',()=>ingest(log(row),{...m,exit_code:null})),
 bad('truthy exit code',()=>ingest(log(row),{...m,exit_code:'0'})),
 bad('unpinned commit',()=>ingest(log(row),{...m,commit:'main'})),
 bad('missing module',()=>ingest(log(row),{...m,modules:['Demo','Other']})),
 bad('foreign module',()=>ingest(log({...row,module:'Foreign'}),m)),
 bad('duplicate declaration',()=>ingest(log(row,row),m)),
 bad('malformed JSON',()=>ingest('CALC_JSON {',m)),
 bad('empty output',()=>ingest('warning only',m)),
 bad('body refs without body',()=>ingest(log({...row,body_available:false}),m)),
 bad('forged trust field',()=>ingest(log({...row,trust:'FORMAL_VERIFIED'}),m)),
 bad('duplicate references',()=>ingest(log({...row,type_refs:['Nat','Nat']}),m)),
 bad('nonboolean body flag',()=>ingest(log({...row,body_available:'false'}),m)),
 bad('unknown kind',()=>ingest(log({...row,kind:'verified'}),m)),
 bad('empty display type',()=>ingest(log({...row,type:' '}),m))
 ];
};
for(const [name,fn,bad] of fixtures())test(name,()=>bad?assert.throws(fn):assert.doesNotThrow(fn));
