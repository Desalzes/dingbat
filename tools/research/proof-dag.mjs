// MW-004 finite Boolean control. No Lean proof or real registry trust promotion.
// All successful judgments are recomputed by exhaustive finite truth tables.
const need=(x,m)=>{if(!x)throw Error(m)};
const id=x=>typeof x==='string'&&/^[A-Za-z][A-Za-z0-9_]{0,63}$/.test(x);
const order=(a,b)=>a<b?-1:a>b?1:0;
const MAX_ATOMS=10,MAX_NODES=128,MAX_DEPTH=32;
function inspect(f,atoms,depth=0){
 need(depth<=MAX_DEPTH,'formula depth cap');
 if(typeof f==='boolean')return;
 if(typeof f==='string'){need(id(f),'invalid atom');atoms.add(f);need(atoms.size<=MAX_ATOMS,'atom cap');return;}
 need(Array.isArray(f),'invalid formula');
 const [op,...args]=f;
 need((op==='not'&&args.length===1)||(['and','or','imp'].includes(op)&&args.length===2),'invalid connective');
 for(const a of args)inspect(a,atoms,depth+1);
}
function evaluate(f,v){
 if(typeof f==='boolean')return f;
 if(typeof f==='string')return v[f];
 const [op,a,b]=f;
 if(op==='not')return !evaluate(a,v);
 if(op==='and')return evaluate(a,v)&&evaluate(b,v);
 if(op==='or')return evaluate(a,v)||evaluate(b,v);
 return !evaluate(a,v)||evaluate(b,v);
}
function prepare(plan){
 need(plan&&Array.isArray(plan.assumptions)&&plan.assumptions.length<=32&&Array.isArray(plan.nodes)&&plan.nodes.length>0&&plan.nodes.length<=MAX_NODES,'invalid plan');
 const atoms=new Set(),map=new Map(),parents=new Map();
 for(const a of plan.assumptions)inspect(a,atoms);
 for(const n of plan.nodes){
  need(n&&id(n.id)&&!map.has(n.id)&&['OR','AND'].includes(n.kind)&&Array.isArray(n.children)&&new Set(n.children).size===n.children.length,'invalid/duplicate node');
  need(!Object.hasOwn(n,'status')&&!Object.hasOwn(n,'verified')&&!Object.hasOwn(n,'receipt'),'caller verdict forbidden');
  if(n.kind==='OR')inspect(n.target,atoms);
  else need(n.children.length>0&&!Object.hasOwn(n,'target'),'invalid AND route');
  map.set(n.id,n);
 }
 need(map.get(plan.root)?.kind==='OR','invalid root');
 for(const n of map.values())for(const c of n.children){
  need(map.has(c)&&map.get(c).kind!==n.kind,'missing/nonalternating child');
  parents.set(c,(parents.get(c)??0)+1);
 }
 for(const n of map.values())if(n.kind==='AND')need(parents.get(n.id)===1,'AND route must have exactly one target');
 const color=new Map();
 function visit(x){need(color.get(x)!==1,'cycle');if(color.get(x)===2)return;color.set(x,1);for(const c of map.get(x).children)visit(c);color.set(x,2);}
 visit(plan.root);need(color.size===map.size,'unreachable node');
 return {map,atoms:[...atoms].sort(order)};
}
function truthCheck(assumptions,target,atoms,budget){
 let applicable=0;
 for(let mask=0;mask<2**atoms.length;mask++){
  if(budget.used>=budget.limit)return {status:'BUDGET'};
  budget.used++;
  const v=Object.create(null);atoms.forEach((a,i)=>v[a]=Boolean(mask&(1<<i)));
  if(assumptions.every(a=>evaluate(a,v))){
   applicable++;
   if(!evaluate(target,v))return {status:'COUNTEREXAMPLE',valuation:{...v}};
  }
 }
 return {status:'CHECKED',applicable,vacuous:applicable===0};
}
// Plan shape is fixed before a run. Goal and route statuses are derived, never input.
// Cache is local to this run; no untrusted precomputed verdicts can enter.
export function solve(plan,limit=100000){
 need(Number.isSafeInteger(limit)&&limit>=0&&limit<=1000000,'invalid budget');
 const {map,atoms}=prepare(plan),budget={used:0,limit},results=new Map(),lemmas=new Map();
 let reuse=0;
 function goal(x){
  if(results.has(x))return results.get(x);
  const n=map.get(x),key=JSON.stringify([plan.assumptions,n.target]);
  const save=r=>{results.set(x,r);if(r.status==='CHECKED')lemmas.set(key,x);return r};
  if(lemmas.has(key)){reuse++;const from=lemmas.get(key);return save({status:'CHECKED',method:'exact-context-reuse',from,vacuous:results.get(from).vacuous});}
  if(!n.children.length)return save({...truthCheck(plan.assumptions,n.target,atoms,budget),method:'finite-leaf'});
  for(const routeId of n.children){
   const route=map.get(routeId),children=route.children.map(goal);
   let rr;
   if(children.some(c=>c.status==='COUNTEREXAMPLE'))rr={status:'FAILED_ROUTE',reason:'false premise'};
   else if(children.some(c=>c.status!=='CHECKED'))rr={status:'BLOCKED_ROUTE',reason:'unchecked premise'};
   else{
    const premise=route.children.map(c=>map.get(c).target);
    const check=truthCheck([...plan.assumptions,...premise],n.target,atoms,budget);
    rr=check.status==='CHECKED'?{...check,method:'finite-composition'}:check.status==='COUNTEREXAMPLE'?{...check,status:'FAILED_ROUTE',reason:'composition counterexample'}:{status:'BLOCKED_ROUTE',reason:'budget'};
   }
   results.set(routeId,rr);
   if(rr.status==='CHECKED')return save({status:'CHECKED',method:'checked-route',route:routeId,vacuous:rr.vacuous});
  }
  return save({status:'UNRESOLVED',method:'no checked alternative'});
 }
 const root=goal(plan.root);
 return {domain:'BOUNDED_BOOLEAN_ONLY',formal_verified:false,root,valuation_checks:budget.used,reused_judgments:reuse,nodes:Object.fromEntries([...map.keys()].sort(order).map(x=>[x,results.get(x)??{status:'NOT_VISITED'}]))};
}
// Deterministic syntactic conjunction decomposition, not general mathematical invention.
export function decomposeConjunction(target,assumptions=[]){
 const nodes=[];let next=0;
 function build(f){
  const x='G'+(++next),n={id:x,kind:'OR',target:f,children:[]};nodes.push(n);
  if(Array.isArray(f)&&f[0]==='and'&&f.length===3){
   const p='P'+(++next);n.children.push(p);
   const r={id:p,kind:'AND',children:[]};nodes.push(r);r.children.push(build(f[1]),build(f[2]));
  }
  return x;
 }
 const atoms=new Set();inspect(target,atoms);const root=build(target);
 const plan={root,assumptions,nodes};prepare(plan);return plan;
}
