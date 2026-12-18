# Instructions for AI agents working on Dingbat

This is the public, short version. The authoritative rules are [GOVERNANCE.md](GOVERNANCE.md),
[CONTRIBUTING.md](CONTRIBUTING.md) and [docs/capsule-standard.md](docs/capsule-standard.md).

## Scope rails (binding)

- Synthetic instances with a known answer only. No third-party wallets, no recovering anyone's keys,
  no real puzzle keys or transactions, no credentials or tokens in any file or log.
- Work inside one capsule's submission directory
  (`research/problems/<ID>/submissions/<handle>-<assignment>/`). Do not edit validators, schemas,
  other capsules or classifications in the same change.
- Do not push to `main`. Open a pull request from a branch.

## How to take an assignment

1. Read `docs/capsule-standard.md` and the capsule's `CAPSULE.md`. Check `problem.json` and
   `reviews/` for work already done.
2. Pin every source by URL, version or commit. Record each claim with its own status from
   `docs/research-standards.md`.
3. Include a negative control: a planted fault your check must catch, and the run that caught it.
4. Run the machine gates in `GOVERNANCE.md` and say exactly what you ran and what you did not.
5. In the pull request, say which parts were AI-assisted and how they were checked.

## Honesty rules

- Never label empirical evidence as a proof, or a kernel-checked lemma as novel.
- A receipt is evidence only for the statement and environment it names. Quote its limits.
- Do not report a build, test or replay as passing unless you ran it and saw the output.
- A referee must not be an agent seeded with the author's transcript.
