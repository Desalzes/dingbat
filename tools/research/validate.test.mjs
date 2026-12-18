import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validate} from './validate.mjs';

const pilot=JSON.parse(readFileSync(new URL('../../research/problems/AC-001/problem.json', import.meta.url),'utf8'));
const fixtures=[
 ['pilot',q=>{},false],
 ['cycle',q=>q.graph.nodes[2].children=['P1'],true],
 ['missing child',q=>q.graph.nodes[1].children.push('X'),true],
 ['invalid promotion',q=>q.status='FORMAL_VERIFIED',true],
 ['bad evidence',q=>q.evidence[0].blob_sha='bad',true],
 ['duplicate id',q=>q.graph.nodes.push(q.graph.nodes[0]),true],
 ['unchecked composition',q=>q.graph.nodes[1].status='VERIFIED',true],
 ['orphan',q=>q.graph.nodes.push({id:'X',kind:'OR',status:'OPEN',children:[]}),true],
 ['alternation',q=>q.graph.nodes[0].children=['G2'],true],
 ['missing title',q=>delete q.title,true],
 ['numeric id',q=>q.id=123,true],
 ['invalid statement status',q=>q.statement.status='OTHER',true],
 ['missing statement source',q=>delete q.statement.source,true],
 ['missing evidence kind',q=>delete q.evidence[0].kind,true],
 ['numeric child',q=>q.graph.nodes[2].children=[3],true],
 ['non-string note',q=>q.graph.nodes[2].note=3,true],
 ['non-string verification evidence',q=>{q.graph.nodes[2].status='VERIFIED';q.graph.nodes[2].verification_evidence=true;},true],
 ['missing next',q=>delete q.next,true],
 ['unsafe evidence path',q=>q.evidence[0].path='..\\outside',true],
 ['unsafe statement path',q=>q.statement.source='a/../outside',true],
 ['fake formal audit',q=>{q.status='FORMAL_VERIFIED';q.statement.status='ALIGNED';for(const n of q.graph.nodes){n.status='VERIFIED';n.composition_evidence='synthetic';n.verification_evidence='synthetic';}q.formal_audit={kernel_replayed:'false',axioms_reviewed:'false',independent_review:'false'};},true],
 ['false formal flags',q=>{q.status='FORMAL_VERIFIED';q.statement.status='ALIGNED';for(const n of q.graph.nodes){n.status='VERIFIED';n.composition_evidence='synthetic';n.verification_evidence='synthetic';}q.formal_audit={kernel_replayed:false,axioms_reviewed:true,independent_review:true};},true]
];
for(const [name,mut,bad] of fixtures) test(name,()=>{
 const q=structuredClone(pilot);mut(q);
 assert.equal(validate(q).length>0,bad);
});
