# Bamboo-TA Release Runbook

This document is the authoritative release procedure for Bamboo-TA. The
package supports CPython 3.10 through 3.14 and can be distributed either as a
pure-Python wheel or as opt-in compiled wheels.

## Current Release Status

- The release checkout is version `1.3.4`; its pandas 2/3 compatibility and
  manylinux wheel-workflow fixes are recorded in `CHANGELOG.md`.
- The latest existing tag remains `v1.0`. Create a `v1.3.4` tag only from the
  verified release commit when the release is ready to publish.
- WordPress publishing is no longer part of the project or its release
  process. The maintained documentation workflow generates
  `documentation/indicators.md` and the README indicator inventory directly
  from indicator docstrings.
- `release-check.sh` provides the complete local release-safety gate without a
  Gitea Actions runner. Native compiled-wheel production remains a separate
  platform-owned process.

Snapshot from 2026-08-15:

- `python -m pytest -q`: 360 tests and 1,094 subtests passed.
- The complete public-indicator harness: 267 passed, 5 skipped, 0 failed.
- The authoritative calculation corpus: 267 direct, 227 accessor, and 227
  pipeline baselines passed with zero failures.
- Documentation generation is deterministic and its regression test passes.
- `export_indicator_values.py` executed 908 documented methods with zero
  failures and records each indicator's declared parameter signature.
- Deprecation, future, and chained-assignment warnings fail the complete
  indicator suite under pandas 2 and pandas 3; no pandas compatibility warning
  is allowlisted.
- Registry-derived typing covers all 267 public indicators with 271 generated
  stub files; valid mypy examples pass and invalid keywords are rejected.
- A representative CPython 3.14 arm64 compiled macOS wheel contained 264
  compiled modules, all 271 stubs, and the `py.typed` marker.
- The `1.3.1` release contents are integrated on `main`; verify the exact
  release commit again before building publishable artifacts.

The snapshot is informational. Always run the complete procedure below from
the exact commit that will be tagged.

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

Packaging metadata reads this file. Keep it synchronized with both the
minimum-dependency validation matrix and this table.

- `.[dev]` installs pytest, Hypothesis, mypy, psutil, build, Twine, and Cython
  release tooling.
- `.[data]` installs CCXT for deliberately refreshing bundled OHLCV fixtures.
- `requirements.txt` is a broader development convenience file; it is not the
  runtime packaging contract.
- Normal builds create a pure-Python wheel.
- Set `BAMBOO_TA_BUILD_COMPILED=1` only when intentionally producing a
  platform-specific Cython wheel.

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
   python validate_indicator_docstrings.py
   python validate_indicator_examples.py
   python fetchdocstrings.py
   git diff -- documentation/indicators.md README.md
   ```

   `fetchdocstrings.py` owns both `documentation/indicators.md` and the README
   indicator inventory. Review intended changes, commit them, and rerun the
   generator to confirm there is no remaining drift.

7. Regenerate typing metadata after any public export or signature change,
   then verify it is deterministic:

   ```bash
   python generate_type_stubs.py
   python generate_type_stubs.py --check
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

The script uses `.venv/bin/python` when available. Set
`BAMBOO_TA_PYTHON=/path/to/python` to select another prepared environment. It
runs pytest, focused/all-indicator execution, exact baselines, validators,
exports, a quick benchmark, generated-stub drift checks, compilation, wheel
build/Twine and typing-metadata inspection, and installed-wheel CLI tests.
Temporary benchmark, build, and smoke-test artifacts are removed automatically.

Release expectations:

- Pytest and both all-indicator entry points finish without failures.
- The installed CLI entry points behave the same as their root-level wrappers.
- Documentation generation leaves no uncommitted generated-file changes.
- The indicator-values exporter reports zero method failures. Its timestamped
  HTML output is a local execution overview, not an external TradingView or
  third-party calculation comparison.
- The authoritative baseline comparator reports zero failures and does not
  modify either baseline artifact. Regeneration requires explicit review as
  documented in `documentation/indicator_baselines.md`.
- `git diff --check` is clean and `git status --short` is empty before the
  build starts.
- `generate_type_stubs.py --check` passes, and the built wheel contains every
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

## Local Release Safety Gate

The maintained release gate is `./release-check.sh`; Gitea Actions and runner
infrastructure are intentionally not required. `GITEA.md` documents this
decision and the exact scope of the local command. The script verifies one
selected interpreter/dependency environment at a time. Use the matrix below
only when a public release warrants explicit testing of every supported edge.

## Pandas and Dependency Matrix

Before publishing, test all rows below. A row is complete only when the source
checkout and the native compiled artifact both pass with warnings promoted to
errors and the authoritative baseline comparison reports no drift.

| Matrix row | Python | pandas | Source | Compiled artifacts |
| --- | --- | --- | --- | --- |
| Minimum | 3.10 | 2.2.3 | editable install | Linux and macOS |
| Latest pandas 2 | every supported Python minor | latest 2.x | editable install | Linux and macOS |
| Latest pandas 3 | pandas-supported Python minors | latest 3.x | editable install | Linux and macOS |

For every environment:

1. Create a fresh environment for each supported Python minor version.
2. Install the version-selected floors from `requirements-runtime.txt`, then
   install the project without replacing them.
3. Run `./release-check.sh`. Its complete indicator pass includes
   `PYTHONWARNINGS=error`, and its baseline gate compares direct, accessor, and
   pipeline values, NaN positions, indexes, names, columns, signatures,
   parameters, provenance, and ATR identity.
4. Repeat with the latest compatible NumPy, pandas, and SciPy versions.
5. Install each native wheel in a clean environment and run:

   ```bash
   python -c "import importlib, bamboo_ta, pandas; m = importlib.import_module('bamboo_ta.trend.adaptive_supertrend'); print(bamboo_ta.__version__, pandas.__version__, m.__file__); assert m.__file__.endswith('.so')"
   bta-test-all-indicators 1d
   PYTHONWARNINGS=error bta-test-all-indicators 1d
   ```

6. Record the exact Python, pandas, NumPy, SciPy, OS, architecture, artifact,
   and command results in the release notes. Linux evidence cannot substitute
   for macOS evidence or vice versa.

Resolve incompatibilities in metadata or code before publishing. Do not raise
a documented floor merely to bypass an uninvestigated failure.

## Build and Inspect Artifacts

Build from a clean checkout with empty `dist/` and `wheelhouse/` directories.

Pure-Python source and wheel artifacts:

```bash
python -m build --sdist --wheel
python -m twine check dist/*
```

Opt-in compiled wheel for the current native platform:

```bash
BAMBOO_TA_BUILD_COMPILED=1 python -m build --wheel --no-isolation
python -m twine check dist/*
```

For repaired Linux wheels, use the maintained manylinux helper documented in
`MANYLINUX-DISTRIBUTION.md`. On a native Mac, follow
`MACOS-DISTRIBUTION.md`. Check or install the native host prerequisites before
running the corresponding build helper:

```bash
./LINUX-INSTALL-BUILD-PREREQUISITES.sh --check
# On the Linux release host:
bash MANYLINUX-CREATE-WHEELS.sh

./MACOS-INSTALL-BUILD-PREREQUISITES.sh --check
# On the macOS release host:
./MACOS-CREATE-WHEELS.sh
```

Run the prerequisite command without `--check` to preview and install anything
missing. It asks for confirmation before administrator-level changes; use
`--dry-run` for a read-only command preview.

It uses cibuildwheel to build, repair, inspect, and smoke-test CPython 3.10-3.14
wheels. On Apple Silicon it builds both `arm64` and `x86_64` by default and
requires Rosetta 2 to validate the Intel wheels. An Intel build host produces
only `x86_64`; use Apple Silicon plus Rosetta for the complete Mac matrix.
Windows wheels still require a native Windows runner, as described in
`MULTI_OS_WHEEL_CREATION_INFORMATION.md`. Compiled wheels must cover every
advertised Python/OS/architecture combination; do not describe a manually
built subset as a complete multi-platform release.

## Test the Built Artifacts

For each artifact type, create a fresh environment, install from the artifact
rather than the source tree, and run:

```bash
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-start-here --help
bta-test-indicators relative_strength_index 1d
bta-test-all-indicators 1d
```

Also verify that:

- the installed version is the intended new release version;
- `bamboo_ta/data/BTC_USDT-1d.json` is available to the installed CLIs;
- package imports work outside the repository directory;
- a compiled wheel imports its compiled modules on the target platform;
- installing on each supported Python version resolves the intended runtime
  dependency branch.

## Publish and Tag

1. Publish one coherent version containing the source distribution,
   pure-Python wheel, and all advertised compiled wheels.
2. Install that published version in a clean environment and repeat the CLI
   smoke tests.
3. Create and push the matching Git tag only after the published artifacts are
   verified.
4. Keep the changelog, package version, artifact filenames, and tag identical.

If any post-publish check fails, stop distribution of additional artifacts,
document the affected platforms, and prepare a new patch version. Do not
silently replace artifacts under an existing version.
