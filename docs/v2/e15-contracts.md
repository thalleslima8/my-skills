# E15 proposed contracts: project configuration and lockfile

Status: **DIRECTION SELECTED by the integration decision on PR #1, PARTLY
IMPLEMENTED.** `ai-dev fetch`, the verified cache and first-use confirmation
exist (rules 4, 6, 8). The CLI does not read project configuration or lockfiles
yet, and the schemas below do not have the refinements of that decision.
Consumers can plan against them and must not ship them.

## Files in a project

| File | Owner | Content | Schema |
|---|---|---|---|
| `.ai-dev/config.json` | project | requested version and adapters | `proposals/e15-config.schema.json` |
| `.ai-dev/lock.json` | CLI | resolved identity and managed file digests | `proposals/e15-lock.schema.json` |

Both files are committed. Examples are in `proposals/examples/`.

## Rules

1. `version` is an exact version. Ranges are not accepted.
2. Identity is the commit and the SHA-256 of the canonical content, not the
   tag. A tag that resolves to another commit than the lock is an error.
3. The content digest is the SHA-256 of one line per file, `<sha256>  <path>`,
   sorted by path, for `ai-dev`, `adapters/`, `cli/` and `core/`, over the Git
   blob bytes. Links, submodules, unsafe names and case collisions are refused.
4. Network access happens only in `ai-dev fetch <version>` and `upgrade --to`,
   from sources in a user-level allow list. A project file cannot add a source.
5. `check`, `rollback` and installation of a cached version work offline.
6. The CLI verifies the digest before it imports or renders cached content.
7. `--dry-run` does not change the project. An upgrade dry run needs a cached
   version, so it does not use the network.
8. The cache is per user, keyed by content digest, and never changed in place.
9. The CLI is an installable package (`pipx` or `uv`). Framework versions are
   cache content, so two projects can use different versions with one CLI.

## Release trust

A commit and digest in the lock protect later installs, not the first one. For
the first resolution, the options are: show the commit and digest for human
confirmation, or require a signed tag from a trusted signer. This needs a
maintainer decision.

## Migration from the current manifest

`.ai-dev/manifest.json` (format 1) holds `release`, `adapters` and `files`.
`upgrade` shows a preview, writes `config.json` and `lock.json`, and removes the
manifest in one transaction with a rollback record. A `2.0.0-dev` manifest has
no commit: the user must name the source version. The CLI does not guess it.

## Decisions for the maintainer

1. Git as the content source and network access in `fetch` and `upgrade --to`.
2. Python package for the CLI, and `pipx` or `uv` as a prerequisite.
3. First-resolution trust: confirmation or signed tags.
