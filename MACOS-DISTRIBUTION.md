# macOS Distribution Guide

`RELEASE.md` is the authoritative release runbook. This guide documents the
native macOS wheel helper in detail. It does not replace the versioning,
testing, or artifact checks required by `RELEASE.md`.

The goal is to build compiled Bamboo-TA wheels without distributing the
indicator implementation source files. macOS wheels must be built on macOS;
renaming a Linux wheel or changing its platform tag does not make it compatible.

## 1. Supported build matrix

`MACOS-CREATE-WHEELS.sh` builds CPython 3.10 through 3.14 wheels.

- On Apple Silicon, the default is separate `arm64` and `x86_64` wheels.
- On an Intel Mac, the script builds `x86_64` wheels only.
- Each Python ABI receives its own wheel. A `cp310` wheel cannot be installed
  by CPython 3.11.

Use an Apple Silicon release host with Rosetta 2 for the complete matrix. The
script creates architecture-specific wheels, not a single `universal2` wheel.

## 2. Prerequisites

Use a native Mac with:

- Xcode Command Line Tools;
- Git, `zip`, and `unzip`;
- a working Python 3 command for the temporary build environment;
- Rosetta 2 when building Intel wheels on Apple Silicon;
- the official universal2 CPython framework installers from
  [python.org](https://www.python.org/downloads/macos/) for every requested
  Python version.

The maintained setup helper detects the complete requested matrix, previews
every system change, and asks before using administrator privileges:

```bash
./MACOS-INSTALL-BUILD-PREREQUISITES.sh --check
./MACOS-INSTALL-BUILD-PREREQUISITES.sh --dry-run
./MACOS-INSTALL-BUILD-PREREQUISITES.sh
```

It downloads reviewed official Python.org `.pkg` files and validates Apple's
signature chain, notarization when reported, and the exact reviewed signer team
ID before installing a missing framework. Python 3.10.11 legitimately uses
macOS release manager Ned Deily's legacy ID `DJ3H93M7VJ`; newer pinned packages
use the Python Software Foundation ID `BMM5U3QVKW`. It also starts Apple's
Command Line Tools installer when needed and installs Rosetta when Intel wheels
are requested on Apple Silicon. The Command Line Tools window must still be
completed interactively.

To prepare only a deliberate Python subset, match the later build selector:

```bash
MACOS_PYTHON_VERSIONS="3.14" ./MACOS-INSTALL-BUILD-PREREQUISITES.sh
MACOS_BUILD="cp314-macosx_*" ./MACOS-CREATE-WHEELS.sh
```

Alternatively, install or verify the platform tools manually:

```bash
xcode-select --install
xcode-select -p
git --version
python3 --version
zip -v
unzip -v
```

On Apple Silicon, install Rosetta 2 once if Intel wheels are required:

```bash
softwareupdate --install-rosetta --agree-to-license
/usr/bin/arch -x86_64 /usr/bin/true
```

Install CPython 3.10, 3.11, 3.12, 3.13, and 3.14 with the installers from
python.org. The script verifies the corresponding executables below
`/Library/Frameworks/Python.framework/Versions/` before starting the build.
Homebrew or pyenv Python alone is not sufficient for the complete local
cibuildwheel matrix used by this helper.

The prerequisite helper intentionally does not silently modify the Mac.
`--check` and `--dry-run` are read-only; normal installation asks once, and
`--yes` skips the helper's confirmation for explicitly approved automation;
Apple's Command Line Tools window can still require interaction.

## 3. Prepare the release checkout

Before building:

1. Set the intended version in `bamboo_ta/__version__.py`.
2. Update `CHANGELOG.md` and complete the verification in `RELEASE.md`.
3. Commit all intended release changes so `git status --short` is empty.
4. Confirm that `wheelhouse/macos/<version>/` does not already exist.

The helper refuses a dirty checkout by default and refuses to overwrite an
existing output directory. Move an old output directory aside if a rebuild is
needed:

```bash
mv wheelhouse/macos/<version> wheelhouse/macos/<version>.previous
```

`wheelhouse/` is intentionally ignored by Git. Build and ZIP artifacts must
not be committed to the source repository.

## 4. Build the complete macOS matrix

From the repository root, make sure the helper is executable and run it:

```bash
chmod +x MACOS-CREATE-WHEELS.sh
./MACOS-CREATE-WHEELS.sh
```

On Apple Silicon this single command builds both `arm64` and `x86_64` wheels
for CPython 3.10 through 3.14. You do not need to set `MACOS_ARCHS` for the
normal complete release build.

The helper creates an isolated environment, installs `cibuildwheel>=4,<5`,
enables Bamboo-TA's compiled Cython build mode, repairs the wheels with the
normal cibuildwheel macOS tooling, and smoke-tests each wheel. It also verifies
that compiled extension modules are present and rejects unexpected Python
implementation source files.

## 5. Build overrides

Use overrides for deliberate partial or development builds only:

| Purpose | Command |
| --- | --- |
| Apple Silicon wheels only | `MACOS_ARCHS=arm64 ./MACOS-CREATE-WHEELS.sh` |
| Intel wheels only | `MACOS_ARCHS=x86_64 ./MACOS-CREATE-WHEELS.sh` |
| CPython 3.14 only | `MACOS_BUILD="cp314-macosx_*" ./MACOS-CREATE-WHEELS.sh` |
| Different host Python | `HOST_PYTHON=/path/to/python3 ./MACOS-CREATE-WHEELS.sh` |
| Deliberate dirty-tree test | `ALLOW_DIRTY=1 ./MACOS-CREATE-WHEELS.sh` |
| Different output root | `MACOS_OUTPUT_ROOT=/path/to/output ./MACOS-CREATE-WHEELS.sh` |

Do not describe a partial matrix as a complete macOS release. The
`ALLOW_DIRTY=1` override is for local validation, not production artifacts.

## 6. Output layout

For package version `<version>`, the helper writes:

```text
wheelhouse/macos/<version>/
├── wheels/
│   └── bamboo_ta-<version>-cp3xx-cp3xx-macosx_<target>_<arch>.whl
└── package/
    ├── README_cp3xx_macosx_<target>_<arch>.txt
    └── bamboo_ta_<version>_cp3xx_macosx_<target>_<arch>.zip
```

- `wheels/` contains the installable compiled wheels.
- `package/` contains one ZIP deliverable per wheel, together with a generated
  installation README.

Check that every requested Python version and architecture is present:

```bash
find wheelhouse/macos/<version>/wheels -maxdepth 1 -name '*.whl' -print | sort
find wheelhouse/macos/<version>/package -maxdepth 1 -name '*.zip' -print | sort
```

Expected platform suffixes include `arm64` and `x86_64`. Exact minimum macOS
deployment tags are selected by the build toolchain and must not be changed by
renaming the files.

## 7. Verify before distribution

The helper already runs these checks inside each cibuildwheel test environment:

```bash
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-start-here --help
bta-test-indicators relative_strength_index 1d
```

For release sign-off, install every wheel again in a fresh environment using
its matching Python version and architecture, then also run the complete
installed-package test:

```bash
python -m venv /tmp/bta-macos-wheel-test
source /tmp/bta-macos-wheel-test/bin/activate
python -m pip install /absolute/path/to/bamboo_ta-<version>-<tags>.whl
python -c "import bamboo_ta; print(bamboo_ta.__version__)"
bta-start-here --help
bta-test-indicators relative_strength_index 1d
bta-test-all-indicators 1d
deactivate
```

Run the Intel validation under Rosetta on Apple Silicon. Confirm the package
version, Python ABI, platform tag, import, console commands, and indicator
results before distributing the corresponding ZIP.

## 8. Troubleshooting

### `macOS wheels must be built on macOS`

Run the helper on a native Mac. Linux containers cannot produce valid macOS
extension wheels.

### Missing official Python framework installations

Run `./MACOS-INSTALL-BUILD-PREREQUISITES.sh`, install every requested CPython
version manually from python.org, or narrow both `MACOS_PYTHON_VERSIONS` and
`MACOS_BUILD` for a development-only build.

### Rosetta validation fails

Install Rosetta 2, verify `/usr/bin/arch -x86_64 /usr/bin/true`, and rerun. If
only Apple Silicon recipients are in scope, deliberately set
`MACOS_ARCHS=arm64`.

### Repository is not clean

Review `git status --short` and commit the intended release state. Avoid
`ALLOW_DIRTY=1` for distributable wheels.

### Output already exists

Move the existing `wheelhouse/macos/<version>/` directory aside. The helper
will not mix old and new artifacts for the same version.

### Wheel contains no compiled extensions or contains source files

Do not distribute it. Confirm the checkout uses the current `setup.py`, leave
`BAMBOO_TA_BUILD_COMPILED` under the helper's control, and rerun from a clean
release commit.

For cross-platform constraints and possible future CI automation, see
`MULTI_OS_WHEEL_CREATION_INFORMATION.md`.
