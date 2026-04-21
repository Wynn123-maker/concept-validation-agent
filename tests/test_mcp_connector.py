from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from concept_validation_agent.connectors.mcp import BridgeMcpSearchClient, McpEvidenceConnector
from concept_validation_agent.evidence import load_product_brief
from concept_validation_agent.evidence_mapping import McpEvidenceMapper
from concept_validation_agent.models import RetrievedDocument
from concept_validation_agent.pipeline import ConceptValidationPipeline


BRIEF_DIR = ROOT / "data" / "product_briefs"
BRIDGE_SCRIPT = ROOT / "tests" / "fixtures" / "fake_mcp_bridge.py"
MULTI_SOURCE_BRIDGE_SCRIPT = ROOT / "scripts" / "multi_source_bridge.py"


class StaticMcpSearchClient:
    def __init__(self, documents: list[RetrievedDocument]) -> None:
        self.documents = documents

    def search(self, query: str, limit: int = 10) -> list[RetrievedDocument]:
        return self.documents[:limit]


class McpConnectorTestCase(unittest.TestCase):
    def test_mapper_maps_documents_with_traceability_fields(self) -> None:
        mapper = McpEvidenceMapper()
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        plan = ConceptValidationPipeline(
            McpEvidenceConnector(StaticMcpSearchClient([]), mapper)
        ).planner.run(brief)
        document = RetrievedDocument(
            id="doc-1",
            title="One tap voice capture is useful",
            snippet="I love capturing ideas without unlocking my phone and syncing them to notes.",
            source_name="Reddit",
            source_type="forum_post",
            source_url="https://example.com/doc-1",
            published_at="2026-04-03",
        )

        items = mapper.map_documents([document], brief, plan)

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source_url, "https://example.com/doc-1")
        self.assertEqual(items[0].published_at, "2026-04-03")
        self.assertTrue(items[0].signals)
        self.assertGreater(items[0].sentiment, 0)

    def test_mapper_carries_platform_metadata_and_flags_promoted_bias(self) -> None:
        mapper = McpEvidenceMapper()
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        plan = ConceptValidationPipeline(
            McpEvidenceConnector(StaticMcpSearchClient([]), mapper)
        ).planner.run(brief)
        document = RetrievedDocument(
            id="doc-xhs",
            title="合作体验：录音夹颜值很高，但会议里还是担心别人误会",
            snippet="广告合作也不能完全消除隐私顾虑，录音状态如果不够明确还是会尴尬。",
            source_name="Xiaohongshu",
            source_type="post",
            source_url="https://example.com/xhs-doc",
            metadata={"platform": "xiaohongshu", "is_sponsored": True, "likes": 120},
        )

        items = mapper.map_documents([document], brief, plan)

        self.assertEqual(items[0].metadata["platform"], "xiaohongshu")
        self.assertIn("promoted content bias", items[0].risks)
        self.assertIn("design differentiation", items[0].signals)

    def test_mcp_connector_dedupes_duplicate_urls_and_keeps_mixed_signals(self) -> None:
        mapper = McpEvidenceMapper()
        brief = load_product_brief(BRIEF_DIR / "adaptive_open_earbuds.json")
        plan = ConceptValidationPipeline(
            McpEvidenceConnector(StaticMcpSearchClient([]), mapper)
        ).planner.run(brief)
        documents = [
            RetrievedDocument(
                id="doc-1",
                title="Open-ear feels safer for commuting",
                snippet="I love hearing traffic and staying comfortable all day.",
                source_name="Reddit",
                source_type="forum_post",
                source_url="https://example.com/open-safe",
            ),
            RetrievedDocument(
                id="doc-dup",
                title="Open-ear feels safer for commuting",
                snippet="I love hearing traffic and staying comfortable all day.",
                source_name="Reddit",
                source_type="forum_post",
                source_url="https://example.com/open-safe",
            ),
            RetrievedDocument(
                id="doc-2",
                title="Open-ear leaks sound and feels overpriced",
                snippet="The sound leakage is annoying and the price feels too expensive.",
                source_name="YouTube",
                source_type="comment",
                source_url="https://example.com/open-negative",
            ),
        ]
        connector = McpEvidenceConnector(StaticMcpSearchClient(documents), mapper)

        items, notes = connector.collect(brief, plan, limit=12)

        self.assertEqual(len({item.source_url for item in items if item.source_url}), len([item for item in items if item.source_url]))
        self.assertTrue(any(item.sentiment > 0 for item in items))
        self.assertTrue(any(item.sentiment < 0 for item in items))
        self.assertIsInstance(notes, list)

    def test_query_builder_localizes_queries_for_cn_consumer_mix(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "adaptive_open_earbuds.json")
        connector = McpEvidenceConnector(
            StaticMcpSearchClient([]),
            McpEvidenceMapper(),
            source_profile="china-consumer",
            market_locale="zh-CN",
            source_mix=("xiaohongshu", "bilibili", "jd", "biggo"),
        )
        plan = ConceptValidationPipeline(connector).planner.run(brief)

        queries = connector._build_queries(brief, plan)

        self.assertTrue(any("小红书" in query for query in queries))
        self.assertTrue(any("B站" in query for query in queries))
        self.assertTrue(any("京东" in query for query in queries))
        self.assertTrue(any("漏音" in query for query in queries))

    def test_pipeline_runs_end_to_end_with_bridge_client(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "memo_clip_case.json")
        connector = McpEvidenceConnector(
            client=BridgeMcpSearchClient([sys.executable, str(BRIDGE_SCRIPT)]),
            mapper=McpEvidenceMapper(),
            cache_dir=ROOT / ".test_cache" / "mcp",
            live_refresh=True,
        )
        pipeline = ConceptValidationPipeline(connector)

        result = pipeline.run(brief)

        self.assertTrue(result.evidence_bundle.items)
        self.assertTrue(result.memo.roi_summary)
        self.assertTrue(any(item["id"].startswith("MCP-") for item in result.memo.evidence_trace))
        self.assertTrue(result.memo.upstream_risk_flags)

    def test_pipeline_runs_end_to_end_with_multi_source_bridge(self) -> None:
        brief = load_product_brief(BRIEF_DIR / "adaptive_open_earbuds.json")
        connector = McpEvidenceConnector(
            client=BridgeMcpSearchClient(
                [sys.executable, str(MULTI_SOURCE_BRIDGE_SCRIPT)],
                source_profile="china-consumer",
                market_locale="zh-CN",
                source_mix=("xiaohongshu", "bilibili", "jd", "biggo"),
            ),
            mapper=McpEvidenceMapper(),
            cache_dir=ROOT / ".test_cache" / "multi-source",
            live_refresh=True,
            source_profile="china-consumer",
            market_locale="zh-CN",
            source_mix=("xiaohongshu", "bilibili", "jd", "biggo"),
        )
        pipeline = ConceptValidationPipeline(connector)

        result = pipeline.run(brief)

        self.assertTrue(result.evidence_bundle.items)
        self.assertTrue(any(item.metadata.get("platform") == "xiaohongshu" for item in result.evidence_bundle.items))
        self.assertTrue(any(item.metadata.get("platform") == "bilibili" for item in result.evidence_bundle.items))
        self.assertTrue(any(item.id.endswith("xhs-oe-001") or item.id.endswith("xhs-oe-002") for item in result.evidence_bundle.items))
        self.assertTrue(result.memo.evidence_trace)


if __name__ == "__main__":
    unittest.main()
