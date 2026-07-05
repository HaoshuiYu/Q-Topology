"""Manifest-driven run bookkeeping (global engineering rule 4).

Every run is one JSON line in runs.jsonl: config hash, status, output path,
timestamps. The manifest is append-only; the latest line for a hash wins.
The executor skips hashes already marked done -> sweeps are resumable and
idempotent.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path


def config_hash(config: dict) -> str:
    """Stable sha256 of a JSON-serializable config (sorted keys, no whitespace)."""
    canon = json.dumps(config, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


class Manifest:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def records(self) -> dict[str, dict]:
        """hash -> latest record."""
        out: dict[str, dict] = {}
        if not self.path.exists():
            return out
        with open(self.path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                out[rec["hash"]] = rec
        return out

    def completed_hashes(self) -> set[str]:
        return {h for h, r in self.records().items() if r.get("status") == "done"}

    def append(self, config: dict, status: str, output_path: str | None = None,
               extra: dict | None = None) -> dict:
        rec = {
            "hash": config_hash(config),
            "status": status,
            "config": config,
            "output_path": output_path,
            "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        if extra:
            rec.update(extra)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        return rec
