// Synthetic S3 statement-scope audit. Fixed exhaustive prime-field grid, no key material.
// Direct polynomial evaluation versus independent affine group-law enumeration on curve and twist.
// Negative control: unrestricted S3 zeros need not lift to rational points on the original curve.
function runS3ScopeAudit(){
 const primes=[3,5,7,11,13,17,19];
 const rows=[]; let example=null; let mismatches=[];
 for(const p of primes){
  const mod=x=>((x%p)+p)%p;
  const inv=x=>{for(let k=1;k<p;k++)if(mod(x*k)===1)return k;throw Error("nonunit");};
  const squares=new Set(Array.from({length:p},(_,x)=>mod(x*x)));
  const d=Array.from({length:p-1},(_,i)=>i+1).find(x=>!squares.has(x));
  const key=(x,y,z)=>(x*p+y)*p+z;
  function oracle(a,b,scale){
   const pts=[];const xs=new Set();
   for(let x=0;x<p;x++)for(let y=0;y<p;y++)if(mod(y*y-x*x*x-a*x-b)===0){pts.push([x,y]);xs.add(mod(x*scale));}
   const triples=new Set();
   for(const [x,y] of pts)for(const [u,v] of pts){
    if(x===u&&mod(y+v)===0)continue;
    const s=x===u?mod((3*x*x+a)*inv(2*y)):mod((v-y)*inv(u-x));
    const z=mod(s*s-x-u);
    triples.add(key(mod(x*scale),mod(u*scale),mod(z*scale)));
   }
   return {triples,xs,order:pts.length+1};
  }
  const r={p,curves:0,triples_checked:0,zero_triples:0,curve_lift_zeros:0,twist_only_zeros:0,shared_zeros:0,first_two_lift_cases:0,first_two_lift_zeros:0,curves_with_twist_only:0,union_mismatches:0,scope_mismatches:0,count_mismatches:0};
  for(let a=0;a<p;a++)for(let b=0;b<p;b++){
   if(mod(4*a*a*a+27*b*b)===0)continue;
   r.curves++;
   const E=oracle(a,b,1),T=oracle(mod(a*d*d),mod(b*d*d*d),inv(d));
   let zeros=0,only=0;
   for(let x=0;x<p;x++)for(let y=0;y<p;y++)for(let z=0;z<p;z++){
    r.triples_checked++;
    const k=key(x,y,z),e=E.triples.has(k),t=T.triples.has(k);
    const zero=mod((x-y)**2*z*z-2*((x+y)*(x*y+a)+2*b)*z+(x*y-a)**2-4*b*(x+y))===0;
    if(zero){zeros++;r.zero_triples++;if(e)r.curve_lift_zeros++;if(e&&t)r.shared_zeros++;if(t&&!e){only++;r.twist_only_zeros++;if(!example)example={p,a,b,x:[x,y,z],curve_rhs:[x,y,z].map(u=>mod(u*u*u+a*u+b)),nonsquare:d};}}
    if(zero!==(e||t)){r.union_mismatches++;if(mismatches.length<10)mismatches.push({kind:"union",p,a,b,x,y,z,zero,e,t});}
    if(E.xs.has(x)&&E.xs.has(y)){r.first_two_lift_cases++;if(zero)r.first_two_lift_zeros++;if(zero!==e){r.scope_mismatches++;if(mismatches.length<10)mismatches.push({kind:"scope",p,a,b,x,y,z,zero,e});}}
   }
   if(only)r.curves_with_twist_only++;
   if(zeros!==p*(p-1)+(p+1-E.order)**2){r.count_mismatches++;if(mismatches.length<10)mismatches.push({kind:"count",p,a,b,zeros,order:E.order});}
  }
  rows.push(r);
 }
 const totals={};for(const r of rows)for(const k of Object.keys(r))if(k!=="p")totals[k]=(totals[k]||0)+r[k];
 return {schema:1,experiment:"S3 statement-scope audit",primes,rows,totals,example,mismatches};
}
console.log(JSON.stringify(runS3ScopeAudit(),null,2));
