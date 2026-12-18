// MW-001B deterministic coordination ledger. No automatic claim authority,
// authenticated identity, proof certification, clock synchronization or distributed lock.
const id=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$/.test(x);
const sha=x=>typeof x==='string'&&/^[a-f0-9]{40}$/.test(x);
const txt=x=>typeof x==='string'&&x.trim().length>0;
const integer=x=>Number.isSafeInteger(x)&&x>=0;
const need=(ok,msg)=>{if(!ok)throw new Error(msg)};
const artifact=a=>a&&typeof a.path==='string'&&/^(?!\/)(?!.*[\\\\:\x00-\x1f\x7f])(?!.*(?:^|\/)\.{1,2}(?:\/|$))(?!.*\/\/)(?!.*\/$).+$/.test(a.path)&&sha(a.commit)&&sha(a.blob_sha);
export function replay(problem,events){
 need(id(problem),'bad problem ID');need(Array.isArray(events),'events must be an array');
 const state={problem,revision:0,time:0,lease:null,attempts:new Map(),reviews:new Map(),handoffs:[],tokens:new Set()};
 for(const e of events){
  need(e&&e.problem===problem&&e.seq===state.revision+1,'sequence/problem mismatch');
  need(integer(e.at)&&e.at>=state.time&&id(e.actor),'invalid clock or actor');
  const live=state.lease&&e.at<state.lease.until;
  const owner=()=>need(live&&state.lease.actor===e.actor&&state.lease.token===e.token,'stale or foreign lease');
  const attempt=()=>{need(id(e.attempt)&&state.attempts.has(e.attempt),'unknown attempt');return state.attempts.get(e.attempt)};
  switch(e.kind){
   case 'claim':
    need(!live,'active claim exists');need(id(e.token)&&!state.tokens.has(e.token),'invalid/reused token');
    need(integer(e.until)&&e.until>e.at,'invalid expiration');need(txt(e.task),'missing task');
    state.tokens.add(e.token);state.lease={actor:e.actor,token:e.token,until:e.until,task:e.task};break;
   case 'renew':
    owner();need(integer(e.until)&&e.until>state.lease.until,'renewal must extend expiry');state.lease.until=e.until;break;
   case 'start':
    owner();need(id(e.attempt)&&!state.attempts.has(e.attempt),'duplicate/invalid attempt');
    need(artifact(e.target)&&txt(e.approach),'missing target or approach');
    state.attempts.set(e.attempt,{author:e.actor,target:{...e.target},approach:e.approach,status:'OPEN',checkpoints:[],outcome:null});break;
   case 'checkpoint': {
    owner();const a=attempt();need(a.status==='OPEN','attempt closed');
    need(a.author===e.actor,'foreign attempt; resume explicitly');need(artifact(e.artifact)&&txt(e.next),'missing checkpoint');
    a.checkpoints.push({artifact:{...e.artifact},next:e.next,actor:e.actor});break;}
   case 'resume': {
    owner();const a=attempt();need(a.status==='OPEN'&&a.checkpoints.length>0,'no resumable checkpoint');
    need(e.from_blob===a.checkpoints.at(-1).artifact.blob_sha&&txt(e.reason),'resume checkpoint mismatch');
    // Track contributors so any participant is barred from independent review.
    a.contributors=[...new Set([...(a.contributors??[a.author]),e.actor])];a.author=e.actor;break;}
   case 'finish': {
    owner();const a=attempt();need(a.status==='OPEN'&&a.author===e.actor,'attempt not owned/open');
    need(['CANDIDATE','FAILED','TIMEOUT','BLOCKED'].includes(e.outcome)&&artifact(e.artifact)&&txt(e.summary),'invalid finish');
    a.status='CLOSED';a.outcome=e.outcome;a.result={...e.artifact};a.summary=e.summary;break;}
   case 'review': {
    need(!live||state.lease.actor!==e.actor,'reviewer holds active claim');
    const a=attempt();need(a.status==='CLOSED'&&a.outcome==='CANDIDATE','no candidate to review');
    need(![a.author,...(a.contributors??[])].includes(e.actor),'self-review');
    need(id(e.review)&&!state.reviews.has(e.review),'duplicate/invalid review');
    need(e.target_blob===a.target.blob_sha&&e.result_blob===a.result.blob_sha,'review target mismatch');
    need(['SUPPORT','REJECT','INCONCLUSIVE'].includes(e.verdict)&&artifact(e.artifact)&&txt(e.summary),'invalid review');
    state.reviews.set(e.review,{actor:e.actor,attempt:e.attempt,verdict:e.verdict,artifact:{...e.artifact},summary:e.summary});break;}
   case 'release':
    owner();need(txt(e.next),'missing handoff');state.handoffs.push({actor:e.actor,task:state.lease.task,next:e.next,at:e.at});state.lease=null;break;
   default: throw new Error('unknown event');
  }
  state.revision=e.seq;state.time=e.at;
 }
 return {problem:state.problem,revision:state.revision,time:state.time,lease:state.lease,
 attempts:Object.fromEntries(state.attempts),reviews:Object.fromEntries(state.reviews),handoffs:state.handoffs};
}
export function append(problem,events,expectedRevision,event){
 need(expectedRevision===events.length,'revision conflict');
 const next=[...events,event];replay(problem,next);return next;
}
