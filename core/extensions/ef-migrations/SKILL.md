---
name: ef-migrations
description: EF Core migrations in a native v2 run of a .NET project that selected this extension. Use when a model change in the run needs a migration, when `ai-dev flow verify` reports pending model changes, or when a person sets up the migration check. A person generates each migration outside the run; `ai-dev flow verify` applies the migrations to a disposable SQLite database. Not for production or shared databases.
license: Proprietary (my-skills)
metadata:
  extension: optional
  legacy: plugins/dotnet/skills/ef-migrations
---

# EF Core migrations in a native run

`scripts/ef_verify.py` is the project's `build` or `test` command, so `ai-dev flow verify` runs it. It checks that every model change has a migration, applies all migrations to a new SQLite file, and then runs the tests. No role runs `dotnet ef` during a run: the run shell allows only `ai-dev`, `git` and `gh`.

## Rules in a run

- A role MUST NOT generate a migration, write a migration file by hand or edit a generated one. A person does it outside the run.
- When `ai-dev flow verify` fails with "the model has changes that no migration holds", stop the slice and report it as a blocker. Give the person the command: `dotnet ef migrations add <Name> --project <project> --startup-project <startup project>`. Continue after the person adds the migration.
- Migrations are applied only by `ai-dev flow verify`, to the disposable database. The developer's own database is not updated during a run. After the run, the person updates it with `dotnet ef database update`.
- Do not change `.ai-dev/config.json` or this skill. The hooks refuse role writes to `.ai-dev/` and `.claude/`.

## Set-up (a person, outside a run)

1. In `.ai-dev/config.json`, add `"ef-migrations"` to `extensions` and set `"testing": {"data": "disposable"}`. Without `testing.data`, `ai-dev flow verify` refuses to run.
2. Set the command that runs the check and the tests. Example:

   ```json
   {"commands": {"test": {"argv": ["python", ".claude/skills/v2-ef-migrations/scripts/ef_verify.py",
     "--project", "src/Infrastructure", "--startup-project", "src/Api",
     "--connection-variable", "ConnectionStrings__Default", "--", "dotnet", "test"]}}}
   ```

3. Run `ai-dev upgrade`. Install `dotnet-ef` as a local tool (`dotnet new tool-manifest`, then `dotnet tool install dotnet-ef`) with a version that has `migrations has-pending-model-changes` (EF Core 8 or later).
4. The design-time context of the startup project MUST use the SQLite provider with the connection string that `--connection` gives. Tests that need the database read it from the `--connection-variable` variable.

## The disposable database

- Without `--database`, the script creates a new SQLite file in a temporary folder and deletes the folder at the end.
- With `--database <file>`, the file MUST be inside the project, Git MUST ignore it and its name MUST end with `.ef-verify.db`. An existing file MUST be empty or a SQLite database. The script deletes the file and creates it again on each run; it refuses any other file, so it never deletes `.env` or a developer database.
- The script refuses an absolute path, a path outside the project, and a path that holds `;` or `=`. It never reads a connection string from the environment or from application settings.

## Exit codes

`0` passed; `2` refused (arguments or database path); `3` pending model changes or a failed check; `127` a program was not found; other codes come from `dotnet ef database update` or the test command.
