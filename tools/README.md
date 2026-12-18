# tools/

`research/`: validators and workflow tools (receipts, capsule structure, evidence identity, proof DAG,
coordination, registry interchange, benchmark evaluator), each with a `*.test.mjs`. Run
`node --test tools/research/*.test.mjs`. `experiment_registry/` and `registry_tests/`: the run
registry (`PYTHONPATH=tools python3 -m pytest tools/registry_tests`). A validator checks structure and
identity. It never decides whether a mathematical claim is true.
