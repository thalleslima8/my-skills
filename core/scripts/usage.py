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
