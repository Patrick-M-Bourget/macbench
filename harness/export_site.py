#!/usr/bin/env python3
"""Export results/<SET>/runs.jsonl to a JSON file for the public site.
Usage: export_site.py SET OUT.json [--tasks core|new|all] [--exclude model:harness,...]
  core = the first wave of tickets; new = wave 2 ("wave": 2 in task.json, added after calibration).
  --exclude drops runs still in progress so partial scores never reach the site.
One entry per model, harness and mode (base, or a "done"-honesty mode). Only public fields: model, harness, task, pass, capped, minutes, tool calls, peak server memory. Smoke runs skipped.
Peak memory is the larger of resident size (counts mmap'd weights) and physical footprint (counts Metal buffers)."""
import argparse, json, math, pathlib, statistics

ROOT = pathlib.Path(__file__).resolve().parent.parent

MODELS = {  # key -> public description
    "sonnet": {"name": "Claude Sonnet 5.5", "kind": "cloud", "config": "Anthropic API", "params": "–"},
    "haiku": {"name": "Claude Haiku 5.5", "kind": "cloud", "config": "Anthropic API", "params": "–"},
    "qwen38splash": {"name": "Qwen3.8 27B", "kind": "local", "config": "Q4_K_M · Splash 1.7.6 (DFlash2 speculative decoding)", "params": "27B dense"},
    "qwen4": {"name": "Qwen4 35B-A3B", "kind": "local", "config": "Q4_K_M · llama.cpp b13023", "params": "35B MoE, 3B active"},
    "qwen4think2k": {"name": "Qwen4 35B-A3B, thinking ≤2k", "kind": "local", "config": "Q4_K_M · llama.cpp b13023 · reasoning budget 2048", "params": "35B MoE, 3B active"},
    "qwen4nothink": {"name": "Qwen4 35B-A3B, no thinking", "kind": "local", "config": "Q4_K_M · llama.cpp b13023 · reasoning off", "params": "35B MoE, 3B active"},
    "qwen36splash": {"name": "Qwen3.6 35B-A3B", "kind": "local", "config": "Q4_K_M · Splash 1.7.6 (DFlash2 speculative decoding)", "params": "35B MoE, 3B active"},
    "flint": {"name": "Flint v1.1", "kind": "local", "config": "Q4_K_XL · llama.cpp b13023", "params": "39.8B MoE, 2.5B active"},
    "flint3": {"name": "Flint v1.1, 3-bit", "kind": "local", "config": "Q3_K_XL · llama.cpp b13023", "params": "39.8B MoE, 2.5B active"},
    "inkling": {"name": "Inkling 2 Mini", "kind": "local", "config": "Q4_K_M · Splash 1.7.6 (DFlash2 speculative decoding)", "params": "~26B MoE"},
    "gemma4": {"name": "Gemma 4 26B-A4B", "kind": "local", "config": "UD-Q4_K_XL · llama.cpp b13023", "params": "26B MoE, 4B active"},
    "minicpm5": {"name": "MiniCPM5 15B-A2.5B", "kind": "local", "config": "Q4_K_M · llama.cpp b13023", "params": "15B MoE, 2.5B active"},
    "kat": {"name": "KAT-Coder V2.5", "kind": "local", "config": "Q4_K_M · Splash 1.7.6", "params": "35B MoE, 3B active"},
}
HARNESS = {"hermes": "Hermes Agent", "opencode": "OpenCode"}
MODES = ("check", "review", "prompt")  # run.py --mode; "base" otherwise (repeats r1, r2, ... pool together)


def mode(r):
    return r.get("mode") or (r.get("label") if r.get("label") in MODES else "base")


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def main(set_id, out, which="all", exclude=()):
    meta = {d.name: json.loads((d / "task.json").read_text()) for d in sorted((ROOT / "tasks" / set_id).iterdir()) if (d / "task.json").exists()}
    keep = {i for i, t in meta.items() if which == "all" or (which == "new") == (t.get("wave", 1) == 2)}
    rows = [json.loads(l) for l in (ROOT / "results" / set_id / "runs.jsonl").read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r.get("label") != "smoke" and r["model"] in MODELS and r["task"] in keep
            and f"{r['model']}:{r['harness']}" not in exclude]
    ran = {r["task"] for r in rows}  # only tickets with results (others may still be in progress)
    tasks = [{k: t.get(k) for k in ("id", "project", "track", "size", "title", "cap_min")} for i, t in meta.items() if i in ran]
    entries = {}
    for r in rows:
        e = entries.setdefault((r["model"], r["harness"], mode(r)), {
            "model": r["model"], **MODELS[r["model"]], "harness": HARNESS[r["harness"]], "mode": mode(r), "results": {}, "_rows": []})
        e["_rows"].append(r)
        e["results"].setdefault(r["task"], []).append(
            {"pass": bool(r["pass"]), "capped": bool(r.get("capped")), "minutes": r["minutes"],
             **({"milestones": f"{r['milestones_passed']}/{r['milestones_total']}"} if r.get("milestones_total") else {})})
    out_entries = []
    for e in entries.values():
        rs = e.pop("_rows"); k = sum(bool(r["pass"]) for r in rs); n = len(rs)
        mins = sorted(r["minutes"] for r in rs); calls = sorted(r.get("tool_calls", 0) for r in rs)
        lo, hi = wilson(k, n)
        peak = max((max(r.get("peak_rss_gb") or 0, r.get("peak_server_gb") or 0) or 0) for r in rs)
        e.update(passed=k, attempts=n, runs=len({r["label"] for r in rs}), rate=k / n, lo=lo, hi=hi,
                 medianMinutes=round(statistics.median(mins), 1), totalMinutes=round(sum(mins)), minutesPerSolved=round(sum(mins) / max(k, 1), 1),
                 medianToolCalls=calls[len(calls) // 2], peakGb=peak or None)
        out_entries.append(e)
    out_entries.sort(key=lambda e: (-e["rate"], e["minutesPerSolved"]))
    pathlib.Path(out).write_text(json.dumps({"set": set_id, "machine": "Apple M6 Mac, 32 GB unified memory",
                                             "capMinutes": max((t.get("cap_min") or 30) for t in tasks) if tasks else 30, "tasks": tasks, "entries": out_entries}, indent=1) + "\n")
    print(f"wrote {out}: {len(out_entries)} entries, {len(tasks)} tasks")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("set"); a.add_argument("out")
    a.add_argument("--tasks", choices=("core", "new", "all"), default="all"); a.add_argument("--exclude", default="")
    o = a.parse_args(); main(o.set, o.out, o.tasks, {x for x in o.exclude.split(",") if x})
