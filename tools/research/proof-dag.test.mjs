import test from 'node:test';
import assert from 'node:assert/strict';
import {solve,decomposeConjunction} from './proof-dag.mjs';
export const fixtures=()=>{
 const leaf=(id,target)=>({id,kind:'OR',target,children:[]});
 const route=(id,children)=>({id,kind:'AND',children});
 const root=(target,children)=>({id:'G',kind:'OR',target,children});
 const plan=(target,assumptions=[])=>({root:'G',assumptions,nodes:[leaf('G',target)]});
 const check=(x,msg)=>{if(!x)throw Error(msg)};
 const alternate={root:'G',assumptions:['a'],nodes:[root('a',['P1','P2']),route('P1',['B']),route('P2',['A']),leaf('B','b'),leaf('A','a')]};
 const invalidComposition={root:'G',assumptions:['a'],nodes:[root('b',['P']),route('P',['A']),leaf('A','a')]};
 return [
 ['true leaf',()=>check(solve(plan(['imp','a','a'])).root.status==='CHECKED','not checked'),false],
 ['false leaf',()=>check(solve(plan('a')).root.status==='COUNTEREXAMPLE','no witness'),false],
 ['conjunction decomposition',()=>check(solve(decomposeConjunction(['and','a','b'],['a','b'])).root.status==='CHECKED','no composition'),false],
 ['failed route then alternative',()=>{const s=solve(alternate);check(s.root.route==='P2'&&s.nodes.P1.status==='FAILED_ROUTE','bad alternative')},false],
 ['invalid composition',()=>{const s=solve(invalidComposition);check(s.root.status==='UNRESOLVED'&&s.nodes.P.status==='FAILED_ROUTE','unsound composition')},false],
 ['false premise never composes',()=>{const s=solve({...alternate,nodes:alternate.nodes.filter(x=>!['P2','A'].includes(x.id)).map(x=>x.id==='G'?{...x,children:['P1']}:x)});check(s.root.status==='UNRESOLVED','false premise accepted')},false],
 ['exact-context reuse',()=>{const s=solve(decomposeConjunction(['and','a','a'],['a']));check(s.reused_judgments===1&&s.root.status==='CHECKED','no reuse')},false],
 ['no cross-context cache',()=>{solve(plan('a',['a']));check(solve(plan('a')).root.status==='COUNTEREXAMPLE','context leak')},false],
 ['budget fail closed',()=>check(solve(plan(['imp','a','a']),0).root.status==='BUDGET','budget bypass'),false],
 ['deterministic replay',()=>check(JSON.stringify(solve(alternate))===JSON.stringify(solve(alternate)),'nondeterminism'),false],
 ['retry larger budget',()=>{check(solve(alternate,1).root.status==='UNRESOLVED','early check');check(solve(alternate,100).root.status==='CHECKED','retry failed')},false],
 ['vacuity flagged',()=>check(solve(plan('a',[false])).root.vacuous===true,'vacuity hidden'),false],
 ['vacuity preserved on reuse',()=>{const s=solve(decomposeConjunction(['and','a','a'],[false]));check(Object.values(s.nodes).some(n=>n.method==='exact-context-reuse'&&n.vacuous===true),'vacuity lost')},false],
 ['not formal',()=>check(solve(plan(true)).formal_verified===false,'formal promotion'),false],
 ['unvisited alternative preserved',()=>{const p={...alternate,nodes:alternate.nodes.map(x=>x.id==='G'?{...x,children:['P2','P1']}:x)};check(solve(p).nodes.P1.status==='NOT_VISITED','unexpected execution')},false],
 ['cycle',()=>solve({root:'G',assumptions:[],nodes:[root(true,['P']),route('P',['G'])]}),true],
 ['missing child',()=>solve({root:'G',assumptions:[],nodes:[root(true,['P'])]}),true],
 ['nonalternating',()=>solve({root:'G',assumptions:[],nodes:[root(true,['A']),leaf('A',true)]}),true],
 ['unreachable',()=>solve({root:'G',assumptions:[],nodes:[leaf('G',true),leaf('A',true)]}),true],
 ['caller verdict',()=>solve({root:'G',assumptions:[],nodes:[{...leaf('G',false),verified:true}]}),true],
 ['duplicate node',()=>solve({root:'G',assumptions:[],nodes:[leaf('G',true),leaf('G',false)]}),true],
 ['malformed connective',()=>solve(plan(['and','a'])),true],
 ['too many atoms',()=>solve(plan(true,Array.from({length:11},(_,i)=>'a'+i))),true],
 ['route with multiple targets',()=>solve({root:'G',assumptions:[],nodes:[root(true,['P']),route('P',['A','B']),{...leaf('A',true),children:['Q']},{...leaf('B',true),children:['Q']},route('Q',['C']),leaf('C',true)]}),true],
 ['negative budget',()=>solve(plan(true),-1),true]
 ];
};
for(const [name,fn,bad] of fixtures())test(name,()=>bad?assert.throws(fn):assert.doesNotThrow(fn));
