# identity — policy

Identity is an optional tool for one persistent session identity and its lease.
It is not state, memory or tmp.

## Model

```text
identity   durable actor: PER ID + card
session    one host conversation
lease      which session holds the identity; stored as LSE entries
succession state-owned protocol for continuity; identity is its client
```

The tool does not import state. It records succession IDs and never validates
their contents; `workspace state check` does that.

## Area

```text
.agents/identity/
├── README.md
├── entries/        identity cards: PER...md
├── leases/         lease entries: LSE...md
├── current.md      generated active leases
└── history.md      generated recent lease transfers
```

Cards are authored; lease entries are append-only; views are generated.

## Optionality

`[tools.identity] enabled = false` is the public default. When disabled the tool
is not discovered and the state succession protocol is not registered. When
enabled, the specialization must review the lease lifecycle before use.

## Commands

`new`, `list`, `show`, `assume`, `release`, `takeover`, `history`, `fold`,
`read`, `check`.
