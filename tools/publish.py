"""Interactive release manager. Only explicit upload and GitHub actions can publish."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from email.parser import BytesParser
import getpass
import gzip
import hashlib
import http.client
from importlib import metadata
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import urlsplit
import warnings
import zipfile

if __package__:
    from . import check_push as guard
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check_push as guard

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
REPO = "DutchCryptoDad/bamboo-ta"
TEST = "test.pypi.org"
PROD = "pypi.org"
UPLOAD = {TEST: "https://test.pypi.org/legacy/", PROD: "https://upload.pypi.org/legacy/"}
FILES = {TEST: "test-files.pythonhosted.org", PROD: "files.pythonhosted.org"}
require = guard.require
Blocked = guard.Blocked


def git(*args):
    return guard.git(*args).decode().strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(*args, cwd=ROOT, env=None):
    subprocess.run(args, cwd=cwd, env=env, check=True)


def confirm(phrase):
    require(sys.stdin.isatty() and sys.stdout.isatty(), "An interactive terminal is required.")
    require(input(f"Type {phrase} to continue > ") == phrase, "Cancelled.")


def version():
    value = (ROOT / "bamboo_ta/__version__.py").read_text()
    match = re.search(
        r"""^__version__\s*=\s*['"]([0-9]{4}(?:0[1-9]|1[0-2])(?:\.[1-9][0-9]*)?)['"]\s*$""",
        value,
        re.M,
    )
    require(match, "Expected YYYYMM or YYYYMM.revision.")
    return match[1]


def notes(v):
    text = (ROOT / "CHANGELOG.md").read_text()
    sections = re.findall(
        rf"^## \[{re.escape(v)}\] - ([^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S
    )
    require(len(sections) == 1, "Missing or ambiguous changelog section.")
    date, body = sections[0]
    require(
        body.strip() and not re.search("candidate|unreleased|draft", date, re.I),
        "Finalize the release date and changelog before publishing.",
    )
    guard.scan(body.encode(), guard.local_names())
    return body.strip()


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True, stderr=subprocess.PIPE).strip()


def github_access():
    guard.check_identity()
    guard.check_github()
    require(
        gh("api", "--hostname", "github.com", "user", "--jq", '.login + " " + (.id | tostring)')
        == f"{guard.LOGIN} {guard.ACCOUNT}",
        "Unexpected GitHub CLI identity.",
    )
    data = json.loads(gh("api", "--hostname", "github.com", f"repos/{REPO}"))
    require(
        data["full_name"] == REPO and data["permissions"]["push"] is True,
        "GitHub repository or write access mismatch.",
    )


@dataclass(frozen=True)
class Release:
    commit: str
    branch: str
    v: str
    folder: Path

    @classmethod
    def current(cls):
        head = git("rev-parse", "HEAD")
        branch = git("branch", "--show-current")
        require(branch in ("main", "dev"), "Use main or dev.")
        root = Path(git("rev-parse", "--absolute-git-dir")) / "bamboo-releases"
        folder = root / branch / head
        require(folder.resolve() == folder, "Unexpected release directory link.")
        return cls(head, branch, version(), folder)

    @property
    def names(self):
        return (f"bamboo_ta-{self.v}-py3-none-any.whl", f"bamboo_ta-{self.v}.tar.gz")

    def clean(self):
        require(
            not git("status", "--porcelain", "--untracked-files=all") and self == Release.current(),
            "Require a clean checkout at the selected branch, version and commit.",
        )

    def authorize(self):
        require(self.branch == "main", "Only main can publish.")
        self.clean()
        notes(self.v)
        github_access()
        require(git("remote", "get-url", "--all", "origin") == guard.URL, "Unexpected fetch URL.")
        require(
            git("ls-remote", "--exit-code", "origin", "refs/heads/main").split()[0] == self.commit,
            "The release commit must equal origin/main.",
        )
        guard.check_object(self.commit, "commit", guard.local_names())
        guard.scan(guard.git("cat-file", "commit", self.commit), guard.local_names())

    @contextmanager
    def checkout(self):
        # Exclude ignored files, stale build trees, credentials and local data.
        self.clean()
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp).resolve() / "source"
            src.mkdir()
            git("checkout-index", "--all", f"--prefix={src}/")
            self.clean()
            require(not any(p.is_symlink() for p in src.rglob("*")), "Symlink in release source.")
            yield src
            self.clean()

    def check(self):
        self.clean()
        receipt = self.folder / "checked"
        receipt.unlink(missing_ok=True)
        # The benchmark reads installed distribution metadata, even in a source checkout.
        try:
            installed = metadata.version("bamboo-ta")
        except metadata.PackageNotFoundError:
            installed = None
        require(
            installed == self.v,
            "Install this version first with python -m pip install -e '.[dev]'.",
        )
        with self.checkout() as src:
            run("git", "init", "-q", cwd=src)

            def hashes(flag):
                for tool, options in (
                    ("indicator_baselines", ["compare"]),
                    ("research_baselines", []),
                ):
                    run(PYTHON, f"tools/{tool}.py", *options, flag, src.parent / tool, cwd=src)

            hashes("--write-hashes")
            run("./release-check.sh", cwd=src, env=dict(os.environ, BAMBOO_TA_PYTHON=PYTHON))
            hashes("--check-hashes")
        receipt.write_text(self.commit)
        print("Release gate and exact calculation hashes passed.")

    def build(self):
        receipt = self.folder / "checked"
        require(receipt.is_file() and receipt.read_text() == self.commit, "Run --check first.")
        require(
            not (self.folder / "dist").exists(),
            "Release pair already exists. Reuse it or review and move it aside.",
        )
        with self.checkout() as src, tempfile.TemporaryDirectory(dir=self.folder) as tmp:
            out = Path(tmp).resolve()
            run(PYTHON, "-m", "build", "--outdir", out, cwd=src)
            anonymize(out / self.names[1])
            pair = self.inspect(out)
            run(PYTHON, "-m", "twine", "check", "--strict", *(out / n for n in self.names), cwd=src)
            smoke(out / self.names[0], self.v)
            self.clean()
            self.inspect(out, pair)
            (out / "release.json").write_text(json.dumps(pair, indent=2))
            out.rename(self.folder / "dist")
        print("Checked release files:", self.folder / "dist")

    def inspect(self, folder, expected=None):
        require(
            folder.is_dir() and folder.resolve() == folder, "Missing or linked build directory."
        )
        allowed = set(self.names)
        if expected is not None and (folder / "release.json").exists():
            allowed.add("release.json")
        require(
            {p.name for p in folder.iterdir()} == allowed, "Unexpected or missing release files."
        )
        hashes = {}
        for name in self.names:
            path = folder / name
            require(path.is_file() and not path.is_symlink(), "Missing or linked archive.")
            hashes[name] = digest(path.read_bytes())
        pair = dict(commit=self.commit, version=self.v, branch=self.branch, sha256=hashes)
        require(expected is None or pair == expected, "Release identity or SHA-256 changed.")
        for name in self.names:
            inspect_archive(folder / name, self.v)
        return pair

    def pair(self):
        self.clean()
        folder = self.folder / "dist"
        record = folder / "release.json"
        require(
            record.is_file() and record.resolve() == record, "No release manifest. Run --build."
        )
        require((self.folder / "checked").read_text() == self.commit, "Missing release checks.")
        return self.inspect(folder, json.loads(record.read_text()))

    def verify(self, host):
        pair = self.pair()
        info = index(host, self.v)
        require(info is not None, "Release not indexed yet. Retry verification later.")
        published = info["urls"]
        require(
            len(published) == 2 and {f["filename"] for f in published} == set(self.names),
            "Registry file set differs from the release.",
        )
        with tempfile.TemporaryDirectory() as tmp:
            for f in published:
                name = f["filename"]
                expected = pair["sha256"][name]
                require(
                    not f["yanked"] and f["digests"]["sha256"] == expected,
                    "Yanked file or remote digest mismatch.",
                )
                url = urlsplit(f["url"])
                require(
                    url.scheme == "https"
                    and url.netloc == FILES[host]
                    and url.path.endswith("/" + name),
                    "Unexpected registry download URL.",
                )
                data = request(url.netloc, url.path)
                require(
                    data and digest(data) == expected, "Downloaded archive differs from the build."
                )
                (Path(tmp).resolve() / name).write_bytes(data)
            smoke(Path(tmp).resolve() / self.names[0], self.v)
        print("Verified both files and installed wheel on", host)

    def upload(self, host):
        self.authorize()
        pair = self.pair()
        if host == PROD:
            self.verify(TEST)
        available(host, self.v)
        print(f"Review {host} account DutchCryptoDad, 2FA and bamboo-ta upload rights.")
        print(f"https://{host}/manage/project/bamboo-ta/collaboration/")
        print(json.dumps(pair, indent=2))
        confirm(f"DutchCryptoDad {host} bamboo-ta")
        token = read_token(host)
        confirm(f"PUBLISH {host} {self.v}")
        # Recheck after all prompts. Upload private copies of only the inspected bytes.
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            for name in self.names:
                shutil.copyfile(self.folder / "dist" / name, folder / name)
            self.authorize()
            available(host, self.v)
            require(self.pair() == pair, "Release pair changed during approval.")
            self.inspect(folder, pair)
            send(host, folder, self.names, token)
        print("Upload returned successfully. Verify both registry files before proceeding.")

    def github(self):
        self.authorize()
        pair = self.pair()
        self.verify(TEST)
        self.verify(PROD)
        tag = "v" + self.v
        ref = "refs/tags/" + tag
        repo = "github.com/" + REPO
        title = "Bamboo TA " + self.v
        body = notes(self.v)
        print(body)
        confirm(f"RELEASE {tag} {self.commit}")
        self.authorize()
        require(self.pair() == pair, "Release pair changed before tagging.")
        guard.install()
        tags = git("tag", "--list", tag)
        remote = git("ls-remote", "origin", ref)
        if not tags:
            require(not remote, "Remote tag already exists. Review it before continuing.")
            git("tag", "-a", tag, self.commit, "-m", title)
        oid = git("rev-parse", ref)
        require(
            git("cat-file", "-t", oid) == "tag" and git("rev-parse", ref + "^{}") == self.commit,
            "Tag must be annotated and point to this release.",
        )
        guard.check_object(oid, "tag", guard.local_names())
        if not remote:
            self.authorize()
            git("-c", "push.followTags=false", "push", "origin", ref + ":" + ref)
        require(
            git("ls-remote", "--exit-code", "origin", ref).split()[0] == oid,
            "Remote tag differs from the reviewed tag.",
        )
        self.authorize()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "notes.md"
            path.write_text(body)
            print(
                gh(
                    "release",
                    "create",
                    tag,
                    "--repo",
                    repo,
                    "--verify-tag",
                    "--title",
                    title,
                    "--notes-file",
                    str(path),
                )
            )
        result = json.loads(
            gh("release", "view", tag, "--repo", repo, "--json", "author,tagName,isDraft")
        )
        require(
            result["author"]["login"] == guard.LOGIN
            and result["tagName"] == tag
            and not result["isDraft"],
            "Review GitHub release attribution.",
        )


def anonymize(path):
    """Replace local tar ownership and gzip headers before sealing the build."""
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        result = Path(tmp).resolve() / "source"
        with (
            tarfile.open(path, "r:gz") as source,
            result.open("wb") as file,
            gzip.GzipFile(filename="", fileobj=file, mode="wb", mtime=0) as stream,
            tarfile.open(fileobj=stream, mode="w") as clean,
        ):
            for member in source:
                require(member.isfile() or member.isdir(), "Refusing source archive links.")
                member.uid = member.gid = 0
                member.uname = member.gname = ""
                member.pax_headers = {}
                member.mtime = int(member.mtime)
                clean.addfile(member, source.extractfile(member) if member.isfile() else None)
        result.replace(path)


def inspect_archive(path, v):
    """Check member paths and contents without extracting either archive."""
    wheel = path.suffix == ".whl"
    prefix = f"bamboo_ta-{v}"
    metadata = f"{prefix}.dist-info/METADATA" if wheel else "PKG-INFO"
    if wheel:
        extra = {
            f"{prefix}.dist-info/{f}"
            for f in ("METADATA", "WHEEL", "RECORD", "entry_points.txt", "top_level.txt")
        }
        extra.add("bamboo_ta/CHANGELOG.md")
    else:
        extra = set(
            "README.md RELEASE.md CHANGELOG.md MANIFEST.in PKG-INFO requirements-runtime.txt requirements.txt setup.py setup.cfg pyproject.toml tools/generate_type_stubs.py".split()
        )
        extra.update(
            "bamboo_ta.egg-info/" + n
            for n in (
                "PKG-INFO",
                "SOURCES.txt",
                "dependency_links.txt",
                "entry_points.txt",
                "not-zip-safe",
                "requires.txt",
                "top_level.txt",
            )
        )
    seen = set()
    names = guard.local_names()

    def member(name, data):
        require(
            name not in seen and not guard.LOCAL.search(name.encode()),
            "Duplicate or sensitive file.",
        )
        seen.add(name)
        guard.scan(name.encode(), names)
        image = name == "bamboo_ta/images/bamboo.png"
        if name not in extra:
            require(
                image
                or name
                in {
                    "bamboo_ta/py.typed",
                    "bamboo_ta/data/BTC_USDT-1d.json",
                    "bamboo_ta/data/DOWNLOAD-FT-DATA.md",
                }
                or re.fullmatch(r"bamboo_ta/(?:\w+/)*\w+\.pyi?", name),
                "Unexpected package file.",
            )
        source = ROOT / ("CHANGELOG.md" if name == "bamboo_ta/CHANGELOG.md" else name)
        if (
            name not in extra
            or name == "bamboo_ta/CHANGELOG.md"
            or name
            in {
                "README.md",
                "RELEASE.md",
                "CHANGELOG.md",
                "setup.py",
                "MANIFEST.in",
                "pyproject.toml",
                "requirements.txt",
                "requirements-runtime.txt",
                "tools/generate_type_stubs.py",
            }
        ):
            require(
                source.is_file() and source.resolve() == source and source.read_bytes() == data,
                "Archive file differs from source.",
            )
        if image:
            # Only the reviewed logo, with no EXIF, comments or ancillary chunks.
            require(data.startswith(b"\x89PNG\r\n\x1a\n"), "Invalid logo.")
            i = 8
            while i < len(data):
                require(
                    data[i + 4 : i + 8] in (b"IHDR", b"IDAT", b"IEND"), "Unexpected image metadata."
                )
                i += int.from_bytes(data[i : i + 4], "big") + 12
            require(i == len(data), "Invalid PNG size.")
            return
        require(b"\x00" not in data, "Unexpected binary content.")
        guard.scan(data, names)
        if name == metadata:
            msg = BytesParser().parsebytes(data)
            require(
                msg["Name"] == "bamboo-ta"
                and msg["Version"] == v
                and msg["Author"] == "DutchCryptoDad (DCD)"
                and not msg["Author-email"],
                "Unexpected distribution metadata.",
            )

    if wheel:
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                require(
                    stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG),
                    "Non-file wheel entry.",
                )
                member(info.filename, z.read(info))
    else:
        with tarfile.open(path, "r:gz") as t:
            for m in t:
                require(
                    m.name.split("/")[0] == prefix
                    and ".." not in m.name.split("/")
                    and not m.uname
                    and not m.gname
                    and m.uid == m.gid == 0
                    and set(m.pax_headers) <= {"path"},
                    "Unexpected source path or owner.",
                )
                if m.isdir():
                    continue
                require(m.isfile(), "Non-file source entry.")
                member(m.name[len(prefix) + 1 :], t.extractfile(m).read())
    require(
        {
            metadata,
            "bamboo_ta/__init__.py",
            "bamboo_ta/__version__.py",
            "bamboo_ta/py.typed",
            "bamboo_ta/browser/cli.py",
        }
        <= seen,
        "Incomplete release archive.",
    )


def request(host, path, *, allow_missing=False):
    # No redirect following, alternate index or registry credentials on reads.
    conn = http.client.HTTPSConnection(host, timeout=45)
    try:
        conn.request("GET", path, headers={"User-Agent": "Bamboo-TA-release-manager"})
        response = conn.getresponse()
        if response.status == 404 and allow_missing:
            return None
        require(response.status == 200, "Registry request failed. Check connectivity and indexing.")
        return response.read()
    finally:
        conn.close()


def index(host, v):
    data = request(host, f"/pypi/bamboo-ta/{v}/json", allow_missing=True)
    if data is None:
        return None
    result = json.loads(data)
    require(
        result["info"]["name"] == "bamboo-ta" and result["info"]["version"] == v,
        "Unexpected registry response.",
    )
    return result


def available(host, v):
    from packaging.version import Version

    require(index(host, v) is None, "Version exists. Use verification instead of re-uploading.")
    data = request(host, "/pypi/bamboo-ta/json", allow_missing=host == TEST)
    if data is not None:
        info = json.loads(data)["info"]
        require(
            info["name"] == "bamboo-ta" and Version(info["version"]) < Version(v),
            "Choose a version newer than the current release.",
        )


def read_token(host):
    # Never accept command-line secrets or fall back to echoed input.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        token = getpass.getpass(f"Paste the {host} project token (hidden) > ")
    require(re.fullmatch(r"pypi-[A-Za-z0-9_-]+={0,2}", token), "Expected a PyPI API token.")
    return token


def send(host, folder, names, token):
    # Avoid ambient Twine options, .pypirc overrides, token logging and retries.
    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "SYSTEMROOT") if k in os.environ}
    env.update(TWINE_PASSWORD=token, TWINE_USERNAME="__token__")
    with tempfile.TemporaryDirectory() as tmp:
        config = Path(tmp).resolve() / "empty.ini"
        config.touch(mode=0o600)
        result = subprocess.run(
            [
                PYTHON,
                "-I",
                "-m",
                "twine",
                "upload",
                "--non-interactive",
                "--config-file",
                str(config),
                "--repository-url",
                UPLOAD[host],
                *(str(folder / name) for name in names),
            ],
            cwd=tmp,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    require(
        result.returncode == 0, "Upload failed or incomplete. Inspect the registry before retrying."
    )


def smoke(wheel, v):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        run(PYTHON, "-m", "venv", root / "venv", cwd=root)
        bin_dir = root / "venv/bin"
        py = bin_dir / "python"
        env = dict(os.environ, BAMBOO_TA_HOME=str(root / "browser"), PIP_CONFIG_FILE=os.devnull)
        env.pop("PYTHONPATH", None)

        def execute(*args):
            run(*args, env=env, cwd=root)

        execute(
            py,
            "-m",
            "pip",
            "--isolated",
            "install",
            "--no-cache-dir",
            "--index-url",
            "https://pypi.org/simple/",
            wheel,
        )
        execute(py, "-m", "pip", "check")
        execute(
            py,
            "-I",
            "-c",
            "import bamboo_ta,sys; sys.exit(bamboo_ta.__version__ != sys.argv[1])",
            v,
        )
        execute(bin_dir / "bta-start-here", "--version")
        execute(bin_dir / "start-here", "--check", "rsi")
        execute(bin_dir / "bta-test-indicators", "relative_strength_index", "1d")
        execute(bin_dir / "bta-test-all-indicators", "1d")


ACTIONS = {
    "check": "Run release checks and exact hashes",
    "build": "Build and test the wheel and source archive",
    "test": "Upload to TestPyPI",
    "verify-test": "Verify TestPyPI files and installation",
    "production": "Upload to PyPI after rechecking TestPyPI",
    "verify-production": "Verify PyPI files and installation",
    "github": "Create annotated tag and GitHub release",
    "all": "Run the complete workflow with confirmations",
}


def dispatch(release, action):
    if action == "all":
        release.authorize()
        available(TEST, release.v)
        available(PROD, release.v)
        release.check()
        release.build()
        release.upload(TEST)
        release.upload(PROD)  # Includes fresh TestPyPI verification.
        release.github()  # Includes fresh verification of both registries.
    elif action == "check":
        release.check()
    elif action == "build":
        release.build()
    elif action in ("test", "production"):
        release.upload(TEST if action == "test" else PROD)
    elif action in ("verify-test", "verify-production"):
        release.verify(TEST if action == "verify-test" else PROD)
    elif action == "github":
        release.github()
    else:
        raise Blocked("Unknown release action.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="./publish.sh", description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    for name, label in ACTIONS.items():
        group.add_argument("--" + name, action="store_const", dest="action", const=name, help=label)
    action = parser.parse_args(argv).action
    os.chdir(ROOT)
    if not action:
        print(f"Bamboo TA {version()} — Release Manager")
        choices = {str(i): k for i, k in enumerate(ACTIONS, 1)}
        for i, k in choices.items():
            print(f"{i}. {ACTIONS[k]}")
        choice = input("0. Exit\n> ").strip()
        if choice == "0":
            return
        require(choice in choices, "Unknown choice.")
        action = choices[choice]
    release = Release.current()
    print(f"{release.branch} {release.commit} · {release.v} · {action}", flush=True)
    release.clean()
    release.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    # macOS and Linux release hosts. Lock the whole command, including prompts.
    import fcntl

    with (release.folder / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        dispatch(release, action)


if __name__ == "__main__":
    try:
        main()
    except Blocked as error:
        sys.exit(f"Release stopped: {error}")
    except (Exception, KeyboardInterrupt) as error:
        sys.exit(f"Release stopped ({type(error).__name__}). Review the last step before retrying.")
