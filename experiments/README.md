# experiments/

Computational experiments on synthetic instances with known answers. Each directory has a
`PROJECT.md` or `README.md` with its question, method, parameters varied and results. Build the
native extensions with `bash scripts/build-native.sh`, then run `python3 -m pytest` inside the
directory with `PYTHONPATH=.`. Measurements here are not proofs; read each note's evidence status.
