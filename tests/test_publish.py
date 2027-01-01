"""Release-manager contracts. Never touch live registries or Git references."""

from __future__ import annotations

import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

import pytest

from tools import publish as p
from tools.publish import send as twine_send


@pytest.fixture
def release(tmp_path, monkeypatch):
    def offline(*args, **kwargs):
        pytest.fail("Unexpected external operation")

    for action in ("git", "gh", "run", "request", "send", "confirm", "read_token", "smoke"):
        monkeypatch.setattr(p, action, offline)
    for action in ("check_github", "check_identity", "install", "check_object"):
        monkeypatch.setattr(p.guard, action, offline)
    monkeypatch.setattr(p, "ROOT", tmp_path)
    r = p.Release("a" * 40, "main", "202701", tmp_path / "work")
    r.folder.mkdir()
    return r


def test_wrapper():
    path = Path(__file__).resolve().parents[1] / "publish.sh"
    help_text = subprocess.check_output([path, "--help"], text=True)
    assert all("--" + flag in help_text for flag in p.ACTIONS)
    assert subprocess.run([path, "--test", "--production"], capture_output=True).returncode == 2
    assert subprocess.run([path, "--prod"], capture_output=True).returncode == 2


def test_menu_exit(monkeypatch, release):
    monkeypatch.setattr(p, "version", lambda: "202701")
    monkeypatch.setattr("builtins.input", lambda _: "0")
    previous = Path.cwd()
    monkeypatch.chdir(previous)
    p.main([])


@pytest.mark.parametrize("action", ["test", "production", "github", "all"])
def test_dev_cannot_publish(release, action):
    dev = p.Release(release.commit, "dev", release.v, release.folder)
    with pytest.raises(p.Blocked, match="Only main"):
        p.dispatch(dev, action)


def test_dirty_and_missing_checks(monkeypatch, release):
    monkeypatch.setattr(p, "git", lambda *_: "modified")
    with pytest.raises(p.Blocked, match="clean"):
        release.clean()
    with pytest.raises(p.Blocked, match="check"):
        release.build()


@pytest.mark.parametrize("suffix", ["candidate", "draft", "UNRELEASED"])
def test_candidate_rejected(suffix, release):
    (p.ROOT / "CHANGELOG.md").write_text(f"## [202701] - January ({suffix})\n\nChanges\n")
    with pytest.raises(p.Blocked, match="Finalize"):
        p.notes(release.v)


def test_wrong_github_account(release, monkeypatch):
    monkeypatch.setattr(p.guard, "check_identity", lambda: None)
    monkeypatch.setattr(p.guard, "check_github", lambda: None)
    monkeypatch.setattr(p, "gh", lambda *_: "unexpected 123")
    with pytest.raises(p.Blocked, match="identity"):
        p.github_access()


def test_remote_must_match(release, monkeypatch):
    monkeypatch.setattr(p.Release, "clean", lambda self: None)
    monkeypatch.setattr(p, "github_access", lambda: None)
    monkeypatch.setattr(p, "notes", lambda _: "Notes")
    monkeypatch.setattr(p, "git", lambda cmd, *_: p.guard.URL if cmd == "remote" else "b" * 40)
    with pytest.raises(p.Blocked, match="origin/main"):
        release.authorize()


def test_check_runs_hashes_on_both_sides(release, monkeypatch):
    from contextlib import nullcontext

    monkeypatch.setattr(p.Release, "clean", lambda self: None)

    calls = []
    monkeypatch.setattr(p.metadata, "version", lambda _: release.v)
    monkeypatch.setattr(p.Release, "checkout", lambda self: nullcontext(p.ROOT))
    monkeypatch.setattr(p, "run", lambda *a, **kw: calls.append(a))
    release.check()
    assert len(calls) == 6 and calls[3] == ("./release-check.sh",)
    for before, after in zip(calls[1:3], calls[4:]):
        assert "--write-hashes" in before and "--check-hashes" in after and before[-1] == after[-1]

    def fail(*args, **kw):
        raise p.Blocked("failed checks")

    monkeypatch.setattr(p, "run", fail)
    with pytest.raises(p.Blocked):
        release.check()
    assert not (release.folder / "checked").exists()


def demo_pair(r):
    folder = r.folder / "dist"
    folder.mkdir()
    (r.folder / "checked").write_text(r.commit)
    for name in r.names:
        (folder / name).write_bytes(name.encode())
    pair = dict(
        commit=r.commit,
        version=r.v,
        branch=r.branch,
        sha256={name: p.digest(name.encode()) for name in r.names},
    )
    (folder / "release.json").write_text(json.dumps(pair))
    return pair


@pytest.mark.parametrize("change", ["digest", "extra", "missing", "link", "commit"])
def test_immutable_pair(release, monkeypatch, change):
    monkeypatch.setattr(p.Release, "clean", lambda self: None)
    monkeypatch.setattr(p, "inspect_archive", lambda *_: None)
    pair = demo_pair(release)
    assert release.pair() == pair
    folder = release.folder / "dist"
    wheel = folder / release.names[0]
    if change == "digest":
        wheel.write_bytes(b"changed")
    if change == "extra":
        (folder / "unexpected").touch()
    if change in ("missing", "link"):
        wheel.unlink()
    if change == "link":
        wheel.symlink_to(folder / release.names[1])
    if change == "commit":
        (folder / "release.json").write_text(json.dumps({**pair, "commit": "other"}))
    with pytest.raises(p.Blocked):
        release.pair()


def test_sources_remove_local_owner(release):
    path = p.ROOT / release.names[1]
    with tarfile.open(path, "w:gz") as t:
        info = tarfile.TarInfo("bamboo_ta-202701/PKG-INFO")
        info.uname = info.gname = "local-owner"
        info.uid = info.gid = 100
        info.pax_headers = {"comment": "local metadata"}
        info.size = 4
        t.addfile(info, io.BytesIO(b"data"))
    with pytest.raises(p.Blocked, match="owner"):
        p.inspect_archive(path, release.v)
    p.anonymize(path)
    with tarfile.open(path) as t:
        info = t.next()
        assert info.uid == info.gid == 0 and not info.uname and not info.gname
        assert not info.pax_headers and t.extractfile(info).read() == b"data"


@pytest.mark.parametrize(
    "member",
    [
        "../secret",
        "bamboo_ta/data/results.csv",
        "tests/test.py",
        "bamboo_ta/.env",
        "bamboo_ta-202701.dist-info/WHEEL",
    ],
)
def test_unsafe_wheel_members(release, member):
    path = p.ROOT / release.names[0]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(member, "example" + "@" + "example.org")
    with pytest.raises(p.Blocked, match="Unexpected|sensitive|personal"):
        p.inspect_archive(path, release.v)


def test_collision_and_downgrade(release, monkeypatch):
    monkeypatch.setattr(p, "index", lambda *_: {})
    with pytest.raises(p.Blocked, match="exists"):
        p.available(p.PROD, release.v)
    monkeypatch.setattr(p, "index", lambda *_: None)
    monkeypatch.setattr(
        p, "request", lambda *a, **kw: b'{"info":{"name":"bamboo-ta","version":"202702"}}'
    )
    with pytest.raises(p.Blocked, match="newer"):
        p.available(p.TEST, release.v)


@pytest.mark.parametrize("bad", ["missing", "url", "yanked", "digest", "download", "extra", "ok"])
def test_registry_verification(release, monkeypatch, bad):
    pair = demo_pair(release)
    monkeypatch.setattr(p.Release, "pair", lambda self: pair)
    files = [
        dict(
            filename=n,
            url=f"https://{p.FILES[p.TEST]}/files/{n}",
            digests={"sha256": v},
            yanked=False,
        )
        for n, v in pair["sha256"].items()
    ]
    if bad == "url":
        files[0]["url"] = "https://example.invalid/" + release.names[0]
    if bad == "yanked":
        files[0]["yanked"] = True
    if bad == "digest":
        files[1]["digests"]["sha256"] = "wrong"
    if bad == "extra":
        files.append(files[1])
    monkeypatch.setattr(p, "index", lambda *_: None if bad == "missing" else {"urls": files})
    monkeypatch.setattr(
        p, "request", lambda host, path: b"bad" if bad == "download" else Path(path).name.encode()
    )
    if bad != "ok":
        with pytest.raises(p.Blocked):
            release.verify(p.TEST)
    else:
        calls = []
        monkeypatch.setattr(p, "smoke", lambda path, v: calls.append((path.read_bytes(), v)))
        release.verify(p.TEST)
        assert calls == [(release.names[0].encode(), release.v)]


@pytest.mark.parametrize("stop", ["verification", "account", "confirmation", "ok"])
def test_production_interlocks(release, monkeypatch, stop):
    pair = demo_pair(release)
    monkeypatch.setattr(p.Release, "pair", lambda self: pair)
    monkeypatch.setattr(p.Release, "authorize", lambda self: None)
    monkeypatch.setattr(p, "inspect_archive", lambda *_: None)
    monkeypatch.setattr(p, "available", lambda *_: None)
    monkeypatch.setattr(p, "read_token", lambda host: "hidden")
    log = []

    def verify(self, host):
        assert host == p.TEST
        log.append("test")
        if stop == "verification":
            raise p.Blocked("stop")

    def confirm(text):
        log.append(text)
        if stop == ("confirmation" if text.startswith("PUBLISH") else "account"):
            raise p.Blocked("stop")

    def send(host, folder, names, secret):
        assert host == p.PROD and secret == "hidden"
        assert {n: p.digest((folder / n).read_bytes()) for n in names} == pair["sha256"]
        log.append("upload")

    monkeypatch.setattr(p.Release, "verify", verify)
    monkeypatch.setattr(p, "confirm", confirm)
    monkeypatch.setattr(p, "send", send)
    if stop == "ok":
        release.upload(p.PROD)
        assert log == [
            "test",
            "DutchCryptoDad pypi.org bamboo-ta",
            "PUBLISH pypi.org 202701",
            "upload",
        ]
    else:
        with pytest.raises(p.Blocked):
            release.upload(p.PROD)
        assert "upload" not in log


def test_twine_isolation(monkeypatch, release):
    monkeypatch.setenv("TWINE_REPOSITORY_URL", "https://example.invalid")
    calls = []

    def mock(args, **kw):
        assert "hidden" not in " ".join(args)
        assert kw["env"]["TWINE_PASSWORD"] == "hidden"
        assert "TWINE_REPOSITORY_URL" not in kw["env"]
        assert "--skip-existing" not in args and "--non-interactive" in args
        assert kw["stdout"] == kw["stderr"] == subprocess.DEVNULL
        calls.append(args[args.index("--repository-url") + 1])
        return subprocess.CompletedProcess(args, 1)

    monkeypatch.setattr(subprocess, "run", mock)
    for host in (p.TEST, p.PROD):
        with pytest.raises(p.Blocked, match="incomplete"):
            twine_send(host, p.ROOT, release.names, "hidden")
    assert calls == ["https://test.pypi.org/legacy/", "https://upload.pypi.org/legacy/"]


@pytest.mark.parametrize("conflict", [True, False])
@pytest.mark.parametrize("version", ["202701", "202701.1"])
def test_tag_only_after_both_indices(release, monkeypatch, conflict, version):
    release = p.Release(release.commit, release.branch, version, release.folder)
    log = []
    ref = f"refs/tags/{version}"
    tag_oid = "c" * 40
    remote = {}
    monkeypatch.setattr(p.Release, "authorize", lambda self: log.append("authorized"))
    monkeypatch.setattr(p.Release, "pair", lambda self: {"commit": self.commit})
    monkeypatch.setattr(p.Release, "verify", lambda self, host: log.append(host))
    monkeypatch.setattr(p, "notes", lambda v: "Release notes")
    monkeypatch.setattr(p, "confirm", lambda text: log.append(text))
    monkeypatch.setattr(p.guard, "install", lambda: None)
    monkeypatch.setattr(p.guard, "check_object", lambda *a: None)

    def git(*args):
        if args[0] == "ls-remote":
            return remote.get(ref, "")
        if args[0] == "tag":
            if "--list" in args:
                return version if conflict else ""
            assert args == ("tag", "-a", version, release.commit, "-m", f"Bamboo TA {version}")
            log.append("tag")
            return ""
        if args[0] == "rev-parse":
            if args[1] == ref:
                return tag_oid
            return "other" if conflict else release.commit
        if args[0] == "cat-file":
            return "tag"
        assert args == ("-c", "push.followTags=false", "push", "origin", ref + ":" + ref)
        remote[ref] = tag_oid
        log.append("push")
        return ""

    def gh(*args):
        assert remote == {ref: tag_oid}
        assert args[2] == version
        if args[1] == "create":
            assert "--verify-tag" in args and Path(args[-1]).read_text() == "Release notes"
            log.append("release")
            return "ok"
        return json.dumps(dict(author={"login": p.guard.LOGIN}, tagName=version, isDraft=False))

    monkeypatch.setattr(p, "git", git)
    monkeypatch.setattr(p, "gh", gh)
    if conflict:
        with pytest.raises(p.Blocked, match="annotated"):
            release.github()
        assert not remote
    else:
        release.github()
        assert [x for x in log if x != "authorized"] == [
            p.TEST,
            p.PROD,
            f"RELEASE {version} {release.commit}",
            "tag",
            "push",
            "release",
        ]


def test_confirm_exact_and_interactive(monkeypatch):
    monkeypatch.setattr(p.sys.stdin, "isatty", lambda: False)
    with pytest.raises(p.Blocked):
        p.confirm("PUBLISH")
    monkeypatch.setattr(p.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(p.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _: "y")
    with pytest.raises(p.Blocked):
        p.confirm("PUBLISH")


def test_missing_development_metadata(release, monkeypatch):
    def missing(name):
        raise p.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(p.Release, "clean", lambda self: None)
    monkeypatch.setattr(p.metadata, "version", missing)
    with pytest.raises(p.Blocked, match="pip install"):
        release.check()
