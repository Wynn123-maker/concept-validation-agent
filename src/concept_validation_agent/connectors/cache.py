from __future__ import annotations

import json
from pathlib import Path

from ..models import RetrievedDocument


class DocumentCache:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def load(self, key: str) -> list[RetrievedDocument] | None:
        path = self.root / f"{key}.json"
        if not path.exists():
            return None
        raw = json.loads(path.read_text(encoding="utf-8"))
        return [RetrievedDocument.from_dict(item) for item in raw]

    def save(self, key: str, documents: list[RetrievedDocument]) -> None:
        path = self.root / f"{key}.json"
        payload = [item.to_dict() for item in documents]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
