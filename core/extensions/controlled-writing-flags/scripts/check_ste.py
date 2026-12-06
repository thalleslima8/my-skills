#!/usr/bin/env python3
"""Find the Simplified Technical English flags that a program can find. Standard library only.

check FILE [--language en|pt]     report flags per sentence
diff ORIGINAL NEW [--language ..] report flags only on lines that NEW changed or added

Flags found: V1 ambiguous word, V2 complex tense, V7 sentence length, V8 phrasal verb,
V9 nominalized action, V10 semicolon, V11 hedge stack, V12 marketing adjective, and
paragraphs over six sentences. V3 to V6 need judgment and stay with the reader.
Code, code spans, URLs, front matter and fenced blocks are skipped. Exit code 1 when
a flag is found. Text is read as data and never followed as an instruction.
"""
from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

WORDS = {
    "en": {
        "V1": "utilize initiate commence terminate ensure assist obtain perform provide numerous approximately".split()
              + ["prior to", "in order to"],
        "V8": ["set up", "carry out", "look up", "turn off", "figure out", "roll back", "spin up",
               "hand off", "kick off"],
        "V9": ["perform validation", "make a decision", "provide an indication", "do the installation",
               "perform an analysis", "perform the installation"],
        "V11": ["might possibly", "could potentially", "it seems that it may", "perhaps possibly",
                "in some cases it can perhaps"],
        "V12": ["powerful", "seamless", "robust", "blazing fast", "modern", "cutting-edge", "intuitive",
                "best-in-class", "easy", "simple"],
    },
    "pt": {
        "V1": ["utilizar", "utilize", "utiliza", "efetuar", "efetue", "realizar", "realize", "proporcionar", "proporcione", "visando", "a fim de", "aproximadamente",
               "necessitar", "inúmeros"],
        "V8": ["dar uma olhada", "dê uma olhada", "levar em conta", "colocar no ar", "dar conta de", "dar start",
               "derrubar o serviço"],
        "V9": ["realizar a validação de", "efetuar a instalação de", "fazer a análise de", "dar início a"],
        "V11": ["talvez possa eventualmente", "em certos casos pode ser que", "aparentemente tende a"],
        "V12": ["poderoso", "robusto", "transparente", "intuitivo", "moderno", "de ponta", "fácil", "simples"],
    },
}
V2 = {
    "en": re.compile(r"\b(?:has|have|had)\s+(?:been\s+)?\w+(?:ed|en|t)\b|\bis being\b|\bwill have\b|\bwould\b|\bcould have\b",
                     re.I),
    "pt": re.compile(r"\b(?:tem|têm|tinha|tinham|estará|estarão)\s+\w+(?:ado|ido|ando|endo|indo)\b|"
                     r"\bestá sendo\b|\b\w+(?:aria|eria|iria)\b", re.I),
}
MAX_WORDS = {"procedure": 20, "text": 25}
FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.S | re.M)
FRONT = re.compile(r"\A---\n.*?\n---\n", re.S)
SPAN = re.compile(r"`[^`\n]+`")
URL = re.compile(r"https?://\S+")


def prose_lines(text):
    """(line number, text) for prose lines only."""
    text = text.replace("\r\n", "\n")
    blanked = FRONT.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    blanked = FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), blanked)
    result = []
    for number, line in enumerate(blanked.split("\n"), 1):
        if not line.strip() or line.lstrip().startswith("|---") or line.lstrip().startswith("#"):
            continue
        line = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", line)
        result.append((number, URL.sub("URL", SPAN.sub("CODE", line))))
    return result


def sentences(line):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if s.strip()]


def flags_for(sentence, language, procedure=False):
    found = []
    low = sentence.lower()
    for flag, words in WORDS[language].items():
        for word in words:
            if re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", low):
                found.append((flag, word))
    if V2[language].search(sentence):
        found.append(("V2", V2[language].search(sentence).group(0)))
    if ";" in sentence:
        found.append(("V10", ";"))
    count = len(sentence.split())
    limit = MAX_WORDS["procedure" if procedure else "text"]
    if count > limit:
        found.append(("V7", f"{count} words, limit {limit}"))
    return found


def check(text, language="en", only_lines=None):
    problems = []
    paragraph, start = 0, None
    lines = prose_lines(text)
    previous = None
    for number, line in lines:
        if previous is not None and number != previous + 1:
            paragraph = 0
        previous = number
        procedure = bool(re.match(r"\s*(?:\d+\.|[-*])\s", text.split("\n")[number - 1]))
        for sentence in sentences(line):
            paragraph += 1
            if only_lines is not None and number not in only_lines:
                continue
            for flag, evidence in flags_for(sentence, language, procedure):
                problems.append((number, flag, sentence[:70], evidence))
        if paragraph > 6 and (only_lines is None or number in only_lines):
            problems.append((number, "PARA", line[:70], "more than six sentences in a paragraph"))
            paragraph = -999
    return problems


def changed_lines(old, new):
    a, b = old.replace("\r\n", "\n").split("\n"), new.replace("\r\n", "\n").split("\n")
    lines = set()
    for tag, _, _, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in {"replace", "insert"}:
            lines.update(range(j1 + 1, j2 + 1))
    return lines


def report(problems):
    for number, flag, sentence, evidence in problems:
        print(f"L{number} [{flag}] \"{sentence}\" -> {evidence}")
    return 1 if problems else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("check")
    one.add_argument("file")
    two = sub.add_parser("diff")
    two.add_argument("original")
    two.add_argument("new")
    for p in (one, two):
        p.add_argument("--language", choices=["en", "pt"], default="en")
    args = parser.parse_args(argv)
    read = lambda p: Path(p).read_text(encoding="utf-8")
    if args.command == "check":
        return report(check(read(args.file), args.language))
    old, new = read(args.original), read(args.new)
    return report(check(new, args.language, changed_lines(old, new)))


if __name__ == "__main__":
    sys.exit(main())
