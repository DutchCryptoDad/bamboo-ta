# Bamboo-TA release on PyPI

Start with the [release manager](#release-manager) for guided publication.
For the manual workflow, follow the steps below in order in one Bash or Zsh terminal on macOS or Linux.
Start in the repository root. Stop if a command fails or a version or checksum
differs. Upload commands publish files immediately.

1. [Prepare the environment](#prepare-the-environment) and [release commit](#prepare-the-release).
2. [Run the release checks](#required-verification).
3. [Build the wheel and source distribution](#build-the-wheel-and-source-distribution).
4. [Test the local wheel](#test-the-local-wheel).
5. [Configure tokens](#publishing-accounts-and-tokens) and [publish to TestPyPI](#publish-to-testpypi).
6. [Publish to PyPI](#publish-to-pypi) and [tag the release](#tag-the-release).

## Release manager

Use `./publish.sh` from a macOS or Linux checkout for the guided menu.
It is a maintainer tool in the repository. Installing the library from
PyPI does not install it. Use the development environment below, Git
and GitHub CLI authenticated on github.com. Run `./publish.sh --help`
for the command list. Set `BAMBOO_TA_PYTHON` to override the local
`.venv/bin/python` or the fallback `python3`.

| Menu | Command | Result |
| --- | --- | --- |
| 1 | `./publish.sh --check` | Run the full release gate between exact indicator and research hash checks. |
| 2 | `./publish.sh --build` | Build once, strip local tar ownership, inspect both archives, run strict Twine checks and install the wheel in a fresh environment. |
| 3 | `./publish.sh --test` | Request approval and upload the pair to TestPyPI. |
| 4 | `./publish.sh --verify-test` | Verify the two registry digests, download and hash both files and test the installed wheel. |
| 5 | `./publish.sh --production` | Repeat TestPyPI verification and request separate approval for PyPI. |
| 6 | `./publish.sh --verify-production` | Verify both production files and run the installed commands. |
| 7 | `./publish.sh --github` | Verify both registries again, review the changelog notes and confirm the annotated tag and GitHub release. |
| 8 | `./publish.sh --all` | Run the sequence with interactive approval at each publication boundary. |
| 0 | Exit | Leave without running an action. |

### Local rehearsal

Install this checkout with `python -m pip install -e '.[dev]'` so the
benchmark can read the correct package version. From a clean, committed
`dev` checkout, run only the first two commands.
They use temporary copies of indexed files, so ignored exports and stale
build trees stay outside the build. Dependency installation may use the
network. These steps do not upload files or modify remote references.

```bash
./publish.sh --check
./publish.sh --build
```

Use [selective transfer](#selective-transfer-from-dev-to-main) to prepare
`main`. Finalize the candidate label, release date, notes and version. Review
the changes, commit and push them under the normal privacy policy. Run
checks and build again on `main`. The manager refuses a dirty checkout,
detached HEAD or a release commit different from `origin/main` during
publication. It never switches branches, commits or pushes a branch.

### Publishing an approved release

Use **either** menu 8 on a fresh release **or** the separate actions in
order. After a successful build, continue with menu 3. Do not start over.
The steps below include real uploads and the public GitHub release. Run
each only when authorized.

```bash
./publish.sh --test
./publish.sh --verify-test
./publish.sh --production
./publish.sh --verify-production
./publish.sh --github
```

The manager checks the Git push credential, author, committer, GitHub CLI
login and repository write access for DutchCryptoDad. The release commit
must use the approved GitHub noreply address. GitHub credentials cannot
establish who owns a PyPI token. Before each upload, sign in separately to
the correct [registry account](#publishing-accounts-and-tokens), check
DutchCryptoDad, two-factor authentication, the project role and token scope.
Only confirm the exact on-screen phrase if those checks pass. The registry
enforces token validity and upload rights during upload. This manual account
check is essential. There is no unattended approval option.

Keep separate project-scoped tokens in a password manager. Paste only the
requested token into the hidden prompt. The manager passes it to Twine in
the child environment, disables interactive fallback and uses a fixed HTTPS
endpoint with an empty Twine configuration. It does not save tokens, accept
them as arguments or print upload output. Never paste a token at a confirmation
prompt. A separate version-specific confirmation is required for production.
The GitHub action requires the tag and exact commit in its confirmation.

### Files and recovery

The manager prints the build directory. It keeps the checked commit and
release pair under the local Git directory, outside tracked source files.
Find them with

```bash
git_dir=$(git rev-parse --absolute-git-dir)
release_dir="$git_dir/bamboo-releases/$(git branch --show-current)/$(git rev-parse HEAD)/dist"
ls -l "$release_dir"
cat "$release_dir/release.json"
```

Keep this directory private and retain it until verification finishes.
The manifest binds both SHA-256 digests to the branch, version and commit.
Never edit the receipt or manifest. A second build refuses to replace
the first one. The manager rejects existing versions, unexpected members,
sensitive text, mismatches and yanked files. Review the archives and release
diff yourself as automated scanning cannot recognize every personal detail.

If indexing is delayed, rerun the corresponding verification action, then
continue at the next step. A partial upload needs manual investigation.
Do not rebuild, delete an earlier release or skip existing files. An existing
matching local annotated tag can be reused after an interrupted GitHub step.
Conflicting tags stop the workflow. Review any existing GitHub release before
retrying. No action rolls back a successful publication.

The remaining sections explain the manual workflow for maintainers. Avoid
mixing manually built files with a managed release.


## Prepare the environment

Use Python 3.10 or later. Create the virtual environment once. In a new
terminal, activate it again before running the remaining commands.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
python -m build --version
python -m twine --version
```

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

The [202612 compatibility screen](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-correctness/index-compatibility.md)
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

## Selective transfer from dev to main

Use one checkout. Work on `dev` for the compiler, archive studies, experimental
tools and indicator development. Never merge all of `dev` into `main`.
The release helper and its selection policy live on `dev` only. From that
branch, with development and build dependencies installed, run

```bash
python tools/prepare_main.py
python tools/prepare_main.py --check
```

The preview includes local edits. Review each addition, modification and
deletion against local `main`. The selection uses exact paths in
`ci/main-files.txt` and the Python modules and stubs in the approved baseline
manifest. List new maintained helpers and permanent tests explicitly. A
leading minus permits removal of that exact path from an older release.
Unexpected paths on main, missing files and symlinks block preparation.
Project links point back to dev. The compiler, projects and batch work stay
out of the release. Preserve required license notices and source credits.

The helper replays a binary patch in a temporary index and verifies its tree.
`--check` also runs both test suites, compares the baseline and exact hashes,
checks documentation, types and indicators, and builds and inspects the wheel
and source distribution. The temporary directory is discarded on exit.
This rehearsal does not change branches, stage files, commit, push or publish.

### Approved handoff only

After separate approval and a clean, reviewed dev commit, fetch both branches
and confirm that local and remote tips agree. Review main-only changes since
the last transfer and carry any necessary fixes into dev first. Obtain both
full commit IDs from the reviewed preview. Use a fresh directory outside Git.
Run the following in one shell, stopping on any failure.

```bash
base=REVIEWED_FULL_MAIN_SHA
source=REVIEWED_FULL_DEV_SHA
review=$(mktemp -d) &&
python tools/prepare_main.py --base "$base" --source "$source" --patch "$review/main.patch" &&
git apply --stat "$review/main.patch"
```

Inspect the patch and the printed candidate tree ID before switching. After
explicit approval to apply it, verify both tips again. Use the same checkout.

```bash
test -z "$(git status --porcelain)" &&
test "$(git rev-parse dev)" = "$source" &&
test "$(git rev-parse main)" = "$base" &&
git switch main &&
test "$(git rev-parse HEAD)" = "$base" &&
git apply --index --check "$review/main.patch" &&
git apply --index "$review/main.patch" &&
git diff --cached --check &&
git diff --cached --stat &&
git write-tree
```

Require the printed tree ID to match the verified candidate. Review the
staged content and follow the identity and privacy checks in `AGENTS.md`.
Remove the temporary patch after review. Obtain separate authorization to
commit, push, tag or upload. Run the normal release gate on the clean main
commit before publication. For later transfers, review any new changes on
main again. No second repository or full branch merge is required.

## Prepare the Release

Apply the [batch cleanup checklist](WORKFLOW.md#clean-up-each-indicator-batch)
before preparing the selective transfer. Inspect the incoming commits and the final
tree for temporary validation data. Check both the wheel and source archive
before upload. Exclude development reports, temporary hashes, raw exports,
conversion drafts, test databases and batch work directories. Keep required
runtime data, typing metadata and license notices.

1. Start from the intended branch and inspect `git status`, the diff against
   the previous release tag, and the commits that will be included.
2. Select a version greater than the current package version. Update
   `bamboo_ta/__version__.py`, turn the `Unreleased` changelog section into
   that version and date, and create a fresh empty `Unreleased` section.
   When finalizing a candidate, confirm its publication date, remove the
   candidate label and update installation examples before building.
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

Commit and review the release changes on `main`. Confirm that the version in
`bamboo_ta/__version__.py` matches the changelog heading. Refresh the editable
installation after a version change and record the commit you are testing.

```bash
git status --short --branch
git log -1 --format='%h %an <%ae> %s'
release_commit=$(git rev-parse HEAD)
python -m pip install -e '.[dev]'
./release-check.sh
git status --short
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

### Minimum dependency checks

The local gate checks one environment. For minimum dependency checks use
`ci/constraints-minimum-python310.txt` on Python 3.10 and
`ci/constraints-minimum-python314.txt` on Python 3.14 in separate environments.

## Build the wheel and source distribution

The release check deletes its temporary wheel. **Run this command to create
the files for publication.** First move any previous distributions out of
`dist/`. Verify that the checkout still matches the tested commit.

```bash
git status --short
git rev-parse HEAD
echo "$release_commit"
python -m build
```

By default, [build](https://build.pypa.io/en/stable/how-to/basic-usage.html)
creates a source archive and builds a portable wheel from that archive.
For example, version `202701` produces these two files.

```text
dist/bamboo_ta-202701.tar.gz
dist/bamboo_ta-202701-py3-none-any.whl
```

For a wheel-only development build, use `python -m build --wheel --outdir build/wheel-only`.
Skip that optional command when preparing a release. Keep the pair from the
single full build for both uploads.

Read the version from the checkout, check the exact files and save their
SHA-256 digests. The variables below are reused throughout this guide.

```bash
version=$(python -c 'import bamboo_ta as bta; print(bta.__version__)')
wheel="bamboo_ta-${version}-py3-none-any.whl"
sdist="bamboo_ta-${version}.tar.gz"
work=$(mktemp -d)
ls -lh dist/
# Remove local ownership and inspect both archives before recording hashes.
python - "$version" "dist/$wheel" "dist/$sdist" <<'PYTHON'
import sys
from pathlib import Path
from tools.publish import anonymize, inspect_archive
version, wheel, source = sys.argv[1:]
anonymize(Path(source))
for path in (wheel, source):
    inspect_archive(Path(path), version)
PYTHON
python -m twine check --strict "dist/$wheel" "dist/$sdist"
(cd dist && shasum -a 256 "$wheel" "$sdist") > "$work/SHA256SUMS"
cat "$work/SHA256SUMS"
```

Both files must pass. Keep the checksum list and commit ID with your
release records. If you rebuild, repeat the checks before any upload.

## Test the local wheel

Define this function once. Each call creates a fresh environment outside
the checkout, installs a specific wheel with dependencies from production
PyPI and verifies the installed version, dependencies and indicator commands.

```bash
check_bamboo_wheel() (
    set -e
    env_dir=$(mktemp -d "$work/smoke.XXXXXX")
    python -m venv "$env_dir"
    "$env_dir/bin/python" -m pip install --index-url https://pypi.org/simple/ "$1"
    cd "$env_dir"
    bin/python -m pip check
    bin/python -c 'import sys, bamboo_ta as bta; print(bta.__version__); sys.exit(bta.__version__ != sys.argv[1])' "$version"
    export BAMBOO_TA_HOME="$env_dir/browser"
    bin/bta-start-here --help
    bin/bta-start-here --version
    bin/start-here --search rsi
    bin/python -m bamboo_ta.start_here --run rsi --set length=7 --export rsi.csv
    test -s rsi.csv
    bin/bta-start-here --example rsi --route pipeline --save example.py
    bin/python example.py
    bin/bta-test-indicators relative_strength_index 1d
    bin/bta-test-all-indicators 1d
)
check_bamboo_wheel "dist/$wheel"
```

Expect the selected version, no broken dependencies and zero indicator
failures. Review any skipped checks. For an interactive check, run
`bta-start-here` or its alias `start-here` in the smoke environment.

## Publishing accounts and tokens

[TestPyPI](https://packaging.python.org/en/latest/guides/using-testpypi/)
and PyPI have separate accounts and credentials. Confirm that you are
signed in as **DutchCryptoDad** on each site and have permission to publish
`bamboo-ta`. Verify two-factor authentication and create a separate token
for each service.

| Target | Create a token | Check the project |
| --- | --- | --- |
| TestPyPI | [Test token](https://test.pypi.org/manage/account/token/) | [Test releases](https://test.pypi.org/project/bamboo-ta/) |
| PyPI | [Production token](https://pypi.org/manage/account/token/) | [Production releases](https://pypi.org/project/bamboo-ta/) |

Scope each token to `bamboo-ta` where possible. If the project does not yet
exist on TestPyPI, use an account-wide test token for the first upload.
Replace it with a project-scoped token and revoke the initial token afterward.

Store tokens in a password manager. At the [Twine](https://twine.readthedocs.io/)
prompt, paste the complete token starting with `pypi-`. Input is hidden.
If asked for a username, enter `__token__`. Never paste a token into a shell
command, Git file, log or chat. Check any saved Twine credentials before use.

## Publish to TestPyPI

Verify the release commit and local digests. Upload both files with the
**TestPyPI token**. Continue only after both uploads succeed.

```bash
test "$(git rev-parse HEAD)" = "$release_commit" &&
(cd dist && shasum -a 256 -c "$work/SHA256SUMS") &&
python -m twine upload --repository testpypi "dist/$wheel" "dist/$sdist"
```

### Verify the published files

Define this function once for both registries. It checks the SHA-256
digests reported for the wheel and source archive, downloads the exact
wheel without dependencies and compares its bytes with the local wheel.
The smoke test then installs dependencies from production PyPI. This keeps
unrelated packages on TestPyPI out of the installation.

```bash
verify_bamboo_release() (
    set -e
    host=$1
    python - "$host" "$version" "$work/SHA256SUMS" <<'PYTHON'
import json
import sys
from pathlib import Path
from urllib.request import urlopen

host, version, manifest = sys.argv[1:]
with urlopen(f"https://{host}/pypi/bamboo-ta/{version}/json", timeout=30) as response:
    files = json.load(response)["urls"]
published = {item["filename"]: item["digests"]["sha256"] for item in files}
for line in Path(manifest).read_text().splitlines():
    digest, filename = line.split()
    if published.get(filename) != digest:
        raise SystemExit(f"Missing file or checksum mismatch for {filename}")
    print(f"Verified {filename}")
PYTHON
    python -m pip download --no-cache-dir --no-deps --only-binary=:all: \
        --index-url "https://$host/simple/" --dest "$work/$host" "bamboo-ta==$version"
    cmp "dist/$wheel" "$work/$host/$wheel"
    check_bamboo_wheel "$work/$host/$wheel"
)
verify_bamboo_release test.pypi.org
```

If the new files are still being indexed, wait and rerun verification.
Investigate a checksum mismatch before continuing. Never overwrite an
existing release or silently skip a failed upload.

## Publish to PyPI

After TestPyPI verification and release approval, check the production
account again. Use the **production PyPI token** and the same two files.
Keep earlier releases available for pinned installations.

```bash
test "$(git rev-parse HEAD)" = "$release_commit" &&
(cd dist && shasum -a 256 -c "$work/SHA256SUMS") &&
python -m twine upload --repository pypi "dist/$wheel" "dist/$sdist"
```

After both uploads succeed, verify the production files and check which
version pip offers by default.

```bash
verify_bamboo_release pypi.org
python -m pip index versions bamboo-ta --index-url https://pypi.org/simple/
```

Confirm the version and both files on the [PyPI project page](https://pypi.org/project/bamboo-ta/).
Users can now upgrade with `python -m pip install --upgrade bamboo-ta`.

## Tag the release

Use the exact PyPI version as the GitHub tag, including any monthly revision
(for example, `202701` or `202701.1`). Leave historical tags unchanged.

Verify the remote repository, Git author and authenticated GitHub account
before pushing. Use DutchCryptoDad and the GitHub no-reply address.
Confirm that the reviewed commit is on `origin/main` and that the tag is
unused. Stop if any identity or commit differs.

```bash
git remote get-url --push origin
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
git fetch origin main --tags
git log -1 --oneline "$release_commit"
git tag --list "$version"
```

Create the annotated tag at the tested commit and push only that tag.

```bash
git merge-base --is-ancestor "$release_commit" origin/main &&
git tag -a "$version" "$release_commit" -m "Bamboo TA $version" &&
git push origin "refs/tags/$version"
```

## Independent indicator validation

Use the [validation framework](https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/projects/indicator-validation-framework/README.md) before accepting reference changes.
Record independent expected values, input identity, source settings, precision,
excluded history, first valid row, exact event alignment and closed-bar tests.
Use an absolute tolerance of 1e-9 and zero relative tolerance. Keep raw exports
and generated reports local. Treat insufficient precision, missing references
and unconfirmed timing as open findings. Report visual review separately.
The analytical release pilot cannot certify TradingView parity.
