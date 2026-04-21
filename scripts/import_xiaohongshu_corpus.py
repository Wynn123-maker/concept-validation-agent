from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from concept_validation_agent.bridge_sources import (
    build_documents_from_raw_notes,
    load_raw_notes,
    save_processed_documents,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Import Xiaohongshu raw notes into a processed local corpus.")
    parser.add_argument(
        "--input",
        default="data/raw/xiaohongshu/notes.jsonl",
        help="Path to the raw Xiaohongshu notes JSONL file.",
    )
    parser.add_argument(
        "--output",
        default="data/processed/xiaohongshu_corpus.json",
        help="Path to the processed Xiaohongshu corpus JSON file.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    raw_notes = load_raw_notes(args.input)
    documents = build_documents_from_raw_notes(raw_notes)
    save_processed_documents(documents, args.output)
    print(f"Imported {len(documents)} Xiaohongshu notes into {Path(args.output).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
