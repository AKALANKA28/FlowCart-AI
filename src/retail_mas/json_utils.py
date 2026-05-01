"""Utilities for robustly parsing small JSON objects from SLM responses."""

from __future__ import annotations

import json
import re
from typing import Any


_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", re.DOTALL)


def extract_json(text: str, default: Any) -> Any:
    """Extract JSON from a model response.

    The local models are instructed to output JSON, but may include prose. This
    function first tries direct parsing, then fenced blocks, then the largest
    object-looking substring.
    """

    if not text or not text.strip():
        return default
    stripped = text.strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass

    match = _JSON_BLOCK_RE.search(stripped)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    start = stripped.find("{")
    end = stripped.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(stripped[start : end + 1])
        except json.JSONDecodeError:
            return default
    return default
