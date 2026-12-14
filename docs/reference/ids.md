# IDs — format and ordering

An ID is a fixed-shape record key and the ordering key inside its directory:

```text
TSK20260101T000000Z0ABC
└─ prefix ─┘└── UTC ──┘└suffix┘
```

The prefix is three letters, the timestamp is UTC at whole seconds, and the suffix is four
characters from the ordered Crockford Base32 alphabet:

```text
0123456789ABCDEFGHJKMNPQRSTVWXYZ
```

The alphabet excludes `I`, `L`, `O` and `U`, and the fixed width makes string order equal numeric
order. An ID is not a display timestamp; `lib.view_id_stamp` renders the instant.

## The creation gate

`lib.new_id` decides the suffix before the record file exists:

```text
stamp  = max(now in UTC seconds, the newest stamp already in this directory)
max    = highest suffix value among IDs with that stamp, or -1 when there is none
low    = max + 1
cap    = min(low + 4096 - 1, 1048575)
suffix = random value in [low, cap] encoded as four Crockford characters
```

- The suffix is strictly greater than every suffix already present for that second, so a record
  created later always sorts later.
- The first suffix of a second is drawn from `[0, 4095]`; the window leaves room for later records
  instead of letting the first one land near the top.
- A suffix is random inside that window, not uniform over all 1,048,576 values. It is an ordering
  key, not a secret.
- `lib.IdAllocator` carries a reservation set so several IDs created before their files exist stay
  ordered; one allocator belongs to one directory and one process.

## Boundaries

| Situation | Behaviour |
|---|---|
| a second is full | `new_id` raises a clear error; it never moves the stamp into the future |
| the clock steps back | the stamp stays at the newest existing stamp; the suffix gate still applies |
| several writers | ordering is defined for a single writer; concurrent writes are outside the guarantee |
| a record is created outside `new_id` | the gate does not see it; its stored order stands and is not repaired automatically |
| legacy random suffixes | they stay; the new suffix sorts after their maximum; the current history has no same-second group |

## Why this shape

The timestamp says *when*; the ID says *in what order*. A random suffix without a gate lets two
records in the same second sort either way, and a timestamp cannot fix a pending handoff that has no
creation field. A full-width random suffix has the opposite failure: the first draw can sit near the
top and leave the next record no larger value. The bounded window keeps both properties: random
enough, ordered always, and cheap enough to allocate before writing anything.

## Audit and tests

The unit tests cover encoding round-trips, lexicographic order, the first suffix staying in the
window, strictly increasing suffixes, an existing maximum, exhaustion, a clock regression, the
reserved batch, and the window cap. There is no automatic repair: a record created outside the gate
keeps its stored order, and a one-off forward migration is the only remedy if it ever matters.
