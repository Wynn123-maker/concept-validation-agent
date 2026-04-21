from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from concept_validation_agent.connectors import LocalEvidenceConnector
from concept_validation_agent.cli import render_markdown
from concept_validation_agent.evidence import load_evidence_items, load_product_brief
from concept_validation_agent.models import AnalysisResult, Critique, DecisionMemo, EvidenceBundle, InterviewTranscript, Persona, ProductBrief, ResearchPlan
from concept_validation_agent.pipeline import ConceptValidationPipeline


EVIDENCE_PATH = ROOT / "data" / "evidence" / "consumer_electronics_demo.json"
BRIEF_DIR = ROOT / "data" / "product_briefs"


class StaticPipelineLlmHelper:
    def generate_analysis(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        interviews: list[InterviewTranscript],
        baseline: AnalysisResult,
    ) -> dict[str, object]:
        return {
            "top_insights": [
                {
                    "title": "LLM insight",
                    "summary": "The LLM sharpened the top user-value theme from the evidence set.",
                    "evidence_ids": [evidence_bundle.items[0].id],
                }
            ],
            "top_objections": [
                {
                    "title": "LLM objection",
                    "summary": "The LLM highlighted a gating objection backed by the selected evidence.",
                    "evidence_ids": [evidence_bundle.items[-1].id],
                }
            ],
            "target_segments": [personas[0].segment],
        }

    def generate_critiques(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        baseline: list[Critique],
    ) -> dict[str, object]:
        return {
            "critiques": [
                {
                    "title": "Privacy concern remains unresolved",
                    "summary": "Privacy and recording anxiety still appear in the cited evidence, so social acceptance remains unresolved.",
                    "severity": "high",
                    "evidence_ids": [item.id for item in evidence_bundle.items if "privacy" in " ".join(item.risks)][:1] or [evidence_bundle.items[0].id],
                }
            ]
        }

    def generate_report(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        critiques: list[Critique],
        baseline: DecisionMemo,
    ) -> dict[str, object]:
        return {
            "evidence_findings": [
                "Evidence-backed finding from the supplied trace.",
            ],
            "inference_notes": [
                "Scenario estimate: If privacy friction survives, downstream prototype waste could compound quickly.",
            ],
            "rationale": "LLM rationale grounded in the supplied evidence trace.",
            "roi_summary": "LLM ROI summary focused on avoiding premature EVT spend.",
            "next_validation_steps": [
                "Run a constrained user validation sprint on the highest-friction workflow.",
                "Test a narrower positioning statement before opening more hardware scope.",
            ],
            "upstream_risk_flags": ["LLM-added risk flag"],
        }


class HallucinatedCritiqueLlmHelper(StaticPipelineLlmHelper):
    def generate_critiques(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        baseline: list[Critique],
    ) -> dict[str, object]:
        return {
            "critiques": [
                {
                    "title": "PCB sourcing bottleneck from custom flex routing",
                    "summary": "Custom flex PCB routing and antenna shielding could stall EVT and make the BOM unstable.",
                    "severity": "high",
                    "evidence_ids": [evidence_bundle.items[0].id],
                }
            ]
        }


class SpecificitySanitizationLlmHelper(StaticPipelineLlmHelper):
    def generate_critiques(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        baseline: list[Critique],
    ) -> dict[str, object]:
        return {
            "critiques": [
                {
                    "title": "Transparent case yellowing under UV undermines social signal",
                    "summary": "Privacy concern remains unresolved and transparent materials could yellow within 3-6 months, which could add 18% housing cost and weaken the premium story. A coin-sized removable module that is not worn 24/7 could also crater NPS.",
                    "severity": "medium",
                    "evidence_ids": [item.id for item in evidence_bundle.items if "privacy" in " ".join(item.risks)][:1] or [evidence_bundle.items[0].id],
                }
            ]
        }

    def generate_report(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        critiques: list[Critique],
        baseline: DecisionMemo,
    ) -> dict[str, object]:
        return {
            "evidence_findings": baseline.evidence_findings,
            "inference_notes": [
                "Scenario estimate: downstream cost exposure is high and EVT work could burn >$400 k if privacy blocker remains unresolved.",
                "Advisory hypothesis: bundling only works if the clip is used ≥3×/week.",
                "Advisory hypothesis: creators describe the clear case as a tech flex, so forcing one bundled case could hurt NPS if the removable module feels coin-sized and is not worn 24/7.",
            ],
            "rationale": "Opportunity is real but a 3-6 month durability risk and >$400 k downstream burn would make early prototype spend hard to justify.",
            "roi_summary": "Stopping here prevents >$400 k EVT burn and keeps the team from locking fragile decisions too early.",
            "next_validation_steps": baseline.next_validation_steps,
            "upstream_risk_flags": baseline.upstream_risk_flags,
        }


class DuplicatePrefixLlmHelper(StaticPipelineLlmHelper):
    def generate_report(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        critiques: list[Critique],
        baseline: DecisionMemo,
    ) -> dict[str, object]:
        return {
            "evidence_findings": baseline.evidence_findings,
            "inference_notes": [
                "Advisory hypothesis: Scenario estimate：若隐私阻力拖到 EVT，价格合理性也会一起失效",
            ],
            "rationale": baseline.rationale,
            "roi_summary": baseline.roi_summary,
            "next_validation_steps": baseline.next_validation_steps,
            "upstream_risk_flags": baseline.upstream_risk_flags,
        }


class LlmIntegrationTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.evidence_items = load_evidence_items(EVIDENCE_PATH)

    def test_pipeline_uses_llm_outputs_when_helper_is_present(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        pipeline = ConceptValidationPipeline(
            LocalEvidenceConnector(self.evidence_items),
            llm_helper=StaticPipelineLlmHelper(),
        )

        result = pipeline.run(brief)

        self.assertEqual(result.analysis.top_insights[0].title, "LLM insight")
        self.assertEqual(result.analysis.top_objections[0].title, "LLM objection")
        self.assertTrue(any(note.title == "Privacy concern remains unresolved" for note in result.memo.red_team_notes))
        llm_critique = next(note for note in result.memo.red_team_notes if note.title == "Privacy concern remains unresolved")
        self.assertTrue(llm_critique.advisory)
        self.assertEqual(result.memo.rationale, "LLM rationale grounded in the supplied evidence trace.")
        self.assertEqual(result.memo.roi_summary, "LLM ROI summary focused on avoiding premature EVT spend.")
        self.assertEqual(result.memo.evidence_findings[0], "Evidence-backed finding from the supplied trace.")
        self.assertTrue(result.memo.inference_notes[0].startswith("Scenario estimate:"))
        self.assertIn("LLM-added risk flag", result.memo.upstream_risk_flags)
        self.assertEqual(
            result.memo.next_validation_steps[0],
            "Run a constrained user validation sprint on the highest-friction workflow.",
        )
        self.assertEqual(result.memo.decision, "revise")

    def test_ungrounded_llm_critiques_are_filtered_out(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        pipeline = ConceptValidationPipeline(
            LocalEvidenceConnector(self.evidence_items),
            llm_helper=HallucinatedCritiqueLlmHelper(),
        )

        result = pipeline.run(brief)

        self.assertFalse(any(note.title == "PCB sourcing bottleneck from custom flex routing" for note in result.memo.red_team_notes))
        self.assertEqual(result.memo.decision, "revise")

    def test_markdown_renders_three_layer_structure(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        pipeline = ConceptValidationPipeline(
            LocalEvidenceConnector(self.evidence_items),
            llm_helper=StaticPipelineLlmHelper(),
        )

        result = pipeline.run(brief)
        markdown = render_markdown(result)

        self.assertIn("## Evidence Layer", markdown)
        self.assertIn("## Inference Layer", markdown)
        self.assertIn("## Recommendation Layer", markdown)
        self.assertIn("**Opportunity Score:**", markdown)
        self.assertIn("**Gate Score:**", markdown)
        self.assertIn("### Advisory Watchlist", markdown)
        self.assertIn("Evidence-backed finding from the supplied trace.", markdown)
        self.assertIn("Scenario estimate: If privacy friction survives, downstream prototype waste could compound quickly.", markdown)

    def test_llm_specific_numbers_are_softened_in_inference_outputs(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        pipeline = ConceptValidationPipeline(
            LocalEvidenceConnector(self.evidence_items),
            llm_helper=SpecificitySanitizationLlmHelper(),
        )

        result = pipeline.run(brief)
        markdown = render_markdown(result)

        self.assertNotIn("$400", result.memo.roi_summary)
        self.assertNotIn("3-6 months", result.memo.rationale)
        self.assertTrue(any("material-scale spend" in note or "frequent weekly use" in note for note in result.memo.inference_notes))
        advisory_note = next(
            note for note in result.memo.red_team_notes if note.title == "Transparent case yellowing under UV undermines social signal"
        )
        self.assertNotIn("18%", advisory_note.summary)
        self.assertNotIn("3-6 months", advisory_note.summary)
        self.assertIn("early in the product lifecycle", advisory_note.summary)
        self.assertNotIn("coin-sized", advisory_note.summary)
        self.assertNotIn("24/7", advisory_note.summary)
        self.assertNotIn("NPS", advisory_note.summary)
        self.assertTrue(any("frequent weekly use" in note for note in result.memo.inference_notes))
        self.assertFalse(any("tech flex" in note.lower() for note in result.memo.inference_notes))
        self.assertFalse(any("24/7" in note for note in result.memo.inference_notes))
        self.assertFalse(any("NPS" in note for note in result.memo.inference_notes))
        self.assertNotIn("$400", markdown)

    def test_advisory_risk_flags_are_labeled(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        pipeline = ConceptValidationPipeline(
            LocalEvidenceConnector(self.evidence_items),
            llm_helper=StaticPipelineLlmHelper(),
        )

        result = pipeline.run(brief)
        markdown = render_markdown(result)

        self.assertTrue(any(flag.startswith("[Advisory] ") for flag in result.memo.upstream_risk_flags))
        self.assertIn("[Advisory] Privacy concern remains unresolved", markdown)

    def test_duplicate_inference_prefixes_are_normalized(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        pipeline = ConceptValidationPipeline(
            LocalEvidenceConnector(self.evidence_items),
            llm_helper=DuplicatePrefixLlmHelper(),
        )

        result = pipeline.run(brief)

        self.assertEqual(result.memo.inference_notes[0], "Scenario estimate: 若隐私阻力拖到 EVT，价格合理性也会一起失效")

    def test_zh_markdown_localizes_remaining_rule_based_english_strings(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        pipeline = ConceptValidationPipeline(LocalEvidenceConnector(self.evidence_items))

        result = pipeline.run(brief)
        markdown = render_markdown(result, output_locale="zh-CN")

        self.assertIn("还缺少一个足够强的换用理由。", markdown)
        self.assertIn("当前价格带已经高于价格敏感用户的舒适区间", markdown)
        self.assertNotIn("Needs a stronger reason to switch from the incumbent.", markdown)
        self.assertNotIn("The current price band sits above the comfort zone suggested by budget-sensitive signals", markdown)


if __name__ == "__main__":
    unittest.main()
