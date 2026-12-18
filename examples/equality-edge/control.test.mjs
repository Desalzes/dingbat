import test from 'node:test';
import assert from 'node:assert/strict';
import {equalityMatrix, modularRank, runControls} from './control.mjs';
test('frozen dense rank comparisons',()=>assert.equal(runControls(),960));
test('rank oracle controls',()=>{
 assert.equal(modularRank([[1,1],[1,1]],2),1);
 assert.equal(modularRank([[1,0],[0,1]],3),2);
 assert.equal(modularRank([[0]],5),0);
});
test('reject out-of-scope inputs',()=>{
 for(const f of [()=>equalityMatrix([[0,0]],[],2),()=>equalityMatrix([[0,1],[1,0]],[],2),()=>equalityMatrix([],[],0),()=>modularRank([[1]],4)])assert.throws(f);
});
