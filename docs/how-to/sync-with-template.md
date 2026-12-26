# Sync a generic change back to the template

A specialization drifts by design: it owns local facts, while the template owns the general design.
When a local discovery is true for every instance, it belongs in the template. Move it by patch and
keep the two histories separate.

To create a specialization first, see [specialize this checkout](specialize.md).
To move a specialization to a tagged template release, see
[apply a template update](apply-template-update.md); the update tool downloads snapshots and an
Agent merges them.

## Before you start

- A clean template checkout with its own remote.
- The local change in a commit you can revisit.
- The template gates known: `python tools/tools.py check`, and `python -B -m pytest -q -n 8` when
  code or tests changed.

## Decide whether the change is generic

All four must hold:

- it names no machine path, personal record, local account or instance label;
- it answers a question any specialization can have, not only the current task of one checkout;
- a real local need produced it, and a local workaround was worse than the general rule;
- the template's own checks and behaviour suite can prove it.

If one line is false, the change stays local. A local improvement does not become a template
improvement because it was useful once.

## Prove it in the template

Re-derive the general form: remove instance names, paths and one-off thresholds. Apply it in the
clean checkout, then run the gates:

```text
python tools/tools.py check
python -B -m pytest -q -n 8
```

## Publish and bring it back

1. Commit and push from the template's own checkout. The pushed commit is the public record; an
   unpublished commit is unfinished work.
2. From the specialization root, bring the commit back as a patch, never as a merge:
   `git -C <template> format-patch -1 --stdout | git apply -`.
3. When the trees differ, apply the same edit by hand instead of forcing a merge.
4. Name the source in the specialization's commit message:
   `sync: <template>@<sha> — <change>`, or `sync: <template>@vX.Y.Z — <change>` when the
   template release tag is the recorded boundary.
5. Run the specialization's `check` and commit the result.

## Rules

- Never add a remote to a specialization; personal records stay on the machine that owns them.
- Never merge one history into the other. Each checkout records a different thing.
- Never move a specialization's private record into the template to make a check pass.
- Never change the template's format to fit one instance; change the instance's content instead.
- Generated views are regenerated, never synced: run the owning command in each checkout.
- A patch that no longer applies is re-derived by hand; a merge is not a shortcut.

## Done when

- the template commit is pushed and its checks are green;
- the specialization's history names the template commit it came from;
- the specialization's `check` exits 0;
- the change has one canonical home, and the other checkout points at it instead of copying it.
