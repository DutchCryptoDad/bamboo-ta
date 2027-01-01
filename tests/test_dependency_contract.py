from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DependencyContractTests(unittest.TestCase):
    def test_runtime_requirements_are_single_sourced(self) -> None:
        runtime = (ROOT / "requirements-runtime.txt").read_text(encoding="utf-8")
        setup = (ROOT / "setup.py").read_text(encoding="utf-8")
        requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn('python_version >= "3.14"', runtime)
        self.assertIn('read_requirements(ROOT_DIR / "requirements-runtime.txt")', setup)
        entries = [
            line.strip()
            for line in requirements.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        self.assertEqual(entries, ["-r requirements-runtime.txt"])
        self.assertNotIn('"numpy>=2.1.0",', setup)

    def test_release_matrix_and_all_installed_commands_are_documented(self) -> None:
        release = (ROOT / "RELEASE.md").read_text(encoding="utf-8")
        for value in [
            "3.10-3.13",
            "3.14",
            "bta-start-here",
            "bta-test-indicators",
            "bta-test-all-indicators",
        ]:
            self.assertIn(value, release)


if __name__ == "__main__":
    unittest.main()
