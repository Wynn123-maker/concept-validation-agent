from __future__ import annotations

from .agents import (
    AnalystAgent,
    CriticAgent,
    EvidenceAgent,
    InterviewerAgent,
    PersonaAgent,
    PlannerAgent,
    ReporterAgent,
)
from .connectors.base import EvidenceConnector
from .llm import PipelineLlmHelper
from .models import PipelineResult, PortfolioResult, PortfolioScorecard, ProductBrief


class ConceptValidationPipeline:
    def __init__(self, connector: EvidenceConnector, llm_helper: PipelineLlmHelper | None = None) -> None:
        self.planner = PlannerAgent()
        self.evidence_agent = EvidenceAgent(connector)
        self.persona_agent = PersonaAgent()
        self.interviewer = InterviewerAgent()
        self.analyst = AnalystAgent(llm_helper)
        self.critic = CriticAgent(llm_helper)
        self.reporter = ReporterAgent(llm_helper)

    def run(self, brief: ProductBrief) -> PipelineResult:
        plan = self.planner.run(brief)
        evidence_bundle = self.evidence_agent.run(brief, plan)
        personas = self.persona_agent.run(brief, plan, evidence_bundle)
        interviews = self.interviewer.run(brief, personas)
        analysis = self.analyst.run(brief, plan, evidence_bundle, personas, interviews)
        critiques = self.critic.run(brief, plan, evidence_bundle, personas, analysis)
        memo = self.reporter.run(brief, plan, evidence_bundle, personas, analysis, critiques)
        return PipelineResult(
            brief=brief,
            plan=plan,
            evidence_bundle=evidence_bundle,
            personas=personas,
            interviews=interviews,
            analysis=analysis,
            memo=memo,
        )

    def run_batch(self, briefs: list[ProductBrief]) -> PortfolioResult:
        results = [self.run(brief) for brief in briefs]
        ranked_results = sorted(
            results,
            key=lambda item: (
                self._bucket_priority(item.memo.decision),
                item.memo.gate_score,
                item.memo.opportunity_score,
                item.memo.confidence,
            ),
            reverse=True,
        )
        scorecards = [
            self._build_scorecard(result, rank)
            for rank, result in enumerate(ranked_results, start=1)
        ]
        build_list = [item for item in scorecards if item.bucket == "build list"]
        revise_list = [item for item in scorecards if item.bucket == "revise list"]
        kill_list = [item for item in scorecards if item.bucket == "kill list"]
        return PortfolioResult(
            screened_concepts=len(scorecards),
            scorecards=scorecards,
            build_list=build_list,
            revise_list=revise_list,
            kill_list=kill_list,
            portfolio_summary=self._portfolio_summary(len(scorecards), build_list, revise_list, kill_list),
        )

    def _build_scorecard(self, result: PipelineResult, rank: int) -> PortfolioScorecard:
        memo = result.memo
        return PortfolioScorecard(
            product_name=memo.product_name,
            decision=memo.decision,
            bucket=self._decision_bucket(memo.decision),
            rank=rank,
            opportunity_score=memo.opportunity_score,
            gate_score=memo.gate_score,
            investment_score=memo.investment_score,
            confidence=memo.confidence,
            downstream_cost_exposure=memo.downstream_cost_exposure,
            roi_summary=memo.roi_summary,
            top_risk=memo.upstream_risk_flags[0] if memo.upstream_risk_flags else "No critical blocker",
            top_segment=memo.target_segments[0] if memo.target_segments else None,
            recommended_next_gate=memo.recommended_next_gate,
        )

    def _decision_bucket(self, decision: str) -> str:
        if decision == "go":
            return "build list"
        if decision == "revise":
            return "revise list"
        return "kill list"

    def _bucket_priority(self, decision: str) -> int:
        return {"no-go": 1, "revise": 2, "go": 3}.get(decision, 0)

    def _portfolio_summary(
        self,
        screened_concepts: int,
        build_list: list[PortfolioScorecard],
        revise_list: list[PortfolioScorecard],
        kill_list: list[PortfolioScorecard],
    ) -> str:
        return (
            f"Screened {screened_concepts} concepts in one pass: "
            f"{len(build_list)} build, {len(revise_list)} revise, {len(kill_list)} kill. "
            "The ROI is portfolio-level: scarce design, prototype, and supplier bandwidth can be reallocated across the funnel, "
            "instead of spending weeks debating one concept at a time."
        )
