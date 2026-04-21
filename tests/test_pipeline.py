from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from concept_validation_agent.evidence import load_evidence_items, load_product_brief
from concept_validation_agent.connectors import LocalEvidenceConnector
from concept_validation_agent.evidence import parse_normalized_price_range, parse_price_currency
from concept_validation_agent.pipeline import ConceptValidationPipeline


EVIDENCE_PATH = ROOT / "data" / "evidence" / "consumer_electronics_demo.json"
BRIEF_DIR = ROOT / "data" / "product_briefs"


class PipelineTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence_items = load_evidence_items(EVIDENCE_PATH)

    def run_case(self, brief_name: str):
        brief = load_product_brief(BRIEF_DIR / brief_name)
        pipeline = ConceptValidationPipeline(LocalEvidenceConnector(self.evidence_items))
        return pipeline.run(brief)

    def test_positive_case_returns_go(self) -> None:
        result = self.run_case("adaptive_open_earbuds.json")
        self.assertEqual(result.memo.decision, "go")
        self.assertGreaterEqual(result.memo.gate_score, 68.0)
        self.assertGreaterEqual(result.memo.opportunity_score, result.memo.gate_score)
        self.assertEqual(result.memo.investment_score, result.memo.gate_score)
        self.assertGreaterEqual(result.memo.confidence, 0.6)

    def test_negative_case_returns_no_go(self) -> None:
        result = self.run_case("ai_scent_phone_case.json")
        self.assertEqual(result.memo.decision, "no-go")
        self.assertLessEqual(result.memo.gate_score, 42.0)
        self.assertEqual(result.memo.investment_score, result.memo.gate_score)
        self.assertTrue(any(note.severity == "high" for note in result.memo.red_team_notes))

    def test_mixed_case_returns_revise(self) -> None:
        result = self.run_case("memo_clip_case.json")
        self.assertEqual(result.memo.decision, "revise")
        self.assertGreater(result.memo.gate_score, 42.0)
        self.assertLess(result.memo.gate_score, 68.0)
        self.assertGreaterEqual(result.memo.opportunity_score, result.memo.gate_score)
        self.assertIn("Creator", result.memo.target_segments)

    def test_evidence_trace_matches_used_insights(self) -> None:
        result = self.run_case("memo_clip_case.json")
        traced_ids = {item["id"] for item in result.memo.evidence_trace}
        used_ids = {
            evidence_id
            for insight in result.memo.top_insights + result.memo.top_objections
            for evidence_id in insight.evidence_ids
        }
        self.assertTrue(used_ids.issubset(traced_ids))

    def test_run_is_deterministic_for_same_input(self) -> None:
        result_a = self.run_case("adaptive_open_earbuds.json")
        result_b = self.run_case("adaptive_open_earbuds.json")
        self.assertEqual(result_a.memo.decision, result_b.memo.decision)
        self.assertEqual(result_a.memo.investment_score, result_b.memo.investment_score)
        self.assertEqual(result_a.memo.gate_score, result_b.memo.gate_score)
        self.assertEqual(result_a.memo.opportunity_score, result_b.memo.opportunity_score)
        self.assertEqual(
            [item.title for item in result_a.memo.top_insights],
            [item.title for item in result_b.memo.top_insights],
        )

    def test_memo_includes_roi_and_gate_fields(self) -> None:
        result = self.run_case("memo_clip_case.json")
        self.assertGreater(result.memo.investment_score, 0)
        self.assertGreater(result.memo.opportunity_score, 0)
        self.assertGreater(result.memo.gate_score, 0)
        self.assertTrue(result.memo.roi_summary)
        self.assertTrue(result.memo.avoidable_waste)
        self.assertTrue(result.memo.upstream_risk_flags)
        self.assertTrue(result.memo.recommended_next_gate)

    def test_rmb_price_ranges_are_normalized_for_internal_thresholds(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        self.assertEqual(parse_price_currency(brief.price_range), "CNY")
        low, high = parse_normalized_price_range(brief.price_range)
        self.assertAlmostEqual(low or 0, 180.42, places=1)
        self.assertAlmostEqual(high or 0, 208.19, places=1)

    def test_batch_run_groups_concepts_into_portfolio_lists(self) -> None:
        briefs = [
            load_product_brief(BRIEF_DIR / "adaptive_open_earbuds.json"),
            load_product_brief(BRIEF_DIR / "memo_clip_case.json"),
            load_product_brief(BRIEF_DIR / "ai_scent_phone_case.json"),
        ]
        pipeline = ConceptValidationPipeline(LocalEvidenceConnector(self.evidence_items))
        portfolio = pipeline.run_batch(briefs)

        self.assertEqual(portfolio.screened_concepts, 3)
        self.assertEqual([item.product_name for item in portfolio.build_list], ["Adaptive Open Earbuds"])
        self.assertEqual([item.product_name for item in portfolio.revise_list], ["MemoClip Earbuds Case"])
        self.assertEqual([item.product_name for item in portfolio.kill_list], ["MoodMist AI Phone Case"])
        self.assertEqual(portfolio.scorecards[0].decision, "go")
        self.assertEqual(portfolio.scorecards[0].gate_score, portfolio.scorecards[0].investment_score)
        self.assertIn("portfolio-level", portfolio.portfolio_summary)

    def test_dual_scores_can_show_upside_without_unlocking_gate(self) -> None:
        result = self.run_case("memo_clip_case.json")
        self.assertGreater(result.memo.opportunity_score, result.memo.gate_score)
        self.assertEqual(result.memo.decision, "revise")


if __name__ == "__main__":
    unittest.main()
