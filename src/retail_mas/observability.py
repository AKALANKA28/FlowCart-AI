"""Simple local AgentOps logging for inputs, tool calls, and outputs."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping


def log_event(log_path: str, agent: str, event_type: str, payload: Mapping[str, Any]) -> None:
    """Append a structured event to a JSONL trace file.

    Args:
        log_path: Destination JSONL file path.
        agent: Name of the agent producing the event.
        event_type: Event category, such as `input`, `tool_call`, or `output`.
        payload: JSON-serializable event payload.

    Raises:
        OSError: If the log directory cannot be created or the file cannot be written.
    """

    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": agent,
        "event_type": event_type,
        "payload": payload,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")
