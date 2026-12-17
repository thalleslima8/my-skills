#!/usr/bin/env python3
"""Verification command of the `ef-migrations` extension (D4, DA-042).

Standard library only. The project sets this script as its `build` or `test` command in
`.ai-dev/config.json`, so `ai-dev flow verify` runs it. It does these steps in order and stops
at the first failure:

  1. `dotnet ef migrations has-pending-model-changes`: a model change without a migration fails.
  2. `dotnet ef database update --connection "Data Source=<file>"`: applies every migration to a
     new SQLite file. The file is a temporary file, or a `--database` path that Git ignores, whose
     name ends with `.ef-verify.db`, and that is absent, empty or a SQLite database.
  3. The test command after `--`, if there is one.

It never generates a migration, and it never reads a connection string from the environment or
from application settings.

Usage: python ef_verify.py --project DIR --startup-project DIR [--database FILE]
                           [--connection-variable NAME] [-- TEST COMMAND ...]
"""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

PENDING = 3
REFUSED = 2
NOT_FOUND = 127
VARIABLE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
SUFFIX = ".ef-verify.db"  # only a file with this name is deleted: never `.env` or a developer database
SQLITE_HEADER = b"SQLite format 3\x00"


def run(argv, environment=None):
    """Run one program without a shell; its output goes to this process's output."""
    program = shutil.which(argv[0])
    if program is None:
        print(f"ef-migrations: {argv[0]} was not found", file=sys.stderr)
        return NOT_FOUND
    return subprocess.run([program, *argv[1:]], stdin=subprocess.DEVNULL, env=environment).returncode


def parse(argv):
    parser = argparse.ArgumentParser(prog="ef_verify.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--project", required=True, help="folder of the project that holds the migrations")
    parser.add_argument("--startup-project", required=True, help="folder of the startup project")
    parser.add_argument("--database", help=f"SQLite file inside the project that Git ignores, named *{SUFFIX}; default: a temporary file")
    parser.add_argument("--connection-variable", help="environment variable that gives the connection string to the test command")
    parser.add_argument("test", nargs=argparse.REMAINDER, help="test command after --")
    options = parser.parse_args(argv)
    if options.test[:1] == ["--"]:
        options.test = options.test[1:]
    return options


def refuse(message):
    print("ef-migrations: refused: " + message, file=sys.stderr)
    return REFUSED


def database_error(path, root):
    """Return why `path` is not a disposable database file, or None."""
    if ";" in path or "=" in path:
        return "the database path must not hold ';' or '='"
    candidate = Path(path)
    if candidate.is_absolute():
        return "give the database path relative to the project"
    try:
        (root / candidate).resolve().relative_to(root.resolve())
    except ValueError:
        return "the database path must stay inside the project"
    if not candidate.name.lower().endswith(SUFFIX) or len(candidate.name) == len(SUFFIX):
        return f"the database file name must end with {SUFFIX!r}, so the script never deletes another file"
    target = root / candidate
    if target.is_symlink() or (target.exists() and not target.is_file()):
        return "the database path must name a regular file, not a link or a folder"
    if target.is_file() and target.stat().st_size:
        with open(target, "rb") as handle:
            if handle.read(len(SQLITE_HEADER)) != SQLITE_HEADER:
                return "the existing database file is not a SQLite database; the script does not delete it"
    if run(["git", "check-ignore", "-q", "--", candidate.as_posix()]) != 0:
        return "Git must ignore the database file; add it to .gitignore or omit --database"
    return None


def verify(options, root, folder):
    if options.connection_variable and not VARIABLE.fullmatch(options.connection_variable):
        return refuse("the connection variable name must be letters, digits and '_'")
    if options.database:
        error = database_error(options.database, root)
        if error:
            return refuse(error)
        database = (root / options.database).resolve()
    else:
        database = Path(folder) / "ef-verify.db"
    database.parent.mkdir(parents=True, exist_ok=True)
    database.unlink(missing_ok=True)
    projects = ["--project", options.project, "--startup-project", options.startup_project]
    if run(["dotnet", "ef", "migrations", "has-pending-model-changes", *projects]) != 0:
        print("ef-migrations: the model has changes that no migration holds, or the check failed (see above). "
              "A person generates the migration outside the run with `dotnet ef migrations add <Name>`, "
              "then the run continues.", file=sys.stderr)
        return PENDING
    connection = f"Data Source={database}"
    code = run(["dotnet", "ef", "database", "update", *projects, "--no-build", "--connection", connection])
    if code != 0 or not options.test:
        return code
    environment = dict(os.environ)
    if options.connection_variable:
        environment[options.connection_variable] = connection
    return run(options.test, environment)


def main(argv=None):
    options = parse(sys.argv[1:] if argv is None else argv)
    with tempfile.TemporaryDirectory(prefix="ef-verify-") as folder:
        return verify(options, Path.cwd(), folder)


if __name__ == "__main__":
    sys.exit(main())
