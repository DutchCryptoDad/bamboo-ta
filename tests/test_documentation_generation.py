from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DocumentationGenerationTests(unittest.TestCase):
    def test_generator_reproduces_committed_documentation(self) -> None:
        tracked_paths = (ROOT / "documentation" / "indicators.md", ROOT / "README.md")
        before = {path: path.read_bytes() for path in tracked_paths}

        completed = subprocess.run(
            [sys.executable, "tools/fetchdocstrings.py"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Documentation written to", completed.stdout)
        self.assertIn("README.md indicator section updated", completed.stdout)
        for path in tracked_paths:
            self.assertEqual(path.read_bytes(), before[path], f"Generated drift in {path.name}")


if __name__ == "__main__":
    unittest.main()


def test_readme_indexes_guides_and_links_resolve():
    import re
    from urllib.parse import unquote

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    index = readme.split("## Documentation index", 1)[1].split("\n## ", 1)[0]
    guides = list(ROOT.glob("*.md"))
    for folder in ("documentation", "projects", "benchmarks", "bamboo_ta/data"):
        guides.extend((ROOT / folder).rglob("*.md"))
    for path in guides:
        if path != ROOT / "README.md":
            assert f"]({path.relative_to(ROOT).as_posix()})" in index
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if "://" in target or target.startswith("mailto:"):
                continue
            local = unquote(target.split("#", 1)[0])
            if local:
                assert (path.parent / local).exists(), (path, target)


def test_changes_prints_only_current_version(capsys):
    import bamboo_ta as bta

    bta.changes()
    text = capsys.readouterr().out
    assert text.startswith(f"## [{bta.__version__}]")
    assert text.count("## [") == 1
