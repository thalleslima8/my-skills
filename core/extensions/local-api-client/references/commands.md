# Saved requests, command reference and files on disk

## Adding new reference requests

`.claude/api/requests/` is the catalogue of ready-to-reuse calls — organize it by resource (`items/`, `orders/`, …), one file per call. After creating one with `--save`, review the generated JSON before calling it done: confirm no fixed value should have been a `{{variable}}` (ids from another environment, for example) — the runner saves exactly what you typed, it does not infer that.

```json
{
  "name": "Search items (optional filters)",
  "method": "GET",
  "path": "/v1/items",
  "query": { "q": "{{q}}", "page": "1", "count": "{{count|20}}" },
  "capture": { "firstItemId": "$[0].id" }
}
```


## Command reference

| Command | What it does |
|---|---|
| `init [--force]` | Create `.claude/api/` (config + env), update `.gitignore`, propose `host` |
| `send METHOD PATH [--body JSON\|@file] [--query k=v]... [--header Name:value]... [--auth name] [--capture var=$.a.b[0]]... [--save name] [--var k=v]... [--full] [--timeout SEC] [--allow-remote]` | Ad-hoc request |
| `run <name\|path.json> [--var k=v]... [--full] [--timeout SEC] [--allow-remote]` | Saved request |
| `list` / `show <name>` | Saved requests |
| `env show` / `env set k=v...` | Variables (`baseUrl` is special) |
| `history [-n N]` | Recent calls |
| `host status\|restart\|logs [-n N]` | Local dev server |
| `seed [--rotate]` | Project seed hook |

`--timeout` defaults to 60 seconds.


## On disk

```
.claude/api/
  config.json        versioned, no secrets
  env.local.json     secrets, gitignored: {"baseUrl"?: "...", "vars": {...}}
  requests/**/*.json versioned
  .last/             gitignored: history.jsonl, host.json, host.log, <name>.json
```

`host restart` is POSIX-first (PID + process group + `pgrep`). On Windows it falls back to `taskkill` on the saved PID only, and `processPatterns` are not applied — prefer running everything inside the container/WSL where the API runs.
