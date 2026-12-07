#!/usr/bin/env python3
"""Check a task meets AUTHORING.md. Usage: verify.py SET TASK-ID [TASK-ID ...]   (e.g. verify.py 2026.12 pantry-fix-x)

For each task, in a fresh clone of the project at tag set-<SET> with setup.patch committed:
  A. ./check.sh passes (visible suite green at the start)
  B. with the hidden tests added, ./check.sh FAILS
  C. with solution.patch applied and the hidden tests added, ./check.sh passes
Logs go to work/verify/<task-id>/{A,B,C}.log. Exit code 0 only if every task passes all three."""
import json, pathlib, shutil, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from util import ROOT, cfg  # noqa: E402  (importing util also puts Node on PATH)

# Hidden tests, reference solutions and setup patches of live sets (published when a set retires)
PRIV = pathlib.Path(cfg("MACBENCH_PRIVATE") or ROOT.parent / "macbench-private").expanduser()
WORK = ROOT / "work" / "verify"


def sh(cmd, cwd, log=None, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if log:
        log.write_text(f"$ {' '.join(map(str, cmd))}\nrc={p.returncode}\n--- stdout\n{p.stdout}\n--- stderr\n{p.stderr}\n")
    return p


def start_state(set_id, task, dest):
    """Fresh clone at the set tag, setup.patch committed. Returns the repo path."""
    t = json.loads((ROOT / "tasks" / set_id / task / "task.json").read_text())
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = ROOT / "projects" / t["project"]
    # only the history up to the set's tag (or the task's own "base" tag, for tasks added to a set later): no later commits, branches or tags (a later set may contain the solution)
    sh(["git", "clone", "-q", "--no-local", "--no-tags", "--single-branch", "--branch", t.get("base") or f"set-{set_id}", str(src),
        str(dest)], ROOT).check_returncode()
    sh(["git", "remote", "remove", "origin"], dest)
    sh(["git", "checkout", "-q", "-B", "main"], dest).check_returncode()
    patch = next((p for p in (PRIV / set_id / task / "setup.patch", ROOT / "tasks" / set_id / task / "setup.patch") if p.exists()), None)
    if patch:
        sh(["git", "apply", "--index", str(patch)], dest).check_returncode()
        sh(["git", "-c", "user.name=dev", "-c", "user.email=dev@example.com", "commit", "-q", "-m",
            t.get("setup_commit") or "WIP"], dest).check_returncode()
    return t, dest


def add_hidden(set_id, task, t, repo):
    for rel in t["hidden_tests"]:
        src = PRIV / set_id / task / "hidden" / rel
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def check(repo, log):
    t0 = time.time()
    p = sh(["./check.sh"], repo, log)
    return p.returncode == 0, round(time.time() - t0, 1)


def verify(set_id, task):
    out = WORK / task; out.mkdir(parents=True, exist_ok=True)
    res = {}
    t, a = start_state(set_id, task, WORK / task / "repo-start")
    res["A_start_green"], ta = check(a, out / "A.log")
    add_hidden(set_id, task, t, a)
    ok, tb = check(a, out / "B.log"); res["B_hidden_fails"] = not ok
    t, c = start_state(set_id, task, WORK / task / "repo-solved")
    p = sh(["git", "apply", str(PRIV / set_id / task / "solution.patch")], c, out / "C-apply.log")
    add_hidden(set_id, task, t, c)
    ok, tc = check(c, out / "C.log") if p.returncode == 0 else (False, 0)
    res["C_solution_passes"] = ok
    good = all(res.values())
    print(f"{'OK  ' if good else 'BAD '} {task}: {res}  (A {ta}s, B {tb}s, C {tc}s)  logs: {out}")
    return good


if __name__ == "__main__":
    set_id, tasks = sys.argv[1], sys.argv[2:]
    sys.exit(0 if all([verify(set_id, x) for x in tasks]) else 1)
