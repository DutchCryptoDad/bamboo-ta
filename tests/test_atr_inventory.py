from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "bamboo_ta"
INVENTORY = ROOT / "documentation" / "atr_variants.md"
ATR_ASSIGNMENT = re.compile(r"(^|\s)[A-Za-z_]*atr[A-Za-z_]*\s*=")
RECORDED_MODULE = re.compile(r"`((?:momentum|trend|utility|volatility|volume)/[^`]+?\.py)")


class AtrInventoryTests(unittest.TestCase):
    def test_every_atr_assignment_file_is_recorded(self) -> None:
        inventory = INVENTORY.read_text(encoding="utf-8")
        assignment_files = []
        for path in PACKAGE.rglob("*.py"):
            lines = path.read_text(encoding="utf-8").splitlines()
            if any(ATR_ASSIGNMENT.search(line) for line in lines):
                assignment_files.append(str(path.relative_to(PACKAGE)))

        unrecorded = [path for path in sorted(assignment_files) if path not in inventory]
        self.assertEqual(
            unrecorded, [], f"ATR assignment files missing from inventory: {unrecorded}"
        )

    def test_every_recorded_module_path_exists(self) -> None:
        inventory = INVENTORY.read_text(encoding="utf-8")
        recorded = sorted(set(RECORDED_MODULE.findall(inventory)))
        missing = [path for path in recorded if not (PACKAGE / path).is_file()]
        self.assertEqual(missing, [], f"Inventory references missing modules: {missing}")


if __name__ == "__main__":
    unittest.main()
