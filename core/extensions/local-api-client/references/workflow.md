# Typical flow and runner invocation

## Running the runner

Every call is:

```bash
python3 "<base directory of this skill>/scripts/api.py" <command> ...
```

Claude Code prints "Base directory for this skill: …" when the skill loads — use that absolute path, so the call works from any directory. Below, `api.py` stands for that full command.

- **Interpreter:** try `python3`, then `python`, then `py -3` (`--version` is enough to check) and use the first that works for every call. Windows machines often have none. The API normally runs inside a Dev Container/WSL/VM — run the runner in that environment, where Claude Code usually is too. If there is no Python anywhere, say so and ask; do not install one on your own.
- **Project root:** `--root DIR` (before or after the command) > `$CLAUDE_PROJECT_DIR` > the nearest directory above the current one that contains `.claude/` or `.git`. Pass `--root` when the shell is not inside the project.
- **Errors:** usage/environment problems print `ERROR: ...` on stderr and exit with code 2. An HTTP 4xx/5xx is **not** an error of the tool — it is printed like any other response.


## Typical flow

0. **First time in a project — no `.claude/api/config.json`:** run `api.py init`. It creates `.claude/api/` with `config.json` and `env.local.json` (mode 600), adds `.claude/api/env.local.json` and `.claude/api/.last/` to `.gitignore` (idempotent), and proposes a `host` block from the detected stack (`host.json` → Azure Functions `func host start`; a web `*.csproj` → `dotnet run`; `package.json` with a `dev` script → `npm run dev`; otherwise none). **Show the user what it proposed** (`baseUrl`, `defaultAuth`, `auth`, `host`) and adjust `config.json` with them before relying on it. It never overwrites an existing `config.json` without `--force`, and an older `.claude/api/` (with `requests/` and `env.local.json`) is left as is.

1. **First call of the session / suspected stale host** (only if `host` is configured):
   ```bash
   api.py host status
   ```
   On "DOWN", or the warning that source files are newer than the host start, run `api.py host restart`. It stops the previous process (the PID saved in `.last/host.json`, plus `host.processPatterns` as backup), starts `host.start`, polls `host.healthUrl` until it answers (`startTimeoutSec`) and, if the process dies while starting, prints the last log lines. Never assume "it must already be up". `api.py host logs -n 50` shows the log.

2. **No credentials/tenant/ids for local dev yet, or the local database was reset** (only if `seed` is configured):
   ```bash
   api.py seed            # add --rotate to ask the hook for a fresh credential
   ```
   Runs the project's own seed command and merges what it prints into `env.local.json`. See "Seed hook" below.

3. **See what is already there:**
   ```bash
   api.py list            # saved requests
   api.py env show        # baseUrl + variables (secrets masked)
   ```

4. **Hit a route ad hoc:**
   ```bash
   api.py send GET /v1/items --query count=5
   api.py send POST /v1/items/{{itemId}}/notes --body '{"text":"hello"}' --header 'X-Trace: 1'
   api.py send POST /v1/items --body @payload.json --timeout 120
   ```
   `--auth <name>` picks an entry of the `auth` map in `config.json` (default: `defaultAuth`); `--auth none` sends no credentials. The credential is read from the variable that entry names (e.g. `env set bearerToken=<jwt>`). Paths are relative to `baseUrl`.

5. **When the user asks to keep the call** ("guarda essa request", "deixa pronto pra eu rodar de novo"): repeat the `send` with `--save name/of/request` (subfolders allowed) — it writes `.claude/api/requests/name/of/request.json` with **no secrets, only `{{variables}}`**, and warns if a header/query/body field with a sensitive name holds a fixed value. Replay with:
   ```bash
   api.py run group/request
   api.py run group/request --var itemId=<other-id>
   ```

6. **Chain a flow (create → fetch)** by capturing a response field for the next call: `--capture var=$.path.in.response` on `send`, or `"capture": {"itemId": "$.id"}` in the saved JSON. The value goes to `env.local.json` and is available as `{{itemId}}` in the next request. It only captures from a 2xx response with a JSON body — on an error it warns and leaves the variable untouched. Paths are a mini-JSONPath: `$.a.b[0].c`, `$[0].id`.

7. **After every call** the runner prints method + URL, status, time in ms, content-type, `Retry-After` when present, and the body (JSON indented, truncated at 4000 chars — `--full` disables that). It writes `.claude/api/.last/<name>.json` and appends to `.claude/api/.last/history.jsonl`. Review without repeating the call: `api.py history -n 20`. Redirects are shown, **not followed**.

