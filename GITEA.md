# Gitea and Local Release Verification

Gitea hosts the Bamboo-TA repository, issues, and commit history. This project
does not require Gitea Actions or a separately installed Actions runner. The
previous checked-in workflow was deliberately removed because maintaining
runner infrastructure was disproportionate for this private, single-maintainer
library.

## Run the complete local gate

Create or activate the development environment once:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
```

Then run the complete release gate from the repository root:

```bash
./release-check.sh
```

The script automatically prefers `.venv/bin/python`. To use another prepared
interpreter explicitly:

```bash
BAMBOO_TA_PYTHON=/path/to/python ./release-check.sh
```

The command stops at the first failure and returns a nonzero exit status. It
runs:

- dependency and package-version checks;
- the full pytest suite with the deterministic bounded Hypothesis profile;
- exact direct/accessor/pipeline calculation baselines;
- focused and complete public-indicator execution;
- docstring and executable-example validators;
- the HTML indicator-values export;
- the quick runtime and peak-memory benchmark;
- Python compilation and `git diff --check`;
- pure-Python wheel build and Twine inspection; and
- installation and CLI testing from a temporary environment outside the
  checkout.

Benchmark, wheel, and smoke-test files are created under a unique `/tmp`
directory and removed automatically. The timestamped HTML values report is
written to the repository root by `export_indicator_values.py`; it is ignored
by Git and remains available for manual inspection.

## What the local gate proves

A successful run proves that the checkout, calculations, documentation
examples, benchmark harness, packaging metadata, and installed wheel work in
the selected local Python environment. It does not claim to test all supported
Python or dependency versions simultaneously.

Before a public release, use the dependency matrix in `RELEASE.md` when those
additional environments are materially needed. Native compiled Linux and macOS
wheels still require their platform-specific procedures in
`MANYLINUX-DISTRIBUTION.md` and `MACOS-DISTRIBUTION.md`.

## Gitea Actions state

There is intentionally no workflow under `.gitea/workflows/`, no `bamboo-ci`
runner label, and no runner registration token to configure. A queued run from
the removed workflow can be cancelled in Gitea's **Actions** page. No repository
or package functionality depends on that run.
