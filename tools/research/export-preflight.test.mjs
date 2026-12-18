import test from 'node:test';
import assert from 'node:assert/strict';
import {audit} from './export-preflight.mjs';
export function fixtures(){
 const pin='a'.repeat(40),file={path:'README.md',blob_sha:pin,rights:'UNREVIEWED',privacy:'UNREVIEWED',release:'HOLD'};
 const m={schema_version:1,publication_authorized:false,files:[file]};
 const e={path:file.path,blob_sha:pin,kind:'regular-text',content:'Clean mathematical example.'};
 const check=(x,msg)=>{if(!x)throw Error(msg)};
 const finding=(entries,code)=>check(audit(m,entries).findings.some(f=>f.code===code),'missing '+code);
 return [
 ['clean stays unauthorized',()=>{const r=audit(m,[e]);check(r.preliminary_scan_pass&&!r.release_authorized,'release incorrectly authorized')},false],
 ['missing file',()=>finding([],'MISSING'),false],
 ['unlisted file',()=>finding([e,{...e,path:'other.txt'}],'UNLISTED'),false],
 ['changed blob',()=>finding([{...e,blob_sha:'b'.repeat(40)}],'PIN_MISMATCH'),false],
 ['symlink',()=>finding([{...e,kind:'symlink'}],'NONREGULAR_OR_BINARY'),false],
 ['binary text',()=>finding([{...e,content:'abc'+String.fromCharCode(0)}],'NON_TEXT'),false],
 ['private key marker',()=>finding([{...e,content:'-----BEGIN PRIVATE KEY-----'}],'private-key-block'),false],
 ['credential assignment',()=>finding([{...e,content:'api_key = "synthetic_placeholder_12345"'}],'credential-assignment'),false],
 ['private repo',()=>finding([{...e,content:'Desalzes/Calc_Theory'}],'private-repository'),false],
 ['private workspace',()=>finding([{...e,content:'https://chatgpt.com/space/example'}],'private-workspace'),false],
 ['local path',()=>finding([{...e,content:'~/projects/example'}],'machine-path'),false],
 ['credential prefix',()=>finding([{...e,content:'ghp_'+'x'.repeat(24)}],'credential-prefix'),false],
 ['path escape',()=>audit(m,[{...e,path:'../README.md'}]),true],
 ['git metadata',()=>audit(m,[{...e,path:'.git/config'}]),true],
 ['duplicate entries',()=>audit(m,[e,e]),true],
 ['forged approval',()=>audit({...m,publication_authorized:true},[e]),true],
 ['forged rights',()=>audit({...m,files:[{...file,rights:'APPROVED'}]},[e]),true]
 ];
}
for(const [name,fn,bad] of fixtures())test(name,()=>bad?assert.throws(fn):assert.doesNotThrow(fn));
