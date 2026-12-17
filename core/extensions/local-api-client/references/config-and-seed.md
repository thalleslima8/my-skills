# Configuration, seed hook and variables

## `config.json` (versioned, no secrets)

```json
{
  "baseUrl": "http://localhost:7071/api",
  "localHosts": ["localhost", "127.0.0.1", "::1"],
  "defaultAuth": "apikey",
  "auth": {
    "apikey": { "var": "apiKey", "header": "Authorization", "format": "ApiKey {value}" },
    "bearer": { "var": "bearerToken", "header": "Authorization", "format": "Bearer {value}" },
    "none": null
  },
  "host": {
    "cwd": "src/MyApp.Functions",
    "start": ["func", "host", "start", "--port", "7071"],
    "healthUrl": "http://localhost:7071/",
    "processPatterns": ["func host start", "MyApp.Functions.dll"],
    "sourceGlobs": ["src/**/*.cs"],
    "sourceIgnore": ["**/obj/**", "**/bin/**"],
    "startTimeoutSec": 180
  },
  "seed": { "command": ["python3", ".claude/api/seed.py"] }
}
```

- `baseUrl` — every request path is appended to it. Include any route prefix here (a stack that serves under `/api` puts `/api` in `baseUrl` and the request paths start at `/v1/...`). `env.local.json` may carry its own `baseUrl` as a per-machine override; `env set baseUrl=...` writes there.
- `localHosts` — hosts `send`/`run` accept without `--allow-remote` (default `localhost`, `127.0.0.1`, `::1`).
- `auth` — name → `{var, header, format}`; the header value is `format` with `{value}` replaced by the variable `var`. `none` (or `null`) sends nothing. `defaultAuth` applies when a request does not name one.
- `host` (optional) — `cwd` (relative to the project root), `start` (argv, no shell), `healthUrl` (default: `baseUrl`), `processPatterns` (for `pgrep -f`; keep them specific to this project, they can kill matching processes), `sourceGlobs`/`sourceIgnore` (relative to the root; with no `sourceGlobs`, `host status` never warns that the process is outdated), `startTimeoutSec` (default 180).
- `seed` (optional) — the hook, below.

Without `host` or `seed`, those commands answer "not configured in this project — see `init`".


## Seed hook

`seed.command` is an argv the **project** provides. `api.py seed` runs it from the project root (adding `--rotate` if asked) and expects a JSON object on stdout: `{"baseUrl"?: "...", "vars": {"name": "value", ...}}`. The runner merges it into `env.local.json` and prints the result masked. Contract:

- the command must refuse a non-local target on its own; the runner also refuses to run it when `baseUrl` is not local, and refuses a non-local `baseUrl` in its output;
- progress messages go to stderr — stdout is only the JSON;
- exit code ≠ 0 fails `seed` and shows the command's stderr.

If `seed` is not configured and the user needs local dev data, say how to add the hook; do not write database access into this skill.


## Variable syntax (`{{...}}`)

- `{{name}}` — from `env.local.json` or `--var name=value` at `send`/`run` time. If it is missing the runner **refuses and names exactly which variable is missing** — it never sends the literal placeholder.
- `{{name|default}}` — uses `default` when `name` is not defined (e.g. `{{count|20}}`).
- `{{$guid}}` / `{{$now}}` — a new GUID / UTC ISO-8601 timestamp on every execution.
- In a **query** value (never in path or body), a lone `{{name}}` with no value available means "optional parameter, omit it" instead of an error.

