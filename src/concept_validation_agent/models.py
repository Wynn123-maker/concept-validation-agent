from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class ProductBrief:
    name: str
    category: str
    product_brief: str
    target_market: str
    price_range: str
    competitor_refs: list[str]
    research_goal: str
    concept_tags: list[str] = field(default_factory=list)
    differentiators: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    prototype_cost_level: str | None = None
    supply_chain_complexity: str | None = None
    validation_cycle: str | None = None
    strategic_fit: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProductBrief":
        return cls(
            name=data["name"],
            category=data.get("category", "general"),
            product_brief=data["product_brief"],
            target_market=data["target_market"],
            price_range=data["price_range"],
            competitor_refs=list(data.get("competitor_refs", [])),
            research_goal=data["research_goal"],
            concept_tags=list(data.get("concept_tags", [])),
            differentiators=list(data.get("differentiators", [])),
            features=list(data.get("features", [])),
            assumptions=list(data.get("assumptions", [])),
            constraints=list(data.get("constraints", [])),
            prototype_cost_level=data.get("prototype_cost_level"),
            supply_chain_complexity=data.get("supply_chain_complexity"),
            validation_cycle=data.get("validation_cycle"),
            strategic_fit=data.get("strategic_fit"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ResearchPlan:
    key_assumptions: list[str]
    validation_questions: list[str]
    target_segments: list[str]
    search_tags: list[str]
    decision_lens: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class EvidenceItem:
    id: str
    category: str
    title: str
    source_type: str
    source_name: str
    summary: str
    sentiment: float
    tags: list[str]
    segment: str
    signals: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    competitors: list[str] = field(default_factory=list)
    source_url: str | None = None
    published_at: str | None = None
    quote: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvidenceItem":
        return cls(
            id=data["id"],
            category=data.get("category", "general"),
            title=data["title"],
            source_type=data["source_type"],
            source_name=data["source_name"],
            summary=data["summary"],
            sentiment=float(data["sentiment"]),
            tags=list(data.get("tags", [])),
            segment=data.get("segment", "General"),
            signals=list(data.get("signals", [])),
            risks=list(data.get("risks", [])),
            competitors=list(data.get("competitors", [])),
            source_url=data.get("source_url"),
            published_at=data.get("published_at"),
            quote=data.get("quote"),
            metadata=dict(data.get("metadata", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RetrievedDocument:
    id: str
    title: str
    snippet: str
    source_name: str
    source_type: str
    source_url: str | None = None
    published_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RetrievedDocument":
        return cls(
            id=data["id"],
            title=data["title"],
            snippet=data["snippet"],
            source_name=data["source_name"],
            source_type=data["source_type"],
            source_url=data.get("source_url"),
            published_at=data.get("published_at"),
            metadata=dict(data.get("metadata", {})),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class EvidenceBundle:
    items: list[EvidenceItem]
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"items": [item.to_dict() for item in self.items], "notes": self.notes}


@dataclass(slots=True)
class Persona:
    id: str
    name: str
    segment: str
    budget_profile: str
    context: str
    motivations: list[str]
    objections: list[str]
    alternatives: list[str]
    evidence_ids: list[str]
    fit_score: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class InterviewTurn:
    question: str
    answer: str
    evidence_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class InterviewTranscript:
    persona_name: str
    persona_segment: str
    outcome: str
    turns: list[InterviewTurn]

    def to_dict(self) -> dict[str, Any]:
        return {
            "persona_name": self.persona_name,
            "persona_segment": self.persona_segment,
            "outcome": self.outcome,
            "turns": [turn.to_dict() for turn in self.turns],
        }


@dataclass(slots=True)
class Insight:
    title: str
    summary: str
    kind: str
    strength: float
    evidence_ids: list[str]
    persona_names: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class Critique:
    title: str
    summary: str
    severity: str
    evidence_ids: list[str]
    advisory: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class AnalysisResult:
    top_insights: list[Insight]
    top_objections: list[Insight]
    target_segments: list[str]
    demand_score: float
    risk_score: float
    average_fit_score: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "top_insights": [item.to_dict() for item in self.top_insights],
            "top_objections": [item.to_dict() for item in self.top_objections],
            "target_segments": self.target_segments,
            "demand_score": self.demand_score,
            "risk_score": self.risk_score,
            "average_fit_score": self.average_fit_score,
        }


@dataclass(slots=True)
class DecisionMemo:
    product_name: str
    decision: str
    confidence: float
    opportunity_score: float
    gate_score: float
    investment_score: float
    demand_score: float
    risk_score: float
    downstream_cost_exposure: str
    recommended_next_gate: str
    rationale: str
    roi_summary: str
    evidence_findings: list[str]
    inference_notes: list[str]
    avoidable_waste: list[str]
    upstream_risk_flags: list[str]
    top_insights: list[Insight]
    top_objections: list[Insight]
    target_segments: list[str]
    evidence_trace: list[dict[str, Any]]
    next_validation_steps: list[str]
    red_team_notes: list[Critique]
    validation_questions: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_name": self.product_name,
            "decision": self.decision,
            "confidence": self.confidence,
            "opportunity_score": self.opportunity_score,
            "gate_score": self.gate_score,
            "investment_score": self.investment_score,
            "demand_score": self.demand_score,
            "risk_score": self.risk_score,
            "downstream_cost_exposure": self.downstream_cost_exposure,
            "recommended_next_gate": self.recommended_next_gate,
            "rationale": self.rationale,
            "roi_summary": self.roi_summary,
            "evidence_findings": self.evidence_findings,
            "inference_notes": self.inference_notes,
            "avoidable_waste": self.avoidable_waste,
            "upstream_risk_flags": self.upstream_risk_flags,
            "top_insights": [item.to_dict() for item in self.top_insights],
            "top_objections": [item.to_dict() for item in self.top_objections],
            "target_segments": self.target_segments,
            "evidence_trace": self.evidence_trace,
            "next_validation_steps": self.next_validation_steps,
            "red_team_notes": [item.to_dict() for item in self.red_team_notes],
            "validation_questions": self.validation_questions,
        }


@dataclass(slots=True)
class PortfolioScorecard:
    product_name: str
    decision: str
    bucket: str
    rank: int
    opportunity_score: float
    gate_score: float
    investment_score: float
    confidence: float
    downstream_cost_exposure: str
    roi_summary: str
    top_risk: str
    top_segment: str | None
    recommended_next_gate: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class PortfolioResult:
    screened_concepts: int
    scorecards: list[PortfolioScorecard]
    build_list: list[PortfolioScorecard]
    revise_list: list[PortfolioScorecard]
    kill_list: list[PortfolioScorecard]
    portfolio_summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "screened_concepts": self.screened_concepts,
            "scorecards": [item.to_dict() for item in self.scorecards],
            "build_list": [item.to_dict() for item in self.build_list],
            "revise_list": [item.to_dict() for item in self.revise_list],
            "kill_list": [item.to_dict() for item in self.kill_list],
            "portfolio_summary": self.portfolio_summary,
        }


@dataclass(slots=True)
class PipelineResult:
    brief: ProductBrief
    plan: ResearchPlan
    evidence_bundle: EvidenceBundle
    personas: list[Persona]
    interviews: list[InterviewTranscript]
    analysis: AnalysisResult
    memo: DecisionMemo

    def to_dict(self) -> dict[str, Any]:
        return {
            "brief": self.brief.to_dict(),
            "plan": self.plan.to_dict(),
            "evidence_bundle": self.evidence_bundle.to_dict(),
            "personas": [item.to_dict() for item in self.personas],
            "interviews": [item.to_dict() for item in self.interviews],
            "analysis": self.analysis.to_dict(),
            "memo": self.memo.to_dict(),
        }
