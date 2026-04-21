from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from concept_validation_agent.bridge_sources import XiaohongshuCorpusAdapter
from concept_validation_agent.evidence import tokenize
from concept_validation_agent.models import RetrievedDocument


DEFAULT_SOURCE_MIX = ("xiaohongshu", "bilibili", "jd", "biggo")
XIAOHONGSHU_RAW_PATH = ROOT / "data" / "raw" / "xiaohongshu" / "notes.jsonl"
XIAOHONGSHU_PROCESSED_PATH = ROOT / "data" / "processed" / "xiaohongshu_corpus.json"

NON_XHS_RESULTS = {
    "open-ear": {
        "bilibili": [
            {
                "id": "bili-oe-1",
                "title": "开放式耳机实测：通话不错，但漏音和低音都要接受",
                "snippet": "B站评测里最明显的问题是漏音和低音不够，不过长时间佩戴的舒适度确实强。",
                "source_name": "Bilibili",
                "source_type": "review_video",
                "source_url": "https://example.com/bili/open-ear-review",
                "published_at": "2026-04-12",
                "metadata": {
                    "platform": "bilibili",
                    "views": 18600,
                    "likes": 960,
                    "comments": 118,
                    "content_type": "review_video",
                    "is_sponsored": False,
                },
            }
        ],
        "jd": [
            {
                "id": "jd-oe-1",
                "title": "京东评价：戴一天耳朵不痛，麦克风比预期好",
                "snippet": "真实评论里很多人提到佩戴舒服和通话清晰，但也有人说这个价位还是觉得太贵。",
                "source_name": "JD",
                "source_type": "commerce_review",
                "source_url": "https://example.com/jd/open-ear-review",
                "published_at": "2026-04-14",
                "metadata": {
                    "platform": "jd",
                    "comments": 41,
                    "content_type": "commerce_review",
                    "is_sponsored": False,
                },
            }
        ],
        "biggo": [
            {
                "id": "biggo-oe-1",
                "title": "BigGo 比价：OpenFit、FreeClip、Nothing Ear 同价位对照",
                "snippet": "同价位选择很多，价格带和参数对比清晰，但很难只靠外观溢价说服所有人。",
                "source_name": "BigGo",
                "source_type": "price_listing",
                "source_url": "https://example.com/biggo/open-ear-price",
                "published_at": "2026-04-10",
                "metadata": {
                    "platform": "biggo",
                    "content_type": "price_listing",
                    "is_sponsored": False,
                },
            }
        ],
    },
    "memo-clip": {
        "bilibili": [
            {
                "id": "bili-mc-1",
                "title": "AI 录音夹评测：为什么很多人还是会回到手机语音备忘录",
                "snippet": "B站实测里最大的阻力是价格和隐私，手机语音备忘录已经够用，除非真的大幅降低记录摩擦。",
                "source_name": "Bilibili",
                "source_type": "review_video",
                "source_url": "https://example.com/bili/memoclip-review",
                "published_at": "2026-04-16",
                "metadata": {
                    "platform": "bilibili",
                    "views": 12400,
                    "likes": 630,
                    "comments": 97,
                    "content_type": "review_video",
                    "is_sponsored": False,
                },
            }
        ],
        "jd": [
            {
                "id": "jd-mc-1",
                "title": "录音类配件评论：好用的人很爱，不需要的人觉得完全没必要",
                "snippet": "电商评论两极分化，会议纪要和灵感记录是亮点，但价格和隐私担忧会明显降低转化。",
                "source_name": "JD",
                "source_type": "commerce_review",
                "source_url": "https://example.com/jd/memoclip-review",
                "published_at": "2026-04-17",
                "metadata": {
                    "platform": "jd",
                    "comments": 36,
                    "content_type": "commerce_review",
                    "is_sponsored": False,
                },
            }
        ],
        "biggo": [
            {
                "id": "biggo-mc-1",
                "title": "BigGo 竞品价位：Plaud Note 与入门 AI 录音硬件对比",
                "snippet": "同类产品价格带并不低，想从手机语音备忘录那里抢用户需要非常清晰的价值主张。",
                "source_name": "BigGo",
                "source_type": "price_listing",
                "source_url": "https://example.com/biggo/memoclip-price",
                "published_at": "2026-04-08",
                "metadata": {
                    "platform": "biggo",
                    "content_type": "price_listing",
                    "is_sponsored": False,
                },
            }
        ],
    },
    "scent-case": {
        "bilibili": [
            {
                "id": "bili-sc-1",
                "title": "AI 香薰手机壳是不是智商税",
                "snippet": "B站评测普遍觉得这是新鲜感产品，香味补充和长期使用价值都很弱，价格也不值。",
                "source_name": "Bilibili",
                "source_type": "review_video",
                "source_url": "https://example.com/bili/scent-case-review",
                "published_at": "2026-04-17",
                "metadata": {
                    "platform": "bilibili",
                    "views": 21400,
                    "likes": 1520,
                    "comments": 206,
                    "content_type": "review_video",
                    "is_sponsored": False,
                },
            }
        ],
        "jd": [
            {
                "id": "jd-sc-1",
                "title": "手机壳类评论：价格劝退，功能也容易沦为摆设",
                "snippet": "电商语境下最大的阻力就是配件太贵，而且新鲜感过去后很容易吃灰。",
                "source_name": "JD",
                "source_type": "commerce_review",
                "source_url": "https://example.com/jd/scent-case-review",
                "published_at": "2026-04-16",
                "metadata": {
                    "platform": "jd",
                    "comments": 23,
                    "content_type": "commerce_review",
                    "is_sponsored": False,
                },
            }
        ],
        "biggo": [
            {
                "id": "biggo-sc-1",
                "title": "BigGo 比价：手机壳与香薰配件组合的价格带偏高",
                "snippet": "同类配件价格通常更低，想靠 AI 和香味把价格抬上去会遇到明显阻力。",
                "source_name": "BigGo",
                "source_type": "price_listing",
                "source_url": "https://example.com/biggo/scent-case-price",
                "published_at": "2026-04-12",
                "metadata": {
                    "platform": "biggo",
                    "content_type": "price_listing",
                    "is_sponsored": False,
                },
            }
        ],
    },
}


@dataclass(slots=True)
class BridgeRequest:
    query: str
    limit: int = 10
    source_profile: str = "china-consumer"
    market_locale: str = "zh-CN"
    source_mix: list[str] = field(default_factory=lambda: list(DEFAULT_SOURCE_MIX))

    @classmethod
    def from_payload(cls, payload: dict[str, object]) -> "BridgeRequest":
        raw_source_mix = payload.get("source_mix", [])
        if isinstance(raw_source_mix, str):
            source_mix = [item.strip() for item in raw_source_mix.split(",") if item.strip()]
        elif isinstance(raw_source_mix, list):
            source_mix = [str(item).strip() for item in raw_source_mix if str(item).strip()]
        else:
            source_mix = list(DEFAULT_SOURCE_MIX)
        return cls(
            query=str(payload.get("query", "")),
            limit=int(payload.get("limit", 10) or 10),
            source_profile=str(payload.get("source_profile", "china-consumer")),
            market_locale=str(payload.get("market_locale", "zh-CN")),
            source_mix=source_mix or list(DEFAULT_SOURCE_MIX),
        )


def detect_concept(query: str) -> str:
    normalized = query.lower()
    if any(token in normalized for token in ("memoclip", "voice", "recording", "notes", "录音", "笔记", "灵感")):
        return "memo-clip"
    if any(token in normalized for token in ("moodmist", "scent", "香薰", "手机壳", "智商税", "吃灰")):
        return "scent-case"
    return "open-ear"


def generic_score(document: RetrievedDocument, query: str) -> float:
    query_tokens = tokenize(query)
    document_tokens = tokenize(f"{document.title} {document.snippet}")
    overlap = len(query_tokens.intersection(document_tokens))
    metadata = document.metadata
    source_bonus = {
        "xiaohongshu": 1.1,
        "bilibili": 1.0,
        "jd": 1.05,
        "biggo": 0.8,
    }.get(str(metadata.get("platform", "")).lower(), 0.5)
    engagement = (
        int(metadata.get("likes", 0) or 0)
        + int(metadata.get("favorites", 0) or 0)
        + int(metadata.get("comments", 0) or 0)
    )
    return overlap * 1.2 + source_bonus + min(engagement / 800.0, 0.9)


def dedupe_documents(documents: list[RetrievedDocument]) -> list[RetrievedDocument]:
    seen: set[str] = set()
    deduped: list[RetrievedDocument] = []
    for document in documents:
        key = document.source_url or f"{document.source_name}|{document.title}"
        normalized = key.strip().lower()
        if normalized in seen:
            continue
        seen.add(normalized)
        deduped.append(document)
    return deduped


def build_xiaohongshu_adapter() -> XiaohongshuCorpusAdapter:
    return XiaohongshuCorpusAdapter(
        processed_path=XIAOHONGSHU_PROCESSED_PATH,
        raw_path=XIAOHONGSHU_RAW_PATH,
    )


def non_xiaohongshu_documents(concept: str, selected_sources: list[str]) -> list[RetrievedDocument]:
    concept_results = NON_XHS_RESULTS[concept]
    return [
        RetrievedDocument.from_dict(item)
        for source in selected_sources
        if source != "xiaohongshu"
        for item in concept_results.get(source, [])
    ]


def run_multi_source_bridge(request: BridgeRequest) -> list[RetrievedDocument]:
    concept = detect_concept(request.query)
    selected_sources = [source for source in request.source_mix if source in DEFAULT_SOURCE_MIX]
    if not selected_sources:
        selected_sources = list(DEFAULT_SOURCE_MIX)

    documents: list[RetrievedDocument] = []
    if "xiaohongshu" in selected_sources:
        xhs_limit = max(request.limit, 6)
        documents.extend(build_xiaohongshu_adapter().search(request.query, limit=xhs_limit))
    documents.extend(non_xiaohongshu_documents(concept, selected_sources))

    deduped = dedupe_documents(documents)
    ranked = sorted(deduped, key=lambda item: generic_score(item, request.query), reverse=True)
    return ranked[: request.limit]


def main() -> int:
    payload = json.loads(sys.stdin.read() or "{}")
    request = BridgeRequest.from_payload(payload)
    results = [item.to_dict() for item in run_multi_source_bridge(request)]
    print(json.dumps({"results": results}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
