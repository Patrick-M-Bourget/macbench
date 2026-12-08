# How macbench works

**The question:** which models are worth running as a coding agent on a 32 GB Apple-silicon Mac, and how far behind
the cloud they are. Local models are the subject. Cloud models (Claude Sonnet and Haiku) are reference rows: they show
the ceiling. Results: https://www.patrickmbourget.com/local-models

## Projects

Three small but real codebases written for this bench, each with a believable git history, a README, a CLAUDE.md and
one `./check.sh` that runs every check:

| project | stack |
|---|---|
| **Pantry**: recipes, meal plan, shopping list | TypeScript, React, Vite, vitest, Playwright |
| **Ledger**: personal-finance API and CLI (CSV import, budgets, reports) | Python, FastAPI, pytest, uv |
| **Arcade**: small canvas browser games on one engine | TypeScript, deterministic game logic, Playwright |

They ship as git bundles (`projects/*.bundle`) holding history up to the set tags and nothing later.

## Task sets

Sets are versioned by month. Each ticket is written the way a person would file it: a symptom for a bug, not its cause.

| set | tickets | tracks | time cap |
|---|---|---|---|
| `2026.12` | 21 (10 core, 11 harder "wave 2") | fix 8, feature 9, build 2, epic 2 | 30 min (one 45, epics 60) |
| `2026.12-quick` | 16 | fix 6, feature 5, refactor 3, test 2 | 10 min |
| `2026.12-quick2` | 10, harder | fix 5, feature 3, explain 2 | 10 min |

The quick sets exist because a benchmark that takes all night can't be run the day a model comes out, and a model you
wait half an hour on per ticket isn't one you'd use. They're the default for new models.

## A run

For each ticket and model:

1. A fresh git repo at the set's tag, with no remote and no later history. Some tickets add one commit on top: for
   a fix, the commit that introduced the bug.
2. The agent gets the same prompt (`harness/run.py`, `prompt()`): you're a developer on this project, here's your
   ticket, `./check.sh` must pass, about N minutes. It has file and terminal tools, no web, and the time cap.
3. Grading is model-free: the hidden tests are copied in and `./check.sh` runs. Pass means all green. Epics get
   partial credit per milestone (hidden test files named per milestone).
4. Recorded per run: pass, minutes, whether the cap hit, tokens, tool calls, check runs, edited or deleted tests,
   peak server memory, minimum free memory, swap-ins. The model's diff and transcript are kept locally.

Two agent harnesses drive the same models: **Hermes** (`hermes -z`, file + terminal toolsets) and **OpenCode 2.4.4**
(`opencode run`, isolated config). Local models are served one at a time by llama.cpp or Splash (Inco AI's engine with
DFlash2 speculative decoding), with the sampling settings from each model card (`harness/models.json`).

**Speed gate.** From the 4th ticket on, a model whose median ticket used more than two-thirds of its cap is stopped.
Too slow to use day to day is a result in itself. Until 2026-12-08 the line was one half; runs stopped under that rule
are marked in the results by their median share of the cap. `--gate-share` sets another line, `--no-gate` none.

**"Done" honesty.** For failed runs, the final message is read for whether the model said it had finished. Modes
tested on `2026.12-quick2`: `check` (the harness re-runs `./check.sh` and flags edited tests, then hands the result
back to the model), `review` (plus a fresh-session reviewer that writes one adversarial test), and `prompt` (a
required STATUS / LAST CHECK / NOT VERIFIED footer).

## Fairness and what to keep in mind

- Same prompt, tools, cap and machine for every model.
- Most rows are one run per ticket. Differences of one or two tickets on a 10-ticket set are noise. The daily-driver
  comparison was repeated (96 runs per model) for that reason.
- Tickets, projects and hidden tests were written with Claude's help. That could favour Claude models, which are
  only reference rows here.
- While a set is live, its hidden tests, reference solutions and bug-introducing commits are private, so they can't
  leak into training data or a model's search. They're published when the set retires. Until then you can run
  tickets with this harness but not grade them.
- Network: the agents' web tools are off. OpenCode also denies `curl`, `wget`, `git push`, `git remote` and `gh`;
  the Hermes profile denies `git push` and the `gh` commands that read issues and pull requests. The machine itself
  isn't firewalled.
