from __future__ import annotations

from typing import Protocol

from ..models import EvidenceItem, ProductBrief, ResearchPlan


class EvidenceConnector(Protocol):
    def collect(
        self,
        brief: ProductBrief,
        plan: ResearchPlan,
        limit: int = 12,
    ) -> tuple[list[EvidenceItem], list[str]]:
        ...
