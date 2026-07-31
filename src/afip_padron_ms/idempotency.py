"""Store de idempotencia y locks por numeracion (archivo local)."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from afip_padron_ms.file_lock import file_lock

logger = logging.getLogger(__name__)


def _safe_key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class IdempotencyStore:
    """Persistencia en disco con locks de archivo (volumen compartido)."""

    def __init__(self, base_dir: str) -> None:
        self.base = Path(base_dir)
        self.base.mkdir(parents=True, exist_ok=True)
        (self.base / "locks").mkdir(parents=True, exist_ok=True)
        (self.base / "keys").mkdir(parents=True, exist_ok=True)

    def _key_path(self, principal: str, idem_key: str) -> Path:
        return self.base / "keys" / f"{_safe_key(f'{principal}:{idem_key}')}.json"

    def get(self, principal: str, idem_key: str) -> dict[str, Any] | None:
        path = self._key_path(principal, idem_key)
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            logger.warning("Idempotency entry corrupta: %s", path)
            return None

    def put(
        self,
        principal: str,
        idem_key: str,
        *,
        request_hash: str,
        status_code: int,
        body: dict[str, Any],
    ) -> None:
        path = self._key_path(principal, idem_key)
        payload = {
            "principal": principal,
            "idempotency_key": idem_key,
            "request_hash": request_hash,
            "status_code": status_code,
            "body": body,
            "saved_at": time.time(),
        }
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    @contextmanager
    def numbering_lock(self, cuit: str, cbte_tipo: int, pto_vta: int) -> Iterator[None]:
        """Lock exclusivo por emisor/tipo/punto para evitar carrera de numeracion."""
        lock_name = _safe_key(f"{cuit}:{cbte_tipo}:{pto_vta}")
        lock_path = self.base / "locks" / f"{lock_name}.lock"
        with file_lock(lock_path):
            yield


def request_fingerprint(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
