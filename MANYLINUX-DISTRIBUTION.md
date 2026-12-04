# Manylinux Distribution Guide

`RELEASE.md` is the authoritative release runbook. This guide documents the
Linux x86_64 helper in detail and does not replace the versioning, testing, or
artifact checks required by `RELEASE.md`.

The helper builds Bamboo-TA inside a controlled manylinux container, repairs
the compiled wheels with `auditwheel`, and creates one ZIP deliverable per
wheel. Linux wheels cannot be converted into macOS or Windows wheels by
renaming them.

## 1. Supported build matrix

`MANYLINUX-CREATE-WHEELS.sh` builds compiled Linux x86_64 wheels for CPython
3.10, 3.11, 3.12, 3.13, and 3.14. Each Python ABI receives its own wheel.

The default container is:

```text
quay.io/pypa/manylinux2014_x86_64
```

An arm64 Linux release requires a separate manylinux arm64 workflow and native
or emulated validation. The maintained helper does not currently build it.

## 2. Prerequisites on Linux

The maintained setup helper supports common `apt-get`, `dnf`, `yum`, `pacman`,
and `zypper` hosts. It previews package, service, and Docker-group changes and
asks before using administrator privileges:

```bash
./LINUX-INSTALL-BUILD-PREREQUISITES.sh --check
./LINUX-INSTALL-BUILD-PREREQUISITES.sh --dry-run
./LINUX-INSTALL-BUILD-PREREQUISITES.sh
```

Docker group membership is displayed explicitly because it grants
root-equivalent host access. Log out and back in if the helper adds your user to
that group. The helper does not install CPython 3.10 through 3.14 on the host;
the manylinux image already contains the complete interpreter matrix.

To install Docker and ZIP tooling manually on Linux Mint or Ubuntu:

```bash
sudo apt update
sudo apt install -y docker.io zip unzip
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
```

Log out and back in after changing Docker group membership, then verify:

```bash
docker --version
docker run --rm hello-world
zip -v
unzip -v
```

The build downloads the manylinux image and Python build dependencies, so the
host also needs network access and enough disk space for five compiled builds.

## 3. Prepare the release checkout

Before building:

1. Set a new intended release version in `bamboo_ta/__version__.py`.
2. Put the intended release notes under `## [Unreleased]` in `CHANGELOG.md`.
3. Complete the tests and checks in `RELEASE.md`.
4. Commit all intended source changes.
5. Start with no old `wheelhouse/` output.

The Linux helper promotes a nonempty `Unreleased` section to the package
version and current date before building. Review and commit that changelog
change as part of the release. Do not run it while the package still has an
already-released version, because that would create a duplicate release entry.

Move old build output aside instead of mixing versions:

```bash
mv wheelhouse wheelhouse.previous
```

`wheelhouse/` is intentionally ignored by Git. Wheels and packaged ZIP files
must not be committed to the source repository.

## 4. Build and repair the wheels

Run the maintained helper from the repository root:

```bash
bash MANYLINUX-CREATE-WHEELS.sh
```

Set `MANYLINUX_IMAGE` only if a different, reviewed, x86_64 manylinux image is
intentionally required:

```bash
MANYLINUX_IMAGE=quay.io/pypa/manylinux2014_x86_64 \
  bash MANYLINUX-CREATE-WHEELS.sh
```

The helper installs only the PEP 517 and Cython build tools independently for
every supported CPython, enables `BAMBOO_TA_BUILD_COMPILED=1`, repairs the raw
wheels with `auditwheel`, and packages each repaired wheel with an installation
README. NumPy, pandas, and SciPy are runtime dependencies recorded in the wheel
metadata; they are intentionally not installed in the manylinux build
environment because Bamboo-TA's extensions do not compile against their C
headers.

The later installed-wheel smoke tests use the Python-specific minimum
constraints under `ci/` and require binary dependency wheels. CPython
3.10-3.13 are validated in the manylinux2014 image. CPython 3.14 is validated in
`quay.io/pypa/manylinux_2_28_x86_64` because the minimum supported NumPy and
pandas CPython 3.14 wheels require glibc 2.27/2.28 even though Bamboo-TA's own
compiled wheel and the matching SciPy wheel remain manylinux2014-compatible.
Override that runtime image with `MANYLINUX_CP314_TEST_IMAGE` only after
reviewing an equivalent image.

This split validates the documented dependency floors while preventing an
unconstrained newer NumPy, pandas, or SciPy source release from being compiled
inside the intentionally minimal build image. Test the latest compatible
dependency matrix separately as described in `RELEASE.md`.

## 5. Output layout

```text
wheelhouse/
├── raw/
│   └── bamboo_ta-<version>-cp3xx-cp3xx-linux_x86_64.whl
├── repaired/
│   └── bamboo_ta-<version>-cp3xx-cp3xx-manylinux2014_x86_64.whl
└── package/
    ├── README_cp3xx_manylinux2014_x86_64.txt
    └── bamboo_ta_<version>_cp3xx_manylinux2014_x86_64.zip
```

- `raw/` contains direct build output. Do not distribute these wheels.
- `repaired/` contains the portable wheels repaired and retagged by
  `auditwheel`. These are the installable artifacts.
- `package/` contains one ZIP deliverable per repaired wheel and its generated
  installation README.

List the completed matrix:

```bash
find wheelhouse/repaired -maxdepth 1 -name '*.whl' -print | sort
find wheelhouse/package -maxdepth 1 -name '*.zip' -print | sort
```

Confirm that CPython tags `cp310` through `cp314` are present and that every
distributed wheel has a manylinux platform tag. Never distribute a file from
`wheelhouse/raw/`.

## 6. Verify before distribution

Install each repaired wheel with its matching Python version in a fresh
environment outside the source checkout:

```bash
python3.14 -m venv /tmp/bta-manylinux-wheel-test
source /tmp/bta-manylinux-wheel-test/bin/activate
python -m pip install /absolute/path/to/bamboo_ta-<version>-cp314-cp314-manylinux2014_x86_64.whl
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-start-here --help
bta-test-indicators relative_strength_index 1d
bta-test-all-indicators 1d
deactivate
```

Repeat with CPython 3.10 through 3.14. Confirm the package version, ABI tag,
platform tag, import, console commands, and indicator results before
distributing the matching ZIP files.

## 7. Troubleshooting

### `docker: command not found`

Run `./LINUX-INSTALL-BUILD-PREREQUISITES.sh`, or install Docker manually and
verify the daemon is running.

### Permission denied on the Docker socket

Log out and back in after `usermod -aG docker "$USER"`, then rerun
`docker run --rm hello-world`.

### The customer cannot install the wheel

Confirm that the file came from `wheelhouse/repaired/`, that its CPython ABI
matches the customer's interpreter, and that the machine is Linux x86_64.

### Old or duplicate artifacts appear

Move the entire existing `wheelhouse/` aside before rebuilding. Do not combine
outputs from different source commits or package versions.

### Cython compilation fails

Run the repository test suite first:

```bash
python test_all_indicators.py 1d
```

Then inspect the first compiler error instead of distributing a partial matrix.

If pip tries to build NumPy before Bamboo-TA and reports that NumPy requires a
newer GCC than the manylinux image provides, confirm that the build-tool install
line in `MANYLINUX-CREATE-WHEELS.sh` does not include NumPy, pandas, or SciPy.
Those packages must remain runtime wheel metadata rather than prerequisites for
compiling Bamboo-TA.

### The changelog receives a duplicate version

The package version was not advanced before running the helper. Restore the
changelog deliberately, choose the intended new version, and rebuild from a
reviewed release state.

For native Mac instructions, see `MACOS-DISTRIBUTION.md`. For cross-platform
constraints and possible future CI automation, see
`MULTI_OS_WHEEL_CREATION_INFORMATION.md`.
