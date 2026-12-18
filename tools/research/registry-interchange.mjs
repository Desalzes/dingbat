// MW-003 interchange adapter for issue #2 CALC_JSON exporter.
// No database, network, proof promotion or semantic equivalence inference.
const need=(x,m)=>{if(!x)throw Error(m)};
const str=x=>typeof x==='string'&&x.trim().length>0;
const sha=x=>typeof x==='string'&&/^[a-f0-9]{40}$/.test(x);
const list=x=>Array.isArray(x)&&x.every(str)&&new Set(x).size===x.length;
const sort=x=>[...x].sort();
const kinds=['axiom','definition','theorem','opaque','quotient','inductive','constructor','recursor'];
const standard=new Set(['propext','Classical.choice','Quot.sound']);
const keys=(o,k)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===k.slice().sort().join('|');
export function ingest(log,manifest){
 need(typeof log==='string','invalid log');
 need(keys(manifest,['repo','commit','edition','lean_version','mathlib_commit','modules','exporter_commit','exporter_blob','exit_code']),'invalid manifest fields');
 need(str(manifest.repo)&&sha(manifest.commit)&&str(manifest.edition)&&str(manifest.lean_version)&&sha(manifest.mathlib_commit)&&sha(manifest.exporter_commit)&&sha(manifest.exporter_blob),'missing immutable provenance');
 need(list(manifest.modules)&&manifest.modules.length>0,'invalid module list');
 need(manifest.exit_code===0,'export not successful');
 const rows=[],seen=new Set(),modules=new Set();
 for(const line of log.split(/\r?\n/)){
  if(!line.startsWith('CALC_JSON '))continue;
  const r=JSON.parse(line.slice(10));
  need(keys(r,['name','module','kind','type','type_refs','body_refs','body_available','axioms']),'invalid declaration fields');
  need(str(r.name)&&str(r.type)&&manifest.modules.includes(r.module)&&kinds.includes(r.kind),'invalid declaration');
  need(!seen.has(r.name),'duplicate declaration '+r.name);seen.add(r.name);modules.add(r.module);
  need(list(r.type_refs)&&list(r.body_refs)&&list(r.axioms)&&typeof r.body_available==='boolean','invalid references or body flag');
  need(r.body_available||r.body_refs.length===0,'body references without body');
  const unexpected=r.axioms.filter(a=>!standard.has(a));
  rows.push({identity:{repo:manifest.repo,commit:manifest.commit,edition:manifest.edition,lean_version:manifest.lean_version,mathlib_commit:manifest.mathlib_commit,name:r.name},
   module:r.module,kind:r.kind,display_type:r.type,type_refs:sort(r.type_refs),body_refs:sort(r.body_refs),body_available:r.body_available,
   reported_axioms:sort(r.axioms),unexpected_axioms:sort(unexpected),trust:'EXPORTED_UNREVIEWED',reusable_as_verified:false});
 }
 need(rows.length>0,'empty export');
 need(manifest.modules.every(m=>modules.has(m)),'requested module missing from export');
 rows.sort((a,b)=>a.identity.name<b.identity.name?-1:a.identity.name>b.identity.name?1:0);
 return {schema_version:1,provenance:{...manifest,modules:sort(manifest.modules)},records:rows};
}
export function lookup(snapshots,name){
 need(str(name)&&Array.isArray(snapshots),'invalid lookup');
 return snapshots.flatMap(s=>s.records.filter(r=>r.identity.name===name));
}
export function dependencyHints(snapshot,name){
 const r=snapshot.records.find(r=>r.identity.name===name);
 need(r,'unknown declaration');
 const local=new Set(snapshot.records.map(x=>x.identity.name));
 return [...new Set([...r.type_refs,...r.body_refs])].sort().map(ref=>({name:ref,type_ref:r.type_refs.includes(ref),body_ref:r.body_refs.includes(ref),resolution:local.has(ref)?'SAME_EXPORT':'EXTERNAL_UNRESOLVED',verified:false}));
}
