# matrix: handbook-page
initial: active

## States

- `active` — current page, visible in the catalog and routable when it has a key.
- `archived` — kept page, visible only in the Archived catalog and never routed.

## Events

- `archive` — an active page becomes archived.
- `restore` — an archived page becomes active.

## Matrix

| state \ event | archive | restore |
|---|---|---|
| active (initial) | archive() → archived | ✗ |
| archived | ✗ | restore() → active |

## Guards

- `archive` requires an active page.
- `restore` requires an archived page.

## Invariants

- Archiving changes only `status`; the page directory and user files do not move.
- An archived page keeps its key and when, but is excluded from `routes.md`.
- Restoring a keyed page makes it routable again.
- The generated catalog still lists archived pages under Archived.
