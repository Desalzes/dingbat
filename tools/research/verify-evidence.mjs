// MW-001A: verify capsule evidence against immutable local Git objects.
// This verifies identity, not mathematical validity or replay.
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve as resolvePath,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {validate} from './validate.mjs';

export function verifyEvidence(p,resolve){
 const errors=validate(p);
 if(errors.length)return errors;
 const source=p.evidence.find(e=>e.path===p.statement.source&&e.commit===p.statement.source_commit);
 if(!source)errors.push('statement source is not pinned in evidence');
 for(const e of p.evidence){
  try{
   const got=resolve(e.commit,e.path);
   if(got.type!=='blob'||got.sha!==e.blob_sha)errors.push('evidence mismatch: '+e.path+' @ '+e.commit);
  }catch(err){errors.push('unavailable evidence: '+e.path+' @ '+e.commit);}
 }
 return errors;
}
export function gitResolver(commit,path){
 const git=(args)=>execFileSync('git',args,{encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim();
 if(git(['cat-file','-t',commit])!=='commit')throw Error('not a commit');
 const sha=git(['rev-parse','--verify',commit+':'+path]);
 return {sha,type:git(['cat-file','-t',sha])};
}
// Dingbat migration: the private commits behind capsule pins do not exist here, so this resolver
// identifies evidence by content only. It hashes the file at `path` under `root` exactly as
// `git hash-object` would and ignores the commit. It proves identity of bytes, nothing more.
export function worktreeResolver(root='.'){
 const base=resolvePath(root);
 return (commit,path)=>{
  const full=resolvePath(base,path);
  if(!full.startsWith(base+sep))throw Error('path escapes root');
  const buf=readFileSync(full);
  const sha=createHash('sha1').update('blob '+buf.length+'\0').update(buf).digest('hex');
  return {sha,type:'blob'};
 };
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 try{
  const args=process.argv.slice(2),wt=args.includes('--worktree'),file=args.filter(a=>!a.startsWith('--'))[0];
  if(!file)throw Error('usage: node tools/research/verify-evidence.mjs [--worktree] <problem.json>');
  const errors=verifyEvidence(JSON.parse(readFileSync(file,'utf8')),wt?worktreeResolver('.'):gitResolver);
  if(errors.length){console.error(errors.join('\n'));process.exitCode=1;}
  else console.log(wt?'pinned evidence verified by content hash in this tree (identity only; not proof replay)':'pinned evidence verified (identity only; not proof replay)');
 }catch(e){console.error(e.message);process.exitCode=1;}
}
