from __future__ import annotations

import json
import hashlib
import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from bamboo_ta.testing import public_indicators
from tools.indicator_baselines import (
    BASELINE_PATH,
    MANIFEST_PATH,
    SCHEMA_VERSION,
    _check_hashes,
    result_digest,
    compare_result,
    compare_baselines,
    diff_baseline_documents,
    encode_result,
    canonical_signature,
    load_baselines,
    validate_expected_diff,
    write_baselines,
)


class IndicatorBaselineTests(unittest.TestCase):
    def test_signatures_are_canonical_across_supported_pandas_versions(self) -> None:
        _, manifest = load_baselines()
        for name, function in public_indicators().items():
            with self.subTest(indicator=name):
                signature = canonical_signature(function)
                self.assertNotIn("pandas.core.", signature)
                self.assertEqual(signature, manifest["indicators"][name]["signature"])

    def test_manifest_accounts_for_every_public_indicator(self) -> None:
        corpus, manifest = load_baselines()
        expected = set(public_indicators())
        self.assertEqual(corpus["schema_version"], SCHEMA_VERSION)
        self.assertEqual(manifest["schema_version"], SCHEMA_VERSION)
        self.assertEqual(set(corpus["indicators"]), expected)
        self.assertEqual(set(manifest["indicators"]), expected)

        for name, entry in manifest["indicators"].items():
            with self.subTest(indicator=name):
                self.assertEqual(entry["method"], "default_signature")
                self.assertIn(entry["provenance"]["classification"], {
                    "analytical_formula",
                    "tradingview_pinescript",
                    "talib",
                    "named_reference",
                    "frozen_bamboo_ta_compatibility",
                })
                self.assertEqual(entry["tolerance"], 1e-9)
                for interface in ("accessor", "pipeline"):
                    status = entry["interfaces"][interface]
                    self.assertIn(status["status"], {"covered", "skipped"})
                    if status["status"] == "skipped":
                        self.assertTrue(status["reason"])

    def test_generation_requires_explicit_review_mode(self) -> None:
        with self.assertRaisesRegex(PermissionError, "--review"):
            write_baselines(BASELINE_PATH, MANIFEST_PATH, review=False)

    def test_all_current_results_match_reviewed_baselines(self) -> None:
        before = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (BASELINE_PATH, MANIFEST_PATH)
        }
        with TemporaryDirectory() as directory:
            path = Path(directory) / "before.json"
            summary = compare_baselines(write_hashes=path)
            hashes = json.loads(path.read_text())
            self.assertEqual(len(hashes), sum(summary.values()))
            for name in public_indicators():
                self.assertRegex(hashes[f"{name}.default_signature"], r"^[a-f0-9]{64}$")
        self.assertEqual(summary["direct"], len(public_indicators()))
        self.assertEqual(summary["failures"], 0)
        after = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (BASELINE_PATH, MANIFEST_PATH)
        }
        self.assertEqual(after, before, "normal comparison must not rewrite baselines")

    def test_exact_hashes_detect_sub_tolerance_drift_and_missing_calls(self) -> None:
        source = pd.Series([1.0], name="price")
        expected = encode_result(source)
        changed = source + 5e-10
        compare_result(expected, changed, path="price")
        original = {"price": result_digest(expected)}
        _check_hashes(original, original.copy())
        for current in ({}, {"price": result_digest(encode_result(changed))},
                        {**original, "extra": original["price"]}):
            with self.assertRaisesRegex(AssertionError, "price|extra"):
                _check_hashes(original, current)

    def test_value_nan_index_and_name_drift_is_detected(self) -> None:
        source = pd.Series(
            [float("nan"), 1.0, 2.0],
            index=pd.date_range("2024-01-01", periods=3, name="date"),
            name="TEST",
        )
        expected = encode_result(source)
        compare_result(expected, source.copy(), path="test")

        changed = source.copy()
        changed.iloc[-1] += 1e-6
        with self.assertRaisesRegex(AssertionError, r"test\[2\]: value differs"):
            compare_result(expected, changed, path="test")

        renamed = source.rename("OTHER")
        with self.assertRaisesRegex(AssertionError, "test.name"):
            compare_result(expected, renamed, path="test")

        shifted_nan = source.copy()
        shifted_nan.iloc[0] = 0.0
        with self.assertRaisesRegex(AssertionError, r"test\[0\]"):
            compare_result(expected, shifted_nan, path="test")

    def test_known_atr_variants_have_distinct_reviewed_identities(self) -> None:
        _, manifest = load_baselines()
        entries = manifest["indicators"]
        early_sma = entries["average_true_range"]["provenance"]["atr_variant"]
        shared_rma = entries["adaptive_supertrend"]["provenance"]["atr_variant"]
        selectable = entries["supertrend"]["provenance"]["atr_variant"]
        self.assertIn("min_periods=1", early_sma["behavior"])
        self.assertIn("Shared RMA", shared_rma["behavior"])
        self.assertIn("selects SMA, EMA", selectable["behavior"])
        self.assertNotEqual(early_sma["behavior"], shared_rma["behavior"])
        self.assertNotEqual(shared_rma["behavior"], selectable["behavior"])

    def test_manifest_is_human_readable_json(self) -> None:
        parsed = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertIn("regeneration", parsed)
        self.assertIn("atr_inventory", parsed)

    def test_candidate_diff_requires_exact_expected_indicator_set(self) -> None:
        corpus, manifest = load_baselines()
        candidate_corpus = copy.deepcopy(corpus)
        candidate_manifest = copy.deepcopy(manifest)
        name = "relative_strength_index"
        candidate_corpus["indicators"][name]["result"]["name"] = "RSI_REVIEW"
        candidate_manifest["indicators"][name]["result_sha256"] = "candidate"

        report = diff_baseline_documents(
            corpus, manifest, candidate_corpus, candidate_manifest
        )
        self.assertEqual(report["changed_indicators"], [name])
        self.assertEqual(report["indicators"][name]["corpus_fields"], ["result"])
        self.assertEqual(
            report["indicators"][name]["manifest_fields"], ["result_sha256"]
        )
        self.assertFalse(validate_expected_diff(report, [])[0])
        self.assertFalse(validate_expected_diff(report, ["average_true_range"])[0])
        self.assertTrue(validate_expected_diff(report, [name])[0])

    def test_candidate_diff_rejects_structural_changes(self) -> None:
        corpus, manifest = load_baselines()
        candidate_manifest = copy.deepcopy(manifest)
        candidate_manifest["atr_inventory"]["sha256"] = "changed"
        report = diff_baseline_documents(corpus, manifest, corpus, candidate_manifest)

        self.assertEqual(report["top_level_changes"]["manifest"], ["atr_inventory"])
        accepted, reason = validate_expected_diff(report, [])
        self.assertFalse(accepted)
        self.assertIn("top-level", reason)

    def test_candidate_diff_accepts_an_exact_expected_addition(self) -> None:
        corpus, manifest = load_baselines()
        candidate_corpus = copy.deepcopy(corpus)
        candidate_manifest = copy.deepcopy(manifest)
        candidate_corpus["indicators"]["new_indicator"] = {
            "method": "default_signature",
            "result": {"kind": "scalar", "value": 1.0},
        }
        candidate_manifest["indicators"]["new_indicator"] = {
            "method": "default_signature"
        }
        report = diff_baseline_documents(
            corpus, manifest, candidate_corpus, candidate_manifest
        )

        self.assertEqual(report["added_indicators"], ["new_indicator"])
        self.assertFalse(validate_expected_diff(report, ["new_indicator"])[0])
        self.assertTrue(
            validate_expected_diff(report, [], ["new_indicator"])[0]
        )

    def test_identical_candidate_diff_is_accepted(self) -> None:
        corpus, manifest = load_baselines()
        report = diff_baseline_documents(corpus, manifest, corpus, manifest)
        self.assertEqual(report["changed_indicators"], [])
        self.assertTrue(validate_expected_diff(report, [])[0])
        self.assertFalse(validate_expected_diff(report, ["relative_strength_index"])[0])


if __name__ == "__main__":
    unittest.main()
