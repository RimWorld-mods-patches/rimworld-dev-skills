#!/usr/bin/env python3
"""Check an upstream issue draft for the mechanical part of the report-mod-issue rules.

The draft starts with a `Title: <title>` line, a blank line, then the body. A file
whose draft sits in a fenced ```markdown block (such as references/example.md) is
also accepted: the first fenced block starting with `Title:` is checked.

Checked: title format, sentence length in the plain sections, abbreviations
spelled out on first use, a Savegame section, linked Workshop IDs and a
release page link and file name (or a Workshop link) for Multiplayer and
Multiplayer Compatibility,
leftover template hints, redaction and attribution.
Not checked (the agent judges these): idioms, jargon, words with two readings,
and whether the text is in one language.

Exit status 0 when the draft passes, 1 when it has problems, 2 on bad input.
"""

import re
import sys
from pathlib import Path

MAX_WORDS = 19  # "sentences under 20 words"
MAX_TITLE = 80
PLAIN_SECTIONS = re.compile(r"summary|steps|reproduc|expected|actual|what happen|describe", re.I)
OPENING_SECTIONS = re.compile(r"evidence|cause|log|technical", re.I)
ABBREVIATION = re.compile(r"\b([A-Z][A-Z]+)s?\b")
ALLOWED_ABBREVIATIONS = {"OK"}
TITLE_PREFIX = re.compile(r"^\s*(\[[^\]]*\]|(bug|mp|multiplayer|issue|fix)\s*:)", re.I)
IP_ADDRESS = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
VERSION_BEFORE = re.compile(r"(version|ver\.?|\bv)\s*`?$", re.I)  # "version 3.0.5.0" is not an address
PRIVACY = [
    (re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+(?!<user>)[^\\/\s`'\"<>]+", re.I),
     "a Windows user path; write C:\\Users\\<user>"),
    (re.compile(r"\b7656119\d{10}\b"), "a Steam ID; redact it"),
    (IP_ADDRESS, "something that looks like an IP address; redact it"),
    (re.compile(r"multica\.ai|mention://", re.I), "an internal Multica link; remove it"),
]
ATTRIBUTION = re.compile(r"generated with|requested by|co-authored-by|multica agent", re.I)


def extract(text):
    """Return (title, body) from a draft or from the first fenced draft in a document."""
    fenced = re.search(r"^```[a-z]*\n(Title:.*?)^```\s*$", text, re.M | re.S)
    if fenced and not text.lstrip().startswith("Title:"):
        text = fenced.group(1)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S).lstrip("\n")
    first, _, body = text.partition("\n")
    if not first.startswith("Title:"):
        raise ValueError("the draft must start with a 'Title: <title>' line")
    return first[len("Title:"):].strip(), body


def prose(text):
    """Drop code blocks, inline code and URLs, which the language rules do not cover."""
    text = re.sub(r"^```.*?^```\s*$", "", text, flags=re.M | re.S)
    text = re.sub(r"`[^`\n]*`", "code", text)
    return re.sub(r"https?://\S+", "link", text)


def sections(body):
    """Yield (heading, text) pairs; text before the first heading has heading ''."""
    heading, lines = "", []
    for line in body.splitlines():
        match = re.match(r"^#{1,6}\s+(.*)", line)
        if match:
            yield heading, "\n".join(lines)
            heading, lines = match.group(1).strip(), []
        else:
            lines.append(line)
    yield heading, "\n".join(lines)


def sentences(text):
    """Split prose into sentences; every list item and table-free line ends one."""
    result = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("|"):
            continue
        line = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line)
        line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
        result.extend(part for part in re.split(r"(?<=[.!?])\s+", line) if part.strip())
    return result


def words(sentence):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’.-]*", sentence)


def check_title(title):
    problems = []
    if not title or title.startswith("<"):
        problems.append("title: fill in '<feature> <what goes wrong>'")
    if TITLE_PREFIX.search(title):
        problems.append("title: drop the prefix; start with the feature")
    if title.endswith("."):
        problems.append("title: drop the trailing full stop")
    if len(title) >= MAX_TITLE:
        problems.append(f"title: {len(title)} characters; keep it under {MAX_TITLE}")
    if re.search(r"\bMP\b", title):
        problems.append("title: write 'multiplayer', not 'MP'")
    if re.search(r"multiplayer", title, re.I) and not title.lower().endswith(" in multiplayer"):
        problems.append("title: put multiplayer at the end, as '... in multiplayer'")
    return problems


def check_body(body):
    problems = []
    plain_body = prose(body)
    for heading, text in sections(plain_body):
        label = heading or "text before the first heading"
        found = sentences(text)
        if PLAIN_SECTIONS.search(heading):
            for sentence in found:
                count = len(words(sentence))
                if count > MAX_WORDS:
                    problems.append(f"{label}: sentence has {count} words, keep it under 20: {sentence[:60]}...")
        elif OPENING_SECTIONS.search(heading) and found:
            count = len(words(found[0]))
            if count > MAX_WORDS:
                problems.append(f"{label}: open with one plain sentence under 20 words ({count} now)")

    text = "\n".join(line for line in plain_body.splitlines() if not line.lstrip().startswith("#"))
    seen = set()
    for match in ABBREVIATION.finditer(text):
        abbreviation = match.group(1)
        if abbreviation in seen or abbreviation in ALLOWED_ABBREVIATIONS:
            continue
        seen.add(abbreviation)
        before, after = text[:match.start()], text[match.end():]
        defined = before.endswith("(") and after.startswith(")") or after.startswith(" (")
        if not defined:
            problems.append(f"abbreviation: spell out '{abbreviation}' on first use, "
                            f"for example 'full words ({abbreviation})'")

    problems.extend(check_environment(body))

    for line in prose(body).splitlines():
        hint = re.search(r"<[a-z][^<>\n]*>", line)
        if hint and hint.group(0) != "<user>":
            problems.append(f"template: replace the hint {hint.group(0)}")

    for pattern, message in PRIVACY:
        for match in pattern.finditer(body):
            if pattern is IP_ADDRESS and VERSION_BEFORE.search(body[max(0, match.start() - 12):match.start()]):
                continue
            problems.append(f"privacy: '{match.group(0)}' is {message}")
    for match in ATTRIBUTION.finditer(body):
        problems.append(f"attribution: remove '{match.group(0)}'")
    return problems


def check_environment(body):
    """Savegame section present and filled; mod list entries carry links a reviewer can follow."""
    problems = []
    raw = re.sub(r"^```.*?^```\s*$", "", body, flags=re.M | re.S)
    found = dict(sections(raw))
    savegame = next((text for heading, text in found.items() if re.search(r"save", heading, re.I)), None)
    if savegame is None:
        problems.append("savegame: add a Savegame section with the attached save, "
                        "or 'No savegame:' and the reason")
    elif not savegame.strip():
        problems.append("savegame: describe the attached save, or write 'No savegame:' and the reason")
    for match in re.finditer(r"\bWorkshop\s+(?:ID\s+)?(\d{6,})", raw):
        problems.append(f"mods: link the Workshop item, as 'Workshop [{match.group(1)}]"
                        f"(https://steamcommunity.com/sharedfiles/filedetails/?id={match.group(1)})'")
    for line in raw.splitlines():
        for package in re.findall(r"`(rwmt\.Multiplayer(?:Compatibility)?)`", line):
            release = re.search(r"\]\(https://github\.com/[^)\s]+/releases/tag/[^)\s]+\)", line)
            file_name = re.search(r"`[^`]+\.zip`", line)
            if "steamcommunity.com" not in line and not (release and file_name):
                problems.append(f"mods: for `{package}`, link the GitHub release page (.../releases/tag/...) "
                                f"and name the tested `.zip` file, or link its Workshop item")
    return problems


def check(text):
    title, body = extract(text)
    return check_title(title) + check_body(body)


def main(argv):
    if len(argv) != 2:
        print("usage: check_draft.py <draft.md>", file=sys.stderr)
        return 2
    try:
        problems = check(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    print("OK: no mechanical problems found" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
