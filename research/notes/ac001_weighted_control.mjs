function experiment(){
const mod=(x,p)=>((x%p)+p)%p;
const rng=(seed)=>{let s=seed;return p=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return Math.floor(s/4294967296*p)}};
const modes=["identity","random","rank1","zero","mixed"];
function edge(d,p,mode,i,rand){
 const kind=mode==="mixed"?(i===0?"rank1":"random"):mode==="zero"?(i===0?"zero":"random"):mode;
 if(kind==="rank1"){const u=Array.from({length:d},(_,i)=>i?rand(p):1),v=Array.from({length:d},(_,i)=>i?rand(p):1);return {m:u.map(a=>v.map(b=>a*b%p)),u,v}}
 return {m:Array.from({length:d},(_,a)=>Array.from({length:d},(_,b)=>kind==="identity"?Number(a===b):kind==="zero"?0:rand(p))),zero:kind==="zero"};
}
function rank(matrix,p){
 const a=matrix.map(r=>r.slice());let k=0;
 for(let j=0;j<a[0].length&&k<a.length;j++){let i=k;while(i<a.length&&!a[i][j])i++;if(i===a.length)continue;[a[k],a[i]]=[a[i],a[k]];let inv=1;while(a[k][j]*inv%p!==1)inv++;for(let c=j;c<a[k].length;c++)a[k][c]=a[k][c]*inv%p;for(let r=k+1;r<a.length;r++){const t=a[r][j];if(t)for(let c=j;c<a[r].length;c++)a[r][c]=mod(a[r][c]-t*a[k][c],p)}k++}
 return k;
}
function digits(a,d,n){const z=[];for(let i=0;i<n;i++){z.push(a%d);a=Math.floor(a/d)}return z}
function flat(n,edges,weights,s,d,p){
 const l=[],r=[];edges.forEach(([u,v],i)=>{(s>>u&1?l:r).push(2*i);(s>>v&1?l:r).push(2*i+1)});
 const a=Array.from({length:d**l.length},()=>Array(d**r.length).fill(0));
 for(let j=0;j<d**(2*edges.length);j++){const z=digits(j,d,2*edges.length);let x=0,y=0,w=1;l.forEach((i,k)=>x+=z[i]*d**k);r.forEach((i,k)=>y+=z[i]*d**k);weights.forEach(({m},i)=>w=w*m[z[2*i]][z[2*i+1]]%p);a[x][y]=w}
 return rank(a,p)
}
function assert(ok,msg){if(!ok)throw Error(msg)}
let rankChecks=0, deficient=0;const graphs=[[3,[[0,1],[1,2]]],[3,[[0,1],[1,2],[0,2]]],[4,[[0,1],[0,2],[0,3]]]];
for(const [n,e] of graphs)for(const d of [2,3])for(const p of [2,3,5])for(const seed of [1,2,3])for(const mode of modes){
 const rand=rng(seed),w=e.map((_,i)=>edge(d,p,mode,i,rand)),rs=w.map(q=>rank(q.m,p));
 for(let s=0;s<2**n;s++){let expected=rs.includes(0)?0:1,b=0;e.forEach(([u,v],i)=>{if((s>>u&1)!==(s>>v&1)){b++;if(!rs.includes(0))expected*=rs[i]}});const got=flat(n,e,w,s,d,p);assert(got===expected,`rank ${n} ${d} ${p} ${seed} ${mode} ${s}`);rankChecks++;if(got<d**b)deficient++}
}
function dense(w,x,d,p){const n=x.length,b=w.length,ds=Array.from({length:n},(_,i)=>digits(i,d,b));let out=Array(n).fill(0);for(let i=0;i<n;i++)for(let j=0;j<n;j++){let z=1;for(let k=0;k<b;k++)z=z*w[k].m[ds[i][k]][ds[j][k]]%p;out[i]=(out[i]+z*x[j])%p}return [out,n*n]}
function axes(w,x,d,p,compress){let a=x.slice(),ops=0;const n=x.length;if(compress&&w.some(q=>q.zero))return [Array(n).fill(0),0];for(let k=0;k<w.length;k++){const {m,u,v}=w[k],step=d**k,b=Array(n).fill(0);for(let base=0;base<n;base+=step*d)for(let j=0;j<step;j++){if(compress&&u&&2<d){let t=0;for(let c=0;c<d;c++){t=(t+v[c]*a[base+j+c*step])%p;ops++}for(let r=0;r<d;r++){b[base+j+r*step]=u[r]*t%p;ops++}}else for(let r=0;r<d;r++)for(let c=0;c<d;c++){let idx=base+j+r*step;b[idx]=(b[idx]+m[r][c]*a[base+j+c*step])%p;ops++}}a=b}return [a,ops]}
let contractionChecks=0;const stats={};for(const b of [1,2,3])for(const d of [2,3,4])for(const p of [2,3,5])for(const seed of [1,2,3])for(const mode of modes){
 const rand=rng(seed),w=Array.from({length:b},(_,i)=>edge(d,p,mode,i,rand)),n=d**b,x=Array.from({length:n},()=>rand(p)),y=Array.from({length:n},()=>rand(p));
 const results=[dense(w,x,d,p),axes(w,x,d,p,false),axes(w,x,d,p,true)];const values=results.map(([a])=>a.reduce((s,z,i)=>(s+z*y[i])%p,0));assert(results.every(([a])=>a.every((z,i)=>z===results[0][0][i]))&&values.every(z=>z===values[0]),`contraction ${b} ${d} ${p} ${seed} ${mode}`);
 const key=`${d}/${mode}`,s=stats[key]??(stats[key]=[0,0,0,0]);s[0]++;results.forEach(([,ops],i)=>s[i+1]+=ops+n);contractionChecks++;
}
return {rankChecks,deficient,contractionChecks,stats};
}
console.log(JSON.stringify(experiment(), null, 2));
