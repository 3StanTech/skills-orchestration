#!/usr/bin/env python3
"""Check a helper context packet before launch (stdlib only, any host).

  packet-check.py <packet.md>

Exit 0 when the packet is launchable; exit 2 with one `packet<TAB><problem>` line per problem.
Fails on: empty goal; unknown task type; working directory not absolute or missing; empty owned
list or an owned path that does not exist (unless marked `(new)` or `(delete)`); an acceptance bullet
without a backticked command or `browser:` capture; a network task without a smoke test; a report
format missing STATUS/FILES/BLOCKERS/NOTES; leftover `<placeholder>` text.
A design brief (templates/design-brief-packet.md) is read by a narrow contract; nothing is parsed as
Markdown, and lines end only at LF, CRLF or CR. It is a design brief only when line 1 is a `# ` title
and the next non-blank line is `**Brief kind:** design` (letter case and spaces or tabs around the value
ignored). Any other unindented design kind line (code fences included), or a second `**Brief kind:**`
line in a design brief, fails: indent a quoted example. A design brief needs exactly one unindented
`**Design authority:**` line whose value is the template sentence word for word (runs of whitespace
count as one space; emphasis, rewording or wrapping fail), followed by a blank line or the end of the
file, and the report sections `## Decisions for the design lead` and `## Open readings`. Other packets
are checked as before.

Accepted owned-entry forms:
  - `path`                          the path is the first backtick span; trailing notes are ignored
  - `path` (new) | `path` (delete)  the path may be missing (created, or removed by the task)
  - path (note)                     no backticks: the path is the text before ` (`
  - an unmarked path that an acceptance bullet asserts absent with `test ! -e <path>` counts as (delete)
  - none (read-only…)               review tasks only, as the sole entry: path checks are skipped and
                                    acceptance may be `report: <what the Report format carries>`

Format: ~/.agents/skills/stance/templates/context-packet.md (design variant: design-brief-packet.md).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# Delegable task types (references/routes.md); `visual` is dispatcher-only, so it never gets a packet.
TASK_TYPES = {"plan", "mechanical", "standard", "hard", "review", "network"}
FIELD = re.compile(r"^\*\*(?P<name>[^*]+?):\*\*\s*(?P<value>.*)$")
PLACEHOLDER = re.compile(r"<[a-z][^<>`]*>")
MARKER = re.compile(r"\((?:new|delete)\)")
READ_ONLY = re.compile(r"^none \(read-only\b[^)]*\)\s*$")
ABSENT = re.compile(r"test ! -e ([^\s`]+)")
DESIGN_REPORT = ("## Decisions for the design lead", "## Open readings")
AUTHORITY_SENTENCE = ("Every design value below is decided. If a value does not work or two requirements "
                      "conflict, STOP and report the options; do not choose.")
KIND_DESIGN = re.compile(r"^\*\*Brief kind:\*\*[ \t]*design[ \t]*$", re.I)
KIND_ANY = re.compile(r"^\*\*Brief kind:\*\*", re.I)
AUTHORITY_FIELD = re.compile(r"^\*\*Design authority:\*\*(.*)$")
LINE_BREAK = re.compile(r"\r\n|\r|\n")
KIND_PLACEMENT = "design brief kind must be the first line after the title (and given once)"


def design_kind(lines: list[str]) -> tuple[bool, list[str]]:
    """(is a design brief, problems) under the contract: the kind line is the first non-blank line after
    a `# ` title. Every other unindented design kind line, anywhere, is a placement problem; in a design
    brief so is any second `**Brief kind:**` line. Repeated non-design kinds in a plain packet are fine."""
    header = None
    if lines and lines[0].startswith("# "):
        header = next((i for i in range(1, len(lines)) if lines[i].strip()), None)
    is_design = header is not None and KIND_DESIGN.match(lines[header]) is not None
    stray = KIND_ANY if is_design else KIND_DESIGN
    misplaced = any(stray.match(line) for i, line in enumerate(lines) if i != header)
    return is_design, [KIND_PLACEMENT] if misplaced else []


def authority_problems(lines: list[str]) -> list[str]:
    at = [i for i, line in enumerate(lines) if AUTHORITY_FIELD.match(line)]
    if not at:
        return ["design brief: design authority field is missing"]
    if len(at) > 1:
        return ["design brief: design authority field is given more than once"]
    i = at[0]
    value = " ".join(AUTHORITY_FIELD.match(lines[i]).group(1).split())
    if value != AUTHORITY_SENTENCE or (i + 1 < len(lines) and lines[i + 1].strip()):
        return [f'design brief: design authority field must be exactly: "{AUTHORITY_SENTENCE}"']
    return []


def sections(text: str) -> dict[str, list[str]]:
    """Map each **Field:** to its inline value plus the lines until the next field."""
    out, current = {}, None
    for line in text.splitlines():
        match = FIELD.match(line.strip())
        if match:
            current = match.group("name").strip().lower()
            out[current] = [match.group("value").strip()]
        elif current:
            out[current].append(line.rstrip())
    return out


def bullets(lines: list[str]) -> list[str]:
    return [l.strip()[2:].strip() for l in lines if l.strip().startswith("- ")]


def strip_code(text: str) -> str:
    return re.sub(r"`[^`]*`", "", re.sub(r"```.*?```", "", text, flags=re.S))


def check(text: str) -> list[str]:
    problems = []
    s = sections(text)

    def value(name: str) -> str:
        return " ".join(l for l in s.get(name, []) if l.strip()).strip()

    if not value("goal"):
        problems.append("goal is empty")
    ttype = value("task type")
    if ttype not in TASK_TYPES:
        problems.append(f"task type {ttype or '(missing)'!r} is not a delegable task type "
                        f"({', '.join(sorted(TASK_TYPES))})")
    workdir = Path(value("working directory").strip("`"))
    if not workdir.is_absolute() or not workdir.is_dir():
        problems.append(f"working directory {str(workdir)!r} is not an existing absolute path")
    owned = [k for k in s if k.startswith("you own")]
    entries = bullets(s[owned[0]]) if owned else []
    accept = [k for k in s if k.startswith("acceptance")]
    checks = bullets(s[accept[0]]) if accept else []
    read_only = ttype == "review" and len(entries) == 1 and READ_ONLY.match(entries[0]) is not None
    if not entries:
        problems.append("owned-file list is empty")
    absent = {m.group(1) for item in checks for m in ABSENT.finditer(item)}
    for entry in [] if read_only else entries:
        span = re.search(r"`([^`]+)`", entry)
        path = (span.group(1) if span else entry.split(" (", 1)[0]).strip()
        may_be_missing = MARKER.search(entry) is not None or path in absent
        full = Path(path) if Path(path).is_absolute() else workdir / path
        if not may_be_missing and not full.exists():
            problems.append(f"owned file {path!r} does not exist (mark it `(new)` or `(delete)` if this task creates or removes it)")
    if not checks:
        problems.append("acceptance has no bullets")
    for item in checks:
        runnable = re.search(r"`[^`]+`", item) or item.lower().startswith("browser:")
        if not runnable and not (read_only and item.lower().startswith("report:")):
            problems.append(f"acceptance {item[:60]!r} has no runnable `command` or browser: capture")
    smoke = value("smoke test")
    if ttype == "network" and (not smoke or smoke.lower().strip("`") == "none"):
        problems.append("network task has no smoke test")
    report = "\n".join(s.get("report format", []))
    missing = [k for k in ("STATUS:", "FILES:", "BLOCKERS:", "NOTES:") if k not in report]
    if missing:
        problems.append(f"report format is missing {', '.join(missing)}")
    lines = LINE_BREAK.split(text)  # not splitlines(): U+2028, form feed and the like are not line ends here
    is_design, kind_problems = design_kind(lines)
    problems += kind_problems
    if is_design:
        problems += authority_problems(lines)
        for heading in DESIGN_REPORT:
            if not re.search(rf"^\s*{re.escape(heading)}\s*$", report, re.M):
                problems.append(f"design brief: report format is missing {heading!r}")
    leftovers = PLACEHOLDER.findall(strip_code(text))
    if leftovers:
        problems.append(f"placeholder text left: {', '.join(sorted(set(leftovers))[:3])}")
    return problems


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.strip().splitlines()[2].strip(), file=sys.stderr)
        return 2
    # The name as shown in a diagnostic: line separators escaped, so the diagnostic stays one line.
    shown = re.sub(r"[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]", lambda m: repr(m.group())[1:-1], argv[0])
    try:
        text = Path(argv[0]).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"packet\tcannot read {shown}: {exc}")
        return 2
    except UnicodeDecodeError as exc:
        print(f"packet\tcannot read {shown}: not UTF-8 (byte {exc.start}: {exc.object[exc.start:exc.start + 1]!r}); save it as UTF-8")
        return 2
    problems = check(text)
    for p in problems:
        print(f"packet\t{p}")
    print(f"packet_check={'pass' if not problems else 'fail'} count={len(problems)}")
    return 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
