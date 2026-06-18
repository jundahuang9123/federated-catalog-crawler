from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fedcat.config import DATA_DIR
from fedcat.crawler.orchestrator import CrawlStatus


STATUS_PATH = DATA_DIR / "crawl-status.json"


def save_crawl_status(statuses: list[CrawlStatus], path: Path = STATUS_PATH) -> dict[str, Any]:
    """Persist the latest crawl status for API/UI status reporting."""
    payload = _snapshot(statuses)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def load_crawl_status(path: Path = STATUS_PATH) -> dict[str, Any]:
    if not path.exists():
        return {"last_crawl": None, "connectors": []}
    return json.loads(path.read_text(encoding="utf-8"))


def clear_crawl_status(path: Path = STATUS_PATH) -> None:
    if path.exists():
        path.unlink()


def _snapshot(statuses: list[CrawlStatus]) -> dict[str, Any]:
    if not statuses:
        return {"last_crawl": None, "connectors": []}

    last_crawl = max(status.timestamp for status in statuses)
    return {
        "last_crawl": _iso_z(last_crawl),
        "connectors": [
            {
                "connector_id": status.connector_id,
                "participant_id": status.participant_id,
                "status": status.status,
                "dataset_count": status.dataset_count,
                "aas_count": status.aas_count,
                "bim_count": status.bim_count,
                "message": status.message,
                "warnings": list(status.warnings),
                "last_seen": _iso_z(status.timestamp) if status.status == "ok" else None,
            }
            for status in statuses
        ],
    }


def _iso_z(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
