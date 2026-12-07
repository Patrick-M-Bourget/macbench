#!/usr/bin/env python3
"""Summarise results/<SET>/runs.jsonl into results/<SET>/REPORT.md.   Usage: report.py SET
Rows labelled 'smoke' are ignored. With several runs (labels) of one model x harness, a task's pass rate is averaged."""
import collections, json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def wilson(k, n, z=1.96):
    if not n:
        return (0, 0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def main(set_id):
    rows = [json.loads(l) for l in (ROOT / "results" / set_id / "runs.jsonl").read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r.get("label") != "smoke"]
    tasks = sorted({r["task"] for r in rows})
    by = collections.defaultdict(list)
    for r in rows:
        by[(r["model"], r.get("harness", "hermes"))].append(r)
    out = [f"# macbench {set_id}: results (draft, not for publication)\n",
           "Pass = hidden tests and the project's own checks all green. One run per task unless 'runs' says more. "
           "Interval: 95% Wilson over task runs.\n",
           "| model | harness | runs | passed | pass rate (95% CI) | median min | min per solved task | tool calls (median) | peak server GB | lowest free % | test lines removed |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    order = sorted(by, key=lambda x: -sum(r["pass"] for r in by[x]) / len(by[x]))
    for key in order:
        rs = by[key]; k = sum(r["pass"] for r in rs); n = len(rs)
        lo, hi = wilson(k, n)
        mins = sorted(r["minutes"] for r in rs); med = mins[len(mins) // 2]
        calls = sorted(r.get("tool_calls", 0) for r in rs)
        labels = len({r["label"] for r in rs})
        out.append(f"| {key[0]} | {key[1]} | {labels} | {k}/{n} | {k / n:.0%} ({lo:.0%}–{hi:.0%}) | {med} | "
                   f"{sum(mins) / max(k, 1):.1f} | {calls[len(calls) // 2]} | {max(r.get('peak_server_gb') or 0 for r in rs) or '–'} | "
                   f"{min(r.get('min_free_pct', 100) for r in rs) if any('min_free_pct' in r for r in rs) else '–'} | "
                   f"{sum(r.get('test_lines_removed') or 0 for r in rs)} |")
    out += ["", "## By task (✅ pass, ❌ fail, ⏱ hit the time cap; minutes)", "",
            "| task | " + " | ".join(f"{m} · {h}" for m, h in order) + " |", "|---|" + "---|" * len(order)]
    for t in tasks:
        cells = []
        for key in order:
            rs = [r for r in by[key] if r["task"] == t]
            cells.append(" ".join(("✅" if r["pass"] else ("⏱" if r.get("capped") else "❌")) + f" {r['minutes']}" for r in rs) or "–")
        out.append(f"| {t} | " + " | ".join(cells) + " |")
    (ROOT / "results" / set_id / "REPORT.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
