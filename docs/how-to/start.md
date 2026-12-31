# Start a workspace with your AI assistant

This page is for the AI assistant. The owner does not need to read it or any other document;
explain everything in the owner's language.

The assistant offers; the owner chooses. Every optional tool is off by default, and this page is
not permission to enable anything. Read [optional-tools.md](../reference/optional-tools.md) for
the policy and reply rules before opening the conversation.

## Before you start

- Read `../../AGENTS.md`, `../../README.md`, [roles.md](../reference/roles.md),
  [optional-tools.md](../reference/optional-tools.md), and [specialize.md](specialize.md).
  Use the [docs router](../README.md) when the owner asks about a topic whose owner is not
  obvious. Run `python tools/tools.py startup`, read each tool step's owner README `## Start`
  and the kernel `spec` step in `tools/README.md`, then carry out the steps in the ascending
  order shown. Follow the handbook routes step: open the active pages whose `when` matches this
  setup work; an absent or empty handbook is valid, and setup never authors a page.
  The [start and finish lifecycle](../reference/lifecycle.md) owns phase admission; setup closes
  with the generated `finish` view before reporting completion.
- Confirm this is the workspace checkout and Python 3.11 or newer is available. The startup
  steps include the baseline read-only reads (`state read`, `handbook routes`, `check`, `spec`)
  and the advisory `update notice`; also run `python tools/tools.py host check` and read its
  `session.id` row. Report a failed startup step to its owner and follow that README; do not
  silently skip it or claim success.
- Do not change any authored file yet; the startup steps may write only their documented
  disposable output under `tmp/cache/`. If this is a git checkout, inspect `git status`; if it
  shows local changes, do not overwrite files the owner is editing, and report a conflicting
  `config.toml` before proceeding. A plain copy without `.git` is also valid.
- If the checkout is already specialized and the owner did not ask to reconfigure, stop: setup
  is not re-offered automatically. Use the read-only specialization heuristic in
  [optional-tools.md](../reference/optional-tools.md) (template defaults plus enabled tools and
  areas, including a handbook area or any owner-authored local content; there is no ledger). If
  the owner asks to reconfigure, change only what they ask for,
  preserve existing choices and data, and do not re-offer tools they already declined; if the
  request names no change, ask what should change. Skip the optional pass and follow the
  requested tool's `## Enablement`.
- Stop and report if the checkout is not this workspace, Python is too old, the baseline
  `check` fails, or the owner asks to install the harness or operating-system pieces. Setup is
  workspace-local; do not install Python, packages, launchers, or DSH, add a git remote, or
  write secrets.
- Template release metadata is not an optional setup choice: root `VERSION` and
  `[tools.update].source` are template-owned facts. Do not change them during setup and do not
  run `update download` or merge a release here. A template update is a separate Agent-owned
  procedure in [apply-template-update.md](apply-template-update.md), used only when the owner
  asks for it.

## Open the conversation

For a reconfigure request (a specialized checkout with a named change), skip the itemized optional
list and offers: report what was checked and the exact requested change, then follow that tool's
`## Enablement`. For a fresh setup, your first message explains before it asks. It contains:

- what this workspace is, what was checked, and the current specialization state;
- the tools in canonical order, grouped as foundation, required, and optional, with one neutral
  line each from the `## Tools` map and owner READMEs. Do not rank them or imply the owner needs
  any optional tool;
- the required handbook is always available and starts empty: no area or page is pre-created,
  it is not offered as an optional choice, and setup never calls `handbook new`;
- the itemized list of every optional tool, with one neutral line each from its
  `## Enablement` **Effects** section (what enabling changes, what stays empty, what is retained
  if disabled). Say that all are off by default and the owner chooses;
- one question: if the workspace label or session binding is unresolved, ask for that first;
  otherwise give the first optional offer, one tool only.

Do not modify any file in this message. Do not dump configuration, file trees, or full READMEs
into the conversation; read what you need and explain it briefly.

If the owner asks to skip optional tools, use the `default`, `all off`, or `stop / cancel setup`
rules in [optional-tools.md](../reference/optional-tools.md).

## Ask for decisions

Resolve the workspace facts before optional choices when they need the owner's input:

- `host.name` is a label; use the existing value unless the owner wants a different one.
- `host.session_env` must match the variable the harness sets. `host check` shows a `session.id`
  row; if it warns, ask the owner which variable their harness uses (for example, DSH sets
  `DSH_SESSION_ID`) and set `[host].session_env`. Do not read the environment from a tool or
  substitute a different binding.
- Leave `[repo].command`, `[ids].prefix_length`, and optional tool history windows at their
  current values unless the owner asks. If the session binding cannot be resolved, stop and
  report; do not claim a complete setup or test it by creating records.

If this is a reconfigure request, skip the optional pass and apply only the requested change.
Otherwise run one optional pass in canonical order, one offer at a time:

- Follow the reply table in [optional-tools.md](../reference/optional-tools.md) exactly. Do not
  infer consent, preselect, recommend, rank, or re-ask an answered tool.
- Each offer says what the tool changes, that it is optional and off by default, and that the
  owner may answer yes, no, later, default, all off, enable all, you decide, explain, finish, or
  stop.
  "Enable all" is accepted only after the itemized list was shown; read back the list and its
  material effects before accepting it, and confirm once if it reverses an earlier explicit no.
- An answer of `default` or `you decide` leaves undecided tools off and stops the pass; earlier
  explicit yeses stand. `all off` cancels earlier yeses too. `stop / cancel setup` applies
  nothing. A question asking for advice gets effects and tradeoffs only, never a choice and
  never consent.
- If an answer is unclear, ask one neutral clarifying question; do not treat ambiguity as yes.
- Do not apply a tool's enablement while the pass is still running; collect the owner's choices
  first. Do not write a setup ledger, task, handoff, or other record.

Some optional tools have a lifecycle or skill. Enabling one does not create its records. If its
`## Enablement` names such a method, follow that method only when the owner asks to use it; no
role charter, tenure record, tenure event, or other record is required or created by enabling. A
session may remain anonymous.

## Apply the choices

After the pass (or when the owner stops it), summarize the plan in one short message: which
optional tools will be enabled, which stay off, what areas or generated empty views will exist,
and what will not be created. For a reconfigure request, summarize the requested change instead.
Apply only the owner's explicit choices and the required host facts; never turn a declined or
undecided tool on.

- Edit `config.toml` in canonical `[tools]` order; do not reorder unrelated tables. Use the exact
  steps in each chosen tool's `## Enablement`: config, folds, indexes, checks.
- Do not hand-create an area, generated view, or any user record. Empty generated areas/views
  created by the documented enablement commands are allowed; user records are not.
- Do not create, fill or index a handbook page during setup. An absent handbook area or zero
  pages is valid; the required handbook needs no enabling and no empty generated views to be
  legal. Reading its routes (when present) is part of the contract, not a setup record.
- Set the host binding first and keep the session honest; if it is unresolved, stop before
  applying and explain what remains. Do not enable a session-dependent capability and pretend it
  works.
- Do not commit, push, or add a remote unless the owner asks. Show the changed paths and the
  `config.toml` diff, or `git status` when the owner does not want a diff and the checkout has
  git. Do not touch the template, install anything, or write secrets.
- Do not change `VERSION` or `[tools.update].source` as part of setup. A fork owner may ask to
  point the source at their own published template; that is a named change, not a default.

## Verify and report

Use read-only verification; never create a synthetic record or role to prove the session:

1. Run `python tools/tools.py host check` and read the `session.id` row; base ports must be `ok`.
2. Run `python tools/tools.py spec`; it must contain exactly the chosen tools in canonical order,
   with no disabled optional tool.
3. Run `python tools/tools.py state read`; an empty state is valid.
4. Run `python tools/tools.py handbook check`; an absent area is valid and must report no
   problem. Never create a page to make this pass.
5. Run each enabled tool's `## Enablement` **Verify** commands and read their observable result.
6. Run the finish view (`python tools/tools.py finish`); its order-10 `check` must exit 0, along
   with any enabled optional closure checks. Never edit generated views to make it pass.
7. For an enabled tool that owns roles, confirm the owner knows the session is anonymous until a
   role is assumed; do not create or assume one unless the owner asks through its lifecycle.

Report in three parts: what changed, what was verified (with the observed results), and what is
left. State which optional tools are enabled and which are off, which areas exist, what was
deliberately not created, and how to disable each enabled tool (point at its
`Disable and roll back` section; do not promise a clean rollback where its Effects say data or
records remain). Leave the changes uncommitted unless the owner asked for a commit.

If the owner has a real first task, ask whether to record it; if so, follow the
[session-lifecycle skill](../../.agents/skills/session-lifecycle/SKILL.md) and the state protocol
the instance enables. Otherwise leave state empty and say so.

## Stop and recover

Stop without applying anything if the owner cancels, the workspace facts or session cannot be
resolved, a baseline check is red, or the owner asks to do something outside the workspace
boundary. If the process is interrupted before the apply step, no file changed; say that. If it
is interrupted after apply, report exactly what changed and what remains; do not auto-delete
areas, records, or roles, and do not claim a clean rollback where a tool's
`Disable and roll back` describes retained data or protocol effects.

Never enable an optional tool to "complete" setup, never fabricate any user record, and never
describe an unverified session as verified.

## Done when

- The workspace facts are in `config.toml`; the `host check` session row is resolved, or the
  limitation is explicitly reported and setup is not claimed complete.
- Every optional choice was an explicit owner choice; declined and undecided tools are off;
  nothing was enabled from inference, recommendation, or a prior setup.
- `spec` matches the chosen tools in canonical order; no disabled optional tool appears.
- Each enabled tool's **Verify** result and `check` pass; no area exists for a tool that was never
  enabled (data from a tool disabled after use remains as its README describes).
- The required handbook remains empty unless the owner asked for content; no handbook page was
  created to prove setup, and any existing routes that applied were read.
- No user record of any kind was created by setup; only documented empty generated areas/views
  may exist.
- The owner knows what is enabled, what is empty, and how to disable each enabled tool.
- Changes are left for the owner to review; no commit, push, remote, install, or secret was made
  without the owner's request.
