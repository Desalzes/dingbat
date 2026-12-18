// MW-006 preliminary export guard. Never grants release authorization.
const need=(x,m)=>{if(!x)throw Error(m)};
const sha=x=>typeof x==='string'&&/^[0-9a-f]{40}$/.test(x);
const safePath=p=>typeof p==='string'&&/^[A-Za-z0-9._/-]+$/.test(p)&&p.split('/').every(x=>x&&x!=='.'&&x!=='..'&&x.toLowerCase()!=='.git');
const patterns=[
 ['private-key-block',/-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----/],
 ['credential-assignment',/\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[:=]\s*["']?[A-Za-z0-9_+\/-]{12,}/i],
 ['private-repository',/Desalzes\/Calc_Theory|github\.com\/Desalzes\//i],
 ['private-workspace',/chatgpt\.com\/space\//i],
 ['machine-path',/(?:\/home\/[^\s/]+\/|[A-Za-z]:\\Users\\|~\/projects\/)/i],
 ['credential-prefix',/\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,})\b/]
];
export function audit(manifest,entries){
 need(manifest?.schema_version===1&&manifest.publication_authorized===false&&Array.isArray(manifest.files)&&manifest.files.length>0,'invalid private manifest');
 need(Array.isArray(entries),'missing entries');
 const expected=new Map(),seen=new Set(),findings=[];
 for(const e of manifest.files){
  need(safePath(e.path)&&sha(e.blob_sha)&&!expected.has(e.path),'invalid manifest path or pin');
  need(e.release==='HOLD'&&e.rights==='UNREVIEWED'&&e.privacy==='UNREVIEWED','manifest cannot grant approval');
  expected.set(e.path,e);
 }
 for(const e of entries){
  need(safePath(e.path)&&!seen.has(e.path),'unsafe or duplicate entry');seen.add(e.path);
  if(!expected.has(e.path)){findings.push({path:e.path,code:'UNLISTED'});continue;}
  if(e.kind!=='regular-text'){findings.push({path:e.path,code:'NONREGULAR_OR_BINARY'});continue;}
  if(e.blob_sha!==expected.get(e.path).blob_sha)findings.push({path:e.path,code:'PIN_MISMATCH'});
  if(typeof e.content!=='string'||e.content.includes('\0')){findings.push({path:e.path,code:'NON_TEXT'});continue;}
  for(const [code,re] of patterns)if(re.test(e.content))findings.push({path:e.path,code});
 }
 for(const p of expected.keys())if(!seen.has(p))findings.push({path:p,code:'MISSING'});
 return {preliminary_scan_pass:findings.length===0,release_authorized:false,rights_review:'PENDING',independent_privacy_review:'PENDING',findings};
}
