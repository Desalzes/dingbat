// Single-host, manager-operated atomic ledger store. Not a distributed lock.
import {openSync,closeSync,readFileSync,writeFileSync,fsyncSync,renameSync,unlinkSync,existsSync} from 'node:fs';
import {dirname,resolve} from 'node:path';
import {randomUUID} from 'node:crypto';
import {append,replay} from './coordination.mjs';

export function readLedger(path,problem){
 const events=existsSync(path)?JSON.parse(readFileSync(path,'utf8')):[];
 return {events,state:replay(problem,events)};
}
export function commitEvent(path,problem,expectedRevision,event){
 path=resolve(path);
 const lock=path+'.lock';let fd;
 // Failure to acquire is a conflict, never an excuse to break another writer's lock.
 try{fd=openSync(lock,'wx',0o600);}catch(e){if(e.code==='EEXIST')throw Error('ledger locked');throw e;}
 const temp=path+'.tmp-'+randomUUID();let tmpfd;
 try{
  writeFileSync(fd,JSON.stringify({pid:process.pid,created:new Date().toISOString()}));fsyncSync(fd);
  const {events}=readLedger(path,problem);
  const next=append(problem,events,expectedRevision,event);
  tmpfd=openSync(temp,'wx',0o600);
  writeFileSync(tmpfd,JSON.stringify(next,null,2)+'\n');fsyncSync(tmpfd);closeSync(tmpfd);tmpfd=undefined;
  renameSync(temp,path);
  // A failure after rename can mean commit succeeded; always reread before retry.
  const dirfd=openSync(dirname(path),'r');try{fsyncSync(dirfd);}finally{closeSync(dirfd);}
  return replay(problem,next);
 }finally{
  if(tmpfd!==undefined)closeSync(tmpfd);
  if(existsSync(temp))unlinkSync(temp);
  closeSync(fd);unlinkSync(lock);
 }
}
