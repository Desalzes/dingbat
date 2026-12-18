function experiment(){
 const mod=(x,p)=>(x%p+p)%p;
 const rng=seed=>{let s=seed>>>0;return p=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return Math.floor(s/4294967296*p)}};
 const vec=(n,f)=>Array.from({length:n},(_,i)=>f(i));
 const modes=["zero","identity","rank1","quarter","half","random"];
 const assert=(x,m)=>{if(!x)throw Error(m)};
 function inv(x,p){for(let j=1;j<p;j++)if(x*j%p===1)return j;throw Error("not invertible")}
 function generate(d,p,mode,rand){
  if(mode==="zero"||mode==="identity"||mode==="random")return vec(d,i=>vec(d,j=>mode==="zero"?0:mode==="identity"?Number(i===j):rand(p)));
  const r=mode==="rank1"?1:mode==="quarter"?Math.max(1,Math.floor(d/4)):Math.floor(d/2);
  const u=vec(d,i=>vec(r,k=>i<r?Number(i===k):rand(p)));
  const v=vec(r,k=>vec(d,j=>j<r?Number(j===k):rand(p)));
  return vec(d,i=>vec(d,j=>u[i].reduce((s,x,k)=>(s+x*v[k][j])%p,0)));
 }
 function discover(a,p){
  const d=a.length,res=a.map(r=>r.slice()),u=[],v=[],cost={a:0,m:0,i:0};
  while(true){
   let i=-1,j=-1;outer:for(let x=0;x<d;x++)for(let y=0;y<d;y++)if(res[x][y]){i=x;j=y;break outer}
   if(i<0)break;
   const col=res.map(row=>row[j]),q=inv(res[i][j],p);cost.i++;
   const row=res[i].map(z=>{cost.m++;return z*q%p});
   for(let x=0;x<d;x++)for(let y=0;y<d;y++){res[x][y]=mod(res[x][y]-col[x]*row[y],p);cost.a++;cost.m++}
   u.push(col);v.push(row);
  }
  return {u,v,r:u.length,cost};
 }
 function rank(a,p){
  const m=a.map(r=>r.slice()),d=m.length;let k=0;
  for(let j=0;j<d&&k<d;j++){let i=k;while(i<d&&!m[i][j])i++;if(i===d)continue;[m[i],m[k]]=[m[k],m[i]];const q=inv(m[k][j],p);
   for(let c=j;c<d;c++)m[k][c]=m[k][c]*q%p;
   for(let l=k+1;l<d;l++){const t=m[l][j];for(let c=j;c<d;c++)m[l][c]=mod(m[l][c]-t*m[k][c],p)}
   k++;
  }return k;
 }
 function verify(a,f,p){const d=a.length;assert(f.r===rank(a,p),"rank");for(let i=0;i<d;i++)for(let j=0;j<d;j++)assert(a[i][j]===f.u.reduce((s,col,k)=>(s+col[i]*f.v[k][j])%p,0),"reconstruction")}
 let factorChecks=0, tensorFactors=0, matvecChecks=0;
 for(const d of [2,4,8,16])for(const p of [2,3,17])for(let seed=1;seed<=5;seed++)for(const mode of modes){
  const a=generate(d,p,mode,rng(seed)),f=discover(a,p);verify(a,f,p);
  if(mode!=="random")assert(f.r===({zero:0,identity:d,rank1:1,quarter:Math.max(1,Math.floor(d/4)),half:Math.floor(d/2)})[mode],"planted rank");
  factorChecks++;
 }
 function apply(mats,factors,x,p,compressed,zero){
  const d=mats[0].length,n=x.length;let cost=0,a=x.slice();
  if(zero)return {a:vec(n,()=>0),cost};
  for(let k=0;k<mats.length;k++){
   const step=d**k,next=vec(n,()=>0),f=factors[k],mat=mats[k];
   for(let base=0;base<n;base+=step*d)for(let j=0;j<step;j++){
    if(compressed&&2*f.r<d){
     const mid=vec(f.r,()=>0);
     for(let h=0;h<f.r;h++)for(let c=0;c<d;c++){mid[h]=(mid[h]+f.v[h][c]*a[base+j+c*step])%p;cost+=2}
     for(let r=0;r<d;r++)for(let h=0;h<f.r;h++){const idx=base+j+r*step;next[idx]=(next[idx]+f.u[h][r]*mid[h])%p;cost+=2}
    }else{
     for(let r=0;r<d;r++)for(let c=0;c<d;c++){const idx=base+j+r*step;next[idx]=(next[idx]+mat[r][c]*a[base+j+c*step])%p;cost+=2}
    }
   }a=next;
  }return {a,cost};
 }
 const groups={};let total=0,finite=0;
 for(const b of [1,2,3])for(const d of [2,4,8])for(const p of [2,3,17])for(let seed=1;seed<=5;seed++)for(const mode of [...modes,"mixed"]){
  const rand=rng(seed),mats=vec(b,k=>generate(d,p,mode==="mixed"?(k===0?"rank1":"random"):mode,rand));
  const factors=mats.map(a=>discover(a,p));factors.forEach((f,k)=>{verify(mats[k],f,p);tensorFactors++});
  const zero=mats.some(m=>m.every(row=>row.every(x=>x===0))),pre=factors.reduce((s,f)=>({a:s.a+f.cost.a,m:s.m+f.cost.m,i:s.i+f.cost.i}),{a:0,m:0,i:0});
  let baseCost,fastCost;
  const rhsRng=rng(100000+seed*101+p*17+d*7+b);
  for(let q=0;q<4;q++){
   const x=vec(d**b,()=>rhsRng(p)),base=apply(mats,factors,x,p,false,zero),fast=apply(mats,factors,x,p,true,zero);
   assert(base.a.every((v,i)=>v===fast.a[i]),"matvec");
   if(q)assert(base.cost===baseCost&&fast.cost===fastCost,"cost invariant");
   baseCost=base.cost;fastCost=fast.cost;matvecChecks++;
  }
  const saving=baseCost-fastCost;assert(saving>=0,"regression");
  const k=`${d}/${b}/${mode}`,g=groups[k]??(groups[k]={n:0,finite:0,b1:[],b10:[],base:0,fast:0,pre1:0,pre10:0});
  g.n++;g.base+=baseCost;g.fast+=fastCost;const c1=pre.a+pre.m+pre.i,c10=pre.a+pre.m+10*pre.i;g.pre1+=c1;g.pre10+=c10;total++;
  if(saving>0){const q1=Math.floor(c1/saving)+1,q10=Math.floor(c10/saving)+1;
   assert(q1*saving>c1&&(q1-1)*saving<=c1,"break even 1");
   assert(q10*saving>c10&&(q10-1)*saving<=c10,"break even 10");
   g.finite++;finite++;g.b1.push(q1);g.b10.push(q10);
  }
 }
 const summarize=a=>{if(!a.length)return null;a.sort((x,y)=>x-y);return [a[0],a[Math.floor((a.length-1)/2)],a[a.length-1]]};
 for(const g of Object.values(groups)){g.b1=summarize(g.b1);g.b10=summarize(g.b10)}
 return {factorChecks,tensorFactors,matvecChecks,total,finite,groups};
}
console.log(JSON.stringify(experiment(), null, 2));
