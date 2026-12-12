#!/usr/bin/env python3
"""Check the format of one grill-me round. Standard library only.

check_round.py FILE   every question is numbered once, in order, and carries a recommended answer.

Format: a line `❓ **Qn** - ...` opens a question and a line `➡️ ...` gives the recommendation.
Exit code 1 and one line per problem when a question lacks its recommendation.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

QUESTION = re.compile(r"^❓\s*\*\*Q(\d+)\*\*\s*-\s*\S", re.M)
ANSWER = re.compile(r"^➡️?\s*\S", re.M)


def problems(text):
    text = text.replace("\r\n", "\n")
    marks = list(QUESTION.finditer(text))
    if not marks:
        return ["no question found"]
    found = []
    numbers = [int(m.group(1)) for m in marks]
    if numbers != list(range(1, len(numbers) + 1)):
        found.append(f"questions are not numbered 1 to {len(numbers)} in order: {numbers}")
    for index, mark in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(text)
        block = text[mark.end():end]
        if len(ANSWER.findall(block)) != 1:
            found.append(f"Q{mark.group(1)} needs exactly one recommended answer")
    return found


def main(argv=None):
    path = (argv or sys.argv[1:])[:1]
    if not path:
        print(__doc__)
        return 2
    found = problems(Path(path[0]).read_text(encoding="utf-8"))
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
