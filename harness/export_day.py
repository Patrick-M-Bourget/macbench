#!/usr/bin/env python3
"""Export one day's runs of a set for the site's "new models" table.
Usage: export_day.py SET YYYY-MM-DD OUT.json
One entry per model, harness and label (repeats are kept apart so a same-day rerun can sit next to the new models).
Smoke runs are skipped. "gated" is true when the run stopped before covering every ticket (the speed rule, or skipped)."""
import json, pathlib, statistics, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from export_site import MODELS, HARNESS, wilson  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
set_id, day, out = sys.argv[1:4]
tasks = [d.name for d in (ROOT / "tasks" / set_id).iterdir() if (d / "task.json").exists()]
rows = [json.loads(l) for l in (ROOT / "results" / set_id / "runs.jsonl").read_text().splitlines() if l.strip()]
rows = [r for r in rows if r["when"].startswith(day) and r.get("label") != "smoke" and r["model"] in MODELS]
groups = {}
for r in rows:
    groups.setdefault((r["model"], r["harness"], r["label"]), []).append(r)
entries = []
for (m, h, lab), rs in groups.items():
    k = sum(bool(r["pass"]) for r in rs); n = len(rs); lo, hi = wilson(k, n)
    mins = [r["minutes"] for r in rs]
    entries.append({"model": m, **MODELS[m], "harness": HARNESS[h], "label": lab, "passed": k, "attempts": n,
                    "lo": lo, "hi": hi, "medianMinutes": round(statistics.median(mins), 1), "totalMinutes": round(sum(mins)),
                    "capped": sum(bool(r.get("capped")) for r in rs), "gated": n < len(tasks),
                    "medianCapShare": round(statistics.median(r["minutes"] / (r.get("cap_min") or 10) for r in rs), 2),
                    "peakGb": max((max(r.get("peak_rss_gb") or 0, r.get("peak_server_gb") or 0)) for r in rs) or None,
                    "minFreePct": min((r.get("min_free_pct") or 100) for r in rs)})
pathlib.Path(out).write_text(json.dumps({"set": set_id, "day": day, "tickets": len(tasks), "entries": entries}, indent=1) + "\n")
print(f"wrote {out}: {len(entries)} entries")
for e in entries:
    print(f"  {e['name']:28} {e['harness']:13} {e['label']:3} {e['passed']}/{e['attempts']} median {e['medianMinutes']} min, capped {e['capped']}, peak {e['peakGb']} GB, min free {e['minFreePct']}%")
