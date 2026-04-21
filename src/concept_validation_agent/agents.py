from __future__ import annotations

import math
import re
import statistics
from collections import Counter, defaultdict

from .connectors.base import EvidenceConnector
from .evidence import parse_normalized_price_range, tokenize
from .llm import PipelineLlmHelper
from .models import (
    AnalysisResult,
    Critique,
    DecisionMemo,
    EvidenceBundle,
    EvidenceItem,
    Insight,
    InterviewTranscript,
    InterviewTurn,
    Persona,
    ProductBrief,
    ResearchPlan,
)


FEATURE_TAG_MAP = {
    "open-ear": ["open-ear", "comfort", "commute", "fitness", "situational-awareness"],
    "open ear": ["open-ear", "comfort", "commute", "fitness", "situational-awareness"],
    "comfort": ["comfort"],
    "call": ["call-quality", "hybrid-work"],
    "battery": ["battery"],
    "multipoint": ["multipoint", "hybrid-work"],
    "runner": ["fitness", "running", "situational-awareness"],
    "sport": ["fitness", "running", "situational-awareness"],
    "voice": ["voice-capture", "productivity", "privacy", "notes"],
    "record": ["voice-capture", "productivity", "privacy", "notes"],
    "clip": ["clip", "wearable"],
    "transparent": ["design", "premium"],
    "ai": ["ai", "privacy"],
    "scent": ["scent", "gimmick", "refill"],
    "phone-case": ["accessory", "phone-case"],
    "led": ["novelty", "battery"],
}

CATEGORY_TAGS = {
    "audio": ["audio", "comfort", "call-quality"],
    "wearable": ["wearable", "privacy", "design"],
    "accessory": ["accessory", "novelty"],
}

THEME_LABELS = {
    "situational awareness": "situational awareness in public spaces",
    "all-day comfort": "all-day comfort",
    "lightweight design": "lightweight, wearable design",
    "clear calls": "clear call quality",
    "multipoint switching": "fast device switching",
    "long-session comfort": "long-session comfort",
    "secure fit": "secure fit during motion",
    "street safety": "street-safe listening",
    "sweat tolerance": "fitness readiness",
    "design differentiation": "distinctive industrial design",
    "social signal": "visible style signaling",
    "premium feel": "premium feel",
    "frictionless voice capture": "frictionless voice capture",
    "capture ideas away from phone": "capturing ideas without unlocking a phone",
    "one-tap notes": "one-tap note capture",
    "quick class-to-transit notes": "capturing notes between tasks",
    "hands-free capture": "hands-free capture",
    "meeting recap": "meeting recap utility",
    "cross-device sync": "cross-device sync",
    "visible recording cue improves trust": "visible trust cues",
    "transparent design boosts perceived uniqueness": "distinctive transparent design",
    "modularity can justify premium price": "modularity as a premium story",
    "clear AI state reduces trust friction": "clear AI state feedback",
    "bass compromise": "weaker bass versus sealed earbuds",
    "sound leakage": "sound leakage in quiet spaces",
    "price ceiling around 149": "price ceiling in the mid-premium band",
    "switching reluctance without ANC": "reluctance to switch without strong audio upside",
    "battery anxiety if under 8 hours": "battery anxiety",
    "microphone privacy concern": "microphone privacy concern",
    "recording consent friction": "consent friction in public or meetings",
    "phone already good enough": "the phone already solves the job",
    "extra device fatigue": "one-more-device fatigue",
    "clip can feel easy to lose": "loss risk for detachable parts",
    "style without utility does not hold": "design alone not carrying utility",
    "novelty fades fast": "novelty wearing off quickly",
    "hard to explain real job-to-be-done": "unclear daily job-to-be-done",
    "scent refill friction": "refill friction",
    "hygiene concern near phone face": "hygiene concerns near the face",
    "phone accessories above 59 face steep resistance": "low willingness to pay for accessories",
    "repeat usage drops after first week": "retention collapse after the first week",
    "ambiguous AI state kills trust": "trust drop when AI state is unclear",
    "quality-control concerns": "quality-control concerns",
    "promoted content bias": "promotional bias in the source mix",
}

PERSONA_TEMPLATES = {
    "Urban Commuter": ("Safety-Led Commuter", "Mid-premium"),
    "Hybrid Worker": ("Hybrid Work Juggler", "Mid-premium"),
    "Fitness Runner": ("Movement-First Runner", "Mid"),
    "Design-Led Upgrader": ("Design-Led Early Adopter", "Premium"),
    "Budget-Conscious Switcher": ("Value-Conscious Switcher", "Value"),
    "Audio Purist": ("Sound-Quality Purist", "Premium"),
    "Creator": ("Idea-Capture Creator", "Premium"),
    "Student": ("Fast-Moving Student", "Value"),
    "Knowledge Worker": ("Meeting-Heavy Professional", "Premium"),
    "Privacy-Sensitive Professional": ("Privacy-Sensitive Professional", "Premium"),
    "Mainstream Pragmatist": ("Mainstream Pragmatist", "Mid"),
    "Hardware Skeptic": ("Hardware Skeptic", "Mid"),
    "Trend-Seeking Student": ("Trend-Seeking Student", "Value"),
    "Cleanliness-Conscious Buyer": ("Cleanliness-Conscious Buyer", "Mid"),
    "Social Sharer": ("Social Sharer", "Value"),
    "Premium Hardware Buyer": ("Premium Hardware Buyer", "Premium"),
    "Early Adopter": ("AI Gadget Early Adopter", "Premium"),
}


def describe_theme(theme: str) -> str:
    return THEME_LABELS.get(theme, theme)


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def normalize_level(value: str | None, default: str) -> str:
    if not value:
        return default
    normalized = value.strip().lower()
    return normalized if normalized in {"low", "medium", "high"} else default


_MONEY_PATTERN = r"(?:[<>]=?\s*)?\$\s*\d+(?:[.,]\d+)?\s*(?:k|m|b|million|billion)?(?:\s*-\s*\$?\s*\d+(?:[.,]\d+)?\s*(?:k|m|b|million|billion)?)?"


def soften_speculative_specificity(text: str) -> str:
    if not text:
        return text

    softened = text
    softened = re.sub(
        rf"\b(prevents?|avoids?)\s+{_MONEY_PATTERN}\s+((?:[A-Za-z-]+\s+)?)burn\b",
        r"\1 meaningful \2burn",
        softened,
        flags=re.IGNORECASE,
    )
    softened = re.sub(
        rf"\b(burn|spend|cost|waste)\s+{_MONEY_PATTERN}\b",
        r"\1 meaningful budget",
        softened,
        flags=re.IGNORECASE,
    )
    softened = re.sub(_MONEY_PATTERN, "material-scale spend", softened, flags=re.IGNORECASE)
    softened = re.sub(
        r"\badd\s+(?:[<>]=?\s*)?\d+(?:\.\d+)?\s*%\s+((?:[A-Za-z-]+\s+)?)cost\b",
        r"add materially higher \1cost",
        softened,
        flags=re.IGNORECASE,
    )
    softened = re.sub(r"(?:[<>]=?\s*)?\d+(?:\.\d+)?\s*%", "materially", softened, flags=re.IGNORECASE)
    softened = re.sub(r"(?:[<>]=?\s*)?\d+\s*[x×]\s*(?:/|per)\s*week", "frequent weekly use", softened, flags=re.IGNORECASE)
    softened = re.sub(r"(?:at\s+least\s+)?\d+\s+times?\s+(?:a|per)\s+week", "frequent weekly use", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\b\d+\s*(?:[–-]\s*\d+)?\s*month\s+replacement cycle\b", "typical replacement cycle", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\b\d+\s*(?:[–-]\s*\d+)?\s*months?\b", "early in the product lifecycle", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\b\d+\s*(?:[–-]\s*\d+)?\s*weeks?\b", "over an early validation window", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\bcoin-sized\b", "small", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\b24/7\b", "continuously", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\bNPS\b", "user satisfaction", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\bcrater(?:ing)?\s+user satisfaction\b", "materially hurt user satisfaction", softened, flags=re.IGNORECASE)
    softened = re.sub(r"[\"'“”‘’]?tech flex[\"'“”‘’]?", "visible tech expression", softened, flags=re.IGNORECASE)
    softened = re.sub(r"\s{2,}", " ", softened)
    return softened.strip()


class PlannerAgent:
    def run(self, brief: ProductBrief) -> ResearchPlan:
        search_tags = set(CATEGORY_TAGS.get(brief.category, []))
        corpus = " ".join(
            [brief.product_brief, brief.target_market, *brief.concept_tags, *brief.differentiators, *brief.features]
        ).lower()
        for trigger, tags in FEATURE_TAG_MAP.items():
            if trigger in corpus:
                search_tags.update(tags)

        target_segments = self._derive_segments(brief.target_market, search_tags)
        key_assumptions = list(dict.fromkeys(brief.assumptions)) or [
            f"{brief.name} solves a frequent job strongly enough to beat incumbent behavior.",
            "The concept can justify its price band against obvious alternatives.",
            "The core differentiation is legible without a long explanation.",
        ]
        validation_questions = self._build_questions(search_tags)
        decision_lens = [
            "Frequency of the underlying job",
            "Clarity of differentiation versus alternatives",
            "Willingness to pay at the proposed price band",
            "Top adoption blockers and risk concentration",
            "Whether the concept deserves scarce prototype and supply-chain resources now",
        ]
        return ResearchPlan(
            key_assumptions=key_assumptions,
            validation_questions=validation_questions,
            target_segments=target_segments,
            search_tags=sorted(search_tags),
            decision_lens=decision_lens,
        )

    def _derive_segments(self, target_market: str, search_tags: set[str]) -> list[str]:
        market = target_market.lower()
        segments: list[str] = []
        if "commut" in market:
            segments.append("Urban Commuter")
        if "worker" in market or "professional" in market:
            segments.append("Hybrid Worker")
            segments.append("Knowledge Worker")
        if "run" in market or "fitness" in market:
            segments.append("Fitness Runner")
        if "student" in market:
            segments.append("Student")
        if "creator" in market:
            segments.append("Creator")
        if "gen z" in market or "trend" in market:
            segments.append("Trend-Seeking Student")
            segments.append("Social Sharer")
        if "privacy" in search_tags or "ai" in search_tags:
            segments.append("Privacy-Sensitive Professional")
        if "design" in search_tags:
            segments.append("Design-Led Upgrader")
        if "gimmick" in search_tags or "novelty" in search_tags:
            segments.append("Mainstream Pragmatist")
        return list(dict.fromkeys(segments))[:6] or ["Mainstream Pragmatist", "Design-Led Upgrader"]

    def _build_questions(self, search_tags: set[str]) -> list[str]:
        questions = [
            "Which user job is frequent enough to change current behavior?",
            "What proof would users need before considering a purchase?",
            "How strong is willingness to pay at the proposed price band?",
            "What existing alternative already solves the problem well enough?",
            "Which downstream design or prototype work would be wasted if this concept is still wrong?",
        ]
        if "privacy" in search_tags:
            questions.append("Do trust cues and consent mechanics make the concept socially acceptable?")
        if "gimmick" in search_tags or "novelty" in search_tags:
            questions.append("Does the concept create a lasting habit, or is it only a novelty spike?")
        if "open-ear" in search_tags:
            questions.append("Will users accept the bass trade-off for comfort and safety?")
        return questions[:6]


class EvidenceAgent:
    def __init__(self, connector: EvidenceConnector) -> None:
        self.connector = connector

    def run(self, brief: ProductBrief, plan: ResearchPlan) -> EvidenceBundle:
        items, notes = self.connector.collect(brief, plan)
        return EvidenceBundle(items=items, notes=notes)


class PersonaAgent:
    def run(self, brief: ProductBrief, plan: ResearchPlan, evidence_bundle: EvidenceBundle) -> list[Persona]:
        grouped: dict[str, list[EvidenceItem]] = defaultdict(list)
        for item in evidence_bundle.items:
            grouped[item.segment].append(item)

        personas: list[Persona] = []
        for segment, items in sorted(grouped.items(), key=lambda pair: self._segment_score(pair[1]), reverse=True):
            personas.append(self._build_persona(segment, items, brief, plan))

        while len(personas) < 5:
            fallback_name = plan.target_segments[len(personas) % len(plan.target_segments)]
            fallback_items = evidence_bundle.items[:4]
            personas.append(self._build_persona(fallback_name, fallback_items, brief, plan, fallback=True))

        personas.sort(key=lambda item: item.fit_score, reverse=True)
        return personas[:6]

    def _segment_score(self, items: list[EvidenceItem]) -> float:
        return round(sum(item.sentiment for item in items), 2)

    def _build_persona(
        self,
        segment: str,
        items: list[EvidenceItem],
        brief: ProductBrief,
        plan: ResearchPlan,
        fallback: bool = False,
    ) -> Persona:
        positive_items = [item for item in items if item.sentiment > 0]
        negative_items = [item for item in items if item.sentiment < 0]
        motivations = self._top_themes(positive_items, positive=True)
        objections = self._top_themes(negative_items, positive=False)
        if not motivations:
            motivations = [describe_theme(tag) for tag in brief.differentiators[:2] or brief.features[:2] or brief.concept_tags[:2]]
        if not objections:
            objections = ["Needs a stronger reason to switch from the incumbent."]

        fit_score = self._fit_score(positive_items, negative_items, segment, plan)
        name, budget = PERSONA_TEMPLATES.get(segment, (segment, "Mid"))
        if fallback:
            name = f"{name} (Panel Fill)"

        alternatives = list(dict.fromkeys([competitor for item in items for competitor in item.competitors]))[:3]
        if not alternatives:
            alternatives = brief.competitor_refs[:3] or ["Incumbent phone workflow"]

        context = self._build_context(segment, brief)
        evidence_ids = list(dict.fromkeys(item.id for item in items))[:4]
        return Persona(
            id=segment.lower().replace(" ", "-"),
            name=name,
            segment=segment,
            budget_profile=budget,
            context=context,
            motivations=motivations[:3],
            objections=objections[:3],
            alternatives=alternatives,
            evidence_ids=evidence_ids,
            fit_score=fit_score,
        )

    def _top_themes(self, items: list[EvidenceItem], positive: bool) -> list[str]:
        counter: Counter[str] = Counter()
        for item in items:
            themes = item.signals if positive else item.risks
            weight = abs(item.sentiment)
            for theme in themes:
                counter[describe_theme(theme)] += weight
        return [theme for theme, _ in counter.most_common(3)]

    def _fit_score(self, positive_items: list[EvidenceItem], negative_items: list[EvidenceItem], segment: str, plan: ResearchPlan) -> float:
        positive_score = sum(item.sentiment for item in positive_items)
        negative_score = sum(abs(item.sentiment) for item in negative_items)
        score = 0.5 + positive_score * 0.2 - negative_score * 0.12
        if segment in plan.target_segments:
            score += 0.05
        return round(clamp(score, 0.08, 0.92), 2)

    def _build_context(self, segment: str, brief: ProductBrief) -> str:
        if "Commuter" in segment:
            return f"Uses {brief.name} between public transit, walking, and short work blocks."
        if "Runner" in segment:
            return f"Needs {brief.name} to work outdoors while staying aware of traffic and surroundings."
        if "Creator" in segment:
            return f"Wants {brief.name} to capture ideas before they disappear."
        if "Student" in segment:
            return f"Would use {brief.name} while moving between classes, clubs, and commute gaps."
        if "Professional" in segment or "Worker" in segment:
            return f"Needs {brief.name} to fit into a meeting-heavy schedule without adding workflow friction."
        if "Sharer" in segment or "Trend" in segment:
            return f"Would try {brief.name} if it feels socially shareable and not embarrassing after week one."
        return f"Evaluates {brief.name} against current habits and the easiest available alternative."


class InterviewerAgent:
    QUESTIONS = [
        "What job would you hire this concept for?",
        "What feels compelling about it?",
        "What would stop you from buying?",
        "How does the proposed price feel?",
        "What would you do instead if this disappoints?",
    ]

    def run(self, brief: ProductBrief, personas: list[Persona]) -> list[InterviewTranscript]:
        transcripts: list[InterviewTranscript] = []
        low_price, high_price = parse_normalized_price_range(brief.price_range)
        price_anchor = high_price or low_price or 0

        for persona in personas:
            outcome = self._classify_outcome(persona)
            turns = [
                InterviewTurn(
                    question=self.QUESTIONS[0],
                    answer=f"I would hire it for {persona.context.lower()}",
                    evidence_ids=persona.evidence_ids,
                ),
                InterviewTurn(
                    question=self.QUESTIONS[1],
                    answer=f"The strongest hook is {', '.join(persona.motivations[:2])}.",
                    evidence_ids=persona.evidence_ids,
                ),
                InterviewTurn(
                    question=self.QUESTIONS[2],
                    answer=f"I would hesitate because of {', '.join(persona.objections[:2])}.",
                    evidence_ids=persona.evidence_ids,
                ),
                InterviewTurn(
                    question=self.QUESTIONS[3],
                    answer=self._price_answer(persona, price_anchor, brief.price_range),
                    evidence_ids=persona.evidence_ids,
                ),
                InterviewTurn(
                    question=self.QUESTIONS[4],
                    answer=f"I would fall back to {', '.join(persona.alternatives[:2])}.",
                    evidence_ids=persona.evidence_ids,
                ),
            ]
            transcripts.append(
                InterviewTranscript(
                    persona_name=persona.name,
                    persona_segment=persona.segment,
                    outcome=outcome,
                    turns=turns,
                )
            )
        return transcripts

    def _classify_outcome(self, persona: Persona) -> str:
        if persona.fit_score >= 0.7:
            return "positive"
        if persona.fit_score >= 0.45:
            return "mixed"
        return "negative"

    def _price_answer(self, persona: Persona, price_anchor: float, price_range: str) -> str:
        if persona.budget_profile == "Value" and price_anchor > 99:
            return f"{price_range} feels too high unless the utility becomes immediately obvious."
        if persona.budget_profile == "Mid" and price_anchor > 179:
            return f"{price_range} is acceptable only if it clearly beats the default alternative."
        if persona.budget_profile == "Premium":
            return f"{price_range} is acceptable if the execution feels polished and the value is durable."
        return f"{price_range} needs a stronger value story."


class AnalystAgent:
    def __init__(self, llm_helper: PipelineLlmHelper | None = None) -> None:
        self.llm_helper = llm_helper

    def run(
        self,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        interviews: list[InterviewTranscript],
    ) -> AnalysisResult:
        baseline = self._baseline_analysis(evidence_bundle, personas)
        if not self.llm_helper or not evidence_bundle.items:
            return baseline
        try:
            payload = self.llm_helper.generate_analysis(
                brief=brief,
                plan=plan,
                evidence_bundle=evidence_bundle,
                personas=personas,
                interviews=interviews,
                baseline=baseline,
            )
        except Exception:
            return baseline
        return self._merge_llm_analysis(payload, evidence_bundle, personas, baseline)

    def _baseline_analysis(self, evidence_bundle: EvidenceBundle, personas: list[Persona]) -> AnalysisResult:
        positive_counter: Counter[str] = Counter()
        negative_counter: Counter[str] = Counter()
        evidence_lookup: dict[str, list[str]] = defaultdict(list)
        persona_lookup: dict[str, set[str]] = defaultdict(set)

        for item in evidence_bundle.items:
            if item.sentiment > 0:
                for signal in item.signals:
                    theme = describe_theme(signal)
                    positive_counter[theme] += abs(item.sentiment)
                    evidence_lookup[theme].append(item.id)
            elif item.sentiment < 0:
                for risk in item.risks:
                    theme = describe_theme(risk)
                    negative_counter[theme] += abs(item.sentiment)
                    evidence_lookup[theme].append(item.id)

        for persona in personas:
            for theme in persona.motivations:
                persona_lookup[theme].add(persona.name)
            for theme in persona.objections:
                persona_lookup[theme].add(persona.name)

        top_insights = [
            Insight(
                title=theme,
                summary=f"{', '.join(sorted(persona_lookup.get(theme, set()))[:2]) or 'Multiple panelists'} consistently tied {theme.lower()} to purchase intent.",
                kind="need",
                strength=round(score, 2),
                evidence_ids=list(dict.fromkeys(evidence_lookup[theme]))[:3],
                persona_names=sorted(persona_lookup.get(theme, set()))[:3],
            )
            for theme, score in positive_counter.most_common(3)
        ]

        top_objections = [
            Insight(
                title=theme,
                summary=f"Panelists flagged {theme.lower()} as a likely adoption blocker.",
                kind="objection",
                strength=round(score, 2),
                evidence_ids=list(dict.fromkeys(evidence_lookup[theme]))[:3],
                persona_names=sorted(persona_lookup.get(theme, set()))[:3],
            )
            for theme, score in negative_counter.most_common(3)
        ]

        target_segments = [
            persona.segment
            for persona in sorted(personas, key=lambda item: item.fit_score, reverse=True)
            if persona.fit_score >= 0.45
        ][:3]
        if not target_segments:
            target_segments = [persona.segment for persona in sorted(personas, key=lambda item: item.fit_score, reverse=True)[:3]]

        return AnalysisResult(
            top_insights=top_insights,
            top_objections=top_objections,
            target_segments=target_segments,
            demand_score=round(sum(item.strength for item in top_insights), 2),
            risk_score=round(sum(item.strength for item in top_objections), 2),
            average_fit_score=round(statistics.fmean(persona.fit_score for persona in personas), 2) if personas else 0.0,
        )

    def _merge_llm_analysis(
        self,
        payload: dict[str, object] | None,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        baseline: AnalysisResult,
    ) -> AnalysisResult:
        if not isinstance(payload, dict):
            return baseline

        insights = self._build_llm_insights(
            payload.get("top_insights"),
            evidence_bundle,
            personas,
            kind="need",
            fallback=baseline.top_insights,
        )
        objections = self._build_llm_insights(
            payload.get("top_objections"),
            evidence_bundle,
            personas,
            kind="objection",
            fallback=baseline.top_objections,
        )
        raw_target_segments = payload.get("target_segments", [])
        valid_segments = {persona.segment for persona in personas}
        target_segments = [
            str(segment).strip()
            for segment in raw_target_segments
            if isinstance(segment, str) and str(segment).strip() in valid_segments
        ][:3] if isinstance(raw_target_segments, list) else []
        if not target_segments:
            target_segments = baseline.target_segments

        return AnalysisResult(
            top_insights=insights,
            top_objections=objections,
            target_segments=target_segments,
            demand_score=round(sum(item.strength for item in insights), 2),
            risk_score=round(sum(item.strength for item in objections), 2),
            average_fit_score=baseline.average_fit_score,
        )

    def _build_llm_insights(
        self,
        entries: object,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        *,
        kind: str,
        fallback: list[Insight],
    ) -> list[Insight]:
        if not isinstance(entries, list):
            return fallback
        lookup = {item.id: item for item in evidence_bundle.items}
        insights: list[Insight] = []
        for entry in entries[:3]:
            if not isinstance(entry, dict):
                continue
            title = str(entry.get("title", "")).strip()
            summary = str(entry.get("summary", "")).strip()
            evidence_ids = [
                str(item).strip()
                for item in entry.get("evidence_ids", [])
                if isinstance(item, str) and str(item).strip() in lookup
            ][:3]
            if not title or not summary or not evidence_ids:
                continue
            persona_names = sorted(
                {
                    persona.name
                    for persona in personas
                    if set(evidence_ids).intersection(persona.evidence_ids)
                }
            )[:3]
            strength = round(sum(abs(lookup[evidence_id].sentiment) for evidence_id in evidence_ids), 2)
            if strength <= 0:
                strength = 0.2
            insights.append(
                Insight(
                    title=title,
                    summary=summary,
                    kind=kind,
                    strength=strength,
                    evidence_ids=evidence_ids,
                    persona_names=persona_names,
                )
            )
        return insights or fallback


class CriticAgent:
    def __init__(self, llm_helper: PipelineLlmHelper | None = None) -> None:
        self.llm_helper = llm_helper

    def run(
        self,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
    ) -> list[Critique]:
        critiques = self._baseline_critiques(brief, plan, evidence_bundle, analysis)
        if not self.llm_helper or not evidence_bundle.items:
            return critiques
        try:
            payload = self.llm_helper.generate_critiques(
                brief=brief,
                plan=plan,
                evidence_bundle=evidence_bundle,
                personas=personas,
                analysis=analysis,
                baseline=critiques,
            )
        except Exception:
            return critiques
        return self._merge_llm_critiques(payload, evidence_bundle, critiques)

    def _baseline_critiques(
        self,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        analysis: AnalysisResult,
    ) -> list[Critique]:
        critiques: list[Critique] = []
        segment_counter = Counter(item.segment for item in evidence_bundle.items)
        if evidence_bundle.notes:
            critiques.append(
                Critique(
                    title="Shallow Evidence Coverage",
                    summary=evidence_bundle.notes[0],
                    severity="medium",
                    evidence_ids=[item.id for item in evidence_bundle.items[:3]],
                )
            )

        if segment_counter:
            dominant_segment, dominant_count = segment_counter.most_common(1)[0]
            if dominant_count / max(1, len(evidence_bundle.items)) > 0.45:
                critiques.append(
                    Critique(
                        title="Segment Skew",
                        summary=f"Evidence is skewed toward {dominant_segment}, so mainstream demand may be overstated.",
                        severity="medium",
                        evidence_ids=[item.id for item in evidence_bundle.items if item.segment == dominant_segment][:3],
                    )
                )

        if "privacy" in plan.search_tags and not any(
            "visible recording cue improves trust" in item.signals or "clear AI state reduces trust friction" in item.signals
            for item in evidence_bundle.items
        ):
            critiques.append(
                Critique(
                    title="Trust Mitigation Gap",
                    summary="Privacy shows up as a gating variable, and pushing this concept into prototype too early would risk learning social acceptability too late.",
                    severity="high",
                    evidence_ids=[item.id for item in evidence_bundle.items if any("privacy" in risk for risk in item.risks)][:3],
                )
            )

        price_low, price_high = parse_normalized_price_range(brief.price_range)
        price_risk_threshold = 59 if brief.category == "accessory" else 149
        if price_high and price_high > price_risk_threshold and any(
            "price ceiling around 149" in item.risks or "phone accessories above 59 face steep resistance" in item.risks
            for item in evidence_bundle.items
        ):
            critiques.append(
                Critique(
                    title="Price Risk",
                    summary="The current price band sits above the comfort zone suggested by budget-sensitive signals, so prototype and sourcing work could outrun willingness to pay.",
                    severity="high" if brief.category == "accessory" else "medium",
                    evidence_ids=[
                        item.id
                        for item in evidence_bundle.items
                        if "price ceiling around 149" in item.risks
                        or "phone accessories above 59 face steep resistance" in item.risks
                    ][:3],
                )
            )

        if any("unclear daily job-to-be-done" in item.risks or "novelty fades fast" in item.risks for item in evidence_bundle.items):
            critiques.append(
                Critique(
                    title="Novelty Risk",
                    summary="The concept still reads as novelty-led rather than habit-led for too many personas, which is exactly the kind of mistake to stop before design and tooling expand.",
                    severity="high",
                    evidence_ids=[
                        item.id
                        for item in evidence_bundle.items
                        if "unclear daily job-to-be-done" in item.risks or "novelty fades fast" in item.risks
                    ][:3],
                )
            )

        return critiques

    def _merge_llm_critiques(
        self,
        payload: dict[str, object] | None,
        evidence_bundle: EvidenceBundle,
        baseline: list[Critique],
    ) -> list[Critique]:
        if not isinstance(payload, dict):
            return baseline
        entries = payload.get("critiques")
        if not isinstance(entries, list):
            return baseline

        lookup = {item.id for item in evidence_bundle.items}
        seen_titles = {critique.title.lower() for critique in baseline}
        merged = list(baseline)
        for entry in entries[:3]:
            if not isinstance(entry, dict):
                continue
            title = str(entry.get("title", "")).strip()
            summary = soften_speculative_specificity(str(entry.get("summary", "")).strip())
            severity = self._normalize_severity(str(entry.get("severity", "medium")).strip().lower())
            evidence_ids = [
                str(item).strip()
                for item in entry.get("evidence_ids", [])
                if isinstance(item, str) and str(item).strip() in lookup
            ][:3]
            if (
                not title
                or not summary
                or not evidence_ids
                or title.lower() in seen_titles
                or not self._critique_is_grounded(title, summary, evidence_ids, evidence_bundle)
            ):
                continue
            merged.append(
                Critique(
                    title=title,
                    summary=summary,
                    severity="medium" if severity == "high" else severity,
                    evidence_ids=evidence_ids,
                    advisory=True,
                )
            )
            seen_titles.add(title.lower())
        return merged

    def _normalize_severity(self, value: str) -> str:
        return value if value in {"low", "medium", "high"} else "medium"

    def _critique_is_grounded(
        self,
        title: str,
        summary: str,
        evidence_ids: list[str],
        evidence_bundle: EvidenceBundle,
    ) -> bool:
        lookup = {item.id: item for item in evidence_bundle.items}
        critique_tokens = tokenize(f"{title} {summary}")
        if not critique_tokens:
            return False
        evidence_tokens = set()
        for evidence_id in evidence_ids:
            item = lookup.get(evidence_id)
            if item is None:
                continue
            evidence_tokens |= tokenize(item.title)
            evidence_tokens |= tokenize(item.summary)
            evidence_tokens |= tokenize(" ".join(item.signals))
            evidence_tokens |= tokenize(" ".join(item.risks))
            evidence_tokens |= tokenize(" ".join(item.tags))
        overlap = critique_tokens.intersection(evidence_tokens)
        return len(overlap) >= 2


class ReporterAgent:
    def __init__(self, llm_helper: PipelineLlmHelper | None = None) -> None:
        self.llm_helper = llm_helper

    def run(
        self,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        critiques: list[Critique],
    ) -> DecisionMemo:
        support_score = analysis.demand_score
        objection_score = analysis.risk_score
        average_fit = analysis.average_fit_score
        support_signal = self._normalize_signal_score(support_score)
        objection_signal = self._normalize_signal_score(objection_score)
        non_advisory_critiques = [item for item in critiques if not item.advisory]
        high_risk_count = sum(1 for item in non_advisory_critiques if item.severity == "high")
        medium_risk_count = sum(1 for item in non_advisory_critiques if item.severity == "medium")
        penalty = sum(
            {"high": 5.0, "medium": 3.0, "low": 1.5}.get(item.severity, 2.0)
            for item in non_advisory_critiques
        )

        opportunity_raw = 47 + support_signal * 10 + (average_fit - 0.5) * 35 - objection_signal * 2.5
        opportunity_score = round(clamp(opportunity_raw, 0.0, 100.0), 1)
        gate_raw = (
            53
            + support_signal * 9
            + (average_fit - 0.5) * 35
            - objection_signal * 4.5
            - penalty * 1.2
            - high_risk_count * 8
            - medium_risk_count * 4
        )
        gate_raw = clamp(gate_raw, 0.0, 100.0)
        decision = self._pick_decision(gate_raw, critiques)
        gate_score = self._calibrate_gate_score(gate_raw, decision)
        investment_score = gate_score
        confidence = self._confidence(evidence_bundle, critiques)
        downstream_cost_exposure = self._downstream_cost_exposure(brief)
        evidence_trace = self._build_trace(evidence_bundle, analysis, critiques)
        next_steps = self._next_steps(decision, analysis)
        recommended_next_gate = self._recommended_next_gate(decision, brief)
        upstream_risk_flags = self._upstream_risk_flags(analysis, critiques)
        avoidable_waste = self._avoidable_waste(decision, brief, upstream_risk_flags, downstream_cost_exposure)
        rationale = self._rationale(decision, analysis)
        roi_summary = self._roi_summary(
            decision,
            brief,
            gate_score,
            opportunity_score,
            downstream_cost_exposure,
            avoidable_waste,
        )
        evidence_findings = self._evidence_findings(analysis, critiques)
        inference_notes = self._inference_notes(
            brief,
            decision,
            analysis,
            critiques,
            downstream_cost_exposure,
            avoidable_waste,
        )

        memo = DecisionMemo(
            product_name=brief.name,
            decision=decision,
            confidence=confidence,
            opportunity_score=opportunity_score,
            gate_score=gate_score,
            investment_score=investment_score,
            demand_score=analysis.demand_score,
            risk_score=analysis.risk_score,
            downstream_cost_exposure=downstream_cost_exposure,
            recommended_next_gate=recommended_next_gate,
            rationale=rationale,
            roi_summary=roi_summary,
            evidence_findings=evidence_findings,
            inference_notes=inference_notes,
            avoidable_waste=avoidable_waste,
            upstream_risk_flags=upstream_risk_flags,
            top_insights=analysis.top_insights,
            top_objections=analysis.top_objections,
            target_segments=analysis.target_segments,
            evidence_trace=evidence_trace,
            next_validation_steps=next_steps,
            red_team_notes=critiques,
            validation_questions=plan.validation_questions,
        )
        if not self.llm_helper:
            return memo
        try:
            payload = self.llm_helper.generate_report(
                brief=brief,
                plan=plan,
                evidence_bundle=evidence_bundle,
                personas=personas,
                analysis=analysis,
                critiques=critiques,
                baseline=memo,
            )
        except Exception:
            return memo
        return self._merge_llm_report(payload, memo)

    def _merge_llm_report(self, payload: dict[str, object] | None, memo: DecisionMemo) -> DecisionMemo:
        if not isinstance(payload, dict):
            return memo

        rationale = soften_speculative_specificity(str(payload.get("rationale", "")).strip())
        roi_summary = soften_speculative_specificity(str(payload.get("roi_summary", "")).strip())
        raw_evidence_findings = payload.get("evidence_findings", [])
        evidence_findings = [
            str(item).strip()
            for item in raw_evidence_findings
            if isinstance(item, str) and str(item).strip()
        ][:4] if isinstance(raw_evidence_findings, list) else []
        raw_inference_notes = payload.get("inference_notes", [])
        inference_notes = [
            self._normalize_inference_note(soften_speculative_specificity(str(item).strip()))
            for item in raw_inference_notes
            if isinstance(item, str) and str(item).strip()
        ][:4] if isinstance(raw_inference_notes, list) else []
        raw_next_steps = payload.get("next_validation_steps", [])
        next_steps = [
            str(item).strip()
            for item in raw_next_steps
            if isinstance(item, str) and str(item).strip()
        ][:3] if isinstance(raw_next_steps, list) else []
        raw_risk_flags = payload.get("upstream_risk_flags", [])
        risk_flags = [
            str(item).strip()
            for item in raw_risk_flags
            if isinstance(item, str) and str(item).strip()
        ][:4] if isinstance(raw_risk_flags, list) else []

        if rationale:
            memo.rationale = rationale
        if roi_summary:
            memo.roi_summary = roi_summary
        if evidence_findings:
            memo.evidence_findings = evidence_findings
        if inference_notes:
            memo.inference_notes = inference_notes
        if next_steps:
            memo.next_validation_steps = next_steps
        if risk_flags:
            advisory_titles = {item.title for item in memo.red_team_notes if item.advisory}
            labeled_flags = [
                self._label_advisory_flag(flag, advisory_titles)
                for flag in (risk_flags + memo.upstream_risk_flags)
            ]
            merged_flags = self._dedupe_flag_list(labeled_flags)
            memo.upstream_risk_flags = merged_flags[:4]
        return memo

    def _evidence_findings(self, analysis: AnalysisResult, critiques: list[Critique]) -> list[str]:
        findings: list[str] = []
        if analysis.top_insights:
            insight = analysis.top_insights[0]
            persona_names = list(dict.fromkeys(insight.persona_names))
            if persona_names:
                findings.append(
                    f"The strongest evidence-backed demand signal is {insight.title.lower()}, led by {', '.join(persona_names[:2])}."
                )
            else:
                findings.append(f"The strongest evidence-backed demand signal is {insight.title.lower()}.")
        if analysis.top_objections:
            objection = analysis.top_objections[0]
            findings.append(f"The clearest evidence-backed blocker is {objection.title.lower()}.")
        hard_critique = next((item for item in critiques if not item.advisory and item.title != "Shallow Evidence Coverage"), None)
        if hard_critique:
            findings.append(hard_critique.summary)
        return findings[:3]

    def _inference_notes(
        self,
        brief: ProductBrief,
        decision: str,
        analysis: AnalysisResult,
        critiques: list[Critique],
        downstream_cost_exposure: str,
        avoidable_waste: list[str],
    ) -> list[str]:
        notes: list[str] = []
        exposure_label = downstream_cost_exposure.split(" ", 1)[0]
        if decision != "go":
            notes.append(
                f"Scenario estimate: because downstream cost exposure is {exposure_label}, missing the current blocker now could waste meaningful prototype and supplier bandwidth."
            )
        if brief.category in {"audio", "wearable"} and analysis.top_objections:
            notes.append(
                "Scenario estimate: if the top objection survives into EVT, social acceptability and price justification will likely fail together rather than independently."
            )
        for critique in critiques:
            if critique.advisory:
                notes.append(f"Advisory hypothesis: {critique.summary}")
        if avoidable_waste:
            notes.append(f"Scenario estimate: the main ROI upside of this gate is that it can prevent avoidable waste such as {avoidable_waste[0].lower()}")
        return list(dict.fromkeys(notes))[:4]

    def _normalize_inference_note(self, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            return normalized

        prefix_hints: list[str] = []
        pattern = re.compile(r"^(scenario estimate|advisory hypothesis|情景推演|推演假设)\s*[：:]\s*", re.IGNORECASE)
        while True:
            match = pattern.match(normalized)
            if not match:
                break
            prefix_hints.append(match.group(1).lower())
            normalized = normalized[match.end():].strip()

        if not normalized:
            return normalized

        if any(hint in {"scenario estimate", "情景推演"} for hint in prefix_hints):
            return f"Scenario estimate: {normalized}"
        if any(hint in {"advisory hypothesis", "推演假设"} for hint in prefix_hints):
            return f"Advisory hypothesis: {normalized}"
        if any(char.isdigit() for char in normalized):
            return f"Scenario estimate: {normalized}"
        return f"Advisory hypothesis: {normalized}"

    def _label_advisory_flag(self, flag: str, advisory_titles: set[str]) -> str:
        raw = flag.strip()
        if not raw:
            return raw
        advisory_lookup = {title.lower(): title for title in advisory_titles}
        normalized = raw.removeprefix("[Advisory] ").strip()
        canonical = advisory_lookup.get(normalized.lower())
        if canonical:
            return f"[Advisory] {canonical}"
        return raw

    def _dedupe_flag_list(self, flags: list[str]) -> list[str]:
        ordered: list[str] = []
        seen: set[str] = set()
        for flag in flags:
            key = flag.removeprefix("[Advisory] ").strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            ordered.append(flag)
        return ordered

    def _pick_decision(self, score: float, critiques: list[Critique]) -> str:
        high_risks = sum(1 for item in critiques if item.severity == "high" and not item.advisory)
        if score >= 68 and high_risks == 0:
            return "go"
        if score <= 42 or high_risks >= 2:
            return "no-go"
        return "revise"

    def _normalize_signal_score(self, raw_score: float) -> float:
        if raw_score <= 0:
            return 0.0
        return round(math.sqrt(raw_score) * 1.4, 2)

    def _calibrate_gate_score(self, raw_score: float, decision: str) -> float:
        if decision == "go":
            return round(clamp(raw_score, 68.0, 100.0), 1)
        if decision == "revise":
            return round(clamp(raw_score, 40.0, 67.9), 1)
        return round(clamp(raw_score, 0.0, 39.9), 1)

    def _confidence(self, evidence_bundle: EvidenceBundle, critiques: list[Critique]) -> float:
        base = 0.32
        base += len(evidence_bundle.items) * 0.02
        base += len({item.segment for item in evidence_bundle.items}) * 0.03
        base -= len([item for item in critiques if not item.advisory]) * 0.025
        return round(clamp(base, 0.32, 0.86), 2)

    def _build_trace(
        self,
        evidence_bundle: EvidenceBundle,
        analysis: AnalysisResult,
        critiques: list[Critique],
    ) -> list[dict[str, str | list[str] | float]]:
        used_ids = []
        for entry in analysis.top_insights + analysis.top_objections:
            used_ids.extend(entry.evidence_ids)
        for critique in critiques:
            used_ids.extend(critique.evidence_ids)

        trace: list[dict[str, str | list[str] | float]] = []
        lookup = {item.id: item for item in evidence_bundle.items}
        for evidence_id in list(dict.fromkeys(used_ids))[:10]:
            item = lookup.get(evidence_id)
            if item is None:
                continue
            trace.append(
                {
                    "id": item.id,
                    "title": item.title,
                    "source_type": item.source_type,
                    "source_name": item.source_name,
                    "segment": item.segment,
                    "sentiment": item.sentiment,
                    "summary": item.summary,
                    "signals": item.signals,
                    "risks": item.risks,
                    "platform": item.metadata.get("platform"),
                }
            )
        return trace

    def _next_steps(self, decision: str, analysis: AnalysisResult) -> list[str]:
        objection_titles = [item.title.lower() for item in analysis.top_objections]
        steps = []
        if "privacy" in " ".join(objection_titles):
            steps.append("Prototype explicit recording indicators, local-only mode, and mute affordances before another validation round.")
        if "price" in " ".join(objection_titles):
            steps.append("Run a fake-door price test across two narrower price bands instead of assuming premium willingness.")
        if decision == "go":
            steps.append("Interview 5 real target users in the top two segments to confirm the highest-value job and switching trigger.")
            steps.append("Build a single-feature prototype that stress-tests the top objection without adding new scope.")
        elif decision == "revise":
            steps.append("Narrow the concept to the top target segment and remove the least-defensible feature before the next run.")
            steps.append("Validate one revised positioning statement and one stripped-down prototype with real users.")
        else:
            steps.append("Kill the weakest novelty layer and rewrite the concept around one repeatable job-to-be-done.")
            steps.append("Only revisit the space if you can produce strong evidence of weekly usage frequency.")
        return steps[:3] or ["Replace fixture evidence with live MCP-connected public signals and rerun the study."]

    def _rationale(self, decision: str, analysis: AnalysisResult) -> str:
        insight = analysis.top_insights[0].title if analysis.top_insights else "unclear demand"
        objection = analysis.top_objections[0].title if analysis.top_objections else "execution risk"
        if decision == "go":
            return f"Evidence-backed demand is strongest around {insight.lower()}, and no red-team finding currently outweighs it enough to block a focused prototype gate."
        if decision == "revise":
            return f"The opportunity is real, but {objection.lower()} still blocks conviction enough to release broader prototype and sourcing work."
        return f"The current concept is not investable because {objection.lower()} dominates the strongest demand signal, so downstream build work should stay blocked."

    def _prototype_cost_level(self, brief: ProductBrief) -> str:
        inferred_default = "medium"
        tags = {tag.lower() for tag in brief.concept_tags}
        if brief.category in {"audio", "wearable"}:
            inferred_default = "high"
        elif brief.category == "accessory" and tags.isdisjoint({"refill", "scent", "ai"}):
            inferred_default = "low"
        return normalize_level(brief.prototype_cost_level, inferred_default)

    def _supply_chain_complexity(self, brief: ProductBrief) -> str:
        inferred_default = "medium"
        tags = {tag.lower() for tag in brief.concept_tags}
        if brief.category in {"audio", "wearable"}:
            inferred_default = "high"
        elif brief.category == "accessory" and {"refill", "scent"}.intersection(tags):
            inferred_default = "high"
        return normalize_level(brief.supply_chain_complexity, inferred_default)

    def _downstream_cost_exposure(self, brief: ProductBrief) -> str:
        prototype_level = self._prototype_cost_level(brief)
        supply_level = self._supply_chain_complexity(brief)
        price_low, price_high = parse_normalized_price_range(brief.price_range)
        level_weights = {"low": 1.0, "medium": 1.5, "high": 2.0}
        score = (level_weights[prototype_level] + level_weights[supply_level]) * 20
        if brief.category in {"audio", "wearable"}:
            score += 15
        if price_high and price_high >= 149:
            score += 5
        if brief.validation_cycle and any(token in brief.validation_cycle.lower() for token in ("evt", "dvt", "pilot")):
            score += 5
        if score >= 90:
            return "high - a wrong call would quickly consume industrial design, prototype, and supplier bandwidth."
        if score >= 70:
            return "medium - the concept would still absorb meaningful prototype and cross-functional validation time."
        return "low - the main waste is concept and creative effort, not heavy downstream hardware commitment."

    def _recommended_next_gate(self, decision: str, brief: ProductBrief) -> str:
        cycle = brief.validation_cycle or "prototype scoping"
        if decision == "go":
            return f"Advance to a narrow {cycle} brief with explicit guardrails."
        if decision == "revise":
            return "Stay at concept gate, revise the brief, and rerun before releasing more resources."
        return "Kill at concept gate and keep design, prototype, and supplier work blocked."

    def _upstream_risk_flags(self, analysis: AnalysisResult, critiques: list[Critique]) -> list[str]:
        flags: list[str] = []
        advisory_titles = {item.title for item in critiques if item.advisory}
        for critique in critiques:
            if not critique.advisory:
                flags.append(critique.title)
        for critique in critiques:
            if critique.advisory and critique.title not in flags:
                flags.append(self._label_advisory_flag(critique.title, advisory_titles))
        for objection in analysis.top_objections:
            if objection.title not in {flag.removeprefix("[Advisory] ").strip() for flag in flags}:
                flags.append(objection.title)
        return flags[:4]

    def _avoidable_waste(
        self,
        decision: str,
        brief: ProductBrief,
        upstream_risk_flags: list[str],
        downstream_cost_exposure: str,
    ) -> list[str]:
        flags_text = " ".join(flag.lower() for flag in upstream_risk_flags)
        waste = []
        if decision == "go":
            waste.append("Keeps the next spend constrained to one narrow prototype brief instead of opening multiple hardware bets at once.")
        elif downstream_cost_exposure.startswith("high"):
            waste.append("Blocks industrial design, EVT-style prototype work, and supplier scoping until the core job is proven.")
        elif downstream_cost_exposure.startswith("medium"):
            waste.append("Prevents another prototype loop before the concept earns stronger demand and pricing evidence.")
        else:
            waste.append("Avoids spending brand, creative, and concept time on a weak product story.")

        if "privacy" in flags_text or "trust" in flags_text:
            waste.append("Avoids hardening hardware behavior around trust-sensitive capture before consent and visibility mechanics are validated.")
        if "price" in flags_text:
            waste.append("Avoids building toward a cost structure that the target segment may never fund.")
        if "novelty" in flags_text or "job-to-be-done" in flags_text or "phone already good enough" in flags_text:
            waste.append("Avoids carrying a demo-worthy novelty into a full hardware program before repeat usage is proven.")

        return waste[:3]

    def _roi_summary(
        self,
        decision: str,
        brief: ProductBrief,
        gate_score: float,
        opportunity_score: float,
        downstream_cost_exposure: str,
        avoidable_waste: list[str],
    ) -> str:
        cycle = brief.validation_cycle or "prototype work"
        exposure_label = downstream_cost_exposure.split(" ", 1)[0]
        if decision == "go":
            return (
                f"This concept clears the current gate with a gate score of {gate_score} and an opportunity score of {opportunity_score}. "
                f"The ROI is faster prioritization: the team can move from multi-week concept debate into a narrow {cycle} brief without opening extra scope."
            )
        if decision == "revise":
            return (
                f"This run creates ROI by blocking premature spend. The opportunity score still shows something worth learning, "
                f"but with {exposure_label} downstream cost exposure the team should fix the gating risk now instead of learning the same lesson after another prototype cycle."
            )
        return (
            f"This run creates ROI by killing the concept upstream. Even if some upside remains in the opportunity score, "
            f"with {exposure_label} downstream cost exposure the current gate score says not to unlock more resources. "
            f"The team avoids pushing a low-conviction idea into design, prototype, or supplier work. Top avoided waste: {avoidable_waste[0].lower()}"
        )
