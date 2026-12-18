import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync,writeFileSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawn} from 'node:child_process';
import {commitEvent,readLedger} from './coordination-store.mjs';
const event=(actor)=>({problem:'AC-001',seq:1,kind:'claim',actor,at:1,until:10,token:'token-'+actor,task:'pilot'});
const withDir=async fn=>{const dir=mkdtempSync(join(tmpdir(),'mw-ledger-'));try{await fn(join(dir,'ledger.json'));}finally{rmSync(dir,{recursive:true,force:true});}};
test('durable replay and stale revision',()=>withDir(path=>{
 commitEvent(path,'AC-001',0,event('a'));
 assert.equal(readLedger(path,'AC-001').state.lease.actor,'a');
 const bytes=readFileSync(path,'utf8');
 assert.throws(()=>commitEvent(path,'AC-001',0,event('b')),/revision conflict/);
 assert.equal(readFileSync(path,'utf8'),bytes);
}));
test('existing lock fails closed',()=>withDir(path=>{
 writeFileSync(path+'.lock','existing');
 assert.throws(()=>commitEvent(path,'AC-001',0,event('a')),/ledger locked/);
 assert.equal(readFileSync(path+'.lock','utf8'),'existing');
}));
test('two real processes, one winner',()=>withDir(async path=>{
 const url=new URL('./coordination-store.mjs',import.meta.url).href;
 const run=actor=>new Promise((resolve,reject)=>{
  const code='import {commitEvent} from '+JSON.stringify(url)+';try{commitEvent('+JSON.stringify(path)+',"AC-001",0,'+JSON.stringify(event(actor))+');}catch(e){console.error(e.message);process.exitCode=1;}';
  const child=spawn(process.execPath,['--input-type=module','-e',code],{stdio:'ignore'});
  child.on('error',reject);child.on('exit',code=>resolve(code));
 });
 const codes=await Promise.all([run('a'),run('b')]);
 assert.deepEqual(codes.sort(),[0,1]);assert.equal(readLedger(path,'AC-001').state.revision,1);
}));
