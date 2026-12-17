"""Aggregate trustworthy adapter reports without retaining prompts or transcripts."""
from runtime import schema_check

METRICS = ("input_tokens", "cache_read_tokens", "cache_write_tokens", "output_tokens")


def aggregate(rows):
    requests = {}
    for row in rows:
        schema_check("usage", row)
        key = (row["provider"], row["request_id"])
        if key in requests and requests[key] != row:
            raise ValueError("provider returned conflicting counts for one request ID")
        requests[key] = row
    totals = {}
    for row in requests.values():
        operator = (row["provider"], row["role"], row["stage"])
        group = totals.setdefault(operator, {
            "provider": operator[0], "role": operator[1], "stage": operator[2],
            "requests": 0, "metrics": {m: {"known_sum": None, "unknown_requests": 0} for m in METRICS}
        })
        group["requests"] += 1
        for metric in METRICS:
            val = row[metric]
            data = group["metrics"][metric]
            if val is None:
                data["unknown_requests"] += 1
            else:
                data["known_sum"] = (data["known_sum"] or 0) + val
    return [totals[k] for k in sorted(totals)]


GATE_STAGES = ("full-gate", "delta-gate", "check-evidence")


def _number(group, metric):
    return group["metrics"][metric]["known_sum"], group["metrics"][metric]["unknown_requests"]


def compare_versions(old, new):
    """Compare two aggregates from two framework versions, per provider, role and stage.

    Calls are request counts. Context size is uncached plus cache-read input tokens. A
    difference is None when either side has an unknown count: an unknown is never zero.
    Review gates count the requests of the gate stages.
    """
    key = lambda g: (g["provider"], g["role"], g["stage"])
    before, after = {key(g): g for g in old}, {key(g): g for g in new}
    rows = []
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name), after.get(name)
        row = {"provider": name[0], "role": name[1], "stage": name[2],
               "calls": [a["requests"] if a else 0, b["requests"] if b else 0]}
        row["calls_delta"] = row["calls"][1] - row["calls"][0]
        context = []
        for group in (a, b):
            if group is None:
                context.append(0)
                continue
            parts = [_number(group, m) for m in ("input_tokens", "cache_read_tokens")]
            context.append(None if any(u or v is None for v, u in parts) else sum(v for v, _ in parts))
        row["context_tokens"] = context
        row["context_delta"] = None if None in context else context[1] - context[0]
        row["review_gate_calls"] = row["calls"] if name[2] in GATE_STAGES else None
        rows.append(row)
    return rows
