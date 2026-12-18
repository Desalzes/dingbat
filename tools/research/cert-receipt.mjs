// P1 portable formal certificate receipt validator (cert-receipt/v1).
// Enforces fail-closed kernel promotion rails, exact rational interval ordering,
// and standard-axiom closure aligned with MW evidence capsules and IEANTN receipts.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';

const schema = JSON.parse(
  readFileSync(new URL('../../schemas/cert-receipt-v1.schema.json', import.meta.url), 'utf8'),
);

const schemaV2 = JSON.parse(
  readFileSync(new URL('../../schemas/cert-receipt-v2.schema.json', import.meta.url), 'utf8'),
);

export const STANDARD_AXIOMS = new Set(['propext', 'Classical.choice', 'Quot.sound']);
export const PROHIBITED_AXIOMS = new Set([
  'sorryAx',
  'Lean.ofReduceBool',
  'Lean.trustCompiler',
]);

export function schemaErrors(value, root = schema) {
  const errors = [];
  const keywords = new Set([
    '$schema',
    '$defs',
    '$ref',
    'title',
    'type',
    'required',
    'properties',
    'const',
    'enum',
    'minLength',
    'maxLength',
    'pattern',
    'minItems',
    'maxItems',
    'uniqueItems',
    'items',
    'additionalProperties',
  ]);
  const types = {
    object: x => x !== null && typeof x === 'object' && !Array.isArray(x),
    array: Array.isArray,
    string: x => typeof x === 'string',
    boolean: x => typeof x === 'boolean',
    integer: x => typeof x === 'number' && Number.isInteger(x),
  };
  function visit(v, s, path) {
    for (const key of Object.keys(s)) {
      if (!keywords.has(key)) errors.push(`${path}: unsupported schema keyword ${key}`);
    }
    if (s.additionalProperties !== undefined && typeof s.additionalProperties !== 'boolean') {
      errors.push(`${path}: unsupported additionalProperties value`);
    }
    if (s.$ref) {
      for (const key of Object.keys(s)) {
        if (!['$ref', '$defs', '$schema', 'title'].includes(key)) {
          errors.push(`${path}: keyword ${key} beside $ref is not enforced`);
        }
      }
      const target = s.$ref.startsWith('#/$defs/') && root.$defs?.[s.$ref.slice(8)];
      if (!target) errors.push(`${path}: unresolved schema reference`);
      else visit(v, target, path);
      return;
    }
    if (s.type && (!types[s.type] || !types[s.type](v))) {
      errors.push(`${path}: expected ${s.type}`);
      return;
    }
    if (Object.hasOwn(s, 'const') && v !== s.const) errors.push(`${path}: invalid constant`);
    if (s.enum && !s.enum.includes(v)) errors.push(`${path}: invalid enum`);
    if (typeof v === 'string') {
      if (s.minLength !== undefined && [...v].length < s.minLength) {
        errors.push(`${path}: too short`);
      }
      if (s.maxLength !== undefined && [...v].length > s.maxLength) {
        errors.push(`${path}: too long`);
      }
      if (s.pattern && !new RegExp(s.pattern, 'u').test(v)) {
        errors.push(`${path}: invalid pattern`);
      }
    }
    if (Array.isArray(v)) {
      if (s.minItems !== undefined && v.length < s.minItems) {
        errors.push(`${path}: too few items`);
      }
      if (s.maxItems !== undefined && v.length > s.maxItems) {
        errors.push(`${path}: too many items`);
      }
      if (s.uniqueItems && new Set(v.map(x => JSON.stringify(x))).size !== v.length) {
        errors.push(`${path}: duplicate items`);
      }
      if (s.items) v.forEach((x, i) => visit(x, s.items, `${path}[${i}]`));
    }
    if (types.object(v)) {
      for (const k of s.required ?? []) {
        if (!Object.hasOwn(v, k)) errors.push(`${path}: missing ${k}`);
      }
      for (const [k, sub] of Object.entries(s.properties ?? {})) {
        if (Object.hasOwn(v, k)) visit(v[k], sub, `${path}.${k}`);
      }
      if (s.additionalProperties === false) {
        for (const k of Object.keys(v)) {
          if (!Object.hasOwn(s.properties ?? {}, k)) {
            errors.push(`${path}: unexpected property ${k}`);
          }
        }
      }
    }
  }
  visit(value, root, '$');
  return errors;
}

export function validateReceipt(r, opts = {}) {
  if (r !== null && typeof r === 'object' && r.schema_version === 2) {
    const a = assessReceiptV2(r, opts);
    return a.status === 'UNAUTHENTICATED'
      ? [...a.errors, `AUTHORITY_SKIPPED: ${a.notes.join(' ')}`]
      : a.errors;
  }
  const shape = schemaErrors(r);
  if (shape.length) return shape;

  const errors = [];
  const v = r.verification;
  const level = r.verification_level;

  const hasProhibited = v.axioms.some(a => PROHIBITED_AXIOMS.has(a));
  const nonStandard = v.axioms.filter(a => !STANDARD_AXIOMS.has(a));

  if (v.zero_prohibited_axioms && hasProhibited) {
    errors.push('zero_prohibited_axioms is true but prohibited axiom is listed');
  }
  if (v.zero_sorry && v.axioms.includes('sorryAx')) {
    errors.push('zero_sorry is true but sorryAx is listed');
  }

  if (level === 'KERNEL_VERIFIED' || level === 'DUAL_KERNEL_VERIFIED') {
    if (v.trust_mode !== 'kernel_only') {
      errors.push(`${level} requires trust_mode=kernel_only`);
    }
    if (!v.zero_sorry) errors.push(`${level} requires zero_sorry=true`);
    if (!v.zero_prohibited_axioms) errors.push(`${level} requires zero_prohibited_axioms=true`);
    if (!v.replayed_locally) errors.push(`${level} requires replayed_locally=true`);
    if (v.replay_exit_code !== 0) errors.push(`${level} requires replay_exit_code=0`);
    if (nonStandard.length > 0) {
      errors.push(`${level} forbids non-standard axioms: ${nonStandard.join(', ')}`);
    }
    if (v.kernels.length < 1) errors.push(`${level} requires at least one kernel`);
    if (level === 'DUAL_KERNEL_VERIFIED' && v.kernels.length < 2) {
      errors.push('DUAL_KERNEL_VERIFIED requires at least two distinct kernels');
    }
  }

  for (const [idx, iv] of (r.witness.intervals ?? []).entries()) {
    const ln = BigInt(iv.low_num);
    const ld = BigInt(iv.low_den);
    const hn = BigInt(iv.high_num);
    const hd = BigInt(iv.high_den);
    if (ln * hd > hn * ld) {
      errors.push(`witness.intervals[${idx}] (${iv.label}): inverted rational interval`);
    }
  }

  for (const [idx, ctrl] of (r.witness.negative_controls ?? []).entries()) {
    if (ctrl.expected_rejected && !ctrl.observed_rejected) {
      errors.push(`witness.negative_controls[${idx}] (${ctrl.name}): failed negative control`);
    }
  }

  return errors;
}

// ---------------------------------------------------------------------------
// cert-receipt/v2. Structure and consistency only: every hash in a receipt is
// self-reported, so the checks that matter compare against authorities passed
// in from outside the receipt (frozen challenge manifest, trusted-runner list).
// ---------------------------------------------------------------------------

export const LEVELS = [
  'LITERATURE_CLAIM',
  'STATIC_INSPECTION',
  'EMPIRICAL_NUMERIC',
  'KERNEL_VERIFIED',
  'DUAL_KERNEL_VERIFIED',
];
// Highest level a receipt may carry without trusted-runner evidence, and the
// highest the result may be reported at when the challenge authority is skipped.
export const UNATTESTED_CAP = 'EMPIRICAL_NUMERIC';
export const MAX_READABLE_LINES = 20;
const TRUST_EXPANDING = new Set(['implemented_by', 'extern', 'unsafe', 'partial', 'native_decide', 'io_macro']);

const sha256Hex = text => createHash('sha256').update(text, 'utf8').digest('hex');
const lines = rows => rows.sort().map(x => `${x}\n`).join('');
// Digest rules (documented in research/receipt-v2-examples/README.md):
// sha256 over "<key>\t<sha256>\n" lines, sorted by key.
export function manifestDigest(entries, keyField) {
  return sha256Hex(lines(entries.map(e => `${e[keyField]}\t${e.sha256}`)));
}

function levelRank(l) {
  return LEVELS.indexOf(l);
}

export function readableLineCount(text) {
  return text.replace(/(\r\n|\r|\n)$/, '').split(/\r\n|\r|\n/).length;
}

export function assessReceiptV2(r, opts = {}) {
  const shape = schemaErrors(r, schemaV2);
  if (shape.length) return {status: 'INVALID', errors: shape, notes: [], effective_level: null};

  const errors = [];
  const notes = [];
  const v = r.verification;
  const t = r.target;
  const rev = r.review;
  const level = r.verification_level;
  const kernelClaim = level === 'KERNEL_VERIFIED' || level === 'DUAL_KERNEL_VERIFIED';

  // Axioms.
  if (v.zero_prohibited_axioms && v.axioms.some(a => PROHIBITED_AXIOMS.has(a))) {
    errors.push('zero_prohibited_axioms is true but prohibited axiom is listed');
  }
  if (v.zero_sorry && v.axioms.includes('sorryAx')) {
    errors.push('zero_sorry is true but sorryAx is listed');
  }

  // Readable statement: line cap (the schema caps characters).
  const nLines = readableLineCount(t.readable_statement);
  if (nLines > MAX_READABLE_LINES) {
    errors.push(`target.readable_statement has ${nLines} lines, cap is ${MAX_READABLE_LINES}`);
  }

  // Checker runs.
  const runs = v.checker_runs;
  const ids = new Set();
  for (const run of runs) {
    if (ids.has(run.id)) errors.push(`duplicate checker_run id ${run.id}`);
    ids.add(run.id);
    if (run.status === 'PASS') {
      if (run.exit_code !== 0) errors.push(`checker_run ${run.id}: PASS requires exit_code=0`);
    } else if (run.status === 'FAIL') {
      if (run.exit_code === undefined || run.exit_code === 0) {
        errors.push(`checker_run ${run.id}: FAIL requires a nonzero exit_code`);
      }
    } else if (run.status === 'NOT_RUN' && run.exit_code !== undefined) {
      errors.push(`checker_run ${run.id}: NOT_RUN must not carry an exit_code`);
    }
    if (run.status === 'PASS' && run.inputs.length === 0) {
      errors.push(`checker_run ${run.id}: PASS requires at least one hashed input`);
    }
  }
  const passing = runs.filter(x => x.status === 'PASS');
  const failing = runs.filter(x => x.status === 'FAIL' || x.status === 'DISAGREEMENT');

  // Trusted-runner evidence: a run counts only if its attestation matches the list.
  const trusted = Array.isArray(opts.trustedRunners) ? opts.trustedRunners : null;
  const isTrusted = run =>
    trusted !== null &&
    run.runner_attestation !== undefined &&
    run.runner_attestation.attested_binary_sha256 === run.binary_sha256 &&
    run.runner_attestation.attested_log_sha256 === run.log_sha256 &&
    trusted.some(
      tr =>
        tr.runner_id === run.runner_attestation.runner_id &&
        Array.isArray(tr.binary_sha256) &&
        tr.binary_sha256.includes(run.binary_sha256),
    );
  const trustedPass = passing.filter(isTrusted);
  // Distinct kernels are counted by attested binary hash, not by the checker label a receipt chooses.
  const trustedCheckers = new Set(trustedPass.map(x => x.binary_sha256));
  let supported = UNATTESTED_CAP;
  if (trustedCheckers.size >= 1) supported = 'KERNEL_VERIFIED';
  if (trustedCheckers.size >= 2) supported = 'DUAL_KERNEL_VERIFIED';
  if (levelRank(supported) > levelRank(level)) supported = level;
  if (levelRank(level) > levelRank(supported)) {
    errors.push(
      `${level} is not supported by trusted-runner evidence ` +
        `(${trustedCheckers.size} distinct trusted PASS checker(s)); this receipt may carry at most ${supported}`,
    );
  }

  if (kernelClaim) {
    if (passing.length < 1) errors.push(`${level} requires at least one PASS checker run`);
    if (failing.length > 0) {
      errors.push(`${level} forbids FAIL or DISAGREEMENT checker runs: ${failing.map(x => x.id).join(', ')}`);
    }
    // Every passing kernel must have checked the same artifacts, and those artifacts must be
    // the ones in the evidence manifest the review signed over (a self-reported link, but a checkable one).
    const inputKey = run => run.inputs.map(i => `${i.path}\t${i.sha256}`).sort().join('\n');
    if (new Set(passing.map(inputKey)).size > 1) {
      errors.push(`${level} requires every PASS checker run to check the same inputs`);
    }
    const manifestHashes = new Set(r.evidence_manifest.entries.map(e => e.sha256));
    for (const run of passing) {
      for (const i of run.inputs) {
        if (!manifestHashes.has(i.sha256)) {
          errors.push(`checker_run ${run.id}: input ${i.path} is not listed in evidence_manifest`);
        }
      }
    }
    if (level === 'DUAL_KERNEL_VERIFIED' && new Set(passing.map(x => x.checker)).size < 2) {
      errors.push('DUAL_KERNEL_VERIFIED requires two distinct PASS checker runs');
    }
    if (v.trust_mode !== 'kernel_only') errors.push(`${level} requires trust_mode=kernel_only`);
    if (!v.zero_sorry) errors.push(`${level} requires zero_sorry=true`);
    if (!v.zero_prohibited_axioms) errors.push(`${level} requires zero_prohibited_axioms=true`);
    const nonStandard = v.axioms.filter(a => !STANDARD_AXIOMS.has(a));
    if (nonStandard.length > 0) errors.push(`${level} forbids non-standard axioms: ${nonStandard.join(', ')}`);
    if (!v.execution_trust.scan_complete) errors.push(`${level} requires execution_trust.scan_complete=true`);
    if (v.execution_trust.entries.length > 0) {
      errors.push(`${level} requires an empty execution_trust ledger`);
    }
    if (rev.decision !== 'ACCEPT') errors.push(`${level} requires review.decision=ACCEPT`);
    if (rev.reviewer_id === rev.author_id) errors.push(`${level} requires reviewer different from author`);
    if (rev.shared_author_reasoning) errors.push(`${level} requires review without shared author reasoning`);
    if (rev.fidelity.verdict !== 'FAITHFUL') errors.push(`${level} requires fidelity verdict FAITHFUL`);
    if (!rev.fidelity.independent) errors.push(`${level} requires an independent fidelity review`);
    if (rev.fidelity.reviewer_id === rev.author_id) {
      errors.push(`${level} requires fidelity reviewer different from author`);
    }
  }
  if ((v.trust_mode === 'native_decide' || v.trust_mode === 'static_only' || v.trust_mode === 'empirical_only') && kernelClaim) {
    errors.push(`trust_mode ${v.trust_mode} cannot claim ${level}`);
  }
  if (
    v.trust_mode === 'kernel_only' &&
    v.execution_trust.entries.some(e => TRUST_EXPANDING.has(e.feature))
  ) {
    errors.push('trust_mode kernel_only conflicts with a non-empty execution_trust ledger');
  }
  if (v.execution_trust.entries.some(e => e.feature === 'native_decide') && v.trust_mode === 'kernel_only') {
    errors.push('execution_trust lists native_decide but trust_mode is kernel_only');
  }

  // Internal digest consistency (offline recomputation of manifests the receipt carries).
  const defs = t.definitions;
  const defNames = new Set(defs.manifest.map(x => x.name));
  if (defNames.size !== defs.manifest.length) errors.push('target.definitions.manifest has duplicate names');
  else if (manifestDigest(defs.manifest, 'name') !== defs.sha256) {
    errors.push('target.definitions.sha256 does not match its manifest');
  }
  const em = r.evidence_manifest;
  const emPaths = new Set(em.entries.map(x => x.path));
  if (emPaths.size !== em.entries.length) errors.push('evidence_manifest has duplicate paths');
  else if (manifestDigest(em.entries, 'path') !== em.sha256) {
    errors.push('evidence_manifest.sha256 does not match its entries');
  }
  if (rev.evidence_manifest_sha256 !== em.sha256) {
    errors.push('review.evidence_manifest_sha256 does not match evidence_manifest.sha256');
  }
  if (kernelClaim && rev.fidelity.evidence_sha256 === rev.evidence_manifest_sha256) {
    errors.push('fidelity.evidence_sha256 must be distinct from the review manifest digest');
  }

  // Protected outputs.
  for (const p of v.protected_outputs) {
    if (p.before_sha256 !== p.after_sha256) errors.push(`protected output ${p.path} changed during the run`);
  }

  // Statement binding against the frozen challenge manifest (the authority).
  const b = t.statement_binding;
  if (b.comparison !== 'SAME_EXPORT' && kernelClaim) {
    errors.push(`${level} requires statement_binding.comparison=SAME_EXPORT`);
  }
  if (b.challenge_statement_sha256 !== b.solution_statement_sha256 && b.comparison === 'SAME_EXPORT') {
    errors.push('statement_binding claims SAME_EXPORT but its own hashes differ');
  }
  if (t.statement_sha256 !== undefined && t.statement_sha256 !== b.solution_statement_sha256) {
    errors.push('target.statement_sha256 differs from statement_binding.solution_statement_sha256');
  }
  let authority = 'SKIPPED';
  const m = opts.challengeManifest;
  if (m !== undefined && m !== null) {
    const entry = Array.isArray(m.challenges)
      ? m.challenges.find(c => c.problem_id === r.problem_id && c.theorem_name === t.theorem_name)
      : undefined;
    if (!entry) {
      authority = 'FAILED';
      errors.push(`challenge manifest has no entry for ${r.problem_id} ${t.theorem_name}`);
    } else if (typeof m.frozen_commit !== 'string' || !/^[a-f0-9]{40}$/.test(m.frozen_commit)) {
      authority = 'FAILED';
      errors.push('challenge manifest lacks a frozen_commit sha');
    } else {
      authority = 'CHECKED';
      if (b.solution_statement_sha256 !== entry.statement_sha256) {
        errors.push('solution statement hash does not equal the frozen challenge manifest hash');
      }
      if (b.challenge_statement_sha256 !== entry.statement_sha256) {
        errors.push('receipt challenge_statement_sha256 differs from the frozen challenge manifest hash');
      }
    }
  }
  if (authority === 'SKIPPED') {
    notes.push(
      'authority check SKIPPED: no frozen challenge manifest supplied, so the statement hash is only self-reported.',
    );
  }

  let effective = level;
  let status = errors.length ? 'FAIL' : 'OK';
  if (!errors.length && authority === 'SKIPPED') {
    status = 'UNAUTHENTICATED';
    if (levelRank(effective) > levelRank(UNATTESTED_CAP)) effective = UNATTESTED_CAP;
    notes.push(`reported level capped at ${UNATTESTED_CAP}.`);
  }
  return {status, errors, notes, effective_level: errors.length ? null : effective};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  const opts = {};
  let file;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--challenge-manifest') {
      opts.challengeManifest = JSON.parse(readFileSync(args[++i], 'utf8'));
    } else if (args[i] === '--trusted-runners') {
      opts.trustedRunners = JSON.parse(readFileSync(args[++i], 'utf8'));
    } else file = args[i];
  }
  if (!file) {
    console.error(
      'usage: node tools/research/cert-receipt.mjs <receipt.json> ' +
        '[--challenge-manifest <file>] [--trusted-runners <file>]',
    );
    process.exit(2);
  }
  const receipt = JSON.parse(readFileSync(file, 'utf8'));
  if (receipt.schema_version === 2) {
    const a = assessReceiptV2(receipt, opts);
    if (a.errors.length) {
      console.error(a.errors.join('\n'));
      process.exit(1);
    }
    if (a.status === 'UNAUTHENTICATED') {
      console.log(`UNAUTHENTICATED: ${receipt.cert_id} (claimed ${receipt.verification_level}, ` +
        `effective ${a.effective_level}). ${a.notes.join(' ')}`);
      process.exit(3);
    }
    console.log(`OK: ${receipt.cert_id} (${receipt.verification_level})`);
  } else {
    const errs = validateReceipt(receipt);
    if (errs.length) {
      console.error(errs.join('\n'));
      process.exit(1);
    }
    console.log(`OK: ${receipt.cert_id} (${receipt.verification_level})`);
  }
}
