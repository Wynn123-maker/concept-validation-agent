from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol

from ..evidence import rank_and_mix_evidence
from ..evidence_mapping import McpEvidenceMapper
from ..models import EvidenceItem, ProductBrief, ResearchPlan, RetrievedDocument
from .cache import DocumentCache


class McpSearchClient(Protocol):
    def search(self, query: str, limit: int = 10) -> list[RetrievedDocument]:
        ...


class BridgeMcpSearchClient:
    def __init__(
        self,
        command: Sequence[str],
        timeout_seconds: float = 20.0,
        *,
        source_profile: str = "mixed",
        market_locale: str = "zh-CN",
        source_mix: Sequence[str] | None = None,
        request_metadata: dict[str, Any] | None = None,
    ) -> None:
        self.command = list(command)
        self.timeout_seconds = timeout_seconds
        self.source_profile = source_profile
        self.market_locale = market_locale
        self.source_mix = list(source_mix or [])
        self.request_metadata = dict(request_metadata or {})

    def search(self, query: str, limit: int = 10) -> list[RetrievedDocument]:
        payload = json.dumps(
            {
                "query": query,
                "limit": limit,
                "source_profile": self.source_profile,
                "market_locale": self.market_locale,
                "source_mix": self.source_mix,
                "metadata": self.request_metadata,
            },
            ensure_ascii=False,
        )
        completed = subprocess.run(
            self.command,
            input=payload,
            text=True,
            capture_output=True,
            check=True,
            timeout=self.timeout_seconds,
        )
        raw = json.loads(completed.stdout)
        results = raw.get("results", raw) if isinstance(raw, dict) else raw
        return [RetrievedDocument.from_dict(item) for item in results]


class McpEvidenceConnector:
    def __init__(
        self,
        client: McpSearchClient,
        mapper: McpEvidenceMapper,
        cache_dir: str | Path | None = None,
        live_refresh: bool = False,
        source_profile: str = "mixed",
        per_query_limit: int = 6,
        market_locale: str = "zh-CN",
        source_mix: Sequence[str] | None = None,
    ) -> None:
        self.client = client
        self.mapper = mapper
        self.cache = DocumentCache(cache_dir) if cache_dir else None
        self.live_refresh = live_refresh
        self.source_profile = source_profile
        self.per_query_limit = per_query_limit
        self.market_locale = market_locale
        self.source_mix = tuple(source_mix or ())

    def collect(
        self,
        brief: ProductBrief,
        plan: ResearchPlan,
        limit: int = 12,
    ) -> tuple[list[EvidenceItem], list[str]]:
        queries = self._build_queries(brief, plan)
        documents = self._retrieve_documents(queries)
        evidence_items = self.mapper.map_documents(documents, brief, plan)
        selected, notes = rank_and_mix_evidence(evidence_items, brief, plan, limit)
        if not documents:
            notes = ["No MCP evidence was returned for this concept."] + notes
        return selected, notes

    def _build_queries(self, brief: ProductBrief, plan: ResearchPlan) -> list[str]:
        locale = self.market_locale.lower()
        if locale.startswith("zh"):
            return self._build_zh_queries(brief, plan)
        return self._build_en_queries(brief, plan)

    def _build_zh_queries(self, brief: ProductBrief, plan: ResearchPlan) -> list[str]:
        competitors = "、".join(brief.competitor_refs[:2]) if brief.competitor_refs else "同价位替代品"
        core_tags = " ".join(plan.search_tags[:4])
        source_mix = {item.lower() for item in self.source_mix}
        queries = [
            f"{brief.name} {core_tags} 值不值得买 优点 缺点",
            f"{brief.name} 和 {competitors} 对比 平替 替代方案",
            f"{brief.name} {brief.price_range} 太贵 不值 价格接受度",
            f"{brief.name} 真实体验 吐槽 风险 吃灰",
        ]

        if self.source_profile in {"mixed", "community", "china-consumer"} or "xiaohongshu" in source_mix:
            queries.append(f"{brief.name} 小红书 颜值 通勤 场景 种草")
        if self.source_profile in {"mixed", "reviews", "china-consumer"} or "bilibili" in source_mix:
            queries.append(f"{brief.name} B站 评测 对比 缺点 体验")
        if self.source_profile in {"mixed", "commerce", "china-consumer"} or {"jd", "tmall", "smzdm"}.intersection(source_mix):
            queries.append(f"{brief.name} 京东 评论 做工 退货 售后")
        if "biggo" in source_mix or self.source_profile == "commerce":
            queries.append(f"{brief.name} 价格 历史价格 参数 对比")

        if brief.category == "wearable":
            queries.append(f"{brief.name} 录音 隐私 社交接受度 手机备忘录替代")
        if brief.category == "audio":
            queries.append(f"{brief.name} 漏音 低音 舒适度 通话 通勤")
        if brief.category == "accessory":
            queries.append(f"{brief.name} 智商税 新鲜感 复购 吃灰")

        return list(dict.fromkeys(query.strip() for query in queries if query.strip()))

    def _build_en_queries(self, brief: ProductBrief, plan: ResearchPlan) -> list[str]:
        competitors = ", ".join(brief.competitor_refs[:2]) if brief.competitor_refs else "default alternatives"
        core_tags = " ".join(plan.search_tags[:4])
        queries = [
            f"{brief.name} {core_tags} user pain points frequent job",
            f"{brief.name} versus {competitors} alternatives switching complaints",
            f"{brief.name} {brief.price_range} worth it price resistance",
            f"{brief.name} real user feedback failure points",
        ]
        if brief.category == "wearable":
            queries.append(f"{brief.name} recording trust social acceptance")
        if brief.category == "audio":
            queries.append(f"{brief.name} sound leakage bass comfort tradeoff")
        if brief.category == "accessory":
            queries.append(f"{brief.name} novelty retention repeat usage")
        return list(dict.fromkeys(query.strip() for query in queries if query.strip()))

    def _retrieve_documents(self, queries: list[str]) -> list[RetrievedDocument]:
        documents: list[RetrievedDocument] = []
        for query in queries:
            cache_key = self._cache_key(query)
            cached = None if self.live_refresh or self.cache is None else self.cache.load(cache_key)
            results = cached if cached is not None else self.client.search(query, limit=self.per_query_limit)
            if cached is None and self.cache is not None:
                self.cache.save(cache_key, results)
            documents.extend(results)
        return self._dedupe_documents(documents)

    def _dedupe_documents(self, documents: list[RetrievedDocument]) -> list[RetrievedDocument]:
        seen: set[str] = set()
        deduped: list[RetrievedDocument] = []
        for document in documents:
            key = document.source_url or f"{document.source_name}|{document.title}|{document.snippet[:120]}"
            normalized = key.strip().lower()
            if normalized in seen:
                continue
            deduped.append(document)
            seen.add(normalized)
        return deduped

    def _cache_key(self, query: str) -> str:
        digest = hashlib.sha1(
            f"{self.source_profile}:{self.market_locale}:{','.join(self.source_mix)}:{query}".encode("utf-8")
        ).hexdigest()
        return digest[:16]
