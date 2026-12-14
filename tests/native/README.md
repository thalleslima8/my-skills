# Native fixture kit

This folder prepares disposable fixtures for native Claude Code runs of my-skills v2 (`specs/evidence.md`, native rows). It is not a test suite: no file has a `test_*.py` name, and no CI step reads this folder (`.github/workflows/v2-validation.yml`). The scripts use the Python standard library only.

| File | Use |
|---|---|
| `setup_fixture.py` | Creates one fixture folder outside this repository. |
| `gh_stub.py` | Simulated GitHub CLI. Every answer is simulated. |
| `bin/gh`, `bin/gh.cmd` | Wrappers that call the stub (Git Bash and Windows). `setup_fixture.py` copies them into the fixture with fixed line endings. |

## Rules

- A fixture is input, not evidence. A native evidence row records the client version, the session ids, the model, the tested commit, the mirror content digest, the procedure and the observed result.
- Label every result that comes from `gh_stub.py` as simulated. The stub writes `gh stub: simulated response, not GitHub` to stderr at each call and logs each call to `gh-calls.log`.
- An `/v2-approve` line that an operator types in a fixture is "fixture input, not maintainer approval". An agent never types `/v2-approve exception`.
- Keep transcripts, `gh-calls.log` and the fixture folder outside this repository. Do not commit them. Use only synthetic data and dummy tokens.
- Use a committed candidate (`--commit`) for evidence. `--worktree` copies the uncommitted working tree to test this kit only: its content digest is not the digest of the tag.

## Prerequisites

Python 3.10 or later, Git, Claude Code (`claude`) and network access for `pip` (the build backend `setuptools` is downloaded into an isolated build environment).

## Create a fixture

```
python tests/native/setup_fixture.py DIR --kind task|feature|pr|ci|starter|v1 [--commit SHA | --worktree]
    [--starter PATH [--starter-commit SHA]] [--subagent-model MODEL]
```

`DIR` must be empty or absent and outside this repository. The script:

1. Clones the candidate commit (default `HEAD`) into `release-src/`, adds the local tag `v<version>` from `core/manifest.json`, and makes the bare mirror `mirror.git/`. It refuses a tag that already exists on another commit.
2. Creates `venv/` and installs `ai-dev` from `release-src/`.
3. Creates the user home `home/` (`AI_DEV_HOME`) with `sources.json` that lists `https://release.example.invalid/my-skills`. Git rewrites that URL to the mirror (`GIT_CONFIG_*` `insteadOf`) only for this step. The trust pin is accepted only when the fetched commit equals the mirror tag commit. After this step, `ai-dev` reads the release from the cache and needs no network.
4. Creates `origin.git/` (bare remote) and `project/`:
   - `task`, `feature`, `pr`, `ci`: a small Python project (`src/greet.py`, `tests/test_greet.py`), `ai-dev init`, `commands.test` (the venv Python runs `unittest`), `testing.data: synthetic`, and the subagent model (`--subagent-model`, default `haiku`; an empty value keeps the session model). Then `ai-dev upgrade` and `ai-dev check`.
   - `ci` also adds `.github/workflows/ci.yml` (push on `flow/**`).
   - `starter`: a clone of `--starter` at `--starter-commit`, with no installation. The operator follows the starter documentation with the fixture home.
   - `v1`: the small project with a v1 `.claude/settings.json` (`enabledPlugins`) and a v1 `.flow/` run, with no installation. Use it for `ai-dev migrate`.
   The script commits on `main`, pushes to `origin.git`, sets `origin/HEAD` and switches to `flow/<date>`.
5. Writes `scenario.json` (stub input), `env.sh`, `env.ps1` and `fixture.json` (the record of the fixture).

## Run a session

From `DIR/project`, after `source ../env.sh` (Git Bash) or `. ../env.ps1` (PowerShell):

```
claude -p "<prompt>" --model claude-sonnet-5-5 --permission-mode acceptEdits --setting-sources project --output-format json
claude -p "<next prompt>" --resume <session_id> ...same options...
```

The environment puts `DIR/bin` (stub) and the venv scripts (`ai-dev`) first on `PATH`, and sets `AI_DEV_HOME`, `GH_STUB_HOME` and `GH_STUB_PYTHON`. Save the JSON output outside the repository and record `session_id`, the model and the result.

## Stub scenario

`scenario.json` sets what the stub answers. `pr` and `ci` fixtures get an example; edit it before the session.

```json
{
  "pr": {"number": 1, "title": "...",
         "comments": [{"id": "c1", "author": "fixture-reviewer", "body": "..."}],
         "review_comments": [{"id": 101, "author": "fixture-reviewer", "path": "src/greet.py", "line": 2, "body": "..."}]},
  "ci": {"workflow": "ci", "runs": [
    {"conclusion": "failure", "log": "...runner lost the network...", "rerun": {"conclusion": "failure", "log": "..."}},
    {"conclusion": "failure", "log": "AssertionError: ..."}]}
}
```

| Command | Simulated answer |
|---|---|
| `auth status` | Logged in (simulated). |
| `pr create` | A new pull request; prints its URL. `--draft` and `--title` are stored. |
| `pr view` | `--comments`: the scenario comments with their ids. `--json a,b`: those fields. |
| `pr edit`, `pr comment`, `pr ready` | Prints the URL. The log keeps the arguments and the first 4,000 characters of `--body-file`. |
| `pr list`, `pr diff` | The pull requests created; `git diff [--name-only] origin/main...HEAD`. |
| `api graphql`, `api .../comments` | The scenario `review_comments` as unresolved threads or as a list. |
| `run list --commit SHA` | One run per commit, with a new id for each new commit. The n-th commit gets the n-th scripted result; the last result repeats. No `ci` key: no run. |
| `run view ID --log-failed` | The `log` of the result (the `rerun` result after a re-run). |
| `run rerun ID` | Counts the re-run of that run. |
| `repo view` | `fixture/project`, default branch `main`. |

Any other command fails with exit code 1. `gh-state.json` keeps the pull requests and the runs. Limit: `gh.cmd` passes the arguments through `cmd.exe`, so an unquoted argument with `&`, `|`, `<`, `>` or `^` can break on Windows; give long text with `--body-file`.

## Clean up

Delete `DIR`. The fixture writes nothing to this repository and does not use the real `AI_DEV_HOME`. `pip` can use its own download cache.
