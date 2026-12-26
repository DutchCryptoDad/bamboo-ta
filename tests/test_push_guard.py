"""Offline publication checks. No remote, Git credentials or real identities needed."""

import json
from unittest.mock import Mock

import pytest

from tools import check_push as guard


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "empty"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", guard.LOGIN)
        monkeypatch.setenv(f"GIT_{role}_EMAIL", guard.EMAIL)
    guard.git("init", "-q")
    guard.git("remote", "add", "origin", guard.URL)
    guard.git("commit", "--allow-empty", "-qm", "base")
    return tmp_path


def update(old, new="HEAD"):
    oid = guard.git("rev-parse", new).decode().strip()
    return [f"HEAD {oid} refs/heads/main {old}"]


def test_staged_and_intermediate_commits(repo):
    base = guard.git("rev-parse", "HEAD").decode().strip()
    path = repo / "notes"
    path.write_text("public")
    guard.git("add", "notes")
    guard.main(["--staged"])
    guard.git("commit", "-qm", "safe")
    assert guard.check_updates(update(base), set()) == 1
    path.write_text("private" + "@" + "example.invalid")
    guard.git("add", "notes")
    with pytest.raises(guard.Blocked):
        guard.main(["--staged"])
    guard.git("commit", "-qm", "mistake")
    guard.git("rm", "-q", "notes")
    guard.git("commit", "-qm", "remove")
    with pytest.raises(guard.Blocked):
        guard.check_updates(update(base), set())


def test_wrong_identities_and_destination(repo, monkeypatch):
    base = guard.git("rev-parse", "HEAD").decode().strip()
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Unapproved")
    with pytest.raises(guard.Blocked):
        guard.check_identity()
    guard.git("commit", "--allow-empty", "-qm", "unexpected author")
    with pytest.raises(guard.Blocked):
        guard.check_updates(update(base), set())
    monkeypatch.setenv("GIT_AUTHOR_NAME", guard.LOGIN)
    guard.git("remote", "set-url", "--push", "origin", "https://example.invalid/repo")
    with pytest.raises(guard.Blocked):
        guard.check_identity()


def test_sensitive_data_and_tags(repo):
    import gzip

    for data in (b"pypi-" + b"x" * 40, b"/" + b"Users/example", b"private-name"):
        with pytest.raises(guard.Blocked):
            guard.scan(data, {"private-name"})
    for name, data in [(".DS_Store", b"file"), ("test.gz", gzip.compress(b"token=" + b"'secret123'"))]:
        (repo / name).write_bytes(data)
        guard.git("add", "-f", name)
        with pytest.raises(guard.Blocked):
            guard.main(["--staged"])
        guard.git("rm", "-q", "-f", name)
    guard.git("tag", "-a", "v1", "-m", "ok")
    assert guard.check_updates(update(guard.ZERO, "v1"), set()) == 1
    guard.git("tag", "-a", "v2", "-m", "private-name")
    with pytest.raises(guard.Blocked):
        guard.check_updates(update(guard.ZERO, "v2"), {"private-name"})


def test_authenticated_account_and_network_failure(monkeypatch):
    connection = Mock()
    monkeypatch.setattr(guard.http.client, "HTTPSConnection", lambda *a, **k: connection)
    monkeypatch.setattr(guard, "git", lambda *a, **k: b"password=dummy\n")
    response = connection.getresponse.return_value
    response.status = 200
    response.read.return_value = json.dumps({"login": guard.LOGIN, "id": guard.ACCOUNT}).encode()
    guard.check_github()
    response.read.return_value = b'{"login": "other", "id": 0}'
    with pytest.raises(guard.Blocked):
        guard.check_github()
    response.status = 401
    with pytest.raises(guard.Blocked):
        guard.check_github()
    connection.request.side_effect = TimeoutError
    with pytest.raises(TimeoutError):
        guard.check_github()
