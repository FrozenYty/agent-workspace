# Workspace concepts

This is a one-line map of the words this workspace uses. It is a reading aid, not a contract:
the linked owner document or reference owns the exact rule. If you are an AI assistant starting
a session, read `AGENTS.md` first; use [docs/README.md](../README.md) when you need the page for
a question.

| Term | What it means here | Where the rule lives |
|---|---|---|
| workspace / checkout | This repository opened in place. There is no install, package or service. | [README](../../README.md) |
| template / specialization | The template is the reference checkout; a specialization is one configured checkout with its own `config.toml`, areas and records. | [specialize](../how-to/specialize.md) |
| owner / AI assistant | The owner chooses; the assistant reads, acts and reports. The assistant does not infer consent. | [start](../how-to/start.md) |
| session | One harness run identified by the session binding; the workspace session registry records it. | [host facts](host-facts.md) |
| tool | A program discovered from `tools/*/tool.toml` and invoked through `python tools/tools.py <tool>`. `spec` lists the enabled surface. | [roles](roles.md) |
| kernel / context | The root-bound runtime and the per-invocation view passed to handlers/checks. Tools obtain their workspace root, config, host and time from `ctx`; nothing is a module-level workspace global. | [architecture](architecture.md), [tool design](../explanation/tool-design.md) |
| tool output contract | Every CLI line: stdout is the answer, stderr is why there is no answer; exit 0 is a result, 1 a negative verdict, 2 unable to produce a result and 3 a refusal. Event lines use `<scope>: <event> [(<qualifier>)] [; <next step>]`; check findings, label blocks, views and JSON keep their own structured formats; version surfaces print the `v`-prefixed tag. | [output contract](output-contract.md), [ADR 0047](../decisions/0047-adopt-a-tool-output-contract.md) |
| area | A durable directory owned by one tool, such as `.agents/state/`, `.agents/handbook/` or `tmp/`. Infrastructure tools such as `host`, `check` and `update` own no area. | [roles](roles.md) |
| record | A Markdown file with frontmatter owned by a protocol; its frontmatter and events are authoritative. | [roles](roles.md) |
| protocol / STM | A stateful record contract (protocol) and its state transition matrix (STM). `task`, `handoff` and `succession` are state protocols; `protocol = "none"` means no record lifecycle. | [protocol](protocol.md), [state protocol](state-protocol.md) |
| state | Current work truth: tasks, handoffs, successions and generated views. Read it before acting. | [state tool](../../tools/state/README.md) |
| handbook | Required owner-authored local facts, policies and files; routes are read before work and an empty/absent area is valid. Never scratch, design docs or evidence-backed memory. | [handbook tool](../../tools/handbook/README.md), [ADR 0043](../decisions/0043-handbook-is-required-and-its-routes-are-read-before-work.md) |
| view / fold | A generated Markdown view (for example `current.md` or `history.md`) rebuilt from records and events by `state fold`; never hand-edit a view. | [state tool](../../tools/state/README.md) |
| task / handoff / succession | A bounded commitment; a continuation note for a successor; an identity transfer. They are separate protocols. | [task](../../tools/state/protocols/task/README.md), [handoff](../../tools/state/protocols/handoff/README.md), [succession](../../tools/state/protocols/succession/README.md) |
| host | The environment port: filesystem, clock, environment, session and advisory lock. | [host](../../tools/host/README.md) |
| check | The aggregate offline gate over the current tree. `check` is local and deterministic. | [check](../../tools/check/README.md) |
| tmp | Disposable managed scratch and tool-owned caches under `tmp/cache/<tool>/`; never a deliverable. | [tmp](../../tools/tmp/README.md) |
| update / release | A template release is an annotated SemVer tag; `VERSION` names the release this checkout is based on. `update status` is a live read-only network query; `update notice` is a cached reminder (`tmp/cache/update/notice.toml`) that caches only successful observations: a known update prints on stdout until local changes, and a failed check prints `update: check failed (...)` on stderr and exits 2; it never applies anything. `update download` writes snapshots under `tmp/cache/update/`; an Agent merges them. | [update](../../tools/update/README.md), [apply update](../how-to/apply-template-update.md), [ADR 0046](../decisions/0046-add-a-cached-update-notice.md), [ADR 0047](../decisions/0047-adopt-a-tool-output-contract.md), [ADR 0048](../decisions/0048-bound-update-retries-with-an-invocation-deadline.md) |
| update retry / deadline | One update invocation gets at most `total_timeout_seconds` (default 360) of network work shared by `notice`, `status` or `download`, including download's `ls-remote`, both clones and all retries. `max_retries` (integer 0..10, default 1) caps extra attempts per network operation; any failed attempt, including a timeout, is eligible, with a fixed silent 1 s pause. Deadline exhaustion reports `network operation timed out after <N>s` (notice category `network timeout`, stderr/exit 2). | [update](../../tools/update/README.md), [ADR 0048](../decisions/0048-bound-update-retries-with-an-invocation-deadline.md) |
| version display | `--version`, `version` and `spec.version` read root `VERSION` through `lib.root_version(path)` and print the release tag with its `v` prefix, for example `workspace v0.6.0`; `VERSION`, tags and `update status` use the same spelling. | [output contract](output-contract.md), [ADR 0042](../decisions/0042-version-surfaces-read-the-root-version.md), [ADR 0047](../decisions/0047-adopt-a-tool-output-contract.md) |
| optional tool | A tool that is off by default and enabled only by the owner's explicit choice. | [optional tools](optional-tools.md) |
| skill | A self-contained method package in `.agents/skills/`; it is not a tool and grants no capability. | [skills](skills.md) |
| ADR | An architecture decision record in [decisions/](../decisions/); it records why a long-lived choice was made. | [docs router](../README.md) |

## What this page does not promise

- It does not replace an owner README or a protocol reference; when a sentence here and an owner
  document disagree, the owner document wins and this page should be fixed.
- It does not list every command or field. Run `python tools/tools.py spec` for the enabled
  surface and follow the linked owner document for behavior.
- It does not describe a tutorial path; the [docs router](../README.md) routes by the question
  you actually have.
