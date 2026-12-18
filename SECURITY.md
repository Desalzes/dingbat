# Security policy

## Reporting

Report privately through GitHub's "Report a vulnerability" (private security advisory) on this
repository. Do not open a public issue for any of the following:

- anything that looks like a private key, seed phrase, wallet material, token or credential in a
  file, a log or the Git history;
- a validator or schema flaw that lets an invalid receipt, capsule or evidence pin pass the machine
  gates (a "gate bypass");
- a GitHub Actions workflow that could expose secrets to code from a pull request.

Expect an acknowledgement within a week. Gate bypasses and exposed secrets are fixed before any
further capsule is accepted.

## Scope

In scope: the validators in `tools/research/`, the schemas, the workflows in `.github/`, the scripts
in `scripts/`. Out of scope: mathematical correctness of a result (open an issue, or a referee
request, instead), and third-party repositories cited by pin.

## What this repository never holds

No real cryptocurrency keys, addresses or transactions, no credentials, no private workspace links.
The experiments run on synthetic instances only. If you find material that breaks this rule, report it
through the channel above so it can be removed from history, not just from the tree.
