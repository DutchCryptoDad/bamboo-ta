"""Protect the dev-only selective release boundary without modifying Git."""

import json
import sys

import pytest

from tools import prepare_main as release


def policy(root, text):
    (root / "ci").mkdir()
    (root / "ci/main-files.txt").write_text(text)
    manifest = root / release.BASELINES
    manifest.parent.mkdir(parents=True)
    manifest.write_text(
        json.dumps({"indicators": {"alias": {"module": "bamboo_ta.trend.example"}}})
    )


def test_select_only_policy_and_registered_modules(tmp_path):
    policy(tmp_path, "README.md\n-projects/old.md\n")
    files = release.selection(tmp_path, {"README.md", "projects/old.md"})
    assert files == {"README.md", "bamboo_ta/trend/example.py", "bamboo_ta/trend/example.pyi"}
    with pytest.raises(ValueError, match="unclassified"):
        release.selection(tmp_path, {"new-main-only-file"})


@pytest.mark.parametrize(
    "line",
    [
        "../private",
        "/tmp/file",
        "projects/a.py",
        "x/local/result",
        "tools/local_pine/archive.py",
        ".git/config",
        "x\n-x",
        "x\nx",
    ],
)
def test_reject_unsafe_policy(tmp_path, line):
    policy(tmp_path, line)
    with pytest.raises(ValueError):
        release.selection(tmp_path, set())


def test_project_is_binary_safe_and_rewrites_project_links_only(tmp_path):
    root = tmp_path.resolve()
    target = root / "out"
    (root / "README.md").write_text("[a](../projects/a.md#test) [b](guide.md)")
    (root / "data").write_bytes(b"\x00\xff")
    (root / "report.csv").write_text("local")
    release.project(root, target, {"README.md", "data"})
    assert (
        target / "README.md"
    ).read_text() == f"[a]({release.DEV_URL}projects/a.md#test) [b](guide.md)"
    assert (target / "data").read_bytes() == b"\x00\xff"
    assert not (target / "report.csv").exists()
    (root / "link").symlink_to(root / "data")
    for path in ("missing", "link"):
        with pytest.raises(ValueError):
            release.project(root, target, {path})


def test_release_set_keeps_permanent_contracts():
    paths = release.selection(release.ROOT, set())
    assert {
        release.BASELINES,
        "tests/baselines/indicator_baselines.json.gz",
        "tests/test_expansion_003.py",
        "release-check.sh",
    } <= paths
    assert all((release.ROOT / name).is_file() for name in paths)
    assert not any(name.startswith(("projects/", "tools/local_pine/")) for name in paths)
    assert "tools/prepare_main.py" not in paths


@pytest.mark.parametrize(
    "branch,dirty,source",
    [("main", False, "devsha"), ("dev", True, "devsha"), ("dev", False, "stale")],
)
def test_export_requires_reviewed_clean_dev(monkeypatch, tmp_path, branch, dirty, source):
    def fake_git(command, *args):
        if command == "rev-parse":
            return b"devsha" if args[0].endswith("dev") else b"mainsha"
        if command == "branch":
            return branch.encode()
        assert command == "status"
        return b"M file" if dirty else b""

    patch = tmp_path / "main.patch"
    monkeypatch.setattr(release, "git", fake_git)
    monkeypatch.setattr(
        sys,
        "argv",
        ["prepare_main", "--patch", str(patch), "--base", "mainsha", "--source", source],
    )
    with pytest.raises(ValueError):
        release.main()
    assert not patch.exists()
