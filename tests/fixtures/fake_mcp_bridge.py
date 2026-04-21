from __future__ import annotations

import json
import sys


OPEN_EAR_RESULTS = [
    {
        "id": "oe-1",
        "title": "Open-ear earbuds feel safer for city walks",
        "snippet": "I love being able to hear traffic and still stay comfortable for hours on my commute.",
        "source_name": "Reddit",
        "source_type": "forum_post",
        "source_url": "https://example.com/open-ear-safe",
        "published_at": "2026-04-01",
    },
    {
        "id": "oe-2",
        "title": "Open-ear still leaks sound in quiet offices",
        "snippet": "The call quality is fine, but the sound leakage and weaker bass make the price feel too expensive.",
        "source_name": "YouTube",
        "source_type": "comment",
        "source_url": "https://example.com/open-ear-leakage",
        "published_at": "2026-04-02",
    },
    {
        "id": "oe-dup",
        "title": "Open-ear earbuds feel safer for city walks",
        "snippet": "I love being able to hear traffic and still stay comfortable for hours on my commute.",
        "source_name": "Reddit",
        "source_type": "forum_post",
        "source_url": "https://example.com/open-ear-safe",
        "published_at": "2026-04-01",
    },
]

MEMOCLIP_RESULTS = [
    {
        "id": "mc-1",
        "title": "One tap voice capture is genuinely useful",
        "snippet": "As a creator I love capturing ideas without unlocking my phone, and syncing into my notes app saves time.",
        "source_name": "Reddit",
        "source_type": "forum_post",
        "source_url": "https://example.com/memoclip-creator",
        "published_at": "2026-04-03",
    },
    {
        "id": "mc-2",
        "title": "Meeting wearables still trigger recording anxiety",
        "snippet": "The privacy concern is real because coworkers do not know if the microphone is recording during meetings.",
        "source_name": "YouTube",
        "source_type": "comment",
        "source_url": "https://example.com/memoclip-privacy",
        "published_at": "2026-04-04",
    },
    {
        "id": "mc-3",
        "title": "Another device is a hard sell above 179",
        "snippet": "It sounds helpful, but my phone is already good enough and this price feels too expensive.",
        "source_name": "Forum",
        "source_type": "forum_post",
        "source_url": "https://example.com/memoclip-price",
        "published_at": "2026-04-05",
    },
]

SCENT_RESULTS = [
    {
        "id": "sc-1",
        "title": "Scent cases feel like a gimmick after the first week",
        "snippet": "The novelty wears off fast, the refill hassle is real, and it is too much for a case.",
        "source_name": "TikTok comments",
        "source_type": "comment",
        "source_url": "https://example.com/scent-gimmick",
        "published_at": "2026-04-06",
    },
    {
        "id": "sc-2",
        "title": "Mood accessories are fun once, then forgotten",
        "snippet": "This is shareable, but I got bored quickly and could not explain the real use case.",
        "source_name": "Reddit",
        "source_type": "forum_post",
        "source_url": "https://example.com/scent-novelty",
        "published_at": "2026-04-07",
    },
]


def main() -> int:
    payload = json.loads(sys.stdin.read() or "{}")
    query = str(payload.get("query", "")).lower()
    if "memoclip" in query or "voice" in query or "recording" in query or "notes" in query:
        results = MEMOCLIP_RESULTS
    elif "moodmist" in query or "scent" in query or "case" in query or "novelty" in query:
        results = SCENT_RESULTS
    else:
        results = OPEN_EAR_RESULTS
    print(json.dumps({"results": results}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
