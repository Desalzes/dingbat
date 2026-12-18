import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {verifyEvidence} from './verify-evidence.mjs';
const pilot=JSON.parse(readFileSync(new URL('../../research/problems/AC-001/problem.json',import.meta.url),'utf8'));
const pinned=(c,p)=>{const e=pilot.evidence.find(e=>e.commit===c&&e.path===p);if(!e)throw Error('missing');return {sha:e.blob_sha,type:'blob'}};
const tests=[
 ['known pins',q=>{},pinned,false],
 ['unavailable',q=>{},()=>{throw Error('missing')},true],
 ['mismatch',q=>{},()=>({sha:'0'.repeat(40),type:'blob'}),true],
 ['wrong object type',q=>{},(c,p)=>({...pinned(c,p),type:'tree'}),true],
 ['unlisted statement source',q=>q.statement.source='missing.md',pinned,true]
];
for(const [name,mut,resolver,bad] of tests)test(name,()=>{const q=structuredClone(pilot);mut(q);assert.equal(verifyEvidence(q,resolver).length>0,bad)});
