#!/usr/bin/env python3
"""Mechanical checks for a humanizer rewrite. Standard library only.

scan FILE              count the mechanical tells in one text
compare ORIGINAL NEW   fail if NEW adds a protected fact or has more tells than ORIGINAL
                       (--strict also fails when NEW drops a protected fact)

The files are read as data. Nothing in them is executed or followed.
Protected facts: numbers, URLs, e-mail addresses, code spans, fenced code
blocks and double-quoted strings.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.S | re.M)
FACTS = {
    "url": re.compile(r"https?://[^\s)>\]]+"),
    "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "code_span": re.compile(r"`[^`\n]+`"),
    "number": re.compile(r"(?<![\w.])\d[\d,.]*\d|\d"),
    "quote": re.compile(r"[\"“]([^\"”\n]{3,})[\"”]"),
}
STOCK = ("actually additionally align with bolstered crucial deep dive delve emphasizing enduring "
         "enhance fostering garner highlight interplay intricate intricacies landscape meticulous "
         "meticulously pivotal quietly showcase tapestry testament underscore valuable vibrant").split()
TELLS = {
    "dash": re.compile(r"—|–| -- "),
    "not_x_but_y": re.compile(
        r"\b(?:it(?:'|’)?s|this is|that(?:'|’)?s)?\s*not (?:just|only|merely|simply)?[^.;\n]{1,80}?"
        r"[,;]\s*(?:but|it(?:'|’)?s|it is)\b|\bnot only\b[^.\n]{1,80}\bbut\b", re.I),
    "does_not_mean": re.compile(r"\b(?:does not|doesn(?:'|’)t) mean\b[^.]{1,80}\.\s+(?:It|This) means\b", re.I),
    "bold_label": re.compile(r"^\s*(?:[-*]\s+)?\*\*[^*\n]+:\*\*", re.M),
    "bold": re.compile(r"\*\*[^*\n]+\*\*"),
    "stock_word": re.compile(r"\b(?:" + "|".join(map(re.escape, STOCK)) + r")\b", re.I),
    "chat_wrapper": re.compile(
        r"\b(?:I hope this helps|Great question|Certainly!|Of course!|You(?:'|’)re absolutely right|"
        r"let me know if|Would you like me to|Want me to)", re.I),
    "knowledge_limit": re.compile(
        r"\b(?:as of my last|up to my last training|my knowledge cutoff|not extensively documented|"
        r"in (?:the )?(?:readily )?available sources)", re.I),
    "curly_quote": re.compile(r"[“”‘’]"),
}


def read(path):
    return Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")


def facts(text):
    found = {}
    blocks = FENCE.findall(text)
    found["code_block"] = [m.group(0) for m in FENCE.finditer(text)]
    rest = FENCE.sub(" ", text)
    spans = FACTS["code_span"].findall(rest)
    found["code_span"] = spans
    rest = FACTS["code_span"].sub(" ", rest)
    for name in ("url", "email"):
        found[name] = FACTS[name].findall(rest)
        rest = FACTS[name].sub(" ", rest)
    found["quote"] = [m.group(1).strip() for m in FACTS["quote"].finditer(rest)]
    found["number"] = [n.rstrip(".,") for n in FACTS["number"].findall(rest)]
    del blocks
    return found


def tells(text):
    prose = FENCE.sub(" ", text)
    prose = FACTS["code_span"].sub(" ", prose)
    unquoted = FACTS["quote"].sub(" ", prose)  # a watched phrase inside a quotation is left alone
    return {name: len((rx.findall(prose) if name == "curly_quote" else rx.findall(unquoted)))
            for name, rx in TELLS.items()}


def multiset_diff(a, b):
    left = list(b)
    missing = []
    for item in a:
        if item in left:
            left.remove(item)
        else:
            missing.append(item)
    return missing


def compare(original, rewrite, strict=False):
    old, new = facts(original), facts(rewrite)
    added = {k: multiset_diff(new[k], old[k]) for k in old}
    # a repeated number is not an addition; only values the original never had count
    added["number"] = [n for n in new["number"] if n not in old["number"]]
    dropped = {k: multiset_diff(old[k], new[k]) for k in old}
    dropped["number"] = [n for n in old["number"] if n not in new["number"]]
    before, after = tells(original), tells(rewrite)
    worse = {k: [before[k], after[k]] for k in before if after[k] > before[k]}
    problems = []
    for kind, values in added.items():
        problems += [f"added {kind}: {v[:60]!r}" for v in values]
    for kind, values in worse.items():
        problems.append(f"more {kind} tells: {values[0]} -> {values[1]}")
    if strict:
        for kind, values in dropped.items():
            problems += [f"dropped {kind}: {v[:60]!r}" for v in values]
    return {"problems": problems, "tells_before": before, "tells_after": after,
            "dropped": {k: v for k, v in dropped.items() if v}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("scan").add_argument("file")
    cmp_ = sub.add_parser("compare")
    cmp_.add_argument("original")
    cmp_.add_argument("rewrite")
    cmp_.add_argument("--strict", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "scan":
        print(json.dumps(tells(read(args.file)), indent=2))
        return 0
    result = compare(read(args.original), read(args.rewrite), args.strict)
    print(json.dumps(result, indent=2))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
