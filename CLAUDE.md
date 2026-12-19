# CLAUDE.md

Claude-specific notes for Dingbat. The rules for every contributor, human or agent, are in
[AGENTS.md](AGENTS.md), [GOVERNANCE.md](GOVERNANCE.md) and [docs/research-protocol.md](docs/research-protocol.md);
read them first. This repository is public: everything committed or pushed here is visible to anyone.

## Starting a session

1. Read the [roadmap](docs/roadmap.md) (status, next steps, status log) and the newest entries of
   [DECISIONS.md](DECISIONS.md).
2. Inspect the repository: `git status`, `git log --oneline -15`, branches, and open pull requests
   (`gh pr list`). Never overwrite uncommitted work or another contributor's branch.
3. If the session was opened only to get oriented, stop after a short summary: what is verified, what
   is open, the proposed next step.
4. Otherwise take one assignment from a capsule's `CAPSULE.md` or the roadmap's next steps and work it
   on a branch, inside that capsule's submission directory when it is a submission.

## Finishing

- Run `bash scripts/check.sh` (add `--experiments` or `--lean` when those parts changed) and report
  exactly what ran and what did not.
- Update the roadmap's status log when a status changes, and record any decision that would take more
  than an hour to reverse in `DECISIONS.md`.
- Commit small and reviewable on a branch and open a pull request; never push to `main`. Claude's
  commits end with a `Co-Authored-By:` line naming the model.

## Notes

- Python is `python3`. No em-dashes in prose, docs or commit messages.
- Nothing private goes into this repository: no machine paths, chat or session ids, private engine
  notes, credentials or tokens. Material held back in the private engine stays there.
- Older notes and experiment files were written in the private engine and use its terms ("hub",
  "management session", `SESSION_LOG.md`); [research/README.md](research/README.md) explains them.
  Do not treat those files as current instructions.
