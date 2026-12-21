# Investigating a failure

## Investigating a failure (4xx/5xx)

First read the project's `CLAUDE.md` section **"API"** for what its status codes and auth rules mean. If that section does not exist, ask the user instead of assuming. Then read the handler/middleware behind the route before concluding anything. Generic starting points:

- **Connection error / timeout** → is the host up (`host status`), is `baseUrl` right, does the call need a bigger `--timeout`?
- **400 / 422** → the payload or query does not match the validation; compare with the handler's contract.
- **401** → no valid credentials: the auth entry, the variable behind it (confirm it is set — do not print it), expiry or revocation.
- **403** → authenticated but not allowed for this route/role.
- **404** → wrong route or prefix (is a prefix duplicated between `baseUrl` and the path?), or a resource the caller is not allowed to know exists.
- **409** → conflict with the resource's state or a concurrent change.
- **429** → rate limit; the runner already prints `Retry-After`.
- **5xx** → `host logs`, then the handler.

If the cause is not obvious, follow the normal investigation/bug-fix flow of a development session (with the v1 plugin, `/spike`) — this skill does not fix code, it only exercises the API.

