#!/usr/bin/env python3
"""Bamboo TA pre-push check. Uses only Python's standard library and Git."""

import getpass
import gzip
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys

LOGIN = "DutchCryptoDad"
ACCOUNT = 91734122
EMAIL = f"{ACCOUNT}+{LOGIN}@users.noreply.github.com"
IDENTITY = f"{LOGIN} <{EMAIL}>"
URL = f"https://github.com/{LOGIN}/bamboo-ta.git"


class Blocked(Exception):
    """Report a reason without printing credentials, private paths or file contents."""


def git(*args, data=b""):
    return subprocess.run(
        ["git", *args],
        input=data,
        capture_output=True,
        check=True,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1"},
    ).stdout


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


def check_identity():
    require(
        git("remote", "get-url", "--push", "--all", "origin").decode().splitlines() == [URL],
        "Unexpected origin push URL.",
    )
    for role in ("AUTHOR", "COMMITTER"):
        require(
            git("var", f"GIT_{role}_IDENT").decode().startswith(IDENTITY + " "),
            f"Unexpected Git {role.lower()} identity.",
        )


def check_github():
    # Use the credential selected by Git for this URL, independently of gh or MCP.
    config = git("config", "--name-only", "--list").decode().lower().splitlines()
    require(
        not any(k.startswith("http.") and k.endswith("extraheader") for k in config),
        "HTTP header overrides require review.",
    )
    fields = dict(
        line.split(b"=", 1)
        for line in git("credential", "fill", data=f"url={URL}\n\n".encode()).splitlines()
        if b"=" in line
    )
    connection = http.client.HTTPSConnection("api.github.com", timeout=15)
    try:
        connection.request(
            "GET",
            "/user",
            headers={
                "User-Agent": "bamboo-ta-push-check",
                "Authorization": "Bearer " + fields[b"password"].decode(),
            },
        )
        response = connection.getresponse()
        require(response.status == 200, "GitHub could not verify the push credential.")
        account = json.load(response)
        require(
            account.get("login") == LOGIN and account.get("id") == ACCOUNT,
            "Unexpected GitHub account.",
        )
    finally:
        connection.close()


def local_names():
    # Discover private identifiers locally. Never store them in the repository.
    names = {getpass.getuser(), Path.home().name}
    if os.name == "posix":
        import pwd

        names.add(pwd.getpwuid(os.getuid()).pw_gecos.split(",")[0])
    return {n.casefold() for n in names if len(n) >= 5 and n.casefold() != LOGIN.casefold()}


PRIVATE = re.compile(
    rb"(?i)(?:/(?:Users|home|private/var/folders)/|[a-z]:[\\/]Users[\\/]|"
    rb"[\w.+-]*[\w-]@[\w.-]+\.[a-z]{2,}|github_pat_[a-z0-9_]{20,}|gh[pousr]_[a-z0-9]{20,}|"
    rb"pypi-[a-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    rb"(?:password|api[_-]?key|secret|token)\s*[:=]\s*['\"][^'\"\n]{6,})"
)
LOCAL = re.compile(
    rb"(?i)(?:^|/)(?:\.DS_Store|\.env(?:\..*)?|\.pypirc|\.netrc|\.git-credentials|"
    rb"\.venv|__pycache__|\.ssh|\.aws|\.pytest_cache|\.mypy_cache|"
    rb"[^/]+\.(?:pem|p12|pfx|key|sqlite3?|db|log|pyc|whl|zip|tar\.gz))(?:/|$)"
)


def scan(data, names):
    text = data.decode("utf-8").casefold()
    require(
        not PRIVATE.search(data.replace(EMAIL.encode(), b""))
        and not any(name in text for name in names),
        "Possible personal information or credential. Review the outgoing changes locally.",
    )


def scan_files(changes, tree, names, seen):
    for path in changes.split(b"\0"):
        if not path:
            continue
        scan(path, names)
        require(not LOCAL.search(path), "Local or sensitive file in outgoing changes.")
        spec = tree + ":" + path.decode()
        oid = git("rev-parse", "--verify", spec).strip()
        if oid in seen:
            continue
        seen.add(oid)
        data = git("cat-file", "blob", spec)
        if path.endswith(b".gz"):
            data = gzip.decompress(data)
        require(b"\x00" not in data, "Unreviewable binary file in outgoing changes.")
        scan(data, names)


def check_object(oid, kind, names):
    header, _, message = git("cat-file", kind, oid).partition(b"\n\n")
    for role in ["tagger"] if kind == "tag" else ["author", "committer"]:
        identities = [line for line in header.splitlines() if line.startswith(role.encode() + b" ")]
        require(
            len(identities) == 1 and identities[0].startswith(f"{role} {IDENTITY} ".encode()),
            f"Unexpected outgoing {role}.",
        )
    if kind == "tag":
        scan(next(line for line in header.splitlines() if line.startswith(b"tag ")), names)
        require(b"type commit" in header.splitlines(), "Only direct commit tags are supported.")
    scan(message, names)


def check_updates(lines, names):
    seen = set()
    commits = set()
    # Git uses a full-width null object ID for ref creation and deletion.
    algorithm = git("rev-parse", "--show-object-format").strip()
    width = {b"sha1": 40, b"sha256": 64}.get(algorithm)
    require(width is not None, "Unsupported Git object format.")
    zero = "0" * width
    for line in lines:
        _, new, target, old = line.split()
        require(
            all(len(oid) == width and re.fullmatch("[0-9a-f]+", oid) for oid in (new, old)),
            "Invalid Git object ID.",
        )
        require(new != zero, "Ref deletion requires separate review.")
        require(target.startswith(("refs/heads/", "refs/tags/")), "Unsupported Git ref.")
        scan(target.encode(), names)
        if git("cat-file", "-t", new).strip() == b"tag":
            check_object(new, "tag", names)
            new = git("rev-parse", new + "^{}").decode().strip()
        tip = git("rev-parse", new + "^{commit}").decode().strip()
        # A new branch or tag can reuse history already on origin.
        exclusions = ["--not", "--remotes=origin"] if old == zero else ["^" + old]
        for revision in git("rev-list", tip, *exclusions).decode().splitlines():
            if revision in commits:
                continue
            commits.add(revision)
            check_object(revision, "commit", names)
            paths = git(
                "diff-tree",
                "--root",
                "-m",
                "-r",
                "--no-commit-id",
                "--no-renames",
                "--diff-filter=ACMT",
                "--name-only",
                "-z",
                revision,
            )
            scan_files(paths, revision, names, seen)
    return len(commits)


def install():
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    hook = Path(git("rev-parse", "--git-path", "hooks/pre-push").decode().strip()).resolve()
    git_dir = Path(git("rev-parse", "--git-common-dir").decode().strip()).resolve()
    require(root.resolve() == Path(__file__).resolve().parents[1], "Run from this repository.")
    require(
        hook.parent == git_dir / "hooks" and not hook.is_symlink(),
        "Custom hooks path detected. Preserve the existing configuration.",
    )
    source = Path(__file__).read_bytes()
    if hook.exists():
        require(hook.read_bytes() == source, "Existing pre-push hook left untouched.")
    else:
        hook.parent.mkdir(exist_ok=True)
        with hook.open("xb") as file:
            file.write(source)
    hook.chmod(0o755)
    print("Bamboo TA pre-push check installed in this checkout.")


def main(args):
    if args == ["--install"]:
        install()
        return
    check_identity()
    names = local_names()
    if args == ["--staged"]:
        paths = git("diff", "--cached", "--no-renames", "--diff-filter=ACMT", "--name-only", "-z")
        scan_files(paths, "", names, set())
        print("Staged content and Git identity checked.")
        return
    if args == ["--account"]:
        check_github()
        print("Verified DutchCryptoDad with the Git push credential.")
        return
    require(args == ["origin", URL], "Expected the Bamboo TA HTTPS origin.")
    updates = list(sys.stdin)
    if updates:
        check_github()
        count = check_updates(updates, names)
        print(f"Verified DutchCryptoDad and checked {count} outgoing commits.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Blocked as error:
        sys.exit(f"Bamboo TA check blocked. {error}")
    except Exception as error:
        sys.exit(f"Bamboo TA verification incomplete ({type(error).__name__}). Push blocked.")
