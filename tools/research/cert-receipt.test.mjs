import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {validateReceipt, schemaErrors, assessReceiptV2, manifestDigest} from './cert-receipt.mjs';

function baseReceipt() {
  return {
    schema_version: 1,
    cert_id: 'EF-COMPAT-001-A2',
    problem_id: 'EF-001',
    verification_level: 'KERNEL_VERIFIED',
    provenance: {
      repo: 'Desalzes/Calc_Theory',
      commit: '3d2380b111111111111111111111111111111111',
      lean_toolchain: 'leanprover/lean4:v4.33.0-rc2',
      recorded_at: '2026-12-13T23:52:37Z',
      source_pins: [
        {
          name: 'zeta23',
          url: 'https://github.com/dvanbuskirk/zeta-23-lean',
          commit: '11b6c7e311111111111111111111111111111111',
          toolchain: 'leanprover/lean4:v4.33.0-rc2',
        },
      ],
    },
    target: {
      theorem_name: 'Zeta23.WeilEF.EF_lit_zetaZeroConfig',
      module: 'Zeta23.WeilEF',
      statement_summary: 'Weil explicit formula for Zeta23.zetaZeroConfig.',
    },
    verification: {
      trust_mode: 'kernel_only',
      kernels: ['lean4'],
      axioms: ['propext', 'Classical.choice', 'Quot.sound'],
      zero_sorry: true,
      zero_prohibited_axioms: true,
      replayed_locally: true,
      replay_command: 'lake env lean A2_Zeta23AxiomAudit.lean',
      replay_exit_code: 0,
    },
    witness: {
      witness_type: 'axiom_audit',
      summary: 'All audited headline theorems depend solely on standard foundational axioms.',
      intervals: [
        {
          label: 'log_2_enclosure',
          low_num: '693147',
          low_den: '1000000',
          high_num: '7',
          high_den: '10',
        },
      ],
      negative_controls: [
        {
          name: 'mutated_upper_bound_rejected',
          expected_rejected: true,
          observed_rejected: true,
        },
      ],
    },
  };
}

test('valid kernel-verified receipt passes', () => {
  assert.deepEqual(validateReceipt(baseReceipt()), []);
});

test('dual-kernel receipt requires at least two kernels', () => {
  const r = baseReceipt();
  r.verification_level = 'DUAL_KERNEL_VERIFIED';
  assert.ok(validateReceipt(r).some(e => e.includes('two distinct kernels')));
  r.verification.kernels = ['lean4', 'nanoda'];
  assert.deepEqual(validateReceipt(r), []);
});

test('rejects native_decide promoted to KERNEL_VERIFIED', () => {
  const r = baseReceipt();
  r.verification.trust_mode = 'native_decide';
  assert.ok(validateReceipt(r).some(e => e.includes('trust_mode=kernel_only')));
});

test('rejects Lean.ofReduceBool or custom axioms in KERNEL_VERIFIED', () => {
  const r = baseReceipt();
  r.verification.axioms.push('Lean.ofReduceBool');
  assert.ok(validateReceipt(r).some(e => e.includes('prohibited axiom')));

  const r2 = baseReceipt();
  r2.verification.axioms.push('Custom.UncheckedHypothesis');
  assert.ok(validateReceipt(r2).some(e => e.includes('non-standard axioms')));
});

test('rejects unplayed or failed replay promoted to KERNEL_VERIFIED', () => {
  const r = baseReceipt();
  r.verification.replayed_locally = false;
  assert.ok(validateReceipt(r).some(e => e.includes('replayed_locally=true')));

  const r2 = baseReceipt();
  r2.verification.replay_exit_code = 1;
  assert.ok(validateReceipt(r2).some(e => e.includes('replay_exit_code=0')));
});

test('allows STATIC_INSPECTION receipt without local replay', () => {
  const r = baseReceipt();
  r.verification_level = 'STATIC_INSPECTION';
  r.verification.trust_mode = 'static_only';
  r.verification.kernels = [];
  r.verification.replayed_locally = false;
  assert.deepEqual(validateReceipt(r), []);
});

test('rejects inverted arbitrary-precision rational interval', () => {
  const r = baseReceipt();
  r.witness.intervals = [
    {
      label: 'inverted',
      low_num: '10000000000000000000001',
      low_den: '10000000000000000000000',
      high_num: '1',
      high_den: '1',
    },
  ];
  assert.ok(validateReceipt(r).some(e => e.includes('inverted rational interval')));
});

test('rejects failed negative control and traversal log_path', () => {
  const r = baseReceipt();
  r.witness.negative_controls[0].observed_rejected = false;
  assert.ok(validateReceipt(r).some(e => e.includes('failed negative control')));

  const r2 = baseReceipt();
  r2.verification.log_path = '../outside.log';
  assert.ok(validateReceipt(r2).length > 0);
});

test('maxLength counts code points, like minLength', () => {
  const s = {type: 'string', maxLength: 2};
  assert.deepEqual(schemaErrors('ab', s), []);
  assert.deepEqual(schemaErrors('abc', s), ['$: too long']);
  assert.deepEqual(schemaErrors('\u{1F600}a', s), []);
  assert.deepEqual(schemaErrors('\u{1F600}ab', s), ['$: too long']);
});

test('maxItems accepts boundary and rejects excess elements', () => {
  const s = {type: 'array', maxItems: 2};
  assert.deepEqual(schemaErrors([], s), []);
  assert.deepEqual(schemaErrors([1, 2], s), []);
  assert.deepEqual(schemaErrors([1, 2, 3], s), ['$: too many items']);
});

test('additionalProperties false rejects undeclared keys with paths', () => {
  const s = {type: 'object', properties: {name: {type: 'string'}}, additionalProperties: false};
  assert.deepEqual(schemaErrors({name: 'ok'}, s), []);
  assert.deepEqual(schemaErrors({name: 'ok', extra: true}, s), ['$: unexpected property extra']);
});

test('nested constraints report paths', () => {
  const s = {
    type: 'object',
    properties: {
      records: {
        type: 'array',
        maxItems: 1,
        items: {
          type: 'object',
          properties: {label: {type: 'string', maxLength: 2}},
          additionalProperties: false,
        },
      },
    },
  };
  const v = {records: [{label: 'abc', rogue: true}, {label: 'ok'}]};
  assert.deepEqual(schemaErrors(v, s), [
    '$.records: too many items',
    '$.records[0].label: too long',
    '$.records[0]: unexpected property rogue',
  ]);
});

test('new constraints are opt-in and coexist with old rules', () => {
  const open = {type: 'object', properties: {x: {type: 'string'}}};
  assert.deepEqual(schemaErrors({x: 'anything', extra: 1}, open), []);
  const bounded = {
    type: 'object',
    required: ['x'],
    properties: {x: {type: 'string', minLength: 2, maxLength: 3}},
    additionalProperties: false,
  };
  assert.deepEqual(schemaErrors({x: 'a', extra: 1}, bounded), [
    '$.x: too short',
    '$: unexpected property extra',
  ]);
  assert.deepEqual(schemaErrors({x: 'abc'}, bounded), []);
});

test('schema-valued additionalProperties is rejected, not ignored', () => {
  const s = {type: 'object', properties: {}, additionalProperties: {type: 'integer'}};
  assert.deepEqual(schemaErrors({}, s), ['$: unsupported additionalProperties value']);
});

test('keywords beside $ref are reported as not enforced', () => {
  const s = {$defs: {b: {type: 'string'}}, $ref: '#/$defs/b', minLength: 5};
  assert.deepEqual(schemaErrors('x', s), ['$: keyword minLength beside $ref is not enforced']);
  const ok = {$defs: {b: {type: 'string'}}, $ref: '#/$defs/b', title: 't'};
  assert.deepEqual(schemaErrors('x', ok), []);
});

// ---- v2 ----
const exDir = new URL('../../research/receipt-v2-examples/', import.meta.url);
const load = f => JSON.parse(readFileSync(new URL(f, exDir), 'utf8'));
const goodV2 = () => load('valid-dual-kernel.json');
const manifest = () => load('challenge-manifest.json');
const trustedList = () => load('trusted-runners.json');
const full = () => ({challengeManifest: manifest(), trustedRunners: trustedList()});
const has = (errs, text) => errs.some(e => e.includes(text));

test('v2: valid example passes with both authorities', () => {
  const a = assessReceiptV2(goodV2(), full());
  assert.deepEqual(a.errors, []);
  assert.equal(a.status, 'OK');
  assert.equal(a.effective_level, 'DUAL_KERNEL_VERIFIED');
  assert.deepEqual(validateReceipt(goodV2(), full()), []);
});

test('v2: one trusted binary under two checker labels is one kernel, not two', () => {
  const r = goodV2();
  const [a, b] = r.verification.checker_runs;
  b.binary_sha256 = a.binary_sha256;
  b.runner_attestation.attested_binary_sha256 = a.binary_sha256;
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'is not supported by trusted-runner evidence'));
});

test('v2: kernels that checked different inputs are rejected', () => {
  const r = goodV2();
  r.verification.checker_runs[1].inputs = [{path: 'other.olean', sha256: 'a'.repeat(64)}];
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'to check the same inputs'));
});

test('v2: a checker input missing from the evidence manifest is rejected', () => {
  const r = goodV2();
  for (const run of r.verification.checker_runs) run.inputs = [{path: 'unrelated.olean', sha256: 'a'.repeat(64)}];
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'is not listed in evidence_manifest'));
});

test('v2: shipped invalid example fails for the listed reason', () => {
  const errs = validateReceipt(load('invalid-inconclusive-secondary.json'), full());
  assert.ok(has(errs, 'DUAL_KERNEL_VERIFIED requires two distinct PASS checker runs'));
});

test('v2: missing manifest is UNAUTHENTICATED and downgraded, never plain OK', () => {
  const a = assessReceiptV2(goodV2(), {trustedRunners: trustedList()});
  assert.equal(a.status, 'UNAUTHENTICATED');
  assert.equal(a.effective_level, 'EMPIRICAL_NUMERIC');
  assert.ok(has(a.notes, 'SKIPPED') || a.notes.join(' ').includes('SKIPPED'));
  const errs = validateReceipt(goodV2(), {trustedRunners: trustedList()});
  assert.ok(has(errs, 'AUTHORITY_SKIPPED'));
});

test('v2: statement hash must match the frozen manifest, not the receipt', () => {
  const r = goodV2();
  const forged = 'f'.repeat(64);
  r.target.statement_binding.challenge_statement_sha256 = forged;
  r.target.statement_binding.solution_statement_sha256 = forged; // self-consistent forgery
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'does not equal the frozen challenge manifest hash'));
  const m = manifest();
  m.challenges = [];
  assert.ok(has(validateReceipt(goodV2(), {...full(), challengeManifest: m}), 'no entry'));
});

test('v2: no trusted-runner list caps the level', () => {
  const errs = validateReceipt(goodV2(), {challengeManifest: manifest()});
  assert.ok(has(errs, 'not supported by trusted-runner evidence'));
  const r = goodV2();
  r.verification_level = 'EMPIRICAL_NUMERIC';
  r.verification.trust_mode = 'empirical_only';
  assert.deepEqual(validateReceipt(r, {challengeManifest: manifest()}), []);
});

test('v2: untrusted binary or mismatched attestation does not count', () => {
  const r = goodV2();
  r.verification.checker_runs[1].runner_attestation.attested_log_sha256 = '0'.repeat(64);
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'at most KERNEL_VERIFIED'));
});

test('v2: prohibited and nonstandard axioms', () => {
  const r = goodV2();
  r.verification.axioms.push('sorryAx');
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'zero_prohibited_axioms is true but prohibited axiom'));
  assert.ok(has(errs, 'zero_sorry is true but sorryAx'));
  assert.ok(has(errs, 'forbids non-standard axioms'));
});

test('v2: readable statement line cap and character cap', () => {
  const r = goodV2();
  r.target.readable_statement = Array.from({length: 21}, (_, i) => `line ${i}`).join('\n');
  assert.ok(has(validateReceipt(r, full()), 'has 21 lines, cap is 20'));
  r.target.readable_statement = Array.from({length: 20}, (_, i) => `line ${i}`).join('\n') + '\n';
  assert.deepEqual(validateReceipt(r, full()), []);
  r.target.readable_statement = 'x'.repeat(2001);
  assert.ok(has(validateReceipt(r, full()), 'too long'));
});

test('v2: duplicate checker ids and inconsistent statuses', () => {
  const r = goodV2();
  r.verification.checker_runs[1].id = 'run-1';
  assert.ok(has(validateReceipt(r, full()), 'duplicate checker_run id run-1'));
  const r2 = goodV2();
  r2.verification.checker_runs[0].exit_code = 1;
  assert.ok(has(validateReceipt(r2, full()), 'PASS requires exit_code=0'));
  const r3 = goodV2();
  r3.verification.checker_runs[1].status = 'FAIL';
  r3.verification.checker_runs[1].exit_code = 1;
  assert.ok(has(validateReceipt(r3, full()), 'forbids FAIL or DISAGREEMENT'));
  const r4 = goodV2();
  r4.verification.checker_runs[1].status = 'DISAGREEMENT';
  assert.ok(has(validateReceipt(r4, full()), 'forbids FAIL or DISAGREEMENT'));
});

test('v2: KERNEL_VERIFIED needs a passing run', () => {
  const r = goodV2();
  r.verification_level = 'KERNEL_VERIFIED';
  r.verification.checker_runs = [];
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'requires at least one PASS checker run'));
});

test('v2: execution ledger and trust mode', () => {
  const r = goodV2();
  r.verification.execution_trust.entries.push({feature: 'extern', declaration: 'Example.ffi'});
  assert.ok(has(validateReceipt(r, full()), 'requires an empty execution_trust ledger'));
  const r2 = goodV2();
  r2.verification.execution_trust.scan_complete = false;
  assert.ok(has(validateReceipt(r2, full()), 'scan_complete=true'));
  const r3 = goodV2();
  r3.verification.trust_mode = 'native_decide';
  assert.ok(has(validateReceipt(r3, full()), 'requires trust_mode=kernel_only'));
});

test('v2: protected output changed', () => {
  const r = goodV2();
  r.verification.protected_outputs[0].after_sha256 = 'a'.repeat(64);
  assert.ok(has(validateReceipt(r, full()), 'protected output challenge/Example.lean changed'));
});

test('v2: review independence and fidelity', () => {
  const r = goodV2();
  r.review.reviewer_id = r.review.author_id;
  r.review.shared_author_reasoning = true;
  r.review.fidelity.independent = false;
  r.review.fidelity.verdict = 'INCONCLUSIVE';
  const errs = validateReceipt(r, full());
  assert.ok(has(errs, 'reviewer different from author'));
  assert.ok(has(errs, 'without shared author reasoning'));
  assert.ok(has(errs, 'independent fidelity review'));
  assert.ok(has(errs, 'fidelity verdict FAITHFUL'));
});

test('v2: digest consistency of definitions and evidence manifest', () => {
  const r = goodV2();
  r.target.definitions.manifest[0].sha256 = 'b'.repeat(64);
  assert.ok(has(validateReceipt(r, full()), 'definitions.sha256 does not match'));
  const r2 = goodV2();
  r2.evidence_manifest.entries[0].sha256 = 'b'.repeat(64);
  assert.ok(has(validateReceipt(r2, full()), 'evidence_manifest.sha256 does not match'));
  const r3 = goodV2();
  r3.review.evidence_manifest_sha256 = 'c'.repeat(64);
  assert.ok(has(validateReceipt(r3, full()), 'review.evidence_manifest_sha256 does not match'));
  assert.equal(manifestDigest(goodV2().evidence_manifest.entries, 'path'), goodV2().evidence_manifest.sha256);
});

test('v2: schema rejects undeclared fields and wrong version fields', () => {
  const r = goodV2();
  r.extra = 1;
  assert.ok(has(validateReceipt(r, full()), 'unexpected property extra'));
  const r2 = goodV2();
  delete r2.target.nonvacuity;
  assert.ok(has(validateReceipt(r2, full()), 'missing nonvacuity'));
  const r3 = goodV2();
  r3.target.statement_binding.solution_statement_sha256 = 'zz';
  assert.ok(validateReceipt(r3, full()).length > 0);
});

test('v2: binding self-inconsistency and comparison', () => {
  const r = goodV2();
  r.target.statement_binding.comparison = 'NOT_COMPARED';
  assert.ok(has(validateReceipt(r, full()), 'comparison=SAME_EXPORT'));
});

test('dispatch: v1 receipts still validate and unknown versions fail', () => {
  assert.deepEqual(validateReceipt(baseReceipt()), []);
  const r = baseReceipt();
  r.schema_version = 3;
  assert.ok(validateReceipt(r).length > 0);
});
