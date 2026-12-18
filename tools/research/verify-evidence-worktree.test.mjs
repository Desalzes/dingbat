import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,writeFileSync,mkdirSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {worktreeResolver} from './verify-evidence.mjs';

const dir=mkdtempSync(join(tmpdir(),'dingbat-wt-'));
mkdirSync(join(dir,'a'));
writeFileSync(join(dir,'a','f.txt'),'known answer\n');
const gitSha=execFileSync('git',['hash-object',join(dir,'a','f.txt')],{encoding:'utf8'}).trim();

test('worktree resolver hashes exactly like git hash-object and ignores the commit',()=>{
  const r=worktreeResolver(dir)('0'.repeat(40),'a/f.txt');
  assert.deepEqual(r,{sha:gitSha,type:'blob'});
});
test('worktree resolver reports a missing file by throwing (unavailable evidence)',()=>{
  assert.throws(()=>worktreeResolver(dir)('0'.repeat(40),'a/missing.txt'));
});
test('worktree resolver refuses paths that escape the root',()=>{
  assert.throws(()=>worktreeResolver(dir)('0'.repeat(40),'../outside.txt'),/escapes root/);
});
test('a changed byte changes the identity',()=>{
  writeFileSync(join(dir,'a','f.txt'),'known answer!\n');
  assert.notEqual(worktreeResolver(dir)('0'.repeat(40),'a/f.txt').sha,gitSha);
});
