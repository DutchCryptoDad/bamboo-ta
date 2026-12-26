# Bamboo-TA release on PyPI

## Dependency and Build Contracts

`requirements-runtime.txt` is the single source of truth for runtime
dependency floors:

| Python | NumPy | pandas | SciPy |
| --- | --- | --- | --- |
| 3.10-3.13 | 2.1.0 | 2.2.3 | 1.14.1 |
| 3.14 | 2.3.3 | 2.3.3 | 1.16.3 |

Bamboo-TA supports pandas 2.2.3 and newer, including pandas 3. Pandas 3 is
tested only on Python versions supported by pandas itself (currently Python
3.11 and newer). No `pandas<3` upper bound is required.

The [202612 compatibility screen](projects/indicator-correctness/index-compatibility.md)
records the exact combinations tested. The tested NumPy 2.5.5 and SciPy
1.18.1 builds require Python 3.12 or later. Let the resolver select compatible
releases for older interpreters.

Packaging metadata reads this file. Keep it synchronized with both the
minimum-dependency validation matrix and this table.

- `.[dev]` installs pytest, Hypothesis, mypy, psutil, build and Twine.
- `.[data]` installs CCXT for deliberately refreshing bundled OHLCV fixtures.
- `requirements.txt` installs only the runtime dependencies from `requirements-runtime.txt`.

## Calendar versions

Use `YYYYMM` for the first release of a month. For example, December 2026
is `202612`. Use `202612.1`, `202612.2` and so on for additional releases
that month. January 2027 starts at `202701`. Keep previous releases available
for reproducible installs. Check the package version, changelog heading,
migration guide, wheel and source archive together before uploading.

## Prepare the Release

1. Start from the intended branch and inspect `git status`, the diff against
   the previous release tag, and the commits that will be included.
2. Select a version greater than the current package version. Update
   `bamboo_ta/__version__.py`, turn the `Unreleased` changelog section into
   that version and date, and create a fresh empty `Unreleased` section.
3. Confirm that calculation changes are called out explicitly. Users must be
   able to distinguish corrected values from refactors that preserve values.
4. Do not normalize or consolidate the documented ATR/TR implementations.
   Their source-specific formulas are intentional compatibility behavior.
5. Refresh market-data fixtures only when the release deliberately requires
   it. Preview the request first, then inspect and commit the resulting JSON:

   ```bash
   python download-data.py --dry-run
   python download-data.py
   ```

   The downloader uses closed candles by default and replaces fixtures
   atomically. A routine documentation or packaging release does not require a
   network-backed fixture refresh.

6. Regenerate and validate documentation:

   ```bash
   python tools/validate_indicator_docstrings.py
   python tools/validate_indicator_examples.py
   python tools/fetchdocstrings.py
   git diff -- documentation/indicators.md README.md
   ```

   `tools/fetchdocstrings.py` owns both `documentation/indicators.md` and the README
   indicator inventory. Review intended changes, commit them, and rerun the
   generator to confirm there is no remaining drift.

7. Regenerate typing metadata after any public export or signature change,
   then verify it is deterministic:

   ```bash
   python tools/generate_type_stubs.py
   python tools/generate_type_stubs.py --check
   git diff -- bamboo_ta/*.pyi bamboo_ta/*/*.pyi bamboo_ta/py.typed
   ```

   The generator auto-discovers registered indicators. Commit its output; do
   not manually edit generated stubs and do not rely on wheel creation to make
   unreviewed API changes.

## Required Verification

Install the release checkout and run the complete repository-owned gate:

```bash
python -m pip install -e '.[dev]'
./release-check.sh
```

The script uses `.venv/bin/python` when available. It
runs pytest, focused/all-indicator execution, exact baselines, validators,
exports, a quick benchmark, generated-stub drift checks, compilation, wheel
build/Twine and typing-metadata inspection, and installed-wheel CLI tests.
Temporary benchmark, build, and smoke-test artifacts are removed automatically.

Release expectations:

- Pytest and both all-indicator entry points finish without failures.
- The installed CLI entry points behave the same as their wrappers in `tools/`.
- Documentation generation leaves no uncommitted generated-file changes.
- The indicator-values exporter reports zero method failures. Its timestamped
  HTML output is a local execution overview, not an external TradingView or
  third-party calculation comparison.
- The authoritative baseline comparator reports zero failures and does not
  modify either baseline artifact. Regeneration requires explicit review as
  documented in `documentation/indicator_baselines.md`.
- `git diff --check` is clean and `git status --short` is empty before the
  build starts.
- `tools/generate_type_stubs.py --check` passes, and the built wheel contains every
  committed `.pyi` file plus `bamboo_ta/py.typed`.

For calculation-affecting work, run the authoritative comparator before and
after the change and keep any additional analytical or third-party evidence
required by the indicator contract. A new baseline corpus must never be
accepted solely to make a changed calculation pass.

The local gate uses the bounded deterministic property profile. Before a
calculation-sensitive release, optionally run the broader profile:

```bash
BAMBOO_TA_HYPOTHESIS_PROFILE=full python -m pytest -q tests/test_property_contracts.py
```

Performance reports are diagnostic evidence, not calculation proof. Compare
only equivalent machines, interpreters, dependencies, versions, and artifact
types as documented in `benchmarks/README.md`.

### Local verification scope

Run `BAMBOO_TA_PYTHON=/path/to/python ./release-check.sh` to select a
prepared interpreter. The script stops at the first failure. Each run covers
one interpreter and dependency combination. Repeat in separate environments
for the supported versions you intend to verify.

## Build and verify the PyPI distributions

The local gate checks one environment. For minimum dependency checks use
`ci/constraints-minimum-python310.txt` on Python 3.10 and
`ci/constraints-minimum-python314.txt` on Python 3.14 in separate environments.

Start with an empty `dist/` directory. Build the portable wheel from the
source distribution and check both artifacts.

```bash
python -m build
python -m twine check dist/*.tar.gz dist/*.whl
```

Confirm that the two filenames contain the intended version and the wheel
ends in `-py3-none-any.whl`. Test that exact wheel outside the checkout.

```bash
smoke=$(mktemp -d)
python -m venv "$smoke/venv"
"$smoke/venv/bin/python" -m pip install dist/*.whl
(
  cd "$smoke" &&
  venv/bin/python -m pip check &&
  venv/bin/python -c 'import bamboo_ta as bta; print(bta.__version__)' &&
  venv/bin/bta-test-indicators relative_strength_index 1d &&
  venv/bin/bta-test-all-indicators 1d
)
```

Also launch the interactive browser with `bta-start-here` or its alias
`start-here` in the smoke environment.

## Verify on TestPyPI

Check the target project and authenticated publishing identity separately
for TestPyPI and PyPI. Use a clean distribution directory containing only
the two reviewed files. Record both SHA-256 digests before upload.

```bash
python -m twine upload --repository testpypi dist/*.tar.gz dist/*.whl
```

Download the exact version from TestPyPI with `pip download --no-deps`
and `--index-url https://test.pypi.org/simple/`. Verify the downloaded
wheel and source distribution against the local digests. Install the wheel
in a fresh environment with dependencies from PyPI, then repeat the smoke
checks above. Resolve any discrepancy before proceeding.

## Publish to PyPI

After release approval, verify the PyPI account and project permissions.
Upload only the two verified files from the same build.

```bash
python -m twine upload dist/*.tar.gz dist/*.whl
```

Confirm the version and both files on PyPI and record the release commit.
