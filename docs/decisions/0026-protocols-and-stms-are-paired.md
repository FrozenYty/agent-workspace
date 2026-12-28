# 0026 — Protocols and STMs are paired contracts

- **Status:** Accepted
- **Date:** 2026-12-15
- **Supersedes:** 0014, 0019
- **Superseded by:** —

> Amended by [ADR 0053](0053-roles-hold-tenure-events.md): identity's protocol is `tenure` (pure
> PER role cards plus TEN events), and state no longer registers `succession`; the paired
> protocol/STM contract and the protocol posture rules are unchanged.

## Context

State is a protocol surface with several record protocols; memory, identity and handbook each have
one record lifecycle and a `stm.md`, but no protocol manifest. `tool.toml` declared `stm = "none" |
"stm.md" | "protocols"`, which conflated two different things: a tool's protocol posture and a
protocol's state-transition matrix. A single-matrix tool therefore looked like it had no protocol,
while its fields, commands and states lived across code, manifests and the matrix. The owner asked
for one explicit rule: a protocol is a record-lifecycle contract; every tool declares whether it
has one; every protocol has a companion STM; several protocols each have one.

## Decision

- `tool.toml` declares the protocol posture, never an STM:
  - `protocol = "none"` — no record protocol; no `protocol.toml`, no `stm.md`, no `protocols/`;
  - `protocol = "protocol.toml"` — one protocol at the tool root with a root `stm.md`;
  - `protocol = "protocols"` — several protocols under `protocols/<protocol>/`, each with its own
    `protocol.toml` and `stm.md`.
- A protocol manifest declares `protocol = "<name>"` and `stm = "stm.md"` explicitly. A protocol
  and an STM are a pair: no protocol without an STM, no STM without a protocol, and no orphan
  files.
- A protocol is a stateful record contract: states, initial, terminal (which may be empty),
  optional `status_field` (derived state is allowed and documented), fields, commands and views.
  A tool with no lifecycle uses `protocol = "none"`. Kinds, sources and field contracts are not
  protocols and carry no STM; a kind that needs its own states and transitions is promoted to a
  protocol.
- State remains the first, multi-protocol surface; memory, identity and handbook are single
  protocols; host, check and tmp are `none`; tmp keeps kinds. State protocols keep their module,
  prefix, event and history rules. Single protocols are implemented by their engine and have no
  per-protocol module.
- Engine commands stay in `tool.toml`; protocol commands live in `protocol.toml` and are exposed
  through `extra_commands()`. Single-protocol commands are unprefixed; multi-protocol commands are
  namespaced.
- A protocol's STM events are its state-changing commands or subscribed events. Creation commands,
  non-state commands and engine commands need not appear as event columns.
- The general contract is [protocol.md](../reference/protocol.md); state and memory specifics live
  in [state-protocol.md](../reference/state-protocol.md) and
  [memory-protocol.md](../reference/memory-protocol.md). The protocol checks use the `PROTO-*` and
  `STM-*` families; `STM-1` is retired and `PROTO-1` owns the tool posture.
- ADR 0014's "memory and tmp keep kinds; they are not protocol surfaces" is superseded for memory;
  tmp still keeps kinds only. ADR 0019's handbook semantics remain; its `stm = "stm.md"` tool field
  is superseded by this decision. ADR 0015's identity lease remains a client of state succession;
  identity additionally declares its own `lease` protocol.

## Rationale

- Protocol posture and matrix are different concepts; keeping `stm` in `tool.toml` made the matrix
  a synonym for permission to own records and hid single protocols.
- A protocol/STM pair makes every record lifecycle reviewable as one unit: the manifest declares
  structure, the matrix declares transitions, guards and invariants, and load-time checks reject a
  mismatch.
- Memory, identity and handbook are structurally the same kind of single-lifecycle tool. Giving
  memory a protocol manifest while leaving the other two implicit would be a special case; all
  three are explicit now.
- Not every tool owns a protocol. host serves ports, check aggregates invariants and tmp is
  disposable; `protocol = "none"` states that honestly instead of inventing empty protocols.
- A single protocol needs no module indirection or prefix; the engine already implements it. State
  keeps modules and namespaces because it has several protocols with different states and events.

## Consequences

- Every tool manifest changes `stm = ...` to `protocol = ...`; `stm` appears only in protocol
  manifests. `tools/README.md`, the state-transition-matrix skill and check documentation follow.
- memory, identity and handbook gain root `protocol.toml` files; identity's lease fields move from
  `lease.toml` into protocol.toml; handbook's page fields are declared there as well. Existing
  `stm.md` matrices remain their protocols' companion matrices.
- Engine and protocol commands are split in memory, identity and handbook; `spec` shows both.
- Repository check gains `PROTO-*` and `STM-*` gates, including orphan and manifest/matrix
  agreement checks; `STM-1` is retired.
- Existing single-matrix tools no longer pass as "no protocol": `protocol = "stm.md"` is not a
  valid value. Existing state protocols need no manifest change.

## Revisit when

- a single protocol needs an isolated module or a namespace for another reason;
- a tool with no record lifecycle needs an explicit contract beyond its manifest and README;
- terminal states become mandatory for every protocol, or a tool needs more than one protocol
  without the `protocols/` layout;
- cross-protocol events are introduced outside state.
