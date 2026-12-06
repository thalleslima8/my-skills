# Guardrails

## Guardrails (do not work around them)

- **Local only by default.** `send`/`run` refuse a `baseUrl` whose host is not in `localHosts`. Only when the user explicitly and unambiguously authorizes a remote environment **in that same turn**, pass `--allow-remote` and point `baseUrl` there with `env set baseUrl=...` — then set it back to the local URL afterwards. Never do this on your own. `seed` never runs against a remote target.
- **Secrets stay out of the repo and out of your reply.** `env.local.json` (mode 600) and `.last/` are gitignored. Any key matching `secret|token|password|api-key|authorization` is masked (`ABCD…(64 chars)`) in `env show`, `history` and everything written to `.last/`, including query-string parameters of the URL. Never paste a full ApiKey/token into your answer to the user — say it "is set" instead. Never put a real secret in a saved request; use a `{{variable}}`.
- **Do not commit** anything for the user, and do not edit `env.local.json` by hand — use `env set`.

