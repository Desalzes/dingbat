// Independent 3-atom bitset oracle for the bounded Boolean DAG pilot.
// Fixed enumeration; not a benchmark of Lean, LLMs or general mathematics.
import {solve,decomposeConjunction} from './proof-dag.mjs';
const bits={a:0xaa,b:0xcc,c:0xf0};
function mask(f){
 if(f===true)return 255;if(f===false)return 0;if(typeof f==='string')return bits[f];
 const [op,x,y]=f,a=mask(x),b=y===undefined?0:mask(y);
 switch(op){case 'not':return 255^a;case 'and':return a&b;case 'or':return a|b;case 'imp':return (255^a)|b;default:throw Error('oracle connective');}
}
const forms=['a','b','c',true,false,['not','a'],['imp','a','b'],['or','b','c']];
export function campaign(){
 let checked=0,counterexamples=0,unresolved=0,falseAccepts=0,unexpected=0,reuse=0,cases=0;
 for(const a of forms)for(const b of forms)for(const context of forms){
  const target=['and',a,b],assumptions=[context],truth=(mask(context)&(255^mask(target)))===0;
  const p=decomposeConjunction(target,assumptions);
  const s=solve(p);
  cases++;reuse+=s.reused_judgments;
  if(s.root.status==='CHECKED'){checked++;if(!truth)falseAccepts++;}
  else if(s.root.status==='COUNTEREXAMPLE')counterexamples++;
  else unresolved++;
  if((s.root.status==='CHECKED')!==truth)unexpected++;
 }
 return {cases,checked,counterexamples,unresolved,falseAccepts,unexpected,reused_judgments:reuse,formal_verified:false};
}
