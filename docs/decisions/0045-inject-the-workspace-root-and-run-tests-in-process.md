# 0045 — Inject the workspace root and run tests in process

- **Status:** Accepted
- **Date:** 2026-12-26
- **Supersedes:** —
- **Superseded by:** —

## Context

The behavior suite copied the checkout for each test and then started a fresh Python
process for every CLI call. The copy preserved isolation, but it made the suite slow and
forced tests to exercise the CLI entrypoint for every assertion. On the implementation
host the baseline was 241 passed in 364.84 seconds; static inspection counted 201
full-workspace copies and 417+ `run_ws` calls, each spawning `python tools/tools.py`.
Victory was not a small timing tweak: the tools themselves held the workspace root in
module-level globals.

`lib.py` had `ROOT`, `VERSION_FILE`, `SESSIONS` and `SESSION_LOCK`; the host had a
`_CURRENT` singleton; tools and checks had module-level paths such as `STATE_DIR` and
`DOCS`. A Python process could therefore serve only one workspace root. The existing
`Context` and root-bound `Host` were already the intended boundary; the globals were the
exception.

The design deliberately does not introduce a code-root/`ToolTree`, an output-port
framework, effect capabilities, snapshot semantics or a general agent-tool architecture.
Those solve other scopes or need a real second consumer. The target here is the trusted
checkout-run template: synchronous tools invoked through one trusted entry or test
fixture.

## Decision

- **Root-bound runtime.** `tools/kernel.py` defines `Kernel(root, env=None)` and the
  per-invocation `Context`. `Kernel` owns config loading, host construction, tool
  discovery, per-instance command registration and dispatch. No workspace root, host,
  config, session or tool registry is module-global.
- **Thin entry.** `tools/tools.py` is the production process adapter: it resolves the
  root from its own checkout location and calls `Kernel`. `--version` remains a fast path
  that reads `<root>/VERSION` without loading tools or config. Commands, output, exit
  codes and state formats do not change.
- **Pure shared helpers.** `lib.py` owns pure helpers and root-bound session-registry
  helpers that take `host_obj`; it owns no root, host or ambient state. Root-bound
  behavior uses `ctx.root`, `ctx.host`, `ctx.config`, `ctx.now_stamp()`, `ctx.now_utc()`
  and `ctx.new_id()`. `host_core` is root-bound and has no process singleton; its
  `Environment`/`Session` read the environment mapping supplied by `Kernel`.
- **Tool contract.** Handlers stay `(ctx, argv)`. `extra_commands(ctx)`, `spec(ctx)` and
  `check(ctx)` receive the context. Module-level workspace paths and
  `lib.ROOT`/`lib.host()`/`lib.load_config()`/legacy `lib.now_*`/`lib.write_text_atomic`
  are removed. `__file__` may locate code and code-owned Python helpers; manifests,
  protocols, STMs, kinds, sources, docs, READMEs and records come from `ctx.root` at call
  time. Dynamic contract modules (protocols/kinds/sources) load through a shared
  content-addressed code loader so the same code can serve different temporary roots.
- **In-process tests by default.** `tests/support.run_ws(..., real_cli=False)` constructs
  `Kernel(root, env=overlay)` and runs it with captured stdout/stderr; `Result` and the
  `workspace` `Path` fixture stay unchanged. `real_cli=True` uses the real subprocess
  entry and is reserved for the small process-contract suite. The e2e relay runs
  in-process; the real entry is covered by the process tests.
- **Fixture mechanics.** Each pytest worker builds one normalized temporary baseline
  (`ReferenceWorkspace`) from a copy that skips `.github/` only; `tests/` stays because
  docs link into it. `normalize_reference` folds state only when state entries existed
  (ADR 0036). The fixture restores the exact baseline bytes and removes files/directories
  added by a test before and after that test; worker tests run serially, and xdist workers
  own separate roots. No hardlink trick is used. Imported code is cached by content;
  workspace data is re-read on every invocation. `copy_workspace` remains available for
  tests that need an additional independent root.
- **Fidelity tests.** A small real-process suite covers entry, `--version` without tools,
  cwd independence, session environment, exit codes, stdio and representative
  in-process/real parity (success and failure). Integration tests add two-root isolation,
  fresh-world visibility and session/environment non-leakage.
- **Testing scale.** `pytest-xdist` and `pytest-cov` are test-only dependencies. The full
  parallel run is `python -B -m pytest -q -n auto`; the CI coverage command runs under
  pytest-cov with `--cov=tools --cov=tmp/cache/pytest/tmp --cov-config=tests/coverage.ini`
  so both repository and temporary-root tool code are measured and mapped by the existing
  coverage paths.

## Rationale

- The existing `Context` already carried root, config, host and session to handlers; the
  module globals duplicated that state and made it ambient. Removing the exceptions is a
  dependency-boundary change, not a rewrite of the command/record design.
- The dominant measured cost was one Python interpreter per `run_ws` call, plus a copy
  and normalization subprocess per test. In-process dispatch removes the former; a
  content-addressed code loader keeps tool imports from silently requiring a root; and
  the fixture no longer folds an empty state directory.
- Keeping a few real-subprocess tests preserves what in-process tests cannot prove: the
  actual entrypoint, stdio/exit behavior, cwd independence and the `--version` shortcut.
  In-process/real parity catches divergence without paying subprocess cost for every
  assertion.
- The remaining machinery is deliberately small: no framework was added for a future
  shared server, output capture, capability security or multi-root product features.
  Those can be added at the existing kernel/context seam when a real consumer exists.

## Consequences

- On the implementation host: the baseline 241 tests took 364.84 s; the implemented suite
  (251 passed, 1 skipped) took 37.88–42.09 s in warm clean `-n 8` runs and 90.31 s in the first
  cold run after rebuilding the temp tree; the coverage run took 54.73 s at 85.16% (floor 75%).
  Serial in-process runs remain available for debugging and are slower.
- Every tool and check receives its workspace through context. Future tools must not
  create module-level workspace state; the tool contract and test suite make that
  expectation reviewable and testable.
- Tests continue to use real isolated copies and the real filesystem. Test code that
  edits imported Python code must use a new process rather than hot-reload; no current
  test does that.
- The workspace root is the trusted checkout root. Runtime context injection is not a
  security sandbox; `check` keeps its verdict local/hermetic by design, and update
  auto-detection remains a separate, deferred design.
- Full local behavior is parallel; `check` remains the fast local gate; update
  verification can now use targeted suites and full CI without paying the old full-suite
  cost on every merge.

## Revisit when

- a shared server must serve untrusted workspaces or separate trusted tool code from
  workspace data (`ToolTree`/code-root becomes necessary);
- the core is embedded in an asynchronous/long-running adapter needing output streams,
  capabilities, snapshots or transaction semantics;
- the fixture copy remains the dominant cost after parallel runs, or xdist is not
  available in a required environment;
- multiple roots/simultaneous writers become a product requirement rather than an
  adapter choice.
