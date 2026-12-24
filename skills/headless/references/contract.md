# Delegation core: the shared contract

The rules every headless worker obeys. Read this once per delegation. The engine references (`engine-codex.md`, `engine-grok.md`, `engine-claude.md`) state only their engine-specific facts. Editing any of these skills: read `maintaining.md` first.

## 0b. Never assert a delegate's incapacity without checking

**Before telling the user a delegate cannot do something, look.** "Codex or Grok can't do X" is a claim about a CLI installed on this machine, checkable in seconds; made from memory, it sends the user to do by hand what the tool would have done. The probe, in order (all read-only, none starts a model, none is billed):

| Step | Command |
|---|---|
| Flags and subcommands | `codex --help` · `grok --help` |
| Bundled + user skills (the real capability surface) | `ls ~/.codex/skills ~/.grok/skills ~/.grok/bundled/skills` |
| Tool names inside a skill | `grep -ril "<capability>" ~/.grok/bundled/skills ~/.grok/skills ~/.codex/skills` |
| Configured MCP servers | `~/.codex/config.toml` · `~/.grok/config.toml` · `grok mcp doctor` |
| Evidence the feature has run before | artifact dirs, e.g. `~/.codex/generated_images/` |

Disk is truth: the engine references are a summary that goes stale when the vendor ships. If you haven't checked, say so ("I don't know whether Grok can generate images; let me check").

Configured is not usable either: confirm the capability works **in the lane you plan to use**. For example, `chrome-devtools` is configured for both engines and dies in every sandboxed lane (lane C only, §4). Settled results go in that engine's confirmed-capability table: do not re-litigate them, and correct a row when reality changes. When a task depends on a capability marked ⚠️, open the prompt with the smoke test (§4).

## 0c. Engine defaults are hostile: pin everything, every call

| Engine | What an unflagged call inherits | Pin it with |
|---|---|---|
| Codex | the stored `model`, `model_reasoning_effort` and `sandbox_mode` in `~/.codex/config.toml`. **Read them live, never quote them from a document.** The sandbox setting has been observed as full access, i.e. no sandbox at all | `-m`, `-c model_reasoning_effort=`, and `--sandbox` (or `-c sandbox_mode=` on the `resume`/`review` subcommands, which do not accept `--sandbox`) |
| Grok | its own default effort | `-m <resolved id> --effort <level>`, always both; the level must be one the model accepts (§3b) |

The wrappers (`scripts/run-grok.sh`, `scripts/run-codex.sh`, `scripts/run-claude.sh`) refuse to launch without the flags that matter, and gate lane C behind an explicit `--approve-lane-c yes`. Never hand-build a command line: the launch guard blocks it.

## 1. Courier and orchestrator modes

The delegated model's output quality depends **only** on the model + effort chosen for it, never on your own, so ferry as little text as possible without corrupting the task.

- Never spawn a subagent just to run the Bash call.
- **Standalone request:** relay the original report or exact requested output without silent correction. It costs you four things only: the ask, one Bash call, reading the final message, relaying it.
- **Orchestrated implementation:** return compact evidence summaries and artifact paths to the planner. Preserve exact errors, explicit verbatim requests, and the original report as artifacts. Summaries must not change findings.
- In both modes, label your own disagreement as a separate observation; never silently rewrite a finding.
- Reverify only when the user requested it, the plan assigns verification, or required acceptance makes it part of the current role.

## 2. Lanes

Pick by what the task actually needs, not by what is convenient. The engine reference maps each lane to its sandbox flags. Network differs by engine: Grok and Claude have it in lanes A and B, Codex only in C (`~/.agents/skills/stance/references/capabilities.md` §1).

| Lane | When |
|---|---|
| **A: Investigate** | Read-only: diagnose, review, explain |
| **B: Edit** | File changes in the working directory |
| **C: Full** | Needs a localhost or dev server, installs, writes outside the CWD, or live self-verification; outbound network on Codex only |

## 2b. Never delegate `git push`: the sandbox cannot reach the keychain

A property of the macOS sandbox, so it binds every delegate on every engine. A sandboxed unit cannot read the login keychain, so an HTTPS push dies with:

```
failed to get: -50
fatal: could not read Username for 'https://github.com': terminal prompts disabled
```

**That is not a credential failure, and `gh auth status` reporting an invalid token from inside the sandbox is not evidence that the token is invalid.**

- **A delegate may `git add` and `git commit`.** Those touch only the working tree and `.git`.
- **The dispatcher pushes.** Never put `git push`, `gh pr create`, `gh release`, or any other network-authenticated git operation in a delegate's task, and never escalate to lane C to borrow credentials.
- **If a delegate reports an auth failure on push, do not act on its diagnosis:** no `gh auth login`, no credential-helper edits, no asking the user to re-authenticate. Confirm the commit, then push from the session shell.
- The same holds for any task needing a keychain-backed secret: use the supported credential mechanism or keep the privileged operation with the dispatcher. Never place a secret in a model prompt.

## 3. Session-scoped continuity

- Maintain `<scratchpad>/external-threads.json`. Record every fresh run as `{"engine":"<codex|grok|claude>","id":"<thread id>","topic":"<one line>","task":"<ref>","lane":"A|B|C"}`.
- **Resume** only when a later task in the same Claude session genuinely builds on an earlier one: it references its output, the same files or topic, or the user says "continue". Retries within one task keep its session identity.
- **Unrelated tasks always start fresh**, and so do parallel or independent tasks: concurrent units cannot share a thread. Resuming feeds the whole old thread back in, which costs more per call and pollutes context.
- **Imported entries:** when the handoff skill (pause or urgent mode) writes a registry entry `{"engine","id","task","lane","topic"}` into the owning doc (plan or explore Start here, roadmap In-flight handoff, or handoff file), the resuming session may import exactly those entries into its own registry and resume them for that same task only.
- Never adopt an engine plugin's own "resume candidate": those are repo-scoped and bleed across Claude sessions. Only ids in this session's registry, recorded or imported, are resumable.

## 3b. Grok model resolution

Owned by `engine-grok.md` (Invocation): the effort menu is per model, `~/.agents/skills/headless/data/grok-models.json` is the only effort table, discovery runs `~/.agents/skills/headless/scripts/resolve-grok-model.sh` (read-only, never an authorization), `grok_unknown=<id>` means add its row from the efforts Grok caches, and ask the user only when the cache lacks them, and an alias such as `grok-build-latest` is never passed.

## 4. Building the prompt: lean but self-contained

- The user's task text goes in **verbatim**. Do not restate conversation history.
- Add only what the delegate cannot know: absolute working directory, specific file paths named earlier, and hard constraints (e.g. a repo's "no template brand names" grep rule when touching client sites).
- **Long or multi-line prompts go via file, not inline** (shell escaping): write the spec to `<scratchpad>/<engine>-task-<slug>.md` and pass it by the engine's file flag (`--prompt-file`) or `"$(cat <file>)"` (for Grok image prompts, `--prompt-json "$(cat <file>)"`). Short one-liners may stay inline.
- **Skill bridging:** delegates cannot resolve Claude slash commands. Replace `/impeccable` etc. with "Read and follow the instructions in `~/.agents/skills/<name>/SKILL.md`" (or `~/.claude/skills/<name>/` for Claude-only skills); verify the path exists first; plugin skills live under `~/.claude/plugins/`. Forward the skill's *mode argument* (e.g. "live") as intent, with a note of what it means.
- **Browser and network routing** (dispatcher drives and the delegate judges, lane by capability, one browser at a time) and the **smoke test** that opens any network- or browser-dependent prompt live in `~/.agents/skills/stance/references/capabilities.md` §1–§4. A delegate never drives a browser, in a standalone task either: capture first, then give it the pictures.

  | Engine | Images at prompt time |
  |---|---|
  | Claude | `Read` the file |
  | Codex | `--image <FILE>`: one picture per launch, not with `--review` |
  | Grok | `--prompt-json` content blocks |

- **Remote MCP connects asynchronously.** A delegate that needs a connector must reach it via `ToolSearch`, which waits for connecting servers. Never conclude a tool is missing from an early tool listing.
- End every prompt with:
  > Write your complete final report as your last message. Plain text, self-contained. End it with
  > exactly: `STATUS: done|blocked` / `FILES: …` / `BLOCKERS: …` / `NOTES: …`

## 5. The footer block

Every delegated unit ends its output with exactly this, and nothing after it:

```
STATUS: done | blocked
FILES: <files changed, or none>
BLOCKERS: <verbatim error + what you tried, or none>
NOTES: <one-line anything else the commander must know>
```

It is the only part an orchestration layer parses. Forward footer blocks up the chain, never whole transcripts.

## 5b. A refusal stops the action

- **A refusal** is a permission-prompt denial, an auto-mode classifier denial, or a hook block of an action the task intends (writes, deletes, launches, network, git). Stop that action, never retry it through another tool, and report the verbatim refusal in BLOCKERS. It is a stop, not a routing problem, even when its text suggests other tools. The dispatcher asks the owner.
- **A sandbox or tool limit of the assigned lane** (read-only filesystem, no temp files, no network in lane A) is not a refusal. Switch to a method that fits the lane (`diff -u`, `python3 -c`, reading files directly) and continue; mention it in NOTES only if it limited coverage.
- **Destructive steps approved in planning** (deleting files, dropping data) are dispatcher-owned and never part of a unit's task.

## 6. Wait and report progress

Use completion events and bounded host-native waits. While a delegate runs, do useful independent work that stays inside the dispatcher's role. Read a stable progress log or request a checkpoint only when output, a concrete blocker, or the user's question warrants it. Quiet output is not proof of a stall and never justifies a duplicate run.

## 7. Cost

Codex bills to the ChatGPT account, Grok to the SuperGrok account, Claude to the Claude account. In a batch, resolve any script path glob **once** and launch independent tasks as parallel background calls in one block, never sequentially.
