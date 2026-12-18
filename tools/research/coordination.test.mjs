import test from 'node:test';
import assert from 'node:assert/strict';
import {replay,append} from './coordination.mjs';
export const fixtures=()=>{
 const problem='AC-001', pin={path:'research/pilot.md',commit:'a'.repeat(40),blob_sha:'b'.repeat(40)}, result={...pin,blob_sha:'c'.repeat(40)};
 const ev=(seq,kind,actor,at,fields={})=>({problem,seq,kind,actor,at,...fields});
 const claim=ev(1,'claim','solver',10,{token:'lease-1',until:20,task:'G2'});
 const start=ev(2,'start','solver',11,{token:'lease-1',attempt:'A1',target:pin,approach:'edge factors'});
 const check=ev(3,'checkpoint','solver',12,{token:'lease-1',attempt:'A1',artifact:pin,next:'prove rank'});
 const take=ev(4,'claim','resumer',20,{token:'lease-2',until:30,task:'G2'});
 const resume=ev(5,'resume','resumer',21,{token:'lease-2',attempt:'A1',from_blob:pin.blob_sha,reason:'expired lease'});
 const finish=ev(6,'finish','resumer',22,{token:'lease-2',attempt:'A1',outcome:'CANDIDATE',artifact:result,summary:'paper proof'});
 const release=ev(7,'release','resumer',23,{token:'lease-2',next:'cold review'});
 const review=ev(8,'review','referee',24,{attempt:'A1',review:'R1',target_blob:pin.blob_sha,result_blob:result.blob_sha,verdict:'SUPPORT',artifact:pin,summary:'alignment only'});
 const base=[claim,start,check,take,resume,finish,release,review];
 const rejects=(name,events)=>[name,()=>replay(problem,events),true];
 return [
 ['interrupted attempt recovered',()=>{const s=replay(problem,base);if(s.attempts.A1.outcome!=='CANDIDATE'||s.reviews.R1.verdict!=='SUPPORT'||s.lease!==null||s.handoffs.length!==1)throw Error('incorrect recovery');},false],
 ['deterministic replay',()=>{if(JSON.stringify(replay(problem,base))!==JSON.stringify(replay(problem,base)))throw Error('nondeterministic');},false],
 rejects('duplicate live claim',[claim,{...take,seq:2,at:19}]),
 rejects('expired old owner',[claim,start,{...check,at:20}]),
 rejects('foreign owner',[claim,{...start,actor:'other'}]),
 rejects('reuse token',[claim,{...take,seq:2,token:'lease-1'}]),
 rejects('missing sequence',[claim,check]),
 rejects('clock rollback',[claim,{...start,at:9}]),
 rejects('duplicate attempt',[claim,start,{...start,seq:3}]),
 rejects('resume wrong blob',[claim,start,check,take,{...resume,from_blob:'d'.repeat(40)}]),
 rejects('finish without resume',[claim,start,check,take,{...finish,seq:5}]),
 rejects('author reviews',[...base.slice(0,7),{...review,actor:'resumer'}]),
 rejects('earlier contributor reviews',[...base.slice(0,7),{...review,actor:'solver'}]),
 rejects('review wrong target',[...base.slice(0,7),{...review,target_blob:'d'.repeat(40)}]),
 rejects('review wrong candidate',[...base.slice(0,7),{...review,result_blob:'d'.repeat(40)}]),
 rejects('failed attempt cannot be reviewed as candidate',[...base.slice(0,5),{...finish,outcome:'FAILED'},release,review]),
 rejects('duplicate review',[...base,{...review,seq:9}]),
 rejects('unsafe artifact',[claim,{...start,target:{...pin,path:'../outside'}}]),
 ['stale append revision',()=>append(problem,[claim],0,start),true],
 ['valid append',()=>{if(append(problem,[claim],1,start).length!==2)throw Error('bad append');},false]
 ];
};
for(const [name,fn,bad] of fixtures())test(name,()=>bad?assert.throws(fn):assert.doesNotThrow(fn));
