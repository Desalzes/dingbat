# Snapshot of the nested repository algebraic-relations

Read-only copy of the committed files of the nested git repository `algebraic-relations/` (ignored by this hub's `.gitignore` because it keeps its own history), taken 2026-12-18 at its commit `37a3589959d42387a6a0bdb75815eaf2bfad806b` (214 files, clean tree at the time). It exists so that ChatGPT's GitHub connector, which reads only tracked files on master, can read the experiment records (for example `docs/experiments/AR-008.md`). The source of truth is the nested repository; edit there, not here.

Refresh (from the hub root, after committing in the nested repo):

    rm -rf algebraic-relations-snapshot && mkdir algebraic-relations-snapshot && git -C algebraic-relations archive HEAD | tar -x -C algebraic-relations-snapshot

then rewrite this file's commit hash and commit. Contains synthetic experiment data only (checked: no 64-hex strings, no key or puzzle files).
