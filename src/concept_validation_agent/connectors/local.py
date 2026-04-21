from __future__ import annotations

from collections.abc import Iterable

from ..evidence import rank_and_mix_evidence
from ..models import EvidenceItem, ProductBrief, ResearchPlan


class LocalEvidenceConnector:
    def __init__(self, evidence_items: Iterable[EvidenceItem]) -> None:
        self._items = list(evidence_items)

    def collect(
        self,
        brief: ProductBrief,
        plan: ResearchPlan,
        limit: int = 12,
    ) -> tuple[list[EvidenceItem], list[str]]:
        return rank_and_mix_evidence(self._items, brief, plan, limit)
