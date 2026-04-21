from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from concept_validation_agent.bridge_sources.xiaohongshu import (
    XiaohongshuCorpusAdapter,
    build_documents_from_raw_notes,
    load_processed_documents,
    load_raw_notes,
    save_processed_documents,
)


RAW_NOTES_PATH = ROOT / "data" / "raw" / "xiaohongshu" / "notes.jsonl"
PROCESSED_PATH = ROOT / ".test_cache" / "xiaohongshu_corpus.json"


class XiaohongshuCorpusTestCase(unittest.TestCase):
    def test_load_raw_notes_reads_expected_schema(self) -> None:
        notes = load_raw_notes(RAW_NOTES_PATH)

        self.assertGreaterEqual(len(notes), 6)
        self.assertIn("note_id", notes[0])
        self.assertIn("manual_summary", notes[0])
        self.assertIn("topic_tags", notes[0])

    def test_build_and_reload_processed_documents_round_trip(self) -> None:
        notes = load_raw_notes(RAW_NOTES_PATH)
        documents = build_documents_from_raw_notes(notes)
        save_processed_documents(documents, PROCESSED_PATH)
        loaded_documents = load_processed_documents(PROCESSED_PATH)

        self.assertEqual(len(documents), len(loaded_documents))
        self.assertEqual(loaded_documents[0].metadata["platform"], "xiaohongshu")
        self.assertIn("manual_summary", loaded_documents[0].metadata)

    def test_adapter_prioritizes_matching_note(self) -> None:
        adapter = XiaohongshuCorpusAdapter(raw_path=RAW_NOTES_PATH)

        results = adapter.search("录音夹 会议 隐私", limit=3)

        self.assertTrue(results)
        self.assertTrue(results[0].id.startswith("xhs-mc"))
        self.assertEqual(results[0].metadata["platform"], "xiaohongshu")


if __name__ == "__main__":
    unittest.main()
