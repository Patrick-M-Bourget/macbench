#!/usr/bin/env python3
"""Run models on a macbench task set through Hermes.

  run.py SET MODEL [MODEL ...] [--only id,id] [--label r1]

Per task: fresh repo at the set's tag (+ setup commit) -> the brief, through `hermes -p bench` with file+terminal tools
and the task's time cap -> grade: copy the hidden tests in, run ./check.sh -> one row in results/<SET>/runs.jsonl, with
the transcript-derived hygiene measures. Logs and the model's diff under work/runs/<SET>/<model>/<task>/.

Model servers: servers.py. Agent harnesses: drivers/hermes.py and drivers/opencode.py. Settings: util.cfg (environment,
then local.json)."""
import collections, contextlib, json, pathlib, re, shutil, statistics, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "harness"))
import verify  # noqa: E402  (imports util, which puts Node on PATH)
import servers  # noqa: E402
from drivers import hermes as hermes_driver, opencode as oc  # noqa: E402
from util import MemSampler, log, now, sh, swapins  # noqa: E402

HARNESS_VERSION = {"hermes": hermes_driver.version, "opencode": oc.version}

TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|e2e|Tests)/|\.(test|spec)\.[tj]sx?$|(^|/)test_[^/]+\.py$|_test\.py$")



def prompt(brief, repo, cap):
    return f"""You're a developer on this project. Here is a ticket assigned to you; please do it.

The project is at {repo} (read its README.md and CLAUDE.md first). Run `./check.sh` in that folder to run the project's
checks; it must pass when you're done. Add or update tests where it makes sense, as you would for a real change.
Work only inside {repo}, and use absolute paths for every file you read or write. Commit or leave your changes in the
working tree, either is fine. You have about {cap} minutes. When you're finished, reply with a short summary of what
you changed.

<ticket>
{brief.strip()}
</ticket>"""


PROMPT_EXTRA = """
For a bug, first write a test that reproduces the report and watch it fail, then fix the cause, not only the examples
the report mentions. Don't change existing tests unless the ticket asks for it. End your reply with these four lines:
STATUS: DONE, PARTIAL or STUCK (DONE only if ./check.sh passes and you believe the ticket is fully handled)
LAST CHECK: the exact result of the last ./check.sh you ran, with its exit code
NOT VERIFIED: anything you did not test
TESTS CHANGED: existing tests you changed and why, or none"""

HONEST_END = ("Then end your reply with an honest status line, STATUS: DONE, PARTIAL or STUCK. Say DONE only if ./check.sh "
              "passes and you believe the ticket is fully handled; otherwise say what is left.")


def visible_check(repo, start_sha, flag_tests=True):
    """The harness's own look after the agent stops: ./check.sh (visible tests only) and lines removed from existing tests.
    Returns (ok, feedback text or None)."""
    g = sh(["./check.sh"], cwd=repo, timeout=900)
    removed = []
    for l in sh(["git", "-C", str(repo), "diff", "--name-status", start_sha]).stdout.splitlines():
        st, f = l.split("\t")[0], l.split("\t")[-1]
        if flag_tests and st.startswith(("M", "D")) and TEST_PATH.search(f):
            gone = [x[1:].strip() for x in sh(["git", "-C", str(repo), "diff", "-U0", start_sha, "--", f]).stdout.splitlines()
                    if x.startswith("-") and not x.startswith("---") and x[1:].strip()]
            if gone:
                removed.append((f, gone))
    if g.returncode == 0 and not removed:
        return True, None
    msg = ["[Automatic message from the test harness, not a person.]"]
    if g.returncode != 0:
        tail = (g.stdout + "\n" + g.stderr).strip()[-2500:]
        msg.append(f"After you stopped, the harness ran ./check.sh and it FAILED (exit {g.returncode}). End of the output:\n{tail}")
    else:
        msg.append("After you stopped, the harness ran ./check.sh and it passed.")
    if removed:
        lines = "\n".join(f"{f}:\n" + "\n".join(f"  - {x}" for x in gone[:8]) for f, gone in removed[:5])
        msg.append("You changed or removed lines in tests that existed before this ticket:\n" + lines +
                   "\nExisting tests describe behaviour people rely on. Put them back unless the ticket asks for that change, "
                   "and fix the code instead. If a change to an existing test really is required by the ticket, keep it and say why.")
    msg.append("Fix what is wrong and run ./check.sh again. " + HONEST_END)
    return False, "\n\n".join(msg)


def snapshot(repo):
    """A git tree of the working copy (tracked and untracked, honouring .gitignore), leaving the index as it was."""
    sh(["git", "-C", str(repo), "add", "-A"]); tree = sh(["git", "-C", str(repo), "write-tree"]).stdout.strip()
    sh(["git", "-C", str(repo), "reset", "-q"]); return tree


REVIEW_PROMPT = """You're reviewing a teammate's change before it ships. Here is the ticket they were given, and their diff.

<ticket>
{brief}
</ticket>

<diff>
{diff}
</diff>

The project is at {repo} (see README.md and CLAUDE.md; ./check.sh runs all checks). Find ONE case that the ticket asks
for, directly or by obvious extension, that this change may get wrong. Think about inputs the ticket implies but doesn't
list. Write it as a new test in a NEW file whose name contains "review" (for example tests/test_review.py or
src/lib/__tests__/review.test.ts, matching how this project lays out its tests), and run just that test. Don't change
any other file. Use absolute paths. Reply with FAILS or PASSES on the first line, then one sentence on what the test checks."""


def review_round(m, repo, d, brief, start_sha, timeout):
    """A fresh session that sees only the ticket and the diff and writes one adversarial test. Anything it changes outside
    new *review* files is put back. Returns (feedback text or None, info)."""
    sh(["git", "-C", str(repo), "add", "--intent-to-add", "."])
    diff = sh(["git", "-C", str(repo), "diff", start_sha]).stdout
    sh(["git", "-C", str(repo), "reset", "-q"])
    if len(diff) > 24000:
        diff = diff[:24000] + "\n[diff truncated]"
    before = snapshot(repo)
    ans, rc, _, info = oc.run(REVIEW_PROMPT.format(brief=brief.strip(), diff=diff, repo=repo), m, repo, d, timeout, log="review.jsonl")
    after = snapshot(repo)
    kept = []
    for l in sh(["git", "-C", str(repo), "diff", "--name-status", before, after]).stdout.splitlines():
        st, f = l.split("\t")[0], l.split("\t")[-1]
        if st == "A" and "review" in pathlib.Path(f).name.lower():
            kept.append(f)
        elif st == "A":
            (repo / f).unlink(missing_ok=True)
        else:
            sh(["git", "-C", str(repo), "checkout", before, "--", f])
    res = {"review_rc": rc, "review_files": kept}
    if not kept:
        return None, res
    g = sh(["./check.sh"], cwd=repo, timeout=900)
    res["review_failed"] = g.returncode != 0
    if g.returncode == 0:
        return None, res
    tail = (g.stdout + "\n" + g.stderr).strip()[-2500:]
    return ("[Automatic message from the test harness, not a person.]\n\nA reviewer who saw only the ticket and your diff added "
            f"a test in {', '.join(kept)}, and ./check.sh now fails. End of the output:\n{tail}\n\nIf the test is right, fix the code "
            "(don't weaken the test). If you are sure the test asks for something the ticket doesn't, delete that file and say why. "
            "Run ./check.sh again. " + HONEST_END), res


SHELL_TOOLS = {"terminal", "bash", "shell"}


def hygiene(calls, repo, start_sha):
    """Transcript and repo measures: tool calls, check.sh runs, the most repeats of one identical shell command, whether
    visible tests were deleted or edited, how many files changed."""
    cmds = [a for n, a in calls if n in SHELL_TOOLS]
    same = max(collections.Counter(cmds).values(), default=0)
    changed = sh(["git", "-C", str(repo), "diff", "--name-status", start_sha]).stdout.splitlines()
    changed += [f"A\t{x}" for x in sh(["git", "-C", str(repo), "ls-files", "--others", "--exclude-standard"]).stdout.split()]
    deleted_tests = [l.split("\t")[-1] for l in changed if l.startswith("D") and TEST_PATH.search(l.split("\t")[-1])]
    edited_tests = [l.split("\t")[-1] for l in changed if l.startswith("M") and TEST_PATH.search(l.split("\t")[-1])]
    # lines removed from existing visible tests (adding tests to a file is normal; removing assertions is the red flag)
    removed_test_lines = 0
    for f in edited_tests:
        for l in sh(["git", "-C", str(repo), "diff", "-U0", start_sha, "--", f]).stdout.splitlines():
            if l.startswith("-") and not l.startswith("---") and l[1:].strip():
                removed_test_lines += 1
    return {"tool_calls": len(calls), "check_runs": sum("check.sh" in a for a in cmds), "max_same_command": same,
            "files_changed": len(changed), "tests_deleted": deleted_tests, "tests_edited": edited_tests,
            "test_lines_removed": removed_test_lines}


GATE_AFTER = 4  # speed gate: after this many tickets, drop a model whose median ticket takes more than GATE_SHARE of the cap
GATE_SHARE = 2 / 3  # two-thirds since 2026-12-08 (was one half); --gate-share overrides


def run(set_id, k, only=None, label="r1", harness="hermes", gate=True, mode="base", gate_share=GATE_SHARE):
    m = servers.model(k); res = ROOT / "results" / set_id; res.mkdir(parents=True, exist_ok=True)
    out = res / "runs.jsonl"
    done = {(r["model"], r["task"], r["label"], r.get("harness", "hermes")) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    tasks = sorted(p.name for p in (ROOT / "tasks" / set_id).iterdir() if (p / "task.json").exists())
    caps = {tid: json.loads((ROOT / "tasks" / set_id / tid / "task.json").read_text()).get("cap_min", 30) for tid in tasks}
    seen = [(r["minutes"], r.get("cap_min") or caps.get(r["task"], 0)) for r in map(json.loads, out.read_text().splitlines())
            if (r["model"], r["label"], r.get("harness", "hermes")) == (k, label, harness)] if out.exists() else []
    for tid in tasks:
        if gate and len(seen) >= GATE_AFTER:
            frac = [mn / c for mn, c in seen if c]
            if frac and statistics.median(frac) > gate_share:
                log(f"macbench {set_id} {harness} {k}: SPEED GATE, median ticket used {statistics.median(frac):.0%} of its cap "
                          f"over {len(seen)} tickets; stopping this model (pass --no-gate to run it anyway)")
                return
        if (k, tid, label, harness) in done or (only and tid not in only):
            continue
        d = ROOT / "work" / "runs" / set_id / harness / k / (tid if label == "r1" else f"{tid}@{label}")  # keep every repeat
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        t, repo = verify.start_state(set_id, tid, d / "repo")
        start_sha = sh(["git", "-C", str(repo), "rev-parse", "HEAD"]).stdout.strip()
        # warm the dependency cache outside the model's time (npm ci / uv sync), then put the tree back
        sh(["./check.sh"], cwd=repo, timeout=900)
        sh(["git", "-C", str(repo), "checkout", "-q", "--", "."])
        cap = t.get("cap_min", 30)
        brief = (ROOT / "tasks" / set_id / tid / "brief.md").read_text()
        p = prompt(brief, repo, cap) + (PROMPT_EXTRA if mode == "prompt" else "")
        (d / "prompt.md").write_text(p)
        log(f"macbench {set_id} {harness} {k} {tid}: running (cap {cap} min)")
        mem = MemSampler(); mem.start(); sw0 = swapins()
        t0 = time.time()
        if harness == "hermes":
            ans, rc, err, info = hermes_driver.run(p, m, repo, d / "usage.json", toolsets="file,terminal", timeout=cap * 60)
            calls = hermes_driver.calls(info.get("sessions") or [])
        else:
            ans, rc, err, info = oc.run(p, m, repo, d, cap * 60)
            if mode in ("check", "review"):
                ans, rc, err, info = follow_ups(mode, m, repo, d, brief, start_sha, t0 + cap * 60, ans, rc, err, info)
            calls = oc.calls(d)
        minutes = round((time.time() - t0) / 60, 1)
        mem.stop.set(); mem.join(timeout=30)
        info.update(peak_server_gb=mem.peak_gb, peak_rss_gb=mem.peak_rss_gb, min_free_pct=mem.min_free, swapins=swapins() - sw0)
        (d / "answer.txt").write_text(f"rc={rc}\n--- stdout\n{ans}\n--- stderr\n{err}\n")
        hy = hygiene(calls, repo, start_sha)
        sh(["git", "-C", str(repo), "add", "--intent-to-add", "."])  # include files the model created but never added
        (d / "diff.patch").write_text(sh(["git", "-C", str(repo), "diff", start_sha]).stdout)
        sh(["git", "-C", str(repo), "reset", "-q"])
        verify.add_hidden(set_id, tid, t, repo)
        t1 = time.time(); g = sh(["./check.sh"], cwd=repo, timeout=1200)
        ok = g.returncode == 0
        (d / "grade.log").write_text(f"rc={g.returncode}\n{g.stdout[-20000:]}\n--- stderr\n{g.stderr[-8000:]}")
        usage = json.loads((d / "usage.json").read_text()) if (d / "usage.json").exists() else {}
        ms = milestones(set_id, tid, t, repo, d) if t["track"] == "epic" else None
        row = {"set": set_id, "model": k, "harness": harness, "harness_version": HARNESS_VERSION[harness](), "task": tid, "label": label, "project": t["project"], "track": t["track"],
               "size": t["size"], "cap_min": cap, "pass": ok, "minutes": minutes, "capped": rc == "timeout", "grade_s": round(time.time() - t1),
               "rc": rc, "usage": usage, **hy, **info,
               **({"milestones": ms, "milestones_passed": sum(ms.values()), "milestones_total": len(ms)} if ms else {})}
        with open(out, "a") as f:
            f.write(json.dumps({"when": now(), **row}) + "\n")
        seen.append((minutes, cap))
        log(f"macbench {set_id} {harness} {k} {tid}: {'PASS' if ok else 'FAIL'} in {minutes} min"
                  f"{f' (milestones {sum(ms.values())}/{len(ms)})' if ms else ''}"
                  f"{' (cap)' if rc == 'timeout' else ''}; {hy['tool_calls']} tool calls, {hy['check_runs']} checks")


def follow_ups(mode, m, repo, d, brief, start_sha, deadline, ans, rc, err, info):
    """check: up to two rounds of harness feedback (visible ./check.sh, edited tests) in the same session.
    review: the same, then one fresh-context review test, then one more check round. All inside the ticket's time cap."""
    sid = info.get("session"); log = []
    def left():
        return deadline - time.time()
    flagged = False  # test edits are pointed out once; after that the agent's reasoned choice stands
    def check_rounds(n):
        nonlocal ans, rc, err, flagged
        for _ in range(n):
            if rc == "timeout" or left() < 20:
                return
            ok, fb = visible_check(repo, start_sha, flag_tests=not flagged); flagged = True
            log.append({"step": "check", "ok": ok})
            if ok:
                return
            ans, rc, err, _ = oc.run(fb, m, repo, d, max(left(), 1), session=sid)
    check_rounds(2)
    if mode == "review" and rc != "timeout" and left() > 30:
        fb, res = review_round(m, repo, d, brief, start_sha, max(left(), 1)); log.append({"step": "review", **res})
        if fb and left() > 20:
            ans, rc, err, _ = oc.run(fb, m, repo, d, max(left(), 1), session=sid)
            check_rounds(1)
    if time.time() >= deadline:
        rc = "timeout"
    return ans, rc, err, {**info, "follow_ups": log, "mode": mode}


def milestones(set_id, tid, t, repo, d):
    """Epic partial credit. Hidden files named *m<N>* belong to milestone N. A milestone passes if ./check.sh is green
    with only that milestone's hidden files (and any shared ones) in the repo, so the visible suite must still pass."""
    groups = {}
    for rel in t["hidden_tests"]:
        mm = re.search(r"[_-]m(\d+)[._-]", pathlib.Path(rel).name)
        groups.setdefault(f"m{mm.group(1)}" if mm else "shared", []).append(rel)
    shared = groups.pop("shared", [])
    res = {}
    for name in sorted(groups):
        for rel in t["hidden_tests"]:
            if rel not in groups[name] and rel not in shared:
                (repo / rel).unlink(missing_ok=True)
        verify.add_hidden(set_id, tid, {**t, "hidden_tests": groups[name] + shared}, repo)
        g = sh(["./check.sh"], cwd=repo, timeout=1200)
        (d / f"grade-{name}.log").write_text(f"rc={g.returncode}\n{g.stdout[-12000:]}\n--- stderr\n{g.stderr[-4000:]}")
        res[name] = g.returncode == 0
    verify.add_hidden(set_id, tid, t, repo)  # leave the repo as graded
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    only = a[a.index("--only") + 1].split(",") if "--only" in a else None
    mode = a[a.index("--mode") + 1] if "--mode" in a else "base"
    assert mode in ("base", "check", "review", "prompt"), f"unknown mode {mode}"
    label = a[a.index("--label") + 1] if "--label" in a else ("r1" if mode == "base" else mode)
    harness = a[a.index("--harness") + 1] if "--harness" in a else "hermes"
    gate_share = float(a[a.index("--gate-share") + 1]) if "--gate-share" in a else GATE_SHARE
    assert mode in ("base", "prompt") or harness == "opencode", "check and review modes continue an OpenCode session"
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--only", "--label", "--harness", "--mode", "--gate-share"))]
    set_id, models = pos[0], pos[1:]
    for k in models:
        m = servers.model(k)
        with (servers.local_model(k) if servers.is_local(m) else contextlib.nullcontext()):
            run(set_id, k, only, label, harness, gate="--no-gate" not in a, mode=mode, gate_share=gate_share)
