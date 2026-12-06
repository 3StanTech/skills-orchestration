# Context packet (design brief) — <task id / step>

**Brief kind:** design

Give this to one builder or engine worker doing design work (a mock, a direction, a motion pass). It is the
[context packet](context-packet.md) plus design authority: every design value is decided by the dispatcher
(the design lead) before launch. Keep it under a screen; link the spec, don't paste it. Check it before
launch: `python3 ~/.agents/skills/stance/scripts/packet-check.py <this file>`.
packet-check reads a design brief by a fixed contract, not as Markdown (a code fence hides nothing; lines
end only at LF, CRLF or CR):
- line 1 is the `# ` title and the first non-blank line after it is the Brief kind line, given once
  (letter case, and spaces or tabs around `design`, are ignored; a second unindented Brief kind line fails);
- the Design authority line is given once, unindented, with the sentence below word for word (runs of
  whitespace count as one space; emphasis, rewording or wrapping fail), followed by a blank line or the
  end of the file;
- the Report format keeps both design sections;
- every unindented Design authority line is the authority field wherever it sits (a code fence
  included), so indent a quoted example of either line (in an ordinary packet only an unindented design
  Brief kind line is read: anywhere but right after the title, it fails).

**Goal:** <one sentence: the outcome this helper delivers>

**Task type:** <plan | mechanical | standard | hard | review | network>

**Working directory:** <absolute path>

**You own (only these files):**
- `<path>` (append ` (new)` for a file this task creates, ` (delete)` for one the dispatcher removes; notes after the path are ignored)
Read-only review (task type `review`): the single bullet `none (read-only)`; acceptance may then be
`report: findings list in the Report format`.

**Do not touch:** <files other helpers own, the shared kit unless listed above, generated files, secrets, `.env`>

**Contracts and interfaces you must respect:**
- <shared tokens, base styles, image catalogue, mock contract — with paths>

**Rules that bind here:** <project hard rules from its AGENTS.md / CLAUDE.md that apply to this task, quoted or linked>
- A permission, classifier or hook refusal of an intended action stops that action: never retry it
  with another tool; report it verbatim in BLOCKERS. A lane's sandbox limit is not a refusal: switch
  to a method that fits the lane. Full rule: `~/.agents/skills/headless/references/contract.md` §5b.
- Long tasks only: at each checkpoint (a file finished, a test green), append one line to
  `<run-dir>/<task>-wip.md`: what is done, what is next.

**Design authority:** Every design value below is decided. If a value does not work or two requirements conflict, STOP and report the options; do not choose.

**Design values:**
- <exact values per task: sizes, colours, timings, layout, copy — or a link to the spec that holds them>

**Already done / context you would otherwise re-read:**
- <the shared kit, the pilot's review notes, prior waves' outputs>

**Smoke test:** <first command to run before any work, e.g. `curl -sS -o /dev/null -w '%{http_code}' <url>`; on failure stop with `STATUS: blocked` and `NOTES: capability probe failed at start — no task work attempted.` Write `none` when the task needs no network or other ⚠️ capability>

**Fallback:** <tier/route the dispatcher launches if the smoke test fails, or `none`>

**Acceptance (all must pass; the dispatcher re-runs these):**
- <`runnable command` and its expected result, e.g. screenshots at 390 and 1440 written to a path>
- <or `browser: <capture the dispatcher takes>` for visual criteria>

**Report format:** the report body carries these two sections, then ends with exactly the footer:
```text
## Decisions for the design lead
- <each value that did not work or each conflict: the options, no choice made>

## Open readings
- <anything measured or seen that the design lead should judge>

STATUS: done | blocked
FILES: <files changed, or none>
BLOCKERS: <verbatim error and what you tried, or none>
NOTES: <one line>
```
