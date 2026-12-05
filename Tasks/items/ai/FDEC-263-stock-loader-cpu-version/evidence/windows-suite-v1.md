# Supplemental Windows baseline suite

At published source `eb6e80d`, Windows CPython 3.14 and the repository-pinned
`pyarrow==26.0.1` wheel ran the complete `training/baseline/tests/test_baseline.py`
suite: 12 tests passed in 307.554 seconds. The isolated wheel installation used
`--require-hashes` and the SHA-256 from `training/datasets/requirements-ingestion.txt`.
The three D002 admission tests use synthetic counterfactual data and no model.

Command, with `PYTHONPATH` pointing to the isolated dependency target:

```
py -3.14 -B -m unittest discover -s training/baseline/tests -p test_baseline.py
```

This completes the pending Windows run described in
`loader-cpu-verification-v1.md`; the earlier failed environment attempts remain
recorded there. It does not constitute real-model rights or release approval.
