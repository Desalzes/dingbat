export function equalityMatrix(edges,left,d){
  if(!Number.isInteger(d)||d<1||d>4||edges.length>4)throw Error("toy scope");
  const L=[],R=[],pairs=[];const seen=new Set();
  for(const [u,v] of edges){
    if(!Number.isInteger(u)||!Number.isInteger(v)||u<0||v<0||u===v)throw Error("invalid edge");
    const k=[u,v].sort((a,b)=>a-b).join(",");
    if(seen.has(k))throw Error("duplicate edge");seen.add(k);
    const a=left.includes(u)?L:R,b=left.includes(v)?L:R;
    pairs.push([[a===L?0:1,a.length],[b===L?0:1,b===a?b.length+1:b.length]]);
    a.push(u);b.push(v);
  }
  const rows=d**L.length,cols=d**R.length;
  if(rows*cols>65536)throw Error("toy matrix too large");
  const digit=(n,k)=>Math.floor(n/d**k)%d;
  return Array.from({length:rows},(_,i)=>Array.from({length:cols},(_,j)=>pairs.every(([a,b])=>digit(a[0]?j:i,a[1])===digit(b[0]?j:i,b[1]))?1:0));
}

export function modularRank(matrix,p){
  if(![2,3,5,7].includes(p))throw Error("unsupported field");
  const m=matrix.map(row=>row.map(x=>((x%p)+p)%p));let rank=0;
  for(let c=0;c<(m[0]?.length??0)&&rank<m.length;c++){
    let pivot=rank;while(pivot<m.length&&!m[pivot][c])pivot++;
    if(pivot===m.length)continue;
    [m[rank],m[pivot]]=[m[pivot],m[rank]];
    let inv=1;while(m[rank][c]*inv%p!==1)inv++;
    for(let j=c;j<m[rank].length;j++)m[rank][j]=m[rank][j]*inv%p;
    for(let i=rank+1;i<m.length;i++){const k=m[i][c];for(let j=c;j<m[i].length;j++)m[i][j]=(m[i][j]-k*m[rank][j]%p+p)%p;}
    rank++;
  }
  return rank;
}

export function runControls(){
  const graphs=[[],[[0,1]],[[0,1],[1,2]],[[0,1],[1,2],[2,0]],[[0,1],[2,3]]];let count=0;
  for(const edges of graphs)for(let mask=0;mask<16;mask++)for(const d of [1,2,3])for(const p of [2,3,5,7]){
    const left=[0,1,2,3].filter(i=>mask&(1<<i));
    const b=edges.filter(([u,v])=>left.includes(u)!==left.includes(v)).length;
    const got=modularRank(equalityMatrix(edges,left,d),p);
    if(got!==d**b)throw Error(JSON.stringify({edges,left,d,p,got,expected:d**b}));count++;
  }
  return count;
}
