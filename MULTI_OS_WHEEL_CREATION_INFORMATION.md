# Multi-OS Wheel Creation Information (Design Reference)

This is a historical design reference. `RELEASE.md` is the authoritative
runbook. This file is **not** an active automation
workflow. The repository currently contains no checked-in Gitea Actions
workflow and does not claim that macOS or Windows wheels are built in CI.

## Current supported process

Two build modes are maintained by `setup.py`:

- Pure Python: `python -m build --wheel`
- Compiled/Cython: `BAMBOO_TA_BUILD_COMPILED=1 python -m build --wheel --no-isolation`

The current repeatable release path is defined in `RELEASE.md`; the Linux helper
is `MANYLINUX-CREATE-WHEELS.sh`, and the native macOS helper is
`MACOS-CREATE-WHEELS.sh`. Detailed host instructions are in
`MANYLINUX-DISTRIBUTION.md` and `MACOS-DISTRIBUTION.md`.

Host provisioning is explicit rather than hidden inside a build. Use
`LINUX-INSTALL-BUILD-PREREQUISITES.sh` or
`MACOS-INSTALL-BUILD-PREREQUISITES.sh` first. Both support read-only `--check`
and `--dry-run` modes and require confirmation before administrator-level
changes. The macOS helper verifies official installer signatures; the Linux
helper uses the host package manager and does not execute a downloaded shell
script as root.

For every release artifact:

1. Build from a clean checkout and clean output directory.
2. Inspect the filename/platform tag and wheel metadata.
3. Install the wheel in a new virtual environment using the matching Python and
   operating system.
4. Import `bamboo_ta`, print its version, and run a focused indicator smoke test.
5. Publish only the repaired manylinux artifact, never the raw Linux wheel.

## Why multi-OS compiled wheels need native runners

Compiled wheels are platform-specific:

- Linux manylinux wheels require a compatible manylinux toolchain.
- macOS Intel and Apple Silicon wheels require the appropriate Apple SDK and
  architecture runner.
- Windows wheels require a Windows build environment.

A Linux machine cannot produce production macOS or Windows extension wheels by
simply changing the filename. Pure-Python wheels avoid native compilation but
ship the Python sources and therefore have a different distribution/IP profile.

`MACOS-CREATE-WHEELS.sh` uses cibuildwheel on a native Mac. Local cibuildwheel
releases require the requested official universal2 CPython framework installers
from python.org; the script checks them before building. On Apple Silicon it
builds separate `arm64` and `x86_64` wheels by default and uses Rosetta 2 to
validate the Intel artifacts. An Intel host builds `x86_64` only, so use an
Apple Silicon release host for the complete Mac matrix. Each CPython ABI still
requires its own wheel; building both architectures does not make one `cp310`
wheel installable on CPython 3.11.

## Automation status

The former root-level `wheels.yml` was removed because neither Gitea nor GitHub
consumes workflow files from the repository root. Keeping it there falsely
suggested that cross-platform wheel builds were active.

Do not restore a root workflow file. The maintained repository-wide safety gate
is `./release-check.sh`, while compiled wheels remain deliberate manual builds
on the native Linux and macOS hosts documented above. This avoids maintaining
always-on CI runner infrastructure for a private single-maintainer library.

If cross-platform automation is reconsidered later, treat it as a separate
infrastructure project. It must provide real native hosts, install and
smoke-test every artifact, isolate publishing credentials, and demonstrate that
its ongoing maintenance cost is justified. No current release depends on such
automation.

## Candidate future matrix

Subject to runner availability and the package's declared support policy, an
eventual compiled-wheel matrix may include:

- CPython 3.10 through the currently supported maximum version.
- Linux x86_64 manylinux.
- macOS x86_64 and arm64.
- Windows x86_64.

Each job should use the same compiled build contract:

```bash
python -m pip install --upgrade pip setuptools wheel build Cython
BAMBOO_TA_BUILD_COMPILED=1 python -m build --wheel --no-isolation
```

Runtime dependencies such as NumPy, pandas, and SciPy are resolved when the
finished wheel is installed. They are not Cython build prerequisites for this
project and should not be installed into the manylinux build environment.

The workflow must retain artifacts with unambiguous OS, architecture, and Python
names. It must also fail if a wheel cannot be installed or if its advertised
console commands cannot start successfully.

## Release safety

- Never publish duplicate wheel files for the same version from uncoordinated
  manual and automated pipelines.
- Keep package-index credentials out of source and use a scoped secret or
  trusted publishing mechanism.
- Tag only a verified commit and keep version/tag discipline explicit.
- Cython raises the effort needed to inspect source but is not a complete IP or
  licensing control.
