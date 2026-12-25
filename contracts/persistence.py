"""Optional persistence ports — audit trail and shift history."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class AuditPort(Protocol):
    def audit(self, action: str, user_id: str | None = None, detail: str = "") -> None: ...


@runtime_checkable
class RunStorePort(Protocol):
    def save_shift_run(self, record: dict[str, Any], user_id: str | None = None) -> None: ...

    def load_shift_runs(self, limit: int = 20) -> list[dict[str, Any]]: ...
