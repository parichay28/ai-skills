#!/usr/bin/env python3
"""Mechanical audit of a markdown document against the writing-well rules.

    python3 audit.py FILE.md

Only reports rules that can be checked without judgement, with line numbers.
Exit code is the number of findings, capped at 100.
"""
import re
import sys

CLUTTER = r"\b(a bit|a little|sort of|kind of|quite|very|pretty much|in a sense|actually|basically|essentially|simply|just)\b"
CORPORATE = r"\b(robust|seamless|comprehensive|leverage|utilize|ensure|facilitate|delve|crucial|pivotal)\b"
STOCK = r"\b(at the present time|it is interesting to note|it should be mentioned that|in order to|the fact that)\b"
META = r"\b(this document|this section|in this section|the following section|we will|we'll|will cover|will explain|as mentioned above|as discussed)\b"
PERSONAL = r"\b(I|we)\b"
NOMINAL = r"\bthe \w+(tion|ment|ance|ence) of\b"


def strip_code(text):
    """Blank out code, quotes and italics while preserving line numbers.

    Spans may wrap across lines, so replacements are applied to the whole
    document and non-newline characters become spaces.
    """
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))

    text = re.sub(r"```.*?```", blank, text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", blank, text)
    text = re.sub(r'"[^"\n]*"', blank, text)
    text = re.sub(r"\u201c[^\u201d\n]*\u201d", blank, text)
    text = text.replace("**", "  ")   # keep bold text visible, drop the markers
    text = re.sub(r"\*[^*]+\*", blank, text, flags=re.S)
    return text.splitlines()


def main():
    path = sys.argv[1]
    lines = strip_code(open(path).read())
    findings = []

    def add(n, rule, detail):
        findings.append((n, rule, detail.strip()[:110]))

    em_dashes = 0
    for line in lines:
        if line.strip().startswith("|") or line.lstrip().startswith(">") or not line.strip():
            continue  # tables and quoted examples are not prose under audit
        em_dashes += line.count("—")

    for i, line in enumerate(lines, 1):
        low = line.lower()
        if line.strip().startswith("|") or line.lstrip().startswith(">") or not line.strip():
            continue   # tables and quoted examples are not prose under audit
        # the clutter list itself is exempt
        if re.search(r"cut on sight|a bit, a little|robust, seamless|stock phrases", low):
            continue
        if "rather than" in low:
            low = low.replace("rather than", "        ")
        for rule, pattern in (("clutter word", CLUTTER), ("corporate word", CORPORATE),
                              ("stock phrase", STOCK)):
            for m in re.finditer(pattern, low):
                add(i, rule, m.group(0))
        if re.search(META, low) and not line.lstrip().startswith(">"):
            add(i, "meta / announcement", re.search(META, low).group(0))
        if re.search(PERSONAL, line) and not line.lstrip().startswith(">"):
            add(i, "first person", re.search(PERSONAL, line).group(0))
        for m in re.finditer(NOMINAL, low):
            add(i, "nominalisation", m.group(0))
        # sentence length
        for sent in re.split(r"(?<=[.!?])\s+", line):
            words = len(re.findall(r"[\w'-]+", sent))
            if words > 42:
                add(i, "sentence over 42 words", f"{words}w: {sent[:70]}")

    if em_dashes > 1:
        findings.append((0, "em dashes", f"{em_dashes} in prose (rule: one per page)"))

    # duplicate headings
    heads = [l.strip("# ").lower() for l in lines if l.startswith("## ")]
    for h in set(heads):
        if heads.count(h) > 1:
            findings.append((0, "duplicate heading", h))

    for n, rule, detail in findings:
        print(f"L{n:<4} {rule:24} {detail}")
    print(f"\n{len(findings)} findings")
    return min(len(findings), 100)


if __name__ == "__main__":
    sys.exit(main())
