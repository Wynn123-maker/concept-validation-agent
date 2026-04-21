from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

from .models import EvidenceItem, ProductBrief, ResearchPlan


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "into",
    "is",
    "of",
    "on",
    "or",
    "the",
    "to",
    "with",
}

PLATFORM_SCORE_BONUS = {
    "xiaohongshu": 0.8,
    "bilibili": 0.7,
    "jd": 0.9,
    "tmall": 0.8,
    "smzdm": 0.75,
    "biggo": 0.35,
    "reddit": 0.45,
    "youtube": 0.5,
}


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def tokenize(value: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", normalize_text(value))
    return {word for word in words if len(word) > 1 and word not in STOPWORDS}


def parse_price_range(value: str) -> tuple[int | None, int | None]:
    digits = [int(item) for item in re.findall(r"\d+", value)]
    if not digits:
        return None, None
    if len(digits) == 1:
        return digits[0], digits[0]
    return digits[0], digits[-1]


def parse_price_currency(value: str) -> str:
    normalized = value.strip().lower()
    if any(token in normalized for token in ("cny", "rmb", "人民币", "￥", "¥", "元")):
        return "CNY"
    if any(token in normalized for token in ("usd", "美元", "$")):
        return "USD"
    return "UNKNOWN"


def normalize_price_amount(amount: int | None, currency: str) -> float | None:
    if amount is None:
        return None
    if currency == "CNY":
        return round(amount / 7.2, 2)
    return float(amount)


def parse_normalized_price_range(value: str) -> tuple[float | None, float | None]:
    low, high = parse_price_range(value)
    currency = parse_price_currency(value)
    return normalize_price_amount(low, currency), normalize_price_amount(high, currency)


def load_product_brief(path: str | Path) -> ProductBrief:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return ProductBrief.from_dict(data)


def load_evidence_items(path: str | Path) -> list[EvidenceItem]:
    raw_items = json.loads(Path(path).read_text(encoding="utf-8"))
    return [EvidenceItem.from_dict(item) for item in raw_items]


def brief_tokens(brief: ProductBrief, plan: ResearchPlan) -> set[str]:
    tokens = tokenize(brief.name)
    tokens |= tokenize(brief.product_brief)
    tokens |= tokenize(brief.target_market)
    tokens |= tokenize(brief.research_goal)
    for entry in brief.concept_tags + brief.differentiators + brief.features + brief.assumptions:
        tokens |= tokenize(entry)
        tokens.add(entry.replace("-", "").lower())
    for tag in plan.search_tags:
        tokens |= tokenize(tag)
        tokens.add(tag.replace("-", ""))
    return tokens


def canonical_platform_name(item: EvidenceItem) -> str:
    platform = str(item.metadata.get("platform", "")).strip().lower()
    if platform:
        return platform

    source_name = normalize_text(item.source_name)
    aliases = {
        "xiaohongshu": ("xiaohongshu", "xhs", "rednote", "小红书"),
        "bilibili": ("bilibili", "b站", "哔哩哔哩"),
        "jd": ("jd", "京东"),
        "tmall": ("tmall", "天猫"),
        "smzdm": ("smzdm", "什么值得买"),
        "biggo": ("biggo",),
        "reddit": ("reddit",),
        "youtube": ("youtube",),
    }
    for canonical, names in aliases.items():
        if any(name.lower() in source_name for name in names):
            return canonical
    return source_name or "unknown"


def source_quality_adjustment(item: EvidenceItem) -> float:
    metadata = item.metadata
    platform = canonical_platform_name(item)
    bonus = PLATFORM_SCORE_BONUS.get(platform, 0.0)

    if metadata.get("is_sponsored"):
        bonus -= 1.4

    content_type = str(metadata.get("content_type", "")).lower()
    if "review" in content_type or item.source_type in {"review", "review_video", "commerce_review"}:
        bonus += 0.25
    if "price" in content_type or item.source_type == "price_listing":
        bonus -= 0.15

    likes = int(metadata.get("likes", 0) or 0)
    comments = int(metadata.get("comments", 0) or 0)
    favorites = int(metadata.get("favorites", 0) or 0)
    views = int(metadata.get("views", 0) or 0)
    engagement_signal = likes + favorites * 2 + comments * 3 + views // 150
    bonus += min(engagement_signal / 600.0, 0.7)
    return round(bonus, 2)


def score_evidence_item(item: EvidenceItem, brief: ProductBrief, plan: ResearchPlan) -> float:
    score = 0.0
    plan_tags = set(plan.search_tags)
    item_tokens = tokenize(item.title) | tokenize(item.summary)
    item_tokens |= {token.replace("-", "") for token in item.tags}
    item_tokens |= {token.replace("-", "") for token in item.signals}
    item_tokens |= {token.replace("-", "") for token in item.risks}
    item_tokens |= tokenize(item.segment)

    if item.category == brief.category:
        score += 5.0
    elif item.category == "general":
        score += 0.5
    else:
        score -= 1.5

    tag_overlap = len(plan_tags.intersection(item.tags))
    score += tag_overlap * 1.5

    token_overlap = len(brief_tokens(brief, plan).intersection(item_tokens))
    score += min(token_overlap, 5) * 0.7

    competitor_tokens = {
        token
        for competitor in brief.competitor_refs
        for token in tokenize(competitor)
    }
    if competitor_tokens.intersection(item_tokens):
        score += 2.0

    if tokenize(brief.target_market).intersection(tokenize(item.segment)):
        score += 1.0

    if any(
        theme in item.risks
        for theme in (
            "microphone privacy concern",
            "price ceiling around 149",
            "phone accessories above 59 face steep resistance",
        )
    ):
        score += 0.6

    score += source_quality_adjustment(item)

    return round(score, 2)


def extend_bucket(
    selected: list[EvidenceItem],
    bucket: list[EvidenceItem],
    bucket_limit: int,
    overall_limit: int,
) -> None:
    added = 0
    seen = {item.id for item in selected}
    for item in bucket:
        if len(selected) >= overall_limit or added >= bucket_limit:
            return
        if item.id in seen:
            continue
        selected.append(item)
        seen.add(item.id)
        added += 1


def coverage_notes(items: list[EvidenceItem]) -> list[str]:
    notes: list[str] = []
    if len(items) < 8:
        notes.append("Evidence coverage is still shallow; replace fixtures with live forum and review MCP sources before unlocking heavier downstream work.")
    if not any(item.sentiment > 0 for item in items) or not any(item.sentiment < 0 for item in items):
        notes.append("The evidence mix is one-sided, so the synthetic panel may overfit to one narrative.")
    if len({item.segment for item in items}) < 3:
        notes.append("Evidence is concentrated in too few user segments.")
    platforms = [canonical_platform_name(item) for item in items if canonical_platform_name(item) != "unknown"]
    if platforms:
        dominant_platform = max(platforms, key=platforms.count)
        if platforms.count(dominant_platform) / len(platforms) > 0.55:
            notes.append(
                f"Evidence is over-concentrated on {dominant_platform}, so the concept may be overfit to one channel's audience and incentives."
            )
    return notes


def rank_and_mix_evidence(
    evidence_items: Iterable[EvidenceItem],
    brief: ProductBrief,
    plan: ResearchPlan,
    limit: int = 12,
) -> tuple[list[EvidenceItem], list[str]]:
    scored: list[tuple[float, EvidenceItem]] = []
    for item in evidence_items:
        score = score_evidence_item(item, brief, plan)
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda pair: (pair[0], abs(pair[1].sentiment)), reverse=True)

    positives = [item for _, item in scored if item.sentiment >= 0.15]
    negatives = [item for _, item in scored if item.sentiment <= -0.15]
    neutrals = [item for _, item in scored if -0.15 < item.sentiment < 0.15]

    positive_limit = 6
    negative_limit = 5
    neutral_limit = 1
    if brief.category == "accessory" or "gimmick" in plan.search_tags or "novelty" in plan.search_tags:
        positive_limit = 3
        negative_limit = 7
        neutral_limit = 2
    elif brief.category == "wearable" and "privacy" in plan.search_tags:
        positive_limit = 5
        negative_limit = 6

    fill_pool = [
        item
        for _, item in scored
        if item.category in {brief.category, "general"}
    ]

    selected: list[EvidenceItem] = []
    extend_bucket(selected, positives, positive_limit, limit)
    extend_bucket(selected, negatives, negative_limit, limit)
    extend_bucket(selected, neutrals, neutral_limit, limit)
    extend_bucket(selected, fill_pool, limit, limit)

    return selected, coverage_notes(selected)
