# Context packet (design brief) — b2 / pilot direction B

**Brief kind:** design

**Goal:** Build sample mock B from its spec in the mocks folder and self-check it at 390 and 1440.

**Task type:** standard

**Working directory:** {{WORKDIR}}

**You own (only these files):**
- `mock-b.html` (new)
- `shots/` (new)

**Do not touch:** `calc.py`, `test_calc.py`, the shared kit.

**Contracts and interfaces you must respect:**
- Shared tokens and base styles from the design lead's kit; the mock contract of the live viewer.

**Rules that bind here:** no remote fonts; copy comes from content.md word for word.

**Design authority:** Every design value below is decided. If a value does not work or two requirements conflict, STOP and report the options; do not choose.

**Design values:**
- Hero headline 64/68 px, weight 600, tracking -1%; accent #C2410C on #FAF7F2; section gap 120 px desktop, 72 px phone.
- One signature move: the hero image bleeds right at 1440 and stacks under the headline at 390.

**Already done / context you would otherwise re-read:**
- The shared kit and the image catalogue were reviewed on the pilot contact sheet.

**Smoke test:** none

**Fallback:** none

**Acceptance (all must pass; the dispatcher re-runs these):**
- `test -f mock-b.html`
- `browser: mock-b.html at 390 and 1440, no horizontal overflow`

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
