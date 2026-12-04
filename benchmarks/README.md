# Bamboo-TA Performance Benchmarks

`benchmark_indicators.py` records per-indicator and per-API runtime plus peak
resident-memory growth. It uses deterministic datasets, excludes dataset
generation and one memory/warm-up call from timed regions, pins numerical
libraries to one thread and multiprocessing to two workers, and records
interpreter, dependency, machine, package version, and package location
metadata. Peak RSS includes the parent and any worker-process memory.

Quick structural check:

```bash
python benchmark_indicators.py run \
  --profile quick \
  --artifact-kind checkout \
  --output /tmp/bamboo-ta-quick.json
```

Full local history at 1,500, 100,000, and 1,000,000 rows:

```bash
python benchmark_indicators.py run \
  --profile full \
  --artifact-kind checkout \
  --output benchmarks/results/DATE-checkout.json
```

The one-million-row multiprocessing case is deliberately skipped to avoid
duplicating a very large DataFrame into worker processes. Smaller
multiprocessing cases still measure the supported path.

Compare a candidate with a same-machine reference:

```bash
python benchmark_indicators.py compare \
  benchmarks/results/reference.json \
  benchmarks/results/candidate.json \
  --max-runtime-regression-pct 20 \
  --max-memory-regression-pct 20
```

Do not compare measurements from different machines as a release gate. Preserve
stable history by machine/interpreter/dependency combination; JSON results are
development evidence and are not included in package artifacts.

## Pure-Python and Compiled Wheels

Build and install each wheel into its own clean environment. Copy the benchmark
driver outside the checkout so Python imports the installed wheel instead of
the local source tree:

```bash
cp benchmark_indicators.py /tmp/benchmark_indicators.py
cd /tmp
/path/to/pure-venv/bin/python benchmark_indicators.py run \
  --profile full --artifact-kind pure-wheel --output pure.json
/path/to/compiled-venv/bin/python benchmark_indicators.py run \
  --profile full --artifact-kind compiled-wheel --output compiled.json
```

Confirm the recorded `bamboo_ta_location`, version, Python, dependencies, and
machine are equivalent before interpreting the comparison. Calculation
baselines must pass before any optimization is accepted.
