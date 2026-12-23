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
