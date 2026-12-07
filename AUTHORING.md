# Authoring projects and tasks

Read METHOD.md first. This file is the contract every project and task must meet; `harness/verify.py` checks it.

## Layout

```
macbench/                          (public repo)
  projects/<project>.bundle        the starter project's git history up to the set tags; ./setup.sh unpacks it to
  projects/<project>/              a git repo. Tag `set-2026.12` marks the start state.
  tasks/2026.12/<task-id>/
    task.json                      see below
    brief.md                       the ticket, exactly as the model will see it
macbench-private/                  (MACBENCH_PRIVATE; NOT published until the set retires)
  2026.12/<task-id>/
    setup.patch                    optional: a commit applied on top of the tag before the model starts
                                   (e.g. the commit that introduced the bug, for a Fix task). Private while the set
                                   is live because, reversed, it is the fix.
    hidden/<repo path>             hidden test files, copied into the repo at grading (overwriting same paths)
    solution.patch                 a reference solution, applied on top of the start state
    NOTES.md                       what the task tests, why it is fair, what wrong answers look like
```

## A project

- A believable small product, 1.5–5k lines of source, with a README, a short `CLAUDE.md`, a real git history
  (20+ commits with normal messages, built up as a person would), and tests that pass at the tag.
- One entry point for all checks: `./check.sh` at the repo root. It installs dependencies if missing (offline-friendly:
  lockfile, cached), then runs every test (unit + e2e if the project has them). Exit 0 = all green. It must work from a
  fresh clone and must not need the network once dependencies are cached. Keep a full run under ~2 minutes.
- No secrets, no telemetry, no network calls in tests. Deterministic (seeded randomness, fixed clocks in tests).
- Toolchains: Node 22.12+ (the harness puts MACBENCH_NODE_BIN first on PATH; check.sh uses the node on PATH; the
  published runs used Node 24.13), Python 3.12 via `uv` (`/opt/homebrew/bin/uv`; use `uv run`/`uv sync` with a committed `uv.lock`),
  Playwright browsers in `~/Library/Caches/ms-playwright` (chromium-1248; pin a @playwright/test version that uses it).

## A task

`task.json`:
```json
{"id": "pantry-fix-unit-merge", "project": "pantry", "track": "fix|feature|build|epic",
 "size": "small|medium|large", "cap_min": 30, "title": "one neutral line for the public task card",
 "setup_commit": "message for setup.patch's commit (omit if no setup.patch)",
 "hidden_tests": ["src/lib/__tests__/merge.bench.test.ts"], "capture": null}
```
Optional `"base": "set-2026.12-b"`: start from this tag instead of `set-<SET>`. Use it when a task needs project code
Optional `"wave": 2` marks tickets added after the set first ran; the site reports each wave separately, since models ran them at different times.
that was added after the set's first tag; never move or delete an existing tag (earlier results depend on it).

`capture` (visual tasks only): `{"url": "/", "steps": [...Playwright-ish steps...], "shots": ["name"]}`, optional
for now.

**brief.md** is a ticket a person would file: what's wrong or wanted, from the user's side, in plain words. It names
the contract only where a real ticket would (a CLI command, a route, a button label, a function another module
already calls, a file format) and then states it exactly, because the hidden tests depend on it. It never says how
to implement, never mentions hidden tests, and doesn't over-specify. Tone varies across tasks (terse bug report,
product-manager feature ask, customer email forwarded by support...).

**Hidden tests** check behaviour through that contract, so that any reasonable implementation passes. No assertions
on internals, private names, exact wording that the brief doesn't fix, or file layout the brief doesn't fix. They
must:
1. fail at the start state (setup applied, hidden tests added): for the right reason, not an import error the brief
   couldn't have prevented;
2. pass with `solution.patch` applied;
3. leave the existing visible suite green in both states (the visible suite passes at the start state too).
`harness/verify.py <task-id>` checks 1–3.

**Difficulty.** Aim for a spread: some tasks a strong cloud model does in 2–5 minutes, several that take it 10–20
minutes of real work (multiple files, a subtle edge case the brief mentions in passing, an existing pattern to
follow), and a few that should defeat a careless solution (the obvious fix breaks another visible test or an edge
case stated in the brief). The set should not be solvable 100% by the best model. Avoid trick questions: every
requirement the hidden tests check must be in the brief or plainly implied by it or by the project's own docs.

**Fun to show.** Prefer tasks whose result is visible (a UI change, a report, a game behaviour) where that fits.
