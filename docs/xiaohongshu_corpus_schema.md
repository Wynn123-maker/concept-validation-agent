# Xiaohongshu Corpus Schema

This project does not depend on a live Xiaohongshu search API.

Instead, the Xiaohongshu adapter searches a local corpus built from manually collected or vendor-provided note samples.

## Raw Notes Format

Store raw note samples in `data/raw/xiaohongshu/notes.jsonl`.

Each line is one JSON object with these required fields:

- `note_id`
- `url`
- `title`
- `content_snippet`
- `author_type`
- `posted_at`
- `likes`
- `comments`
- `favorites`
- `is_sponsored`
- `topic_tags`
- `query`
- `manual_summary`

Example:

```json
{
  "note_id": "xhs-mc-001",
  "url": "https://example.com/xhs/memoclip-design",
  "title": "透明耳机盒加录音夹，颜值真的很杀",
  "content_snippet": "小红书上很容易被种草，透明设计和一键记录灵感很有吸引力，但录音时别人会不会紧张是个问题。",
  "author_type": "tech_creator",
  "posted_at": "2026-04-09",
  "likes": 502,
  "comments": 74,
  "favorites": 248,
  "is_sponsored": false,
  "topic_tags": ["透明设计", "录音夹", "灵感记录", "AI 硬件"],
  "query": "录音夹 灵感记录 透明设计 隐私",
  "manual_summary": "这个样本适合验证设计吸引力与隐私焦虑同时存在的场景。"
}
```

## Import Command

Convert raw notes into a processed local corpus:

```bash
python scripts/import_xiaohongshu_corpus.py
```

The processed corpus is written to `data/processed/xiaohongshu_corpus.json`.

## Bridge Usage

The multi-source bridge automatically prefers the processed corpus when it exists and falls back to raw notes otherwise.

```bash
python main.py --brief data/product_briefs/memo_clip_case.json --evidence-mode mcp --mcp-source-profile china-consumer --market-locale zh-CN --source-mix xiaohongshu,bilibili,jd,biggo --mcp-bridge-cmd python scripts/multi_source_bridge.py
```
