# Indicator-to-Wheel Workflow

This is the concise maintainer checklist. The complete explanations and Linux
alternative are in the README's "End-to-end maintainer workflow" section.

## Prepare and validate an indicator

```bash
source .venv/bin/activate
python indicator_baselines.py compare
```

Add and publicly register the indicator, together with focused calculation
tests and independent reference evidence. Then regenerate documentation and
typing metadata:

```bash
python fetchdocstrings.py
python generate_type_stubs.py
python generate_type_stubs.py --check

./release-check.sh
./MACOS-CREATE-WHEELS.sh
```

For a new indicator, generate and review a baseline candidate outside the
repository:

```bash
python indicator_baselines.py generate --review \
  --output /tmp/indicator_baselines.json.gz \
  --manifest-output /tmp/indicator_baseline_manifest.json

python indicator_baselines.py diff \
  --candidate-baseline /tmp/indicator_baselines.json.gz \
  --candidate-manifest /tmp/indicator_baseline_manifest.json \
  --expect-added <indicator_name>

python indicator_baselines.py compare \
  --baseline /tmp/indicator_baselines.json.gz \
  --manifest /tmp/indicator_baseline_manifest.json
```

Only after independently confirming the calculation and reviewing the exact
candidate diff should you promote it:

```bash
cp /tmp/indicator_baselines.json.gz tests/baselines/indicator_baselines.json.gz
cp /tmp/indicator_baseline_manifest.json tests/baselines/indicator_baseline_manifest.json
python indicator_baselines.py compare
```

Finish the repository verification:

```bash
python validate_indicator_docstrings.py
python validate_indicator_examples.py
python export_indicator_values.py
python test_indicator.py <indicator_name> 1d
python test_all_indicators.py 1d
./release-check.sh
```

## Prepare the release

Update the package version and `CHANGELOG.md`, commit the complete release, and
confirm that the release checkout is clean before building native wheels:

```bash
git status --short
```

## Build macOS wheels

```bash
./MACOS-INSTALL-BUILD-PREREQUISITES.sh --check

# Run without --check only if prerequisites are missing.
./MACOS-INSTALL-BUILD-PREREQUISITES.sh

./MACOS-CREATE-WHEELS.sh
find wheelhouse/macos/<version>/wheels -name '*.whl' -print | sort
```

Use `--yes` with the prerequisite installer only when deliberately skipping
its confirmation prompt.

## Test the built wheel

Use a matching Python minor version and architecture in a clean environment
outside the repository:

```bash
python3.14 -m venv /tmp/bamboo-ta-wheel-test
source /tmp/bamboo-ta-wheel-test/bin/activate
python --version
python -c "import platform; print(platform.machine())"
python -m pip install --upgrade pip
python -m pip install \
  /opt/bamboo-ta/wheelhouse/macos/<version>/wheels/bamboo_ta-<version>-cp314-cp314-macosx_11_0_arm64.whl

cd /tmp
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-start-here --help
bta-test-indicators <indicator_name> 1d
bta-test-all-indicators 1d
```

Replace every `<version>` placeholder with the release version. Do not reuse an
already published version for different artifacts.
