"""Read token counts from Claude Code transcripts. No content is copied or stored.

The transcript format is not a stable interface: a count that is absent stays unknown.
"""
from __future__ import annotations

import json
from pathlib import Path

FIELDS = (("input_tokens", "input_tokens"), ("cache_read_tokens", "cache_read_input_tokens"),
          ("cache_write_tokens", "cache_creation_input_tokens"), ("output_tokens", "output_tokens"))


def rows(path, role, stage):
    """One usage row for each provider request ID. The last record of a request wins."""
    found = {}
    path = Path(path)
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                record = json.loads(line)
                message = record["message"]
                usage, request = message["usage"], record.get("requestId") or message["id"]
            except (ValueError, KeyError, TypeError):
                continue
            row = {"provider": "claude-code", "request_id": str(request), "role": role, "stage": stage}
            for name, source in FIELDS:
                value = usage.get(source)
                row[name] = value if type(value) is int and value >= 0 else None
            found[row["request_id"]] = row
    return list(found.values())
