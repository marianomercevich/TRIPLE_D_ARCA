"""Auditoria durable de emisiones y operaciones sensibles."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

from afip_padron_ms.file_lock import file_lock

logger = logging.getLogger(__name__)


class AuditStore:
    """Registro append-only en JSONL (apto para volumen compartido)."""

    def __init__(self, base_dir: str) -> None:
        self.base = Path(base_dir)
        self.base.mkdir(parents=True, exist_ok=True)
        self.path = self.base / "emisiones.jsonl"
        self.lock_path = self.base / "emisiones.lock"

    def append(self, event: dict[str, Any]) -> None:
        payload = {
            **event,
            "ts": event.get("ts") or time.time(),
        }
        line = json.dumps(payload, ensure_ascii=False, default=str)
        with file_lock(self.lock_path):
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        logger.info(
            "audit event=%s principal=%s cuit=%s resultado=%s correlation_id=%s",
            payload.get("event"),
            payload.get("principal"),
            payload.get("cuit_emisor"),
            payload.get("resultado"),
            payload.get("correlation_id"),
        )
