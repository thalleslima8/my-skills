#!/usr/bin/env python3
"""Find the file that holds the project instructions.

  instruction_layout.py <directory>            read-only layout of a project
  instruction_layout.py --template <empty-dir> fetch the starter template at
                                               one commit and print its layout
"""
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

TEMPLATE = "repos/thalleslima8/ai-starter-kit"
IMPORT_LINES = ("@AGENTS.md", "@./AGENTS.md")
MENTION = re.compile(r"(?<![\w`])@(?:\./)?AGENTS\.md(?![\w/-])")
FENCE = re.compile(r" {0,3}(`{3,}(?=[^`]*$)|~{3,})")
INLINE = re.compile(r"(`+)(?:(?!\1).)+?\1|<!--")


def is_link(info):
    # 0x20000000 is the Windows name-surrogate bit (symlinks and junctions).
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_reparse_tag", 0) & 0x20000000)


def refuse_redirected(root):
    """The folder and every ancestor must be real folders, not links or junctions."""
    for folder in [root, *root.parents]:
        if is_link(os.lstat(folder)):
            raise ValueError(f"{folder} is a link; use the real path")


def regular_file(path):
    """True or False for presence. Links, folders and access errors raise."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    if is_link(info):
        raise ValueError(f"{path.name} is a link; resolve it by hand")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"{path.name} is not a regular file")
    return True


def active_lines(text):
    """Yield the Markdown text outside comments, code blocks and code spans."""
    fence, comment = None, False
    for line in text.splitlines():
        if fence:
            closing = line.strip()
            if (len(line) - len(line.lstrip(" ")) <= 3 and closing.startswith(fence)
                    and not closing.strip(fence[0])):
                fence = None
            continue
        if not comment:
            opened = FENCE.match(line)
            if opened:
                fence = opened.group(1)
                continue
            if line.startswith(("    ", "\t")):
                continue
        kept, rest = "", line
        while rest:
            if comment:
                end = rest.find("-->")
                if end < 0:
                    break
                comment, rest = False, rest[end + 3:]
                continue
            found = INLINE.search(rest)
            if not found:
                kept += rest
                break
            kept += rest[:found.start()]
            comment = found.group(0) == "<!--"
            # A placeholder keeps text around a removed span from joining.
            kept += " "
            rest = rest[found.end():]
        yield line if kept == line else " " + kept
    if fence or comment:
        raise ValueError("CLAUDE.md has an unclosed code fence or comment")


def instruction_file(root):
    """Return "CLAUDE.md", "AGENTS.md" or None (no instructions yet)."""
    root = Path(root).absolute()
    if not root.is_dir():
        raise ValueError("not a directory")
    refuse_redirected(root)
    claude, agents = root / "CLAUDE.md", root / "AGENTS.md"
    has_claude, has_agents = regular_file(claude), regular_file(agents)
    exact = other = False
    if has_claude:
        for line in active_lines(claude.read_text(encoding="utf-8-sig")):
            if line.rstrip() in IMPORT_LINES:
                exact = True
            elif MENTION.search(line):
                other = True
    if other:  # also when the exact line is present: the layout would be ambiguous
        raise ValueError("CLAUDE.md mentions @AGENTS.md in an unsupported form")
    nested = root / ".claude" / "CLAUDE.md"
    if regular_file(nested) and any(MENTION.search(l) for l in active_lines(
            nested.read_text(encoding="utf-8-sig"))):
        raise ValueError(".claude/CLAUDE.md also refers to AGENTS.md; the layout is ambiguous")
    if exact:
        if not has_agents:
            raise ValueError("CLAUDE.md imports AGENTS.md, which is missing")
        return "AGENTS.md"
    if has_agents:
        raise ValueError("AGENTS.md exists but CLAUDE.md does not import it")
    return "CLAUDE.md" if has_claude else None


def gh_api(path, accept):
    run = subprocess.run(["gh", "api", path, "-H", "Accept: " + accept],
                         capture_output=True)
    return run.returncode, run.stdout, run.stderr.decode("utf-8", "replace")


def fetch_template(destination, api=gh_api):
    """Write the template files of one commit; return (commit, layout)."""
    destination = Path(destination)
    if not destination.is_dir() or any(destination.iterdir()):
        raise ValueError("give an existing empty directory")
    code, out, err = api(TEMPLATE + "/commits/HEAD", "application/vnd.github.sha")
    commit = out.decode("ascii", "replace").strip()
    if code or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("cannot resolve the template commit: " + err.strip())
    files = {}
    for name in ("CLAUDE.md", "AGENTS.md"):
        code, out, err = api(f"{TEMPLATE}/contents/{name}?ref={commit}",
                             "application/vnd.github.raw+json")
        if not code:
            files[name] = out
        elif name == "CLAUDE.md" or "(HTTP 404)" not in err:
            # Only a 404 means "absent". Network and access errors stop.
            raise ValueError(f"cannot fetch {name}: {err.strip()}")
    for name, data in files.items():
        (destination / name).write_bytes(data)
    return commit, instruction_file(destination)


def main(argv):
    try:
        if len(argv) == 2 and argv[0] == "--template":
            commit, layout = fetch_template(argv[1])
            print(f"{commit} {layout}")
        elif len(argv) == 1:
            print(instruction_file(argv[0]) or "none")
        else:
            raise ValueError("usage: instruction_layout.py [--template] <directory>")
    except (OSError, ValueError) as error:
        print(f"instruction_layout: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
