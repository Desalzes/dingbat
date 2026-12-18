// MW-001A structural validator. Does not verify mathematical claims or evidence contents.
import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
// Restricted schema checker for the keywords used by problem-v1.
// Unknown validation keywords fail closed.
const schema=JSON.parse(readFileSync(new URL('../../schemas/problem-v1.schema.json',import.meta.url),'utf8'));
export function schemaErrors(value,root=schema){
 const errors=[];
 const keywords=new Set(['$schema','$defs','$ref','title','type','required','properties','const','enum','minLength','pattern','minItems','uniqueItems','items']);
 function visit(v,s,path){
  for(const key of Object.keys(s))if(!keywords.has(key))errors.push(path+': unsupported schema keyword '+key);
  if(s.$ref){const target=s.$ref.startsWith('#/$defs/')&&root.$defs?.[s.$ref.slice(8)];if(!target)errors.push(path+': unresolved schema reference');else visit(v,target,path);return;}
  const types={object:x=>x!==null&&typeof x==='object'&&!Array.isArray(x),array:Array.isArray,string:x=>typeof x==='string',boolean:x=>typeof x==='boolean'};
  if(s.type&&(!types[s.type]||!types[s.type](v))){errors.push(path+': expected '+s.type);return;}
  if(Object.hasOwn(s,'const')&&v!==s.const)errors.push(path+': invalid constant');
  if(s.enum&&!s.enum.includes(v))errors.push(path+': invalid enum');
  if(typeof v==='string'){if(s.minLength!==undefined&&[...v].length<s.minLength)errors.push(path+': too short');if(s.pattern&&!new RegExp(s.pattern,'u').test(v))errors.push(path+': invalid pattern');}
  if(Array.isArray(v)){if(s.minItems!==undefined&&v.length<s.minItems)errors.push(path+': too few items');if(s.uniqueItems&&new Set(v.map(x=>JSON.stringify(x))).size!==v.length)errors.push(path+': duplicate items');if(s.items)v.forEach((x,i)=>visit(x,s.items,path+'['+i+']'));}
  if(types.object(v)){for(const k of s.required??[])if(!Object.hasOwn(v,k))errors.push(path+': missing '+k);for(const [k,sub] of Object.entries(s.properties??{}))if(Object.hasOwn(v,k))visit(v[k],sub,path+'.'+k);}
 }
 visit(value,root,'$');return errors;
}
export function validate(p){
 const shape=schemaErrors(p);if(shape.length)return shape;
 const errors=[]; const fail=m=>errors.push(m);const hex=s=>typeof s==="string"&&/^[a-f0-9]{40}$/.test(s);
 if(!p||typeof p!=="object"||Array.isArray(p))return ["problem must be an object"];
 if(p.schema_version!==1)fail("schema version");
 if(!/^[A-Z]+-[0-9]+[A-Z]?$/.test(p.id??""))fail("problem id");
 if(!["CONJECTURED","EMPIRICAL","PROOF_CANDIDATE","REFEREED","FORMAL_VERIFIED","REFUTED","UNRESOLVED"].includes(p.status))fail("claim status");
 if(typeof p.statement?.text!=="string"||!p.statement.text.trim()||!hex(p.statement?.source_commit))fail("frozen target provenance");
 if(!Array.isArray(p.evidence)||!p.evidence.length)fail("missing evidence");
 else for(const e of p.evidence){if(!e||typeof e.path!=="string"||!e.path||e.path.startsWith("/")||e.path.split("/").includes("..")||!hex(e.commit)||!hex(e.blob_sha)||typeof e.replayed!=="boolean")fail("invalid evidence reference");}
 const nodes=p.graph?.nodes;if(!Array.isArray(nodes)||!nodes.length)return [...errors,"missing graph nodes"];
 const m=new Map();
 for(const n of nodes){if(!n||typeof n.id!=="string"||!n.id){fail("invalid node");continue}if(m.has(n.id))fail("duplicate node "+n.id);m.set(n.id,n);if(!["AND","OR"].includes(n.kind)||!["OPEN","FAILED","VERIFIED"].includes(n.status)||!Array.isArray(n.children))fail("invalid node "+n.id);}
 const root=m.get(p.graph.root);if(!root||root.kind!=="OR")fail("invalid root");
 const color=new Map();
 function visit(id){if(color.get(id)===1){fail("cycle "+id);return}if(color.get(id)===2)return;const n=m.get(id);if(!n){fail("missing child "+id);return}color.set(id,1);const children=Array.isArray(n.children)?n.children:[];if(new Set(children).size!==children.length)fail("duplicate edge "+id);if(n.kind==="AND"&&!children.length)fail("empty AND "+id);for(const c of children){const k=m.get(c);if(k&&k.kind===n.kind)fail("nonalternating edge "+id);visit(c)}if(n.status==="VERIFIED"){if(n.kind==="AND"&&(!n.composition_evidence||!children.every(c=>m.get(c)?.status==="VERIFIED")))fail("unchecked composition "+id);if(n.kind==="OR"&&children.length&&!children.some(c=>m.get(c)?.status==="VERIFIED"))fail("unsolved OR "+id);if(!children.length&&!n.verification_evidence)fail("unverified leaf "+id);}color.set(id,2);}
 if(root)visit(root.id);for(const id of m.keys())if(!color.has(id)){fail("unreachable "+id);visit(id)}
 if(p.status==="FORMAL_VERIFIED"&&(root?.status!=="VERIFIED"||p.statement?.status!=="ALIGNED"||p.formal_audit?.kernel_replayed!==true||p.formal_audit?.axioms_reviewed!==true||p.formal_audit?.independent_review!==true))fail("formal promotion gates missing");
 return errors;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const path = process.argv[2];
  if (!path) { console.error('usage: node tools/research/validate.mjs <problem.json>'); process.exitCode=2; }
  else { try { const errors=validate(JSON.parse(readFileSync(path,'utf8'))); if(errors.length){console.error(errors.join('\n'));process.exitCode=1;}else console.log('structurally valid (not a mathematical verification)'); } catch(e){console.error(e.message);process.exitCode=1;} }
}
