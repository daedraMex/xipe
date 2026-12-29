"""Before anything cooks: only the owner's ``ready-for-agent`` label counts."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

READY_LABEL = "ready-for-agent"


def should_cook(event: Mapping[str, Any], owner: str) -> tuple[bool, str]:
    label = (event.get("label") or {}).get("name")
    if label != READY_LABEL:
        return False, ""
    sender = (event.get("sender") or {}).get("login", "")
    if sender != owner:
        return False, (
            f"Xipe ignored the `{READY_LABEL}` label: only @{owner} can send a ticket to the "
            f"kitchen, and it was added by `{sender or 'unknown'}`."
        )
    return True, ""
