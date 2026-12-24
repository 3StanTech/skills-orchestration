# Maintaining the delegation skills

Read this before editing `headless` (its SKILL.md, `contract.md` and three engine references) or `stance` (its SKILL.md and `references/{capabilities,routes}.md`). They describe one system from several angles: a fact corrected in only one of them creates a contradiction the next reader cannot resolve. **An enhancement to non-Claude model integration is not finished until every relevant skill carries it.** Any future skill that routes work to an external model CLI joins the set.

**Route each fact to exactly one home; reference, never paste:**

| Fact type | Home |
|---|---|
| Shared contract: courier framing, lanes, continuity, prompt building, footer block, refusal rule, cost model | `contract.md` |
| Engine-specific: flags, sandbox behavior, auth, quirks, confirmed-capability table | that engine's `engine-*.md` |
| Capability routing: lane by capability, family by task shape, browser rule, smoke tests, fallbacks, cross-family review | `~/.agents/skills/stance/references/capabilities.md` |
| Tier source and routes: named tier, approved roster or ask; family availability (`headless/data/families.json`); menus (`route.py menu`); routes per host; failure ladder; outcome log | `~/.agents/skills/stance/references/routes.md` |

**Before calling an edit done,** grep every skill in the set for the superseded claim and, if the `workspace-hygiene` skill is installed, run its drift check (`python3 ~/.agents/skills/workspace-hygiene/scripts/check-drift.py`): it catches fork drift, stale model ids, effort tables outside their owner, broken links and dead paths; the grep catches prose it cannot. Then verify with a checklist pass over every skill in the set; do not assume the change propagated because you intended it.

**Renaming a wrapper** (`run-grok.sh`, `run-codex.sh`, `run-claude.sh`) without updating `~/.agents/hooks/headless-launch-guard.py`, which recognizes them by name, opens an unguarded path.

**When a model enters a catalog,** run a prompt audit for that model (`/doctor prompt-audit <path>` in Claude Code) on the skills and the policy file. It only proposes; the owner decides each finding.
