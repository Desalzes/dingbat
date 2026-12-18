import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {preflight,runMock,smoke} from './mw002-mock.mjs';
const manifest=JSON.parse(readFileSync(new URL('../../workflows/mw002-offline-pilot.json',import.meta.url),'utf8'));
const cases=[
 ['all frozen controls',m=>{const r=smoke(m);if(!r.every(x=>x.passed&&x.formal_verified===false&&x.actual_model_calls===0&&x.actual_paid_api_usd===0))throw Error('unexpected smoke result');},false],
 ['paid API',m=>{m.allow_paid_api=true;preflight(m)},true],
 ['live provider',m=>{m.roles[0].provider='codex';preflight(m)},true],
 ['network',m=>{m.allow_network=true;preflight(m)},true],
 ['live mode',m=>{m.execution='subscription';preflight(m)},true],
 ['truthy false flag',m=>{m.allow_live_models='false';preflight(m)},true],
 ['unknown manifest option',m=>{m.fallback='api';preflight(m)},true],
 ['budget increase',m=>{m.limits.max_calls=4;preflight(m)},true],
 ['nonzero paid budget',m=>{m.limits.paid_api_usd=1;preflight(m)},true],
 ['invalid pin',m=>{m.pins[0].commit='main';preflight(m)},true],
 ['duplicate pin',m=>{m.pins[1]=m.pins[0];preflight(m)},true],
 ['role substitution',m=>{m.roles[1].id='author';preflight(m)},true],
 ['unknown target',m=>runMock(m,{id:'unknown'}),true],
 ['drift never reaches kernel',m=>{const r=runMock(m,m.targets[2]);if(r.decision!=='reject'||r.receipts.some(x=>x.role==='kernel'))throw Error('drift escaped');},false],
 ['underspecified never invokes roles',m=>{const r=runMock(m,m.targets[3]);if(r.decision!=='unresolved'||r.receipts.length)throw Error('bad abstention');},false],
 ['unknown proof stays unresolved',m=>{m.targets[0].candidate='by trivial';if(runMock(m,m.targets[0]).decision!=='unresolved')throw Error('bad mock acceptance');},false]
];
for(const [name,fn,bad] of cases)test(name,()=>{const m=structuredClone(manifest);if(bad)assert.throws(()=>fn(m));else assert.doesNotThrow(()=>fn(m));});
