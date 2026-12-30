"""Preview or verify a selective release from dev. Never update a branch or real index."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASELINES = "tests/baselines/indicator_baseline_manifest.json"
DEV_URL = "https://github.com/DutchCryptoDad/bamboo-ta/blob/dev/"


def git(*args, cwd=ROOT, env=None, data=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, input=data, stdout=subprocess.PIPE, check=True
    ).stdout


def selection(root, previous):
    keep, remove = set(), set()
    for source in (root / "ci/main-files.txt", root / BASELINES):
        if source.resolve() != source:
            raise ValueError(f"Policy symlink: {source}")
    for line in (root / "ci/main-files.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        name = line.removeprefix("-")
        parts = name.split("/")
        if (
            not re.fullmatch(r"[\w./-]+", name)
            or set(parts) & {"", ".", "..", ".git", "local"}
            or name in keep | remove
        ):
            raise ValueError(f"Invalid or duplicate release path: {line}")
        if line.startswith("-"):
            remove.add(name)
        elif parts[0] == "projects" or name.startswith("tools/local_pine/"):
            raise ValueError(f"Development file: {line}")
        else:
            keep.add(name)
    for spec in json.loads((root / BASELINES).read_text())["indicators"].values():
        module = spec["module"]
        if not re.fullmatch(r"bamboo_ta\.[a-z_][a-z_0-9]*\.[a-z_][a-z_0-9]*", module):
            raise ValueError(f"Invalid indicator module: {module}")
        keep.update(module.replace(".", "/") + ext for ext in (".py", ".pyi"))
    unknown = (keep & remove) | (previous - keep - remove)
    if unknown:
        raise ValueError(f"Review conflicting or unclassified main files: {sorted(unknown)}")
    return keep


def project(root, dest, files):
    for name in sorted(files):
        path = root / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Missing file or symlink: {name}")
        content = path.read_bytes()
        if path.suffix == ".md":
            # Keep old project references usable without shipping the projects.
            content = re.sub(
                rb"\((?:\.\./|\./)*projects/", b"(" + DEV_URL.encode() + b"projects/", content
            )
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        target.chmod(0o755 if path.stat().st_mode & 0o100 else 0o644)


def preview(root, dest, temp, base):
    """Build and replay the binary patch in a disposable Git index and object store."""

    def local(*args):
        return git(*args, cwd=root).decode().strip()

    previous = set(local("ls-tree", "-r", "--name-only", base).splitlines())
    files = selection(root, previous)
    tracked = set(local("ls-files", "--", "bamboo_ta").splitlines())
    if tracked - files:
        raise ValueError(f"Unclassified package paths: {sorted(tracked - files)}")
    project(root, dest, files)
    objects = temp / "objects"
    objects.mkdir()
    env = dict(
        os.environ,
        GIT_DIR=local("rev-parse", "--absolute-git-dir"),
        GIT_WORK_TREE=str(dest),
        GIT_INDEX_FILE=str(temp / "index"),
        GIT_OBJECT_DIRECTORY=str(objects),
        GIT_ALTERNATE_OBJECT_DIRECTORIES=local(
            "rev-parse", "--path-format=absolute", "--git-path", "objects"
        ),
    )

    def isolated(*args, data=None):
        return git(
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.filemode=true",
            *args,
            cwd=dest,
            env=env,
            data=data,
        )

    isolated("read-tree", "--empty")
    isolated("add", "--force", "--all", "--", ".")
    tree = isolated("write-tree")
    diff = ("diff", "--cached", "--no-renames", "--no-ext-diff", "--no-textconv")
    print(isolated(*diff, "--name-status", base).decode(), end="")
    isolated(*diff, "--check", base)
    patch = isolated(*diff, "--binary", "--full-index", base)
    isolated("read-tree", base)
    if patch:
        isolated("apply", "--cached", "--whitespace=error", "-", data=patch)
    if isolated("write-tree") != tree:
        raise ValueError("Patch replay changed the selected tree")
    print(f"Selected {len(files)} files. Candidate tree {tree.decode().strip()}", flush=True)
    return patch


def check(dest, temp):
    env = dict(os.environ, PYTHONPATH="", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")

    def run(cwd, *args):
        print(cwd.name, *args, flush=True)
        cache = temp / ("dev-cache" if cwd == ROOT else "candidate-cache")
        run_env = dict(
            env,
            HYPOTHESIS_STORAGE_DIRECTORY=str(cache / "hypothesis"),
            MYPY_CACHE_DIR=str(cache / "mypy"),
        )
        subprocess.run([sys.executable, *args], cwd=cwd, env=run_env, check=True)
        if "-m" in args and "pytest" in args:
            print(f"Tests passed for {cwd.name}", flush=True)

    hashes = str(temp / "dev.json")
    for cwd, flag in [(ROOT, "--write-hashes"), (dest, "--check-hashes")]:
        run(
            cwd,
            "-c",
            "import bamboo_ta, pathlib; assert pathlib.Path(bamboo_ta.__file__).resolve().parent == pathlib.Path.cwd()/'bamboo_ta'",
        )
        run(cwd, "tools/indicator_baselines.py", "compare", flag, hashes)
        run(cwd, "tools/research_baselines.py", flag, temp / "research.json")
    with ThreadPoolExecutor(max_workers=2) as pool:
        suites = [
            pool.submit(run, path, "-m", "pytest", "-q", "-p", "no:cacheprovider")
            for path in (ROOT, dest)
        ]
        for suite in suites:
            suite.result()
    run(dest, "tools/research_guide.py", "--check")
    run(dest, "tools/generate_type_stubs.py", "--check")
    run(dest, "tools/validate_indicator_docstrings.py")
    run(dest, "tools/validate_indicator_examples.py")
    run(dest, "tools/test_all_indicators.py", "1d")
    run(dest, "tools/validation_pilot.py", "--output", str(temp / "pilot"))
    dist = temp / "dist"
    run(dest, "-m", "build", "--no-isolation", "--outdir", str(dist))
    (wheel,) = dist.glob("*.whl")
    (source,) = dist.glob("*.tar.gz")
    approved = selection(ROOT, set())
    with zipfile.ZipFile(wheel) as whl, tarfile.open(source) as sdist:
        for name in whl.namelist():
            if name.split("/")[0].endswith(".dist-info") or name == "bamboo_ta/CHANGELOG.md":
                continue
            if name not in approved or not name.startswith("bamboo_ta/"):
                raise ValueError(f"Unexpected wheel member: {name}")
        for item in sdist:
            if item.isdir():
                continue
            name = item.name.partition("/")[2]
            if name.startswith("bamboo_ta.egg-info/") or name in {"setup.cfg", "PKG-INFO"}:
                continue
            if (
                not item.isfile()
                or name not in approved
                or name.startswith("tests/")
                or (name.startswith("tools/") and name != "tools/generate_type_stubs.py")
            ):
                raise ValueError(f"Unexpected source archive member: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Run both suites and build the candidate"
    )
    parser.add_argument(
        "--patch", type=Path, help="Verify and write a new patch outside the checkout"
    )
    parser.add_argument("--base", help="Required full reviewed main SHA for --patch")
    parser.add_argument("--source", help="Required full reviewed dev SHA for --patch")
    args = parser.parse_args()
    base = git("rev-parse", "refs/heads/main").decode().strip()
    source = git("rev-parse", "refs/heads/dev").decode().strip()

    def guard():
        if git("branch", "--show-current").strip() != b"dev":
            raise ValueError("Run from dev")
        if args.patch:
            if (args.base, args.source) != (base, source) or git(
                "status", "--porcelain", "--untracked-files=all"
            ):
                raise ValueError("Patch requires a clean checkout and reviewed --base and --source")
            if ROOT in args.patch.resolve().parents or args.patch.exists():
                raise ValueError("Use a new patch file outside the checkout")
            for branch, sha in (("dev", source), ("main", base)):
                if git("rev-parse", f"refs/heads/{branch}").decode().strip() != sha:
                    raise ValueError("Branch moved during verification")
            listed = set(git("ls-tree", "-r", "--name-only", source).decode().splitlines())
            required = selection(ROOT, set()) | {"tools/prepare_main.py", "ci/main-files.txt"}
            if required - listed:
                raise ValueError(f"Untracked release inputs: {sorted(required - listed)}")

    if args.patch and (not args.base or not args.source):
        parser.error("--patch requires --base and --source")
    guard()
    print(f"main {base}\ndev {source} (including working copy for previews)")
    with tempfile.TemporaryDirectory(prefix="bta-release-") as work:
        temp = Path(work).resolve()
        dest = temp / "candidate"
        patch = preview(ROOT, dest, temp, base)
        if args.check or args.patch:
            check(dest, temp)
            print("Candidate checks passed")
        if args.patch:
            guard()
            if not patch:
                raise ValueError("No changes to transfer")
            with args.patch.open("xb") as out:
                out.write(patch)


if __name__ == "__main__":
    main()
