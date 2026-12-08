# macbench

Which models are worth running as a coding agent on a 32 GB Apple-silicon Mac, and how far behind the cloud are they?
macbench hands real-looking tickets in three small projects to a model inside an agent harness (Hermes or OpenCode),
then grades the result with hidden tests.

Results: https://www.patrickmbourget.com/local-models · How it works: [METHOD.md](METHOD.md) ·
Writing tickets: [AUTHORING.md](AUTHORING.md)

## What's here

```
harness/run.py           the loop: fresh repo -> agent -> hidden tests -> results/<set>/runs.jsonl
harness/verify.py        checks a ticket is fair: start is green, hidden tests fail, reference solution passes
harness/servers.py       starts and stops the local model servers (llama.cpp, Splash), one model at a time
harness/drivers/         Hermes and OpenCode drivers
harness/models.json      the models on the page, with their server and sampling settings
harness/hermes/profile.md, harness/opencode/opencode.json   the agent configurations
projects/*.bundle        the starter projects (Pantry, Ledger, Arcade)
tasks/<set>/<ticket>/    task.json and brief.md (the ticket as the model sees it)
results/<set>.json       published results: one entry per model, harness and mode, with every run per ticket
```

In the results, an entry with fewer attempts than the set has tickets was stopped by the speed gate (METHOD.md).

Hidden tests, reference solutions and the commits that plant each bug stay private while a set is live, and are
published when it retires. Until then you can run any ticket and read what the model did, but `run.py` can only grade
with the private files (MACBENCH_PRIVATE).

## Running it

Requirements: macOS on Apple silicon, Python 3.11+, git, Node 22.12+, [uv](https://docs.astral.sh/uv/), Playwright's
Chromium (`npx playwright install chromium`), and at least one agent harness:
[Hermes Agent](https://github.com/NousResearch/hermes-agent) with the profile in `harness/hermes/profile.md`, or
OpenCode 2.4.4 (`tools/fetch-opencode.sh`). For local models: `llama-server` from llama.cpp and/or Splash, and the
GGUF files named in `harness/models.json`.

```sh
./setup.sh                                  # unpack the projects
cp local.example.json local.json            # paths on your machine (all optional)
python3 harness/run.py 2026.12-quick haiku --only pantry-fix-aisle-order --harness hermes
python3 harness/run.py 2026.12-quick kat --harness opencode      # a whole set; resumable
```

Options: `--only id,id`, `--label NAME` (repeats go in separate rows), `--harness hermes|opencode`,
`--mode base|check|review|prompt` (the "done" honesty modes, see METHOD.md), `--gate-share 0.5` (a different speed-gate line; default two-thirds), `--no-gate` (skip the speed gate).
Work files go to `work/` (repos, transcripts, diffs, server logs).

Machine-specific settings live in `local.json` or environment variables: `MACBENCH_MODELS` (GGUF folder),
`MACBENCH_NODE_BIN`, `MACBENCH_LLAMA_SERVER`, `MACBENCH_SPLASH`, `MACBENCH_API_KEY_FILE`, `MACBENCH_HERMES_PROFILE`,
`MACBENCH_PRIVATE`, `MACBENCH_HOOKS` (see `harness/hooks.py`: a place to keep other software on the machine out of the
way during a run).

The harness runs model-written commands on your machine without asking, inside the deny lists of the agent configs.
Run it on a machine or user account you don't mind an agent working in.

## License

MIT. See [LICENSE](LICENSE).
